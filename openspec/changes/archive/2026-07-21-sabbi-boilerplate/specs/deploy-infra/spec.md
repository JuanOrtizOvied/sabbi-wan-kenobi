# Deploy Infra Specification

## Purpose

Provide Docker, GitHub Actions CI/CD, and PM2/Gunicorn deployment scripts enabling production deploys of the boilerplate to EC2 via ECR, with zero real secrets committed.

## Requirements

### Requirement: Dockerfiles for Both Apps

The system MUST provide Dockerfiles for `apps/web` and `apps/backend` that build production images.

#### Scenario: Images build successfully

- GIVEN the repository root
- WHEN `docker build` is run for each Dockerfile
- THEN images build successfully
- AND no SABBI-specific secrets are referenced

### Requirement: CI Pipeline

The system MUST provide a GitHub Actions workflow (`ci.yml`) running lint and test on push/PR.

#### Scenario: CI runs on push

- GIVEN a push to the repository
- WHEN GitHub Actions triggers `ci.yml`
- THEN lint and test jobs execute
- AND report their status

### Requirement: Deploy Workflows

The system MUST provide separate deploy workflows for frontend and backend (`deploy-frontend.yml`, `deploy-backend.yml`) using placeholder secrets for ECR and EC2 SSH.

#### Scenario: Deploy workflows reference secrets safely

- GIVEN `deploy-frontend.yml` and `deploy-backend.yml`
- WHEN inspecting the workflow files
- THEN they reference credentials only via the GitHub Actions secrets context
- AND no credential is hardcoded

### Requirement: Process Management

The system MUST configure PM2 for the frontend process and Gunicorn+Uvicorn workers for the FastAPI backend.

#### Scenario: Process manager configs present

- GIVEN the deploy scripts
- WHEN inspecting process manager configuration
- THEN a PM2 ecosystem config exists for `apps/web`
- AND a Gunicorn config exists for `apps/backend`

### Requirement: No Real Secrets in Repository

The system MUST NOT contain real secret values anywhere in the repository.

#### Scenario: Secret pattern audit

- GIVEN the full repository
- WHEN scanning for credential patterns (AWS keys, DB passwords, JWT secrets)
- THEN no real secret values are found
- AND only placeholders exist in `.env.example`
