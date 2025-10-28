---

description: "Task list for Voice Conversation Experience (Vietnamese-First)"

---

# Tasks: Voice Conversation Experience (Vietnamese-First)

**Input**: Design documents from `/specs/001-voice-conversation-experience-vi/`
**Prerequisites**: plan.md (required), spec.md (user stories), research.md, data-model.md, contracts/

**Tests**: Include only where explicitly listed below.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Constitutional Gates (MUST complete before Phase 0 sign-off)

- [x] CG01 Verify Nx version ≥21.6.1 and update `nx.json`/project tags to enforce app→lib dependencies only.
- [x] CG02 Document AssemblyAI streaming config, Silero sample rate handling, and ElevenLabs voice selections for this feature.
- [x] CG03 Capture FastAPI contract diffs, OpenAPI regeneration plan, and versioned route impact.
- [x] CG04 Confirm React Native 0.79/Hermes readiness and shadcn/Tailwind token updates for affected surfaces.
- [x] CG05 Plan safety updates: GitGuardian scan scope, incident playbook updates.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and baseline tooling

- [X] T001 Pin Nx version ≥21.6.1 and update workspace tags in `package.json`
- [X] T002 Author Docker services for PostgreSQL/Redis in `docker-compose.dev.yml`
- [X] T003 Create Google/Daily/AssemblyAI/ElevenLabs placeholders in `apps/voice-api/.env.example`
- [X] T004 Create Pipecat/Daily env sample for React Native in `apps/mobile/.env.example`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T005 Generate initial SQLModel migration for core tables in `apps/voice-api/migrations/0001_core_tables.py`
- [ ] T006 Define ORM models for users, sessions, personas in `apps/voice-api/app/models/__init__.py`
- [ ] T007 Configure database session + PgBouncer support in `apps/voice-api/app/deps/database.py`
- [ ] T008 Configure Redis connection helpers in `apps/voice-api/app/deps/redis.py`
- [ ] T009 Implement Google OAuth client wrapper in `apps/voice-api/app/services/google_oauth.py`
- [ ] T010 Create FastAPI router scaffolding in `apps/voice-api/app/api/__init__.py`
- [ ] T011 Install Pipecat + Daily dependencies in `apps/mobile/package.json`

**Checkpoint**: Foundation ready - user story implementation can now begin in parallel

---

## Phase 3: User Story 1 – Voice Dialogue Initiation (Priority: P1) 🎯 MVP

**Goal**: Enable a user to start a Vietnamese voice conversation, streaming audio through Daily/Pipecat and receiving ≤500 ms responses.

**Independent Test**: Execute an end-to-end scripted session (Vietnamese prompt → numerology reply) verifying turn latency ≤500 ms p95 using `apps/voice-api/tests/integration/test_session_start.py`.

### Implementation

- [ ] T012 [US1] Expose session creation REST endpoint in `apps/voice-api/app/api/routes/sessions.py`
- [ ] T013 [P] [US1] Implement Daily room provisioning service in `apps/voice-api/app/services/daily.py`
- [ ] T014 [US1] Build Pipecat bot factory with Silero/AssemblyAI/ElevenLabs pipeline in `apps/voice-api/app/pipecat/bot.py`
- [ ] T015 [US1] Mount Pipecat runner + WebSocket route in `apps/voice-api/app/main.py`
- [ ] T016 [P] [US1] Add integration test covering session start and Pipecat handshake in `apps/voice-api/tests/integration/test_session_start.py`
- [ ] T017 [US1] Configure Pipecat client provider in `apps/mobile/src/providers/PipecatProvider.tsx`
- [ ] T018 [P] [US1] Implement `useVoiceSession` hook to call `/api/v1/sessions` in `apps/mobile/src/hooks/useVoiceSession.ts`
- [ ] T019 [US1] Create conversation screen with mic controls in `apps/mobile/src/screens/ConversationScreen.tsx`
- [ ] T020 [P] [US1] Implement Daily connection helper using `startBotAndConnect` in `apps/mobile/src/lib/pipecat/connect.ts`
- [ ] T021 [US1] Generate REST client typings from OpenAPI in `libs/ui-foundation/api/client.ts`

**Checkpoint**: At this point, Voice Dialogue Initiation should be fully functional and testable independently

---

## Phase 4: User Story 2 – Voice Persona Selection (Priority: P2)

**Goal**: Allow users to choose “Thầy Trí” or “Cô An” and hear immediate persona-aligned responses.

**Independent Test**: Change personas mid-session and verify voice/lexicon adjustments using `apps/voice-api/tests/integration/test_persona_switch.py`.

### Implementation

