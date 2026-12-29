"""FastAPI dependencies cho module market_news.

Nối chuỗi session -> repository -> service để router chỉ cần ``Depends``.
"""

from __future__ import annotations

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from shared.infrastructure.lakebase.session import get_session

from .repository import NewspaperSummaryRepository
from .service import NewspaperSummaryService


def get_newspaper_summary_repository(
    session: AsyncSession = Depends(get_session),
) -> NewspaperSummaryRepository:
    return NewspaperSummaryRepository(session)


def get_newspaper_summary_service(
    repository: NewspaperSummaryRepository = Depends(get_newspaper_summary_repository),
) -> NewspaperSummaryService:
    return NewspaperSummaryService(repository)
