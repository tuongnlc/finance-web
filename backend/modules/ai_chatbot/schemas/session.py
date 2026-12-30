"""Pydantic schemas (DTO) cho phiên chat."""

from __future__ import annotations

import uuid

from pydantic import BaseModel, ConfigDict


class CreateSessionRequest(BaseModel):
    """Payload để tạo mới một phiên chat.

    ``id`` bắt buộc (client sinh, không bao giờ ``None``); ``created_timestamp``
    do server sinh.
    """

    id: uuid.UUID
    conversation_id: uuid.UUID


class ChatSessionResponse(BaseModel):
    """Schema trả về cho phiên chat (đọc từ domain/ORM object)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_timestamp: int
    conversation_id: uuid.UUID
