"""FastAPI dependencies for authenticating and authorizing requests.

The access token travels exclusively via the `app_access` httpOnly cookie
(never a header or localStorage). `get_current_user` reads it with
FastAPI's `Cookie()` and validates it via `auth.tokens.decode_access_token`.
`require_admin` builds on `get_current_user` and additionally enforces the
`admin` role. `require_premium` builds on `get_current_user` and
additionally enforces `tier == "premium"`.
"""

from __future__ import annotations

from typing import Any

import jwt
from fastapi import Cookie, Depends, HTTPException

from auth.tokens import decode_access_token

ACCESS_COOKIE_NAME = "app_access"


async def get_current_user(
    app_access: str | None = Cookie(default=None),
) -> dict[str, Any]:
    """Resolve the authenticated user from the `app_access` cookie.

    Raises 401 when the cookie is missing, the token is expired, or the
    token is otherwise invalid (bad signature, wrong `type` claim, malformed).
    """
    if not app_access:
        raise HTTPException(status_code=401, detail="Not authenticated")

    try:
        payload = decode_access_token(app_access)
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(status_code=401, detail="Access token expired") from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(status_code=401, detail="Invalid access token") from exc

    return {
        "id": payload["sub"],
        "email": payload["email"],
        "role": payload["role"],
        "tier": payload.get("tier", "free"),
    }


async def require_admin(
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    """Wrap `get_current_user`, additionally requiring role == 'admin'."""
    if user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Admin role required")
    return user


async def require_premium(
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    """Wrap `get_current_user`, additionally requiring tier == 'premium'.

    Unauthenticated requests never reach this check — `get_current_user`
    raises 401 first as a FastAPI dependency resolved before this one.
    """
    if user.get("tier") != "premium":
        raise HTTPException(status_code=403, detail="Premium tier required")
    return user
