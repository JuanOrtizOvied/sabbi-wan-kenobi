# Chat Agent Specification

## Purpose

Provide a minimal LangGraph-based chatbot service with a single conversational node — no domain tools, no long-term memory, no multi-turn state beyond the active thread.

## Requirements

### Requirement: Single Node Graph

The system MUST define a LangGraph graph with exactly one node that produces a greeting/echo response to the user's message.

#### Scenario: Greeting response returned

- GIVEN a chat message "Hello"
- WHEN the LangGraph service (port 2024) processes it
- THEN a greeting/echo response is returned
- AND no external tool is invoked

### Requirement: No Tool Integration

The system MUST NOT wire any tool calling, retrieval, or domain business logic into the graph.

#### Scenario: Tool binding audit

- GIVEN the graph definition
- WHEN inspecting node bindings
- THEN no tool nodes or external API calls are present

### Requirement: Thread-Scoped State Only

The system MUST persist conversation state only for the duration of the active thread, with no cross-thread long-term memory store.

#### Scenario: New thread starts with no prior context

- GIVEN a new conversation thread id
- WHEN the first message is sent on that thread
- THEN no conversation context from other threads is available

### Requirement: Independent Service Availability

The system MUST expose the LangGraph service on port 2024, reachable independently of the FastAPI service on port 3003.

#### Scenario: Both services start independently

- GIVEN `make dev` is run
- WHEN both services start
- THEN the LangGraph service on :2024 responds to health checks independently of the FastAPI service on :3003
