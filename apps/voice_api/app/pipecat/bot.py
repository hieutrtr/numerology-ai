"""Pipecat runner configuration for Daily → AssemblyAI → ElevenLabs pipeline."""
from __future__ import annotations

import asyncio
import logging
import os
from contextlib import suppress
from typing import TYPE_CHECKING, Any, Optional

from ..services.assemblyai_stream import AssemblyAIConfig, AssemblyAIStream

logger = logging.getLogger(__name__)

try:  # pragma: no cover - optional dependency guard
    from pipecat.audio.utils import create_stream_resampler
    from pipecat.frames.frames import (
        AudioRawFrame,
        CancelFrame,
        EndFrame,
        ErrorFrame,
        Frame,
        StartFrame,
        TranscriptionFrame,
    )
    from pipecat.pipeline.pipeline import Pipeline
    from pipecat.pipeline.runner import PipelineRunner
    from pipecat.pipeline.task import PipelineParams, PipelineTask
    from pipecat.processors.frame_processor import FrameDirection, FrameProcessor
    from pipecat.transcriptions.language import Language
    from pipecat.transports.daily.transport import DailyParams, DailyTransport
    from pipecat.audio.vad.silero import SileroVADAnalyzer
except ImportError:  # pragma: no cover - library not installed during early scaffolding
    PipelineRunner = DailyTransport = DailyParams = SileroVADAnalyzer = None  # type: ignore[assignment]
    create_stream_resampler = Pipeline = PipelineTask = PipelineParams = FrameProcessor = None  # type: ignore[assignment]
    AudioRawFrame = CancelFrame = EndFrame = ErrorFrame = Frame = StartFrame = TranscriptionFrame = None  # type: ignore[assignment]
    FrameDirection = Language = None  # type: ignore[assignment]


if TYPE_CHECKING:  # pragma: no cover - typing helpers
    from pipecat.pipeline.runner import PipelineRunner as PipelineRunnerType
else:
    PipelineRunnerType = Any


class AssemblyAIStreamProcessor(FrameProcessor):  # pragma: no cover - integration glue
    """Pipeline processor that streams user audio to AssemblyAI and emits transcripts."""

    def __init__(
        self,
        *,
        api_key: str,
        config: AssemblyAIConfig | None = None,
        language: Language = Language.UNKNOWN,
        name: str | None = None,
    ) -> None:
        if FrameProcessor is None:
            raise RuntimeError("Pipecat is not available; cannot create AssemblyAIStreamProcessor")

        super().__init__(name=name or "AssemblyAIStreamProcessor")
        self._api_key = api_key
        self._config = config or AssemblyAIConfig()
        self._language = language
        self._target_sample_rate = self._config.sample_rate
        self._stream: AssemblyAIStream | None = None
        self._transcript_task: asyncio.Task | None = None
        self._start_lock = asyncio.Lock()
        self._resampler = create_stream_resampler() if create_stream_resampler else None
        self._active_user_id = "user"

    @property
    def target_sample_rate(self) -> int:
        """Sample rate expected by AssemblyAI."""
        return self._target_sample_rate

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)

        if direction == FrameDirection.UPSTREAM:
            await self.push_frame(frame, direction)
            return

        if isinstance(frame, StartFrame):
            await self._ensure_stream_started()
            await self.push_frame(frame, direction)
            return

        if isinstance(frame, (EndFrame, CancelFrame)):
            await self._shutdown_stream()
            await self.push_frame(frame, direction)
            return

        if isinstance(frame, AudioRawFrame):
            self._active_user_id = getattr(frame, "user_id", self._active_user_id)
            await self._send_audio_frame(frame)
            await self.push_frame(frame, direction)
            return

        await self.push_frame(frame, direction)

    async def cleanup(self):
        await self._shutdown_stream()
        await super().cleanup()

    async def _ensure_stream_started(self) -> None:
        if self._stream is not None:
            return

        async with self._start_lock:
            if self._stream is not None:
                return
            try:
                stream = AssemblyAIStream(api_key=self._api_key, config=self._config)
                await stream.start()
            except Exception as exc:  # pragma: no cover - third-party guard
                logger.exception("Failed to start AssemblyAI stream: %s", exc)
                await self.push_error(ErrorFrame(error=f"AssemblyAI start failed: {exc}", fatal=False))
                return

            self._stream = stream
            self._transcript_task = self.create_task(
                self._forward_transcripts(), name=f"{self.name}::transcripts"
            )

    async def _send_audio_frame(self, frame: AudioRawFrame) -> None:
        if not self._stream:
            await self._ensure_stream_started()
            if not self._stream:
                return

        audio = await self._prepare_audio(frame)
        if not audio:
            return

        try:
            await self._stream.send_audio(audio)
        except Exception as exc:  # pragma: no cover - third-party guard
            logger.exception("Failed sending audio to AssemblyAI: %s", exc)
            await self.push_error(ErrorFrame(error=f"AssemblyAI send failed: {exc}", fatal=False))

    async def _prepare_audio(self, frame: AudioRawFrame) -> bytes:
        audio = frame.audio
        num_channels = getattr(frame, "num_channels", 1) or 1

        if num_channels > 1:
            try:
                import numpy as np

                samples = np.frombuffer(audio, dtype=np.int16)
                if samples.size % num_channels:
                    samples = samples[: samples.size - (samples.size % num_channels)]
                samples = samples.reshape(-1, num_channels)
                mono = samples.mean(axis=1).astype(np.int16)
                audio = mono.tobytes()
            except Exception as exc:  # pragma: no cover - numpy guard
                logger.exception("Failed to downmix audio to mono: %s", exc)
                await self.push_error(ErrorFrame(error=f"Audio downmix failed: {exc}", fatal=False))
                return b""

        if self._resampler and frame.sample_rate and frame.sample_rate != self._target_sample_rate:
            try:
                audio = await self._resampler.resample(audio, frame.sample_rate, self._target_sample_rate)
            except Exception as exc:  # pragma: no cover - resampler guard
                logger.exception("Failed to resample audio: %s", exc)
                await self.push_error(ErrorFrame(error=f"Audio resample failed: {exc}", fatal=False))
                return b""

        return audio

    async def _forward_transcripts(self):
        if not self._stream:
            return

        try:
            async for text in self._stream.transcripts():
                transcript = text.strip()
                if not transcript:
                    continue
                frame = TranscriptionFrame(
                    text=transcript,
                    user_id=self._active_user_id,
                    timestamp=time_now_iso8601(),
                    language=self._language,
                    result={"provider": "assemblyai"},
                )
                await self.push_frame(frame)
        except asyncio.CancelledError:  # pragma: no cover - task lifecycle
            raise
        except Exception as exc:  # pragma: no cover - third-party guard
            logger.exception("AssemblyAI transcript loop failed: %s", exc)
            await self.push_error(ErrorFrame(error=f"AssemblyAI stream error: {exc}", fatal=False))

    async def _shutdown_stream(self) -> None:
        if self._transcript_task:
            self._transcript_task.cancel()
            with suppress(asyncio.CancelledError):
                await self._transcript_task
            self._transcript_task = None

        if self._stream:
            try:
                await self._stream.finish()
            except Exception as exc:  # pragma: no cover - third-party guard
                logger.warning("Failed to finish AssemblyAI stream cleanly: %s", exc)
            self._stream = None


