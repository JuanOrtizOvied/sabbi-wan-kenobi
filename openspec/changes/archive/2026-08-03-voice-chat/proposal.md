# Proposal: Voice Chat

## Intent

Add a conversational voice interface for premium users. Spanish-only STT (Deepgram) and TTS (ElevenLabs), reusing the existing LangGraph graph with zero modifications. New `/voice` route — text chat completely untouched.

## Scope

### In Scope
- Premium gating: `tier` field on User (`free` | `premium`), checked on voice endpoints
- `POST /voice/stt-token` — mints short-TTL Deepgram temp key (server-side only)
- `POST /voice/tts` — proxies text to ElevenLabs streaming, returns chunked audio + stores audio in S3
- `VoiceConversation` model (user_id, thread_id, title, timestamps) for persistent history
- S3 audio storage: both user voice input and AI TTS response audio stored per message
- `VoiceMessage` model (conversation_id, role, transcript, s3_audio_key, duration, timestamps)
- `/voice` frontend route: orb/waveform UI, states (idle/listening/processing/speaking), transcript display
- Browser-direct Deepgram WS for STT (Spanish `es` model)
- `.env.example` files: `DEEPGRAM_API_KEY`, `ELEVENLABS_API_KEY`, `ELEVENLABS_VOICE_ID`, `AWS_S3_BUCKET`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_REGION`

### Out of Scope
- Streaming LLM-to-TTS (Approach 3 from exploration) — deferred
- Usage limits / rate limiting / session caps
- Multi-language support
- Changes to text chat (`/`) or LangGraph graph

## Capabilities

### New Capabilities
- `voice-chat`: STT token minting, TTS streaming proxy, voice UI, conversation persistence, S3 audio storage

### Modified Capabilities
- `auth-module`: Add `tier` field for premium feature gating
- `db-layer`: New `VoiceConversation` + `VoiceMessage` models + Alembic migration
- `rest-api`: Mount new `voice_routes.py` router
- `infra`: S3 bucket integration for audio file storage

## Approach

Direct-to-provider STT + backend-streamed TTS (Approach 1):
- Browser connects to Deepgram WS directly using temp token from `POST /voice/stt-token`
- Transcript text sent to LangGraph via existing `ainvoke` — no graph changes
- `POST /voice/tts` calls ElevenLabs REST streaming, proxies audio bytes back, stores TTS audio in S3
- `POST /voice/upload-audio` receives user's recorded audio, stores in S3, links to VoiceMessage
- Premium check: `require_premium` dependency wrapping `get_current_user`, checks `user.tier == "premium"`
- Persistence: `VoiceConversation` links user to LangGraph thread_id; `VoiceMessage` stores per-message transcript + S3 audio key for both user and assistant turns
- S3 storage: `aioboto3` async client, key pattern `voice/{user_id}/{conversation_id}/{message_id}.webm` (user) / `.mp3` (assistant)

## Affected Areas

| Area | Impact | Description |
|------|--------|-------------|
| `apps/backend/src/db/models.py` | Modified | `tier` on User, new VoiceConversation |
| `apps/backend/src/api/voice_routes.py` | New | STT token + TTS endpoints |
| `apps/backend/src/api/routes.py` | Modified | Mount voice router |
| `apps/web/app/voice/` | New | Voice chat page + components |
| `apps/web/middleware.ts` | Modified | Guard `/voice` route |
| `.env.example` (root, web, backend) | New | Document env vars |
| `apps/backend/src/voice/storage.py` | New | S3 upload/download async client |
| `apps/backend/pyproject.toml` | Modified | deepgram-sdk, httpx, aioboto3 as runtime |

## Risks

| Risk | Likelihood | Mitigation |
|------|------------|------------|
| Temp token browser exposure | Low | Short TTL (10s), scoped to STT |
| Safari autoplay blocks TTS | Med | Require user gesture before playback |
| No usage caps — cost exposure | Med | Premium-only limits blast radius; caps deferred |
| Secure context for mic access | Low | localhost for dev; HTTPS required in prod |
| S3 storage costs | Low | Premium-only limits volume; audio files are small (KB-MB range) |
| S3 credentials in env | Low | IAM roles in prod; explicit keys for local dev only |

## Rollback Plan

Revert Alembic migration, remove voice router mount from `routes.py`, delete `/voice` route. Zero coupling to text chat — fully additive change.

## Dependencies

- Deepgram API key with temp-token capability
- ElevenLabs API key + Spanish voice ID
- AWS S3 bucket + credentials (IAM role in prod, explicit keys in dev)
- HTTPS in production (microphone requirement)

## Success Criteria

- [ ] Premium user speaks Spanish, sees transcript, hears Spanish TTS response
- [ ] Non-premium user sees upgrade prompt on `/voice`
- [ ] Voice conversations persist across sessions
- [ ] Text chat (`/`) completely unaffected
- [ ] All voice endpoints require auth via `get_current_user`
- [ ] User and assistant audio files stored in S3, retrievable for playback
