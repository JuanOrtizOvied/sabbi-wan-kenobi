"""Idempotent admin bootstrap seeding.

On first boot, `seed_admin()` creates the admin user from the `ADMIN_EMAIL`
and `ADMIN_PASSWORD` env vars. Safe to call on every startup — it is a no-op
if the admin already exists.

Adapted from the raw-asyncpg version: uses a SQLAlchemy `AsyncSession`
instead of an `asyncpg.Pool`.
"""

from __future__ import annotations

import logging
import os

from sqlalchemy import select

from auth.passwords import hash_password
from db.base import async_session
from db.models import User

logger = logging.getLogger(__name__)


async def seed_admin() -> None:
    """Create the initial admin user if it does not already exist.

    No-op (with a warning) if `ADMIN_EMAIL`/`ADMIN_PASSWORD` are not set —
    this keeps local/dev boots from crashing when the operator hasn't
    configured admin credentials yet.
    """
    admin_email = os.environ.get("ADMIN_EMAIL")
    admin_password = os.environ.get("ADMIN_PASSWORD")

    if not admin_email or not admin_password:
        logger.warning("ADMIN_EMAIL/ADMIN_PASSWORD not set — skipping admin seed")
        return

    async with async_session() as session:
        result = await session.execute(select(User).where(User.email == admin_email))
        if result.scalar_one_or_none() is not None:
            return

        password_hash = hash_password(admin_password)
        session.add(User(email=admin_email, password_hash=password_hash, role="admin"))
        await session.commit()


if __name__ == "__main__":
    import asyncio

    asyncio.run(seed_admin())
