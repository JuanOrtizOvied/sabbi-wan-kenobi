"""Tests for `voice.elevenlabs.synthesize_speech` — ElevenLabs Spanish TTS.

Strict TDD: written before `synthesize_speech` exists (RED). Made to pass
by implementing it in `voice/elevenlabs.py` (GREEN). `httpx` is mocked; no
real ElevenLabs calls are made.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from voice.elevenlabs import synthesize_speech


def _mock_response(content: bytes, status_code: int = 200) -> MagicMock:
    response = MagicMock()
    response.status_code = status_code
    response.content = content
    response.raise_for_status = MagicMock()
    if status_code >= 400:
        response.raise_for_status.side_effect = httpx.HTTPStatusError(
            "error", request=MagicMock(), response=response
        )
    return response


def _mock_client(response: MagicMock) -> AsyncMock:
    mock_client = AsyncMock()
    mock_client.post = AsyncMock(return_value=response)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    return mock_client


class TestSynthesizeSpeech:
    async def test_request_shape(self) -> None:
        response = _mock_response(b"audio-bytes")
        mock_client = _mock_client(response)

        with patch("voice.elevenlabs.httpx.AsyncClient", return_value=mock_client):
            await synthesize_speech(text="hola, como estas?", voice_id="voice-1", api_key="el-key")

        args, kwargs = mock_client.post.call_args
        assert "voice-1" in args[0]
        assert kwargs["headers"]["xi-api-key"] == "el-key"
        assert kwargs["json"]["text"] == "hola, como estas?"

    async def test_returns_full_audio_bytes(self) -> None:
        response = _mock_response(b"\x00\x01mp3-audio-data")
        mock_client = _mock_client(response)

        with patch("voice.elevenlabs.httpx.AsyncClient", return_value=mock_client):
            audio = await synthesize_speech(text="hola", voice_id="voice-1", api_key="el-key")

        assert audio == b"\x00\x01mp3-audio-data"
        assert isinstance(audio, bytes)

    async def test_provider_error_raises(self) -> None:
        """spec: voice-chat "ElevenLabs provider failure" — callers map
        this to 502 without persisting a partial audio reference."""
        response = _mock_response(b"", status_code=500)
        mock_client = _mock_client(response)

        with patch("voice.elevenlabs.httpx.AsyncClient", return_value=mock_client):
            with pytest.raises(httpx.HTTPStatusError):
                await synthesize_speech(text="hola", voice_id="voice-1", api_key="el-key")

    async def test_timeout_propagates(self) -> None:
        mock_client = AsyncMock()
        mock_client.post = AsyncMock(side_effect=httpx.TimeoutException("timed out"))
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("voice.elevenlabs.httpx.AsyncClient", return_value=mock_client):
            with pytest.raises(httpx.TimeoutException):
                await synthesize_speech(text="hola", voice_id="voice-1", api_key="el-key")
