"""API endpoints cho chatbot (quản lý tin nhắn)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status

from ..dependencies import get_message_service
from ..domain.message import ChatMessage
from ..schemas.message import CreateMessageRequest, MessageResponse
from ..service.message import MessageService

router = APIRouter(prefix="/api/chatbot", tags=["chatbot-message"])


@router.post(
    "/messages",
    response_model=MessageResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Tạo một tin nhắn mới",
)
async def create_message(
    payload: CreateMessageRequest,
    service: MessageService = Depends(get_message_service),
):
    """Tạo tin nhắn mới; ``id`` do client cung cấp, trả về tin nhắn vừa tạo."""
    message = ChatMessage(
        id=payload.id,
        conversation_id=payload.conversation_id,
        space_id=payload.space_id,
        user_id=payload.user_id,
        message_url=payload.message_url,
        status=payload.status,
        content=payload.content,
    )
    return await service.create_message(message)


@router.get(
    "/messages/{message_id}",
    response_model=MessageResponse,
    summary="Lấy một tin nhắn theo id",
)
async def get_message_by_id(
    message_id: uuid.UUID,
    service: MessageService = Depends(get_message_service),
):
    """Trả về tin nhắn theo ``message_id``; 404 nếu không tồn tại."""
    message = await service.get_message_by_id(message_id)
    if message is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy tin nhắn.",
        )
    return message


@router.get(
    "/messages",
    response_model=list[MessageResponse],
    summary="Liệt kê tin nhắn theo conversation_id",
)
async def get_messages_by_conversation_id(
    conversation_id: uuid.UUID = Query(..., description="conversation_id cần lọc"),
    service: MessageService = Depends(get_message_service),
):
    """Trả về danh sách tin nhắn có ``conversation_id`` khớp, mới nhất trước."""
    return await service.get_messages_by_conversation_id(conversation_id)


@router.delete(
    "/messages/{message_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Xoá một tin nhắn theo id",
)
async def delete_message(
    message_id: uuid.UUID,
    service: MessageService = Depends(get_message_service),
) -> None:
    """Xoá tin nhắn theo ``message_id`` (idempotent)."""
    await service.delete_message(message_id)
