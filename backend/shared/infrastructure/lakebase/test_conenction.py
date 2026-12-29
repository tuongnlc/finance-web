"""Script kiểm tra kết nối tới Lakebase Postgres (chỉ để test, không dùng trong app).

Cách chạy (từ thư mục ``backend/``):

    ./.venv/bin/python shared/infrastructure/lakebase/test_conenction.py

Script tự động:
    1. Nạp biến môi trường từ file ``.env`` ở gốc repo (không ghi đè biến đã có).
    2. Sinh OAuth token cho ``LAKEBASE_ENDPOINT`` (kiểm tra auth + endpoint path).
    3. Mở một kết nối tới Postgres và chạy ``SELECT version()``.

Xác thực local (bắt buộc dùng service principal):
    - Đặt ``DATABRICKS_HOST`` + ``DATABRICKS_CLIENT_ID`` + ``DATABRICKS_CLIENT_SECRET``
      (và ``PGUSER`` = application ID của SP đó). Script xác thực tường minh theo
      OAuth M2M, không dùng profile user của Databricks CLI.
"""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

# Đảm bảo import được các package `shared` và `utils` khi chạy script trực tiếp.
BACKEND_DIR = Path(__file__).resolve().parents[3]  # .../backend
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

REQUIRED_ENV = ("LAKEBASE_ENDPOINT", "PGHOST", "PGUSER")


def _load_env() -> None:
    """Nạp file ``.env`` ở gốc repo vào ``os.environ`` (không ghi đè biến đã có)."""
    env_path = BACKEND_DIR.parent / ".env"
    if not env_path.exists():
        print(f"[i] Không thấy {env_path}; dùng biến môi trường hiện có.")
        return
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))
    print(f"[i] Đã nạp biến môi trường từ {env_path}")


def _print_config() -> None:
    """In ra cấu hình kết nối (không có mật khẩu vì dùng OAuth token)."""
    print("[i] Cấu hình kết nối:")
    print(f"      LAKEBASE_ENDPOINT = {os.environ['LAKEBASE_ENDPOINT']}")
    print(f"      PGHOST            = {os.environ['PGHOST']}")
    print(f"      PGPORT            = {os.environ.get('PGPORT', '5432')}")
    print(f"      PGDATABASE        = {os.environ.get('PGDATABASE', 'databricks_postgres')}")
    print(f"      PGUSER            = {os.environ['PGUSER']}")


def _test_token() -> None:
    """Sinh OAuth token để kiểm tra auth + ``LAKEBASE_ENDPOINT`` (bước 1)."""
    from utils.databricks_client import get_workspace_client

    client = get_workspace_client()
    try:
        identity = client.current_user.me().user_name
    except Exception:  # noqa: BLE001 - chỉ để hiển thị, không bắt buộc
        identity = "(không xác định)"
    print(f"[1/2] Danh tính xác thực: {identity}  @  {client.config.host}")
    print(f"      (phải khớp PGUSER = {os.environ['PGUSER']})")

    credential = client.postgres.generate_database_credential(
        endpoint=os.environ["LAKEBASE_ENDPOINT"]
    )
    print(f"[1/2] Sinh OAuth token OK — hết hạn: {credential.expire_time}")


async def _test_connection() -> None:
    """Mở kết nối tới Postgres và chạy ``SELECT version()`` (bước 2)."""
    from sqlalchemy import text

    from shared.infrastructure.lakebase.engine import dispose_engine, get_engine

    try:
        async with get_engine().connect() as conn:
            user = (await conn.execute(text("SELECT current_user"))).scalar_one()
            version = (await conn.execute(text("SELECT version()"))).scalar_one()
        print(f"[2/2] Kết nối Postgres OK — current_user = {user}")
        print(f"      {version}")
    finally:
        await dispose_engine()


def main() -> int:
    """Chạy kiểm tra kết nối; trả về mã thoát 0 nếu thành công, 1 nếu lỗi."""
    _load_env()

    missing = [key for key in REQUIRED_ENV if not os.environ.get(key)]
    if missing:
        print(f"[x] Thiếu biến môi trường: {', '.join(missing)}")
        return 1

    if not os.environ.get("DATABRICKS_CLIENT_SECRET"):
        print(
            "[x] Thiếu DATABRICKS_CLIENT_SECRET — script xác thực bằng service "
            "principal, cần điền client secret của SP vào .env."
        )
        return 1

    _print_config()
    print()

    try:
        _test_token()
    except Exception as exc:  # noqa: BLE001 - script test, in mọi lỗi để debug
        print(f"[x] Sinh token THẤT BẠI: {type(exc).__name__}: {exc}")
        return 1

    try:
        asyncio.run(_test_connection())
    except Exception as exc:  # noqa: BLE001 - script test, in mọi lỗi để debug
        print(f"[x] Kết nối Postgres THẤT BẠI: {type(exc).__name__}: {exc}")
        return 1

    print("\n=> KẾT NỐI LAKEBASE THÀNH CÔNG")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
