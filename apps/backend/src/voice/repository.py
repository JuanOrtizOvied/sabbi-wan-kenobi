"""Data access for `voice_conversations` and `voice_messages` via
SQLAlchemy async sessions.

Follows the same shape as `auth.repository.UserRepository`: takes an
`AsyncSession` in the constructor, every query goes through
`session.execute(select(...))`. Conversation reads are always scoped to the
requesting `user_id` — cross-user access simply returns nothing rather than
raising, so route handlers can map a missing result to `404`
(spec: voice-chat "Access to another user's conversation denied").
"""

from __future__ import annotations

import uuid

from sqlalchemy import delete, insert, select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import VoiceConversation, VoiceMessage


def _as_uuid(value: str | uuid.UUID) -> uuid.UUID:
    """Coerce a caller-supplied id (usually a string from a route path or
    an already-decoded JWT claim) into a `uuid.UUID`, since the ORM's
    `Uuid` columns expect native UUID values across backends (SQLite's
    bind processor only accepts `uuid.UUID`, unlike some DBAPI UUID
    codecs that also accept strings)."""
    return value if isinstance(value, uuid.UUID) else uuid.UUID(str(value))


class VoiceRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_conversation(
        self, *, user_id: str, thread_id: str, title: str | None = None
    ) -> VoiceConversation:
        result = await self.session.execute(
            insert(VoiceConversation)
            .values(user_id=_as_uuid(user_id), thread_id=thread_id, title=title)
            .returning(VoiceConversation)
        )
        await self.session.commit()
        return result.scalar_one()

    async def get_conversations(self, *, user_id: str) -> list[VoiceConversation]:
        result = await self.session.execute(
            select(VoiceConversation)
            .where(VoiceConversation.user_id == _as_uuid(user_id))
            .order_by(VoiceConversation.created_at)
        )
        return list(result.scalars().all())

    async def get_conversation(
        self, *, conversation_id: str, user_id: str
    ) -> VoiceConversation | None:
        result = await self.session.execute(
            select(VoiceConversation).where(
                VoiceConversation.id == _as_uuid(conversation_id),
                VoiceConversation.user_id == _as_uuid(user_id),
            )
        )
        return result.scalar_one_or_none()

    async def create_message(
        self,
        *,
        conversation_id: str,
        role: str,
        transcript: str,
        id: str | uuid.UUID | None = None,
        s3_audio_key: str | None = None,
        duration_ms: int | None = None,
    ) -> VoiceMessage:
        """Create a `VoiceMessage`. `id` is optional — when the caller
        (voice routes) has already generated a client-side message id to
        build the S3 audio key (design: upload-audio/tts request contracts),
        pass it here so the persisted row's `id` matches the S3 key path.
        When omitted, the column default (`uuid.uuid4`) applies."""
        values: dict[str, object] = {
            "conversation_id": _as_uuid(conversation_id),
            "role": role,
            "transcript": transcript,
            "s3_audio_key": s3_audio_key,
            "duration_ms": duration_ms,
        }
        if id is not None:
            values["id"] = _as_uuid(id)
        result = await self.session.execute(
            insert(VoiceMessage).values(**values).returning(VoiceMessage)
        )
        await self.session.commit()
        return result.scalar_one()

    async def delete_conversation(
        self, *, conversation_id: str, user_id: str
    ) -> bool:
        result = await self.session.execute(
            delete(VoiceConversation).where(
                VoiceConversation.id == _as_uuid(conversation_id),
                VoiceConversation.user_id == _as_uuid(user_id),
            )
        )
        await self.session.commit()
        return result.rowcount > 0

    async def get_messages(self, *, conversation_id: str) -> list[VoiceMessage]:
        result = await self.session.execute(
            select(VoiceMessage)
            .where(VoiceMessage.conversation_id == _as_uuid(conversation_id))
            .order_by(VoiceMessage.created_at)
        )
        return list(result.scalars().all())
