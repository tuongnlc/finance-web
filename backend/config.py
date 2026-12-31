"""Cấu hình dùng chung cho backend.

``get_gcp_key()`` trả về GCP key (dùng cho LiteLLM/Gemini). Key được đọc từ
biến môi trường ``GCP_KEY`` — nguồn giá trị khác nhau tùy môi trường:

- Local: nạp từ file ``.env`` (qua ``load_dotenv``) hoặc biến môi trường sẵn có.
- Databricks Apps: ``app.yaml`` khai báo ``GCP_KEY: valueFrom: gcp_key`` nên nền
  tảng tự bơm secret vào biến môi trường khi chạy.
"""

from __future__ import annotations

import functools
import os

from dotenv import load_dotenv

__all__ = ["get_gcp_key"]

GCP_KEY_ENV_VAR = "GCP_KEY"


@functools.lru_cache(maxsize=1)
def get_gcp_key() -> str:
    """Trả về GCP key (cache lại sau lần đọc đầu tiên).

    Returns:
        Giá trị của biến môi trường ``GCP_KEY``.

    Raises:
        RuntimeError: Chưa cấu hình ``GCP_KEY`` ở cả local lẫn Databricks Apps.
    """
    load_dotenv()
    key = os.environ.get(GCP_KEY_ENV_VAR)
    if not key:
        raise RuntimeError(
            "Thiếu GCP_KEY: đặt trong .env khi chạy local, hoặc khai báo secret "
            "(valueFrom: gcp_key) trong app.yaml khi chạy trên Databricks Apps."
        )
    return key
