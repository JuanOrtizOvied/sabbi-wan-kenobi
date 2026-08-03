"""FastAPI routes for authentication: login, register, logout, refresh, me.

Cookie details:
  - `app_access`: httpOnly, Secure (prod only), SameSite=Lax, Path=/, 15 min TTL.
  - `app_refresh`: httpOnly, Secure (prod only), SameSite=Lax, Path=/, 7 day TTL.
  - Refresh rotates on use: the old token row is deleted and a new pair is
    issued.

Each route resolves a per-request `UserRepository` via
`Depends(get_db_session)` (see `db/session.py`) — there is no shared
app-state repository singleton; every request gets its own `AsyncSession`
with auto commit/rollback.
"""

from __future__ import annotations

import os

import jwt
from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi import Cookie as CookieParam
from sqlalchemy.ext.asyncio import AsyncSession

from auth.dependencies import get_current_user
from auth.models import LoginRequest, UserCreate, UserResponse
from auth.passwords import hash_password, verify_password
from auth.repository import UserRepository
from auth.tokens import (
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
    hash_refresh_token,
)
from db.session import get_db_session

router = APIRouter(prefix="/auth", tags=["auth"])

ACCESS_COOKIE = "app_access"
REFRESH_COOKIE = "app_refresh"
ACCESS_MAX_AGE = 15 * 60
REFRESH_MAX_AGE = 7 * 24 * 60 * 60
INVALID_CREDENTIALS_MESSAGE = "Invalid email or password"


def _is_production() -> bool:
    return os.environ.get("NODE_ENV") == "production" or os.environ.get("ENV") == "production"


async def get_user_repository(
    session: AsyncSession = Depends(get_db_session),
) -> UserRepository:
    """Build a per-request `UserRepository` bound to the request's
    `AsyncSession` (auto commit/rollback handled by `get_db_session`)."""
    return UserRepository(session)


def _set_auth_cookies(response: Response, *, access_token: str, refresh_token: str) -> None:
    secure = _is_production()
    response.set_cookie(
        ACCESS_COOKIE,
        access_token,
        max_age=ACCESS_MAX_AGE,
        httponly=True,
        secure=secure,
        samesite="lax",
        path="/",
    )
    response.set_cookie(
        REFRESH_COOKIE,
        refresh_token,
        max_age=REFRESH_MAX_AGE,
        httponly=True,
        secure=secure,
        samesite="lax",
        path="/",
    )


def _clear_auth_cookies(response: Response) -> None:
    response.delete_cookie(ACCESS_COOKIE, path="/")
    response.delete_cookie(REFRESH_COOKIE, path="/")


async def _issue_token_pair(response: Response, repo: UserRepository, *, user: dict) -> None:
    access_token = create_access_token(
        user_id=user["id"], email=user["email"], role=user["role"], tier=user["tier"]
    )
    refresh_token = create_refresh_token(user_id=user["id"])
    await repo.store_refresh_token(user_id=user["id"], token_hash=hash_refresh_token(refresh_token))
    _set_auth_cookies(response, access_token=access_token, refresh_token=refresh_token)


@router.post("/register", status_code=201)
async def register(
    data: UserCreate,
    response: Response,
    repo: UserRepository = Depends(get_user_repository),
) -> dict:
    """Create a new user and immediately log them in (sets auth cookies).

    Responds 409 when the email is already registered.
    """
    existing = await repo.get_by_email(data.email)
    if existing is not None:
        raise HTTPException(status_code=409, detail="Email already registered")

    password_hash = hash_password(data.password)
    row = await repo.create_user(email=data.email, password_hash=password_hash, role=data.role)

    user = {"id": str(row.id), "email": row.email, "role": row.role, "tier": row.tier}
    await _issue_token_pair(response, repo, user=user)
    return {"user": user}


@router.post("/login")
async def login(
    data: LoginRequest,
    response: Response,
    repo: UserRepository = Depends(get_user_repository),
) -> dict:
    """Validate credentials and set `app_access`/`app_refresh` cookies.

    Responds 401 for both "unknown email" and "wrong password" with the
    same generic message — never reveal whether the email exists.
    """
    row = await repo.get_by_email(data.email)
    if row is None or not verify_password(data.password, row.password_hash):
        raise HTTPException(status_code=401, detail=INVALID_CREDENTIALS_MESSAGE)

    user = {"id": str(row.id), "email": row.email, "role": row.role, "tier": row.tier}
    await _issue_token_pair(response, repo, user=user)
    return {"user": user}


@router.post("/logout")
async def logout(
    response: Response,
    repo: UserRepository = Depends(get_user_repository),
    app_refresh: str | None = CookieParam(default=None),
) -> dict:
    """Clear auth cookies and delete the refresh token row so the session
    cannot be resurrected via `/auth/refresh`."""
    if app_refresh:
        await repo.delete_refresh_token(hash_refresh_token(app_refresh))
    _clear_auth_cookies(response)
    return {"status": "logged_out"}


@router.post("/refresh")
async def refresh(
    response: Response,
    repo: UserRepository = Depends(get_user_repository),
    app_refresh: str | None = CookieParam(default=None),
) -> dict:
    """Rotate the refresh token: validate it server-side (signature AND DB
    lookup — a valid signature alone is not enough), delete the old row,
    then issue a new access/refresh pair."""
    if not app_refresh:
        raise HTTPException(status_code=401, detail="Not authenticated")

    try:
        payload = decode_refresh_token(app_refresh)
    except jwt.InvalidTokenError as exc:
        raise HTTPException(status_code=401, detail="Invalid refresh token") from exc

    token_hash = hash_refresh_token(app_refresh)
    stored = await repo.get_refresh_token(token_hash)
    if stored is None:
        raise HTTPException(status_code=401, detail="Refresh token revoked or unknown")

    row = await repo.get_by_id(payload["sub"])
    if row is None:
        raise HTTPException(status_code=401, detail="User no longer exists")

    await repo.delete_refresh_token(token_hash)
    user = {"id": str(row.id), "email": row.email, "role": row.role, "tier": row.tier}
    await _issue_token_pair(response, repo, user=user)
    return {"user": user}


@router.get("/me", response_model=UserResponse)
async def me(
    user: dict = Depends(get_current_user),
    repo: UserRepository = Depends(get_user_repository),
) -> dict:
    """Return the authenticated user's current profile, re-read from the DB
    (not only the JWT claims) so `active_thread_id` is always fresh."""
    row = await repo.get_by_id(user["id"])
    if row is None:
        raise HTTPException(status_code=401, detail="User no longer exists")
    return {
        "id": str(row.id),
        "email": row.email,
        "role": row.role,
        "tier": row.tier,
        "active_thread_id": row.active_thread_id,
    }
