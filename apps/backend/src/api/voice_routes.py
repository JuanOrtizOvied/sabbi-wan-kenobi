"""FastAPI routes for the voice-chat feature.

All 6 endpoints require `require_premium` (design decision #5 — same
`Depends()`-composable gating pattern as `require_admin`). Each request
resolves a per-request `VoiceRepository` via `Depends(get_db_session)`
(see `db/session.py`), following `auth_routes.py`'s repository pattern.

`S3Storage` is instantiated once at module level (design: "Routes call
`S3Storage` methods directly... instantiated once at module level, uses
aioboto3 Session, creates client per-call via async context manager").

TTS uses the buffer-then-dual-write pattern (design: "TTS + S3 Dual-Write
Pattern"): synthesize the full ElevenLabs response, store it in S3, THEN
stream it to the browser with `X-Voice-Message-Id`/`X-S3-Audio-Key`
headers. If either the provider call or the S3 write fails, no
`VoiceMessage` is persisted (spec: "ElevenLabs provider failure", infra
"S3 upload failure surfaces as error").
"""

from __future__ import annotations

import os
from uuid import uuid4

import httpx
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from auth.dependencies import require_premium
from db.session import get_db_session
from voice.deepgram import create_temp_token
from voice.elevenlabs import synthesize_speech
from voice.models import (
    ConversationResponse,
    CreateConversationRequest,
    SttTokenResponse,
    TtsRequest,
    VoiceMessageResponse,
)
from voice.repository import VoiceRepository
from voice.storage import S3Storage, build_audio_key

router = APIRouter(prefix="/voice", tags=["voice"])

storage = S3Storage()


async def get_voice_repository(
    session: AsyncSession = Depends(get_db_session),
) -> VoiceRepository:
    """Build a per-request `VoiceRepository` bound to the request's
    `AsyncSession` (same shape as `auth_routes.get_user_repository`)."""
    return VoiceRepository(session)


async def _get_owned_conversation(
    repo: VoiceRepository, *, conversation_id: str, user_id: str
):
    """Fetch a conversation scoped to `user_id`, raising `404` if it does
    not exist or belongs to another user (spec: "Access to another user's
    conversation denied")."""
    conversation = await repo.get_conversation(conversation_id=conversation_id, user_id=user_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation


@router.post("/stt-token", response_model=SttTokenResponse)
async def stt_token(user: dict = Depends(require_premium)) -> SttTokenResponse:
    """Mint a short-TTL Deepgram temp key scoped to Spanish STT
    (spec: "STT Token Minting")."""
    api_key = os.environ["DEEPGRAM_API_KEY"]
    try:
        result = await create_temp_token(api_key)
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail="Failed to mint STT token") from exc
    return SttTokenResponse(**result)


@router.post("/conversations", response_model=ConversationResponse, status_code=201)
async def create_conversation(
    data: CreateConversationRequest,
    user: dict = Depends(require_premium),
    repo: VoiceRepository = Depends(get_voice_repository),
) -> ConversationResponse:
    """Create a new voice conversation. The LangGraph `thread_id` is
    generated here — the actual LangGraph thread is created lazily on
    the first run (design decision #7)."""
    thread_id = str(uuid4())
    conversation = await repo.create_conversation(
        user_id=user["id"], thread_id=thread_id, title=data.title
    )
    return ConversationResponse.model_validate(conversation)


@router.get("/conversations", response_model=list[ConversationResponse])
async def list_conversations(
    user: dict = Depends(require_premium),
    repo: VoiceRepository = Depends(get_voice_repository),
) -> list[ConversationResponse]:
    """List the caller's voice conversations, newest first
    (spec: "List own conversations only")."""
    conversations = await repo.get_conversations(user_id=user["id"])
    conversations = sorted(conversations, key=lambda c: c.created_at, reverse=True)
    return [ConversationResponse.model_validate(c) for c in conversations]


@router.post("/upload-audio", response_model=VoiceMessageResponse, status_code=201)
async def upload_audio(
    conversation_id: str = Form(...),
    message_id: str = Form(...),
    transcript: str = Form(...),
    audio: UploadFile = File(...),
    user: dict = Depends(require_premium),
    repo: VoiceRepository = Depends(get_voice_repository),
) -> VoiceMessageResponse:
    """Store the caller's recorded audio in S3 and persist a `VoiceMessage`
    (spec: "User turn audio stored", "Invalid or empty audio rejected")."""
    await _get_owned_conversation(repo, conversation_id=conversation_id, user_id=user["id"])

    data = await audio.read()
    content_type = audio.content_type or ""
    if not data or not content_type.startswith("audio/"):
        raise HTTPException(
            status_code=422, detail="Audio payload must be a non-empty audio file"
        )

    key = build_audio_key(user["id"], conversation_id, message_id, "webm")
    try:
        await storage.upload_file(key, data, content_type)
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Failed to store audio") from exc

    message = await repo.create_message(
        id=message_id,
        conversation_id=conversation_id,
        role="user",
        transcript=transcript,
        s3_audio_key=key,
        duration_ms=None,
    )
    return VoiceMessageResponse.model_validate(message)


@router.post("/tts")
async def tts(
    data: TtsRequest,
    user: dict = Depends(require_premium),
    repo: VoiceRepository = Depends(get_voice_repository),
) -> StreamingResponse:
    """Synthesize speech via ElevenLabs, store it in S3, then stream it to
    the caller (design: "TTS + S3 Dual-Write Pattern"). No `VoiceMessage`
    is persisted if either the provider call or the S3 write fails."""
    await _get_owned_conversation(repo, conversation_id=data.conversation_id, user_id=user["id"])

    api_key = os.environ["ELEVENLABS_API_KEY"]
    voice_id = os.environ["ELEVENLABS_VOICE_ID"]
    try:
        audio_bytes = await synthesize_speech(data.text, voice_id, api_key)
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail="Failed to synthesize speech") from exc

    key = build_audio_key(user["id"], data.conversation_id, data.message_id, "mp3")
    try:
        await storage.upload_file(key, audio_bytes, "audio/mpeg")
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Failed to store audio") from exc

    message = await repo.create_message(
        id=data.message_id,
        conversation_id=data.conversation_id,
        role="assistant",
        transcript=data.text,
        s3_audio_key=key,
        duration_ms=None,
    )
    return StreamingResponse(
        iter([audio_bytes]),
        media_type="audio/mpeg",
        headers={"X-Voice-Message-Id": str(message.id), "X-S3-Audio-Key": key},
    )


@router.delete("/conversations/{conversation_id}", status_code=204)
async def delete_conversation(
    conversation_id: str,
    user: dict = Depends(require_premium),
    repo: VoiceRepository = Depends(get_voice_repository),
):
    """Delete a voice conversation and its messages (cascade).
    S3 audio cleanup is best-effort / deferred
    (spec: "Delete removes conversation and messages")."""
    deleted = await repo.delete_conversation(
        conversation_id=conversation_id, user_id=user["id"]
    )
    if not deleted:
        raise HTTPException(status_code=404, detail="Conversation not found")


@router.get(
    "/conversations/{conversation_id}/messages",
    response_model=list[VoiceMessageResponse],
)
async def list_messages(
    conversation_id: str,
    user: dict = Depends(require_premium),
    repo: VoiceRepository = Depends(get_voice_repository),
) -> list[VoiceMessageResponse]:
    """List a conversation's messages, chronological."""
    await _get_owned_conversation(repo, conversation_id=conversation_id, user_id=user["id"])
    messages = await repo.get_messages(conversation_id=conversation_id)
    return [VoiceMessageResponse.model_validate(m) for m in messages]
