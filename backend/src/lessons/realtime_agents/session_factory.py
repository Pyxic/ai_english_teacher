"""Factory for building a preconfigured LiveKit AgentSession.

Deduplicates STT / LLM / TTS / VAD setup shared by entrypoint and tests.
"""

from typing import Any

from livekit.agents import AgentSession, APIConnectOptions, inference, llm, tts
from livekit.agents.types import NOT_GIVEN
from livekit.agents.voice.agent_session import SessionConnectOptions
from livekit.plugins import google, groq, openai, silero
from livekit.plugins.turn_detector.multilingual import MultilingualModel

from config import settings
from config.settings import (
    RealtimeLLMProvider,
    RealtimeSTTProvider,
    RealtimeVoicePipelineMode,
    Settings,
    TTSProvider,
)
from src.lessons.realtime_agents.piper_tts import PiperTTS


def _build_realtime_conn_options(app_settings: Settings) -> APIConnectOptions:
    """Create explicit LiveKit LLM connection behavior from settings."""
    return APIConnectOptions(
        max_retry=app_settings.realtime_llm_max_retries,
        retry_interval=app_settings.realtime_llm_retry_interval,
        timeout=app_settings.realtime_llm_timeout,
    )


def build_stt_provider(app_settings: Settings = settings) -> Any:
    """Create the configured realtime cascade STT provider."""
    if app_settings.realtime_stt_provider != RealtimeSTTProvider.GROQ:
        raise ValueError(f"Unsupported realtime STT provider: {app_settings.realtime_stt_provider}")

    return groq.STT(
        model=app_settings.realtime_stt_model,
        language=app_settings.realtime_language,
        api_key=app_settings.groq_api_key,
    )


def _build_realtime_llm_client(
    *,
    provider: RealtimeLLMProvider,
    model: str,
    app_settings: Settings,
) -> Any:
    """Create a single realtime cascade LLM client."""
    if provider == RealtimeLLMProvider.GOOGLE:
        return google.LLM(
            model=model,
            api_key=app_settings.gemini_api_key or NOT_GIVEN,
        )
    if provider == RealtimeLLMProvider.OPENAI:
        return openai.responses.LLM(
            model=model,
            api_key=app_settings.openai_api_key or NOT_GIVEN,
        )
    raise ValueError(f"Unsupported realtime LLM provider: {provider}")


def build_realtime_llm_provider(app_settings: Settings = settings) -> Any:
    """Create the configured realtime cascade LLM provider with optional fallback."""
    fallback_provider = app_settings.realtime_llm_fallback_provider
    fallback_model = app_settings.realtime_llm_fallback_model
    if (fallback_provider is None) != (fallback_model is None):
        raise ValueError("Both realtime LLM fallback provider and fallback model must be configured together")

    primary = _build_realtime_llm_client(
        provider=app_settings.realtime_llm_provider,
        model=app_settings.realtime_llm_model,
        app_settings=app_settings,
    )
    if fallback_provider is None and fallback_model is None:
        return primary
    if fallback_provider is None or fallback_model is None:
        raise ValueError("Both realtime LLM fallback provider and fallback model must be configured together")

    fallback = _build_realtime_llm_client(
        provider=fallback_provider,
        model=fallback_model,
        app_settings=app_settings,
    )
    return llm.FallbackAdapter(
        [primary, fallback],
        attempt_timeout=app_settings.realtime_llm_timeout,
        max_retry_per_llm=app_settings.realtime_llm_max_retries,
        retry_interval=app_settings.realtime_llm_retry_interval,
    )


def build_tts_provider(app_settings: Settings = settings) -> tts.TTS[object]:
    """Create the configured TTS provider for the realtime agent."""
    if app_settings.tts_provider == TTSProvider.PIPER:
        app_settings.validate_piper_tts_config()
        model_path = app_settings.piper_model_path
        if model_path is None:
            raise ValueError("PIPER_MODEL_PATH is required when TTS_PROVIDER=piper")
        return PiperTTS(
            model_path=model_path,
            config_path=app_settings.piper_config_path,
            speaker_id=app_settings.piper_speaker_id,
            length_scale=app_settings.piper_length_scale,
            volume=app_settings.piper_volume,
            sample_rate=app_settings.piper_sample_rate,
            use_cuda=app_settings.piper_use_cuda,
        )

    return inference.TTS(
        model=app_settings.realtime_tts_cloud_model,
        voice=app_settings.realtime_tts_voice,
        language=app_settings.realtime_language,
        api_key=app_settings.xai_api_key or NOT_GIVEN,
    )


def build_agent_session(vad: silero.VAD, app_settings: Settings = settings) -> AgentSession[object]:
    """Create an AgentSession for the configured realtime voice pipeline."""
    if app_settings.realtime_voice_pipeline_mode != RealtimeVoicePipelineMode.CASCADE:
        raise ValueError(f"Unsupported realtime voice pipeline mode: {app_settings.realtime_voice_pipeline_mode}")

    return AgentSession(
        stt=build_stt_provider(app_settings),
        llm=build_realtime_llm_provider(app_settings),
        tts=build_tts_provider(app_settings),
        vad=vad,
        turn_detection=MultilingualModel(),
        conn_options=SessionConnectOptions(llm_conn_options=_build_realtime_conn_options(app_settings)),
    )
