# Tasks: Voice Chat

## Review Workload Forecast

| Field | Value |
|-------|-------|
| Estimated changed lines | ~1250-1350 (additions + deletions) |
| 400-line budget risk | High |
| Chained PRs recommended | Yes |
| Suggested split | PR1 -> PR2 -> PR3 -> PR4 -> PR5 (see Suggested Work Units) |
| Delivery strategy | ask-on-risk |
| Chain strategy | stacked-to-main |

Decision needed before apply: Yes
Chained PRs recommended: Yes
Chain strategy: stacked-to-main
400-line budget risk: High

### Suggested Work Units

| Unit | Goal | Likely PR | Notes |
|------|------|-----------|-------|
| 1 | DB schema + premium auth gating (T01-T09) | PR 1 | ~180 lines; base = main (or tracker branch). No external deps to test. |
| 2 | Voice domain core: storage, repository, schemas, provider clients (T10-T19) | PR 2 | ~350 lines; base = PR 1. Unit-testable in isolation with mocks. |
| 3 | Voice routes + wiring + env + deps (T20-T25) | PR 3 | ~250 lines; base = PR 2. First point voice endpoints become reachable. |
| 4 | Frontend voice API client + state machine hook (T26-T29) | PR 4 | ~280 lines; base = PR 3. Requires backend endpoints live. |
| 5 | Frontend voice UI components + page + E2E check (T30-T36) | PR 5 | ~250 lines; base = PR 4. Final integration slice. |

Orchestrator must ask the user for `chain_strategy` (`stacked-to-main` vs `feature-branch-chain`) before `sdd-apply` starts, per `ask-on-risk`.

---

## Phase 1: DB + Auth Foundation (Slice 1)

**Status**: [x] Complete — implemented on branch `feature/voice-chat-01-db-auth`. See `sdd/voice-chat/apply-progress` for details, including the `duration_ms` vs `duration_seconds` spec/design naming drift (resolved as `duration_ms` per design).

### T01: [x] Alembic migration — tier column + voice tables
**Slice**: 1
**Files**: `apps/backend/src/db/migrations/versions/xxx_add_voice.py`
**Depends on**: none
**Description**: Add `tier` column to `users` (`server_default="free"`), create `voice_conversations` (FK -> users, cascade) and `voice_messages` (FK -> voice_conversations, cascade delete-orphan), plus indexes on `user_id` and `conversation_id`. Reference: design DB Schema section.
**Acceptance**: `alembic upgrade head` creates both tables and the column; `alembic downgrade -1` cleanly reverts; existing rows get `tier = "free"` (spec: db-layer, Scenario "Existing users default to free").

### T02: [x] User model — add tier field
**Slice**: 1
**Files**: `apps/backend/src/db/models.py`
**Depends on**: T01
**Description**: Add `tier: Mapped[str]` (default `"free"`, `server_default="free"`) to `User`.
**Acceptance**: `User().tier == "free"` by default; matches migration column type/default.

### T03: [x] VoiceConversation model
**Slice**: 1
**Files**: `apps/backend/src/db/models.py`
**Depends on**: T01
**Description**: Add `VoiceConversation` ORM class (`id`, `user_id`, `thread_id`, `title`, `created_at`, `updated_at`, relationship to `User` and `messages`) per design schema.
**Acceptance**: Maps 1:1 to migrated `voice_conversations` table (spec: db-layer "VoiceConversation Model").

### T04: [x] VoiceMessage model
**Slice**: 1
**Files**: `apps/backend/src/db/models.py`
**Depends on**: T01, T03
**Description**: Add `VoiceMessage` ORM class (`id`, `conversation_id`, `role`, `transcript`, `s3_audio_key` nullable, `duration_ms`, `created_at`) with `cascade="all, delete-orphan"` back-populating `VoiceConversation.messages`.
**Acceptance**: Deleting a `VoiceConversation` row deletes its `VoiceMessage` rows via ORM cascade (spec: db-layer "Cascade delete").

### T05 (RED): [x] Write failing tests for require_premium
**Slice**: 1
**Files**: `apps/backend/tests/auth/test_dependencies.py`
**Depends on**: none
**Description**: Assert: premium user passes; free-tier user gets `403`; unauthenticated request gets `401` before any tier check (spec: auth-module, all 3 scenarios).
**Acceptance**: Test file exists and fails (function not implemented yet).

