"""Integration tests for `api.voice_routes` — all 6 voice endpoints.

Strict TDD: written before `api/voice_routes.py` exists (RED). Uses a
minimal, isolated FastAPI app (voice router only — no lifespan, no
`seed_admin`, no real Postgres) with `get_db_session` overridden to an
in-memory SQLite session and `get_current_user` overridden to simulate
premium/free/unauthenticated callers (same override pattern as FastAPI's
own dependency-override testing guide, and consistent with
`tests/auth/test_dependencies.py`'s exercise of the real `require_premium`
body).

External providers (Deepgram, ElevenLabs) and S3 storage are always
mocked at the `api.voice_routes` module boundary — no real network calls.
"""

from __future__ import annotations

import io
import uuid
from collections.abc import AsyncGenerator
from unittest.mock import AsyncMock

import httpx
import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from auth.dependencies import get_current_user
from db.base import Base
from db.models import User, VoiceConversation, VoiceMessage  # noqa: F401
from db.session import get_db_session
from voice.repository import VoiceRepository


def _as_user(user_id, *, tier: str) -> dict:
    return {"id": str(user_id), "email": f"{tier}@example.com", "role": "user", "tier": tier}


async def _raise_unauthenticated() -> dict:
    raise HTTPException(status_code=401, detail="Not authenticated")


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
async def db_engine():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest.fixture
def session_factory(db_engine):
    return async_sessionmaker(db_engine, class_=AsyncSession, expire_on_commit=False)


@pytest.fixture
def make_user(session_factory):
    async def _make(*, email: str, tier: str = "premium") -> User:
        async with session_factory() as session:
            user = User(email=email, password_hash="hash", role="user", tier=tier)
            session.add(user)
            await session.commit()
            await session.refresh(user)
            return user

    return _make


@pytest.fixture
def make_conversation(session_factory):
    async def _make(*, user_id, thread_id: str = "thread-1", title: str | None = None):
        async with session_factory() as session:
            repo = VoiceRepository(session)
            return await repo.create_conversation(user_id=str(user_id), thread_id=thread_id, title=title)

    return _make


@pytest.fixture
def get_messages(session_factory):
    async def _get(*, conversation_id):
        async with session_factory() as session:
            repo = VoiceRepository(session)
            return await repo.get_messages(conversation_id=str(conversation_id))

    return _get


@pytest.fixture
def app(session_factory):
    from api.voice_routes import router as voice_router

    test_app = FastAPI()
    test_app.include_router(voice_router)

    async def override_get_db_session() -> AsyncGenerator[AsyncSession, None]:
        async with session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    test_app.dependency_overrides[get_db_session] = override_get_db_session
    return test_app


@pytest.fixture
def client(app):
    return TestClient(app)


@pytest.fixture(autouse=True)
def voice_provider_env(monkeypatch):
    monkeypatch.setenv("DEEPGRAM_API_KEY", "dg-test-key")
    monkeypatch.setenv("ELEVENLABS_API_KEY", "el-test-key")
    monkeypatch.setenv("ELEVENLABS_VOICE_ID", "voice-123")


def _login_as(app, user: dict) -> None:
    app.dependency_overrides[get_current_user] = lambda: user


def _login_as_unauthenticated(app) -> None:
    app.dependency_overrides[get_current_user] = _raise_unauthenticated


# ---------------------------------------------------------------------------
# Premium gating — every endpoint must reject free-tier (403) and
# unauthenticated (401) callers before touching provider/storage/DB logic.
# ---------------------------------------------------------------------------


class TestPremiumGating:
    ENDPOINTS = [
        ("post", "/voice/stt-token", {}),
        ("post", "/voice/conversations", {"json": {"title": "x"}}),
        ("get", "/voice/conversations", {}),
        ("get", f"/voice/conversations/{uuid.uuid4()}/messages", {}),
        ("post", "/voice/tts", {"json": {"text": "hola", "conversation_id": str(uuid.uuid4()), "message_id": str(uuid.uuid4())}}),
        ("delete", f"/voice/conversations/{uuid.uuid4()}", {}),
    ]

    @pytest.mark.parametrize("method,path,kwargs", ENDPOINTS)
    def test_free_tier_user_rejected_with_403(self, app, client, method, path, kwargs):
        _login_as(app, _as_user(uuid.uuid4(), tier="free"))

        response = getattr(client, method)(path, **kwargs)

        assert response.status_code == 403

    @pytest.mark.parametrize("method,path,kwargs", ENDPOINTS)
    def test_unauthenticated_rejected_with_401(self, app, client, method, path, kwargs):
        _login_as_unauthenticated(app)

        response = getattr(client, method)(path, **kwargs)

        assert response.status_code == 401

    def test_upload_audio_free_tier_rejected_with_403(self, app, client):
        _login_as(app, _as_user(uuid.uuid4(), tier="free"))

        response = client.post(
            "/voice/upload-audio",
            data={
                "conversation_id": str(uuid.uuid4()),
                "message_id": str(uuid.uuid4()),
                "transcript": "hola",
            },
            files={"audio": ("audio.webm", io.BytesIO(b"fake-audio-bytes"), "audio/webm")},
        )

        assert response.status_code == 403

    def test_upload_audio_unauthenticated_rejected_with_401(self, app, client):
        _login_as_unauthenticated(app)

        response = client.post(
            "/voice/upload-audio",
            data={
                "conversation_id": str(uuid.uuid4()),
                "message_id": str(uuid.uuid4()),
                "transcript": "hola",
            },
            files={"audio": ("audio.webm", io.BytesIO(b"fake-audio-bytes"), "audio/webm")},
        )

        assert response.status_code == 401


