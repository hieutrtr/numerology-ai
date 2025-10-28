from __future__ import annotations

from datetime import datetime, timezone
from typing import AsyncGenerator

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlmodel import SQLModel, select

from apps.voice_api.app.main import app as fastapi_app
from apps.voice_api.app.models import Provider, UserProfile, VoicePersona


class FakeRedis:
    def __init__(self) -> None:
        self.store: dict[str, bytes] = {}

    async def set(self, key: str, value: str, ex: int | None = None) -> None:
        self.store[key] = value.encode()

    async def get(self, key: str) -> bytes | None:
        return self.store.get(key)


@pytest.fixture
async def test_app() -> AsyncGenerator[tuple[FastAPI, async_sessionmaker[AsyncSession]], None]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
    sessionmaker = async_sessionmaker(engine, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)

    async with sessionmaker() as session:
        persona = VoicePersona(code="THAY_TRI", elevenlabs_voice_id="voice-tri", vocal_style="Thầy Trí")
        user = UserProfile(provider=Provider.GOOGLE, provider_sub="user-123", display_name="Lan")
        session.add_all([persona, user])
        await session.commit()

    async def override_get_session() -> AsyncGenerator[AsyncSession, None]:
        async with sessionmaker() as session:
            yield session

    fake_redis = FakeRedis()

    async def override_get_redis() -> AsyncGenerator[FakeRedis, None]:
        yield fake_redis

    from apps.voice_api.app.api.routes import sessions as sessions_route

    original_provision = sessions_route.provision_daily_session

    async def fake_provision_daily_session():
        return "https://daily.room/url", "token-123", datetime.now(timezone.utc)

    sessions_route.provision_daily_session = fake_provision_daily_session  # type: ignore

    fastapi_app.dependency_overrides[sessions_route.get_session] = override_get_session  # type: ignore
    fastapi_app.dependency_overrides[sessions_route.get_redis] = override_get_redis  # type: ignore

    try:
        yield fastapi_app, sessionmaker
    finally:
        fastapi_app.dependency_overrides.clear()
        sessions_route.provision_daily_session = original_provision  # type: ignore
        await engine.dispose()


@pytest.mark.asyncio
async def test_create_session(test_app: tuple[FastAPI, async_sessionmaker[AsyncSession]]) -> None:
    app, sessionmaker = test_app

    async with sessionmaker() as session:
        persona = (await session.execute(select(VoicePersona))).scalar_one()

    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/sessions",
            json={"personaId": str(persona.persona_id), "mode": "VOICE_ONLY"},
            headers={"X-User-Sub": "user-123"},
        )
    assert response.status_code == 201
    body = response.json()
    assert body["persona"]["personaId"] == str(persona.persona_id)
    assert body["transport"]["token"] == "token-123"
