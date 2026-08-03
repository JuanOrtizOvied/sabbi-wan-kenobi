## Delta for voice-chat (NEW)

### Purpose

Give premium users a Spanish voice interface to the existing chat agent: browser captures speech, transcript is sent to the unmodified LangGraph graph, and the reply is spoken back — with every turn persisted, including its audio.

### Requirements

### Requirement: STT Token Minting

The system MUST expose `POST /voice/stt-token`, protected by `require_premium`, that mints a Deepgram temporary key scoped to Spanish (`es`) STT with a maximum TTL of 10 seconds.

#### Scenario: Premium user requests a token
- GIVEN an authenticated premium user
- WHEN `POST /voice/stt-token` is called
- THEN a scoped Deepgram temp key is returned with TTL <= 10s

#### Scenario: Non-premium user blocked
- GIVEN an authenticated free-tier user
- WHEN `POST /voice/stt-token` is called
- THEN `403` is returned and no token is minted

### Requirement: TTS Streaming Proxy

The system MUST expose `POST /voice/tts`, protected by `require_premium`, that streams ElevenLabs Spanish-voice audio back to the caller and persists the generated audio to S3, linked to the assistant `VoiceMessage`.

#### Scenario: Assistant reply is spoken and stored
- GIVEN a text reply from the agent
- WHEN `POST /voice/tts` is called with that text
- THEN audio bytes are streamed to the client
- AND the same audio is stored in S3 and referenced by `s3_audio_key` on the assistant message

#### Scenario: ElevenLabs provider failure
- GIVEN the ElevenLabs API returns an error or times out
- WHEN `POST /voice/tts` is called
- THEN `502` is returned
- AND no partial `VoiceMessage` audio reference is persisted

### Requirement: User Audio Upload

The system MUST expose `POST /voice/upload-audio`, protected by `require_premium`, that stores the user's recorded audio in S3 and links it to the corresponding `VoiceMessage`.

#### Scenario: User turn audio stored
- GIVEN a completed user recording and its transcript
- WHEN `POST /voice/upload-audio` is called
- THEN the audio is stored at `voice/{user_id}/{conversation_id}/{message_id}.webm`
- AND the `VoiceMessage.s3_audio_key` is set

#### Scenario: Invalid or empty audio rejected
- GIVEN an empty or non-audio payload
- WHEN `POST /voice/upload-audio` is called
- THEN `422` is returned and nothing is stored

### Requirement: Voice Conversation Persistence and CRUD

The system MUST persist every voice conversation and expose list, create, get, and delete operations scoped to the authenticated user.

#### Scenario: List own conversations only
- GIVEN a premium user with existing voice conversations
- WHEN `GET /voice/conversations` is called
- THEN only that user's conversations are returned

#### Scenario: Delete removes conversation and messages
- GIVEN an existing voice conversation owned by the caller
- WHEN `DELETE /voice/conversations/{id}` is called
- THEN the conversation and its `VoiceMessage` rows are removed

#### Scenario: Access to another user's conversation denied
- GIVEN a voice conversation owned by user A
- WHEN user B requests `GET /voice/conversations/{id}`
- THEN `404` is returned

### Requirement: Voice UI and Conversation States

The `/voice` route MUST render an orb/waveform UI driven by an explicit state machine: `idle -> listening -> processing -> speaking -> idle`, with transcript display, and MUST show an upgrade prompt instead of the recorder for non-premium users.

#### Scenario: Premium user completes a voice turn
- GIVEN a premium user on `/voice` in `idle` state
- WHEN they speak and release the mic
- THEN the UI transitions `listening -> processing -> speaking` and displays the transcript

#### Scenario: Non-premium user sees upgrade prompt
- GIVEN a free-tier user navigates to `/voice`
- THEN an upgrade prompt is shown
- AND no microphone access is requested

#### Scenario: Microphone permission denied
- GIVEN the browser denies microphone access
- WHEN the user attempts to speak
- THEN the UI shows an inline error and stays in `idle`

---

