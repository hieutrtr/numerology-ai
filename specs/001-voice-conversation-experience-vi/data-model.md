# Data Model – Voice Conversation Experience (Vietnamese-First)

## Overview
The experience centers on real-time conversations between authenticated users and an AI numerology mentor. Core data lives in PostgreSQL (durable session summaries, persona preferences, retention policies) while high-churn voice metadata and cache entries reside in Redis.

## Entities

### UserProfile
- **Fields**
  - `user_id` (UUID, PK) – Unique identifier linked to Social OAuth provider subject.
  - `provider` (enum: GOOGLE) – Social login origin.
  - `provider_sub` (string) – External subject identifier; unique per provider.
  - `display_name` (string, nullable) – User-preferred name (e.g., “Lan”).
  - `birthdate` (date, nullable) – Optional numerology reference.
  - `created_at` / `updated_at` (timestamptz).
- **Constraints**
  - Unique index on (`provider`, `provider_sub`).
  - `birthdate` validated for calendar validity (no future date).
- **Relationships**
  - One-to-many with `ConversationSession`.

### ConversationSession
- **Fields**
  - `session_id` (UUID, PK).
  - `user_id` (FK → UserProfile.user_id, nullable for guest preview).
  - `status` (enum: ACTIVE, COMPLETED, CANCELLED, TIMEOUT).
  - `started_at` / `ended_at` (timestamptz).
  - `active_persona_id` (FK → VoicePersona.persona_id).
  - `transport_room_url` (string) – Daily room URL (rotation every session).
  - `transport_token` (string) – Short-lived token; encrypted at rest.
  - `last_active_turn_id` (UUID, nullable) – Tracks latest turn persisted.
  - `emotion_signal` (enum: NEUTRAL, CALM, ANXIOUS, EXCITED, SAD, CUSTOM?).
  - `language` (enum: VI, EN) – Session language (default VI).
  - `created_by_version` (string) – Git SHA/release for governance audits.
- **Constraints**
  - `session_id` pseudo-random (UUIDv4) to avoid enumeration.
  - Soft-delete after 30 days via retention policy.
- **Relationships**
  - One-to-many with `ConversationTurn`.
  - One-to-one optional with `SessionSummary`.

### ConversationTurn
- **Fields**
  - `turn_id` (UUID, PK).
  - `session_id` (FK → ConversationSession.session_id).
  - `sequence` (int) – Turn ordering; unique per session.
  - `speaker` (enum: USER, ASSISTANT, SYSTEM).
  - `transcript` (text) – Raw transcript string.
  - `audio_url` (string, nullable) – S3/presigned url to stored audio chunk.
  - `latency_ms` (int) – Round-trip latency for the turn.
  - `barge_in_triggered` (bool).
  - `stt_confidence` (numeric) – 0–1 aggregated AssemblyAI confidence.
  - `emotion` (enum matching emotion_signal, optional).
  - `created_at` (timestamptz).
- **Constraints**
  - Unique `(session_id, sequence)`.
  - `latency_ms` validated 0–5000 (bounded).
  - `audio_url` required for assistant turns if persisted audio is enabled.

### SessionSummary
- **Fields**
  - `session_id` (PK, FK → ConversationSession.session_id).
  - `primary_numbers` (jsonb) – Numbers discussed with metadata.
  - `themes` (text[]) – Key conversation themes.
  - `emotion_trend` (jsonb) – Aggregated emotion timeline.
  - `insight_markers` (jsonb) – Saved insights referencing turn sequences.
  - `retained_until` (timestamptz) – Auto-deletion timestamp (now + 30 days unless extended).
  - `generated_at` (timestamptz).
- **Constraints**
  - `retained_until` must be ≥ `generated_at`.
  - Auto-delete job ensures 30-day retention compliance.

### VoicePersona
- **Fields**
  - `persona_id` (UUID, PK).
  - `code` (enum: THAY_TRI, CO_AN).
  - `elevenlabs_voice_id` (string).
  - `speech_rate` (numeric) – Words per minute baseline.
  - `pitch` (numeric) – Pitch multiplier.
  - `vocal_style` (enum: WARM, MEDITATIVE, COMPASSIONATE).
  - `language` (enum: VI).
  - `created_at` / `updated_at`.
- **Constraints**
  - Unique constraint on `code`.

### PersonaPreference
- **Fields**
  - `user_id` (FK → UserProfile.user_id, PK part).
  - `persona_id` (FK → VoicePersona.persona_id, PK part).
  - `preferred` (bool default true).
  - `speech_speed_setting` (enum: SLOW, NORMAL, FAST).
  - `created_at`.
- **Constraints**
  - Only one preferred persona per user (enforced via partial unique index where `preferred = true`).

### OAuthToken (optional persistence for refresh workflow)
- **Fields**
  - `token_id` (UUID, PK).
  - `user_id` (FK).
  - `provider` (enum: GOOGLE).
  - `access_token` (encrypted text).
  - `refresh_token` (encrypted text, nullable).
  - `expires_at` (timestamptz).
- **Constraints**
  - Purge expired tokens daily.

### Redis Cache Structures
- `session:<session_id>:context` – Hash storing active persona, emotion cues, last turn pointer (TTL aligned with session lifetime).
- `persona:phoneme:<persona_id>` – Binary blob of ElevenLabs phoneme cache (TTL 10 minutes).
- `daily:room:<session_id>` – Token + expiry (TTL < 5 minutes).

## Relationships Diagram (textual)
- `UserProfile 1─* ConversationSession`
- `ConversationSession 1─* ConversationTurn`
- `ConversationSession 1─1 SessionSummary`
- `VoicePersona 1─* ConversationSession`
- `VoicePersona 1─* PersonaPreference`
- `UserProfile 1─* PersonaPreference`

## State Transitions
1. **Session lifecycle**
   - `ACTIVE` → `COMPLETED` when AI closes conversation or user exits gracefully.
   - `ACTIVE` → `TIMEOUT` after 90 s silence or transport disconnect.
   - `ACTIVE` → `CANCELLED` if user manually ends conversation early.
2. **Turn ingestion**
   - STT transcript persisted as USER turn → pipeline generates response → ASSISTANT turn appended with latency metrics → summary aggregator updates.
3. **Retention**
   - `SessionSummary.retained_until` set to `generated_at + 30 days`.
   - Nightly job deletes expired summaries and anonymizes associated turns (remove audio URL, scrub transcripts if flagged).

## Data Volume & Scale Assumptions
- Peak throughput: 500 simultaneous sessions, ~3 turns/min each ⇒ ~90 k turns/day.
- Average transcript length: 120 characters per turn.
- Audio storage: 15 seconds average assistant response (~240 KB per chunk when compressed to Opus).
- Redis memory: <200 MB for active session caches at peak.
