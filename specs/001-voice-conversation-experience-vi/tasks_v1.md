---
description: "Task list for Voice Conversation Experience (Vietnamese-First)"
---

# Tasks: Voice Conversation Experience (Vietnamese-First)

**Input**: Design documents from `/specs/001-voice-conversation-experience-vi/` (plan.md, spec.md, research.md, data-model.md, contracts/openapi.yaml, quickstart.md, pipeline_review.md)  
**Prerequisites**: Familiarity with FastAPI + Pipecat runner (`apps/voice_api`), React Native client (`apps/mobile`), Nx tooling, and Redis/PostgreSQL services  
**Tests**: Follow `pipeline_review.md` guidance for integration coverage on the core voice loop; add further automated tests when the specification explicitly requests them  
**Organization**: Tasks are grouped by user story so increments remain independently deliverable

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Maps the task to a user story (US1…USn)
- Each description names the primary file path(s)

## Constitutional Gates (Complete before Phase work begins)

- [ ] T001 Update Nx version guardrails and scope tags in `package.json` and `nx.json` to confirm ≥21.6.1 compliance.
- [ ] T002 Document AssemblyAI latency targets, Silero sample rate, and ElevenLabs persona defaults in `specs/001-voice-conversation-experience-vi/assemblyai-daily-integration.md`.
- [ ] T003 Record FastAPI contract diffs, version strategy, and OpenAPI regeneration steps in `specs/001-voice-conversation-experience-vi/technical-spec.md` referencing `specs/001-voice-conversation-experience-vi/contracts/openapi.yaml`.
- [ ] T004 Capture React Native 0.79/Hermes readiness notes plus shadcn/Tailwind token updates in `specs/001-voice-conversation-experience-vi/plan.md`.
- [ ] T005 Outline observability metrics, GitGuardian scope, and incident playbook touchpoints in `AGENTS.md`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Align tooling, secrets, and documentation before implementation

- [X] T006 [P] Add `packageManager` entry for pnpm in `package.json` per pipeline review PR-T18.
- [X] T007 [P] Constrain Poetry build artifacts to `apps.voice_api` within `apps/voice_api/pyproject.toml` (PR-T14).
- [X] T008 [P] Create Daily/AssemblyAI/ElevenLabs template keys in `apps/voice_api/.env.example`.
- [X] T009 Update developer workflow steps in `specs/001-voice-conversation-experience-vi/quickstart.md` to reference `pnpm nx run voice_api:install/test/migrate`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish backend infrastructure required by all user stories

- [X] T010 Expose `AssemblyAIPipelineFactory` on FastAPI state in `apps/voice_api/app/main.py` (PR-T01).
- [X] T011 Add pipeline orchestration service in `apps/voice_api/app/services/pipecat_runner.py` to manage `PipelineTask` lifecycle (PR-T02).
- [X] T012 Introduce Alembic environment and Nx migrate target by updating `apps/voice_api/alembic.ini`, `apps/voice_api/migrations/env.py`, and `apps/voice_api/project.json` (PR-T16).
- [X] T013 [P] Refine optional Pipecat imports with `typing.TYPE_CHECKING` guards inside `apps/voice_api/app/pipecat/bot.py` (PR-T13).

---

## Phase 3: User Story 1 – Voice Dialogue Initiation (Priority: P1) 🎯 MVP

**Goal**: Enable Vietnamese-first voice dialogue with responsive AI replies after the user joins a Daily room.  
**Independent Test**: Execute an end-to-end voice session verifying STT → numerology insight → TTS response under 500 ms p95, including barge-in handling.

### Implementation for User Story 1

