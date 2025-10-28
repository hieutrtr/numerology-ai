# API ↔ Data Model Mapping – Voice Conversation Experience

This note documents how each REST/WebSocket contract defined in `contracts/openapi.yaml` interacts with the persistent entities in `apps/voice-api/app/models/__init__.py` and the supporting caches (Redis). Use it as the source of truth when implementing routes, repositories, and tests.

## Auth

| Endpoint | Tables / Stores | Notes |
|----------|-----------------|-------|
| `GET /api/v1/auth/providers` | _None_ (static list) | Returns the single supported provider (`google`). |
| `POST /api/v1/auth/oauth/callback` | `user_profile`, `oauth_token`, `persona_preference` | 1) Exchange code via `GoogleOAuthClient`; 2) upsert `UserProfile` (match on provider + provider_sub); 3) persist `OAuthToken` (encrypt tokens); 4) ensure a default `PersonaPreference` row (SLOW/NORMAL based on persona) exists for the user. |

## Personas

| Endpoint | Tables / Stores | Notes |
|----------|-----------------|-------|
| `GET /api/v1/personas` | `voice_persona`, `persona_preference` | Fetch personas; hydrate with user preference flags from `persona_preference`. |
| `PATCH /api/v1/sessions/{id}` (persona change) | `conversation_session`, `persona_preference`, `voice_persona`, Redis cache (`session:{id}:context`) | Validate persona exists, update `conversation_session.active_persona_id`, persist preference for the user, refresh Redis session context so Pipecat can switch ElevenLabs voice immediately. |

## Sessions

| Endpoint | Tables / Stores | Notes |
|----------|-----------------|-------|
| `POST /api/v1/sessions` | `conversation_session`, Redis (`daily:room:{session_id}`), Redis (`session:{session_id}:context`) | Create new session row using chosen persona and `created_by_version`; store Daily room URL/token in Redis (TTL ≤ 5 min); cache session context (persona, emotion baseline) for Pipecat runner. |
| `GET /api/v1/sessions/{id}` | `conversation_session`, `voice_persona`, Redis (`session:{id}:context`) | Return normalized session state and cached context (e.g., latest emotion). |
| `GET /api/v1/sessions/{id}/turns` | `conversation_turn` | Paginate or stream turns sorted by `sequence`. |
| `POST /api/v1/sessions/{id}/insights` | `session_summary` | Append insight marker to the `insight_markers` JSON structure associated with the session summary. |
| `GET /api/v1/sessions/{id}/summary` | `session_summary` | Returns persisted summary; enforce 30-day retention window. |

## Conversation Turns

- **Write path**: Pipecat pipeline persists `ConversationTurn` entries (USER and ASSISTANT) during each exchange. On barge-in, `barge_in_triggered` becomes `True`. Latency budgets logged as `latency_ms`; optional `stt_confidence` is sourced from AssemblyAI payloads.
- **Read path**: `GET /turns` endpoint and summary generator rely on the same table.

## Session Summaries & Retention

- Summaries live in `session_summary`. Generation occurs when a conversation ends (`status` transitions to COMPLETED/CANCELLED/TIMEOUT).  
- `retained_until` = `generated_at + 30 days`; nightly jobs delete expired summaries and cascade to dependent insight markers.

## OAuth Tokens

- Stored in `oauth_token` keyed by user; expires_at enforced on refresh.  
- Only Google provider is valid.  
- Sensitive fields must be encrypted at rest (handled in service/repository layer).

## Redis Caches

| Key Pattern | Purpose |
|-------------|---------|
| `daily:room:{session_id}` | Stores Daily room URL/token/state for 5 minutes. |
| `session:{session_id}:context` | Active persona, emotion hints, last turn sequence — consumed by Pipecat runner. |
| `persona:phoneme:{persona_id}` | Cached ElevenLabs phoneme tensors (10-minute TTL). |

## Observability Endpoint

- `POST /api/v1/observability/metrics` stores client-sent metrics to Prometheus/OTEL (no direct DB writes). Use session/user metadata to enrich logs but avoid PII.

## WebSocket `/ws/v1/sessions/{id}/voice`

- Upgrades to Pipecat runner; does not persist data directly. All state changes go through the repositories above.
*** End Patch
