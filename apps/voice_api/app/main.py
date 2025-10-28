from __future__ import annotations

import logging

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

_pipecat_runner = create_pipecat_runner(app)


@app.get("/healthz", tags=["system"])
async def healthcheck() -> dict[str, str]:
    return {"status": "ok"}


@app.on_event("shutdown")
async def shutdown() -> None:  # pragma: no cover - runner cleanup
    if _pipecat_runner and hasattr(_pipecat_runner, "shutdown"):
        await _pipecat_runner.shutdown()
        logger.info("Pipecat runner shut down")
