# Phase 3 Integration Spec – Voice Dialogue Initiation

This document expands Phase 3 (User Story 1) into a detailed integration plan covering backend services, the Pipecat voice pipeline, and the React Native client. It explains the control flow, data flow, and external dependencies so implementation and QA teams share a common reference.

## 1. High-Level Sequence

```mermaid
sequenceDiagram
    autonumber
    participant User
    participant RN as React Native App
    participant API as FastAPI (voice-api)
    participant Pipecat as Pipecat Runner
    participant Daily as Daily.co Transport
    participant STT as AssemblyAI Streaming STT
    participant TTS as ElevenLabs Streaming TTS

    User->>RN: Tap “Nhấn để nói chuyện với Thầy”
    RN->>API: POST /api/v1/sessions { personaId }
    API-->>Daily: Create room + token (REST)
    API->>API: Persist ConversationSession & cache context
    API-->>RN: 201 { sessionId, roomUrl, token }
    RN->>Daily: Join room & publish microphone
    RN->>Pipecat: startBotAndConnect(sessionId)
    Pipecat->>Daily: Subscribe to audio frames
    Daily-->>Pipecat: User audio frames
    Pipecat->>Pipecat: Silero VAD detects speech
    Pipecat->>STT: Stream PCM (AssemblyAI)
    STT-->>Pipecat: Transcript partials + end_of_turn
    Pipecat->>API: Persist ConversationTurn (USER)
    Pipecat->>Pipecat: Numerology service produces insight
    Pipecat->>TTS: Request ElevenLabs voice stream
    TTS-->>Pipecat: Audio stream (Vietnamese)
    Pipecat->>Daily: Send assistant audio frames
    Daily-->>RN: Play audio & update waveform
    Pipecat->>API: Persist ConversationTurn (ASSISTANT)
    RN-->>User: Glow avatar, transcript, insight controls
```

## 2. Backend Responsibilities (FastAPI)

| Component | File(s) | Responsibilities |
|-----------|---------|-------------------|
| Session Router | `apps/voice-api/app/api/routes/sessions.py` | Validate persona, create `ConversationSession`, call Daily REST (room/token), seed Redis context, respond with session payload. |
| Daily Service | `apps/voice-api/app/services/daily.py` | Call Daily `/rooms` & `/access-tokens`, enforce TTL caches, handle error retries. |
| Session Repository | `apps/voice-api/app/services/session_repository.py` (to create) | Encapsulate SQLModel writes for sessions & turns; ensures `created_by_version` set from Git SHA. |
| Turn Persistence | `apps/voice-api/app/pipecat/pipeline.py` | Assembles event listeners so Pipecat writes USER/ASSISTANT turns using Session Repository within async tasks. |
| Redis Context | `apps/voice-api/app/services/session_context.py` | Manage `session:{id}:context` (persona, emotion, last_turn). |

### 2.1 Request Flow

1. **Authenticate** with JWT (issued after Google OAuth).
2. `POST /api/v1/sessions`
   - Validate persona existence.
   - Call Daily service → room URL + token.
   - Create `ConversationSession` row.
   - Cache context in Redis (persona, emotion=NEUTRAL).
   - Return session payload with room credentials.

3. Pipecat runner is already mounted; `startBotAndConnect` triggers session handshake using `sessionId`.
4. During conversation, Pipecat persists turns and updates context store.

### 2.2 Error Handling

- Daily room failure → 500 with `DAILY_ROOM_ERROR`, leaving no session record.
- AssemblyAI error mid-turn → pipeline sends fallback text response and logs to observability; turn stored with `latency_ms` and `stt_confidence=None`.
- Redis outage → pipeline falls back to in-memory context but logs warning (resync on next successful Redis write).

## 3. Pipecat Pipeline Structure

```mermaid
flowchart LR
    subgraph Ingress
        A[DailyTransport (audio_in=true)] -->|PCM 48kHz| B[Resample 16kHz]
    end
    B --> C[Silero VAD Analyzer]
    C -->|Speech detected| D[AssemblyAI Universal Streaming]
    D --> E[Numerology Intent Runtime]
    E --> F[Conversation Persistence]
    E --> G[Response Planner]
    G --> H[ElevenLabs Flash v2.5]
    H --> I[Frame Chunker]
    I -->|Assistant PCM| A
```

