# CLAUDE.md — Boilerplate Build Guide

This file is the entry point for anyone (human or AI agent) extending this boilerplate into a real product. It describes the stack, the directory layout, and the conventions to follow when adding features.

## What This Boilerplate Is

A minimal, production-shaped chat assistant starter:

- **Frontend**: Next.js 15 + React 19 + Tailwind 4 + `@assistant-ui/react`
- **Backend**: FastAPI + SQLAlchemy (async) + Alembic
- **Agent**: LangGraph, single chatbot node
- **Auth**: JWT access/refresh tokens in httpOnly cookies, bcrypt password hashing
- **Monorepo**: Yarn 4 workspaces + Turborepo

Everything here is a working skeleton, not a finished product. Example types, routes, and the agent graph are intentionally minimal so you can replace them with your own domain.

## Repository Layout

```
apps/
  web/        # Next.js frontend
  backend/    # FastAPI + LangGraph backend
packages/
  shared/     # Cross-app TypeScript types (replace the examples)
```

## Stack Details

### Database Layer

The backend uses **SQLAlchemy async** (not raw `asyncpg` queries) with **Alembic** for migrations. This is a deliberate choice: schema changes must go through versioned migrations, never ad-hoc SQL run at startup.

- `apps/backend/src/db/base.py` — async engine, session factory, and `DeclarativeBase`
- `apps/backend/src/db/models.py` — ORM models (`User`, `RefreshToken` out of the box)
- `apps/backend/src/db/session.py` — `get_db_session()` FastAPI dependency, one `AsyncSession` per request, auto commit/rollback
- `apps/backend/src/db/migrations/` — Alembic environment and versioned migration scripts

**Adding a table**: define the model in `db/models.py`, then generate a migration:

```bash
cd apps/backend
alembic revision --autogenerate -m "add my_table"
alembic upgrade head
```

Do not create tables by running raw SQL at app startup. Every schema change is a migration.

### Auth Module

`apps/backend/src/auth/` implements email/password login with JWT access + refresh tokens stored in httpOnly cookies (`app_access`, `app_refresh`).

- `passwords.py` — bcrypt hash/verify (domain-pure, no DB)
- `tokens.py` — JWT create/decode/hash (domain-pure, no DB)
- `repository.py` — `UserRepository(session: AsyncSession)`, all queries go through SQLAlchemy
- `dependencies.py` — `get_current_user` FastAPI dependency, reads the access cookie
- `models.py` — Pydantic request/response schemas

If you add new protected data, reuse `get_current_user` as a dependency rather than parsing cookies yourself.

### Agent

`apps/backend/src/agent/graph.py` defines a single-node LangGraph graph: `START -> chatbot -> END`. This is the blank canvas — add your own nodes, tools, and routing here. `state.py` defines the shared `AgentState` (a message list) that flows through the graph.

The agent runs as its own process (`langgraph dev`, port 2024 by default) independent of the FastAPI process (port 3003 by default). Keep it that way — the agent should not import FastAPI route modules, and FastAPI should not import graph internals directly.

### REST API

`apps/backend/src/api/routes.py` is the FastAPI app: health check, CORS, and app lifespan (DB dependency setup + optional admin seeding). `auth_routes.py` holds `/auth/login`, `/auth/logout`, `/auth/refresh`, `/auth/me`.

Add new domain routes as new route modules under `src/api/`, mounted in `routes.py`. Keep route handlers thin — push logic into repository/service modules, not into the handler body.

### Frontend

`apps/web/app/assistant.tsx` wires up `useLangGraphRuntime` from `@assistant-ui/react-langgraph`, pointed at the LangGraph server through the Next.js proxy route (`apps/web/app/api/[...path]/route.ts`). The proxy sends `/auth/*` requests to the FastAPI backend (`API_URL`) and everything else to the LangGraph server (`LANGGRAPH_API_URL`).

`middleware.ts` guards routes: no valid session cookie redirects to `/login`. `components/auth/AuthProvider.tsx` wraps the app and exposes auth state to client components. `lib/fetchWithAuth.ts` wraps `fetch` with automatic 401 -> refresh -> retry.

### Shared Package

`packages/shared/src/index.ts` holds example TypeScript types (`Message`, `User`, `ApiResponse`) shared between frontend and any future service. Every export is marked `// EXAMPLE — replace with your domain`. Replace them with your actual domain types as the project grows; do not leave the examples in place once real types exist.

## Local Development

```bash
cp .env.example .env
# fill in real values in .env

make install   # yarn install + backend pip install
make migrate   # alembic upgrade head
make seed      # create the admin user from ADMIN_EMAIL/ADMIN_PASSWORD
make dev       # runs web + backend + agent in parallel via turbo
```

Individual services:

```bash
yarn dev:web       # Next.js only
yarn dev:backend   # FastAPI + LangGraph via turbo filter
yarn dev:graph     # LangGraph dev server only
yarn dev:api       # FastAPI only
```

## Conventions

- **No raw SQL at runtime.** Schema changes are Alembic migrations. Queries go through SQLAlchemy `session.execute(select(...))`.
- **Domain-pure modules stay domain-pure.** `passwords.py`, `tokens.py`, and `state.py` do not import the DB layer. Keep it that way when extending them.
- **One DB session per request.** Use `Depends(get_db_session)`; don't create ad-hoc engines or sessions inside route handlers.
- **The agent graph has no tools by default.** Add tools deliberately, one at a time, with tests for each.
- **Cookies are `app_access` / `app_refresh`.** Rename them once, at the start of a real project, not scattered across files later.
- **Replace example types before shipping.** Anything marked `// EXAMPLE` in `packages/shared` is a placeholder, not a contract.

## Environment Variables

See `.env.example` at the repo root (shared dev values) and `apps/web/.env.example` / `apps/backend/.env.example` for per-app variables. Never commit a real `.env` file — it is gitignored by default.

## Adding a New Feature (Checklist)

1. Model: add/modify SQLAlchemy models in `db/models.py`, generate an Alembic migration.
2. Repository: add query methods to a repository class that takes an `AsyncSession`.
3. Route: add a FastAPI route module, mount it in `routes.py`, protect it with `Depends(get_current_user)` if needed.
4. Shared types: if the frontend needs the shape, add a type to `packages/shared/src/index.ts` (replacing an EXAMPLE type if applicable).
5. Frontend: consume the API through `fetchWithAuth` or the LangGraph client (`lib/chatApi.ts`), never bypassing the proxy route.
6. Tests: unit tests for domain-pure logic, integration tests for routes and migrations.
