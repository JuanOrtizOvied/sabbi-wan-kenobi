# Proposal: Bootstrap sabbi-wan-kenobi as Reusable Chat Assistant Boilerplate

## Intent

Starting a new chat-assistant project today means re-inventing monorepo config, auth, deploy pipelines, and dual-service backend wiring from scratch — or copy-pasting from boba-fett-v3 and manually ripping out domain logic. This is error-prone and leaks secrets. We need a clean, domain-free boilerplate derived from boba-fett-v3's proven architecture so any new chat-assistant product can bootstrap in minutes with `git clone` + `cp .env.example .env`.

## Scope

### In Scope
- Yarn 4 (Berry) + Turborepo monorepo skeleton (apps/web, apps/backend, packages/shared)
- Root config: package.json, turbo.json, .yarnrc.yml, Makefile, .gitignore, .dockerignore
- apps/backend: Python dual-service — minimal LangGraph chatbot node (:2024) + FastAPI hello-world CRUD (:3003)
- apps/backend auth module: JWT + bcrypt + httpOnly cookie (copied verbatim, names substituted)
- apps/backend DB: PostgreSQL via SQLAlchemy (async) + Alembic migrations (initial migration: users table)
- apps/web: Next.js 15 + React 19 + Tailwind 4 + @assistant-ui/react — chat page + login only
- packages/shared: generic example types (Message, User, ApiResponse) clearly marked `// EXAMPLE — replace with your domain`
- CI/CD: GitHub Actions (ci.yml, deploy-frontend.yml, deploy-backend.yml) with placeholder secrets
- Deploy: Docker + ECR + EC2 via SSH, PM2 cluster (frontend), Gunicorn+Uvicorn (backend)
- `.env.example` with placeholder values — zero real secrets
- New CLAUDE.md tailored as boilerplate build guide
- `git init` + initial commit

### Out of Scope
- Any SABBI-specific domain (portfolio, products, catalog, admin pages)
- `.mcp.json` / `opencode.json` (personal dev tooling — add to .gitignore)
- OpenSpec directories in the boilerplate (SDD is a dev workflow, not project infra)
- Real secrets, API keys, or environment-specific values
- Custom domain or DNS configuration
- Production data seeding

## Capabilities

### New Capabilities
- `monorepo-scaffold`: Yarn 4 + Turborepo workspace structure, root config, Makefile
- `auth-module`: JWT + bcrypt + httpOnly cookie auth (backend + frontend login)
- `chat-agent`: Minimal LangGraph chatbot node with single echo/greeting node
- `db-layer`: SQLAlchemy async ORM models + Alembic migration pipeline (replaces raw SQL auto-schema)
- `rest-api`: FastAPI skeleton with health check + example CRUD endpoint (uses SQLAlchemy models)
- `chat-frontend`: Next.js chat page with @assistant-ui/react + login page
- `deploy-infra`: Docker, GitHub Actions CI/CD, PM2/Gunicorn deploy scripts

### Modified Capabilities
None — greenfield project.

## Approach

**Hybrid copy + rebuild** (from exploration):

1. **Copy verbatim** (name-substitute `boba-fett` -> `sabbi-wan-kenobi`): root monorepo config, CI/CD workflows, Docker/deploy setup, auth module (refactored to use SQLAlchemy models)
2. **Rebuild minimal**: LangGraph agent (single greeting node, no domain tools), FastAPI (health + one example CRUD with SQLAlchemy), SQLAlchemy async models + Alembic migration pipeline, Next.js frontend (chat + login pages only)
3. **Exclude entirely**: admin pages, domain business logic, `.env`, `.mcp.json`, OpenSpec dirs

## Affected Areas

| Area | Impact | Description |
|------|--------|-------------|
| `/` (root) | New | Monorepo config, Makefile, .gitignore, CLAUDE.md |
| `apps/web/` | New | Next.js chat + login skeleton |
| `apps/backend/` | New | Python dual-service (LangGraph + FastAPI) |
| `packages/shared/` | New | Generic example types |
| `.github/workflows/` | New | CI/CD pipelines |

## Risks

| Risk | Likelihood | Mitigation |
|------|------------|------------|
| Secret leakage from boba-fett-v3 .env | Med | Never copy .env; only .env.example with placeholders; grep audit |
| Deploy architecture too complex for some users | Low | Document simplification path; keep as-is for production-readiness |
| packages/shared example types mislead adopters | Low | Mark every example with clear `// EXAMPLE` comments |
| Auth module drift from boba-fett-v3 updates | Low | Boilerplate is a snapshot, not a fork — document version |

## Rollback Plan

Project is greenfield. Rollback = `rm -rf` the generated files or `git reset --hard` to pre-bootstrap commit. No existing functionality to break.

## Dependencies

- Access to boba-fett-v3 source at `/Users/juan/PROJECTS/boba-fett-v3` (read-only reference)
- PostgreSQL available for local dev (connection string in .env.example)

## Success Criteria

- [ ] `git clone` + `cp .env.example .env` + `yarn install` + `make dev` starts both services
- [ ] Chat page loads and sends/receives messages via LangGraph agent
- [ ] Login/register flow works end-to-end with JWT auth
- [ ] `grep -r "sabbi\|SABBI\|portfolio\|products\|catalog" apps/ packages/` returns zero domain-specific hits (only project name)
- [ ] No real secrets present anywhere in the repo
- [ ] CI pipeline runs (lint + test) on push

## Proposal Question Round

The following assumptions were made. The orchestrator should surface these to the user for validation before proceeding to specs/design:

1. **Deploy complexity**: Keeping the full Docker/ECR/EC2/PM2/Gunicorn stack as-is. Alternative: strip deploy to just Docker Compose for local dev and let adopters add their own cloud deploy. *Current assumption: keep full stack for production-readiness.*

2. **packages/shared scope**: Generic TypeScript types only (Message, User, ApiResponse) with `// EXAMPLE` markers. No shared utilities, no shared UI components. *Current assumption: types-only, minimal.*

3. **Boilerplate naming**: The generated project keeps `sabbi-wan-kenobi` as its name. Adopters rename manually. *Current assumption: yes, no templating engine or `create-X` CLI.*

4. **Database layer**: SQLAlchemy async ORM + Alembic migrations instead of raw SQL auto-schema. Initial migration creates `users` table. No example domain tables. *Current assumption: SQLAlchemy models + Alembic, users-only initial migration.*

5. **LangGraph agent complexity**: Single greeting/echo node with no tools, no memory, no multi-turn state beyond the conversation thread. *Current assumption: minimal viable chatbot.*
