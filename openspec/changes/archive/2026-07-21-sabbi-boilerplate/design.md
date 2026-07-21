# Design: Bootstrap sabbi-wan-kenobi as Reusable Chat Assistant Boilerplate

## Technical Approach

Hybrid copy-and-rebuild from boba-fett-v3. Verbatim-copy infrastructure (root config, CI/CD, Docker, Makefile) with name substitution. Rebuild the DB layer from raw asyncpg to SQLAlchemy async + Alembic. Refactor the auth module to use SQLAlchemy models/sessions instead of direct pool queries. Strip agent to a single greeting node and frontend to chat + login.

## Architecture Decisions

### Decision: SQLAlchemy Async Engine + Alembic Migrations

| Option | Tradeoff | Decision |
|--------|----------|----------|
| SQLAlchemy async + Alembic | Full ORM, migration history, explicit schema versioning | **Chosen** |
| Raw asyncpg + schema.sql auto-apply (boba-fett-v3 pattern) | Simple, fast, but no migration history; breaks on schema evolution | Rejected |
| SQLModel | Merges Pydantic + SQLAlchemy but adds coupling, less mature async | Rejected |

**Rationale**: A boilerplate must support schema evolution from day one. Alembic provides versioned migrations. SQLAlchemy async (via `AsyncSession` + `asyncpg` driver) keeps the same asyncpg performance under the hood while giving ORM expressiveness. The `db/connection.py` singleton pool pattern from boba-fett-v3 is replaced by `create_async_engine` + `async_sessionmaker`.

### Decision: Auth Repository Refactored to SQLAlchemy Sessions

| Option | Tradeoff | Decision |
|--------|----------|----------|
| Rewrite `UserRepository` to accept `AsyncSession` instead of `asyncpg.Pool` | Clean separation, testable with session mocking | **Chosen** |
| Keep raw asyncpg alongside SQLAlchemy (dual DB access) | Works but defeats the purpose of adopting an ORM | Rejected |

**Rationale**: The auth module (`auth/repository.py`) currently uses raw `pool.fetchrow`/`pool.execute`. Converting to `session.execute(select(...))` aligns the entire backend on one DB access pattern. Token, password, dependency, and model modules are domain-pure (no DB calls) and copy nearly verbatim with only a cookie-name rename.

### Decision: FastAPI Dependency Injection via `async_sessionmaker`

| Option | Tradeoff | Decision |
|--------|----------|----------|
| `Depends(get_db_session)` yielding `AsyncSession` per request | Standard FastAPI pattern, auto-commit/rollback | **Chosen** |
| Attach session factory to `app.state` (boba-fett-v3 pattern with pool) | Works but less idiomatic for SQLAlchemy | Rejected |

**Rationale**: FastAPI's `Depends` + `async with session` pattern is the standard SQLAlchemy-FastAPI integration. Each request gets its own session, committed on success, rolled back on error.

### Decision: Minimal LangGraph Agent (Single Chatbot Node)

| Option | Tradeoff | Decision |
|--------|----------|----------|
| Single `chatbot` node: `START -> chatbot -> END` | Minimal, demonstrates the pattern, no domain coupling | **Chosen** |
| Include tool-call routing example | More realistic but adds complexity for a boilerplate | Rejected |

**Rationale**: The boilerplate agent must be a blank canvas. Adopters add their own tools/nodes. The graph structure matches the CLAUDE.md scaffold pattern from boba-fett-v3 section "5. Graph definition".

### Decision: Frontend Runtime (useLangGraphRuntime, not useExternalStoreRuntime)

| Option | Tradeoff | Decision |
|--------|----------|----------|
| `useLangGraphRuntime` (assistant-ui built-in) | Zero custom streaming code, works out of the box with LangGraph dev server | **Chosen** |
| `useExternalStoreRuntime` (boba-fett-v3 custom runtime) | Full control, but requires custom SSE endpoints, complex client code | Rejected |

