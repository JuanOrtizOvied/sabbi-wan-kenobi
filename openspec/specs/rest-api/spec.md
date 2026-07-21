# REST API Specification

## Purpose

Provide a FastAPI skeleton exposing a health check and one example CRUD endpoint built on SQLAlchemy models, serving as the REST backbone for future domain APIs.

## Requirements

### Requirement: Health Check Endpoint

The system MUST expose `GET /health` returning service status without requiring authentication.

#### Scenario: Health check responds

- GIVEN the FastAPI service is running
- WHEN `GET /health` is called
- THEN `200` is returned with a status payload

### Requirement: Example CRUD Endpoint

The system MUST expose one example CRUD endpoint backed by a SQLAlchemy model, clearly marked as a replaceable example.

#### Scenario: Create example resource

- GIVEN a valid authenticated request
- WHEN `POST` to the example endpoint is called with a valid payload
- THEN a record is persisted via SQLAlchemy
- AND `201` is returned

#### Scenario: Unauthorized access blocked

- GIVEN no valid auth cookie
- WHEN calling the protected example endpoint
- THEN `401` is returned

### Requirement: CORS Configuration

The system MUST configure CORS to allow the frontend origin from environment configuration.

#### Scenario: Cross-origin request allowed

- GIVEN the frontend origin is listed in allowed origins
- WHEN `apps/web` calls the API cross-origin
- THEN the response includes the appropriate CORS headers

### Requirement: No Domain Routes

The system MUST NOT include SABBI-specific routes, models, or business logic.

#### Scenario: Route registry audit

- GIVEN the FastAPI route registry
- WHEN inspecting registered routers
- THEN only health, auth, and example-CRUD routers are present
