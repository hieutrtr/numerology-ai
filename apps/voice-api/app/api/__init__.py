"""Root API router for the Numerologist voice service."""
from fastapi import APIRouter

api_router = APIRouter()

# Placeholder sub-routers; these will be wired in user story phases.
# Example:
# from .routes import sessions
# api_router.include_router(sessions.router, prefix="/api/v1/sessions", tags=["sessions"])

__all__ = ["api_router"]
