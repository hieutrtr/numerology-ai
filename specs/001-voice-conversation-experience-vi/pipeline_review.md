# Voice Pipeline Review — 2025-10-29

Comprehensive review of the Pipecat + AssemblyAI pipeline as implemented in `apps/voice_api/app/pipecat/bot.py` and `apps/voice_api/app/services/assemblyai_stream.py`. Findings map back to the USS1 integration spec (`assemblyai-daily-integration.md`) and highlight backend/frontend integration gaps.

## Development Task Roadmap (Recommended Order)

1. **Runner wiring**: PR-T01 → PR-T03 (expose the factory, add orchestration service, trigger pipeline startup per session).
2. **Core pipeline chain**: PR-T04 → PR-T07 (complete processor stack, persistence, client readiness checks, integration coverage).
3. **AssemblyAI stream hardening**: PR-T08 → PR-T10 (timestamp helper, final/partial handling, graceful shutdown & retries).
4. **VAD & transport tuning**: PR-T11 → PR-T12 (fix Silero instantiation, handle silence & interrupts correctly).
5. **Dependency/tooling hygiene**: PR-T13 → PR-T18 (type guards, Poetry packaging scope, AssemblyAI SDK alignment, Nx/CI commands).
6. **Session API hygiene**: PR-T19 → PR-T21 (document VOICE_ONLY, verify Redis TTL behaviour, close Daily `httpx` clients).

Work through the clusters sequentially to unblock a functioning US1 voice loop before layering later stories.

## 1. `_pipecat_runner` Lifecycle

- `apps/voice_api/app/main.py:25` instantiates `_pipecat_runner = create_pipecat_runner(app)` at import time, but the returned `AssemblyAIPipelineFactory` is never stored on the FastAPI app state nor consumed by any route or background task.
- Only usage is the shutdown hook (`app.on_event("shutdown")`) for cleanup, so pipelines are never created or run during a session.

**Tasks**
- **[PR-T01]** Expose the pipeline factory via `app.state.pipecat_runner` (or dependency provider) and document its purpose.
- **[PR-T02]** Create a service layer (e.g., `apps/voice_api/app/services/pipecat_runner.py`) that acquires the factory, builds/runs a `PipelineTask`, and ties it to session lifecycle events (Daily connections, WebSocket upgrades).

## 2. Current Pipeline Build Flow

1. `create_pipecat_runner(app)` (bot.py:286) checks for Pipecat availability, reads `ASSEMBLYAI_API_KEY`, and returns an `AssemblyAIPipelineFactory`.
2. `AssemblyAIPipelineFactory.build(...)` (bot.py:213) constructs a `DailyTransport` with Silero VAD, then delegates to `_build_pipeline_task(...)`.
3. `_build_pipeline_task(...)` (bot.py:244) wires the processors: `transport.input()` → `AssemblyAIStreamProcessor` → `transport.output()`.
4. `AssemblyAIStreamProcessor` pushes audio frames into `AssemblyAIStream`, which wraps the AssemblyAI SDK (`StreamingClient`) to collect transcripts (assemblyai_stream.py).
5. Transcripts are emitted as `TranscriptionFrame` instances; the pipeline never produces assistant responses because no downstream processors exist beyond `transport.output()`.

## 3. Issues Identified

| Severity | Issue | Details & Impact |
| --- | --- | --- |
| Blocker | Missing timestamp helper | `time_now_iso8601()` is invoked (bot.py:175) but undefined, causing `NameError` on first transcript and terminating the stream. |
| Blocker | Pipeline stops at STT | No numerology intent processor, ElevenLabs TTS, or turn persistence wired in; violates the spec’s flow diagram and prevents assistant audio output. |
| Blocker | Runner unused | Without routes/background jobs to start `PipelineTask.run`, the pipeline never executes, so US1 cannot function. |
| High | Transcript flooding | `AssemblyAIStreamProcessor` forwards every turn (likely partials) without marking finals; downstream systems cannot distinguish final transcripts for storage/LLM prompts. |
| High | Error recovery missing | `AssemblyAIStream._on_error` only logs; spec calls for pausing pipeline, retrying, or surfacing fallback TTS. |
| Medium | Silence flushing | No call to `AssemblyAIStream.send_audio(None)`/`terminate()` on VAD silence or Daily disconnect; transcripts may stall after end-of-speech. |
| Medium | Pipeline params | `PipelineParams.audio_out_sample_rate` is hard-coded to 24 kHz, but the plan references ElevenLabs Flash v2.5 (22.05 kHz default); resampling strategy undefined. |
| Medium | Factory signature | `create_pipecat_runner(app)` ignores `app`, missing chance to attach state or configuration (e.g., persona/numerology dependencies). |

## 4. Backend ↔ Frontend Integration Review

- **Backend**: REST session creation (`/api/v1/sessions`) provisions Daily credentials but never triggers the Pipecat runner. No WebSocket route or background task exists to bind Daily room joins to pipeline startup. `tests/apps/voice_api/integration/test_session_start.py` cannot validate audio flow under the current design.
- **Frontend**: `apps/mobile/src/lib/pipecat/connect.ts` joins Daily via `client.startBotAndConnect(...)`, expecting a bot already present in the room. Because the backend never launched a pipeline, the client will enter an empty Daily room with no assistant audio.
- **Shared Contracts**: No mechanism for passing the Pipecat bot URL/identity to the client, nor for persisting transcripts/summaries. Persona switching and other upcoming stories depend on this bridge.

