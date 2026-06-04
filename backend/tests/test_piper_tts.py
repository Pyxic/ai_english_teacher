"""Tests for the local Piper TTS provider."""

# ruff: noqa: D101, D102, D103

from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

import pytest
from _pytest.monkeypatch import MonkeyPatch
from livekit.agents import APIConnectionError
from pydantic import ValidationError

from config.settings import RealtimeLLMProvider, RealtimeVoicePipelineMode, Settings, TTSProvider
from src.lessons.realtime_agents import session_factory
from src.lessons.realtime_agents.piper_tts import (
    PiperTTS,
    PiperTTSConfigurationError,
    validate_piper_chunk,
)


@dataclass
class FakeChunk:
    sample_rate: int = 16000
    sample_width: int = 2
    sample_channels: int = 1
    audio_int16_bytes: bytes = b"\x01\x00\x02\x00"


class FakeVoice:
    def __init__(self, chunks: list[FakeChunk] | None = None, exc: Exception | None = None) -> None:
        self.chunks = chunks or [FakeChunk()]
        self.exc = exc
        self.last_text: str | None = None
        self.last_syn_config: object | None = None

    def synthesize(self, text: str, syn_config: object | None = None) -> list[FakeChunk]:
        self.last_text = text
        self.last_syn_config = syn_config
        if self.exc is not None:
            raise self.exc
        return self.chunks


class FakeEmitter:
    def __init__(self) -> None:
        self.initialized: dict[str, object] | None = None
        self.pushed: list[bytes] = []

    def initialize(self, **kwargs: object) -> None:
        self.initialized = kwargs

    def push(self, data: bytes) -> None:
        self.pushed.append(data)


def make_settings(**overrides: object) -> Settings:
    values: dict[str, object] = {
        "jwt_secret": "test-secret",
        "livekit_url": "ws://livekit.test",
        "livekit_api_key": "livekit-key",
        "livekit_api_secret": "livekit-secret",
        "_env_file": None,
    }
    values.update(overrides)
    return Settings(**values)  # type: ignore[arg-type]


def test_tts_provider_defaults_to_cloud() -> None:
    settings = make_settings()

    assert settings.tts_provider == TTSProvider.CLOUD


def test_tts_provider_rejects_unknown_value() -> None:
    with pytest.raises(ValidationError):
        make_settings(tts_provider="unknown")


def test_realtime_voice_pipeline_mode_rejects_unknown_value() -> None:
    with pytest.raises(ValidationError):
        make_settings(realtime_voice_pipeline_mode="realtime")


def test_piper_settings_require_model_path() -> None:
    settings = make_settings(tts_provider=TTSProvider.PIPER)

    with pytest.raises(ValueError, match="PIPER_MODEL_PATH"):
        settings.validate_piper_tts_config()


def test_piper_settings_reject_invalid_model_path(tmp_path: Path) -> None:
    settings = make_settings(
        tts_provider=TTSProvider.PIPER,
        piper_model_path=tmp_path / "missing.onnx",
    )

    with pytest.raises(ValueError, match="Piper model file does not exist"):
        settings.validate_piper_tts_config()


def test_piper_tts_loads_voice_once(tmp_path: Path) -> None:
    model_path = tmp_path / "voice.onnx"
    config_path = tmp_path / "voice.onnx.json"
    model_path.touch()
    config_path.touch()
    calls = []

    def fake_loader(model: Path, config: Path | None, use_cuda: bool) -> FakeVoice:
        calls.append((model, config, use_cuda))
        return FakeVoice()

    provider = PiperTTS(
        model_path=model_path,
        config_path=config_path,
        sample_rate=16000,
        use_cuda=True,
        voice_loader=fake_loader,
    )

    assert provider.provider == "Piper"
    assert provider.model == "voice.onnx"
    assert calls == [(model_path, config_path, True)]


def test_piper_tts_load_failure_mentions_model_path(tmp_path: Path) -> None:
    model_path = tmp_path / "voice.onnx"
    model_path.touch()

    def fake_loader(model: Path, config: Path | None, use_cuda: bool) -> FakeVoice:
        raise RuntimeError("bad voice")

    with pytest.raises(PiperTTSConfigurationError, match=str(model_path)):
        PiperTTS(model_path=model_path, sample_rate=16000, voice_loader=fake_loader)


