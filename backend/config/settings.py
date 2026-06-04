import enum
from pathlib import Path
from tempfile import gettempdir

from pydantic_settings import BaseSettings, SettingsConfigDict
from yarl import URL

TEMP_DIR = Path(gettempdir())


class LogLevel(enum.StrEnum):
    """Possible log levels."""

    NOTSET = "NOTSET"
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    FATAL = "FATAL"


class TTSProvider(enum.StrEnum):
    """Supported realtime agent TTS providers."""

    CLOUD = "cloud"
    PIPER = "piper"


class LessonWorkflowLLMProvider(enum.StrEnum):
    """Supported LLM providers for background lesson generation and report workflows."""

    ANTHROPIC = "anthropic"
    GOOGLE = "google"
    OPENAI = "openai"


class RealtimeVoicePipelineMode(enum.StrEnum):
    """Supported realtime voice session pipeline modes."""

    CASCADE = "cascade"


class RealtimeSTTProvider(enum.StrEnum):
    """Supported realtime cascade STT providers."""

    GROQ = "groq"


class RealtimeLLMProvider(enum.StrEnum):
    """Supported realtime cascade LLM providers."""

    GOOGLE = "google"
    OPENAI = "openai"


class Settings(BaseSettings):
    """
    Application settings.

    These parameters can be configured
    with environment variables.
    """

    host: str = "127.0.0.1"
    port: int = 8000
    workers_count: int = 1
    reload: bool = False
    environment: str = "dev"
    cors_allowed_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # jwt
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    jwt_refresh_expiration: int = 60 * 60 * 24 * 30  # 30 days
    jwt_access_expiration: int = 60 * 60  # 1 hour

    log_level: LogLevel = LogLevel.INFO

    db_host: str = "localhost"
    db_port: int = 5432
    db_user: str = "backend"
    db_pass: str = "backend"  # noqa: S105
    db_base: str = "backend"
    db_echo: bool = False

    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_user: str | None = None
    redis_pass: str | None = None
    redis_base: int | None = None

    rabbit_host: str = "localhost"
    rabbit_port: int = 5672
    rabbit_user: str = "guest"
    rabbit_pass: str = "guest"  # noqa: S105
    rabbit_vhost: str = "/"
    rabbit_pool_size: int = 2
    rabbit_channel_pool_size: int = 10

    prometheus_dir: Path = TEMP_DIR / "prom"
    opentelemetry_endpoint: str | None = None

    anthropic_api_key: str | None = None
    gemini_api_key: str | None = None
    openai_api_key: str | None = None
    xai_api_key: str | None = None

    # LiveKit
    livekit_url: str
    livekit_api_key: str
    livekit_api_secret: str

    # AI provider keys
    groq_api_key: str = ""

    # Background lesson LLM workflows
    lesson_generation_llm_provider: LessonWorkflowLLMProvider = LessonWorkflowLLMProvider.GOOGLE
    lesson_generation_strict_model: str = "gemini-3.5-flash"
    lesson_generation_creative_model: str = "gemini-3.5-flash"
    lesson_generation_strict_temperature: float = 0.3
    lesson_generation_creative_temperature: float = 0.8
    lesson_generation_strict_fallback_llm_provider: LessonWorkflowLLMProvider | None = None
    lesson_generation_strict_fallback_model: str | None = None
    lesson_generation_creative_fallback_llm_provider: LessonWorkflowLLMProvider | None = None
    lesson_generation_creative_fallback_model: str | None = None
    lesson_report_llm_provider: LessonWorkflowLLMProvider = LessonWorkflowLLMProvider.GOOGLE
    lesson_report_llm_model: str = "gemini-3.5-flash"
    lesson_report_llm_temperature: float = 0.3
    lesson_report_fallback_llm_provider: LessonWorkflowLLMProvider | None = None
    lesson_report_fallback_llm_model: str | None = None
    lesson_workflow_llm_timeout: float = 60.0
    lesson_workflow_llm_max_retries: int = 2

    # Realtime agent cascade pipeline
    realtime_voice_pipeline_mode: RealtimeVoicePipelineMode = RealtimeVoicePipelineMode.CASCADE
    realtime_stt_provider: RealtimeSTTProvider = RealtimeSTTProvider.GROQ
    realtime_stt_model: str = "whisper-large-v3-turbo"
    realtime_llm_provider: RealtimeLLMProvider = RealtimeLLMProvider.GOOGLE
    realtime_llm_model: str = "gemini-2.5-flash"
    realtime_llm_fallback_provider: RealtimeLLMProvider | None = None
    realtime_llm_fallback_model: str | None = None
    realtime_llm_timeout: float = 10.0
    realtime_llm_max_retries: int = 2
    realtime_llm_retry_interval: float = 2.0
    realtime_language: str = "en"
    realtime_tts_cloud_model: str = "xai/tts-1"
    realtime_tts_voice: str = "ara"

    # Realtime agent TTS
    tts_provider: TTSProvider = TTSProvider.CLOUD
    piper_model_path: Path | None = None
    piper_config_path: Path | None = None
    piper_speaker_id: int | None = None
    piper_length_scale: float = 1.0
    piper_volume: float = 1.0
    piper_sample_rate: int = 22050
    piper_use_cuda: bool = False

    def validate_piper_tts_config(self) -> None:
        """Validate local Piper TTS settings when Piper is explicitly selected."""
        if self.tts_provider != TTSProvider.PIPER:
            return

        if self.piper_model_path is None:
            raise ValueError("PIPER_MODEL_PATH is required when TTS_PROVIDER=piper")

        model_path = self.piper_model_path.expanduser()
        if not model_path.is_file():
            raise ValueError(f"Piper model file does not exist: {model_path}")

        if self.piper_config_path is not None:
            config_path = self.piper_config_path.expanduser()
            if not config_path.is_file():
                raise ValueError(f"Piper config file does not exist: {config_path}")

        if self.piper_sample_rate <= 0:
            raise ValueError("PIPER_SAMPLE_RATE must be greater than 0")

        if self.piper_length_scale <= 0:
            raise ValueError("PIPER_LENGTH_SCALE must be greater than 0")

        if self.piper_volume <= 0:
            raise ValueError("PIPER_VOLUME must be greater than 0")

    def api_key_for_lesson_workflow_llm_provider(self, provider: LessonWorkflowLLMProvider) -> str | None:
        """Return the API key for a configured background lesson workflow LLM provider."""
        if provider == LessonWorkflowLLMProvider.ANTHROPIC:
            return self.anthropic_api_key
        if provider == LessonWorkflowLLMProvider.GOOGLE:
            return self.gemini_api_key
        if provider == LessonWorkflowLLMProvider.OPENAI:
            return self.openai_api_key
        raise ValueError(f"Unsupported lesson workflow LLM provider: {provider}")

    @property
    def db_url(self) -> URL:
        """Assemble database URL from settings."""
        return URL.build(
            scheme="postgresql+asyncpg",
            host=self.db_host,
            port=self.db_port,
            user=self.db_user,
            password=self.db_pass,
            path=f"/{self.db_base}",
        )

    @property
    def redis_url(self) -> URL:
        """Assemble REDIS URL from settings."""
        path = ""
        if self.redis_base is not None:
            path = f"/{self.redis_base}"
        return URL.build(
            scheme="redis",
            host=self.redis_host,
            port=self.redis_port,
            user=self.redis_user,
            password=self.redis_pass,
            path=path,
        )

    @property
    def rabbit_url(self) -> URL:
        """Assemble RabbitMQ URL from settings."""
        return URL.build(
            scheme="amqp",
            host=self.rabbit_host,
            port=self.rabbit_port,
            user=self.rabbit_user,
            password=self.rabbit_pass,
            path=self.rabbit_vhost,
        )

    @property
    def cors_allowed_origins_list(self) -> list[str]:
        """Get list of allowed origins."""
        return [origin.strip() for origin in self.cors_allowed_origins.split(",") if origin.strip()]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
    )


settings = Settings()  # type: ignore[call-arg]
