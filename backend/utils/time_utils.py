"""Tiện ích chuyển đổi thời gian dùng chung.

Module này gom các hàm thuần (pure) xử lý thời gian, không phụ thuộc vào
bất kỳ dịch vụ nào, nên có thể tái sử dụng ở mọi nơi trong backend.
"""

from __future__ import annotations

import time

__all__ = ["to_epoch"]


def to_epoch(expire_time: object) -> float:
    """Chuẩn hoá một mốc thời gian hết hạn về Unix timestamp (giây).

    Hàm này chấp nhận nhiều kiểu dữ liệu khác nhau để tránh phải xử lý thủ
    công ở nơi gọi. Quan trọng nhất: ``credential.expire_time`` của Databricks
    SDK là ``google.protobuf.timestamp_pb2.Timestamp`` (KHÔNG phải
    ``datetime``), nên phải đọc bằng ``ToSeconds()``.

    Args:
        expire_time: Mốc thời gian hết hạn, có thể là:
            - ``int`` / ``float``: đã là Unix timestamp (giây).
            - ``google.protobuf.timestamp_pb2.Timestamp``: có method ``ToSeconds()``.
            - ``datetime.datetime``: có method ``.timestamp()``.

    Returns:
        Unix timestamp (giây) dạng ``float``.

    Note:
        Nếu không nhận dạng được ``expire_time``, hàm giả định credential
        còn sống 1 giờ kể từ thời điểm gọi (an toàn cho token Databricks).
    """
    if isinstance(expire_time, (int, float)):
        return float(expire_time)
    # google.protobuf Timestamp (kiểu thực tế Databricks SDK trả về).
    to_seconds = getattr(expire_time, "ToSeconds", None)
    if callable(to_seconds):
        return float(to_seconds())
    # datetime.datetime.
    timestamp = getattr(expire_time, "timestamp", None)
    if callable(timestamp):
        return timestamp()
    # Không đọc được thời điểm hết hạn -> giả định còn 1 giờ.
    return time.time() + 3600
