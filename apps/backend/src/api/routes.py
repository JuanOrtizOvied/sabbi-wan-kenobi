"""FastAPI application entrypoint.

Wires the auth router, exposes a health check, and includes a generic
example CRUD resource. This is a blank-canvas boilerplate — no
application-specific domain routes are included here. Adopters add their
own routers under `src/api/` and `include_router` them below.
"""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from typing import AsyncIterator
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from api.auth_routes import router as auth_router
from api.voice_routes import router as voice_router
from db.base import engine
from db.seed import seed_admin


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Seed the admin user on startup, dispose the DB engine on shutdown."""
    await seed_admin()
    yield
    await engine.dispose()


app = FastAPI(title="My App API", lifespan=lifespan)

# Adopters: set CORS_ORIGINS (comma-separated) once a real frontend origin
# is known. Defaults to the local Next.js dev server.
_cors_origins = os.environ.get("CORS_ORIGINS", "http://localhost:3000").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(voice_router)


@app.get("/health")
async def health_check() -> dict:
    """Liveness check — always returns 200 while the process is up."""
    return {"status": "ok"}


# ---------------------------------------------------------------------------
# EXAMPLE — generic in-memory CRUD resource.
#
# This is a boilerplate placeholder demonstrating route shape, request/
# response models, and error handling. It intentionally does NOT touch the
# database: no "items" table exists in `db/models.py`. Replace it with a
# real domain model, an Alembic migration, and a `Depends(get_db_session)`
# repository once you have actual persisted data — see `auth/repository.py`
# for that pattern.
# ---------------------------------------------------------------------------


class ItemCreate(BaseModel):
    """EXAMPLE payload — replace with your real domain schema."""

    name: str


class Item(BaseModel):
    """EXAMPLE resource — replace with your real domain schema."""

    id: str
    name: str


_example_items: dict[str, Item] = {}


@app.get("/items", tags=["example"])
async def list_items() -> list[Item]:
    """EXAMPLE endpoint — list example items (in-memory, not persisted)."""
    return list(_example_items.values())


@app.post("/items", status_code=201, tags=["example"])
async def create_item(data: ItemCreate) -> Item:
    """EXAMPLE endpoint — create an example item (in-memory, not persisted)."""
    item = Item(id=str(uuid4()), name=data.name)
    _example_items[item.id] = item
    return item


@app.get("/items/{item_id}", tags=["example"])
async def get_item(item_id: str) -> Item:
    """EXAMPLE endpoint — fetch a single example item."""
    item = _example_items.get(item_id)
    if item is None:
        raise HTTPException(status_code=404, detail=f"Item {item_id} not found")
    return item


@app.delete("/items/{item_id}", status_code=204, tags=["example"])
async def delete_item(item_id: str) -> None:
    """EXAMPLE endpoint — delete an example item."""
    if item_id not in _example_items:
        raise HTTPException(status_code=404, detail=f"Item {item_id} not found")
    del _example_items[item_id]
