"""AssemblyAI streaming helpers for Pipecat pipeline."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from typing import AsyncIterator, Optional

import assemblyai as aai
from assemblyai.streaming.v3 import (
    StreamingClientOptions,
    StreamingClient,
    StreamingError,
    StreamingEvents,
    StreamingParameters,
    TerminationReason,
)

logger = logging.getLogger(__name__)


aai.settings.http_timeout = 30.0


def configure_api_key(api_key: str) -> None:
    """Set the global AssemblyAI API key if provided."""
    if not api_key:
        raise RuntimeError("ASSEMBLYAI_API_KEY is not configured")
    aai.settings.api_key = api_key


@dataclass
class AssemblyAIConfig:
    sample_rate: int = 16_000
    formatted_finals: bool = True


class AssemblyAIStream:
    """Manages a streaming transcription session with AssemblyAI."""

    def __init__(self, api_key: str, config: Optional[AssemblyAIConfig] = None) -> None:
        configure_api_key(api_key)
        self._config = config or AssemblyAIConfig()
        self._client: Optional[StreamingClient] = None
        self._transcript_queue: "asyncio.Queue[str]" = asyncio.Queue()
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._connected = asyncio.Event()
        self._terminated = asyncio.Event()

    async def start(self) -> None:
        if self._client is not None:
            return

        self._loop = asyncio.get_running_loop()
        self._connected.clear()
        self._terminated.clear()

        options = StreamingClientOptions(api_key=aai.settings.api_key)
        self._client = StreamingClient(options)

        self._client.on(StreamingEvents.Begin, self._on_begin)  # type: ignore[arg-type]
        self._client.on(StreamingEvents.Turn, self._on_turn)  # type: ignore[arg-type]
        self._client.on(StreamingEvents.Error, self._on_error)  # type: ignore[arg-type]
        self._client.on(StreamingEvents.Termination, self._on_termination)  # type: ignore[arg-type]

        params = StreamingParameters(
            sample_rate=self._config.sample_rate,
            formatted_finals=self._config.formatted_finals,
        )
        await asyncio.to_thread(self._client.connect, params)
        await self._connected.wait()

    def _on_begin(self, event) -> None:  # pragma: no cover - callback
        logger.info("AssemblyAI session started: %s", getattr(event, "id", "unknown"))
        self._connected.set()

    def _on_turn(self, event) -> None:  # pragma: no cover - callback
        if not getattr(event, "transcript", None):
            return
        transcript_text = event.transcript.text
        if transcript_text:
            if self._loop:
                asyncio.run_coroutine_threadsafe(
                    self._transcript_queue.put(transcript_text), self._loop
                )

    def _on_error(self, error: StreamingError) -> None:  # pragma: no cover - callback
        logger.error("AssemblyAI streaming error: %s", error)
        self._terminated.set()

    def _on_termination(self, event) -> None:  # pragma: no cover - callback
        logger.info(
            "AssemblyAI session terminated at %ss (reason=%s)",
            getattr(event, "audio_duration_seconds", "?"),
            getattr(event, "reason", TerminationReason.UNKNOWN),
        )
        self._terminated.set()

    async def send_audio(self, pcm16: bytes) -> None:
        if not self._client:
            raise RuntimeError("AssemblyAIStream not started")
        await asyncio.to_thread(self._client.send_audio, pcm16)

    async def finish(self) -> None:
        if not self._client:
            return
        await asyncio.to_thread(self._client.terminate)
        await self._terminated.wait()
        await asyncio.to_thread(self._client.disconnect)
        self._client = None

    async def transcripts(self) -> AsyncIterator[str]:
        while True:
            if self._terminated.is_set() and self._transcript_queue.empty():
                break
            try:
                text = await asyncio.wait_for(self._transcript_queue.get(), timeout=1.0)
                yield text
            except asyncio.TimeoutError:
                if self._terminated.is_set():
                    break