@pytest.mark.asyncio
async def test_piper_tts_pushes_pcm_to_emitter(tmp_path: Path) -> None:
    model_path = tmp_path / "voice.onnx"
    model_path.touch()
    voice = FakeVoice(chunks=[FakeChunk(audio_int16_bytes=b"abcd")])
    provider = PiperTTS(
        model_path=model_path,
        speaker_id=3,
        length_scale=1.2,
        volume=0.8,
        sample_rate=16000,
        voice_loader=lambda model, config, use_cuda: voice,
    )
    emitter = FakeEmitter()

    await provider.synthesize_to_emitter("hello", emitter)

    assert emitter.initialized is not None
    assert emitter.initialized["sample_rate"] == 16000
    assert emitter.initialized["num_channels"] == 1
    assert emitter.initialized["mime_type"] == "audio/pcm"
    assert emitter.pushed == [b"abcd"]
    assert voice.last_text == "hello"
    syn_config = voice.last_syn_config
    assert syn_config is not None
    typed_syn_config = cast(Any, syn_config)
    assert typed_syn_config.speaker_id == 3
    assert typed_syn_config.length_scale == 1.2
    assert typed_syn_config.volume == 0.8


@pytest.mark.asyncio
async def test_piper_tts_empty_text_pushes_no_audio(tmp_path: Path) -> None:
    model_path = tmp_path / "voice.onnx"
    model_path.touch()
    voice = FakeVoice()
    provider = PiperTTS(
        model_path=model_path,
        sample_rate=16000,
        voice_loader=lambda model, config, use_cuda: voice,
    )
    emitter = FakeEmitter()

    await provider.synthesize_to_emitter("   ", emitter)

    assert emitter.initialized is None
    assert emitter.pushed == []
    assert voice.last_text is None


@pytest.mark.asyncio
async def test_piper_tts_synthesis_failure_surfaces_livekit_error(tmp_path: Path) -> None:
    model_path = tmp_path / "voice.onnx"
    model_path.touch()
    provider = PiperTTS(
        model_path=model_path,
        sample_rate=16000,
        voice_loader=lambda model, config, use_cuda: FakeVoice(exc=RuntimeError("boom")),
    )

    with pytest.raises(APIConnectionError, match="piper tts"):
        await provider.synthesize_to_emitter("hello", FakeEmitter())


def test_piper_chunk_validation_rejects_inconsistent_format() -> None:
    with pytest.raises(APIConnectionError, match="expected 16000 Hz"):
        validate_piper_chunk(FakeChunk(sample_rate=22050), expected_sample_rate=16000)

    with pytest.raises(APIConnectionError, match="expected mono"):
        validate_piper_chunk(FakeChunk(sample_channels=2), expected_sample_rate=16000)

    with pytest.raises(APIConnectionError, match="expected 16-bit PCM"):
        validate_piper_chunk(FakeChunk(sample_width=4), expected_sample_rate=16000)


def test_build_tts_provider_uses_cloud_by_default(monkeypatch: MonkeyPatch) -> None:
    calls = []

    class FakeCloudTTS:
        def __init__(self, **kwargs: object) -> None:
            calls.append(kwargs)

    monkeypatch.setattr(session_factory.inference, "TTS", FakeCloudTTS)

    provider = session_factory.build_tts_provider(
        make_settings(
            xai_api_key="xai-key",
            realtime_tts_cloud_model="xai/test-tts",
            realtime_tts_voice="test-voice",
            realtime_language="uk",
        )
    )

    assert isinstance(provider, FakeCloudTTS)
    assert calls[0]["model"] == "xai/test-tts"
    assert calls[0]["voice"] == "test-voice"
    assert calls[0]["language"] == "uk"
    assert calls[0]["api_key"] == "xai-key"


def test_build_tts_provider_uses_piper_when_selected(monkeypatch: MonkeyPatch, tmp_path: Path) -> None:
    model_path = tmp_path / "voice.onnx"
    model_path.touch()
    calls = []

    class FakePiperTTS:
        def __init__(self, **kwargs: object) -> None:
            calls.append(kwargs)

    monkeypatch.setattr(session_factory, "PiperTTS", FakePiperTTS)
    settings = make_settings(
        tts_provider=TTSProvider.PIPER,
        piper_model_path=model_path,
        piper_sample_rate=16000,
        xai_api_key=None,
    )

    provider = session_factory.build_tts_provider(settings)

    assert isinstance(provider, FakePiperTTS)
    assert calls[0]["model_path"] == model_path
    assert calls[0]["sample_rate"] == 16000


