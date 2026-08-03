"""Async S3 storage client for voice audio (user recordings and TTS output).

Domain-pure aside from the `aioboto3` dependency itself — no DB or FastAPI
imports. Configured from `AWS_S3_BUCKET`, `AWS_REGION`, and credentials via
env vars locally / IAM role in prod (design: "S3 Design").

Key pattern: `voice/{user_id}/{conversation_id}/{message_id}.{ext}` — `.webm`
for user recordings, `.mp3` for assistant TTS output (spec: infra "Key
pattern by role").
"""

from __future__ import annotations

import os
from typing import Any

import aioboto3


def build_audio_key(
    user_id: str, conversation_id: str, message_id: str, extension: str
) -> str:
    """Build the S3 object key for a voice audio file."""
    return f"voice/{user_id}/{conversation_id}/{message_id}.{extension}"


class S3Storage:
    """Async wrapper around `aioboto3`'s S3 client for voice audio objects.

    S3 failures (unreachable service, bad credentials) propagate as
    exceptions raised by the underlying `aioboto3` client — callers (voice
    routes) are responsible for mapping them to `502` without persisting a
    partial `VoiceMessage.s3_audio_key` (spec: infra "S3 upload failure
    surfaces as error").
    """

    def __init__(
        self,
        *,
        bucket: str | None = None,
        region: str | None = None,
        access_key_id: str | None = None,
        secret_access_key: str | None = None,
    ) -> None:
        self.bucket = bucket if bucket is not None else os.environ.get("AWS_S3_BUCKET", "")
        self.region = region if region is not None else os.environ.get("AWS_REGION", "us-east-1")
        self.access_key_id = (
            access_key_id if access_key_id is not None else os.environ.get("AWS_ACCESS_KEY_ID")
        )
        self.secret_access_key = (
            secret_access_key
            if secret_access_key is not None
            else os.environ.get("AWS_SECRET_ACCESS_KEY")
        )
        self._session = aioboto3.Session()

    def _client_kwargs(self) -> dict[str, Any]:
        kwargs: dict[str, Any] = {"region_name": self.region}
        if self.access_key_id:
            kwargs["aws_access_key_id"] = self.access_key_id
        if self.secret_access_key:
            kwargs["aws_secret_access_key"] = self.secret_access_key
        return kwargs

    async def upload_file(self, key: str, data: bytes, content_type: str) -> None:
        """Upload raw bytes to `key` with the given `content_type`."""
        async with self._session.client("s3", **self._client_kwargs()) as client:
            await client.put_object(
                Bucket=self.bucket, Key=key, Body=data, ContentType=content_type
            )

    async def upload_stream(self, key: str, data: bytes, content_type: str) -> None:
        """Upload a fully-buffered byte stream to `key`.

        Callers (e.g. the TTS dual-write path) buffer the provider response
        before calling this, since `content_type`/length must be known
        up front for `put_object` — see design's TTS dual-write pattern.
        """
        await self.upload_file(key, data, content_type)

    async def get_presigned_url(self, key: str, expires_in: int = 3600) -> str:
        """Generate a time-limited presigned GET URL for `key`."""
        async with self._session.client("s3", **self._client_kwargs()) as client:
            return await client.generate_presigned_url(
                "get_object",
                Params={"Bucket": self.bucket, "Key": key},
                ExpiresIn=expires_in,
            )
