# Implementation Plan: Voice Conversation Experience (Vietnamese-First)

**Branch**: `001-voice-conversation-experience-vi` | **Date**: 2025-10-28 | **Spec**: `/specs/001-voice-conversation-experience-vi/spec.md`
**Input**: Feature specification from `/specs/001-voice-conversation-experience-vi/spec.md`

**Note**: This template is filled in by the `/speckit.plan` command. See `.specify/templates/commands/plan.md` for the execution workflow.

## Summary

Deliver a Vietnamese-first, voice-led numerology companion. The React Native client authenticates with Google, hits FastAPI to create a session, receives Daily room credentials, then connects via `@pipecat-ai/react-native-daily-transport` to Pipecat running inside FastAPI. Audio flows Daily → Silero VAD → AssemblyAI STT → numerology logic → ElevenLabs TTS → Daily back to the client, sustaining sub-500 ms latency while preserving contextual memory across turns.

## Technical Context

<!--
  ACTION REQUIRED: Replace the content in this section with the technical details
  for the project. The structure here is presented in advisory capacity to guide
  the iteration process.
-->

**Language/Version**: Python 3.11 (FastAPI 0.115.x), TypeScript (React Native 0.79) — update if the feature diverges  
**Primary Dependencies**: Nx ≥21.6.1, `pipecat-ai` ≥0.0.91, AssemblyAI Universal Streaming, Silero VAD, ElevenLabs v3 (adjust if not in scope)  
**Storage**: PostgreSQL (session summaries, persona configs), Redis (voice cache & session state)  
**Testing**: pytest, `nx test`, Detox, React Native Testing Library, k6 (streaming load)  
**Target Platform**: FastAPI services (Linux containers) + React Native (iOS 17+, Android 14), React Native Web  
**Project Type**: Nx monorepo (apps + libs)  
**Performance Goals**: Voice round-trip latency ≤500 ms p95, mobile cold start <3 s, API success ≥99.9%, reconnect within 5 s  
**Constraints**: Secrets externalized, streaming endpoints maintain HTTP/2, VAD sample rate fixed at 8/16 kHz, Docker/Docker Compose orchestration  
**Scale/Scope**: 500 concurrent Vietnamese conversations; 5,000 daily active users; 2 primary client surfaces (mobile voice-first, voice+visual web)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- [x] Nx baseline ≥21.6.1, tag-based boundaries enforced, and proposed dependency edges reviewed via `nx graph`.
- [x] Voice pipeline impact documented: AssemblyAI streaming config, Silero sample rate handling, ElevenLabs voice selection & caching.
- [x] FastAPI contract diffs captured with OpenAPI generation plan and versioning strategy.
- [x] Cross-platform parity confirmed: React Native 0.79/Hermes readiness, shadcn/Tailwind token updates, shared TypeScript SDK alignment.
- [x] Safety updates defined: GitGuardian scan path, incident playbook touchpoints.

## Project Structure

### Documentation (this feature)

```text
specs/[###-feature]/
├── plan.md              # This file (/speckit.plan command output)
├── research.md          # Phase 0 output (/speckit.plan command)
├── data-model.md        # Phase 1 output (/speckit.plan command)
├── quickstart.md        # Phase 1 output (/speckit.plan command)
├── contracts/           # Phase 1 output (/speckit.plan command)
└── tasks.md             # Phase 2 output (/speckit.tasks command - NOT created by /speckit.plan)
```

### Source Code (repository root)
<!--
  ACTION REQUIRED: Replace the placeholder tree below with the concrete layout
  for this feature. Delete unused options and expand the chosen structure with
  real paths (e.g., apps/admin, packages/something). The delivered plan must
  not include Option labels.
-->

```text
apps/
├── voice_api/           # FastAPI service (HTTP/WebSocket)
├── mobile/              # React Native iOS/Android bundle
└── web/                 # React Native web bundle

libs/
├── voice-domain/        # Pipecat orchestration, AssemblyAI contracts
├── llm-clients/         # LLM integrations, response shaping
├── ui-foundation/       # shadcn + Tailwind design system
└── data-access/         # Shared data stores, caching adapters

tools/
└── scripts/             # Nx tooling, MCP bootstrap, release automation

tests/
├── contract/
├── integration/
└── e2e/
```

**Structure Decision**: Adopt constitution-aligned structure; apps house deployables (`voice_api`, `mobile`, `web`), domain logic lives in scoped `libs/` packages (voice pipeline, numerology, UI), shared tooling in `tools/scripts`. No additional top-level projects required at this stage.