**Tasks**
- **[PR-T03]** Implement backend hook (e.g., Daily webhook or FastAPI WebSocket) that calls `AssemblyAIPipelineFactory.build(...)` when a session is created or the bot should join the room; run the resulting `PipelineTask` in the background.
- **[PR-T04]** Ensure pipeline outputs assistant audio by integrating numerology intent logic and ElevenLabs streamer processors, matching the spec sequence.
- **[PR-T05]** Persist user/assistant turns via `SessionRepository` and Redis context service once final transcripts arrive.
- **[PR-T06]** Update mobile/web clients to confirm the bot is active (e.g., status endpoint, handshake message); add retry/UI messaging when the pipeline is offline.
- **[PR-T07]** Expand integration tests to simulate AssemblyAI responses and assert end-to-end flow (Daily connect → transcript → numerology reply → audio return).

## 5. AssemblyAI Stream Enhancements

- **[PR-T08]** Inject timestamp helper (e.g., `from ..utils.time import utc_now_iso8601`) and guard against missing loop when scheduling queue puts.
- **[PR-T09]** Track `event.transcript.final` / `confidence` and emit structured frames (`{"text": ..., "isFinal": ...}`) to reduce downstream logic duplication.
- **[PR-T10]** Add graceful termination path (`send_audio(None)` on silence, explicit `finish()` on pipeline end) and retries on `StreamingError`.

These tasks should be scheduled ahead of User Story 2 work; otherwise persona switching and session memory features lack a functioning voice pipeline foundation.

## 6. Additional Observations (2025-10-29 Update)

### 6.1 Silero VAD Wiring

- `AssemblyAIPipelineFactory.__init__` creates `_vad = SileroVADAnalyzer(sample_rate=16000, frame_length=512)`, but the analyzer’s constructor signature is `SileroVADAnalyzer(*, sample_rate: Optional[int] = None, params: Optional[VADParams] = None)`. Passing `frame_length` will raise `TypeError`, so the factory fails as soon as Silero VAD is available.
- Even after fixing instantiation, the analyzer needs proper `VADParams` (attack/decay thresholds) and hooks to flush/terminate AssemblyAI streams on silence to match the spec’s turn-detection expectations.

**Tasks**
- **[PR-T11]** Correct Silero VAD creation (remove `frame_length`, optionally set `params=VADParams(...)` to reflect 512-sample windows), instantiate a fresh analyzer per pipeline, and ensure Daily transport sets the sample rate to 16 kHz.
- **[PR-T12]** Wire VAD callbacks to send `AssemblyAIStream.send_audio(None)` (or pipeline interrupts) when silence is detected, keeping transcript turns aligned with user speech.

### 6.2 PipelineRunner Typing Hygiene

- Graceful-degradation imports set `PipelineRunner = None` when Pipecat isn’t installed. Later, `self._runner: Optional[PipelineRunner] = PipelineRunner()` triggers Pylance’s “Variable not allowed in type expression” because the annotation points to a runtime `None`.

**Task**
- **[PR-T13]** Refactor optional imports to keep type hints intact (e.g., by using `TYPE_CHECKING`, protocol stubs, or `pipecat_types` module) while still handling missing dependencies at runtime.

## 7. Dependency Management & Tooling Gaps (2025-10-29 Update)

Poetry adoption exposed additional integration issues:

- Poetry package config fails to install without adding `packages = [{ include = "apps", from = "../.." }]`, but this forces the install step to include the entire workspace in the sdist.
- `poetry run python -c "import apps.voice_api.app.main"` errors because `assemblyai.streaming.v3` (v0.45.5) no longer exports `TerminationReason`. The code should switch to `TerminationEvent.reason` or pin a compatible SDK version.
- Quickstart still references `nx run voice-api:migrate`, but no Alembic CLI target exists; migrations cannot be run via Nx today.
- Existing docs/tests assume dev workflow via `pytest` outside of Poetry. With the new Nx target, CI scripts need updating.
- Nx project registration requires `pnpm nx show project voice_api`, but monorepo relies on pnpm; ensure Corepack respects pnpm or document fallback.

**Tasks**
- **[PR-T14]** Create a dedicated backend package (e.g., expose `apps.voice_api` only) or adjust Poetry build configuration to avoid bundling the entire repo.
- **[PR-T15]** Update `assemblyai_stream.py` to remove `TerminationReason` import (use available attributes) or pin the SDK version that exposes it.
- **[PR-T16]** Add Alembic configuration (ini + env) and map an Nx `migrate` target that wraps `poetry run alembic upgrade head`; update docs accordingly.
- **[PR-T17]** Update CI/dev tooling references (scripts, docs, tests) to call `nx run voice_api:test` and other Poetry-backed commands.
- **[PR-T18]** Document Corepack/pnpm usage or add a repo-level `packageManager` configuration compatible with `pnpm nx ...` invocations.

## 8. Session API Alignment (2025-10-29 Update)

- `/api/v1/sessions` accepts `mode` (`VOICE_ONLY`/`VOICE_VISUAL`) but the backend ignores it; there’s no column, context field, or downstream logic tied to this flag.
- `SessionContextService` sets Redis TTL to 3600 seconds via `set(..., ex=SESSION_CONTEXT_TTL)`, and `update_emotion` refreshes the TTL by writing the key again. No additional health checks consume or extend the context beyond emotion updates.
- `provision_daily_session()` instantiates `DailyService()` without closing the underlying `httpx.AsyncClient` when the helper owns it, potentially leaking sockets in long-lived workers.

**Tasks**
- **[PR-T19]** Document that the backend currently supports only `VOICE_ONLY`; add a follow-up plan for `VOICE_VISUAL` before enabling the flag in clients or contracts.
- **[PR-T20]** Audit Redis session context usage—confirm which components refresh the TTL and whether more frequent writes (e.g., on turn persistence) are required; document behaviour.
- **[PR-T21]** Ensure `DailyService` closes its `httpx.AsyncClient` when used via `provision_daily_session()` (context manager or explicit `await close()`).
