# Tasks: Bootstrap sabbi-wan-kenobi as Reusable Chat Assistant Boilerplate

Source: `proposal.md`, `design.md`, `specs/*/spec.md`.
Approach: hybrid copy (from `/Users/juan/PROJECTS/boba-fett-v3`, read-only reference) + rebuild.
Effort legend: **S** small (~<50 changed lines), **M** medium (~50-150), **L** large (~150-300).

> **Naming fix applied**: the design's `.env.example` used `PORTFOLIO_API_URL`, a leftover from SABBI.
> All tasks below use `API_URL` instead, in both `.env.example` files and `apps/web/app/api/[...path]/route.ts`.

## Progress Tracker

- [x] T00 — Git init
- [x] T01 — Root workspace config
- [x] T02 — Root ignore files
- [x] T03 — Makefile
- [x] T04 — Root env template (resolved manually — file present at `.env.example`, committed on slice 1 branch)
- [x] T05 — Root CLAUDE.md build guide
- [x] T06 — packages/shared workspace
- [x] T07 — SQLAlchemy base + async engine
- [x] T08 — SQLAlchemy models (User, RefreshToken)
- [x] T09 — DB session dependency
- [x] T10 — Alembic init + async env.py + initial migration
- [x] T11 — Idempotent admin seed script
- [x] T12 — Backend pyproject + requirements (complete: `pyproject.toml` done in slice 2, `requirements.txt` done in slice 3)
- [~] T20 — Backend package.json (pulled forward from rest-api slice; done)
- [x] T13 — Domain-pure auth utilities (passwords, tokens)
- [x] T14 — Auth Pydantic models
- [x] T15 — Auth dependencies (current-user resolution)
- [x] T16 — UserRepository rewritten for SQLAlchemy
- [x] T17 — FastAPI auth routes (login/register/logout/refresh/me)
- [x] T18 — FastAPI app, health check, example CRUD
- [x] T19 — LangGraph backend config
- [x] T21 — Agent state + minimal graph
- [x] T22 — Frontend workspace bootstrap (package.json/next.config.ts/tsconfig.json; no tailwind.config.ts — Tailwind v4 is CSS-first, see deviation note)
- [~] T23 — Frontend env template (content finalized, write blocked by permissions — see deviation note)
- [x] T27 — Root layout + globals.css (AuthProvider now wrapped, see slice 8)
- [x] T24 — Auth provider + middleware (AuthProvider.tsx built; fetchWithAuth.ts/chatApi.ts split — see slice 8 deviation note)
- [x] T25 — fetchWithAuth utility (copied verbatim, domain-pure)
- [x] T26 — Middleware + login page (route guard + generic English login form)
- [x] T28 — Chat page + assistant runtime + Thread component (`app/page.tsx`, `app/assistant.tsx`, `components/assistant-ui/thread.tsx`, `lib/chatApi.ts` — deferred from slice 8)
- [x] T29 — Proxy route (`app/api/[...path]/route.ts`, `API_URL` used, not `PORTFOLIO_API_URL`)
- [x] T30 — Backend Dockerfile (with Alembic)
- [x] T31 — Frontend Dockerfile + PM2 config
- [x] T32 — CI pipeline
- [x] T33 — Deploy workflows
- [ ] T35 — pending (final verification)

**Slice 1 (monorepo-scaffold, T00-T06) branch**: `feature/sabbi-boilerplate-01-monorepo-scaffold`, based on tracker branch `feature/sabbi-boilerplate` (based on `main`). 6/6 tasks complete; T04 resolved (file present and committed).

**Slice 2 (db-layer engine/models/session, T07-T09) branch**: `feature/sabbi-boilerplate-02-db-layer-engine`, based on `feature/sabbi-boilerplate-01-monorepo-scaffold`. T07-T09 complete. `apps/backend/package.json` (T20) and `apps/backend/pyproject.toml` (part of T12) were pulled forward into this slice as backend workspace bootstrap, since T07-T09 need a working `apps/backend` package to live in — see Deviations in apply-progress. `requirements.txt` (remainder of T12) deferred to slice 3 (T10-T12, migrations/seed/deps).

**Slice 3 (db-layer migrations/seed/deps, T10-T12 remainder) branch**: `feature/sabbi-boilerplate-03-db-layer-migrations`, based on `feature/sabbi-boilerplate-02-db-layer-engine`. T10 (Alembic init, async `env.py`, `001_initial_users.py` migration matching `db/models.py` exactly), T11 (`seed.py` idempotent admin seed, adapted to SQLAlchemy `AsyncSession`), and T12's remaining `requirements.txt` all complete. 267 changed lines vs parent branch — under the ~330 forecast and well under the 400-line budget. `seed.py` imports `auth.passwords.hash_password`, which does not exist yet — intentional forward reference resolved by the next (auth-module) slice, not a bug.

