"""Pipecat runner configuration for Daily → AssemblyAI → ElevenLabs pipeline."""
from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)

try:  # pragma: no cover - optional dependency guard
    from pipecat.runner.fastapi import FastAPIWebsocketTransport, PipecatFastAPIRunner
    from pipecat.transports.daily.transport import DailyParams, DailyTransport
    from pipecat.vad.silero import SileroVADAnalyzer
except ImportError:  # pragma: no cover - library not installed during early scaffolding
    FastAPIWebsocketTransport = PipecatFastAPIRunner = DailyTransport = DailyParams = SileroVADAnalyzer = None  # type: ignore


def create_pipecat_runner(app: Any) -> PipecatFastAPIRunner | None:
    """Instantiate the Pipecat runner if dependencies are available."""
    if PipecatFastAPIRunner is None:
        logger.warning("Pipecat dependencies not installed; runner disabled")
        return None

    vad = SileroVADAnalyzer(sample_rate=16000, frame_length=512)
    daily_params = DailyParams(audio_in_enabled=True, audio_out_enabled=True, vad_analyzer=vad)

    def transport_factory(args: Any) -> DailyTransport:
        return DailyTransport(
            args.room_url,
            args.token,
            "Numerologist Bot",
            params=daily_params,
        )

    transport = FastAPIWebsocketTransport(app=app, transport_factory=transport_factory)
    runner = PipecatFastAPIRunner(transport)
    # TODO: Attach processors for STT, numerology intent, and TTS streams.
    return runner
