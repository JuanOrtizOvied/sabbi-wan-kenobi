"""Tests for `auth.dependencies` — `get_current_user` and `require_premium`.

Strict TDD: written before `require_premium` exists (RED). Made to pass by
implementing it in `auth/dependencies.py` (GREEN).

`require_premium` wraps `get_current_user` via FastAPI's `Depends`, so in a
real request FastAPI resolves `get_current_user` first — an unauthenticated
request never reaches `require_premium`'s own body. We test that ordering by
covering `get_current_user`'s 401 behavior directly, and `require_premium`'s
tier check by calling it with an already-resolved user dict, matching how
FastAPI would call it post-dependency-resolution.
"""

from __future__ import annotations

import pytest
from fastapi import HTTPException

from auth.dependencies import get_current_user, require_premium


class TestRequirePremium:
    async def test_premium_user_passes(self) -> None:
        user = {"id": "1", "email": "premium@example.com", "role": "user", "tier": "premium"}

        result = await require_premium(user=user)

        assert result == user

    async def test_free_tier_user_rejected_with_403(self) -> None:
        user = {"id": "1", "email": "free@example.com", "role": "user", "tier": "free"}

        with pytest.raises(HTTPException) as exc_info:
            await require_premium(user=user)

        assert exc_info.value.status_code == 403


class TestGetCurrentUserUnauthenticated:
    async def test_missing_cookie_rejected_with_401_before_tier_check(self) -> None:
        """`require_premium` depends on `get_current_user`, so an
        unauthenticated request is rejected with 401 before any tier
        check runs — verified here at the `get_current_user` level, which
        FastAPI resolves first in the dependency chain."""
        with pytest.raises(HTTPException) as exc_info:
            await get_current_user(app_access=None)

        assert exc_info.value.status_code == 401
