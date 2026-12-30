"""API endpoints cho chatbot (quản lý cuộc trò chuyện)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status

from ..dependencies import get_conversation_service
from ..domain.conversation import ChatConversation
from ..schemas.conversation import ConversationResponse, CreateConversationRequest
from ..service.conversation import ConversationService

router = APIRouter(prefix="/api/chatbot", tags=["chatbot-conversation"])


@router.post(
    "/conversations",
    response_model=ConversationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Tạo một cuộc trò chuyện mới",
)
async def create_conversation(
    payload: CreateConversationRequest,
    service: ConversationService = Depends(get_conversation_service),
):
    """Tạo cuộc trò chuyện mới; ``id`` do client cấp, trả về bản ghi vừa tạo."""
    conversation = ChatConversation(**payload.model_dump())
    return await service.create_conversation(conversation)


@router.get(
    "/conversations/{conversation_id}",
    response_model=ConversationResponse,
    summary="Lấy một cuộc trò chuyện theo id",
)
async def get_conversation_by_id(
    conversation_id: uuid.UUID,
    service: ConversationService = Depends(get_conversation_service),
):
    """Trả về cuộc trò chuyện theo ``conversation_id``; 404 nếu không tồn tại."""
    conversation = await service.get_conversation_by_id(conversation_id)
    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy cuộc trò chuyện.",
        )
    return conversation


@router.get(
    "/conversations",
    response_model=list[ConversationResponse],
    summary="Liệt kê cuộc trò chuyện theo user_id",
)
async def get_conversations_by_user_id(
    user_id: str = Query(..., description="user_id cần lọc"),
    service: ConversationService = Depends(get_conversation_service),
):
    """Trả về danh sách cuộc trò chuyện có ``user_id`` khớp, mới nhất trước."""
    return await service.get_conversations_by_user_id(user_id)


@router.delete(
    "/conversations/{conversation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Xoá một cuộc trò chuyện theo id",
)
async def delete_conversation(
    conversation_id: uuid.UUID,
    service: ConversationService = Depends(get_conversation_service),
) -> None:
    """Xoá cuộc trò chuyện theo ``conversation_id`` (idempotent)."""
    await service.delete_conversation(conversation_id)