## Delta for auth-module (MODIFIED)

### ADDED Requirements

### Requirement: User Tier Field

The system MUST add a `tier` field (`free` | `premium`, default `free`) to the `User` model, set via Alembic migration with a safe default for existing rows.

#### Scenario: Existing users default to free
- GIVEN existing user rows before migration
- WHEN the migration is applied
- THEN all existing users have `tier = "free"`

### Requirement: Premium Gating Dependency

The system MUST provide a `require_premium` FastAPI dependency that wraps `get_current_user` and rejects non-premium users.

#### Scenario: Premium user passes
- GIVEN a user with `tier = "premium"`
- WHEN a route depends on `require_premium`
- THEN the request proceeds

#### Scenario: Free-tier user rejected
- GIVEN a user with `tier = "free"`
- WHEN a route depends on `require_premium`
- THEN `403` is returned

#### Scenario: Unauthenticated request rejected first
- GIVEN no valid session cookie
- WHEN a route depends on `require_premium`
- THEN `401` is returned before any tier check

---

## Delta for db-layer (MODIFIED)

### ADDED Requirements

### Requirement: VoiceConversation Model

The system MUST define a `VoiceConversation` ORM model (`id`, `user_id`, `thread_id`, `title`, `created_at`, `updated_at`) migrated via Alembic.

#### Scenario: Migration creates table
- GIVEN an empty database with the `users` table present
- WHEN `alembic upgrade head` runs
- THEN `voice_conversations` is created with a foreign key to `users`

### Requirement: VoiceMessage Model

The system MUST define a `VoiceMessage` ORM model (`id`, `conversation_id`, `role`, `transcript`, `s3_audio_key`, `duration_seconds`, `created_at`) migrated via Alembic.

#### Scenario: Migration creates table with FK
- GIVEN `voice_conversations` exists
- WHEN `alembic upgrade head` runs
- THEN `voice_messages` is created with a foreign key to `voice_conversations`
- AND `s3_audio_key` is nullable until upload completes

#### Scenario: Cascade delete
- GIVEN a `VoiceConversation` with messages
- WHEN the conversation row is deleted
- THEN its `VoiceMessage` rows are deleted via cascade, not application code

---

## Delta for infra (NEW — S3 audio storage)

> Note: distinct from the existing `deploy-infra` capability (Docker/CI/CD). Named `infra` per proposal; scoped strictly to S3 audio storage.

### Purpose

Provide async S3 storage for voice audio files (user recordings and TTS output), decoupled from request/response handling.

### Requirements

### Requirement: Async S3 Client

The system MUST provide `voice/storage.py` using `aioboto3` to upload and generate retrieval access for audio objects, configured from `AWS_S3_BUCKET`, `AWS_REGION`, and credentials via env vars locally / IAM role in prod.

#### Scenario: Upload succeeds
- GIVEN a valid audio byte stream and a computed key
- WHEN the storage client uploads it
- THEN the object exists at `voice/{user_id}/{conversation_id}/{message_id}.{ext}`

#### Scenario: S3 upload failure surfaces as error
- GIVEN S3 is unreachable or credentials are invalid
- WHEN an upload is attempted
- THEN the calling endpoint returns `502`
- AND the associated `VoiceMessage.s3_audio_key` remains unset

#### Scenario: Key pattern by role
- GIVEN a user-turn upload and an assistant-turn TTS upload for the same message id
- THEN the user audio key ends in `.webm` and the assistant audio key ends in `.mp3`

### Acceptance Criteria (all capabilities)

- Premium user completes a full voice turn (speak → transcript → spoken reply) with both audio files in S3
- Non-premium user is blocked at UI and at every voice endpoint (`403`)
- Voice conversations and messages persist and are retrievable after logout/login
- Deleting a conversation removes its messages and does not orphan S3 objects from the domain model's perspective (deletion of S3 objects itself is an implementation detail, not specified here)
- No voice endpoint is reachable without `get_current_user` passing first
- Text chat (`/`) and the LangGraph graph are unaffected by any of the above
