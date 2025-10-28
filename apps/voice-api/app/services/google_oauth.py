"""Google OAuth client wrapper for server-side code exchange."""
from __future__ import annotations

import os
from typing import Any, Dict

import httpx

_GOOGLE_TOKEN_ENDPOINT = "https://oauth2.googleapis.com/token"
_GOOGLE_USERINFO_ENDPOINT = "https://openidconnect.googleapis.com/v1/userinfo"

GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "")
GOOGLE_REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI", "")

def _require_env(value: str, name: str) -> str:
    if not value:
        raise RuntimeError(f"Missing required Google OAuth env var: {name}")
    return value


class GoogleOAuthError(RuntimeError):
    """Raised when Google OAuth flow fails."""


class GoogleOAuthClient:
    """Service used to exchange authorization codes and fetch user profile details."""

    def __init__(self) -> None:
        self.client_id = _require_env(GOOGLE_CLIENT_ID, "GOOGLE_CLIENT_ID")
        self.client_secret = _require_env(GOOGLE_CLIENT_SECRET, "GOOGLE_CLIENT_SECRET")
        self.redirect_uri = _require_env(GOOGLE_REDIRECT_URI, "GOOGLE_REDIRECT_URI")
        self._http = httpx.AsyncClient(timeout=10.0)

    async def exchange_code(self, code: str) -> Dict[str, Any]:
        payload = {
            "code": code,
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "redirect_uri": self.redirect_uri,
            "grant_type": "authorization_code",
        }
        response = await self._http.post(_GOOGLE_TOKEN_ENDPOINT, data=payload)
        if response.status_code != 200:
            raise GoogleOAuthError(f"Failed to exchange code: {response.text}")
        return response.json()

    async def refresh_token(self, refresh_token: str) -> Dict[str, Any]:
        payload = {
            "refresh_token": refresh_token,
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "grant_type": "refresh_token",
        }
        response = await self._http.post(_GOOGLE_TOKEN_ENDPOINT, data=payload)
        if response.status_code != 200:
            raise GoogleOAuthError(f"Failed to refresh token: {response.text}")
        return response.json()

    async def fetch_userinfo(self, access_token: str) -> Dict[str, Any]:
        headers = {"Authorization": f"Bearer {access_token}"}
        response = await self._http.get(_GOOGLE_USERINFO_ENDPOINT, headers=headers)
        if response.status_code != 200:
            raise GoogleOAuthError(f"Failed to fetch user info: {response.text}")
        return response.json()

    async def close(self) -> None:
        await self._http.aclose()


__all__ = ["GoogleOAuthClient", "GoogleOAuthError"]
