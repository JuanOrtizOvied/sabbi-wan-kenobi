# Exploration: voice-chat

## Current State

The chat flow today is entirely text, non-streaming at the graph level, and routed through a single Next.js proxy:

- `apps/web/app/assistant.tsx` wires `useLangGraphRuntime` into `<Thread />` — stock text thread, no voice affordances.
- `apps/web/app/api/[...path]/route.ts` is a fetch-based catch-all proxy — **cannot proxy WebSocket upgrades**.
- `apps/backend/src/agent/graph.py` uses `await llm.ainvoke(messages)` — **non-streaming**, single call.
- Auth: JWT httpOnly cookies (`app_access`/`app_refresh`), `get_current_user` dependency — directly reusable.
- No `.env.example` files exist in the repo.

## Affected Areas

- `apps/web/` — new `/voice` route, Deepgram browser WebSocket, audio playback
- `apps/backend/src/api/` — new `voice_routes.py` (STT token mint, TTS streaming)
- `apps/backend/pyproject.toml` — new deps (deepgram-sdk, httpx for ElevenLabs)
- `apps/web/package.json` — optional Deepgram browser SDK
- `packages/shared/src/index.ts` — voice session types

## Approaches

### 1. Direct-to-provider STT + backend-streamed TTS (recommended)

Browser opens Deepgram WS with a short-TTL temp token from `POST /voice/stt-token`. TTS via `POST /voice/tts` streams ElevenLabs audio through FastAPI. Reuses 100% of existing LangGraph plumbing.

**Effort**: Medium. **Risk**: Low.

### 2. Full backend relay

FastAPI proxies both Deepgram and ElevenLabs WS traffic. No credentials reach browser.

**Effort**: High. **Risk**: Medium (latency, connection management).

### 3. Streaming-LLM-to-streaming-TTS (deferred follow-up)

Modify `chatbot` node to `astream`, sentence-chunk into ElevenLabs WS for lowest TTFA.

**Effort**: High. **Risk**: High (touches shared graph).

## Recommendation

Approach 1 for first slice. Approach 3 as explicit deferred follow-up.

## Risks

- No `.env.example` template for new secrets
- Next.js proxy can't carry WebSockets — structural constraint
- LangGraph node is non-streaming today
- No rate limiting/cost controls for Deepgram/ElevenLabs usage
- Browser mic requires secure context (HTTPS/localhost)
- Cross-browser audio quirks (Safari autoplay, WS reconnect)