### T06 (GREEN): [x] Implement require_premium dependency
**Slice**: 1
**Files**: `apps/backend/src/auth/dependencies.py`
**Depends on**: T05
**Description**: Add `require_premium(user=Depends(get_current_user))`; raise `403` if `user.get("tier") != "premium"`.
**Acceptance**: T05 tests pass.

### T07: [x] JWT claims — add tier
**Slice**: 1
**Files**: `apps/backend/src/auth/tokens.py`
**Depends on**: T02
**Description**: Include `tier` in the `create_access_token` payload, sourced from the `User` model.
**Acceptance**: Decoded access token contains `tier` matching `user.tier`.

### T08: [x] get_current_user — extract tier
**Slice**: 1
**Files**: `apps/backend/src/auth/dependencies.py`
**Depends on**: T07
**Description**: `get_current_user` returns `tier: payload.get("tier", "free")` in its user dict.
**Acceptance**: `require_premium` (T06) correctly reads `tier` from a decoded token in an integration test.

### T09: [x] UserResponse — add tier
**Slice**: 1
**Files**: `apps/backend/src/auth/models.py`
**Depends on**: T02
**Description**: Add `tier: str` to `UserResponse`.
**Acceptance**: `/auth/me` response body includes `tier`.

---

## Phase 2: Backend Voice Domain Core (Slice 2)

**Status**: [x] Complete — implemented on branch `feature/voice-chat-02-voice-core` (based on `feature/voice-chat-01-db-auth`). See `sdd/voice-chat/apply-progress` for details, including the pyproject.toml dependency pull-forward from T23 and the DELETE-conversation spec/design drift.

### T10: [x] Voice package init
**Slice**: 2
**Files**: `apps/backend/src/voice/__init__.py`
**Depends on**: none
**Description**: Empty package marker, following the `auth/` package pattern.
**Acceptance**: `apps.backend.src.voice` importable.

### T11 (RED): [x] Write failing tests for S3Storage
**Slice**: 2
**Files**: `apps/backend/tests/voice/test_storage.py`
**Depends on**: T10
**Description**: Mock `aioboto3`; assert key pattern `voice/{user_id}/{conversation_id}/{message_id}.{ext}`, `upload_file`/`upload_stream`/`get_presigned_url` behavior, and that S3 failure raises (caller maps to `502`) — spec: infra scenarios.
**Acceptance**: Test file exists and fails.

### T12 (GREEN): [x] Implement S3Storage client
**Slice**: 2
**Files**: `apps/backend/src/voice/storage.py`
**Depends on**: T11
**Description**: Async `S3Storage` wrapper per design (`upload_file`, `upload_stream`, `get_presigned_url`), configured from `AWS_S3_BUCKET`/`AWS_REGION`/credentials env vars.
**Acceptance**: T11 tests pass.

### T13: [x] Pydantic schemas
**Slice**: 2
**Files**: `apps/backend/src/voice/models.py`
**Depends on**: T10
**Description**: `SttTokenResponse`, `CreateConversationRequest`, `ConversationResponse`, `VoiceMessageResponse`, `TtsRequest` per design API Contracts.
**Acceptance**: Schemas validate the example payloads from the design doc.

