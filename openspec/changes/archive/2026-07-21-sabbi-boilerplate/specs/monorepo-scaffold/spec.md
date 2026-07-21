# Monorepo Scaffold Specification

## Purpose

Establish the Yarn 4 + Turborepo workspace skeleton (root config, workspace boundaries, Makefile shortcuts) that every other capability in this boilerplate builds on top of.

## Requirements

### Requirement: Workspace Structure

The system MUST define three Yarn workspaces: `apps/web`, `apps/backend`, `packages/shared`.

#### Scenario: Fresh install resolves all workspaces

- GIVEN a fresh clone of the repository
- WHEN a developer runs `yarn install`
- THEN dependencies for all three workspaces install
- AND no SABBI-specific packages are pulled in

### Requirement: Root Configuration Files

The system MUST provide `package.json`, `turbo.json`, and `.yarnrc.yml` at the repository root defining build/dev/lint/test pipelines.

#### Scenario: Turbo pipeline runs across workspaces

- GIVEN `turbo.json` defines build/dev/lint/test tasks
- WHEN a developer runs `turbo run build`
- THEN tasks execute across all workspaces respecting the dependency graph

### Requirement: Makefile Shortcuts

The system MUST provide a `Makefile` with `install`, `dev`, and `build` targets wrapping the underlying yarn/turbo commands.

#### Scenario: make dev starts both services

- GIVEN `.env` exists (copied from `.env.example`)
- WHEN a developer runs `make dev`
- THEN both `apps/web` and `apps/backend` dev servers start concurrently

### Requirement: No Domain Leakage

The system MUST NOT include SABBI domain-specific packages, directories, or references anywhere in root config or scaffolded workspaces.

#### Scenario: Domain grep audit passes

- GIVEN the scaffolded repository
- WHEN running `grep -r "sabbi\|SABBI\|portfolio\|products\|catalog" apps/ packages/`
- THEN no domain-specific hits are found (only project-name occurrences)

### Requirement: Ignore Files Protect Secrets and Artifacts

The system MUST provide `.gitignore` and `.dockerignore` excluding `node_modules`, `.env`, `__pycache__`, and build artifacts.

#### Scenario: .env is never tracked

- GIVEN a developer creates `.env` from `.env.example`
- WHEN running `git status`
- THEN `.env` does not appear as a trackable or staged file
