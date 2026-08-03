"""Pydantic request/response models for voice endpoints.

Covers the 6 endpoints from design's API Contracts section:
`POST /voice/stt-token`, `POST /voice/conversations`,
`GET /voice/conversations`, `POST /voice/upload-audio`, `POST /voice/tts`,
`GET /voice/conversations/{id}/messages`.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class SttTokenResponse(BaseModel):
    token: str
    url: str
    expires_in: int


class CreateConversationRequest(BaseModel):
    thread_id: str
    title: str | None = None


class ConversationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    thread_id: str
    title: str | None = None
    created_at: datetime
    updated_at: datetime


class VoiceMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    conversation_id: str
    role: str
    transcript: str
    s3_audio_key: str | None = None
    duration_ms: int | None = None
    created_at: datetime


class TtsRequest(BaseModel):
    text: str
    conversation_id: str
    message_id: str
