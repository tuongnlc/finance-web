"""Cache credential có thời hạn và tự động làm mới.

Nhiều credential của Databricks (đặc biệt là OAuth token) chỉ sống một thời
gian ngắn (token Lakebase là 1 giờ). Nếu không làm mới trước khi hết hạn,
ứng dụng sẽ mất kết nối. ``CachedCredential`` đóng gói pattern "cache + làm
mới trước khi hết hạn" để tái sử dụng cho mọi loại credential.
"""

from __future__ import annotations

import threading
import time
from typing import Callable

__all__ = ["CachedCredential", "DEFAULT_REFRESH_MARGIN_SECONDS"]

# Khoảng đệm mặc định (giây): làm mới credential trước khi thực sự hết hạn.
DEFAULT_REFRESH_MARGIN_SECONDS = 120


class CachedCredential:
    """Giữ một credential và tự làm mới khi sắp hết hạn.

    Class cache giá trị hiện tại và chỉ gọi lại hàm ``refresh`` khi chưa có
    giá trị hoặc khi credential sắp hết hạn. Cách này tránh việc gọi API sinh
    credential quá thường xuyên, mà vẫn đảm bảo giá trị trả về luôn còn hạn.

    Thread-safe: dùng ``threading.Lock`` nên an toàn với môi trường nhiều
    request đồng thời (FastAPI/uvicorn, worker threads...).

    Args:
        refresh: Hàm không tham số. Mỗi lần được gọi phải trả về tuple
            ``(value, expires_at)``:
                - ``value`` (``str``): giá trị credential (ví dụ token).
                - ``expires_at`` (``float``): Unix timestamp (giây) lúc
                  credential hết hạn.
        margin_seconds: Làm mới nếu còn ít hơn ngưỡng này là hết hạn.
            Mặc định :data:`DEFAULT_REFRESH_MARGIN_SECONDS` (120 giây).

    Example:
        >>> def fetch() -> tuple[str, float]:
        ...     return "token-abc", time.time() + 3600
        >>> credential = CachedCredential(fetch)
        >>> token = credential.get()  # luôn trả về token còn hạn
    """

    def __init__(
        self,
        refresh: Callable[[], tuple[str, float]],
        margin_seconds: int = DEFAULT_REFRESH_MARGIN_SECONDS,
    ) -> None:
        self._refresh = refresh
        self._margin = margin_seconds
        self._lock = threading.Lock()
        self._value: str | None = None
        self._expiry: float = 0.0

    def get(self) -> str:
        """Trả về credential còn hạn, tự làm mới nếu cần.

        Returns:
            Giá trị credential hiện tại (đảm bảo còn hạn ít nhất
            ``margin_seconds`` giây, hoặc vừa được làm mới).
        """
        with self._lock:
            if self._value is None or time.time() >= self._expiry - self._margin:
                self._value, self._expiry = self._refresh()
            return self._value
