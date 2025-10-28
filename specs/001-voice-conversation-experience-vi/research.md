# Research – Voice Conversation Experience (Vietnamese-First)

## Decision: Pin Nx to 21.6.1 with supply-chain controls
- **Rationale**: Nx 21.6.0 and several adjacent releases (21.5.0–21.8.0) were compromised during the August 26, 2025 S1ngularity attack. Official guidance is to skip those tags and adopt 21.6.1+, which restores trusted publishing and hardens workflows. citeturn1search0turn1search1
- **Alternatives considered**: Staying on 21.4.x (misses new AI tooling and dependency graph fixes) or upgrading immediately to the unreleased 21.7.x channel (still under audit after the breach).

## Decision: Base mobile clients on React Native 0.79 + Metro 0.82
- **Rationale**: 0.79 delivers 3× faster Metro cold starts, Swift-compatible module registration, and an uncompressed Android JS bundle that cuts startup by ~12% in benchmarks—important for our voice-first UX. citeturn2search1turn2search3
- **Alternatives considered**: React Native 0.78 (no Metro performance revamp) or jumping to 0.82 (new architecture only, higher migration risk mid-project).

## Decision: FastAPI 0.115.12 with Pydantic 2.11
- **Rationale**: Latest patch release in the 0.115 train adds Pydantic 2.11 compatibility, preserves traceback integrity, and keeps Starlette capped <0.47—stable for production. citeturn8search0turn8search3
- **Alternatives considered**: FastAPI 0.116 alpha (unreleased) or 0.114.x (lacks Pydantic v2 improvements needed for immutable response models).

## Decision: AssemblyAI Universal Streaming in latency-optimized mode
- **Rationale**: Use immutable transcripts, disable formatting, and set aggressive turn detection (`min_end_of_turn_silence_when_confident` ≈160 ms) to consistently hit ≤500 ms round-trip latency. citeturn3search0turn3search5
- **Alternatives considered**: Balanced endpointing (adds ~300 ms) or third-party STT (longer lead time, no built-in turn detection).

## Decision: Silero VAD at 16 kHz, 512-frame windows
- **Rationale**: Official guidance recommends mono PCM at 16 kHz with 512-sample frames for NORMAL mode; aligns with AssemblyAI chunk sizes and Daily transport defaults. citeturn4search0turn4search2
- **Alternatives considered**: 8 kHz sampling (saves bandwidth but degrades Vietnamese tonal fidelity) or WebRTC VAD (higher false positives).

## Decision: ElevenLabs Flash v2.5 with persona presets
- **Rationale**: Flash v2.5 supports Vietnamese with sub-75 ms streaming latency, enabling responsive “Thầy Trí”/“Cô An” personas while keeping emotion tags for warmth. citeturn5search0turn5search2
- **Alternatives considered**: Eleven v3 (richer emotion but higher latency) or Multilingual v2 (doesn’t cover Vietnamese).

## Decision: Daily.co audio transport with 500 concurrent session target
- **Rationale**: Daily audio-only rooms scale to 100 k participants but recommend ≤10 active mics; we’ll provision for 500 concurrent conversations, 5 k daily active users, and enforce mic limits via track subscriptions. citeturn6search0turn6search1
- **Alternatives considered**: LiveKit self-hosting (higher infra overhead) or WebRTC DIY (longer build time, less observability).

## Decision: Pipecat runner 0.0.82 (stable) with Daily transport utilities
- **Rationale**: 0.0.82 introduces Daily `UserSpeakingFrame` events and urgent transport frames we need for interruption handling; Daily transport helper patterns in docs align with our pipeline. citeturn7search1turn7search0
- **Alternatives considered**: Staying on ≤0.0.70 (missing VAD hooks) or bleeding-edge 0.0.85.dev (pre-release churn).

## Decision: PostgreSQL 16 + PgBouncer transaction pooling
- **Rationale**: Connection pooling is a 2025 best practice for high-concurrency event workloads; start pool at 20 connections, enforce idle timeouts, and monitor usage. citeturn7search5turn7search0turn7search2
- **Alternatives considered**: Direct connections (risks exhausting `max_connections`) or session pooling (higher latency under burst).

## Decision: Docker Compose with multi-stage builds per app
- **Rationale**: Multi-stage Dockerfiles + `.dockerignore` keep FastAPI and React Native/web images lean, enabling affected-only Nx builds inside CI. citeturn8search0
- **Alternatives considered**: Single-stage images (slow, large) or host builds copied into runtime containers (misses reproducibility).

## Scale & Scope Parameters
- Concurrent Vietnamese conversations: **500** (with 10 active speaker slots per room).
- Daily active users: **5,000**.
- Session summary retention: **30 days** (per clarification).
- Target interruption recovery: **≤150 ms** on barge-in resume.
- Redis cache: voice persona metadata TTL 10 minutes.
