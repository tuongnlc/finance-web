"""API endpoints cho market news."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status

from .dependencies import get_newspaper_summary_service
from .schemas import NewspaperSummaryResponse
from .service import NewspaperSummaryService

router = APIRouter(prefix="/api/market-news", tags=["market-news"])


@router.get(
    "/newspaper-summaries",
    response_model=list[NewspaperSummaryResponse],
    summary="Liệt kê newspaper summary theo URL",
)
async def list_newspaper_summaries_by_url(
    url: str = Query(..., description="newspaper_url cần lọc"),
    service: NewspaperSummaryService = Depends(get_newspaper_summary_service),
):
    """Trả về danh sách bản ghi có ``newspaper_url`` khớp ``url``."""
    return await service.list_by_url(url)


@router.get(
    "/newspaper-summaries/by-field",
    response_model=list[NewspaperSummaryResponse],
    summary="Liệt kê newspaper summary theo một field",
)
async def list_newspaper_summaries_by_field(
    field: str = Query(..., description="stock_analysis_type | stocks_mention"),
    value: list[str] = Query(..., description="Giá trị lọc; lặp lại nhiều lần khi field là list"),
    service: NewspaperSummaryService = Depends(get_newspaper_summary_service),
):
    """Lọc theo ``field``; field list (``stocks_mention``) khớp khi chứa bất kỳ ``value``."""
    try:
        return await service.list_by_field(field, value)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get(
    "/newspaper-summaries/by-date-range",
    response_model=list[NewspaperSummaryResponse],
    summary="Liệt kê newspaper summary theo khoảng publish_date",
)
async def list_newspaper_summaries_by_date_range(
    date_from: date | None = Query(None, description="publish_date >= date_from (YYYY-MM-DD)"),
    date_to: date | None = Query(None, description="publish_date <= date_to (YYYY-MM-DD)"),
    limit: int = Query(50, ge=1, le=200, description="Số bản ghi tối đa, mới nhất trước"),
    service: NewspaperSummaryService = Depends(get_newspaper_summary_service),
):
    """Lọc theo khoảng ``publish_date`` (một phía có thể bỏ trống), mới nhất trước."""
    return await service.list_by_date_range(date_from, date_to, limit)


@router.delete(
    "/newspaper-summaries",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Xoá newspaper summary theo URL",
)
async def delete_newspaper_summaries_by_url(
    url: str = Query(..., description="newspaper_url cần xoá"),
    service: NewspaperSummaryService = Depends(get_newspaper_summary_service),
) -> None:
    """Xoá các bản ghi có ``newspaper_url`` khớp ``url`` (idempotent)."""
    await service.delete_by_url(url)
