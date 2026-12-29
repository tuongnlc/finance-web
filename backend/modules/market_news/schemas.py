"""Pydantic schemas (DTO) cho newspaper summary."""

from __future__ import annotations

from datetime import date
from typing import Optional

from pydantic import BaseModel, ConfigDict


class CreateNewspaperSummaryRequest(BaseModel):
    """Payload để tạo mới một newspaper summary."""

    newspaper_title: str
    newspaper_url: str
    publish_date: Optional[date] = None
    newspaper_content: str
    stocks_mention: Optional[list[str]] = None
    main_topic: Optional[list[str]] = None
    person_mention: Optional[list[str]] = None
    funds_mention: Optional[list[str]] = None
    stock_analysis_type: Optional[str] = None
    newspaper_summary: Optional[str] = None
    sentiment_analysis: Optional[str] = None


class NewspaperSummaryResponse(BaseModel):
    """Schema trả về cho newspaper summary (đọc từ ORM object)."""

    model_config = ConfigDict(from_attributes=True)

    newspaper_url: str
    newspaper_title: str | None = None
    publish_date: date | None = None
    stocks_mention: list[str] | None = None
    main_topic: list[str] | None = None
    person_mention: list[str] | None = None
    funds_mention: list[str] | None = None
    stock_analysis_type: str | None = None
    newspaper_summary: str | None = None
    sentiment_analysis: str | None = None
