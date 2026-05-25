from __future__ import annotations

import asyncio
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, cast

from livekit.agents import APIConnectionError, APIConnectOptions, tts, utils
from livekit.agents.types import DEFAULT_API_CONNECT_OPTIONS
from piper import PiperVoice, SynthesisConfig


class PiperTTSConfigurationError(ValueError):
    """Raised when Piper TTS cannot be configured."""


class PiperAudioChunk(Protocol):
    """Protocol for the Piper audio chunks used by the plugin."""

    sample_rate: int
    sample_width: int
    sample_channels: int
    audio_int16_bytes: bytes


class PiperVoiceProtocol(Protocol):
    """Protocol for the Piper voice object used by the provider."""

    def synthesize(self, text: str, syn_config: SynthesisConfig | None = None) -> Iterable[PiperAudioChunk]:
        """Synthesize text into Piper audio chunks."""


class AudioEmitterProtocol(Protocol):
    """Protocol for the LiveKit audio emitter methods used by Piper."""

    def initialize(
        self,
        *,
        request_id: str,
        sample_rate: int,
        num_channels: int,
        mime_type: str,
    ) -> None:
        """Initialize the output stream."""

    def push(self, data: bytes) -> None:
        """Push raw PCM bytes."""


@dataclass(frozen=True)
class PiperTTSOptions:
    """Runtime options for local Piper synthesis."""

    model_path: Path
    config_path: Path | None
    speaker_id: int | None
    length_scale: float
    volume: float
    sample_rate: int
    use_cuda: bool


VoiceLoader = Callable[[Path, Path | None, bool], PiperVoiceProtocol]


class PiperTTS(tts.TTS[object]):
    """LiveKit-compatible TTS provider backed by local Piper voices."""

    def __init__(
        self,
        *,
        model_path: Path,
        config_path: Path | None = None,
        speaker_id: int | None = None,
        length_scale: float = 1.0,
        volume: float = 1.0,
        sample_rate: int = 22050,
        use_cuda: bool = False,
        voice_loader: VoiceLoader | None = None,
    ) -> None:
        options = PiperTTSOptions(
            model_path=model_path.expanduser(),
            config_path=config_path.expanduser() if config_path is not None else None,
            speaker_id=speaker_id,
            length_scale=length_scale,
            volume=volume,
            sample_rate=sample_rate,
            use_cuda=use_cuda,
        )
        self._validate_options(options)

        super().__init__(
            capabilities=tts.TTSCapabilities(streaming=False),
            sample_rate=options.sample_rate,
            num_channels=1,
        )

        self._opts = options
        loader = voice_loader or self._load_voice
        try:
            self._voice: PiperVoiceProtocol = loader(options.model_path, options.config_path, options.use_cuda)
        except Exception as exc:
            raise PiperTTSConfigurationError(f"Failed to load Piper voice from {options.model_path}: {exc}") from exc

    @property
    def model(self) -> str:
        """Return the configured Piper model filename for LiveKit metrics."""
        return self._opts.model_path.name

    @property
    def provider(self) -> str:
        """Return the provider name for LiveKit metrics."""
        return "Piper"

    def synthesize(
        self,
        text: str,
        *,
        conn_options: APIConnectOptions = DEFAULT_API_CONNECT_OPTIONS,
    ) -> ChunkedStream:
        """Create a LiveKit chunked synthesis stream for text."""
        return ChunkedStream(tts=self, input_text=text, conn_options=conn_options)

    @staticmethod
    def _load_voice(model_path: Path, config_path: Path | None, use_cuda: bool) -> PiperVoiceProtocol:
        return cast(PiperVoiceProtocol, PiperVoice.load(model_path, config_path=config_path, use_cuda=use_cuda))

    @staticmethod
    def _validate_options(options: PiperTTSOptions) -> None:
        if not options.model_path.is_file():
            raise PiperTTSConfigurationError(f"Piper model file does not exist: {options.model_path}")

        if options.config_path is not None and not options.config_path.is_file():
            raise PiperTTSConfigurationError(f"Piper config file does not exist: {options.config_path}")

        if options.sample_rate <= 0:
            raise PiperTTSConfigurationError("Piper sample rate must be greater than 0")

        if options.length_scale <= 0:
            raise PiperTTSConfigurationError("Piper length scale must be greater than 0")

        if options.volume <= 0:
            raise PiperTTSConfigurationError("Piper volume must be greater than 0")

    def _synthesis_config(self) -> SynthesisConfig:
        return SynthesisConfig(
            speaker_id=self._opts.speaker_id,
            length_scale=self._opts.length_scale,
            volume=self._opts.volume,
        )

    def synthesize_chunks(self, text: str) -> list[PiperAudioChunk]:
        """Synchronously synthesize Piper chunks for text."""
        chunks: Iterable[PiperAudioChunk] = self._voice.synthesize(text, syn_config=self._synthesis_config())
        return list(chunks)

    async def synthesize_to_emitter(self, text: str, output_emitter: AudioEmitterProtocol) -> None:
        """Synthesize text and push resulting PCM chunks to a LiveKit audio emitter."""
        if not text.strip():
            return

        try:
            chunks = await asyncio.to_thread(self.synthesize_chunks, text)
        except Exception as exc:
            raise APIConnectionError(f"piper tts: error generating speech: {exc}") from exc

        request_id = utils.shortuuid()
        initialized = False

        for chunk in chunks:
            validate_piper_chunk(chunk, self.sample_rate)
            if not initialized:
                output_emitter.initialize(
                    request_id=request_id,
                    sample_rate=chunk.sample_rate,
                    num_channels=chunk.sample_channels,
                    mime_type="audio/pcm",
                )
                initialized = True

            output_emitter.push(chunk.audio_int16_bytes)


class ChunkedStream(tts.ChunkedStream):
    """LiveKit chunked synthesis stream for Piper audio."""

    def __init__(self, *, tts: PiperTTS, input_text: str, conn_options: APIConnectOptions) -> None:
        super().__init__(tts=tts, input_text=input_text, conn_options=conn_options)
        self._tts: PiperTTS = tts

    async def _run(self, output_emitter: tts.AudioEmitter) -> None:
        await self._tts.synthesize_to_emitter(self._input_text, output_emitter)


def validate_piper_chunk(chunk: PiperAudioChunk, expected_sample_rate: int) -> None:
    """Validate Piper output before passing it to LiveKit."""
    if chunk.sample_rate != expected_sample_rate:
        raise APIConnectionError(
            f"piper tts: expected {expected_sample_rate} Hz audio, got {chunk.sample_rate} Hz",
            retryable=False,
        )

    if chunk.sample_channels != 1:
        raise APIConnectionError(
            f"piper tts: expected mono audio, got {chunk.sample_channels} channels",
            retryable=False,
        )

    if chunk.sample_width != 2:
        raise APIConnectionError(
            f"piper tts: expected 16-bit PCM audio, got sample width {chunk.sample_width}",
            retryable=False,
        )
