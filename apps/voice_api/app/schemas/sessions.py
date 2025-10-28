"""Pydantic schemas for session lifecycle endpoints."""
from __future__ import annotations

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field

from ..models import EmotionSignal, SessionLanguage, SessionStatus


class SessionCreateRequest(BaseModel):
    personaId: UUID = Field(alias="personaId")
    mode: str = Field(default="VOICE_ONLY", pattern=r"^(VOICE_ONLY|VOICE_VISUAL)$")


class TransportCredentials(BaseModel):
    roomUrl: str
    token: str
    expiresAt: datetime


class PersonaSummary(BaseModel):
    personaId: UUID
    code: str
    displayName: str


class SessionResponse(BaseModel):
    sessionId: UUID
    status: SessionStatus
    persona: PersonaSummary
    transport: TransportCredentials
    language: SessionLanguage
    emotion: EmotionSignal
    createdAt: datetime

    class Config:
        json_encoders = {
            SessionStatus: lambda v: v.value,
            SessionLanguage: lambda v: v.value,
            EmotionSignal: lambda v: v.value,
        }
        populate_by_name = True
