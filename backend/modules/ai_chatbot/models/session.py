"""ORM model cho bảng ``ai_chatbot.chat_session``."""

from __future__ import annotations

import uuid

from sqlalchemy import BigInteger, text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Base dùng chung cho các ORM model của module ai_chatbot."""


class SessionPostgresql(Base):
    """Một phiên chat.

    ``id`` do client cung cấp; ``created_timestamp`` là Unix timestamp dạng bigint.
    """

    __tablename__ = "chat_session"
    __table_args__ = {"schema": "ai_chatbot"}

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    created_timestamp: Mapped[int] = mapped_column(BigInteger, nullable=False)
    conversation_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), nullable=False
    )