# ---------------------------------------------------------------------------
# POST /voice/stt-token
# ---------------------------------------------------------------------------


class TestSttToken:
    async def test_premium_user_receives_token(self, app, client, make_user, monkeypatch):
        user = await make_user(email="stt@example.com")
        _login_as(app, _as_user(user.id, tier="premium"))
        monkeypatch.setattr(
            "api.voice_routes.create_temp_token",
            AsyncMock(return_value={"token": "tok-abc", "url": "wss://api.deepgram.com/v1/listen", "expires_in": 10}),
        )

        response = client.post("/voice/stt-token")

        assert response.status_code == 200
        body = response.json()
        assert body["token"] == "tok-abc"
        assert body["expires_in"] <= 10

    async def test_deepgram_failure_returns_502(self, app, client, make_user, monkeypatch):
        user = await make_user(email="stt-fail@example.com")
        _login_as(app, _as_user(user.id, tier="premium"))
        monkeypatch.setattr(
            "api.voice_routes.create_temp_token",
            AsyncMock(side_effect=httpx.HTTPStatusError("boom", request=httpx.Request("POST", "https://x"), response=httpx.Response(401))),
        )

        response = client.post("/voice/stt-token")

        assert response.status_code == 502


# ---------------------------------------------------------------------------
# POST /voice/conversations, GET /voice/conversations
# ---------------------------------------------------------------------------


class TestConversations:
    async def test_create_conversation(self, app, client, make_user):
        user = await make_user(email="create-conv@example.com")
        _login_as(app, _as_user(user.id, tier="premium"))

        response = client.post("/voice/conversations", json={"title": "My chat"})

        assert response.status_code == 201
        body = response.json()
        assert body["title"] == "My chat"
        assert body["thread_id"]
        assert body["id"]

    async def test_create_conversation_without_title(self, app, client, make_user):
        user = await make_user(email="create-conv-notitle@example.com")
        _login_as(app, _as_user(user.id, tier="premium"))

        response = client.post("/voice/conversations", json={})

        assert response.status_code == 201
        assert response.json()["title"] is None

    async def test_list_returns_only_own_conversations(
        self, app, client, make_user, make_conversation
    ):
        user_a = await make_user(email="lista@example.com")
        user_b = await make_user(email="listb@example.com")
        await make_conversation(user_id=user_a.id, thread_id="t-a1")
        await make_conversation(user_id=user_a.id, thread_id="t-a2")
        await make_conversation(user_id=user_b.id, thread_id="t-b1")
        _login_as(app, _as_user(user_a.id, tier="premium"))

        response = client.get("/voice/conversations")

        assert response.status_code == 200
        body = response.json()
        assert len(body) == 2
        assert all(c["thread_id"] in {"t-a1", "t-a2"} for c in body)


# ---------------------------------------------------------------------------
# POST /voice/upload-audio
# ---------------------------------------------------------------------------