**Slice 4 (auth-module, T13-T16) branch**: `feature/sabbi-boilerplate-04-auth-module`, based on `feature/sabbi-boilerplate-03-db-layer-migrations`. T13 (`passwords.py` bcrypt hash/verify, `tokens.py` JWT create/decode, domain-pure, docstrings genericized — SABBI/openspec references stripped), T14 (folded into T13's commit set per the tasks.md task-group mapping — `tokens.py` covers T14's JWT scope), T15 (`auth/models.py` Pydantic request/response models, `auth/dependencies.py` FastAPI `get_current_user`/`require_admin`, cookie renamed `sabbi_access` -> `app_access`), T16 (`auth/repository.py` fully rewritten from `asyncpg.Pool` to `AsyncSession`, using `select`/`insert`/`delete` Core constructs via `session.execute()` — no raw SQL strings; added `create_user`, `delete_user_refresh_tokens` to match the design contract) all complete. `auth/__init__.py` re-exports the module's public API (passwords, tokens, dependencies, models, `UserRepository`) and resolves `db/seed.py`'s forward dependency on `auth.passwords.hash_password` from slice 3. 301 changed lines vs parent branch — within the ~400 forecast and under the 400-line budget. Zero domain leakage confirmed via `rg -i 'sabbi|portfolio|catalog'` across `apps/backend/src/auth/` (no matches).

**Slice 5 (rest-api, T17-T19; T20 already done) branch**: `feature/sabbi-boilerplate-05-rest-api`, based on `feature/sabbi-boilerplate-04-auth-module`. T17 (`api/auth_routes.py` — copied from boba-fett-v3, cookies renamed `sabbi_access`/`sabbi_refresh` -> `app_access`/`app_refresh`, rewired from `request.app.state.user_repo` (asyncpg-pool singleton) to a per-request `Depends(get_db_session) -> UserRepository(session)` dependency per design ADR "FastAPI Dependency Injection via async_sessionmaker"; added `POST /auth/register` — not present in the reference project — using the existing `UserCreate` model; dropped `PUT /me/thread` since no `set_active_thread_id`/`get_active_thread_id` repository methods exist and it wasn't in this slice's assigned endpoint list), T18 (`api/routes.py` — fresh FastAPI app, `lifespan` seeds admin via `db.seed.seed_admin()` on startup and disposes `db.base.engine` on shutdown, CORS middleware via `CORS_ORIGINS` env var (default `http://localhost:3000`), `GET /health` returning `{"status": "ok"}`, and a generic in-memory `/items` CRUD example clearly marked `EXAMPLE` — kept in-memory rather than backed by a fabricated table since no "items" model exists in `db/models.py` or the design), T19 (`langgraph.json` copied verbatim — points at `./src/agent/graph.py:graph`, which doesn't exist until the next slice, T21; same forward-dependency pattern as `seed.py` -> `auth.passwords` across slices 3-4) all complete. T20 (`apps/backend/package.json`) was verified unchanged and correct (already references `api.routes:app` as the uvicorn entrypoint) — no edits needed. 314 changed lines vs parent branch — within the ~400 forecast and under the 400-line budget. Zero domain leakage confirmed via `rg -i 'sabbi|portfolio|catalog|products?_id'` across `apps/backend/src/api/` (no matches) and `rg -n 'sabbi_access|sabbi_refresh|PORTFOLIO_API_URL'` (no matches).

> **Note**: this slice's launch prompt labeled "T17" as the FastAPI-app-with-health-check task and "T18" as the auth-routes task — inverted from this canonical `tasks.md`, where T17 = auth routes and T18 = FastAPI app/health/CRUD. Files were implemented per the canonical task-to-file mapping above (same deviation pattern as slice 2's T07 labeling mismatch); no functional impact, flagged for `sdd-verify`.

