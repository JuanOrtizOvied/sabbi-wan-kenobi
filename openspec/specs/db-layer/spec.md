# DB Layer Specification

## Purpose

Provide the SQLAlchemy async ORM and Alembic migration pipeline as the sole persistence foundation, replacing boba-fett-v3's raw SQL auto-schema approach. Initial scope covers the `users` table only.

## Requirements

### Requirement: Async Engine and Session

The system MUST configure an async SQLAlchemy engine and session factory connected to PostgreSQL using a connection string from environment configuration.

#### Scenario: Engine bootstraps on startup

- GIVEN a valid `DATABASE_URL` in `.env`
- WHEN the backend service starts
- THEN an async engine and session factory are created
- AND a connectivity check succeeds

### Requirement: Users ORM Model

The system MUST define a `users` ORM model with exactly `id`, `email`, `hashed_password`, and `created_at` fields, and no other domain tables.

#### Scenario: Migrated schema matches model

- GIVEN the `users` SQLAlchemy model
- WHEN the Alembic migration is applied
- THEN the resulting `users` table matches the model's fields exactly

### Requirement: Alembic Migration Pipeline

The system MUST provide an Alembic environment configured for async SQLAlchemy, with the initial migration creating only the `users` table.

#### Scenario: Fresh database migrates cleanly

- GIVEN an empty PostgreSQL database
- WHEN running `alembic upgrade head`
- THEN the `users` table is created
- AND no other tables are created

#### Scenario: No runtime auto-schema

- GIVEN the backend service starts
- WHEN application code executes
- THEN it MUST NOT auto-create or auto-alter tables outside of Alembic migrations

### Requirement: No Example Domain Tables

The system MUST NOT include example domain tables (e.g. portfolio, products, catalog) in the initial migration.

#### Scenario: Migration content audit

- GIVEN the initial Alembic migration file
- WHEN inspecting its upgrade operations
- THEN only the `users` table (and its indexes/constraints) is created
