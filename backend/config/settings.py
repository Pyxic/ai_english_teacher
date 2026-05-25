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

    gemini_api_key: str | None = None

    xai_api_key: str | None = None

    # LiveKit
    livekit_url: str
    livekit_api_key: str
    livekit_api_secret: str

    # Groq API (free alternative for LLM)
    groq_api_key: str = ""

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
