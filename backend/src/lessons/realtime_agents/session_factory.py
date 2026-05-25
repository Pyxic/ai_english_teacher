"""Factory for building a preconfigured LiveKit AgentSession.

Deduplicates STT / LLM / TTS / VAD setup shared by entrypoint and tests.
"""

import sys
from pathlib import Path

from livekit.agents import AgentSession, inference, tts
from livekit.agents.types import NOT_GIVEN
from livekit.plugins import google, groq, silero
from livekit.plugins.turn_detector.multilingual import MultilingualModel

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from config import settings
from config.settings import Settings, TTSProvider
from src.lessons.realtime_agents.piper_tts import PiperTTS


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
        model="xai/tts-1",
        voice="ara",
        language="en",
        api_key=app_settings.xai_api_key or NOT_GIVEN,
    )


def build_agent_session(vad: silero.VAD, app_settings: Settings = settings) -> AgentSession[object]:
    """Create an AgentSession with Groq STT, Gemini LLM + TTS, and Silero VAD."""
    return AgentSession(
        stt=groq.STT(
            model="whisper-large-v3-turbo",
            language="en",
            api_key=app_settings.groq_api_key,
        ),
        llm=google.LLM(
            model="gemini-2.5-flash",
            api_key=app_settings.gemini_api_key or NOT_GIVEN,
        ),
        tts=build_tts_provider(app_settings),
        vad=vad,
        turn_detection=MultilingualModel(),
    )
