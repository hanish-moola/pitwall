"""Configuration settings for the F1 Telemetry backend."""

from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # UDP Settings
    udp_host: str = "0.0.0.0"
    udp_port: int = 20777

    # Server Settings
    server_host: str = "0.0.0.0"
    server_port: int = 8000

    # Database Settings
    database_url: str = (
        "postgresql+asyncpg://f1_telemetry:f1_telemetry@localhost:5433/f1_telemetry"
    )

    # Telemetry object storage (Parquet)
    telemetry_storage_path: str = "./data/telemetry"
    lap_trace_resolution_m: float = 5.0
    telemetry_schema_version: int = 1

    # Claude AI Settings
    anthropic_api_key: str = ""
    claude_model: str = "claude-sonnet-4-20250514"

    # WebSocket Settings
    ws_heartbeat_interval: int = 30

    # Telemetry Settings
    telemetry_sample_rate: int = 10  # Hz for historical storage

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
