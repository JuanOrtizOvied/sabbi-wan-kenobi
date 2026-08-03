"""Pydantic request/response models for auth endpoints.

Covers `POST /auth/login`, `GET /auth/me`, and `POST /admin/users`.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

Role = str  # "user" | "admin" — validated via Field pattern below


class LoginRequest(BaseModel):
    email: str
    password: str


class UserResponse(BaseModel):
    id: str
    email: str
    role: str
    tier: str
    active_thread_id: str | None = None


class ThreadUpdate(BaseModel):
    thread_id: str


class UserCreate(BaseModel):
    email: str
    password: str = Field(min_length=8)
    role: str = Field(default="user", pattern="^(user|admin)$")
