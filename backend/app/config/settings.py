from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import SecretStr

_BACKEND_DIR = Path(__file__).resolve().parents[2]
_ROOT_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://jouri:jouri@localhost:5432/jouri"
    redis_url: str = "redis://localhost:6379/0"
    cors_origins: list[str] = [
        "http://localhost:7300",
        "http://127.0.0.1:7300",
        "http://localhost:7301",
        "http://127.0.0.1:7301",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]
    stock_threshold: float = 0.60
    trigger_min: int = 2
    fatigue_days: int = 21
    rule_version: str = "2026.11"
    persistence_mode: str = "auto"
    model_endpoint: str = ""
    model_api_key: SecretStr | None = None
    model_name: str = "gpt-6-mini"
    worker_model_name: str = "gpt-6-mini"
    master_model_name: str = "gemini-4-carbon-high"
    model_timeout_seconds: int = 90
    model_config = SettingsConfigDict(
        env_file=(str(_ROOT_DIR / ".env"), str(_BACKEND_DIR / ".env"), ".env"),
        extra="ignore",
    )


settings = Settings()
