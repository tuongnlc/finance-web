"""Business logic cho phiên chat.

Service chỉ làm việc với domain object (``ChatSession``); không biết gì tới
ORM/DB lẫn HTTP.
"""

from __future__ import annotations

import time
import uuid

from ..domain.session import ChatSession
from ..repository.session import SessionRepository


class SessionService:
    """Điều phối nghiệp vụ phiên chat."""

    def __init__(self, repository: SessionRepository) -> None:
        self._repository = repository

    async def create_session(
        self, conversation_id: uuid.UUID, session_id: uuid.UUID
    ) -> ChatSession:
        """Tạo phiên chat mới.

        ``session_id`` bắt buộc (client sinh, không bao giờ ``None``);
        ``created_timestamp`` do server sinh (Unix epoch milli-giây).
        """
        created_timestamp = int(time.time() * 1000)
        chat_session = await self._repository.create(
            conversation_id, created_timestamp, session_id
        )
        await self._repository.commit()
        return chat_session

    async def get_session_by_id(self, session_id: uuid.UUID) -> ChatSession | None:
        """Trả về phiên chat theo ``session_id`` (``None`` nếu không có)."""
        return await self._repository.get_by_id(session_id)

    async def get_session_by_conversation_id(
        self, conversation_id: uuid.UUID
    ) -> list[ChatSession]:
        """Trả về danh sách phiên chat theo ``conversation_id``."""
        return await self._repository.get_by_conversation_id(conversation_id)

    async def delete_session(self, session_id: uuid.UUID) -> int:
        """Xoá phiên chat theo ``session_id``; trả về số bản ghi đã xoá."""
        deleted = await self._repository.delete(session_id)
        await self._repository.commit()
        return deleted
