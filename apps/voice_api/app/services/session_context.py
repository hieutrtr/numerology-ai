"""Redis-backed session context manager."""
from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Dict
from uuid import UUID

from redis.asyncio import Redis

from ..models import EmotionSignal

SESSION_CONTEXT_TTL = 3600  # seconds


class SessionContextService:
    def __init__(self, redis: Redis) -> None:
        self.redis = redis

    async def initialize(self, session_id: UUID, *, persona_id: UUID, emotion: EmotionSignal) -> None:
        key = self._key(session_id)
        payload = {
            "persona_id": str(persona_id),
            "emotion": emotion.value,
            "updated_at": datetime.utcnow().isoformat(),
        }
        await self.redis.set(key, json.dumps(payload), ex=SESSION_CONTEXT_TTL)

    async def update_emotion(self, session_id: UUID, emotion: EmotionSignal) -> None:
        key = self._key(session_id)
        context = await self.get(session_id) or {}
        context["emotion"] = emotion.value
        context["updated_at"] = datetime.utcnow().isoformat()
        await self.redis.set(key, json.dumps(context), ex=SESSION_CONTEXT_TTL)

    async def get(self, session_id: UUID) -> Dict[str, Any] | None:
        key = self._key(session_id)
        raw = await self.redis.get(key)
        if not raw:
            return None
        return json.loads(raw)

    def _key(self, session_id: UUID) -> str:
        return f"session:{session_id}:context"