- **Transport**: `DailyTransport` configured with `DailyParams(audio_in_enabled=True, audio_out_enabled=True, vad_analyzer=SileroVADAnalyzer(...))`.
- **Resampling**: Ensure 48 kHz WebRTC audio is downsampled to 16 kHz mono before Silero and STT.
- **Silero**: NORMAL mode, frame size 512, energy threshold tuned for Vietnamese tonal patterns. Emits `UserSpeakingFrame` for barge-in detection.
- **AssemblyAI**: `enable_partial_results=False`, `end_of_turn` silence ≈160 ms, Vietnamese language auto-detect.
- **Numerology Runtime**: Maps transcript → numerology insights (use session context). Returns text + metadata (numbers, emotions).
- **Persistence**: Writes `ConversationTurn` entries (USER & ASSISTANT) via repository (async, outside transport loop).
- **Planner**: Select persona voice parameters, gather prompts (e.g., gentle cues).
- **ElevenLabs**: Flash v2.5 streaming endpoint; maintain phoneme caches in Redis.
- **Chunker**: Splits returned PCM into Daily frames and injects to transport.

## 4. React Native Client Integration

| Module | File | Description |
|--------|------|-------------|
| Provider | `apps/mobile/src/providers/PipecatProvider.tsx` | Wraps app with `PipecatClientProvider` & daily transport factory (RNDailyTransport). |
| Session Hook | `apps/mobile/src/hooks/useVoiceSession.ts` | Manages JWT auth, calls `POST /api/v1/sessions`, stores `sessionId`, `roomUrl`, `token`, calls `startBotAndConnect`. |
| Daily Connect | `apps/mobile/src/lib/pipecat/connect.ts` | `startBotAndConnect({ roomUrl, token, metadata })`, attaches Daily event listeners. |
| Conversation UI | `apps/mobile/src/screens/ConversationScreen.tsx` | Mic button, waveform, transcript panel, persona display. Hooks into `useRTVIClientEvent` for audio levels and assistant speaking events. |
| Insight Actions | `apps/mobile/src/hooks/useInsights.ts` (future) | Saves insights via REST endpoint. |

### 4.1 Frontend Flow

1. User taps mic → `useVoiceSession.startConversation(personaId)`.
2. Hook fetches session, caches credentials, navigates to active conversation state.
3. `startBotAndConnect` returns a `client` instance; we register event listeners:
   - `client.on("audioLevel")` → animate waveform.
   - `client.on("assistantSpeaking")` → glow avatar, preload transcript.
   - `client.on("transcript")` → store text for `TranscriptPanel`.
4. When user taps “Stop”, hook sends `PATCH /sessions/{id}` to mark status or closes Daily connection → Pipecat receives disconnect event and ends session.

### 4.2 Edge Conditions

- **Token Expiry**: If Daily token expires mid-call, RN hook requests refresh via `POST /sessions/{id}/token` (extension to be added) or ends session gracefully.
- **Network Loss**: Expo subscription triggers reconnect logic; after 5 s Pipecat marks session TIMEOUT.
- **Transcript Toggle**: Maintains local state; transcripts fetched from `GET /turns` if offline caching is needed.

## 5. Data Contracts Recap

| Contract | Request | Response | Data Touchpoints |
|----------|---------|----------|------------------|
| `POST /api/v1/sessions` | `{ personaId, mode }` | `Session` JSON with `transport.roomUrl/token` | Creates `ConversationSession`, caches context, daily token. |
| `GET /api/v1/sessions/{id}` | — | Session JSON | Reads `ConversationSession`, `VoicePersona`. |
| `GET /api/v1/sessions/{id}/turns` | `?cursor` | `TurnList` | Reads `ConversationTurn`. |
| WebSocket `/ws/v1/sessions/{id}/voice` | JWT header | Bi-directional frames | Pipecat transport pipeline. |

## 6. Testing Strategy (Phase 3)

- **Integration Test** (`apps/voice-api/tests/integration/test_session_start.py`):
  - Mock Daily + AssemblyAI endpoints.
  - Verify `ConversationSession` and first USER turn persisted.
  - Assert response latency metrics recorded.
- **React Native Smoke**: Use Expo to simulate session start, ensure waveforms & transcripts update.
- **Manual Barge-In Check**: Confirm Silero triggers `UserSpeakingFrame` within 150 ms and stops assistant audio.

---
This spec should be referenced alongside `api-data-mapping.md` when implementing US1 tasks (T012–T021). Update as the pipeline evolves or additional persona/language features are introduced.
