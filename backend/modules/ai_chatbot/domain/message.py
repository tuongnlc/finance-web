"""Domain entity cho tin nhắn (bảng ``ai_chatbot.messages``).

Thuần Python — không phụ thuộc SQLAlchemy (DB) lẫn FastAPI/Pydantic (HTTP).
Đây là đối tượng nghiệp vụ mà service làm việc và trả về.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import date


@dataclass
class ChatMessage:
    """Một tin nhắn (biểu diễn nghiệp vụ)."""

    id: uuid.UUID
    conversation_id: uuid.UUID
    space_id: str | None = None
    user_id: str | None = None
    created_timestamp: int | None = None
    message_url: str | None = None
    status: str | None = None
    content: str | None = None
    created_at: date | None = None
