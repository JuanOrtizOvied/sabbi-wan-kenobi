"""Tests for `voice.deepgram.create_temp_token` — Deepgram temporary key
minting for browser-direct STT WS connections.

Strict TDD: written before `create_temp_token` exists (RED). Made to pass
by implementing it in `voice/deepgram.py` (GREEN). `httpx` is mocked; no
real Deepgram calls are made.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from voice.deepgram import create_temp_token


def _mock_response(json_body: dict, status_code: int = 200) -> MagicMock:
    response = MagicMock()
    response.status_code = status_code
    response.json.return_value = json_body
    response.raise_for_status = MagicMock()
    if status_code >= 400:
        response.raise_for_status.side_effect = httpx.HTTPStatusError(
            "error", request=MagicMock(), response=response
        )
    return response


class TestCreateTempToken:
    async def test_request_shape(self) -> None:
        response = _mock_response({"key": "temp-key-123"})
        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=response)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("voice.deepgram.httpx.AsyncClient", return_value=mock_client):
            await create_temp_token(api_key="dg-key", ttl=10)

        _, kwargs = mock_client.post.call_args
        assert kwargs["headers"]["Authorization"] == "Token dg-key"
        body = kwargs["json"]
        assert body["scopes"] == ["usage:write"]
        assert body["time_to_live_in_seconds"] == 10

    async def test_ttl_is_capped_at_ten_seconds(self) -> None:
        """spec: voice-chat "STT Token Minting" — TTL <= 10s."""
        response = _mock_response({"key": "temp-key-123"})
        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=response)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("voice.deepgram.httpx.AsyncClient", return_value=mock_client):
            await create_temp_token(api_key="dg-key", ttl=60)

        _, kwargs = mock_client.post.call_args
        assert kwargs["json"]["time_to_live_in_seconds"] <= 10

    async def test_response_parsing_returns_token_and_url(self) -> None:
        response = _mock_response({"key": "temp-key-123"})
        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=response)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("voice.deepgram.httpx.AsyncClient", return_value=mock_client):
            result = await create_temp_token(api_key="dg-key", ttl=10)

        assert result["token"] == "temp-key-123"
        assert "url" in result
        assert result["url"].startswith("wss://")
        assert "language=es" in result["url"]

    async def test_provider_error_raises(self) -> None:
        response = _mock_response({"error": "unauthorized"}, status_code=401)
        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=response)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch("voice.deepgram.httpx.AsyncClient", return_value=mock_client):
            with pytest.raises(httpx.HTTPStatusError):
                await create_temp_token(api_key="dg-key", ttl=10)
