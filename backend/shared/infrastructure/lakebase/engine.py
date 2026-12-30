"""Tạo và quản lý SQLAlchemy AsyncEngine kết nối Lakebase Postgres (OAuth role).

Engine dùng driver psycopg (psycopg3) ở **chế độ async**, bắt buộc
``sslmode=require``. Vì token OAuth của Databricks chỉ sống 1 giờ, Engine được
gắn một event ``do_connect`` (đăng ký trên ``engine.sync_engine``) để lấy token
mới cho **mỗi kết nối vật lý mới**, thông qua ``CachedCredential``
(``backend/utils``) để tránh gọi API thừa.

Cấu hình qua biến môi trường:
    LAKEBASE_ENDPOINT  Resource path đầy đủ để sinh credential, dạng
                       ``projects/<project-id>/branches/<branch-id>/endpoints/<endpoint-id>``
    PGHOST             Hostname compute (thêm ``-pooler`` nếu đã bật connection pooling)
    PGPORT             Cổng, mặc định ``5432``
    PGDATABASE         Tên database, mặc định ``databricks_postgres``
    PGUSER             Application ID (UUID) của service principal
    LAKEBASE_POOL_SIZE / LAKEBASE_MAX_OVERFLOW

                       Kích thước pool phía app (mặc định ``5`` / ``5``).
"""

from __future__ import annotations

import logging
import os
import threading

from sqlalchemy import URL, event, text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from utils.databricks_client import get_workspace_client
from utils.time_utils import to_epoch
from utils.token_cache import CachedCredential

logger = logging.getLogger(__name__)

__all__ = [
    "get_engine",
    "dispose_engine",
    "warm_up",
    "start_token_refresh",
    "stop_token_refresh",
]

# Khoảng thời gian giữa các lần kiểm tra token ở thread nền (giây).
DEFAULT_TOKEN_REFRESH_INTERVAL_SECONDS = 3300  # 55 phút

# Làm mới token khi còn ít hơn ngưỡng này là hết hạn (giây). Điều kiện để thread
# nền kịp làm mới trước khi token hết hạn: margin >= vòng đời token - interval
# (3600 - 3300 = 300). Để dư an toàn nên chọn 600.
TOKEN_REFRESH_MARGIN_SECONDS = 600

_engine: AsyncEngine | None = None
_engine_lock = threading.RLock()

_refresh_stop = threading.Event()
_refresh_thread: threading.Thread | None = None
_refresh_thread_lock = threading.Lock()


def _fetch_credential() -> tuple[str, float]:
    """Lấy OAuth token mới cho Lakebase kèm thời điểm hết hạn.

    Đây là hàm ``refresh`` được :class:`~utils.token_cache.CachedCredential`
    gọi mỗi khi token cần được làm mới.

    Returns:
        Tuple ``(token, expires_at)`` với ``expires_at`` là Unix timestamp.
    """
    credential = get_workspace_client().postgres.generate_database_credential(
        endpoint=os.environ["LAKEBASE_ENDPOINT"]
    )
    logger.info("Đã làm mới OAuth token Lakebase, hết hạn lúc %s", credential.expire_time)
    return credential.token, to_epoch(credential.expire_time)


# Cache token dùng chung: tự làm mới trước khi hết hạn (margin ở trên).
_credential = CachedCredential(
    _fetch_credential, margin_seconds=TOKEN_REFRESH_MARGIN_SECONDS
)