# Pipeline management -----------------------------------------------------------------


class AssemblyAIPipelineFactory:
    """Factory for creating Daily → AssemblyAI pipelines on demand."""

    def __init__(
        self,
        *,
        api_key: str,
        assembly_config: AssemblyAIConfig | None = None,
        base_language: Language | None = None,
    ) -> None:
        if DailyTransport is None or PipelineRunner is None:
            raise RuntimeError("Pipecat dependencies not installed; cannot create pipeline factory")

        self._api_key = api_key
        self._assembly_config = assembly_config
        self._language = base_language or getattr(Language, "UNKNOWN", None)
        self._vad = SileroVADAnalyzer(sample_rate=16000, frame_length=512) if SileroVADAnalyzer else None
        self._runner: Optional[PipelineRunnerType] = PipelineRunner() if PipelineRunner else None
        self._active_tasks: set[PipelineTask] = set()
        self._shutdown_lock = asyncio.Lock()

    def build(self, *, room_url: str, token: str, bot_name: str = "Numerologist Bot") -> tuple[PipelineTask, AssemblyAIStreamProcessor]:
        if DailyTransport is None:
            raise RuntimeError("Daily transport unavailable")

        daily_params = DailyParams(
            audio_in_enabled=True,
            audio_out_enabled=True,
            vad_analyzer=self._vad,
        )
        transport = DailyTransport(room_url, token, bot_name, params=daily_params)
        task, stt = _build_pipeline_task(
            transport=transport,
            api_key=self._api_key,
            language=self._language or getattr(Language, "UNKNOWN", None),
            assembly_config=self._assembly_config,
        )
        return task, stt

    async def run(self, task: PipelineTask) -> None:
        if not self._runner:
            raise RuntimeError("Pipeline runner unavailable")
        self._active_tasks.add(task)
        try:
            await self._runner.run(task)
        finally:
            self._active_tasks.discard(task)

    async def shutdown(self) -> None:
        async with self._shutdown_lock:
            if not self._active_tasks:
                return
            await asyncio.gather(*(task.cancel() for task in list(self._active_tasks)))
            self._active_tasks.clear()


def _build_pipeline_task(
    *,
    transport: DailyTransport,
    api_key: str,
    language: Language | None = None,
    assembly_config: AssemblyAIConfig | None = None,
) -> tuple[PipelineTask, AssemblyAIStreamProcessor]:
    if PipelineTask is None or Pipeline is None:
        raise RuntimeError("Pipecat pipeline components are unavailable")

    stt_processor = AssemblyAIStreamProcessor(
        api_key=api_key,
        config=assembly_config,
        language=language or getattr(Language, "UNKNOWN", None),
    )
    processors = [transport.input(), stt_processor, transport.output()]
    pipeline = Pipeline(processors)
    params = PipelineParams(
        allow_interruptions=True,
        audio_in_sample_rate=stt_processor.target_sample_rate,
        audio_out_sample_rate=24000,
    )
    task = PipelineTask(pipeline, params=params)
    return task, stt_processor


def create_pipecat_runner(app: Any) -> AssemblyAIPipelineFactory | None:
    """Instantiate the Pipecat runner if dependencies are available."""
    if DailyTransport is None or PipelineRunner is None:
        logger.warning("Pipecat dependencies not installed; runner disabled")
        return None

    api_key = os.getenv("ASSEMBLYAI_API_KEY", "")
    if not api_key:
        logger.warning("ASSEMBLYAI_API_KEY is not configured; AssemblyAI STT pipeline will be inactive")
        return None

    language = getattr(Language, "VI", getattr(Language, "UNKNOWN", None)) if Language else None

    try:
        factory = AssemblyAIPipelineFactory(api_key=api_key, base_language=language)
    except RuntimeError as exc:
        logger.warning("Failed to initialize Pipecat pipeline factory: %s", exc)
        return None

    logger.info("AssemblyAI pipeline factory initialized")
    return factory
