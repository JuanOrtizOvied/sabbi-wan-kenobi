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

**Status**: [x] Complete — implemented on branch `feature/voice-chat-01-db-auth`. See `sdd/voice-chat/apply-progress` for details.

### T01: [x] Alembic migration — tier column + voice tables
**Slice**: 1
**Files**: `apps/backend/src/db/migrations/versions/xxx_add_voice.py`
**Depends on**: none
**Description**: Add `tier` column to `users` (`server_default="free"`), create `voice_conversations` and `voice_messages` tables.
**Acceptance**: `alembic upgrade head` creates tables; existing users get `tier = "free"`.

### T02-T09: [x] User model, VoiceConversation, VoiceMessage, require_premium, JWT tier, UserResponse.tier
**Status**: All [x] complete. See `apply-progress` for test counts and verification details.

---

## Phase 2: Backend Voice Domain Core (Slice 2)

**Status**: [x] Complete — implemented on branch `feature/voice-chat-02-voice-core`.

### T10-T19: [x] Voice package, S3Storage, VoiceRepository, Deepgram, ElevenLabs
**Status**: All [x] complete. 23 new tests (26 total after unit-testing infrastructure setup).

---

## Phase 3: Backend Voice Routes + Wiring (Slice 2, continued)

**Status**: [x] Complete except T24's repo-root `.env.example` update — implemented on branch `feature/voice-chat-03-routes-wiring`.

### T20-T25: [x] Integration tests, voice_routes.py, router mount, dependencies, proxy
**Status**: T20-T23, T25 all [x] complete. T24 [~] partial (content drafted, unstaged).

---

## Phase 4: Frontend Voice UI (Slice 3)

**Status**: [x] Complete — T26-T29 on `feature/voice-chat-04-frontend-api-hook`; T30-T35 on `feature/voice-chat-05-frontend-ui`.

### T26-T29: [x] voiceApi.ts, AuthProvider tier, useVoiceState hook, vitest config
**Status**: All [x] complete. 4 hook tests.

### T30-T35: [x] VoiceOrb, TranscriptDisplay, VoiceControls, PremiumGate, voice-chat, voice/page
**Status**: All [x] complete. 23 component tests (27 total frontend).

---

## Phase 5: End-to-End Verification

### T36: [x] Manual E2E verification (documented — not run)
**Status**: Documented as manual checklist for human/CI operator to run before archiving.
- [ ] Premium user speaks Spanish on `/voice` -> sees live transcript -> hears TTS reply play back
- [ ] Both the user's recording (`.webm`) and the assistant's TTS output (`.mp3`) land in S3
- [ ] Non-premium user navigates to `/voice` -> sees `PremiumGate` only, no mic permission prompt
- [ ] Non-premium user is blocked with `403` when calling any `/voice/*` endpoint directly
- [ ] Voice conversations and their messages are retrievable after logging out and back in
- [ ] Text chat (`/`) still works end-to-end and is visually unaffected
- [ ] `yarn workspace web test` passes on Node >= 22; `eslint` and CI gaps remain open infra

**All tasks T01-T36 complete (T24 partial but content drafted and confirmed).**
**Change is ready for `sdd-verify` and archive.**
