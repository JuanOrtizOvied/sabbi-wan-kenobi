# Chat Frontend Specification

## Purpose

Provide a Next.js 15 + React 19 + Tailwind 4 frontend with a login page and a chat page built on `@assistant-ui/react` — no SABBI-specific pages.

## Requirements

### Requirement: Login Page

The system MUST provide a login page allowing users to authenticate against the auth-module API.

#### Scenario: Successful login redirects to chat

- GIVEN valid credentials entered on the login form
- WHEN the form is submitted
- THEN the user is redirected to the chat page
- AND the session cookie is set

#### Scenario: Invalid login shows inline error

- GIVEN invalid credentials
- WHEN the form is submitted
- THEN an inline error message is displayed
- AND no redirect occurs

### Requirement: Chat Page

The system MUST render a chat interface using `@assistant-ui/react` that sends messages to the chat-agent service and displays its responses.

#### Scenario: Send and receive a message

- GIVEN an authenticated user on the chat page
- WHEN a message is submitted
- THEN the message appears in the thread
- AND the agent's response is rendered after the round-trip

### Requirement: Route Protection

The system MUST redirect unauthenticated users away from the chat page to the login page.

#### Scenario: Unauthenticated access redirected

- GIVEN no valid session cookie
- WHEN navigating to the chat page
- THEN the user is redirected to `/login`

### Requirement: No Domain Pages

The system MUST NOT include SABBI-specific pages (portfolio, products, catalog, admin).

#### Scenario: Route tree audit

- GIVEN the `apps/web` route tree
- WHEN inspecting page files
- THEN only chat, login, and shared layout/auth pages exist
