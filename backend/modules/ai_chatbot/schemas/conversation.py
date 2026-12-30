"""Pydantic schemas (DTO) cho cuộc trò chuyện."""

from __future__ import annotations

import uuid
from datetime import date

from pydantic import BaseModel, ConfigDict


class CreateConversationRequest(BaseModel):
    """Payload để tạo mới một cuộc trò chuyện.

    ``id`` bắt buộc (client sinh, không bao giờ ``None``); ``created_timestamp``
    và ``created_at`` do server sinh.
    """

    id: uuid.UUID
    space_id: str | None = None
    user_id: str | None = None
    status: str | None = None
    session_id: uuid.UUID | None = None
    title: str | None = None


class ConversationResponse(BaseModel):
    """Schema trả về cho cuộc trò chuyện (đọc từ domain/ORM object)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    space_id: str | None = None
    user_id: str | None = None
    created_timestamp: int | None = None
    status: str | None = None
    created_at: date | None = None
    session_id: uuid.UUID | None = None
    title: str | None = None
