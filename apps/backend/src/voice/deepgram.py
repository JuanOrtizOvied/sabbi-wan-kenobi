"""Deepgram temporary-key minting for browser-direct Spanish STT.

Domain-pure: uses `httpx` directly for the REST call rather than the
`deepgram-sdk` package, to keep the dependency surface small (design
decision: browser connects directly to Deepgram over WS using a
short-TTL temp token minted here by FastAPI).
"""

from __future__ import annotations

from typing import Any

import httpx

DEEPGRAM_API_BASE = "https://api.deepgram.com/v1"
DEEPGRAM_WS_URL = "wss://api.deepgram.com/v1/listen"
MAX_TTL_SECONDS = 10


async def create_temp_token(api_key: str, ttl: int = 10) -> dict[str, Any]:
    """Mint a Deepgram temporary key scoped to Spanish STT.

    `ttl` is capped at `MAX_TTL_SECONDS` (spec: voice-chat "STT Token
    Minting" — TTL <= 10s) regardless of the caller-supplied value.
    Returns `{"token": str, "url": str}` — `url` is the Deepgram listen
    WS endpoint pre-configured for Spanish (`language=es`).
    """
    capped_ttl = min(ttl, MAX_TTL_SECONDS)

    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{DEEPGRAM_API_BASE}/auth/grant",
            headers={"Authorization": f"Token {api_key}"},
            json={
                "scopes": ["usage:write"],
                "time_to_live_in_seconds": capped_ttl,
            },
        )
        response.raise_for_status()
        body = response.json()

    return {
        "token": body["key"],
        "url": f"{DEEPGRAM_WS_URL}?language=es&model=nova-2",
        "expires_in": capped_ttl,
    }
