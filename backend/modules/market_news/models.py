"""ORM model cho bảng ``market_news.newspaper_topic_tagging``."""

from __future__ import annotations

from datetime import date

from sqlalchemy import Date, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Base dùng chung cho mọi ORM model của backend."""


class NewspaperTopicTagging(Base):
    """Một bài báo đã được gắn nhãn chủ đề.

    Khóa chính là ``newspaper_url`` (mỗi URL chỉ có tối đa một bản ghi).
    """

    __tablename__ = "newspaper_topic_tagging"
    __table_args__ = {"schema": "market_news"}

    newspaper_url: Mapped[str] = mapped_column(Text, primary_key=True)
    newspaper_title: Mapped[str | None] = mapped_column(Text)
    publish_date: Mapped[date | None] = mapped_column(Date)
    newspaper_content: Mapped[str | None] = mapped_column(Text)
    stocks_mention: Mapped[list[str] | None] = mapped_column(JSONB)
    main_topic: Mapped[list[str] | None] = mapped_column(JSONB)
    person_mention: Mapped[list[str] | None] = mapped_column(JSONB)
    funds_mention: Mapped[list[str] | None] = mapped_column(JSONB)
    newspaper_summary: Mapped[str | None] = mapped_column(Text)
    sentiment_analysis: Mapped[str | None] = mapped_column(Text)
    stock_analysis_type: Mapped[str | None] = mapped_column(Text)
