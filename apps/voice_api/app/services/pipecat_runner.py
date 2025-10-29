"""Service for managing Pipecat pipeline lifecycles per conversation session."""
from __future__ import annotations

import asyncio
import logging
from contextlib import suppress
from typing import Dict, Optional
from uuid import UUID

from fastapi import FastAPI

from ..pipecat.bot import AssemblyAIPipelineFactory

logger = logging.getLogger(__name__)

try:  # pragma: no cover - optional dependency guard
    from pipecat.pipeline.task import PipelineTask
except ImportError:  # pragma: no cover - shared with bot module optional import pattern
    PipelineTask = None  # type: ignore[assignment]


class PipecatRunnerService:
    """Coordinates pipeline task creation and execution for Daily voice sessions."""

    def __init__(self, factory: AssemblyAIPipelineFactory) -> None:
        if PipelineTask is None:
            raise RuntimeError("Pipecat pipeline components are unavailable")

        self._factory = factory
        self._tasks: Dict[UUID, asyncio.Task[None]] = {}
        self._lock = asyncio.Lock()

    @classmethod
    def from_app(cls, app: FastAPI) -> "PipecatRunnerService":
        factory = getattr(app.state, "pipecat_runner", None)
        if factory is None:
            raise RuntimeError("Pipecat runner factory is not configured on app.state")
        return cls(factory)

    async def start_session(self, session_id: UUID, *, room_url: str, token: str, bot_name: str = "Numerologist Bot") -> None:
        """Spin up a Pipecat pipeline for the provided session."""
        async with self._lock:
            if session_id in self._tasks:
                logger.debug("Pipeline already running for session %s", session_id)
                return

            task, _ = self._factory.build(room_url=room_url, token=token, bot_name=bot_name)

            async def _runner() -> None:
                try:
                    await self._factory.run(task)
                except asyncio.CancelledError:  # pragma: no cover - task lifecycle
                    raise
                except Exception as exc:  # pragma: no cover - runtime guard
                    logger.exception("Pipecat pipeline failed for session %s: %s", session_id, exc)
                finally:
                    async with self._lock:
                        self._tasks.pop(session_id, None)

            self._tasks[session_id] = asyncio.create_task(_runner(), name=f"pipecat-session-{session_id}")
            logger.info("Started Pipecat pipeline for session %s", session_id)

    async def stop_session(self, session_id: UUID) -> None:
        """Stop and clean up the pipeline associated with a session."""
        async with self._lock:
            task = self._tasks.pop(session_id, None)
        if task:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task
            logger.info("Stopped Pipecat pipeline for session %s", session_id)

    async def shutdown(self) -> None:
        """Cancel all running pipelines."""
        async with self._lock:
            tasks = list(self._tasks.values())
            self._tasks.clear()
        for task in tasks:
            task.cancel()
        for task in tasks:
            with suppress(asyncio.CancelledError):
                await task
        logger.info("Pipecat runner service shut down")

    def is_running(self, session_id: UUID) -> bool:
        """Return True if a pipeline task is active for the session."""
        return session_id in self._tasks


def get_pipecat_runner_service(app: FastAPI) -> Optional[PipecatRunnerService]:
    """Helper to create a runner service if the factory exists."""
    factory = getattr(app.state, "pipecat_runner", None)
    if factory is None:
        return None
    try:
        return PipecatRunnerService(factory)
    except RuntimeError:
        logger.warning("Unable to create PipecatRunnerService; dependencies missing")
        return None
