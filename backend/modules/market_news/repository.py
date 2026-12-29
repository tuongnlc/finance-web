"""Truy vấn DB cho newspaper summary và ánh xạ sang domain entity.

Đây là tầng duy nhất biết tới ORM (SQLAlchemy). Ra khỏi tầng này chỉ còn
domain object, ORM không lọt lên service/router.
"""

from __future__ import annotations

from datetime import date

from sqlalchemy import Row, Text, cast, delete, select
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.ext.asyncio import AsyncSession

from .domain import NewspaperSummary
from .models import NewspaperTopicTagging

# Các field cho phép lọc trong list_by_field -> cột ORM tương ứng.
# ``publish_date`` không nằm ở đây; lọc theo ngày dùng list_by_date_range.
_FILTERABLE_COLUMNS = {
    "stock_analysis_type": NewspaperTopicTagging.stock_analysis_type,
    "stocks_mention": NewspaperTopicTagging.stocks_mention,
}

# Cột trả về cho các truy vấn list: bỏ ``newspaper_content`` (toàn văn bài báo,
# rất nặng) để không kéo dữ liệu lớn từ DB lên app.
_LIST_COLUMNS = (
    NewspaperTopicTagging.newspaper_url,
    NewspaperTopicTagging.newspaper_title,
    NewspaperTopicTagging.publish_date,
    NewspaperTopicTagging.stocks_mention,
    NewspaperTopicTagging.main_topic,
    NewspaperTopicTagging.person_mention,
    NewspaperTopicTagging.funds_mention,
    NewspaperTopicTagging.stock_analysis_type,
    NewspaperTopicTagging.newspaper_summary,
    NewspaperTopicTagging.sentiment_analysis,
)


class NewspaperSummaryRepository:
    """Bọc các truy vấn trên bảng ``market_news.newspaper_topic_tagging``."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_by_url(self, newspaper_url: str) -> list[NewspaperSummary]:
        """Lấy các bản ghi có ``newspaper_url`` khớp, mới nhất trước."""
        stmt = (
            select(*_LIST_COLUMNS)
            .where(NewspaperTopicTagging.newspaper_url == newspaper_url)
            .order_by(NewspaperTopicTagging.publish_date.desc())
        )
        result = await self._session.execute(stmt)
        return [_to_domain(row) for row in result.all()]

    async def list_by_field(
        self,
        field: str,
        value: str | date | list[str],
    ) -> list[NewspaperSummary]:
        """Lọc theo một field; ``value`` là list thì match JSONB chứa bất kỳ (``?|``)."""
        column = _FILTERABLE_COLUMNS[field]
        if isinstance(value, list):
            condition = column.op("?|")(cast(value, ARRAY(Text)))
        else:
            condition = column == value
        stmt = (
            select(*_LIST_COLUMNS)
            .where(condition)
            .order_by(NewspaperTopicTagging.publish_date.desc())
        )
        result = await self._session.execute(stmt)
        return [_to_domain(row) for row in result.all()]

    async def list_by_date_range(
        self,
        date_from: date | None,
        date_to: date | None,
        limit: int,
    ) -> list[NewspaperSummary]:
        """Lấy bản ghi theo khoảng ``publish_date`` (một phía có thể bỏ trống).

        Sắp xếp mới nhất trước và giới hạn ``limit`` bản ghi.
        """
        stmt = select(*_LIST_COLUMNS)
        if date_from is not None:
            stmt = stmt.where(NewspaperTopicTagging.publish_date >= date_from)
        if date_to is not None:
            stmt = stmt.where(NewspaperTopicTagging.publish_date <= date_to)
        stmt = stmt.order_by(NewspaperTopicTagging.publish_date.desc()).limit(limit)
        result = await self._session.execute(stmt)
        return [_to_domain(row) for row in result.all()]

    async def delete_by_url(self, newspaper_url: str) -> int:
        """Xoá các bản ghi có ``newspaper_url`` khớp; trả về số dòng đã xoá."""
        stmt = delete(NewspaperTopicTagging).where(
            NewspaperTopicTagging.newspaper_url == newspaper_url
        )
        result = await self._session.execute(stmt)
        return result.rowcount

    async def commit(self) -> None:
        """Chốt transaction hiện tại (được gọi ở tầng service)."""
        await self._session.commit()


def _to_domain(row: Row) -> NewspaperSummary:
    """Ánh xạ row (các cột trong ``_LIST_COLUMNS``) -> domain entity.

    ``newspaper_content`` không nằm trong ``_LIST_COLUMNS`` nên để ``None``
    (không kéo toàn văn bài báo từ DB).
    """
    return NewspaperSummary(
        newspaper_url=row.newspaper_url,
        newspaper_title=row.newspaper_title,
        publish_date=row.publish_date,
        newspaper_content=None,
        stocks_mention=row.stocks_mention,
        main_topic=row.main_topic,
        person_mention=row.person_mention,
        funds_mention=row.funds_mention,
        stock_analysis_type=row.stock_analysis_type,
        newspaper_summary=row.newspaper_summary,
        sentiment_analysis=row.sentiment_analysis,
    )