- [ ] T014 [US1] Launch Pipecat pipeline on session creation by invoking `apps/voice_api/app/services/pipecat_runner.py` from `apps/voice_api/app/api/routes/sessions.py` (PR-T03).
- [ ] T015 [US1] Wire numerology intent and ElevenLabs streaming processors in `apps/voice_api/app/pipecat/bot.py` with new services `apps/voice_api/app/services/numerology_service.py` and `apps/voice_api/app/services/elevenlabs_client.py` (PR-T04).
- [ ] T016 [US1] Persist user/assistant turns and refresh Redis context on final transcripts via `apps/voice_api/app/services/session_repository.py` and `apps/voice_api/app/services/session_context.py` (PR-T05).
- [ ] T017 [US1] Expose pipeline readiness/status endpoint in `apps/voice_api/app/api/routes/pipeline.py` and register it within `apps/voice_api/app/main.py` (PR-T06).
- [ ] T018 [US1] Handle pipeline status retries in the mobile client by updating `apps/mobile/src/lib/pipecat/connect.ts` and `apps/mobile/src/hooks/useVoiceSession.ts` (PR-T06).
- [ ] T019 [US1] Add integration coverage for the Daily → AssemblyAI → TTS flow in `tests/integration/test_voice_pipeline.py` (PR-T07).
- [ ] T020 [P] [US1] Replace `time_now_iso8601()` with a new helper in `apps/voice_api/app/utils/time.py` and update `apps/voice_api/app/pipecat/bot.py` accordingly (PR-T08).
- [ ] T021 [US1] Emit structured final/partial transcript frames inside `apps/voice_api/app/services/assemblyai_stream.py` and consume them in `apps/voice_api/app/pipecat/bot.py` (PR-T09).
- [ ] T022 [US1] Send `AssemblyAIStream.finish()` on silence and propagate VAD interrupts in `apps/voice_api/app/services/assemblyai_stream.py` plus `apps/voice_api/app/pipecat/bot.py` (PR-T10, PR-T12).
- [ ] T023 [US1] Fix Silero VAD analyzer instantiation and sample rate handling within `apps/voice_api/app/pipecat/bot.py` (PR-T11).

---

## Phase 4: User Story 2 – Voice Persona Selection (Priority: P2)

**Goal**: Allow users to choose “Thầy Trí” or “Cô An” before or mid-session while preserving streaming continuity.  
**Independent Test**: Switch persona during a simulated session and confirm voice prosody/lexicon changes without transport disruption.

### Implementation for User Story 2

- [ ] T024 [US2] Implement persona catalog GET endpoint in `apps/voice_api/app/api/routes/personas.py` and register it in `apps/voice_api/app/main.py`.
- [ ] T025 [US2] Add persona switch PATCH logic inside `apps/voice_api/app/api/routes/sessions.py` using `apps/voice_api/app/services/pipecat_runner.py`.
- [ ] T026 [US2] Load persona-specific ElevenLabs configs with caching in `apps/voice_api/app/services/elevenlabs_client.py` and `apps/voice_api/app/pipecat/bot.py`.
- [ ] T027 [US2] Persist persona preferences through `apps/voice_api/app/services/session_repository.py` and related models.
- [ ] T028 [US2] Update persona picker UI for selection and mid-session switches in `apps/mobile/src/screens/ConversationScreen.tsx` and `apps/mobile/src/hooks/useVoiceSession.ts`.
- [ ] T029 [P] [US2] Seed persona defaults and speech settings via `apps/voice_api/migrations/0002_seed_personas.py`.

---

## Phase 5: User Story 3 – Session Memory Continuity (Priority: P3)

**Goal**: Maintain session context (name, birthdate, prior concerns) so replies remain cohesive across turns.  
**Independent Test**: Run a three-turn scripted session verifying stored context is reused in responses and logged for summaries.

### Implementation for User Story 3

- [ ] T030 [US3] Capture profile details, numerology cues, and emotions in `apps/voice_api/app/services/session_context.py`.
- [ ] T031 [US3] Extract numerology entities from transcripts and feed prompts within `apps/voice_api/app/services/numerology_service.py`.
- [ ] T032 [US3] Persist context metadata on turns and summaries using `apps/voice_api/app/services/session_repository.py`.
- [ ] T033 [US3] Generate summaries and schedule 30-day cleanup in `apps/voice_api/app/services/session_summary_service.py` and hook cron/startup in `apps/voice_api/app/main.py`.
- [ ] T034 [P] [US3] Refresh Redis TTL on every turn/persona update inside `apps/voice_api/app/services/session_context.py` (PR-T20).
- [ ] T035 [US3] Expose GET `/api/v1/sessions/{sessionId}/turns` and `/summary` in `apps/voice_api/app/api/routes/sessions.py` per `contracts/openapi.yaml`.

---

