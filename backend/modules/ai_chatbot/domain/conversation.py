"""Domain entity cho cuộc trò chuyện (bảng ``ai_chatbot.conversation``).

Thuần Python — không phụ thuộc SQLAlchemy (DB) lẫn FastAPI/Pydantic (HTTP).
Đây là đối tượng nghiệp vụ mà service làm việc và trả về.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import date


@dataclass
class ChatConversation:
    """Một cuộc trò chuyện (biểu diễn nghiệp vụ)."""

    id: uuid.UUID
    space_id: str | None = None
    user_id: str | None = None
    created_timestamp: int | None = None
    status: str | None = None
    created_at: date | None = None
    session_id: uuid.UUID | None = None
    title: str | None = None
