"""Root API router for the Numerologist voice service."""
from fastapi import APIRouter

from .routes import sessions

api_router = APIRouter()
api_router.include_router(sessions.router)

__all__ = ["api_router"]
