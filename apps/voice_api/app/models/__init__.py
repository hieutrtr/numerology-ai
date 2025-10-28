"""SQLModel ORM models for the Numerologist voice platform."""
from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import Dict, List, Optional
from uuid import UUID, uuid4

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY
from sqlmodel import Column, Field, JSON, Relationship, SQLModel


class Provider(str, Enum):
    GOOGLE = "google"


class SessionStatus(str, Enum):
    ACTIVE = "ACTIVE"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    TIMEOUT = "TIMEOUT"


class EmotionSignal(str, Enum):
    NEUTRAL = "NEUTRAL"
    CALM = "CALM"
    ANXIOUS = "ANXIOUS"
    EXCITED = "EXCITED"
    SAD = "SAD"
    CUSTOM = "CUSTOM"


class SessionLanguage(str, Enum):
    VI = "VI"
    EN = "EN"


class SpeechSpeed(str, Enum):
    SLOW = "SLOW"
    NORMAL = "NORMAL"
    FAST = "FAST"


class SpeakerRole(str, Enum):
    USER = "USER"
    ASSISTANT = "ASSISTANT"
    SYSTEM = "SYSTEM"


class VoicePersona(SQLModel, table=True):
    __tablename__ = "voice_persona"

    persona_id: UUID = Field(default_factory=uuid4, primary_key=True)
    code: str = Field(max_length=32, unique=True)
    elevenlabs_voice_id: str = Field(max_length=128)
    speech_rate: float = Field(default=190.0)
    pitch: float = Field(default=1.0)
    vocal_style: str = Field(max_length=64)
    language: SessionLanguage = Field(default=SessionLanguage.VI)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    sessions: List["ConversationSession"] = Relationship(back_populates="active_persona")
    preferences: List["PersonaPreference"] = Relationship(back_populates="persona")


class UserProfile(SQLModel, table=True):
    __tablename__ = "user_profile"

    user_id: UUID = Field(default_factory=uuid4, primary_key=True)
    provider: Provider = Field(default=Provider.GOOGLE)
    provider_sub: str = Field(max_length=255)
    display_name: Optional[str] = Field(default=None, max_length=255)
    birthdate: Optional[date] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    sessions: List["ConversationSession"] = Relationship(back_populates="user")
    persona_preferences: List["PersonaPreference"] = Relationship(back_populates="user")
    tokens: List["OAuthToken"] = Relationship(back_populates="user")


class ConversationSession(SQLModel, table=True):
    __tablename__ = "conversation_session"

    session_id: UUID = Field(default_factory=uuid4, primary_key=True)
    user_id: Optional[UUID] = Field(default=None, foreign_key="user_profile.user_id")
    status: SessionStatus = Field(default=SessionStatus.ACTIVE)
    started_at: datetime = Field(default_factory=datetime.utcnow)
    ended_at: Optional[datetime] = None
    active_persona_id: UUID = Field(foreign_key="voice_persona.persona_id")
    transport_room_url: str = Field(max_length=512)
    transport_token: str = Field(max_length=512)
    last_active_turn_id: Optional[UUID] = None
    emotion_signal: EmotionSignal = Field(default=EmotionSignal.NEUTRAL)
    language: SessionLanguage = Field(default=SessionLanguage.VI)
    created_by_version: str = Field(max_length=64)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    user: Optional[UserProfile] = Relationship(back_populates="sessions")
    active_persona: VoicePersona = Relationship(back_populates="sessions")
    turns: List["ConversationTurn"] = Relationship(back_populates="session", sa_relationship_kwargs={"cascade": "all, delete-orphan"})
    summary: Optional["SessionSummary"] = Relationship(back_populates="session", sa_relationship_kwargs={"cascade": "all, delete-orphan"})


class ConversationTurn(SQLModel, table=True):
    __tablename__ = "conversation_turn"

    turn_id: UUID = Field(default_factory=uuid4, primary_key=True)
    session_id: UUID = Field(foreign_key="conversation_session.session_id")
    sequence: int = Field(index=True)
    speaker: SpeakerRole
    transcript: str
    audio_url: Optional[str] = Field(default=None, max_length=512)
    latency_ms: int
    barge_in_triggered: bool = Field(default=False)
    stt_confidence: Optional[float] = None
    emotion: Optional[EmotionSignal] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

    session: ConversationSession = Relationship(back_populates="turns")


class SessionSummary(SQLModel, table=True):
    __tablename__ = "session_summary"

    session_id: UUID = Field(foreign_key="conversation_session.session_id", primary_key=True)
    primary_numbers: Optional[Dict[str, str]] = Field(default=None, sa_column=Column(JSON))
    themes: Optional[List[str]] = Field(default=None, sa_column=Column(ARRAY(sa.Text())))
    emotion_trend: Optional[Dict[str, str]] = Field(default=None, sa_column=Column(JSON))
    insight_markers: Optional[Dict[str, str]] = Field(default=None, sa_column=Column(JSON))
    retained_until: datetime
    generated_at: datetime = Field(default_factory=datetime.utcnow)

    session: ConversationSession = Relationship(back_populates="summary")


class PersonaPreference(SQLModel, table=True):
    __tablename__ = "persona_preference"

    user_id: UUID = Field(foreign_key="user_profile.user_id", primary_key=True)
    persona_id: UUID = Field(foreign_key="voice_persona.persona_id", primary_key=True)
    preferred: bool = Field(default=True)
    speech_speed_setting: SpeechSpeed = Field(default=SpeechSpeed.NORMAL)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    user: UserProfile = Relationship(back_populates="persona_preferences")
    persona: VoicePersona = Relationship(back_populates="preferences")


class OAuthToken(SQLModel, table=True):
    __tablename__ = "oauth_token"

    token_id: UUID = Field(default_factory=uuid4, primary_key=True)
    user_id: UUID = Field(foreign_key="user_profile.user_id")
    provider: Provider = Field(default=Provider.GOOGLE)
    access_token: str
    refresh_token: Optional[str] = None
    expires_at: datetime
    created_at: datetime = Field(default_factory=datetime.utcnow)

    user: UserProfile = Relationship(back_populates="tokens")


__all__ = [
    "ConversationSession",
    "ConversationTurn",
    "EmotionSignal",
    "OAuthToken",
    "PersonaPreference",
    "SessionLanguage",
    "SessionStatus",
    "SessionSummary",
    "SpeakerRole",
    "SpeechSpeed",
    "UserProfile",
    "VoicePersona",
]