**Rationale**: boba-fett-v3's custom runtime exists because SABBI needs domain-specific streaming (progress steps, reasoning events, tool-call display). A boilerplate should use the simplest working runtime. `useLangGraphRuntime` connects directly to the LangGraph server through the proxy route with near-zero frontend code.

### Decision: Cookie Name Prefix

| Option | Tradeoff | Decision |
|--------|----------|----------|
| Generic `app_access` / `app_refresh` | Domain-free, adopters rename once | **Chosen** |
| Keep `sabbi_access` / `sabbi_refresh` | Would leak SABBI naming into a boilerplate | Rejected |

**Rationale**: Boilerplate must be domain-free. The cookie name appears in `auth/dependencies.py`, `auth_routes.py`, `middleware.ts`, and `fetchWithAuth.ts`.

## Data Flow

### Auth Flow

```
Browser ──POST /api/auth/login──→ Next.js proxy ──→ FastAPI auth_routes
                                                        │
                                                 SQLAlchemy session
                                                        │
                                                   PostgreSQL
                                                        │
                                              ←── Set-Cookie: app_access, app_refresh
```

### Chat Flow

```
Browser ──assistant-ui──→ Next.js proxy ──→ LangGraph dev server (:2024)
                              │                      │
                         /api/* route           chatbot node
                              │                      │
                    isFastApiPath? ──No──→ LANGGRAPH_API_URL
                         │Yes
                    PORTFOLIO_API_URL ──→ FastAPI (:3003)
```

### DB Session Flow (FastAPI)

```
FastAPI request ──Depends(get_db_session)──→ AsyncSession
                                                │
                                          yield session
                                                │
                                         route handler
                                                │
                                      commit / rollback
```

## File Changes

