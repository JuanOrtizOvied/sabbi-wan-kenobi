"""Data access for the `users` and `refresh_tokens` tables via SQLAlchemy
async sessions.

Refresh tokens are stored hashed (`auth.tokens.hash_refresh_token`) — the
raw JWT is never persisted in `refresh_tokens.token_hash`.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import delete, insert, select
from sqlalchemy.ext.asyncio import AsyncSession

from auth.tokens import REFRESH_TOKEN_TTL
from db.models import RefreshToken, User


class UserRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_email(self, email: str) -> User | None:
        result = await self.session.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    async def get_by_id(self, user_id: str) -> User | None:
        result = await self.session.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    async def create_user(
        self, *, email: str, password_hash: str, role: str = "user"
    ) -> User:
        result = await self.session.execute(
            insert(User)
            .values(email=email, password_hash=password_hash, role=role)
            .returning(User)
        )
        return result.scalar_one()

    async def store_refresh_token(self, *, user_id: str, token_hash: str) -> None:
        expires_at = datetime.now(timezone.utc) + REFRESH_TOKEN_TTL
        await self.session.execute(
            insert(RefreshToken).values(
                user_id=user_id, token_hash=token_hash, expires_at=expires_at
            )
        )

    async def get_refresh_token(self, token_hash: str) -> RefreshToken | None:
        result = await self.session.execute(
            select(RefreshToken).where(
                RefreshToken.token_hash == token_hash,
                RefreshToken.expires_at > datetime.now(timezone.utc),
            )
        )
        return result.scalar_one_or_none()

    async def delete_refresh_token(self, token_hash: str) -> None:
        await self.session.execute(
            delete(RefreshToken).where(RefreshToken.token_hash == token_hash)
        )

    async def delete_user_refresh_tokens(self, user_id: str) -> None:
        """Delete all refresh tokens for a user (used on logout-all-sessions
        or account deletion cleanup)."""
        await self.session.execute(
            delete(RefreshToken).where(RefreshToken.user_id == user_id)
        )
