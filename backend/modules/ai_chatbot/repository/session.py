"""Truy vấn DB cho phiên chat và ánh xạ sang domain entity.

Đây là tầng duy nhất biết tới ORM (SQLAlchemy). Ra khỏi tầng này chỉ còn
domain object, ORM không lọt lên service/router.
"""

from __future__ import annotations

import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..domain.session import ChatSession
from ..models.session import SessionPostgresql


class SessionRepository:
    """Bọc các truy vấn trên bảng ``ai_chatbot.session_postgresql``."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(
        self,
        conversation_id: uuid.UUID,
        created_timestamp: int,
        session_id: uuid.UUID,
    ) -> ChatSession:
        """Tạo một phiên chat mới với ``id`` (``session_id``) do client cung cấp."""
        row = SessionPostgresql(
            id=session_id,
            conversation_id=conversation_id,
            created_timestamp=created_timestamp,
        )
        self._session.add(row)
        await self._session.flush()
        return _to_domain(row)

    async def get_by_id(self, session_id: uuid.UUID) -> ChatSession | None:
        """Lấy phiên chat theo ``id``; trả ``None`` nếu không có."""
        stmt = select(SessionPostgresql).where(SessionPostgresql.id == session_id)
        result = await self._session.execute(stmt)
        row = result.scalar_one_or_none()
        return _to_domain(row) if row is not None else None

    async def get_by_conversation_id(
        self, conversation_id: uuid.UUID
    ) -> list[ChatSession]:
        """Lấy các phiên chat của một ``conversation_id``, mới nhất trước."""
        stmt = (
            select(SessionPostgresql)
            .where(SessionPostgresql.conversation_id == conversation_id)
            .order_by(SessionPostgresql.created_timestamp.desc())
        )
        result = await self._session.execute(stmt)
        return [_to_domain(row) for row in result.scalars().all()]

    async def delete(self, session_id: uuid.UUID) -> int:
        """Xoá phiên chat theo ``id``; trả về số dòng đã xoá."""
        stmt = delete(SessionPostgresql).where(SessionPostgresql.id == session_id)
        result = await self._session.execute(stmt)
        return result.rowcount

    async def commit(self) -> None:
        """Chốt transaction hiện tại (được gọi ở tầng service)."""
        await self._session.commit()


def _to_domain(row: SessionPostgresql) -> ChatSession:
    """Ánh xạ row ORM -> domain entity."""
    return ChatSession(
        id=row.id,
        created_timestamp=row.created_timestamp,
        conversation_id=row.conversation_id,
    )
