"""Factory for building a preconfigured LiveKit AgentSession.

Deduplicates STT / LLM / TTS / VAD setup shared by entrypoint and tests.
"""

from typing import Any

from livekit.agents import AgentSession, inference, tts
from livekit.agents.types import NOT_GIVEN
from livekit.plugins import google, groq, silero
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


def build_stt_provider(app_settings: Settings = settings) -> Any:
    """Create the configured realtime cascade STT provider."""
    if app_settings.realtime_stt_provider != RealtimeSTTProvider.GROQ:
        raise ValueError(f"Unsupported realtime STT provider: {app_settings.realtime_stt_provider}")

    return groq.STT(
        model=app_settings.realtime_stt_model,
        language=app_settings.realtime_language,
        api_key=app_settings.groq_api_key,
    )


def build_realtime_llm_provider(app_settings: Settings = settings) -> Any:
    """Create the configured realtime cascade LLM provider."""
    if app_settings.realtime_llm_provider != RealtimeLLMProvider.GOOGLE:
        raise ValueError(f"Unsupported realtime LLM provider: {app_settings.realtime_llm_provider}")

    return google.LLM(
        model=app_settings.realtime_llm_model,
        api_key=app_settings.gemini_api_key or NOT_GIVEN,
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
    )
