"""Environment-based application configuration."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings with safe local defaults."""

    mock_mode: bool = True
    bedrock_model_id: str = "us.amazon.nova-2-lite-v1:0"
    bedrock_fallback_model_id: str = "us.amazon.nova-lite-v1:0"
    aws_region: str = "us-east-1"
    bedrock_timeout_seconds: int = Field(default=30, ge=1, le=300)
    database_url: str = "sqlite:///./data/guardian.db"
    image_dir: Path = Path("./uploads")
    cors_origins: str = "http://localhost:5173"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    @property
    def cors_origin_list(self) -> list[str]:
        """Return normalized configured CORS origins."""

        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return the cached process settings."""

    return Settings()
