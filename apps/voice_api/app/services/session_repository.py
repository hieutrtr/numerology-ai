"""Database operations for sessions and turns."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Iterable, Optional
from uuid import UUID

from sqlmodel import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import (
    ConversationSession,
    ConversationTurn,
    EmotionSignal,
    SessionLanguage,
    SessionStatus,
    SpeakerRole,
    UserProfile,
    VoicePersona,
)

RETENTION_DAYS = 30


class SessionRepositoryError(RuntimeError):
    pass


class SessionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_persona(self, persona_id: UUID) -> VoicePersona:
        result = await self.session.execute(select(VoicePersona).where(VoicePersona.persona_id == persona_id))
        persona = result.scalar_one_or_none()
        if persona is None:
            raise SessionRepositoryError("Persona not found")
        return persona

    async def create_session(
        self,
        *,
        user: Optional[UserProfile],
        persona: VoicePersona,
        transport_room_url: str,
        transport_token: str,
        created_by_version: str,
    ) -> ConversationSession:
        session = ConversationSession(
            user=user,
            active_persona=persona,
            transport_room_url=transport_room_url,
            transport_token=transport_token,
            created_by_version=created_by_version,
        )
        self.session.add(session)
        try:
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            raise SessionRepositoryError("Failed to create session") from exc
        await self.session.refresh(session)
        return session

    async def persist_turn(
        self,
        *,
        session_id: UUID,
        sequence: int,
        speaker: SpeakerRole,
        transcript: str,
        audio_url: str | None,
        latency_ms: int,
        barge_in_triggered: bool,
        stt_confidence: float | None,
        emotion: EmotionSignal | None,
    ) -> ConversationTurn:
        turn = ConversationTurn(
            session_id=session_id,
            sequence=sequence,
            speaker=speaker,
            transcript=transcript,
            audio_url=audio_url,
            latency_ms=latency_ms,
            barge_in_triggered=barge_in_triggered,
            stt_confidence=stt_confidence,
            emotion=emotion,
        )
        self.session.add(turn)
        await self.session.commit()
        await self.session.refresh(turn)
        return turn

    async def mark_session_status(self, session_id: UUID, status: SessionStatus) -> None:
        result = await self.session.execute(select(ConversationSession).where(ConversationSession.session_id == session_id))
        session = result.scalar_one_or_none()
        if session is None:
            raise SessionRepositoryError("Session not found")
        session.status = status
        session.updated_at = datetime.now(timezone.utc)
        if status != SessionStatus.ACTIVE:
            session.ended_at = datetime.now(timezone.utc)
        await self.session.commit()

    async def list_turns(self, session_id: UUID) -> Iterable[ConversationTurn]:
        result = await self.session.execute(
            select(ConversationTurn).where(ConversationTurn.session_id == session_id).order_by(ConversationTurn.sequence)
        )
        return result.scalars().all()

    async def prepare_retention(self, session_id: UUID) -> None:
        result = await self.session.execute(select(ConversationSession).where(ConversationSession.session_id == session_id))
        session = result.scalar_one_or_none()
        if session and session.summary:
            session.summary.retained_until = datetime.now(timezone.utc) + timedelta(days=RETENTION_DAYS)
            await self.session.commit()