| File | Action | Description |
|------|--------|-------------|
| `package.json` | Create | Root workspace config (`workspaces: ["apps/*", "packages/*"]`) |
| `turbo.json` | Create | Turborepo tasks: dev, build, lint, test |
| `.yarnrc.yml` | Create | Yarn 4 Berry config (`nodeLinker: node-modules`) |
| `.gitignore` | Create | Node, Python, env, Docker ignore rules |
| `.dockerignore` | Create | Build context exclusions |
| `Makefile` | Create | Copy from boba-fett-v3 with added `migrate` and `seed` targets |
| `.env.example` | Create | All env vars with placeholder values |
| `CLAUDE.md` | Create | Boilerplate-specific build guide (no SABBI domain) |
| **apps/backend/** | | |
| `apps/backend/package.json` | Create | Turborepo scripts (dev, dev:graph, dev:api, lint, test) |
| `apps/backend/pyproject.toml` | Create | Replace asyncpg-only deps with SQLAlchemy + Alembic |
| `apps/backend/langgraph.json` | Create | Copy verbatim from boba-fett-v3 |
| `apps/backend/requirements.txt` | Create | Pinned from pyproject.toml |
| `apps/backend/.env.example` | Create | Backend env vars with placeholders |
| `apps/backend/Dockerfile` | Create | Add `alembic upgrade head` before CMD |
| `apps/backend/alembic.ini` | Create | Alembic config pointing to `src/db/migrations` |
| `apps/backend/src/db/__init__.py` | Create | Empty |
| `apps/backend/src/db/base.py` | Create | SQLAlchemy `DeclarativeBase`, `async_engine`, `async_sessionmaker` |
| `apps/backend/src/db/models.py` | Create | `User` and `RefreshToken` SQLAlchemy models |
| `apps/backend/src/db/session.py` | Create | `get_db_session` FastAPI dependency (yields `AsyncSession`) |
| `apps/backend/src/db/seed.py` | Create | Idempotent admin seeding via SQLAlchemy (adapted from `auth/seed.py`) |
| `apps/backend/src/db/migrations/env.py` | Create | Alembic async migration env |
| `apps/backend/src/db/migrations/versions/001_initial_users.py` | Create | Initial migration: users + refresh_tokens tables |
| `apps/backend/src/auth/__init__.py` | Create | Re-export auth public API |
| `apps/backend/src/auth/passwords.py` | Create | Copy verbatim from boba-fett-v3 |
| `apps/backend/src/auth/tokens.py` | Create | Copy verbatim (domain-pure, no DB) |
| `apps/backend/src/auth/models.py` | Create | Pydantic request/response models (copy, remove domain fields) |
| `apps/backend/src/auth/dependencies.py` | Create | Copy, rename cookie to `app_access` |
| `apps/backend/src/auth/repository.py` | Create | Rewrite: `AsyncSession` instead of `asyncpg.Pool` |
| `apps/backend/src/api/__init__.py` | Create | Empty |
| `apps/backend/src/api/routes.py` | Create | FastAPI app with lifespan, health check, example CRUD |
| `apps/backend/src/api/auth_routes.py` | Create | Copy, rename cookies to `app_access`/`app_refresh`, use SQLAlchemy session |
| `apps/backend/src/agent/__init__.py` | Create | Empty |
| `apps/backend/src/agent/state.py` | Create | Copy verbatim from boba-fett-v3 |
| `apps/backend/src/agent/graph.py` | Create | Minimal chatbot node (copy scaffold from CLAUDE.md) |
| **apps/web/** | | |
| `apps/web/package.json` | Create | Next.js + assistant-ui + React 19 deps |
| `apps/web/next.config.ts` | Create | `output: "standalone"` |
| `apps/web/tailwind.config.ts` | Create | Minimal Tailwind 4 config |
| `apps/web/tsconfig.json` | Create | Standard Next.js tsconfig with `@/` alias |
| `apps/web/.env.example` | Create | `LANGGRAPH_API_URL`, `PORTFOLIO_API_URL` |
| `apps/web/Dockerfile` | Create | Copy from boba-fett-v3, rename PM2 app name |
| `apps/web/ecosystem.config.js` | Create | PM2 config, rename app name |
| `apps/web/middleware.ts` | Create | Copy, rename cookie names to `app_access`/`app_refresh` |
| `apps/web/app/layout.tsx` | Create | Root layout with AuthProvider (stripped domain fonts/metadata) |
| `apps/web/app/globals.css` | Create | Tailwind imports |
| `apps/web/app/page.tsx` | Create | Simple chat page: `<MyAssistant />` full-height |
| `apps/web/app/login/page.tsx` | Create | Generic login form (strip SABBI branding/colors/copy) |
| `apps/web/app/assistant.tsx` | Create | `useLangGraphRuntime` wrapper (not custom external-store) |
| `apps/web/app/api/[...path]/route.ts` | Create | Proxy route (simplified: `/auth/*` -> FastAPI, else -> LangGraph) |
| `apps/web/components/auth/AuthProvider.tsx` | Create | Copy, rename cookie refs, strip domain error messages |
| `apps/web/lib/fetchWithAuth.ts` | Create | Copy verbatim (domain-pure) |
| `apps/web/lib/chatApi.ts` | Create | `createClient()` factory for LangGraph SDK |
| **packages/shared/** | | |
| `packages/shared/package.json` | Create | Workspace placeholder |
| `packages/shared/src/index.ts` | Create | Example types: `Message`, `User`, `ApiResponse` with `// EXAMPLE` markers |
| **.github/workflows/** | | |
| `.github/workflows/ci.yml` | Create | Copy, rename project references |
| `.github/workflows/deploy-frontend.yml` | Create | Copy, rename container/secret names |
| `.github/workflows/deploy-backend.yml` | Create | Copy, add `alembic upgrade head` to Docker CMD, rename secrets |

## Interfaces / Contracts

### SQLAlchemy Base + Engine (`apps/backend/src/db/base.py`)

```python
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase
import os

DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/myapp"
)

engine = create_async_engine(DATABASE_URL, echo=False, pool_size=5, max_overflow=10)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

class Base(DeclarativeBase):
    pass
```

### User SQLAlchemy Model (`apps/backend/src/db/models.py`)

```python
import uuid
from datetime import datetime, timezone
from sqlalchemy import String, DateTime, ForeignKey, Text, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from db.base import Base

class User(Base):
    __tablename__ = "users"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String, nullable=False)
    role: Mapped[str] = mapped_column(String, nullable=False, default="user")
    active_thread_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    refresh_tokens: Mapped[list["RefreshToken"]] = relationship(back_populates="user", cascade="all, delete-orphan")

class RefreshToken(Base):
    __tablename__ = "refresh_tokens"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    token_hash: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    user: Mapped["User"] = relationship(back_populates="refresh_tokens")
    __table_args__ = (Index("idx_refresh_tokens_user", "user_id"),)
```

### FastAPI DB Session Dependency (`apps/backend/src/db/session.py`)

```python
from collections.abc import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession
from db.base import async_session

async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    async with async_session() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
```

### Auth Repository (SQLAlchemy version)

```python
class UserRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_email(self, email: str) -> User | None:
        result = await self.session.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()
    # ... same methods, using session.execute(select/insert/update/delete)
```

### Proxy Route Simplification

```typescript
// Boilerplate proxy: only /auth/* goes to FastAPI; everything else to LangGraph
const isFastApiPath = (path: string) =>
  path.startsWith("/auth/");
```

### Boilerplate Assistant (`apps/web/app/assistant.tsx`)

```tsx
"use client";
import { AssistantRuntimeProvider } from "@assistant-ui/react";
import { useLangGraphRuntime } from "@assistant-ui/react-langgraph";
import { createClient } from "@/lib/chatApi";
import { Thread } from "@/components/assistant-ui/thread";

const client = createClient();

export function MyAssistant() {
  const runtime = useLangGraphRuntime({ client, graphId: "agent" });
  return (
    <AssistantRuntimeProvider runtime={runtime}>
      <Thread />
    </AssistantRuntimeProvider>
  );
}
```

### Alembic Async env.py Pattern

```python
# apps/backend/src/db/migrations/env.py
from alembic import context
from sqlalchemy.ext.asyncio import create_async_engine
from db.base import Base, DATABASE_URL

def do_run_migrations(connection):
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()

async def run_async_migrations():
    engine = create_async_engine(DATABASE_URL)
    async with engine.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await engine.dispose()
```

### Backend Dockerfile (with Alembic)

```dockerfile
FROM python:3.11-slim AS base
WORKDIR /app
COPY . .
RUN pip install --no-cache-dir gunicorn alembic && pip install --no-cache-dir -e .
RUN useradd --system --no-create-home appuser
USER appuser
EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && gunicorn api.routes:app --bind 0.0.0.0:8000 --workers 4 --worker-class uvicorn.workers.UvicornWorker --timeout 120 --graceful-timeout 30 --access-logfile -"]
```

### .env.example

```env
# Database
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/myapp

# Auth
JWT_SECRET=change-me-to-a-random-secret
JWT_REFRESH_SECRET=change-me-to-another-random-secret
ADMIN_EMAIL=admin@example.com
ADMIN_PASSWORD=changeme123

# LLM
ANTHROPIC_API_KEY=sk-ant-your-key-here

# LangSmith (optional)
LANGSMITH_API_KEY=your-langsmith-key
LANGSMITH_TRACING=false
LANGSMITH_PROJECT=my-chat-app

# Frontend
LANGGRAPH_API_URL=http://localhost:2024
PORTFOLIO_API_URL=http://localhost:3003
```

## Directory Structure

```
sabbi-wan-kenobi/
├── .github/workflows/
│   ├── ci.yml
│   ├── deploy-frontend.yml
│   └── deploy-backend.yml
├── apps/
│   ├── backend/
│   │   ├── src/
│   │   │   ├── agent/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── graph.py          # START -> chatbot -> END
│   │   │   │   └── state.py          # AgentState with messages
│   │   │   ├── api/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── routes.py         # FastAPI app + health + example CRUD
│   │   │   │   └── auth_routes.py    # /auth/login, /auth/logout, /auth/refresh, /auth/me
│   │   │   ├── auth/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── dependencies.py   # get_current_user (cookie: app_access)
│   │   │   │   ├── models.py         # Pydantic: LoginRequest, UserResponse, UserCreate
│   │   │   │   ├── passwords.py      # bcrypt hash/verify
│   │   │   │   ├── repository.py     # UserRepository(AsyncSession)
│   │   │   │   └── tokens.py         # JWT create/decode/hash
│   │   │   └── db/
│   │   │       ├── __init__.py
│   │   │       ├── base.py           # engine, async_session, Base
│   │   │       ├── models.py         # User, RefreshToken ORM models
│   │   │       ├── session.py        # get_db_session dependency
│   │   │       ├── seed.py           # Idempotent admin seeding
│   │   │       └── migrations/
│   │   │           ├── env.py        # Alembic async env
│   │   │           ├── script.py.mako
│   │   │           └── versions/
│   │   │               └── 001_initial_users.py
│   │   ├── alembic.ini
│   │   ├── pyproject.toml
│   │   ├── package.json
│   │   ├── langgraph.json
│   │   ├── .env.example
│   │   └── Dockerfile
│   └── web/
│       ├── app/
│       │   ├── layout.tsx
│       │   ├── page.tsx              # Chat page
│       │   ├── globals.css
│       │   ├── assistant.tsx         # useLangGraphRuntime
│       │   ├── login/
│       │   │   └── page.tsx          # Generic login form
│       │   └── api/
│       │       └── [...path]/
│       │           └── route.ts      # Proxy to FastAPI/LangGraph
│       ├── components/
│       │   ├── auth/
│       │   │   └── AuthProvider.tsx
│       │   └── assistant-ui/
│       │       └── thread.tsx        # Default assistant-ui Thread component
│       ├── lib/
│       │   ├── chatApi.ts            # createClient() for LangGraph SDK
│       │   └── fetchWithAuth.ts      # 401 -> refresh -> retry
│       ├── middleware.ts             # Route guard (app_access/app_refresh)
│       ├── next.config.ts
│       ├── tailwind.config.ts
│       ├── tsconfig.json
│       ├── .env.example
│       ├── Dockerfile
│       ├── ecosystem.config.js
│       └── package.json
├── packages/
│   └── shared/
│       ├── src/
│       │   └── index.ts              # Example types with // EXAMPLE markers
│       └── package.json
├── package.json
├── turbo.json
├── .yarnrc.yml
├── .gitignore
├── .dockerignore
├── .env.example
├── Makefile
└── CLAUDE.md
```

## Testing Strategy

| Layer | What to Test | Approach |
|-------|-------------|----------|
| Unit | Password hashing, JWT encode/decode, token expiry | pytest + pytest-asyncio, no DB needed |
| Unit | SQLAlchemy models (schema correctness) | pytest with in-memory or test DB |
| Integration | Auth endpoints (login/logout/refresh/me) | pytest + httpx `AsyncClient` against FastAPI `TestClient`, SQLite or test Postgres |
| Integration | Alembic migrations (upgrade/downgrade) | pytest fixture: apply migrations to test DB, verify schema |
| E2E | Chat page loads, login flow works | Manual verification in first iteration; Playwright later |

## Migration / Rollout

No migration required (greenfield). On first deploy:
1. `alembic upgrade head` runs automatically in Docker CMD before Gunicorn starts
2. `seed.py` creates the admin user from `ADMIN_EMAIL`/`ADMIN_PASSWORD` env vars on FastAPI lifespan startup
3. Adopters clone, `cp .env.example .env`, fill in values, `make install && make dev`

## Open Questions

- [ ] Whether to include `@assistant-ui/react-langgraph` as a dependency (it may need specific version pinning against `@langchain/langgraph-sdk`)
- [ ] Whether the boilerplate FastAPI app should include a sample CRUD endpoint beyond health check, or leave that entirely to adopters
