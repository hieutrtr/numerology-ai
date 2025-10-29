from __future__ import annotations

import logging
from typing import Any, Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api import api_router
from .pipecat.bot import create_pipecat_runner

logger = logging.getLogger(__name__)

app = FastAPI(title="Numerologist Voice API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)

def _bind_pipecat_runner(application: FastAPI) -> Optional[Any]:
    """Attach the Pipecat pipeline factory to application state for downstream access."""
    runner = create_pipecat_runner(application)
    setattr(application.state, "pipecat_runner", runner)
    if runner:
        logger.info("Pipecat pipeline factory attached to application state")
    else:
        logger.warning("Pipecat pipeline factory unavailable; voice pipeline disabled")
    return runner


_pipecat_runner = _bind_pipecat_runner(app)


@app.get("/healthz", tags=["system"])
async def healthcheck() -> dict[str, str]:
    return {"status": "ok"}


@app.on_event("shutdown")
async def shutdown() -> None:  # pragma: no cover - runner cleanup
    runner = getattr(app.state, "pipecat_runner", _pipecat_runner)
    if runner and hasattr(runner, "shutdown"):
        await runner.shutdown()
        logger.info("Pipecat runner shut down")
