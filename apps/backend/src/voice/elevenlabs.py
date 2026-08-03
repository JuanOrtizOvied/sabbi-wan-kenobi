"""ElevenLabs REST TTS client — synthesizes Spanish speech for the
backend-proxied TTS path (design decision: FastAPI proxies text to
ElevenLabs, keeping the API key server-side; no LangGraph changes needed).

Domain-pure: uses `httpx` directly, no DB or FastAPI imports. Buffers the
full response body rather than streaming chunk-by-chunk, since the caller
(voice routes, T21) needs the complete bytes for the S3 dual-write before
streaming to the browser (design: "TTS dual-write: buffer ElevenLabs
response, store in S3, then stream to browser").
"""

from __future__ import annotations

import httpx

ELEVENLABS_API_BASE = "https://api.elevenlabs.io/v1"


async def synthesize_speech(text: str, voice_id: str, api_key: str) -> bytes:
    """Call ElevenLabs' text-to-speech REST endpoint and return the full
    audio response as `mp3` bytes.

    Raises `httpx.HTTPStatusError` on a non-2xx response and
    `httpx.TimeoutException` on timeout — callers (voice routes) map both
    to `502` without persisting a partial `VoiceMessage.s3_audio_key`
    (spec: voice-chat "ElevenLabs provider failure").
    """
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{ELEVENLABS_API_BASE}/text-to-speech/{voice_id}",
            headers={
                "xi-api-key": api_key,
                "Accept": "audio/mpeg",
            },
            json={
                "text": text,
                "model_id": "eleven_multilingual_v2",
            },
        )
        response.raise_for_status()
        return response.content
