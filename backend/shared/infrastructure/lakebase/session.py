"""Quản lý SQLAlchemy AsyncSession cho Lakebase Postgres.

Tách riêng khỏi ``engine`` để tầng truy vấn (repository/service) chỉ cần phụ
thuộc vào session. Session factory được cache lại và tự "gắn lại" nếu Engine
bên dưới bị tạo mới (ví dụ sau khi gọi
:func:`~shared.infrastructure.lakebase.engine.dispose_engine`).
"""

from __future__ import annotations

import threading
from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from shared.infrastructure.lakebase.engine import get_engine

__all__ = ["get_session"]

_session_factory: async_sessionmaker[AsyncSession] | None = None
_bound_engine: AsyncEngine | None = None
_session_lock = threading.Lock()


def _get_session_factory() -> async_sessionmaker[AsyncSession]:
    """Trả về session factory gắn với Engine hiện tại (khởi tạo lazy).

    Nếu Engine đã bị tạo lại (tham chiếu khác trước), factory được làm mới để
    luôn trỏ đúng Engine hiện hành.
    """
    global _session_factory, _bound_engine
    engine = get_engine()
    if _session_factory is None or _bound_engine is not engine:
        with _session_lock:
            engine = get_engine()
            if _session_factory is None or _bound_engine is not engine:
                _session_factory = async_sessionmaker(bind=engine, expire_on_commit=False)
                _bound_engine = engine
    return _session_factory


async def get_session() -> AsyncIterator[AsyncSession]:
    """FastAPI dependency: mở một session cho mỗi request và tự đóng.

    Yields:
        :class:`sqlalchemy.ext.asyncio.AsyncSession` dùng trong suốt request;
        session được đóng tự động khi request kết thúc.
    """
    session = _get_session_factory()()
    try:
        yield session
    finally:
        await session.close()
