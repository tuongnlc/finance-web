"""Domain entity cho newspaper summary.

Thuần Python — không phụ thuộc SQLAlchemy (DB) lẫn FastAPI/Pydantic (HTTP).
Đây là đối tượng nghiệp vụ mà service làm việc và trả về.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass
class NewspaperSummary:
    """Một bài báo đã được gắn nhãn chủ đề (biểu diễn nghiệp vụ)."""

    newspaper_url: str
    newspaper_title: str | None = None
    publish_date: date | None = None
    newspaper_content: str | None = None
    stocks_mention: list[str] | None = None
    main_topic: list[str] | None = None
    person_mention: list[str] | None = None
    funds_mention: list[str] | None = None
    stock_analysis_type: str | None = None
    newspaper_summary: str | None = None
    sentiment_analysis: str | None = None
