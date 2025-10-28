"""Auth dependencies (placeholder until JWT layer implemented)."""
from __future__ import annotations

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from ..models import Provider, UserProfile
from .database import get_session


async def get_current_user(
    session: AsyncSession = Depends(get_session),
    x_user_sub: str | None = Header(default=None, alias="X-User-Sub"),
) -> UserProfile | None:
    """Resolve the current user from a temporary header.

    This is a placeholder until JWT verification is implemented.
    """
    if not x_user_sub:
        return None
    result = await session.execute(
        select(UserProfile).where(UserProfile.provider == Provider.GOOGLE, UserProfile.provider_sub == x_user_sub)
    )
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unknown user")
    return user
