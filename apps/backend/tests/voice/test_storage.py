"""Tests for `voice.storage.S3Storage` — async S3 client wrapper.

Strict TDD: written before `S3Storage` exists (RED). Made to pass by
implementing it in `voice/storage.py` (GREEN). `aioboto3` is mocked; no
real AWS calls are made.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from voice.storage import S3Storage, build_audio_key


def _mock_session_with_client(mock_client: AsyncMock) -> MagicMock:
    """Build a mock `aioboto3.Session` whose `.client(...)` returns an
    async context manager yielding `mock_client`."""
    context_manager = MagicMock()
    context_manager.__aenter__ = AsyncMock(return_value=mock_client)
    context_manager.__aexit__ = AsyncMock(return_value=False)

    session = MagicMock()
    session.client = MagicMock(return_value=context_manager)
    return session


class TestBuildAudioKey:
    def test_key_pattern(self) -> None:
        key = build_audio_key("user-1", "conv-1", "msg-1", "webm")

        assert key == "voice/user-1/conv-1/msg-1.webm"

    def test_user_audio_extension_is_webm(self) -> None:
        key = build_audio_key("u", "c", "m", "webm")

        assert key.endswith(".webm")

    def test_assistant_audio_extension_is_mp3(self) -> None:
        key = build_audio_key("u", "c", "m", "mp3")

        assert key.endswith(".mp3")


class TestS3StorageUploadFile:
    async def test_upload_file_calls_put_object(self) -> None:
        mock_client = AsyncMock()
        session = _mock_session_with_client(mock_client)

        with patch("voice.storage.aioboto3.Session", return_value=session):
            storage = S3Storage(bucket="test-bucket", region="us-east-1")
            await storage.upload_file("voice/u/c/m.webm", b"audio-bytes", "audio/webm")

        mock_client.put_object.assert_awaited_once_with(
            Bucket="test-bucket",
            Key="voice/u/c/m.webm",
            Body=b"audio-bytes",
            ContentType="audio/webm",
        )

    async def test_upload_failure_propagates(self) -> None:
        """S3 failures propagate to the caller, which maps them to 502
        without persisting a partial `VoiceMessage.s3_audio_key` (spec:
        infra "S3 upload failure surfaces as error")."""
        mock_client = AsyncMock()
        mock_client.put_object.side_effect = RuntimeError("S3 unreachable")
        session = _mock_session_with_client(mock_client)

        with patch("voice.storage.aioboto3.Session", return_value=session):
            storage = S3Storage(bucket="test-bucket")
            with pytest.raises(RuntimeError):
                await storage.upload_file("voice/u/c/m.webm", b"data", "audio/webm")


class TestS3StorageUploadStream:
    async def test_upload_stream_reads_and_uploads_bytes(self) -> None:
        mock_client = AsyncMock()
        session = _mock_session_with_client(mock_client)

        with patch("voice.storage.aioboto3.Session", return_value=session):
            storage = S3Storage(bucket="test-bucket")
            await storage.upload_stream(
                "voice/u/c/m.mp3", b"streamed-audio", "audio/mpeg"
            )

        mock_client.put_object.assert_awaited_once_with(
            Bucket="test-bucket",
            Key="voice/u/c/m.mp3",
            Body=b"streamed-audio",
            ContentType="audio/mpeg",
        )


class TestS3StorageGetPresignedUrl:
    async def test_get_presigned_url_returns_url(self) -> None:
        mock_client = AsyncMock()
        mock_client.generate_presigned_url.return_value = "https://example.com/signed"
        session = _mock_session_with_client(mock_client)

        with patch("voice.storage.aioboto3.Session", return_value=session):
            storage = S3Storage(bucket="test-bucket")
            url = await storage.get_presigned_url("voice/u/c/m.webm", expires_in=900)

        assert url == "https://example.com/signed"
        mock_client.generate_presigned_url.assert_awaited_once_with(
            "get_object",
            Params={"Bucket": "test-bucket", "Key": "voice/u/c/m.webm"},
            ExpiresIn=900,
        )

    async def test_get_presigned_url_default_expiry_is_one_hour(self) -> None:
        mock_client = AsyncMock()
        mock_client.generate_presigned_url.return_value = "https://example.com/signed"
        session = _mock_session_with_client(mock_client)

        with patch("voice.storage.aioboto3.Session", return_value=session):
            storage = S3Storage(bucket="test-bucket")
            await storage.get_presigned_url("voice/u/c/m.webm")

        _, kwargs = mock_client.generate_presigned_url.call_args
        assert kwargs["ExpiresIn"] == 3600