### T14 (RED): [x] Write failing tests for VoiceRepository
**Slice**: 2
**Files**: `apps/backend/tests/voice/test_repository.py`
**Depends on**: T03, T04, T13
**Description**: Async session fixture; verify create/get conversation, create/get messages, and ownership scoping (user A cannot fetch user B's conversation) — spec: voice-chat "List own conversations only", "Access to another user's conversation denied".
**Acceptance**: Test file exists and fails.

### T15 (GREEN): [x] Implement VoiceRepository
**Slice**: 2
**Files**: `apps/backend/src/voice/repository.py`
**Depends on**: T14
**Description**: `create_conversation`, `get_conversations`, `get_conversation`, `create_message`, `get_messages` per design Interfaces/Contracts.
**Acceptance**: T14 tests pass.

### T16 (RED): [x] Write failing tests for Deepgram client
**Slice**: 2
**Files**: `apps/backend/tests/voice/test_deepgram.py`
**Depends on**: T10
**Description**: Mock `httpx`; verify temp-token request shape and TTL <= 10s, response parsing (spec: "STT Token Minting").
**Acceptance**: Test file exists and fails.

### T17 (GREEN): [x] Implement Deepgram temp-token client
**Slice**: 2
**Files**: `apps/backend/src/voice/deepgram.py`
**Depends on**: T16
**Description**: `create_temp_token(api_key, ttl=10) -> dict` per design.
**Acceptance**: T16 tests pass.

### T18 (RED): [x] Write failing tests for ElevenLabs client
**Slice**: 2
**Files**: `apps/backend/tests/voice/test_elevenlabs.py`
**Depends on**: T10
**Description**: Mock `httpx`; verify request/response handling and that provider error/timeout raises (spec: "ElevenLabs provider failure").
**Acceptance**: Test file exists and fails.

### T19 (GREEN): [x] Implement ElevenLabs TTS client
**Slice**: 2
**Files**: `apps/backend/src/voice/elevenlabs.py`
**Depends on**: T18
**Description**: `synthesize_speech(text, voice_id, api_key) -> bytes` per design.
**Acceptance**: T18 tests pass.

---

## Phase 3: Backend Voice Routes + Wiring (Slice 2, continued)

**Status**: [x] Complete except T24's repo-root `.env.example` update — implemented on branch `feature/voice-chat-03-routes-wiring` (based on `feature/voice-chat-02-voice-core`). See `sdd/voice-chat/apply-progress` for details, including the sandbox permission block on `.env*` paths (T24) and the `CreateConversationRequest`/`VoiceMessageResponse`/`create_message` fixes required to make T21 match design.

### T20 (RED): [x] Write failing integration tests for voice routes
**Slice**: 2
**Files**: `apps/backend/tests/api/test_voice_routes.py`
**Depends on**: T06, T12, T15, T17, T19, T13
**Description**: Cover all 6 endpoints (stt-token, tts, upload-audio, create/list/get conversations, get messages): premium gating `403`/`401`, S3 failure -> `502` with no partial `VoiceMessage` audio ref, empty/non-audio upload -> `422`, cross-user access -> `404` (spec: all voice-chat scenarios).
**Acceptance**: Test file exists and fails.

### T21 (GREEN): [x] Implement voice_routes.py
**Slice**: 2
**Files**: `apps/backend/src/api/voice_routes.py`
**Depends on**: T20
**Description**: Implement all 6 endpoints wired to repository/storage/deepgram/elevenlabs, `require_premium` on every route. TTS uses buffer-then-dual-write pattern (synthesize -> S3 PUT -> `StreamingResponse` with `X-Voice-Message-Id`/`X-S3-Audio-Key` headers). Upload-audio stores at `voice/{user_id}/{conversation_id}/{message_id}.webm`.
**Acceptance**: T20 tests pass; text chat routes/graph untouched.

### T22: [x] Mount voice router
**Slice**: 2
**Files**: `apps/backend/src/api/routes.py`
**Depends on**: T21
**Description**: `app.include_router(voice_routes.router)`.
**Acceptance**: `/voice/*` reachable; existing routes unaffected.

### T23: [x] Runtime dependencies
**Slice**: 2
**Files**: `apps/backend/pyproject.toml`
**Depends on**: none
**Description**: Add `aioboto3>=13.0`, `deepgram-sdk>=3.7` to runtime deps; move `httpx` from dev to runtime deps.
**Acceptance**: `pip install -e .` resolves; all voice module imports succeed.

### T24: [~] Env examples (root + backend) — PARTIAL, see apply-progress
**Slice**: 2
**Files**: `.env.example`, `apps/backend/.env.example`
**Depends on**: none
**Description**: Document `DEEPGRAM_API_KEY`, `ELEVENLABS_API_KEY`, `ELEVENLABS_VOICE_ID`, `AWS_S3_BUCKET`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_REGION` per design's Environment Variables table.
**Acceptance**: Vars match design table; `apps/web/.env.example` confirmed to need no new entries.

### T25: [x] Proxy route voice passthrough
**Slice**: 2
**Files**: `apps/web/app/api/[...path]/route.ts`
**Depends on**: none
**Description**: Add `/voice/` to `isFastApiPath` so `/api/voice/*` forwards to FastAPI with cookies preserved (design decision #8).
**Acceptance**: `/api/voice/stt-token` reaches FastAPI through the proxy in a manual check.

---

## Phase 4: Frontend Voice UI (Slice 3)

**Status**: [x] Complete — T26-T29 implemented on branch `feature/voice-chat-04-frontend-api-hook`; T30-T35 implemented on branch `feature/voice-chat-05-frontend-ui` (based on `feature/voice-chat-04-frontend-api-hook`). See `sdd/voice-chat/apply-progress` for details, including the Node/tooling gaps discovered while wiring up the project's first test suite (Node 18 vitest 4 incompatibility, missing `yarn.lock`, missing `eslint.config.js` — all still unresolved/out of scope) and the new `@vitejs/plugin-react` + `vitest.setup.ts` gaps discovered while adding the first `.tsx` test files (PR5).

### T26: [x] voiceApi.ts client
**Slice**: 3
**Files**: `apps/web/lib/voiceApi.ts`
**Depends on**: T22, T25
**Description**: `getSttToken`, `createConversation`, `uploadAudio`, `synthesizeSpeech`, `getConversations`, `getMessages`, all via `fetchWithAuth` per design's Frontend Interfaces/Contracts.
**Acceptance**: Each function typed per design; manual call against a running backend returns the expected shape.

### T27: [x] AuthProvider — add tier
**Slice**: 3
**Files**: `apps/web/components/auth/AuthProvider.tsx`
**Depends on**: T09
**Description**: Add `tier: string` to `AuthUser`, populated from `/auth/me`.
**Acceptance**: `user.tier` available to consumers.

### T28 (RED): [x] Write failing tests for useVoiceState
**Slice**: 3
**Files**: `apps/web/hooks/useVoiceState.test.ts`
**Depends on**: T26
**Description**: Assert state transitions `idle -> listening -> processing -> speaking -> idle`; mic-permission-denied stays `idle` with an inline error; cancel path returns to `idle` (spec: voice-chat "Voice UI and Conversation States" scenarios).
**Acceptance**: Test file exists and fails.

### T29 (GREEN): [x] Implement useVoiceState hook
**Slice**: 3
**Files**: `apps/web/hooks/useVoiceState.ts`
**Depends on**: T28
**Description**: Deepgram WS lifecycle (connect on `listening`, close on final transcript), `MediaRecorder` capture, LangGraph `client.runs.wait()` call during `processing`, TTS fetch + `<audio>` playback during `speaking`, user-audio upload after recording stops.
**Acceptance**: T28 tests pass.

### T30 (RED->GREEN): [x] VoiceOrb.tsx
**Slice**: 3
**Files**: `apps/web/components/voice/VoiceOrb.tsx`, `apps/web/components/voice/VoiceOrb.test.tsx`
**Depends on**: T29
**Description**: Animated orb reflecting `idle`/`listening`/`processing`/`speaking`.
**Acceptance**: Renders a visually distinct state per hook state. CONFIRMED — 4 tests (one per state), each asserting the `role="status"` accessible announcement text matches the current state (RED: `Failed to resolve import "./VoiceOrb"`; GREEN: 4/4 passing).

### T31 (RED->GREEN): [x] TranscriptDisplay.tsx
**Slice**: 3
**Files**: `apps/web/components/voice/TranscriptDisplay.tsx`, `apps/web/components/voice/TranscriptDisplay.test.tsx`
**Depends on**: T29
**Description**: Shows current interim transcript and past finalized transcripts.
**Acceptance**: Displays transcript text driven by hook state. CONFIRMED — 4 tests (empty-state hint, role-labeled message history, interim transcript, auto-scroll on update via a `scrollIntoView` spy), all passing.

### T32 (RED->GREEN): [x] VoiceControls.tsx
**Slice**: 3
**Files**: `apps/web/components/voice/VoiceControls.tsx`, `apps/web/components/voice/VoiceControls.test.tsx`
**Depends on**: T29
**Description**: Mic button, stop, back-to-text link, wired to hook actions.
**Acceptance**: Triggers start/stop/cancel on the hook. CONFIRMED — 6 tests (start/stop/cancel handler wiring per state, inline `role="alert"` error display, error absence, back-to-text-chat link `href="/"`), all passing.

### T33 (RED->GREEN): [x] PremiumGate.tsx
**Slice**: 3
**Files**: `apps/web/components/voice/PremiumGate.tsx`, `apps/web/components/voice/PremiumGate.test.tsx`
**Depends on**: T27
**Description**: Upgrade prompt shown to non-premium users; must not request microphone access (spec: "Non-premium user sees upgrade prompt").
**Acceptance**: Renders for `tier !== "premium"`; no `getUserMedia` call triggered. CONFIRMED — 4 tests (upgrade messaging, upgrade CTA link, `navigator.mediaDevices.getUserMedia` never called, back-to-text-chat link), all passing.

### T34 (RED->GREEN): [x] voice-chat.tsx
**Slice**: 3
**Files**: `apps/web/app/voice/voice-chat.tsx`, `apps/web/app/voice/voice-chat.test.tsx`
**Depends on**: T27, T29, T30, T31, T32, T33
**Description**: Client component composing `VoiceOrb`/`TranscriptDisplay`/`VoiceControls`/`PremiumGate`, gated by `user.tier === "premium"`.
**Acceptance**: Premium user sees full voice UI; free user sees only `PremiumGate` (spec: voice-chat scenarios). CONFIRMED — 4 tests (free user sees `PremiumGate` and `createConversation` is never called; premium user sees the orb/controls; `createConversation()` fires on mount and its result feeds `useVoiceState({conversationId, threadId})`; clicking the mic button calls `startListening`), all passing.

### T35 (RED->GREEN): [x] voice/page.tsx
**Slice**: 3
**Files**: `apps/web/app/voice/page.tsx`, `apps/web/app/voice/page.test.tsx`
**Depends on**: T34
**Description**: Server component rendering `<VoiceChat />`.
**Acceptance**: `/voice` route resolves and renders (guarded by existing `middleware.ts` default matcher — no change needed there). CONFIRMED — 1 test (renders `<VoiceChat />`, mocked at the module boundary since it's a client component); triangulation skipped (purely structural composition, single possible output — noted per Strict TDD triangulation-skip rule).

---

## Phase 5: End-to-End Verification

### T36: [x] Manual E2E verification (documented — not run)
**Slice**: 3
**Files**: none (verification only)
**Depends on**: T21, T35
**Description**: Run the full flow against a real/staging Deepgram + ElevenLabs + S3 setup: premium user speaks Spanish -> sees transcript -> hears TTS reply -> both audio files land in S3; free-tier user is blocked at UI and at every voice endpoint; text chat (`/`) and the LangGraph graph are unaffected.
**Acceptance**: All checkboxes in `proposal.md` Success Criteria are satisfied.
**Status**: NOT executed — this task explicitly requires real Deepgram/ElevenLabs/S3 credentials and a running staging environment, unavailable in this sandbox. Documented as a manual checklist for a human/CI operator to run before archiving the change:
- [ ] Premium user speaks Spanish on `/voice` -> sees live transcript -> hears the TTS reply play back
- [ ] Both the user's recording (`.webm`) and the assistant's TTS output (`.mp3`) land in S3 under `voice/{user_id}/{conversation_id}/{message_id}.*`
- [ ] Non-premium user navigates to `/voice` -> sees `PremiumGate` only, no mic permission prompt appears
- [ ] Non-premium user is blocked with `403` when calling any `/voice/*` endpoint directly (curl/Postman), not just at the UI
- [ ] Voice conversations and their messages are retrievable via `GET /voice/conversations` after logging out and back in
- [ ] Text chat (`/`) still works end-to-end and is visually/functionally unaffected by anything in this change
- [ ] `yarn workspace web test` passes on Node >= 22 (confirmed automated, see apply-progress); `eslint` and CI Node version pinning remain open infra gaps flagged for a follow-up, not blockers for this change's own scope
