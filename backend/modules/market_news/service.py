"""Business logic cho newspaper summary.

Service chỉ làm việc với domain object (``NewspaperSummary``); không biết gì
tới ORM/DB lẫn HTTP.
"""

from __future__ import annotations

from datetime import date

from .domain import NewspaperSummary
from .repository import NewspaperSummaryRepository

# Field được phép lọc qua list_by_field, phân theo kiểu giá trị.
_TEXT_FIELDS = frozenset({"stock_analysis_type"})
_ARRAY_FIELDS = frozenset({"stocks_mention"})


class NewspaperSummaryService:
    """Điều phối nghiệp vụ newspaper summary."""

    def __init__(self, repository: NewspaperSummaryRepository) -> None:
        self._repository = repository

    async def list_by_url(self, newspaper_url: str) -> list[NewspaperSummary]:
        """Trả về danh sách newspaper summary (domain) theo ``newspaper_url``."""
        return await self._repository.list_by_url(newspaper_url)

    async def delete_by_url(self, newspaper_url: str) -> int:
        """Xoá newspaper summary theo ``newspaper_url``; trả về số bản ghi đã xoá."""
        deleted = await self._repository.delete_by_url(newspaper_url)
        await self._repository.commit()
        return deleted

    async def list_by_field(self, field: str, values: list[str]) -> list[NewspaperSummary]:
        """Lọc newspaper summary theo một field.

        ``values`` là chuỗi thô từ query; service chuyển kiểu tùy ``field``:
        text (``stock_analysis_type``) hoặc list (``stocks_mention`` -- khớp khi
        chứa bất kỳ giá trị nào).

        Raises:
            ValueError: field không hỗ trợ hoặc thiếu giá trị.
        """
        if not values:
            raise ValueError("Thiếu giá trị 'value'.")
        if field in _ARRAY_FIELDS:
            return await self._repository.list_by_field(field, values)
        if field in _TEXT_FIELDS:
            return await self._repository.list_by_field(field, values[0])
        raise ValueError(f"Field không được hỗ trợ: {field!r}")

    async def list_by_date_range(
        self,
        date_from: date | None,
        date_to: date | None,
        limit: int,
    ) -> list[NewspaperSummary]:
        """Trả về bản ghi trong khoảng ``publish_date`` (một phía có thể bỏ trống)."""
        return await self._repository.list_by_date_range(date_from, date_to, limit)
