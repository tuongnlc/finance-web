"""FastAPI dependencies cho module ai_chatbot.

Nối chuỗi session -> repository -> service để router chỉ cần ``Depends``.
"""

from __future__ import annotations

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from shared.infrastructure.lakebase.session import get_session

from .repository.conversation import ConversationRepository
from .repository.message import MessageRepository
from .repository.session import SessionRepository
from .service.conversation import ConversationService
from .service.message import MessageService
from .service.session import SessionService


def get_conversation_repository(
    session: AsyncSession = Depends(get_session),
) -> ConversationRepository:
    return ConversationRepository(session)


def get_conversation_service(
    repository: ConversationRepository = Depends(get_conversation_repository),
) -> ConversationService:
    return ConversationService(repository)


def get_session_repository(
    session: AsyncSession = Depends(get_session),
) -> SessionRepository:
    return SessionRepository(session)


def get_session_service(
    repository: SessionRepository = Depends(get_session_repository),
) -> SessionService:
    return SessionService(repository)


def get_message_repository(
    session: AsyncSession = Depends(get_session),
) -> MessageRepository:
    return MessageRepository(session)


def get_message_service(
    repository: MessageRepository = Depends(get_message_repository),
) -> MessageService:
    return MessageService(repository)
