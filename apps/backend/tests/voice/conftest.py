"""Shared fixtures for `tests/voice/` — an in-memory async SQLite session
with the full ORM schema (`db.models`) created fresh per test.

SQLite is used only as a lightweight stand-in for tests; production runs on
Postgres via `db.base.engine`. SQLAlchemy 2.0's `Mapped[uuid.UUID]` columns
compile to a cross-backend `Uuid` type, so this works without any
Postgres-specific SQL.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from db.base import Base

# Import models so their tables register on `Base.metadata` before
# `create_all` runs.
from db.models import RefreshToken, User, VoiceConversation, VoiceMessage  # noqa: F401


@pytest.fixture
async def async_session() -> AsyncGenerator[AsyncSession, None]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        yield session

    await engine.dispose()