## Complexity Tracking

No constitutional violations projected; existing Nx app/lib layout and toolchain satisfy governance rules.

## Phase 0 – Research & Validation

**Objectives**
- Lock third-party service configurations (Daily, AssemblyAI, ElevenLabs, Silero) for Vietnamese latency targets.
- Confirm infrastructure guardrails (Nx version, Docker build strategy, PostgreSQL + PgBouncer, Redis footprints).
- Validate concurrency and retention expectations with product/security.

**Tasks**
- Review Daily transport limits, token lifetimes, and recommended mic concurrency. citeturn6search0turn6search1
- Finalize AssemblyAI Universal Streaming parameters (turn detection silence thresholds, formatting flags). citeturn3search0turn3search5
- Benchmark Silero VAD NORMAL vs. AGGRESSIVE modes at 16 kHz for Vietnamese speech clips. citeturn4search0
- Select ElevenLabs Flash v2.5 Vietnamese voices and capture phoneme caching strategy. citeturn5search0turn5search2
- Document Pipecat runner 0.0.82 features required for Daily integration (UserSpeakingFrame, urgent frames). citeturn7search1
- Size infrastructure for 500 concurrent sessions / 5k DAU and design PgBouncer pooling. citeturn7search5turn7search2
- Produce research.md (complete) recording decisions, rationale, and skipped alternatives.

## Phase 1 – Architecture & Design

**Backend (FastAPI + Pipecat)**
- Scaffold `apps/voice_api` with routers for Google OAuth, session lifecycle (issue sessionId + Daily credentials), persona management, insights, and the Pipecat runner WebSocket upgrade.
- Implement Pipecat bot factory:
  - Create `create_transport` wrapper for Daily credentials via `configure()`.
  - Wire Silero VAD (16 kHz, 512-frame) → AssemblyAI streaming STT (latency mode) → numerology intent service → ElevenLabs Flash v2.5 streaming TTS; ensure the runner exposes Daily transport events (UserSpeakingFrame) for barge-in.
- Define retention jobs for session summaries (30-day auto-delete) and Redis cache eviction.
- Harden security: JWT bearer auth, token encryption, GitGuardian scanning, secret management via env/secret store.

**Database & Data Model**
- Apply PostgreSQL migrations for entities in `data-model.md` (UserProfile, ConversationSession, ConversationTurn, SessionSummary, VoicePersona, PersonaPreference, OAuthToken).
- Configure PgBouncer transaction pooling and migration workflows.
- Build Redis key management and TTL policies for session context and phoneme caches.

**API Contracts**
- Generate OpenAPI spec (contracts/openapi.yaml) and ensure tests validate FastAPI router parity.
- Add integration contract tests for persona retrieval, session creation, insight saving, summary fetch.

**Frontend (React Native + Web)**
- Integrate `@pipecat-ai/client-js` + `@pipecat-ai/react-native-daily-transport` with `PipecatClientProvider`.
- On session start: call FastAPI `POST /api/v1/sessions`, receive `sessionId` + Daily room URL/token, invoke `startBotAndConnect()` to join Daily and trigger the Pipecat bot.
- Implement voice controls: start session, persona switch, mute/repeat, transcript toggle, insight bookmarking.
- Render waveform + glowing avatar using `useRTVIClientEvent` hooks (audio level, assistant speaking).
- Ensure Hermes compatibility, Metro asset config, and Tailwind/shadcn token usage across mobile/web.

- **Outputs**
- Updated data-model, OpenAPI contracts, quickstart guide, technical specification, and AGENTS.md (complete).
- Post-design Constitution Check (all gates satisfied).

## Phase 2 – Implementation Strategy (Preview)

**Milestone 1: Infrastructure & Auth**
- Implement Google OAuth provider and JWT issuance.
- Provision Docker Compose targets, Nx pipelines, migrations, PgBouncer, Redis.

**Milestone 2: Voice Pipeline MVP**
- Deliver FastAPI Pipecat runner, Daily transport integration, AssemblyAI/Silero/ElevenLabs wiring.
- Enable React Native app to join Daily rooms and exchange audio.

**Milestone 3: Experience Layer**
- Build persona picker, waveform UI, transcript toggle, insight saving, session summary page.
- Validate context memory (SessionContext) and barge-in behaviour.

**Milestone 4: Hardening & QA**
- Implement retention jobs, run k6 load, add Detox/e2e scripts, finalize GitGuardian checks.

Implementation tasks will be broken down via `/speckit.tasks` after this plan.
