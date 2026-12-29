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

from sqlalchemy import URL, event
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from utils.databricks_client import get_workspace_client
from utils.time_utils import to_epoch
from utils.token_cache import CachedCredential

logger = logging.getLogger(__name__)

__all__ = ["get_engine", "dispose_engine"]

_engine: AsyncEngine | None = None
_engine_lock = threading.RLock()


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


# Cache token dùng chung: tự làm mới trước khi hết hạn (mặc định 120 giây).
_credential = CachedCredential(_fetch_credential)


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
        pool_pre_ping=True,  # phát hiện kết nối đã chết (idle 24h / tối đa 3 ngày)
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
