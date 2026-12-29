"""Singleton truy cập Databricks SDK ``WorkspaceClient``.

``WorkspaceClient`` có thể tái sử dụng cho mọi API Databricks (SQL warehouse,
jobs, secrets, Lakebase...). Tạo một instance dùng chung giúp tránh khởi tạo
lại nhiều lần và giữ nguyên cấu hình xác thực trong toàn bộ ứng dụng.

Xác thực (LUÔN dùng service principal):
    - Local: đặt ``DATABRICKS_HOST`` + ``DATABRICKS_CLIENT_ID`` +
      ``DATABRICKS_CLIENT_SECRET`` (OAuth M2M). Client được tạo tường minh với
      ``auth_type="oauth-m2m"`` nên KHÔNG bao giờ rơi về profile user của
      Databricks CLI.
    - Trên Databricks Apps: không cần set gì, SDK tự dùng service principal
      của app.
"""

from __future__ import annotations

import os
import threading

from databricks.sdk import WorkspaceClient
from databricks.sdk.config import Config

__all__ = ["get_workspace_client"]

_client: WorkspaceClient | None = None
_lock = threading.Lock()


def _build_client() -> WorkspaceClient:
    """Tạo ``WorkspaceClient`` xác thực bằng service principal.

    Nếu có ``DATABRICKS_CLIENT_ID`` + ``DATABRICKS_CLIENT_SECRET`` (chạy local)
    thì tạo client tường minh theo OAuth M2M. Ngược lại (Databricks Apps) để
    SDK tự lấy service principal của app.

    Returns:
        Instance ``WorkspaceClient`` đã cấu hình xác thực.
    """
    client_id = os.environ.get("DATABRICKS_CLIENT_ID")
    client_secret = os.environ.get("DATABRICKS_CLIENT_SECRET")
    if client_id and client_secret:
        return WorkspaceClient(
            config=Config(
                host=os.environ.get("DATABRICKS_HOST"),
                client_id=client_id,
                client_secret=client_secret,
                auth_type="oauth-m2m",
            )
        )
    return WorkspaceClient()


def get_workspace_client() -> WorkspaceClient:
    """Trả về ``WorkspaceClient`` dùng chung (khởi tạo một lần, thread-safe).

    Returns:
        Instance ``WorkspaceClient`` duy nhất cho toàn ứng dụng, xác thực bằng
        service principal. Instance được tạo lazy ở lần gọi đầu tiên và tái sử
        dụng cho các lần sau.
    """
    global _client
    if _client is None:
        with _lock:
            if _client is None:
                _client = _build_client()
    return _client
