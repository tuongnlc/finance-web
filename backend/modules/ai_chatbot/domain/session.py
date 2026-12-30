"""Domain entity cho phiên chat (bảng ``ai_chatbot.session_postgresql``).

Thuần Python — không phụ thuộc SQLAlchemy (DB) lẫn FastAPI/Pydantic (HTTP).
Đây là đối tượng nghiệp vụ mà service làm việc và trả về.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass


@dataclass
class ChatSession:
    """Một phiên chat (biểu diễn nghiệp vụ)."""

    id: uuid.UUID
    created_timestamp: int
    conversation_id: uuid.UUID
