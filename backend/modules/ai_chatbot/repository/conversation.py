"""Truy vấn DB cho cuộc trò chuyện và ánh xạ sang domain entity.

Đây là tầng duy nhất biết tới ORM (SQLAlchemy). Ra khỏi tầng này chỉ còn
domain object, ORM không lọt lên service/router.
"""

from __future__ import annotations

import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..domain.conversation import ChatConversation
from ..models.conversation import Conversation


class ConversationRepository:
    """Bọc các truy vấn trên bảng ``ai_chatbot.conversation``."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, conversation: ChatConversation) -> ChatConversation:
        """Tạo một cuộc trò chuyện mới với ``id`` do client cung cấp."""
        row = Conversation(**vars(conversation))
        self._session.add(row)
        await self._session.flush()
        return _to_domain(row)

    async def get_by_id(self, conversation_id: uuid.UUID) -> ChatConversation | None:
        """Lấy cuộc trò chuyện theo ``id``; trả ``None`` nếu không có."""
        stmt = select(Conversation).where(Conversation.id == conversation_id)
        result = await self._session.execute(stmt)
        row = result.scalar_one_or_none()
        return _to_domain(row) if row is not None else None

    async def get_by_user_id(self, user_id: str) -> list[ChatConversation]:
        """Lấy các cuộc trò chuyện của một ``user_id``, mới nhất trước."""
        stmt = (
            select(Conversation)
            .where(Conversation.user_id == user_id)
            .order_by(Conversation.created_timestamp.desc())
        )
        result = await self._session.execute(stmt)
        return [_to_domain(row) for row in result.scalars().all()]

    async def delete(self, conversation_id: uuid.UUID) -> int:
        """Xoá cuộc trò chuyện theo ``id``; trả về số dòng đã xoá."""
        stmt = delete(Conversation).where(Conversation.id == conversation_id)
        result = await self._session.execute(stmt)
        return result.rowcount

    async def commit(self) -> None:
        """Chốt transaction hiện tại (được gọi ở tầng service)."""
        await self._session.commit()


def _to_domain(row: Conversation) -> ChatConversation:
    """Ánh xạ row ORM -> domain entity."""
    return ChatConversation(
        id=row.id,
        space_id=row.space_id,
        user_id=row.user_id,
        created_timestamp=row.created_timestamp,
        status=row.status,
        created_at=row.created_at,
        session_id=row.session_id,
        title=row.title,
    )
