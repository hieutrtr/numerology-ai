# Quickstart – Voice Conversation Experience (Vietnamese-First)

## Prerequisites
- Node.js 20.x, npm or pnpm
- Python 3.11 with Poetry or uv
- Docker & Docker Compose v2
- Nx CLI (`npm install -g nx`)
- Daily.co API key, AssemblyAI API key, ElevenLabs API key
- Redis 7.x (local Docker)
- OpenSSL (for JWT signing keys)

## 1. Bootstrap Environment
```bash
# Install JS dependencies
pnpm install

# Install Python dependencies
pnpm nx run voice_api:install  # runs poetry install

# Copy sample envs
cp apps/voice_api/.env.example apps/voice_api/.env
cp apps/mobile/.env.example apps/mobile/.env
```

Fill `.env` files with:
- `DAILY_API_KEY`, `ASSEMBLYAI_API_KEY`, `ELEVENLABS_API_KEY`
- `DATABASE_URL=postgresql://postgres:postgres@localhost:5432/numerologist`
- `REDIS_URL=redis://localhost:6379/0`
- `JWT_PRIVATE_KEY_PATH` pointing to generated key.

Generate signing keys:
```bash
mkdir -p secrets
openssl genrsa -out secrets/jwt_private.pem 4096
openssl rsa -in secrets/jwt_private.pem -pubout > secrets/jwt_public.pem
```

## 2. Launch Local Stack
```bash
docker compose -f docker-compose.dev.yml up -d postgres redis

# Run database migrations (after Alembic wiring)
# poetry run alembic upgrade head
```

## 3. Start Services
```bash
# FastAPI (backend + Pipecat runner)
pnpm nx run voice_api:serve

# Mobile (React Native)
pnpm nx run mobile:start    # Metro on port 8081

# Web (React Native Web)
pnpm nx run web:serve
```

Pipecat runner auto-starts with `pnpm nx run voice_api:serve`. Verify Daily transport handshake:
```bash
curl -H "Authorization: Bearer <token>" \
  https://api.numerologist.local/api/v1/sessions/<sessionId>
```

## 4. Smoke Test
1. Log in via Expo Go (mobile) using Google Social OAuth.
2. Start new session, pick persona “Thầy Trí”.
3. Speak “Thầy ơi, số 7 nói gì về con?”.
4. Confirm response arrives within 500 ms and waveform animates.
5. Save an insight to ensure summary persistence.

## 5. Linting & Tests
```bash
pnpm nx affected -t lint,test,build
pnpm nx run voice_api:test
detox test --configuration ios.sim.release
```

## 6. Teardown
```bash
docker compose -f docker-compose.dev.yml down
```

## Troubleshooting
- **Slow latency**: check AssemblyAI endpoint configuration for `enable_partial_results=false`.
- **Barge-in failure**: verify Silero VAD sample rate (16 kHz) matches audio capture.
- **OAuth errors**: confirm redirect URI matches provider console.
