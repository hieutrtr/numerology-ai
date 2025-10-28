# AssemblyAI + Daily Python Integration Spec

This document captures the implementation blueprint for wiring AssemblyAI’s real-time streaming SDK and Daily.co’s Python tooling into the Pipecat-powered voice pipeline defined for User Story 1. It complements the Phase 3 integration spec with concrete library usage, module boundaries, and testing guidance.

## 1. Library Selection & Installation

| Capability | Library | Install Command | Notes |
|------------|---------|-----------------|-------|
| Real-time STT | `assemblyai` (Python SDK v3) | `pip install -U assemblyai` | Provides `StreamingClient` with microphone/file streaming helpers and event hooks for transcripts. citeturn1doc0 |
| Daily transport helpers | `daily-python` | `pip install daily-python` | Enables room/token management and lower-level client control (optional but useful for server-side tests). citeturn3doc0 |

Add both packages to the FastAPI service’s dependency manifest (e.g., `pyproject.toml` or `requirements.txt`) so the Pipecat runner can import them.

## 2. Backend Architecture

### 2.1 Module Layout

| Module | Responsibility |
|--------|----------------|
| `apps/voice_api/app/services/assemblyai_stream.py` | Wrapper around `StreamingClient` that connects to AssemblyAI, pushes PCM frames, and exposes async iterator for transcripts. |
| `apps/voice_api/app/services/elevenlabs_stream.py` | (Existing/future) handles TTS; referenced for completeness. |
| `apps/voice_api/app/pipecat/pipeline.py` | Orchestrates Pipecat processors: Daily transport → Silero VAD → AssemblyAI streaming → numerology → ElevenLabs. |
| `apps/voice_api/app/settings.py` | Load `ASSEMBLYAI_API_KEY`, timeout, model preferences (formatted finals, partials). |

### 2.2 Flow Diagram

```mermaid
flowchart TD
    DailyIn[DailyTransport PCM] -->|16 kHz frames| VAD[SileroVAD]
    VAD -->|speech start| AAIStream[AssemblyAI StreamingClient]
    AAIStream -->|Turn events| Transcripts[Transcript buffer]
    Transcripts --> Numerology[Numerology Intent]
    Numerology -->|text + metadata| ElevenLabs[ElevenLabs Streamer]
    ElevenLabs -->|PCM| DailyOut[DailyTransport Audio Out]
    Numerology --> Persist[SessionRepository.persist_turn]
    AAIStream --> Persist
```

### 2.3 AssemblyAI Integration Steps

1. **Configuration**  
   ```python
   import assemblyai as aai
   aai.settings.api_key = settings.ASSEMBLYAI_API_KEY
   aai.settings.http_timeout = 30.0
   ```

2. **Streaming Client Initialization**  
   Create a reusable `StreamingClient` with event handlers:
   ```python
   from assemblyai.streaming import (
       StreamingClient, StreamingClientOptions,
       StreamingEvents, StreamingParameters
   )

   client = StreamingClient(
       StreamingClientOptions(api_key=settings.ASSEMBLYAI_API_KEY)
   )

   def handle_turn(event):
       queue.put_nowait(event.transcript)

   client.on(StreamingEvents.Turn, handle_turn)
   client.connect(StreamingParameters(sample_rate=16000, formatted_finals=True))
   ``` citeturn2doc0

3. **Feeding PCM Frames**  
   - Convert Daily PCM frames to bytes (single-channel 16 kHz) and call `client.send_audio(buffer)`.
   - Flush on Silero silence detection (`client.send_audio(None)` or `client.terminate()` when session ends).

4. **Consuming Transcripts**  
   - Wrap the turn handler to publish transcripts into Pipecat’s async pipeline.
   - Persist USER turns once `event.transcript.final` is `True`.

5. **Cleanup**  
   - Call `client.disconnect()` during Pipecat shutdown to release the WebSocket.

### 2.4 Daily Integration Notes

- The REST provisioning logic already issues room URL/token; no new work required.  
- Optional: use `daily-python` in integration tests to validate room metadata or to spin up headless clients if we add automated media tests later.

## 3. Frontend Touchpoints

No new RN dependencies are required for AssemblyAI (handled server-side). The existing Pipecat client remains the primary interface.

## 4. Implementation Checklist

1. Add `assemblyai` and `daily-python` to backend dependencies; update Docker image build steps.
2. Create `assemblyai_stream.py` with:
   - Lifecycle class (`AssemblyAIStream`) exposing `start()`, `send_audio(bytes)`, `terminate()`, and async transcript iterator.
   - Event handlers for Begin/Turn/Error/Termination.
3. Update `apps/voice_api/app/pipecat/bot.py` (or new `pipeline.py`) to register processors:
   - Ingest frames from Daily transport, resample to 16 kHz.
   - Forward to `AssemblyAIStream`.
   - Push transcripts into numerology -> ElevenLabs -> Daily output.
4. Persist turns using `SessionRepository.persist_turn` (USER turns from STT, ASSISTANT turns after TTS).
5. Extend integration tests to mock AssemblyAI streaming responses (either by patching `StreamingClient` or providing fixture that emits transcripts).
6. Document environment variables and process in README/quickstart (`ASSEMBLYAI_API_KEY`, optional `ASSEMBLYAI_ENDPOINT`, streaming parameters).

## 5. Error Handling & Resilience

- **Timeouts:** Use AssemblyAI SDK’s configurable `http_timeout` and catch `StreamingError` to retry or downgrade. citeturn2doc0
- **Network Drops:** On `StreamingEvents.Error`, notify Pipecat to pause the pipeline, attempt reconnection, and inform the user via TTS fallback.
- **Latency Monitoring:** Record per-turn timestamps when transcripts arrive to ensure ≤500 ms target.

## 6. Testing Strategy

| Test Type | Description |
|-----------|-------------|
| Unit | Mock `StreamingClient` to ensure `AssemblyAIStream` forwards PCM and receives transcripts correctly. |
| Integration | Extend `test_session_start.py` to validate that transcripts trigger turn persistence (mock AssemblyAI). |
| Load | Use k6 or Locust to simulate burst traffic; ensure AssemblyAI connections stay under rate limits. |
| Manual | Run end-to-end session with sandbox AssemblyAI key; verify partial/final transcripts and assistant replies. |

## 7. Rollout Plan

1. Implement backend streaming modules behind feature flag (e.g., `ENABLE_REALTIME_STT`).
2. Deploy to staging with AssemblyAI sandbox key and Daily test project.
3. Run QA checklist: latency, barge-in, transcript accuracy.
4. Promote to production and monitor AssemblyAI usage metrics for rate compliance.

---
Once complete, this integration will supply real-time Vietnamese transcripts to the numerology engine, enabling the full voice dialogue experience described in User Story 1.