**Slice 6 (chat-agent, T21) branch**: `feature/sabbi-boilerplate-06-chat-agent`, based on `feature/sabbi-boilerplate-05-rest-api`. `agent/__init__.py` (empty package marker), `agent/state.py` (`AgentState` TypedDict with `messages: Annotated[list[AnyMessage], add_messages]` only — the SABBI category taxonomy present in boba-fett-v3's `state.py` was deliberately dropped, see deviation note below), `agent/graph.py` (single `chatbot` node calling `ChatAnthropic` with a generic "You are a helpful assistant." system prompt, model read from `ANTHROPIC_MODEL` env var defaulting to `claude-sonnet-4-20250514`; graph wiring is `START -> chatbot -> END`, no tools, no conditional edges) all complete. 62 changed lines vs parent branch — well under the ~100 forecast and the 400-line budget. Zero domain leakage confirmed via `rg -i 'sabbi|portfolio|catalog|products?_id'` across `apps/backend/src/agent/` (no matches). Resolves `langgraph.json`'s forward reference to `src/agent/graph.py` introduced in slice 5.

> **Deviation**: `tasks.md`'s T21 description says "copy verbatim" for `state.py`, but boba-fett-v3's `state.py` bundles a large SABBI-specific `CATEGORIES` portfolio taxonomy alongside `AgentState`. Copying that verbatim would violate this slice's explicit "no SABBI references whatsoever" instruction, so only the domain-free `AgentState` class was carried over; the taxonomy was left behind as out-of-scope domain data. No functional impact on the boilerplate contract (design only specifies `AgentState` as the state.py interface) — flagged for `sdd-verify`.

**Slice 7 (chat-frontend: workspace/env/layout, T22/T23/T27) branch**: `feature/sabbi-boilerplate-07-chat-frontend-workspace`, based on `feature/sabbi-boilerplate-06-chat-agent`. T22 (`apps/web/package.json` — Next 15.5, React 19.2, `@assistant-ui/react` 0.14.27 + `@assistant-ui/react-langgraph` 0.14.12 (peer-compatible with `@langchain/langgraph-sdk` ^1.8, pinned here to 1.9.27), Tailwind 4.3.3, `vitest`/`@testing-library/react`/`jsdom` dev deps; `next.config.ts` — `output: "standalone"` + monorepo `outputFileTracingRoot`; `tsconfig.json` — standard Next config with `@/*` path alias) and T27 (`app/layout.tsx` — generic "Chat Assistant" metadata, Inter font only, no `AuthProvider` import yet; `app/globals.css` — Tailwind v4 `@import "tailwindcss"` plus only the `assistant-markdown` prose utility classes needed by the chat thread renderer, all SABBI color tokens/category taxonomy/animation classes dropped) complete. T23 (`apps/web/.env.example` with `LANGGRAPH_API_URL=http://localhost:2024` and `API_URL=http://localhost:3003`) content is finalized but the file write was blocked by the sandbox's permission rule denying writes to `.env*` paths — same blocker as T04 in slice 1; content recorded in apply-progress for manual creation, consistent with slice 1's resolution path. 195 changed lines vs parent branch — well under the ~240 forecast and the 400-line budget. Zero domain leakage confirmed via `rg -in 'sabbi|portfolio|dm.sans'` across `apps/web/` (no matches).

> **Deviation**: design.md's File Changes table lists `apps/web/tailwind.config.ts` under T22, but this slice's launch instructions listed only `package.json`/`next.config.ts`/`tsconfig.json` for T22, and Tailwind v4 is CSS-first (theme tokens live in `globals.css`'s `@theme inline` block, no JS/TS config file required for the base setup boba-fett-v3 itself uses `@tailwindcss/postcss` with no `tailwind.config.ts`). No `tailwind.config.ts` was created — flagged for `sdd-verify`.
>
> **Deviation**: design.md's File Changes table and T27's own `tasks.md` entry describe `app/layout.tsx` as wrapping `AuthProvider`, but `components/auth/AuthProvider.tsx` does not exist yet (it lands in slice 8, T25). Importing a non-existent module would break the Next.js build. `layout.tsx` was implemented without the `AuthProvider` wrapper and carries an inline comment noting slice 8 must add it — flagged for `sdd-verify` and for slice 8's launch prompt to explicitly update `layout.tsx`.

**Slice 8 (chat-frontend: auth/login, T24/T25/T26) branch**: `feature/sabbi-boilerplate-08-chat-frontend-auth`, based on `feature/sabbi-boilerplate-07-chat-frontend-workspace`. `apps/web/lib/fetchWithAuth.ts` (copied verbatim from boba-fett-v3 — already domain-pure, 401 → `/api/auth/refresh` → retry, no changes needed), `apps/web/components/auth/AuthProvider.tsx` (copied and adapted: `AuthUser` type stripped of the SABBI-specific `active_thread_id` field per this slice's explicit instruction, Spanish error strings ("Email o contraseña incorrectos") replaced with English ("Invalid email or password"), no cookie names referenced directly in this file since cookies are set server-side via `Set-Cookie` and read only by `middleware.ts`), `apps/web/middleware.ts` (copied, cookie constants renamed `sabbi_access`/`sabbi_refresh` → `app_access`/`app_refresh`), `apps/web/app/login/page.tsx` (rebuilt as a generic centered form — removed the SABBI hero/branding panel, category-breakdown list, Spanish copy, and brand hex colors entirely; now a single-column English form using `text-foreground`/`bg-foreground` Tailwind theme tokens already defined in `globals.css`, copy is "Sign in"/"Email"/"Password"/"Sign in"/"Signing in..."), and `apps/web/app/layout.tsx` updated to import and wrap `children` with `<AuthProvider>` (resolves slice 7's deferred wiring) all complete. 297 changed lines vs parent branch — under the ~390 forecast and the 400-line budget. Zero domain leakage confirmed via `rg -in 'sabbi|portfolio|products?_id|catalog|dm.sans' apps/web/` (no matches).

> **Deviation**: this slice's launch prompt assigned file groups as T24 = `AuthProvider.tsx`, T25 = `fetchWithAuth.ts`, T26 = `middleware.ts` + `login/page.tsx` — different grouping from canonical `tasks.md`, where T24 = `fetchWithAuth.ts` + `chatApi.ts`, T25 = `AuthProvider.tsx` + `middleware.ts`, T26 = `login/page.tsx` only (same recurring task-ID/file-grouping mismatch pattern seen in slices 2, 5, and 6). Resolved the same way as those slices: implemented every file the launch prompt assigned, `chatApi.ts` was NOT part of this slice's assigned file list (it wasn't mentioned in the launch instructions and belongs with the LangGraph client wiring, not auth) — deferred to slice 9 (chat-frontend chat/proxy, T28-T29) alongside `assistant.tsx`, which is `chatApi.ts`'s only consumer. No functional impact — flagged for `sdd-verify`.

**Slice 9 (chat-frontend: chat page/proxy, T28/T29) branch**: `feature/sabbi-boilerplate-09-chat-frontend-chat`, based on `feature/sabbi-boilerplate-08-chat-frontend-auth`. `apps/web/lib/chatApi.ts` (`createClient()` factory for `@langchain/langgraph-sdk`'s `Client`, pointing at the relative `/api` proxy — deferred here from slice 8 per that slice's deviation note), `apps/web/app/assistant.tsx` (built exactly per the design contract: `useLangGraphRuntime({ client, graphId: "agent" })` wrapping `<Thread />` in `<AssistantRuntimeProvider>` — no custom `useExternalStoreRuntime` streaming code, unlike boba-fett-v3), `apps/web/components/assistant-ui/thread.tsx` (fresh minimal Thread built on `@assistant-ui/react` primitives — `ThreadPrimitive`, `MessagePrimitive`, `ComposerPrimitive`, `ActionBarPrimitive`, `ErrorPrimitive` — plus `@assistant-ui/react-markdown`'s `MarkdownTextPrimitive` for assistant text, reusing the `assistant-markdown` CSS class already defined in `globals.css` from slice 7; no SABBI portfolio/attachment/tool-result UI carried over from boba-fett-v3's reference file), `apps/web/app/page.tsx` (renders `<MyAssistant />` full-height inside a `h-dvh` `<main>`), and `apps/web/app/api/[...path]/route.ts` (proxy route — `isFastApiPath` matches only `/auth/*`, which routes to `API_URL`; everything else routes to `LANGGRAPH_API_URL`; GET/POST/PUT/DELETE handlers; forwards headers/body and preserves multiple `Set-Cookie` headers via `getSetCookie()`, same pattern as boba-fett-v3's proxy but with the SABBI-specific `/portfolio/`, `/products/`, `/admin/`, `/chat/` path prefixes and `LANGCHAIN_API_KEY` header injection removed) all complete. 242 changed lines vs parent branch — under the ~280 forecast and well under the 400-line budget. Zero domain leakage confirmed via `rg -in 'sabbi|portfolio|products?_id|catalog|dm.sans|boba.?fett'` across the 5 new/changed files (no matches).

**Slice 10 (deploy-infra, T30-T33) branch**: `feature/sabbi-boilerplate-10-deploy-infra`, based on `feature/sabbi-boilerplate-09-chat-frontend-chat`. `apps/backend/Dockerfile` (adapted from boba-fett-v3, `python:3.11-slim` base, `pip install --no-cache-dir -e .`; CMD chain adds `alembic upgrade head &&` before the Gunicorn/Uvicorn-worker command per design's explicit contract), `apps/web/Dockerfile` + `apps/web/ecosystem.config.js` (copied from boba-fett-v3, multi-stage Next.js standalone build served via `pm2-runtime`, PM2 app name renamed `boba-fett-web` → `sabbi-wan-kenobi-web`; also added an empty `apps/web/public/.gitkeep` since no `public/` directory existed yet and the Dockerfile's `COPY --from=builder /repo/apps/web/public ./public` step needs a source directory to copy), `.github/workflows/ci.yml` (copied verbatim — no literal SABBI/boba-fett references existed in the reference file; frontend job runs `yarn workspace web lint`+`build`, backend job runs `ruff check src/`+`pytest -q`), and `.github/workflows/deploy-frontend.yml` + `.github/workflows/deploy-backend.yml` (copied from boba-fett-v3, container names renamed to `sabbi-wan-kenobi-web`/`sabbi-wan-kenobi-backend`, secret names kept as generic GitHub Actions secrets placeholders (`ECR_REGISTRY`, `ECR_REPO_FRONTEND`/`ECR_REPO_BACKEND`, `EC2_HOST_FRONTEND`/`EC2_HOST_BACKEND`, `EC2_SSH_USER`, `EC2_SSH_KEY`, `AWS_*`, `DATABASE_URL`, `JWT_SECRET`, `JWT_REFRESH_SECRET`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `CORS_ORIGINS`, `ANTHROPIC_API_KEY`, `LANGSMITH_API_KEY`); dropped SABBI-only runtime env vars not present in this boilerplate (`POSTGRES_URI`, `TAVILY_API_KEY`, `LANGCHAIN_API_KEY`) and renamed `PORTFOLIO_API_URL` → `API_URL` in the frontend deploy step's container env) all complete. `apps/backend/.env.example` content was finalized but the file write was blocked by the sandbox's permission rule denying writes to `.env*` paths — same blocker as T04/T23; content recorded in apply-progress for manual creation. 296 changed lines vs parent branch — under the ~320 forecast and well under the 400-line budget. Zero domain leakage confirmed via `rg -in 'boba|SABBI|portfolio|products?_id|catalog|dm.sans' apps packages .github` repo-wide (only matches are the project name `sabbi-wan-kenobi` itself, in `pyproject.toml`, `packages/shared/package.json`, `ecosystem.config.js`, the backend Dockerfile comment, and the two deploy workflows' container names — all intentional, not leakage).

---

## T00 — Git init

- **Capability**: infra (prerequisite for all)
- **Files**: `.git/` (init only, no commit yet — first commit happens after T01-T06 per PR boundary below)
- **Dependencies**: none
- **Effort**: S
- **Source**: Build fresh — `git init` in repo root. No content yet.

---

## Capability: monorepo-scaffold

### T01 — Root workspace config
- **Files**: `package.json`, `turbo.json`, `.yarnrc.yml`
- **Dependencies**: T00
- **Effort**: S
- **Source**: Copy from boba-fett-v3 root (`package.json`, `turbo.json`, `.yarnrc.yml`), substitute `boba-fett` → `sabbi-wan-kenobi`

### T02 — Root ignore files
- **Files**: `.gitignore`, `.dockerignore`
- **Dependencies**: T00 (parallel with T01)
- **Effort**: S
- **Source**: Copy verbatim from boba-fett-v3; add `.mcp.json` / `opencode.json` to `.gitignore` per proposal's out-of-scope decision

### T03 — Makefile
- **Files**: `Makefile`
- **Dependencies**: T01 (references workspace scripts)
- **Effort**: S
- **Source**: Copy from boba-fett-v3 `Makefile`, add new `migrate` (runs `alembic upgrade head`) and `seed` (runs `db/seed.py`) targets

### T04 — Root env template
- **Files**: `.env.example`
- **Dependencies**: none
- **Effort**: S
- **Source**: Build fresh — placeholders only (`DATABASE_URL`, `JWT_SECRET`, `JWT_REFRESH_SECRET`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `ANTHROPIC_API_KEY`, `LANGSMITH_*`, `LANGGRAPH_API_URL`, **`API_URL`** — renamed from `PORTFOLIO_API_URL`)

### T05 — Root CLAUDE.md build guide
- **Files**: `CLAUDE.md`
- **Dependencies**: T01-T04 (describes final structure conceptually; draft in parallel, finalize last in this group)
- **Effort**: M
- **Source**: Build fresh — boilerplate-specific build guide, no SABBI domain content

### T06 — packages/shared workspace
- **Files**: `packages/shared/package.json`, `packages/shared/src/index.ts`
- **Dependencies**: T01
- **Effort**: S
- **Source**: Build fresh — example types (`Message`, `User`, `ApiResponse`) with `// EXAMPLE` markers

**Can run in parallel**: T02, T04, T06 have no cross-dependency once T01 exists.

---

## Capability: db-layer

### T07 — SQLAlchemy base + async engine
- **Files**: `apps/backend/src/db/__init__.py`, `apps/backend/src/db/base.py`
- **Dependencies**: T01 (backend workspace must resolve)
- **Effort**: M
- **Source**: Build fresh — `DeclarativeBase`, `create_async_engine`, `async_sessionmaker` per design's `base.py` interface

### T08 — SQLAlchemy models (User, RefreshToken)
- **Files**: `apps/backend/src/db/models.py`
- **Dependencies**: T07
- **Effort**: M
- **Source**: Build fresh per design's `models.py` interface (id/email/password_hash/role/active_thread_id/timestamps + refresh_tokens FK/relationship)

### T09 — DB session dependency
- **Files**: `apps/backend/src/db/session.py`
- **Dependencies**: T07, T08
- **Effort**: S
- **Source**: Build fresh — `get_db_session()` FastAPI dependency, yields `AsyncSession`, auto commit/rollback

### T10 — Alembic init + initial migration
- **Files**: `apps/backend/alembic.ini`, `apps/backend/src/db/migrations/env.py`, `apps/backend/src/db/migrations/script.py.mako`, `apps/backend/src/db/migrations/versions/001_initial_users.py`
- **Dependencies**: T08 (models must exist for `target_metadata`)
- **Effort**: L
- **Source**: Build fresh — `env.py` per design's async pattern (`run_async_migrations`/`do_run_migrations`); `script.py.mako` is the standard Alembic template; `001_initial_users.py` creates only `users` + `refresh_tokens` tables (no example domain tables — per spec requirement)

### T11 — Idempotent admin seed script
- **Files**: `apps/backend/src/db/seed.py`
- **Dependencies**: T08, T09
- **Effort**: S
- **Source**: Adapt from boba-fett-v3 `auth/seed.py`, converted to SQLAlchemy session usage (reads `ADMIN_EMAIL`/`ADMIN_PASSWORD`)

### T12 — Backend pyproject + requirements
- **Files**: `apps/backend/pyproject.toml`, `apps/backend/requirements.txt`
- **Dependencies**: T07 (drives dependency list)
- **Effort**: S
- **Source**: Adapt from boba-fett-v3 `pyproject.toml` — replace asyncpg-only deps with SQLAlchemy + Alembic; `requirements.txt` pinned/exported from it

---

## Capability: auth-module

### T13 — Domain-pure auth utilities (passwords, tokens)
- **Files**: `apps/backend/src/auth/__init__.py`, `apps/backend/src/auth/passwords.py`, `apps/backend/src/auth/tokens.py`
- **Dependencies**: T12
- **Effort**: S
- **Source**: Copy verbatim from boba-fett-v3 (no DB coupling)

### T14 — Auth Pydantic models
- **Files**: `apps/backend/src/auth/models.py`
- **Dependencies**: T12
- **Effort**: S
- **Source**: Copy from boba-fett-v3, remove domain-specific fields

### T15 — Auth dependencies (current-user resolution)
- **Files**: `apps/backend/src/auth/dependencies.py`
- **Dependencies**: T13, T14
- **Effort**: S
- **Source**: Copy from boba-fett-v3, rename cookie to `app_access` (per design ADR "Cookie Name Prefix")

### T16 — UserRepository rewritten for SQLAlchemy
- **Files**: `apps/backend/src/auth/repository.py`
- **Dependencies**: T08, T09, T13
- **Effort**: M
- **Source**: Rewrite (NOT a copy) — replace `asyncpg.Pool` calls (`pool.fetchrow`/`pool.execute`) with `AsyncSession` + `session.execute(select(...))` per design ADR "Auth Repository Refactored to SQLAlchemy Sessions"

**Can run in parallel**: T13, T14 have no cross-dependency.

---

## Capability: rest-api

### T17 — FastAPI auth routes
- **Files**: `apps/backend/src/api/auth_routes.py`
- **Dependencies**: T15, T16
- **Effort**: M
- **Source**: Copy from boba-fett-v3, rename cookies to `app_access`/`app_refresh`, wire to `UserRepository(session)` instead of pool

### T18 — FastAPI app, health check, example CRUD
- **Files**: `apps/backend/src/api/__init__.py`, `apps/backend/src/api/routes.py`
- **Dependencies**: T09, T17
- **Effort**: M
- **Source**: Build fresh — lifespan hook seeds admin on startup (calls T11), CORS config for frontend origin, `GET /health` (no auth), example authenticated `POST` CRUD persisting via SQLAlchemy model

### T19 — LangGraph backend config
- **Files**: `apps/backend/langgraph.json`
- **Dependencies**: T01
- **Effort**: S
- **Source**: Copy verbatim from boba-fett-v3

### T20 — Backend package.json (turbo scripts)
- **Files**: `apps/backend/package.json`
- **Dependencies**: T01, T12
- **Effort**: S
- **Source**: Adapt from boba-fett-v3 — `dev`, `dev:graph`, `dev:api`, `lint`, `test` scripts

---

## Capability: chat-agent

### T21 — Agent state + minimal graph
- **Files**: `apps/backend/src/agent/__init__.py`, `apps/backend/src/agent/state.py`, `apps/backend/src/agent/graph.py`
- **Dependencies**: T19 (independent of db/auth — can build in parallel with T07-T18)
- **Effort**: S
- **Source**: `state.py` copy verbatim from boba-fett-v3; `graph.py` build fresh — single `chatbot` node, `START -> chatbot -> END`, no tools, no long-term memory (per design ADR "Minimal LangGraph Agent")

---

## Capability: chat-frontend

> Depends on backend being structurally complete: proxy route needs FastAPI (T17/T18) and LangGraph (T21) endpoints to target.

### T22 — Frontend workspace config
- **Files**: `apps/web/package.json`, `apps/web/next.config.ts`, `apps/web/tailwind.config.ts`, `apps/web/tsconfig.json`
- **Dependencies**: T01
- **Effort**: S
- **Source**: Adapt from boba-fett-v3 — deps (Next 15, React 19, `@assistant-ui/react`, `@assistant-ui/react-langgraph`), `next.config.ts` (`output: "standalone"`)

### T23 — Frontend env template
- **Files**: `apps/web/.env.example`
- **Dependencies**: T04 (rename convention)
- **Effort**: S
- **Source**: Build fresh — `LANGGRAPH_API_URL`, **`API_URL`** (renamed from `PORTFOLIO_API_URL`)

### T24 — fetchWithAuth + chat API client
- **Files**: `apps/web/lib/fetchWithAuth.ts`, `apps/web/lib/chatApi.ts`
- **Dependencies**: T22
- **Effort**: S
- **Source**: `fetchWithAuth.ts` copy verbatim (domain-pure, 401 → refresh → retry); `chatApi.ts` build fresh — `createClient()` factory for LangGraph SDK

### T25 — Auth provider + middleware (route guard)
- **Files**: `apps/web/components/auth/AuthProvider.tsx`, `apps/web/middleware.ts`
- **Dependencies**: T24
- **Effort**: M
- **Source**: Copy from boba-fett-v3, rename cookie refs to `app_access`/`app_refresh`, strip domain error messages

### T26 — Login page
- **Files**: `apps/web/app/login/page.tsx`
- **Dependencies**: T25
- **Effort**: M
- **Source**: Copy from boba-fett-v3, strip SABBI branding/colors/copy → generic login form

### T27 — Root layout + globals
- **Files**: `apps/web/app/layout.tsx`, `apps/web/app/globals.css`
- **Dependencies**: T22
- **Effort**: S
- **Source**: Build fresh — root layout wraps `AuthProvider` (T25 must land before this compiles cleanly, but file itself is trivial), stripped domain fonts/metadata; Tailwind imports

### T28 — Chat page + assistant runtime + Thread component
- **Files**: `apps/web/app/page.tsx`, `apps/web/app/assistant.tsx`, `apps/web/components/assistant-ui/thread.tsx`
- **Dependencies**: T24, T27
- **Effort**: M
- **Source**: `assistant.tsx` build fresh per design's `useLangGraphRuntime` snippet (ADR "Frontend Runtime"); `page.tsx` build fresh (renders `<MyAssistant />` full-height); `thread.tsx` — default assistant-ui generated component (via `npx shadcn add` or copy unmodified from boba-fett-v3 if identical)

### T29 — Proxy route (API_URL rename applied)
- **Files**: `apps/web/app/api/[...path]/route.ts`
- **Dependencies**: T17, T18, T21, T23
- **Effort**: M
- **Source**: Copy from boba-fett-v3, simplify `isFastApiPath` to only match `/auth/*`, rename env var reference from `PORTFOLIO_API_URL` to `API_URL`

**Open question carried from design**: pin `@assistant-ui/react-langgraph` version against `@langchain/langgraph-sdk` during T22/T24 — verify compatible versions before locking `package.json`.

---

## Capability: deploy-infra

> Independent of app code — can be built in parallel with db-layer/auth-module/rest-api/chat-agent/chat-frontend, but Dockerfiles need their target app structurally present to smoke-test builds.

### T30 — Backend Dockerfile (with Alembic)
- **Files**: `apps/backend/Dockerfile`
- **Dependencies**: T10 (alembic.ini must exist), T18 (`api.routes:app` target must exist)
- **Effort**: S
- **Source**: Adapt from boba-fett-v3 — add `alembic upgrade head &&` before the Gunicorn CMD per design

### T31 — Frontend Dockerfile + PM2 config
- **Files**: `apps/web/Dockerfile`, `apps/web/ecosystem.config.js`
- **Dependencies**: T22
- **Effort**: S
- **Source**: Copy from boba-fett-v3, rename PM2 app name

### T32 — CI pipeline
- **Files**: `.github/workflows/ci.yml`
- **Dependencies**: T01, T20, T22 (needs lint/test scripts to exist so the workflow is runnable)
- **Effort**: S
- **Source**: Copy from boba-fett-v3, rename project references

### T33 — Deploy workflows
- **Files**: `.github/workflows/deploy-frontend.yml`, `.github/workflows/deploy-backend.yml`
- **Dependencies**: T30, T31
- **Effort**: M
- **Source**: Copy from boba-fett-v3, rename container/secret names (referenced via GH Actions context only, no real secrets)

---

## Final verification (no new files)

### T35 — Domain-leakage audit + success-criteria check
- **Files**: none (validation task)
- **Dependencies**: T00-T33 (all)
- **Effort**: S
- **Source**: n/a — run `grep -r "sabbi\|SABBI\|portfolio\|products\|catalog" apps/ packages/` (expect zero hits besides the project name itself), verify no real secrets are present, confirm `make install && make dev` boots both services, confirm chat + login flows work end-to-end. Feeds `sdd-verify`.

---

## Dependency Summary (critical path)

```
T00 -> T01 -> T07 -> T08 -> {T09, T10, T16}
                       T09 -> T11
                T08 -> T10 -> T30
       T01 -> T12 -> T13, T14 -> T15 -> T16 -> T17 -> T18 -> T30
       T01 -> T19 -> T21 -> T29
       T01 -> T20 -> T32
       T01 -> T22 -> {T23, T24, T27, T31}
                T24 -> T25 -> T26
                {T24, T27} -> T28 -> T29
       {T17, T18, T21, T23} -> T29
       {T30, T31} -> T33
       ALL -> T35
```

Parallelizable tracks once T01/T07/T08/T12 land: **db-layer tail** (T09-T11), **auth-module** (T13-T16), **chat-agent** (T21), **chat-frontend scaffold** (T22-T24, T27), **deploy-infra scaffolds** (T31-T32) can proceed concurrently by different contributors/PRs.

---

## Review Workload Forecast

**Estimated total changed lines**: ~3,000-3,500 (all additions — greenfield project, no deletions). ~50+ new files across 7 capabilities.

**Decision needed before apply**: Yes
**Chained PRs recommended**: Yes
**400-line budget risk**: High (as a single PR) / Low-Medium per suggested slice below

### Suggested PR boundaries (chained, dependency-ordered)

| # | Slice | Tasks | Est. lines | Risk |
|---|-------|-------|-----------|------|
| 1 | monorepo-scaffold | T00-T06 | ~420 | Medium (borderline — consider splitting T05 CLAUDE.md out if it grows) |
| 2 | db-layer: engine/models/session | T07-T09 | ~190 | Low |
| 3 | db-layer: migrations/seed/deps | T10-T12 | ~330 | Low-Medium |
| 4 | auth-module | T13-T16 | ~400 | Medium (at the edge of budget — watch T16 diff size) |
| 5 | rest-api | T17-T20 | ~400 | Medium |
| 6 | chat-agent | T21 | ~100 | Low |
| 7 | chat-frontend: workspace/env/layout | T22, T23, T27 | ~240 | Low |
| 8 | chat-frontend: auth/login | T24, T25, T26 | ~390 | Medium — ACTUAL: 297 lines committed, done |
| 9 | chat-frontend: chat page/proxy | T28, T29 | ~280 | Low — ACTUAL: 242 lines committed, done |
| 10 | deploy-infra | T30-T33 | ~320 | Low — ACTUAL: 296 lines committed, done |
| — | final verification | T35 | 0 (no diff) | — |

10 sequential PR slices, each under or near the 400-line budget. Slices 1, 4, 5, and 8 are the closest to the ceiling — if actual line counts run over during apply, split further along the natural file boundaries already listed per task (e.g., separate T16 repository rewrite from T13-T15 copy-only files in slice 4).

Chain ordering must respect the Dependency Summary above regardless of which chain strategy (stacked-to-main vs feature-branch-chain) is selected for delivery.
