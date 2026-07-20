"""Authentication module: password hashing, JWT tokens, request/response
models, FastAPI dependencies, and the SQLAlchemy-backed user repository."""

from __future__ import annotations

from auth.dependencies import get_current_user, require_admin
from auth.models import LoginRequest, ThreadUpdate, UserCreate, UserResponse
from auth.passwords import hash_password, verify_password
from auth.repository import UserRepository
from auth.tokens import (
    create_access_token,
    create_refresh_token,
    decode_access_token,
    decode_refresh_token,
    hash_refresh_token,
)

__all__ = [
    "hash_password",
    "verify_password",
    "create_access_token",
    "create_refresh_token",
    "decode_access_token",
    "decode_refresh_token",
    "hash_refresh_token",
    "get_current_user",
    "require_admin",
    "LoginRequest",
    "UserResponse",
    "ThreadUpdate",
    "UserCreate",
    "UserRepository",
]