class TestUploadAudio:
    async def test_uploads_and_creates_message(
        self, app, client, make_user, make_conversation, monkeypatch
    ):
        user = await make_user(email="upload@example.com")
        conversation = await make_conversation(user_id=user.id)
        _login_as(app, _as_user(user.id, tier="premium"))
        upload_mock = AsyncMock(return_value=None)
        monkeypatch.setattr("api.voice_routes.storage.upload_file", upload_mock)
        message_id = str(uuid.uuid4())

        response = client.post(
            "/voice/upload-audio",
            data={
                "conversation_id": str(conversation.id),
                "message_id": message_id,
                "transcript": "hola como estas",
            },
            files={"audio": ("audio.webm", io.BytesIO(b"fake-audio-bytes"), "audio/webm")},
        )

        assert response.status_code == 201
        body = response.json()
        assert body["id"] == message_id
        assert body["role"] == "user"
        assert body["transcript"] == "hola como estas"
        assert body["s3_audio_key"] == f"voice/{user.id}/{conversation.id}/{message_id}.webm"
        upload_mock.assert_awaited_once()

    async def test_s3_failure_returns_502_with_no_partial_message(
        self, app, client, make_user, make_conversation, get_messages, monkeypatch
    ):
        user = await make_user(email="upload-fail@example.com")
        conversation = await make_conversation(user_id=user.id)
        _login_as(app, _as_user(user.id, tier="premium"))
        monkeypatch.setattr(
            "api.voice_routes.storage.upload_file",
            AsyncMock(side_effect=RuntimeError("S3 unreachable")),
        )

        response = client.post(
            "/voice/upload-audio",
            data={
                "conversation_id": str(conversation.id),
                "message_id": str(uuid.uuid4()),
                "transcript": "hola",
            },
            files={"audio": ("audio.webm", io.BytesIO(b"fake-audio-bytes"), "audio/webm")},
        )

        assert response.status_code == 502
        assert await get_messages(conversation_id=conversation.id) == []

    async def test_empty_audio_rejected_with_422(
        self, app, client, make_user, make_conversation
    ):
        user = await make_user(email="upload-empty@example.com")
        conversation = await make_conversation(user_id=user.id)
        _login_as(app, _as_user(user.id, tier="premium"))

        response = client.post(
            "/voice/upload-audio",
            data={
                "conversation_id": str(conversation.id),
                "message_id": str(uuid.uuid4()),
                "transcript": "hola",
            },
            files={"audio": ("audio.webm", io.BytesIO(b""), "audio/webm")},
        )

        assert response.status_code == 422

    async def test_non_audio_content_type_rejected_with_422(
        self, app, client, make_user, make_conversation
    ):
        user = await make_user(email="upload-nonaudio@example.com")
        conversation = await make_conversation(user_id=user.id)
        _login_as(app, _as_user(user.id, tier="premium"))

        response = client.post(
            "/voice/upload-audio",
            data={
                "conversation_id": str(conversation.id),
                "message_id": str(uuid.uuid4()),
                "transcript": "hola",
            },
            files={"audio": ("evil.txt", io.BytesIO(b"not audio"), "text/plain")},
        )

        assert response.status_code == 422

    async def test_cross_user_conversation_rejected_with_404(
        self, app, client, make_user, make_conversation
    ):
        owner = await make_user(email="owner-upload@example.com")
        intruder = await make_user(email="intruder-upload@example.com")
        conversation = await make_conversation(user_id=owner.id)
        _login_as(app, _as_user(intruder.id, tier="premium"))

        response = client.post(
            "/voice/upload-audio",
            data={
                "conversation_id": str(conversation.id),
                "message_id": str(uuid.uuid4()),
                "transcript": "hola",
            },
            files={"audio": ("audio.webm", io.BytesIO(b"fake-audio-bytes"), "audio/webm")},
        )

        assert response.status_code == 404


# ---------------------------------------------------------------------------
# POST /voice/tts
# ---------------------------------------------------------------------------


