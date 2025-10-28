# Technical Specification – Voice Conversation Experience (Vietnamese-First)

## 1. Architecture Overview

- **Monorepo**: Nx ≥21.6.1 orchestrating `apps/voice-api`, `apps/mobile`, `apps/web`, and domain-scoped `libs/`.
- **Backend**: FastAPI 0.115.x service hosting both REST APIs and the Pipecat runner (v0.0.82) that orchestrates the voice pipeline.
- **Frontend**: React Native 0.79 (Hermes enabled) with shared code for mobile (iOS 17+/Android 14) and web. Daily.co transport handled via `@pipecat-ai/react-native-daily-transport`.
- **Data Layer**: PostgreSQL 16 (durable session summaries, personas, OAuth linkage) fronted by PgBouncer transaction pooling; Redis 7 for session context and TTS cache.
- **Voice Pipeline**: Daily.co transport → Silero VAD → AssemblyAI Universal Streaming STT → numerology intent service → ElevenLabs Flash v2.5 Vietnamese TTS.
- **Auth**: Google OAuth 2.0 (server-side code exchange) issuing JWT bearer tokens.

## 2. Voice Pipeline Components

| Stage | Implementation | Key Settings |
|-------|----------------|--------------|
| Transport | `DailyTransport` (pipecat-ai[daily]) | Audio-only rooms, mic limit ≤10, token TTL 5 min |
| VAD | `SileroVADAnalyzer` | Sample rate 16 kHz mono, frame size 512, mode NORMAL |
| STT | `AssemblyAIStreamingSTTService` | Endpoint: Universal Streaming, `enable_partial_results=false`, `end_of_turn` silence ≈160 ms |
| Intent | `libs/voice-domain/numerology_service` | Maps transcripts to numerology insights leveraging user context |
| TTS | `ElevenLabsStreamingTTSService` | Voices: Flash v2.5 (Thầy Trí, Cô An), phoneme caches stored in Redis (TTL 10 min) |
| Output | Daily downstream audio | Supports barge-in by pausing on VAD trigger |

### Pipecat Runner Integration
1. FastAPI app mounts Pipecat runner using `run_app(bot_factory=create_voice_bot)`.
2. `create_voice_bot` inspects runner args, builds `DailyTransport` via helper `configure()` (fetching room URL/token from Daily API).
3. Pipeline tasks:
   - Audio frames from Daily → Silero VAD gating.
   - On speech event, stream PCM to AssemblyAI (async generator).
   - Convert transcripts to intents/insights; persist turn context.
   - Send Vietnamese replies via ElevenLabs streaming to Daily output.
4. Return `PipecatBot` with interrupt handling (UserSpeakingFrame) and error hooks to fallback to text transcript.

## 3. Backend Modules (`apps/voice-api`)

- `api/auth.py`: Google OAuth callback endpoint -> exchange code for tokens, store user record, issue JWT.
- `api/sessions.py`: REST endpoints to create/update sessions, fetch turns, save insights, fetch summaries.
- `api/ws.py`: WebSocket route upgrading clients into Daily transport (proxy to Pipecat runner when needed).
- `services/daily.py`: Wrapper around Daily REST API for room creation, token issuance, cleanup.
- `services/assemblyai.py`: Shared configuration and client for Universal Streaming (handles reconnection/backoff).
- `services/elevenlabs.py`: TTS streaming client with persona caching.
- `services/silero.py`: Local ONNX loader and inference helpers.
- `services/context.py`: Session context manager bridging PostgreSQL + Redis.
- `jobs/retention.py`: 30-day summary purge & anonymization of expired sessions.
- `security/jwt.py`: JWT issuance/verification using RSA keys.

## 4. Frontend Modules (`apps/mobile`, `apps/web`)

- `providers/PipecatProvider.tsx`: Wraps app with `PipecatClientProvider` configured for Daily transport.
- `hooks/useVoiceSession.ts`: Manages session lifecycle (auth, start session, persona switch, voice events).
- `components/VoiceMicButton.tsx`: Handles push-to-talk UI, permission prompts, waveform animation via `useRTVIClientEvent('audioLevel')`.
- `components/PersonaSelector.tsx`: Pulls personas from `/api/v1/personas` and updates session.
- `components/InsightCard.tsx`: Saves highlighted insights using `/api/v1/sessions/{id}/insights`.
- `screens/ConversationScreen.tsx`: Orchestrates voice-only and voice+visual modes, renders glowing avatar, transcript toggle.
- Shared TypeScript SDK generated from OpenAPI spec (via `openapi-typescript`) under `libs/ui-foundation/api`.

## 5. API Contracts (REST + WebSocket)

- REST endpoints defined in `/contracts/openapi.yaml` covering auth, session lifecycle, personas, insights, summaries.
- WebSocket endpoint `/ws/v1/sessions/{sessionId}/voice` upgrades to Pipecat runner; client uses tokens from session creation response.
- JWT bearer auth enforced across protected endpoints; tokens include `sub`, `provider` (GOOGLE), and `session` claims.

## 6. Data Storage

- PostgreSQL tables correspond to `data-model.md` entities: `user_profile`, `conversation_session`, `conversation_turn`, `session_summary`, `voice_persona`, `persona_preference`, `oauth_token`.
- Indexing: `(provider, provider_sub)` unique; `(session_id, sequence)` unique; TTL handled via scheduled job.
- Redis keys:
  - `session:{id}:context` (hash) – active persona, emotion cues, last turn pointer (TTL = session timeout).
  - `persona:phoneme:{persona_id}` (binary) – ElevenLabs cached phonemes (TTL 10 min).
  - `daily:room:{session_id}` (hash) – room URL + token + expiry (TTL ≤5 min).

## 7. Authentication & Security

- Google OAuth authorization code flow: React Native webview or native module -> backend callback -> Google token verification -> JWT issuance.
- JWT signed with RSA private key stored in secrets manager; public key embedded in clients for validation.
- GitGuardian (or equivalent) configured in CI to prevent API key leaks.
- All third-party tokens stored encrypted at rest; Daily tokens purged after session end.

## 8. Latency & Interruption Handling

- Latency monitoring via automated tests (k6 scripts) targeting ≤500 ms p95.
- Barge-in: Silero VAD triggers `UserSpeakingFrame`, Pipecat pauses ElevenLabs stream, AssemblyAI restarts transcript context.
- Reconnect flow: client auto-retries Daily connection for ≤5 s; backend re-issues token if expired mid-session.

## 9. Deployment & Operations

- Docker Compose orchestrates PostgreSQL, Redis, voice-api; mobile/web rely on Metro/Vite locally.
- CI pipeline runs `nx affected -t lint,test,build`, pytest, Detox, and k6 smoke.
- Environments:
  - **Local**: `.env` with sandbox API keys, Daily dev domain.
  - **Staging**: Managed Postgres/Redis, Daily test project, AssemblyAI/ElevenLabs staging keys.
  - **Production**: Autoscaled FastAPI containers behind HTTP/2 gateway, Managed Redis (with persistence) and Postgres HA.

## 10. Future Enhancements (Optional)

- Multi-language expansion (enable EN fallback after Vietnamese launch).
- Additional personas and emotion styles via ElevenLabs voice cloning.
- Custom analytics service for aggregated numerology insights (deferred until observability requirements return).

