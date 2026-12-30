"""API endpoints cho chatbot (quản lý phiên chat)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status

from ..dependencies import get_session_service
from ..schemas.session import ChatSessionResponse, CreateSessionRequest
from ..service.session import SessionService

router = APIRouter(prefix="/api/chatbot", tags=["chatbot-session"])


@router.post(
    "/sessions",
    response_model=ChatSessionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Tạo một phiên chat mới",
)
async def create_session(
    payload: CreateSessionRequest,
    service: SessionService = Depends(get_session_service),
):
    """Tạo phiên chat mới; ``id`` do client cung cấp, trả về phiên vừa tạo."""
    return await service.create_session(payload.conversation_id, payload.id)


@router.get(
    "/sessions/{session_id}",
    response_model=ChatSessionResponse,
    summary="Lấy một phiên chat theo id",
)
async def get_session_by_id(
    session_id: uuid.UUID,
    service: SessionService = Depends(get_session_service),
):
    """Trả về phiên chat theo ``session_id``; 404 nếu không tồn tại."""
    chat_session = await service.get_session_by_id(session_id)
    if chat_session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy phiên chat.",
        )
    return chat_session


@router.get(
    "/sessions",
    response_model=list[ChatSessionResponse],
    summary="Liệt kê phiên chat theo conversation_id",
)
async def get_sessions_by_conversation_id(
    conversation_id: uuid.UUID = Query(..., description="conversation_id cần lọc"),
    service: SessionService = Depends(get_session_service),
):
    """Trả về danh sách phiên chat có ``conversation_id`` khớp, mới nhất trước."""
    return await service.get_session_by_conversation_id(conversation_id)


@router.delete(
    "/sessions/{session_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Xoá một phiên chat theo id",
)
async def delete_session(
    session_id: uuid.UUID,
    service: SessionService = Depends(get_session_service),
) -> None:
    """Xoá phiên chat theo ``session_id`` (idempotent)."""
    await service.delete_session(session_id)
