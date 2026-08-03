# Design: Voice Chat

## Technical Approach

Direct-to-provider STT + backend-proxied TTS, fully additive. Browser connects to Deepgram WS using a short-TTL temp token minted by FastAPI. LangGraph `ainvoke` (unchanged) produces the assistant response. FastAPI proxies text to ElevenLabs REST streaming, returns chunked audio, and stores both user and assistant audio in S3. New `/voice` frontend route with its own state machine, completely decoupled from the existing text chat.

## Architecture Decisions

| # | Decision | Choice | Alternatives Rejected | Rationale |
|---|----------|--------|-----------------------|-----------|
| 1 | STT transport | Browser-direct WS to Deepgram with temp token | Full backend relay (WS proxy) | Lowest latency; Deepgram endorses this pattern; temp token scoped + 10s TTL limits exposure. Backend relay doubles bandwidth and adds failure modes. |
| 2 | TTS transport | FastAPI REST proxy to ElevenLabs streaming | Browser-direct to ElevenLabs; WS streaming LLM-to-TTS | REST proxy keeps `ELEVENLABS_API_KEY` server-side. Browser-direct leaks the key. WS streaming requires graph changes (out of scope). |
| 3 | Audio storage | S3 via `aioboto3` async client | Local filesystem; PostgreSQL bytea | S3 scales independently; async client matches FastAPI's event loop. Filesystem breaks multi-instance deploy. PostgreSQL bytea bloats the DB. |
| 4 | Voice module location | `apps/backend/src/voice/` package with `storage.py`, `repository.py` | Everything in `api/voice_routes.py` | Follows the existing domain separation pattern (auth has its own package). Routes stay thin, domain logic stays testable. |
| 5 | Premium gating | `require_premium` FastAPI dependency wrapping `get_current_user` | Middleware-level check; decorator | Follows existing `require_admin` pattern exactly. Composable via `Depends()`. |
| 6 | Frontend architecture | New `/voice` route, not an in-place toggle | Voice toggle on existing composer | Avoids coupling voice state machine to assistant-ui's `Thread` component. Clean separation, no regression risk on text chat. |
| 7 | LangGraph invocation | Reuse existing `Client` from `@langchain/langgraph-sdk` | Direct HTTP calls to LangGraph | Same client as text chat, same thread/run semantics. Voice page calls `client.runs.wait()` to get the full assistant response, then sends text to TTS. |
| 8 | Proxy routing | Extend `isFastApiPath` in `[...path]/route.ts` to include `/voice/` | Separate proxy route; browser-direct to FastAPI | Keeps all FastAPI traffic through the single proxy, preserving cookie forwarding. Only STT WS bypasses (structurally required). |

## Database Schema

- User: add tier (String, default "free", server_default "free")
- VoiceConversation: id (UUID PK), user_id (FK users), thread_id (String), title (nullable), created_at, updated_at. Index on user_id.
- VoiceMessage: id (UUID PK), conversation_id (FK voice_conversations), role (String), transcript (Text), s3_audio_key (nullable String), duration_ms (nullable int), created_at. Index on conversation_id.

## API Contracts

- POST /voice/stt-token -> {token, url, expires_in} (require_premium)
- POST /voice/conversations -> {id, thread_id, title, created_at} (require_premium)
- GET /voice/conversations -> list[ConversationResponse] (require_premium)
- POST /voice/upload-audio -> multipart: audio+conversation_id+message_id+transcript -> VoiceMessageResponse (require_premium)
- POST /voice/tts -> {text, conversation_id, message_id} -> StreamingResponse audio/mpeg + headers (require_premium)
- GET /voice/conversations/{id}/messages -> list[VoiceMessageResponse] (require_premium)

## S3 Design

- Key pattern: voice/{user_id}/{conversation_id}/{message_id}.webm (user) / .mp3 (assistant)
- S3Storage class: upload_file, upload_stream, get_presigned_url
- TTS dual-write: buffer ElevenLabs response, store in S3, then stream to browser

## File Changes

New (14): voice/__init__.py, voice/storage.py, voice/repository.py, voice/models.py, voice/elevenlabs.py, voice/deepgram.py, api/voice_routes.py, web/app/voice/page.tsx, voice-chat.tsx, components/voice/ (4 components), lib/voiceApi.ts, hooks/useVoiceState.ts, .env.example files (3)
Modified (7): db/models.py, api/routes.py, auth/dependencies.py, auth/tokens.py, auth/models.py, pyproject.toml, AuthProvider.tsx, [...path]/route.ts

## Frontend State Machine

States: idle -> listening -> processing -> speaking -> idle
useVoiceState hook manages: Deepgram WS lifecycle, MediaRecorder, LangGraph runs.wait(), TTS fetch + audio playback, S3 upload

## New Dependencies

- aioboto3 >=13.0 (runtime): async S3
- httpx >=0.27 (move from dev to runtime): ElevenLabs + Deepgram REST
- deepgram-sdk >=3.7 (runtime): temp token minting

## Environment Variables

DEEPGRAM_API_KEY, ELEVENLABS_API_KEY, ELEVENLABS_VOICE_ID, AWS_S3_BUCKET, AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_REGION (optional)

## Open Questions

- ElevenLabs Spanish voice ID — user must select
- S3 bucket lifecycle policy for old audio
