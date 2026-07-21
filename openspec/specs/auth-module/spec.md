# Auth Module Specification

## Purpose

Provide JWT + bcrypt + httpOnly cookie authentication, ported from boba-fett-v3 and refactored to persist through SQLAlchemy models instead of raw SQL.

## Requirements

### Requirement: User Registration

The system MUST allow registering a user with email and password, hashing the password with bcrypt before persisting via the SQLAlchemy `User` model.

#### Scenario: Successful registration

- GIVEN a valid, unique email and a password meeting the minimum length
- WHEN `POST /auth/register` is called
- THEN a user row is created with a bcrypt-hashed password
- AND `201` is returned

#### Scenario: Duplicate email rejected

- GIVEN an email that is already registered
- WHEN `POST /auth/register` is called with that email
- THEN `409` is returned
- AND no duplicate row is created

### Requirement: User Login

The system MUST authenticate valid credentials and issue a signed JWT set as an httpOnly cookie.

#### Scenario: Successful login sets cookie

- GIVEN a registered user with correct credentials
- WHEN `POST /auth/login` is called
- THEN the response sets an httpOnly, secure cookie containing a signed JWT
- AND `200` is returned

#### Scenario: Invalid credentials rejected

- GIVEN a wrong password
- WHEN `POST /auth/login` is called
- THEN `401` is returned
- AND no cookie is set

### Requirement: Session Verification

The system MUST validate the JWT cookie on every protected route before resolving the current user.

#### Scenario: Valid session proceeds

- GIVEN a valid, non-expired JWT cookie
- WHEN a protected endpoint is called
- THEN the request proceeds
- AND the current user is resolved from the token

#### Scenario: Expired or tampered token rejected

- GIVEN an expired or tampered JWT cookie
- WHEN a protected endpoint is called
- THEN `401` is returned

### Requirement: Logout

The system MUST clear the auth cookie on logout.

#### Scenario: Logout clears the session cookie

- GIVEN an authenticated session
- WHEN `POST /auth/logout` is called
- THEN the httpOnly cookie is cleared/expired
- AND `200` is returned

### Requirement: ORM-Based Persistence

The system MUST query and persist user data exclusively through the SQLAlchemy `User` model, not raw SQL strings.

#### Scenario: Login queries via ORM

- GIVEN the `User` SQLAlchemy model
- WHEN authenticating a login request
- THEN the module resolves the user via a SQLAlchemy async session, not a raw SQL query
