"""Daily.co integration helpers for session provisioning."""
from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from typing import Any, Dict

import httpx

DAILY_BASE_URL = os.getenv("DAILY_API_BASE_URL", "https://api.daily.co/v1")
DAILY_API_KEY = os.getenv("DAILY_API_KEY", "")
DAILY_DOMAIN = os.getenv("DAILY_DOMAIN", "")
ROOM_TTL_SECONDS = int(os.getenv("DAILY_ROOM_TTL", "300"))
TOKEN_TTL_SECONDS = int(os.getenv("DAILY_TOKEN_TTL", "300"))


class DailyServiceError(RuntimeError):
    pass


class DailyService:
    def __init__(self, *, client: httpx.AsyncClient | None = None) -> None:
        if not DAILY_API_KEY:
            raise DailyServiceError("DAILY_API_KEY is required")
        if not DAILY_DOMAIN:
            raise DailyServiceError("DAILY_DOMAIN is required")
        self._client = client or httpx.AsyncClient(
            base_url=DAILY_BASE_URL,
            headers={"Authorization": f"Bearer {DAILY_API_KEY}", "Content-Type": "application/json"},
            timeout=10.0,
        )

    async def create_room(self) -> Dict[str, Any]:
        payload = {
            "properties": {
                "exp": int((datetime.now(timezone.utc) + timedelta(seconds=ROOM_TTL_SECONDS)).timestamp()),
                "nbf": int(datetime.now(timezone.utc).timestamp()) - 5,
                "audio": True,
                "video": False,
            }
        }
        response = await self._client.post("/rooms", json=payload)
        if response.status_code not in (200, 201):
            raise DailyServiceError(f"Failed to create Daily room: {response.text}")
        return response.json()

    async def create_token(self, room_name: str) -> Dict[str, Any]:
        payload = {
            "properties": {
                "room_name": room_name,
                "exp": int((datetime.now(timezone.utc) + timedelta(seconds=TOKEN_TTL_SECONDS)).timestamp()),
                "is_owner": False,
                "user_name": "Numerologist Member",
            }
        }
        response = await self._client.post("/meeting-tokens", json=payload)
        if response.status_code not in (200, 201):
            raise DailyServiceError(f"Failed to create Daily token: {response.text}")
        return response.json()

    async def close(self) -> None:
        await self._client.aclose()


async def provision_daily_session(service: DailyService | None = None) -> tuple[str, str, datetime]:
    svc = service or DailyService()
    room = await svc.create_room()
    token = await svc.create_token(room_name=room["name"])
    expires_at = datetime.fromtimestamp(token["properties"]["exp"], tz=timezone.utc)
    room_url = room.get("url") or f"https://{DAILY_DOMAIN}.daily.co/{room['name']}"
    return room_url, token["token"], expires_at
