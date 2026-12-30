"""Business logic cho cuộc trò chuyện.

Service chỉ làm việc với domain object (``ChatConversation``); không biết gì tới
ORM/DB lẫn HTTP.
"""

from __future__ import annotations

import time
import uuid
from datetime import date

from ..domain.conversation import ChatConversation
from ..repository.conversation import ConversationRepository


class ConversationService:
    """Điều phối nghiệp vụ cuộc trò chuyện."""

    def __init__(self, repository: ConversationRepository) -> None:
        self._repository = repository

    async def create_conversation(
        self, conversation: ChatConversation
    ) -> ChatConversation:
        """Tạo cuộc trò chuyện mới.

        ``id`` bắt buộc (client sinh, không bao giờ ``None``);
        ``created_timestamp`` (Unix epoch milli-giây) và ``created_at`` (ngày)
        do server sinh.
        """
        conversation.created_timestamp = int(time.time() * 1000)
        conversation.created_at = date.today()
        created = await self._repository.create(conversation)
        await self._repository.commit()
        return created

    async def get_conversation_by_id(
        self, conversation_id: uuid.UUID
    ) -> ChatConversation | None:
        """Trả về cuộc trò chuyện theo ``conversation_id`` (``None`` nếu không có)."""
        return await self._repository.get_by_id(conversation_id)

    async def get_conversations_by_user_id(
        self, user_id: str
    ) -> list[ChatConversation]:
        """Trả về danh sách cuộc trò chuyện theo ``user_id``."""
        return await self._repository.get_by_user_id(user_id)

    async def delete_conversation(self, conversation_id: uuid.UUID) -> int:
        """Xoá cuộc trò chuyện theo ``conversation_id``; trả về số bản ghi đã xoá."""
        deleted = await self._repository.delete(conversation_id)
        await self._repository.commit()
        return deleted
