"""Pydantic schemas (DTO) cho tin nhắn."""

from __future__ import annotations

import uuid
from datetime import date

from pydantic import BaseModel, ConfigDict


class CreateMessageRequest(BaseModel):
    """Payload để tạo mới một tin nhắn.

    ``id`` bắt buộc (client sinh, không bao giờ ``None``); ``created_timestamp``
    và ``created_at`` do server sinh.
    """

    id: uuid.UUID
    conversation_id: uuid.UUID
    space_id: str | None = None
    user_id: str | None = None
    message_url: str | None = None
    status: str | None = None
    content: str | None = None


class MessageResponse(BaseModel):
    """Schema trả về cho tin nhắn (đọc từ domain/ORM object)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    conversation_id: uuid.UUID
    space_id: str | None = None
    user_id: str | None = None
    created_timestamp: int | None = None
    message_url: str | None = None
    status: str | None = None
    content: str | None = None
    created_at: date | None = None
