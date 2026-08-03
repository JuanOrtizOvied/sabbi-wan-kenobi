"""Pydantic request/response models for voice endpoints.

Covers the 6 endpoints from design's API Contracts section:
`POST /voice/stt-token`, `POST /voice/conversations`,
`GET /voice/conversations`, `POST /voice/upload-audio`, `POST /voice/tts`,
`GET /voice/conversations/{id}/messages`.
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, field_validator


class SttTokenResponse(BaseModel):
    token: str
    url: str
    expires_in: int


class CreateConversationRequest(BaseModel):
    """Request body for `POST /voice/conversations`. Per design, the
    caller only supplies an optional `title` — the LangGraph `thread_id`
    is generated server-side by the route handler (T21), not by the
    client."""

    title: str | None = None


class ConversationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    thread_id: str
    title: str | None = None
    created_at: datetime
    updated_at: datetime

    @field_validator("id", mode="before")
    @classmethod
    def _coerce_id(cls, value: object) -> object:
        """The ORM's `id` column is a native `uuid.UUID`; coerce it to
        `str` when validating `from_attributes=True` (Pydantic v2 does not
        auto-convert `UUID` to `str` for a plain `str` field)."""
        return str(value) if isinstance(value, UUID) else value


class VoiceMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    conversation_id: str
    role: str
    transcript: str
    s3_audio_key: str | None = None
    duration_ms: int | None = None
    created_at: datetime

    @field_validator("id", "conversation_id", mode="before")
    @classmethod
    def _coerce_ids(cls, value: object) -> object:
        """See `ConversationResponse._coerce_id` — same UUID/DB-column vs.
        `str`/API-contract mismatch, here on two fields."""
        return str(value) if isinstance(value, UUID) else value


class TtsRequest(BaseModel):
    text: str
    conversation_id: str
    message_id: str
