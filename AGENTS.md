# numerologist-v1 Development Guidelines

Auto-generated from all feature plans. Last updated: 2025-10-28

## Active Technologies

- Python 3.11 (FastAPI 0.115.x), TypeScript (React Native 0.79) — update if the feature diverges + Nx ≥21.6.1, `pipecat-ai` ≥0.0.91, AssemblyAI Universal Streaming, Silero VAD, ElevenLabs v3 (adjust if not in scope) (001-voice-conversation-experience-vi)

## Project Structure

```text
apps/
├── voice_api/        # FastAPI + Pipecat runner
├── mobile/           # React Native (iOS/Android)
└── web/              # React Native Web

libs/
├── voice-domain/
├── ui-foundation/
└── data-access/

tools/
└── scripts/
```

## Commands

- `pnpm nx run voice_api:serve` – start FastAPI service with Pipecat
- `pnpm nx run mobile:start` – launch Metro for React Native
- `pnpm nx run web:serve` – start React Native Web bundle
- `pnpm nx affected -t lint,test,build` – constitutional CI gate

## Code Style

Python 3.11 (FastAPI 0.115.x), TypeScript (React Native 0.79) — update if the feature diverges: Follow standard conventions

## Recent Changes

- 001-voice-conversation-experience-vi: Added Python 3.11 (FastAPI 0.115.x), TypeScript (React Native 0.79) — update if the feature diverges + Nx ≥21.6.1, `pipecat-ai` ≥0.0.91, AssemblyAI Universal Streaming, Silero VAD, ElevenLabs v3 (adjust if not in scope)

<!-- MANUAL ADDITIONS START -->
<!-- MANUAL ADDITIONS END -->