class TestTts:
    async def test_streams_audio_and_creates_message(
        self, app, client, make_user, make_conversation, monkeypatch
    ):
        user = await make_user(email="tts@example.com")
        conversation = await make_conversation(user_id=user.id)
        _login_as(app, _as_user(user.id, tier="premium"))
        monkeypatch.setattr(
            "api.voice_routes.synthesize_speech", AsyncMock(return_value=b"mp3-audio-bytes")
        )
        monkeypatch.setattr("api.voice_routes.storage.upload_file", AsyncMock(return_value=None))
        message_id = str(uuid.uuid4())

        response = client.post(
            "/voice/tts",
            json={
                "text": "hola, como estas?",
                "conversation_id": str(conversation.id),
                "message_id": message_id,
            },
        )

        assert response.status_code == 200
        assert response.headers["content-type"] == "audio/mpeg"
        assert response.headers["x-voice-message-id"] == message_id
        assert response.headers["x-s3-audio-key"] == f"voice/{user.id}/{conversation.id}/{message_id}.mp3"
        assert response.content == b"mp3-audio-bytes"

    async def test_elevenlabs_failure_returns_502_with_no_partial_message(
        self, app, client, make_user, make_conversation, get_messages, monkeypatch
    ):
        user = await make_user(email="tts-fail@example.com")
        conversation = await make_conversation(user_id=user.id)
        _login_as(app, _as_user(user.id, tier="premium"))
        monkeypatch.setattr(
            "api.voice_routes.synthesize_speech",
            AsyncMock(side_effect=httpx.TimeoutException("timed out")),
        )
        upload_mock = AsyncMock(return_value=None)
        monkeypatch.setattr("api.voice_routes.storage.upload_file", upload_mock)

        response = client.post(
            "/voice/tts",
            json={
                "text": "hola",
                "conversation_id": str(conversation.id),
                "message_id": str(uuid.uuid4()),
            },
        )

        assert response.status_code == 502
        upload_mock.assert_not_awaited()
        assert await get_messages(conversation_id=conversation.id) == []

    async def test_s3_failure_returns_502_with_no_partial_message(
        self, app, client, make_user, make_conversation, get_messages, monkeypatch
    ):
        user = await make_user(email="tts-s3-fail@example.com")
        conversation = await make_conversation(user_id=user.id)
        _login_as(app, _as_user(user.id, tier="premium"))
        monkeypatch.setattr(
            "api.voice_routes.synthesize_speech", AsyncMock(return_value=b"mp3-audio-bytes")
        )
        monkeypatch.setattr(
            "api.voice_routes.storage.upload_file",
            AsyncMock(side_effect=RuntimeError("S3 unreachable")),
        )

        response = client.post(
            "/voice/tts",
            json={
                "text": "hola",
                "conversation_id": str(conversation.id),
                "message_id": str(uuid.uuid4()),
            },
        )

        assert response.status_code == 502
        assert await get_messages(conversation_id=conversation.id) == []

    async def test_cross_user_conversation_rejected_with_404(
        self, app, client, make_user, make_conversation
    ):
        owner = await make_user(email="owner-tts@example.com")
        intruder = await make_user(email="intruder-tts@example.com")
        conversation = await make_conversation(user_id=owner.id)
        _login_as(app, _as_user(intruder.id, tier="premium"))

        response = client.post(
            "/voice/tts",
            json={
                "text": "hola",
                "conversation_id": str(conversation.id),
                "message_id": str(uuid.uuid4()),
            },
        )

        assert response.status_code == 404


# ---------------------------------------------------------------------------
# GET /voice/conversations/{id}/messages
# ---------------------------------------------------------------------------


class TestGetMessages:
    async def test_returns_messages_in_order(
        self, app, client, make_user, make_conversation, session_factory
    ):
        user = await make_user(email="getmsgs@example.com")
        conversation = await make_conversation(user_id=user.id)
        async with session_factory() as session:
            repo = VoiceRepository(session)
            await repo.create_message(
                conversation_id=str(conversation.id), role="user", transcript="hola"
            )
            await repo.create_message(
                conversation_id=str(conversation.id), role="assistant", transcript="hola, como estas?"
            )
        _login_as(app, _as_user(user.id, tier="premium"))

        response = client.get(f"/voice/conversations/{conversation.id}/messages")

        assert response.status_code == 200
        body = response.json()
        assert [m["role"] for m in body] == ["user", "assistant"]

    async def test_cross_user_conversation_rejected_with_404(
        self, app, client, make_user, make_conversation
    ):
        owner = await make_user(email="owner-msgs@example.com")
        intruder = await make_user(email="intruder-msgs@example.com")
        conversation = await make_conversation(user_id=owner.id)
        _login_as(app, _as_user(intruder.id, tier="premium"))

        response = client.get(f"/voice/conversations/{conversation.id}/messages")

        assert response.status_code == 404


# ---------------------------------------------------------------------------
# DELETE /voice/conversations/{conversation_id}
# ---------------------------------------------------------------------------


class TestDeleteConversation:
    async def test_delete_removes_conversation_and_messages(
        self, app, client, session_factory, make_user, make_conversation
    ):
        user = await make_user(email="delete-owner@example.com")
        conversation = await make_conversation(user_id=user.id)
        async with session_factory() as session:
            repo = VoiceRepository(session)
            await repo.create_message(
                conversation_id=str(conversation.id), role="user", transcript="hola"
            )
        _login_as(app, _as_user(user.id, tier="premium"))

        response = client.delete(f"/voice/conversations/{conversation.id}")

        assert response.status_code == 204
        response = client.get("/voice/conversations")
        assert response.json() == []

    async def test_delete_nonexistent_returns_404(
        self, app, client, make_user
    ):
        user = await make_user(email="delete-404@example.com")
        _login_as(app, _as_user(user.id, tier="premium"))

        response = client.delete(f"/voice/conversations/{uuid.uuid4()}")

        assert response.status_code == 404

    async def test_delete_cross_user_returns_404(
        self, app, client, make_user, make_conversation
    ):
        owner = await make_user(email="delete-owner2@example.com")
        intruder = await make_user(email="delete-intruder@example.com")
        conversation = await make_conversation(user_id=owner.id)
        _login_as(app, _as_user(intruder.id, tier="premium"))

        response = client.delete(f"/voice/conversations/{conversation.id}")

        assert response.status_code == 404
