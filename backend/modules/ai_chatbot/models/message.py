"""ORM model cho bảng ``ai_chatbot.messages``."""

from __future__ import annotations

import uuid
from datetime import date

from sqlalchemy import BigInteger, Date, String, text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from .session import Base  # dùng chung Base với các ORM model khác trong module


class Message(Base):
    """Một tin nhắn.

    ``id`` do client cung cấp; ``created_timestamp`` là Unix timestamp dạng bigint.
    """

    __tablename__ = "messages"
    __table_args__ = {"schema": "ai_chatbot"}

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    space_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    conversation_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), nullable=False
    )
    user_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_timestamp: Mapped[int] = mapped_column(BigInteger, nullable=False)
    message_url: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[str | None] = mapped_column(String(255), nullable=True)
    content: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[date | None] = mapped_column(Date, nullable=True)
