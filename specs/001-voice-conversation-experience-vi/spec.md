# Feature Specification: Voice Conversation Experience (Vietnamese-First)

**Feature Branch**: `001-voice-conversation-experience-vi`  
**Created**: 2025-10-28  
**Status**: Draft  
**Input**: User description: "Voice Conversation Experience (Vietnamese-First)…"

## Clarifications

### Session 2025-10-28
- Q: Which authentication method will the experience use for user login? → A: Google OAuth only
- Q: How long should session summaries be retained before deletion? → A: 30 days

## User Scenarios & Testing *(mandatory)*

### User Story 1 – Voice Dialogue Initiation (Priority: P1)
The user taps “Nhấn để nói chuyện với Thầy”, speaks naturally in Vietnamese, and receives a calm, spoken reply that references their question.

**Why this priority**: This is the core value proposition—hands-free, Vietnamese-first spiritual guidance.

**Independent Test**: Use an end-to-end voice session script (happy path) verifying STT → numerology insight → TTS response in under 500 ms p95.

**Acceptance Scenarios**:
1. **Given** the user grants microphone access, **When** they ask “Thầy ơi, số 7 nói gì về con?”, **Then** the AI responds verbally within 500 ms p95, referencing số 7.
2. **Given** the user interrupts mid-response, **When** they ask a follow-up “Khoan đã, ý thầy là sao?”, **Then** the AI pauses and resumes with clarification referencing the interruption.

---

### User Story 2 – Voice Persona Selection (Priority: P2)
The user selects “Thầy Trí” or “Cô An” before or during the session and hears personality-aligned Vietnamese responses.

**Why this priority**: Voice persona choice deepens emotional resonance and cultural trust.

**Independent Test**: Switch persona during a simulated session and confirm prosody/lexicon changes without breaking streaming continuity.

**Acceptance Scenarios**:
1. **Given** the user selects “Thầy Trí”, **When** the AI responds, **Then** its speech rate is slow, tone masculine, and vocabulary uses “con”.
2. **Given** the user switches to “Cô An”, **When** the AI next responds, **Then** tone becomes feminine, soft pauses remain, and honorifics adjust.

---

### User Story 3 – Session Memory Continuity (Priority: P3)
Across a session, the AI remembers user name, birthdate, and prior concerns to deliver cohesive guidance.

**Why this priority**: Context retention differentiates a mentor-like experience from generic Q&A.

**Independent Test**: Conduct a three-turn scripted session verifying stored context is used in subsequent answers and logged for summary.

**Acceptance Scenarios**:
1. **Given** the user states “Con là Lan, sinh 12/03/1992”, **When** they later ask “Con số 5 ảnh hưởng ra sao?”, **Then** the AI references Lan and the birthday-derived numerology.
2. **Given** the user mentions feeling anxious, **When** the AI replies, **Then** it acknowledges the emotion and offers soothing language before delivering insight.

---

### User Story 4 – Voice + Visual Mode (Priority: P4)
In Voice + Visual mode, the UI displays synchronized waveform, glowing avatar, transcripts, and session summary cards.

**Why this priority**: Visual reinforcement supports accessibility and retention without compromising voice-first flow.

**Independent Test**: Trigger both voice-only and voice+visual modes in simulator, verifying animation sync within ±120 ms and transcript accuracy.

**Acceptance Scenarios**:
1. **Given** Voice + Visual mode is active, **When** the user speaks, **Then** a waveform animates matching amplitude and a transcript appears on demand.
2. **Given** the session ends, **When** the AI closes the conversation, **Then** summary cards show discussed numbers and “Tiếp tục vào ngày mai” button.

---

### Edge Cases
- Voice transport drops mid-stream and reconnects within 5 s — resume context without replaying prior response.
- AssemblyAI sends overlapping `end_of_turn` events — debounce to avoid duplicate replies.
- Silero VAD triggers on background noise (rain/traffic) — adjust thresholds and provide “Con nói lại giúp thầy nhé” prompt.
- ElevenLabs persona temporarily unavailable — fall back to default Vietnamese voice and notify the user gently.
- User provides contradictory birthdate info mid-session — clarify and reconcile before delivering new numerology insight.
- Network latency exceeds 500 ms p95 — log incident, slow speech rate to mask delay, and surface banner in UI.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST capture microphone audio in Vietnamese and stream to AssemblyAI Universal Streaming with turn detection enabled.
- **FR-002**: System MUST map STT outputs into numerology insights while respecting session context (name, birthdate, prior numbers).
- **FR-003**: System MUST deliver TTS responses via ElevenLabs v3 in selectable personas (“Thầy Trí”, “Cô An”) with adjustable speech speed.
- **FR-004**: Clients MUST allow users to interrupt, change topic, or switch persona without restarting the session.
- **FR-005**: System MUST render synchronized visual feedback (waveform, glowing avatar) in Voice + Visual mode and allow transcript toggling.
- **FR-006**: Session state MUST persist key facts (name, birthdate, discussed numbers, emotional cues) for the duration of the session and feed the summary.
- **FR-007**: API MUST expose REST endpoints for persona list, voice settings, and session summaries with versioned contracts.
- **FR-008**: Clients MUST resample audio to 16 kHz PCM before Silero VAD processing and apply noise suppression when available.
- **FR-009**: GitGuardian (or equivalent) MUST run pre-merge to ensure no AssemblyAI/ElevenLabs tokens are committed.
- **FR-010**: System MUST provide optional Vietnamese transcripts for accessibility when users enable text display.
- **FR-011**: System MUST authenticate users via Google OAuth and link authenticated profiles to session history.
- **FR-012**: System MUST store session summaries for 30 days before automatic deletion unless the user explicitly saves them longer.

### Key Entities *(include if feature involves data)*

- **SessionContext**: Stores `session_id`, `user_profile`, `birthdate`, `active_persona`, `recent_numbers`, `emotional_state`.
- **VoicePersona**: Defines persona id, ElevenLabs voice id, speech cadence profile, honorific preferences.
- **NumerologyInsight**: Captures number, description, cultural framing, recommended guidance actions.
- **ConversationTurn**: Holds timestamps, transcript text (source/assistant), audio URL, latency metrics, language.

### Voice Pipeline & Real-Time Constraints *(mandatory when audio is in scope)*

- **Latency Budget**: End-to-end (microphone capture to spoken response playback) MUST remain ≤500 ms p95; validate through automated latency tests.
- **Sample Rate Handling**: Capture at device native rate, downsample to 16 kHz PCM mono before Silero VAD; ensure consistent format for AssemblyAI streaming.
- **Barge-In Behavior**: VAD monitor MUST pause TTS playback within 150 ms of detecting user speech; resume pipeline after new intent is processed.
- **Caching Strategy**: Persona voice configs cached in Redis with 10 min TTL; phoneme tensors precomputed per persona to minimize startup delay; fallback voice id documented.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 95% of Vietnamese utterances produce correct numerology intents in usability tests (n≥30 users across regional accents).
- **SC-002**: Session latency ≤500 ms p95 measured over rolling 24 h window in production-like staging.
- **SC-003**: ≥90% of beta users report the AI “feels like speaking with a teacher” on post-session survey (Likert ≥4/5).
- **SC-004**: ≤1% session drop-offs due to audio transport failure after reconnection logic implemented.
- **SC-005**: Accessibility mode adoption ≥20% among users who enable subtitles or transcript features.

### Notes
- Constitution gates satisfied: Nx version guard, voice pipeline specs, FastAPI contract versioning plan, cross-platform UI plan, security updates.
- No outstanding clarifications.