## Phase 6: User Story 4 – Voice + Visual Mode (Priority: P4)

**Goal**: Provide synchronized waveform, glowing avatar, transcripts, and summary cards when Voice + Visual mode is active.  
**Independent Test**: Trigger voice-only and voice+visual flows ensuring animation sync within ±120 ms and transcript accuracy.

### Implementation for User Story 4

- [ ] T036 [US4] Persist session mode and VOICE_VISUAL handling via `apps/voice_api/app/schemas/sessions.py`, `apps/voice_api/app/models/__init__.py`, and `apps/voice_api/migrations/0003_add_voice_mode.py` (PR-T19).
- [ ] T037 [US4] Stream transcript frames over WebSocket by adding `apps/voice_api/app/api/routes/voice_ws.py` and wiring it in `apps/voice_api/app/main.py`.
- [ ] T038 [US4] Render waveform and glowing avatar using Daily events in `apps/mobile/src/components/VoiceVisualizer.tsx` and `apps/mobile/src/screens/ConversationScreen.tsx`.
- [ ] T039 [US4] Toggle transcript display and bookmarking UI in `apps/mobile/src/screens/ConversationScreen.tsx` leveraging new summary APIs.
- [ ] T040 [P] [US4] Build the voice+visual web experience in `apps/web/src/pages/VoiceSession.tsx` using shared persona and transcript data.
- [ ] T041 [US4] Expose POST `/api/v1/sessions/{sessionId}/insights` and summary card feeds through `apps/voice_api/app/api/routes/sessions.py` and `apps/voice_api/app/services/session_summary_service.py`.

---

## Final Phase: Polish & Cross-Cutting Concerns

- [ ] T042 Document Voice + Visual rollout, fallback voice messaging, and deployment checklist in `specs/001-voice-conversation-experience-vi/technical-spec.md`.
- [ ] T043 Close Daily HTTP clients after provisioning sessions by updating `apps/voice_api/app/services/daily.py` (PR-T21).
- [ ] T044 [P] Implement ElevenLabs fallback voice handling and user notifications in `apps/voice_api/app/services/elevenlabs_client.py` and `apps/mobile/src/screens/ConversationScreen.tsx`.
- [ ] T045 Implement observability metrics ingestion endpoint per contract in `apps/voice_api/app/api/routes/observability.py` and add logging hooks.

---

## Dependencies & Execution Order

- **Phase flow**: Setup (Phase 1) → Foundational (Phase 2) → US1 → US2 → US3 → US4 → Polish. Each phase depends on the previous one completing.
- **User story dependencies**: US1 establishes the working voice pipeline; US2, US3, and US4 all require US1. US3 depends on US2’s persona data to maintain context, while US4 consumes summaries produced in US3.
- **Task-specific notes**: T009 relies on T012 so documentation reflects the new migrate target; T025–T027 require T015–T017 to ensure pipeline orchestration exists; T041 depends on summaries from T033–T035.

---

## Parallel Execution Examples

- **Setup**: Run T006, T007, and T008 concurrently since they touch distinct config files.
- **US1**: After T014–T018 are stubbed, tackle T020 in parallel to unblock transcript and latency fixes.
- **US2**: Execute T029 alongside T024–T028 to seed personas while API/UI work progresses.
- **US3**: Handle T034 while T031–T033 implement context extraction logic.
- **US4**: Develop the web experience (T040) in parallel with mobile visualizations (T038–T039) once backend streaming (T036–T037) is available.
- **Polish**: T044 can proceed independently while T042–T045 finalize docs and endpoints.

---

## Implementation Strategy

- **MVP (US1 only)**: Complete Phases 1–2, then deliver US1 (T014–T023) to achieve a working Vietnamese voice loop before expanding scope.
- **Incremental delivery**: Layer US2 persona switching, then US3 memory, and finally US4 visuals—each story is independently testable per its acceptance criteria.
- **Risk mitigation**: Prioritize pipeline hardening tasks (T020–T023) early within US1 to avoid latent latency bugs; keep migrations (T012, T029, T036) coordinated with DBA reviews.
- **Operational readiness**: Use T033, T041, and T045 to ensure summaries, insights, and observability are production-ready before enabling Voice + Visual mode broadly.