- [ ] T022 [US2] Implement persona repository and caching in `apps/voice-api/app/services/persona.py`
- [ ] T023 [P] [US2] Expose persona list GET endpoint in `apps/voice-api/app/api/routes/personas.py`
- [ ] T024 [US2] Extend session PATCH endpoint for persona switching in `apps/voice-api/app/api/routes/sessions.py`
- [ ] T025 [P] [US2] Build persona selector UI in `apps/mobile/src/components/PersonaSelector.tsx`
- [ ] T026 [US2] Persist user persona preference in `apps/voice-api/app/services/preferences.py`
- [ ] T027 [P] [US2] Add persona switch integration test in `apps/voice-api/tests/integration/test_persona_switch.py`

**Checkpoint**: Persona Selection works independently once Voice Dialogue Initiation is complete

---

## Phase 5: User Story 3 – Session Memory Continuity (Priority: P3)

**Goal**: Retain session context (name, birthdate, prior numbers, emotions) and produce summaries within 30 days retention.

**Independent Test**: Run a three-turn session and confirm stored context is reflected in responses and summary via `apps/voice-api/tests/integration/test_session_memory.py`.

### Implementation

- [ ] T028 [US3] Create session context service bridging Postgres/Redis in `apps/voice-api/app/services/session_context.py`
- [ ] T029 [P] [US3] Persist conversation turns inside Pipecat pipeline in `apps/voice-api/app/pipecat/pipeline.py`
- [ ] T030 [US3] Implement summary generation + retention logic in `apps/voice-api/app/services/summaries.py`
- [ ] T031 [P] [US3] Add session summary REST endpoint in `apps/voice-api/app/api/routes/summaries.py`
- [ ] T032 [US3] Render summary cards UI in `apps/mobile/src/components/SessionSummaryCard.tsx`
- [ ] T033 [P] [US3] Add migration for retention job scheduling in `apps/voice-api/migrations/0002_summary_retention.py`

**Checkpoint**: Session Memory Continuity delivers added value without breaking prior stories

---

## Phase 6: User Story 4 – Voice + Visual Mode (Priority: P4)

**Goal**: Provide synchronized waveform, glowing avatar, transcript toggle, and saved insight cards during conversations.

**Independent Test**: Activate Voice + Visual mode and validate waveform sync/transcript toggle through `apps/mobile/tests/ui/voice_visual_mode.test.tsx`.

### Implementation

- [ ] T034 [US4] Implement waveform visualization component in `apps/mobile/src/components/VoiceWaveform.tsx`
- [ ] T035 [P] [US4] Build glowing avatar animation in `apps/mobile/src/components/VoiceAvatar.tsx`
- [ ] T036 [US4] Add transcript panel with toggle in `apps/mobile/src/components/TranscriptPanel.tsx`
- [ ] T037 [P] [US4] Hook RTVI/Daily events to UI state in `apps/mobile/src/hooks/useRTVIEvents.ts`
- [ ] T038 [US4] Create conversation summary screen navigation in `apps/mobile/src/screens/SummaryScreen.tsx`

**Checkpoint**: Voice + Visual Mode completes the cross-platform experience

---

## Phase N: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories

- [ ] T039 [P] Update quickstart instructions for Google-only auth and Daily flow in `specs/001-voice-conversation-experience-vi/quickstart.md`
- [ ] T040 Create k6 latency smoke script at `scripts/perf/k6/voice-latency.js`
- [ ] T041 Configure GitGuardian scan workflow in `.github/workflows/gitguardian.yml`

---

## Dependencies & Execution Order

- **Stories**: US1 (P1) → US2 (P2) → US3 (P3) → US4 (P4); later stories depend on the success of earlier ones for shared infrastructure.
- **Foundational before Stories**: Phase 2 must complete before any user story work begins.
- **Retention & Summary jobs** (US3) must precede summary UI rendering.

## Parallel Execution Examples

- After Phase 2, T013 (Daily service) and T017 (Pipecat provider) can proceed in parallel while T012 establishes REST contracts.
- Persona UI (T025) can run concurrently with backend preference persistence (T026) once T022 is complete.
- Waveform (T034) and avatar animations (T035) can run simultaneously, sharing mock event data from T037.

## Implementation Strategy

### MVP First (User Story 1 Only)
1. Complete Phases 1 & 2 (infrastructure ready).
2. Deliver US1 end-to-end voice session.
3. Validate latency KPI and deployment scripts before moving forward.

### Incremental Delivery
1. Merge US1 (voice initiation) as the MVP.
2. Layer US2 (persona selection) with targeted regression tests.
3. Add US3 (session memory) to unlock summaries.
4. Finish with US4 (voice + visual enhancements) and polish items.

### Parallel Team Strategy
- Backend engineer focuses on T012–T016 while frontend engineer tackles T017–T020.
- A second backend engineer can handle persona/summaries (T022–T033) once interfaces stabilize.
- Mobile/web specialist covers US4 visual tasks (T034–T038) concurrently with backend retention work.