def _build_engine() -> AsyncEngine:
    """Tạo SQLAlchemy AsyncEngine kết nối Lakebase (chưa mở kết nối).

    Engine dùng driver psycopg (psycopg3) ở chế độ async, bắt buộc
    ``sslmode=require`` và gắn token OAuth vào mỗi kết nối vật lý mới qua event
    ``do_connect``.

    Returns:
        SQLAlchemy :class:`~sqlalchemy.ext.asyncio.AsyncEngine` đã cấu hình pool.
    """
    url = URL.create(
        "postgresql+psycopg",
        username=os.environ["PGUSER"],
        host=os.environ["PGHOST"],
        port=int(os.environ.get("PGPORT", "5432")),
        database=os.environ.get("PGDATABASE", "databricks_postgres"),
        query={"sslmode": "require"},  # bắt buộc cho xác thực token
    )
    engine = create_async_engine(
        url,
        # Pool phía app để nhỏ vì PgBouncer (nếu bật) đã pool ở phía server.
        pool_size=int(os.environ.get("LAKEBASE_POOL_SIZE", "5")),
        max_overflow=int(os.environ.get("LAKEBASE_MAX_OVERFLOW", "5")),
        # Tắt pre_ping: mỗi lần lấy connection nó thêm 1 round trip tới DB
        # (Lakebase ở xa, RTT ~270ms) cho mọi request. Đã có pool_recycle tái
        # tạo kết nối định kỳ nên rủi ro gặp connection chết là rất thấp.
        pool_pre_ping=False,
        pool_recycle=1800,  # tái tạo kết nối trước ngưỡng timeout của Lakebase
        connect_args={
            "connect_timeout": 10,
            "application_name": "finance-web",
        },
    )

    # Với engine async, event phải đăng ký trên sync_engine bên dưới.
    @event.listens_for(engine.sync_engine, "do_connect")
    def _provide_token(dialect, conn_rec, cargs, cparams) -> None:
        # Chạy trước mỗi kết nối vật lý mới -> luôn dùng token hợp lệ.
        cparams["password"] = _credential.get()

    return engine


def get_engine() -> AsyncEngine:
    """Trả về SQLAlchemy AsyncEngine dùng chung (khởi tạo một lần, thread-safe)."""
    global _engine
    if _engine is None:
        with _engine_lock:
            if _engine is None:
                _engine = _build_engine()
    return _engine


async def dispose_engine() -> None:
    """Đóng toàn bộ kết nối trong pool (nên gọi lúc app shutdown).

    Sau khi gọi, lần ``get_engine()`` kế tiếp sẽ tạo Engine mới.
    """
    global _engine
    with _engine_lock:
        engine = _engine
        _engine = None
    if engine is not None:
        await engine.dispose()


async def warm_up() -> None:
    """Khởi tạo engine, mở sẵn một kết nối và lấy OAuth token ngay lúc app boot.

    Dời chi phí "cold path" (tạo engine + kết nối vật lý + sinh token) từ
    request đầu tiên của user sang lúc khởi động. Lỗi được nuốt để app vẫn boot
    được khi DB tạm thời chưa sẵn sàng; request sau sẽ tự thử lại.
    """
    try:
        engine = get_engine()
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        logger.info("Warm-up Lakebase xong (engine + kết nối + token sẵn sàng).")
    except Exception:
        logger.exception("Warm-up Lakebase thất bại; app vẫn khởi động.")


def start_token_refresh(
    interval_seconds: float = DEFAULT_TOKEN_REFRESH_INTERVAL_SECONDS,
) -> None:
    """Bật thread nền tự làm mới OAuth token trước khi hết hạn.

    Nhờ vậy token luôn còn hạn và request từ user không phải chờ sinh token mới.
    Gọi nhiều lần cũng an toàn (chỉ có tối đa một thread chạy).
    """
    global _refresh_thread
    with _refresh_thread_lock:
        if _refresh_thread is not None and _refresh_thread.is_alive():
            return
        _refresh_stop.clear()
        _refresh_thread = threading.Thread(
            target=_refresh_loop,
            args=(interval_seconds,),
            name="lakebase-token-refresh",
            daemon=True,
        )
        _refresh_thread.start()
    logger.info(
        "Đã bật thread làm mới token Lakebase nền (mỗi %ss).", interval_seconds
    )


def stop_token_refresh() -> None:
    """Dừng thread làm mới token nền (gọi lúc app shutdown)."""
    global _refresh_thread
    with _refresh_thread_lock:
        thread = _refresh_thread
        if thread is None:
            return
        _refresh_stop.set()
        _refresh_thread = None
    thread.join(timeout=5)
    logger.info("Đã dừng thread làm mới token Lakebase.")


def _refresh_loop(interval_seconds: float) -> None:
    """Vòng lặp nền: định kỳ gọi ``_credential.get()`` để token luôn còn hạn.

    ``get()`` chỉ thực sự sinh token khi sắp hết hạn (còn ít hơn margin mặc
    định); các lần còn lại chỉ đọc cache nên rất nhẹ.
    """
    while not _refresh_stop.wait(interval_seconds):
        try:
            _credential.get()
        except Exception:
            logger.exception("Làm mới token Lakebase ở thread nền thất bại.")
