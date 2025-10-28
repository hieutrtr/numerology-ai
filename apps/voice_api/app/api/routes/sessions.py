"""Session lifecycle routes."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from ...config import CONFIG
from ...deps.auth import get_current_user
from ...deps.database import get_session
from ...deps.redis import get_redis
from ...models import UserProfile
from ...services.daily import DailyServiceError, provision_daily_session
from ...services.session_context import SessionContextService
from ...services.session_repository import SessionRepository, SessionRepositoryError
from ...schemas.sessions import SessionCreateRequest, SessionResponse

router = APIRouter(prefix="/api/v1/sessions", tags=["sessions"])


@router.post("", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
async def create_session(
    payload: SessionCreateRequest,
    db: AsyncSession = Depends(get_session),
    redis: Redis = Depends(get_redis),
    current_user: UserProfile | None = Depends(get_current_user),
) -> SessionResponse:
    repo = SessionRepository(db)
    context_service = SessionContextService(redis)

    try:
        persona = await repo.get_persona(payload.personaId)
    except SessionRepositoryError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    try:
        room_url, token, expires_at = await provision_daily_session()
    except DailyServiceError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    try:
        session = await repo.create_session(
            user=current_user,
            persona=persona,
            transport_room_url=room_url,
            transport_token=token,
            created_by_version=CONFIG.git_sha,
        )
    except SessionRepositoryError as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc

    await context_service.initialize(session.session_id, persona_id=persona.persona_id, emotion=session.emotion_signal)

    return SessionResponse(
        sessionId=session.session_id,
        status=session.status,
        persona={
            "personaId": persona.persona_id,
            "code": persona.code,
            "displayName": persona.vocal_style,
        },
        transport={
            "roomUrl": room_url,
            "token": token,
            "expiresAt": expires_at,
        },
        language=session.language,
        emotion=session.emotion_signal,
        createdAt=session.created_at,
    )
