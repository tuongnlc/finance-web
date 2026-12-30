"""Business logic cho tin nhắn.

Service chỉ làm việc với domain object (``ChatMessage``); không biết gì tới
ORM/DB lẫn HTTP.
"""

from __future__ import annotations

import time
import uuid
from datetime import date

from ..domain.message import ChatMessage
from ..repository.message import MessageRepository


class MessageService:
    """Điều phối nghiệp vụ tin nhắn."""

    def __init__(self, repository: MessageRepository) -> None:
        self._repository = repository

    async def create_message(self, message: ChatMessage) -> ChatMessage:
        """Tạo tin nhắn mới.

        ``id`` bắt buộc (client sinh, không bao giờ ``None``);
        ``created_timestamp`` (Unix epoch milli-giây) và ``created_at`` (ngày)
        do server sinh.
        """
        message.created_timestamp = int(time.time() * 1000)
        message.created_at = date.today()
        created = await self._repository.create(message)
        await self._repository.commit()
        return created

    async def get_message_by_id(self, message_id: uuid.UUID) -> ChatMessage | None:
        """Trả về tin nhắn theo ``message_id`` (``None`` nếu không có)."""
        return await self._repository.get_by_id(message_id)

    async def get_messages_by_conversation_id(
        self, conversation_id: uuid.UUID
    ) -> list[ChatMessage]:
        """Trả về danh sách tin nhắn theo ``conversation_id``."""
        return await self._repository.get_by_conversation_id(conversation_id)

    async def delete_message(self, message_id: uuid.UUID) -> int:
        """Xoá tin nhắn theo ``message_id``; trả về số bản ghi đã xoá."""
        deleted = await self._repository.delete(message_id)
        await self._repository.commit()
        return deleted
