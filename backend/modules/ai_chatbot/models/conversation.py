"""ORM model cho bảng ``ai_chatbot.conversation``."""

from __future__ import annotations

import uuid
from datetime import date

from sqlalchemy import BigInteger, Date, String, text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from .session import Base  # dùng chung Base với các ORM model khác trong module


class Conversation(Base):
    """Một cuộc trò chuyện.

    ``id`` do client cung cấp; ``created_timestamp`` là Unix timestamp dạng bigint.
    """

    __tablename__ = "conversation"
    __table_args__ = {"schema": "ai_chatbot"}

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    space_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    user_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_timestamp: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    status: Mapped[str | None] = mapped_column(String(50), nullable=True)
    created_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    session_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), nullable=True
    )
    title: Mapped[str | None] = mapped_column(String(255), nullable=True)
