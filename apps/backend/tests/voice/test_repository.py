"""Tests for `voice.repository.VoiceRepository` — conversation and message
persistence, scoped to the owning user.

Strict TDD: written before `VoiceRepository` exists (RED). Made to pass by
implementing it in `voice/repository.py` (GREEN). Uses an in-memory async
SQLite session (see `conftest.py`) rather than mocking SQLAlchemy.
"""

from __future__ import annotations

import uuid

from db.models import User
from voice.repository import VoiceRepository


async def _create_user(async_session, *, email: str) -> User:
    user = User(email=email, password_hash="hash", role="user", tier="premium")
    async_session.add(user)
    await async_session.commit()
    await async_session.refresh(user)
    return user


class TestCreateAndGetConversation:
    async def test_create_conversation_persists(self, async_session) -> None:
        user = await _create_user(async_session, email="a@example.com")
        repo = VoiceRepository(async_session)

        conversation = await repo.create_conversation(
            user_id=str(user.id), thread_id="thread-1", title="My chat"
        )

        assert conversation.id is not None
        assert conversation.thread_id == "thread-1"
        assert conversation.title == "My chat"
        assert str(conversation.user_id) == str(user.id)

    async def test_get_conversation_returns_owned_conversation(self, async_session) -> None:
        user = await _create_user(async_session, email="b@example.com")
        repo = VoiceRepository(async_session)
        created = await repo.create_conversation(user_id=str(user.id), thread_id="thread-2")

        fetched = await repo.get_conversation(
            conversation_id=str(created.id), user_id=str(user.id)
        )

        assert fetched is not None
        assert fetched.id == created.id

    async def test_get_conversation_scopes_by_owner(self, async_session) -> None:
        """Ownership scoping: user A cannot fetch user B's conversation
        (spec: voice-chat "Access to another user's conversation denied")."""
        user_a = await _create_user(async_session, email="owner@example.com")
        user_b = await _create_user(async_session, email="other@example.com")
        repo = VoiceRepository(async_session)
        created = await repo.create_conversation(user_id=str(user_a.id), thread_id="thread-3")

        fetched = await repo.get_conversation(
            conversation_id=str(created.id), user_id=str(user_b.id)
        )

        assert fetched is None

    async def test_get_conversation_missing_returns_none(self, async_session) -> None:
        user = await _create_user(async_session, email="c@example.com")
        repo = VoiceRepository(async_session)

        fetched = await repo.get_conversation(
            conversation_id=str(uuid.uuid4()), user_id=str(user.id)
        )

        assert fetched is None


class TestGetConversations:
    async def test_lists_only_own_conversations(self, async_session) -> None:
        """spec: voice-chat "List own conversations only"."""
        user_a = await _create_user(async_session, email="listera@example.com")
        user_b = await _create_user(async_session, email="listerb@example.com")
        repo = VoiceRepository(async_session)
        await repo.create_conversation(user_id=str(user_a.id), thread_id="t-a1")
        await repo.create_conversation(user_id=str(user_a.id), thread_id="t-a2")
        await repo.create_conversation(user_id=str(user_b.id), thread_id="t-b1")

        conversations = await repo.get_conversations(user_id=str(user_a.id))

        assert len(conversations) == 2
        assert all(str(c.user_id) == str(user_a.id) for c in conversations)


class TestCreateAndGetMessages:
    async def test_create_message_persists(self, async_session) -> None:
        user = await _create_user(async_session, email="msg@example.com")
        repo = VoiceRepository(async_session)
        conversation = await repo.create_conversation(user_id=str(user.id), thread_id="t-msg")

        message = await repo.create_message(
            conversation_id=str(conversation.id),
            role="user",
            transcript="hola",
            s3_audio_key="voice/u/c/m.webm",
            duration_ms=1200,
        )

        assert message.id is not None
        assert message.transcript == "hola"
        assert message.role == "user"
        assert message.s3_audio_key == "voice/u/c/m.webm"
        assert message.duration_ms == 1200

    async def test_get_messages_returns_conversation_messages_in_order(
        self, async_session
    ) -> None:
        user = await _create_user(async_session, email="msgs@example.com")
        repo = VoiceRepository(async_session)
        conversation = await repo.create_conversation(user_id=str(user.id), thread_id="t-msgs")
        await repo.create_message(
            conversation_id=str(conversation.id), role="user", transcript="hola"
        )
        await repo.create_message(
            conversation_id=str(conversation.id),
            role="assistant",
            transcript="hola, como estas?",
        )

        messages = await repo.get_messages(conversation_id=str(conversation.id))

        assert len(messages) == 2
        assert [m.role for m in messages] == ["user", "assistant"]
