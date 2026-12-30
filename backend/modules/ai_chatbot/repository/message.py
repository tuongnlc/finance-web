"""Truy vấn DB cho tin nhắn và ánh xạ sang domain entity.

Đây là tầng duy nhất biết tới ORM (SQLAlchemy). Ra khỏi tầng này chỉ còn
domain object, ORM không lọt lên service/router.
"""

from __future__ import annotations

import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..domain.message import ChatMessage
from ..models.message import Message


class MessageRepository:
    """Bọc các truy vấn trên bảng ``ai_chatbot.messages``."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, message: ChatMessage) -> ChatMessage:
        """Tạo một tin nhắn mới với ``id`` do client cung cấp."""
        row = Message(**vars(message))
        self._session.add(row)
        await self._session.flush()
        return _to_domain(row)

    async def get_by_id(self, message_id: uuid.UUID) -> ChatMessage | None:
        """Lấy tin nhắn theo ``id``; trả ``None`` nếu không có."""
        stmt = select(Message).where(Message.id == message_id)
        result = await self._session.execute(stmt)
        row = result.scalar_one_or_none()
        return _to_domain(row) if row is not None else None

    async def get_by_conversation_id(
        self, conversation_id: uuid.UUID
    ) -> list[ChatMessage]:
        """Lấy các tin nhắn của một ``conversation_id``, mới nhất trước."""
        stmt = (
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_timestamp.desc())
        )
        result = await self._session.execute(stmt)
        return [_to_domain(row) for row in result.scalars().all()]

    async def delete(self, message_id: uuid.UUID) -> int:
        """Xoá tin nhắn theo ``id``; trả về số dòng đã xoá."""
        stmt = delete(Message).where(Message.id == message_id)
        result = await self._session.execute(stmt)
        return result.rowcount

    async def commit(self) -> None:
        """Chốt transaction hiện tại (được gọi ở tầng service)."""
        await self._session.commit()


def _to_domain(row: Message) -> ChatMessage:
    """Ánh xạ row ORM -> domain entity."""
    return ChatMessage(
        id=row.id,
        conversation_id=row.conversation_id,
        space_id=row.space_id,
        user_id=row.user_id,
        created_timestamp=row.created_timestamp,
        message_url=row.message_url,
        status=row.status,
        content=row.content,
        created_at=row.created_at,
    )