def test_build_agent_session_uses_configured_tts(monkeypatch: MonkeyPatch) -> None:
    created: dict[str, Any] = {}
    fake_tts = object()

    class FakeAgentSession:
        def __init__(self, **kwargs: object) -> None:
            created.update(kwargs)

    monkeypatch.setattr(session_factory, "AgentSession", FakeAgentSession)
    monkeypatch.setattr(session_factory.groq, "STT", lambda **kwargs: ("stt", kwargs))
    monkeypatch.setattr(session_factory.google, "LLM", lambda **kwargs: ("llm", kwargs))
    monkeypatch.setattr(session_factory, "MultilingualModel", lambda: "turn-detector")
    monkeypatch.setattr(session_factory, "build_tts_provider", lambda app_settings: fake_tts)

    session = session_factory.build_agent_session(
        vad=cast(Any, "vad"),
        app_settings=make_settings(
            realtime_voice_pipeline_mode=RealtimeVoicePipelineMode.CASCADE,
            realtime_stt_model="whisper-test",
            realtime_llm_model="gemini-test",
            realtime_language="uk",
            gemini_api_key="gemini-key",
            groq_api_key="groq-key",
        ),
    )

    assert isinstance(session, FakeAgentSession)
    assert created["stt"] == (
        "stt",
        {
            "model": "whisper-test",
            "language": "uk",
            "api_key": "groq-key",
        },
    )
    assert created["llm"] == (
        "llm",
        {
            "model": "gemini-test",
            "api_key": "gemini-key",
        },
    )
    assert created["tts"] is fake_tts
    assert created["vad"] == "vad"
    assert created["turn_detection"] == "turn-detector"
    conn_options = cast(Any, created["conn_options"])
    assert conn_options.llm_conn_options.timeout == 10.0
    assert conn_options.llm_conn_options.max_retry == 2
    assert conn_options.llm_conn_options.retry_interval == 2.0


def test_build_realtime_llm_provider_supports_optional_same_provider_fallback(monkeypatch: MonkeyPatch) -> None:
    llm_calls: list[dict[str, object]] = []
    adapter_calls: list[dict[str, Any]] = []

    monkeypatch.setattr(
        session_factory.openai.responses,
        "LLM",
        lambda **kwargs: ("openai-llm", kwargs),
    )

    class FakeFallbackAdapter:
        def __init__(self, llms: list[object], **kwargs: object) -> None:
            adapter_calls.append({"llms": llms, **kwargs})

    monkeypatch.setattr(session_factory.llm, "FallbackAdapter", FakeFallbackAdapter)

    provider = session_factory.build_realtime_llm_provider(
        make_settings(
            realtime_llm_provider=RealtimeLLMProvider.OPENAI,
            realtime_llm_model="gpt-5.5",
            realtime_llm_fallback_provider=RealtimeLLMProvider.OPENAI,
            realtime_llm_fallback_model="gpt-4o",
            realtime_llm_timeout=7.0,
            realtime_llm_max_retries=1,
            realtime_llm_retry_interval=0.25,
            openai_api_key="openai-key",
        )
    )

    llm_calls.extend(item[1] for item in cast(list[tuple[str, dict[str, object]]], adapter_calls[0]["llms"]))

    assert isinstance(provider, FakeFallbackAdapter)
    assert llm_calls == [
        {"model": "gpt-5.5", "api_key": "openai-key"},
        {"model": "gpt-4o", "api_key": "openai-key"},
    ]
    assert adapter_calls[0]["attempt_timeout"] == 7.0
    assert adapter_calls[0]["max_retry_per_llm"] == 1
    assert adapter_calls[0]["retry_interval"] == 0.25


def test_build_realtime_llm_provider_requires_complete_fallback_config() -> None:
    with pytest.raises(ValueError, match="fallback provider and fallback model"):
        session_factory.build_realtime_llm_provider(
            make_settings(
                realtime_llm_fallback_provider=RealtimeLLMProvider.OPENAI,
                realtime_llm_fallback_model=None,
            )
        )
