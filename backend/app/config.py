from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All configuration comes from environment variables (or a local `.env`)."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # LLM
    llm_provider: str = "mock"  # module name in app/llm/
    llm_model: str = ""  # empty = the provider's default model
    llm_api_key: SecretStr = SecretStr("")
    llm_timeout_seconds: float = 30.0
    # Gemini "thinking" before answering: minimal | low | medium | high. Empty = model default.
    # medium made fewer mistakes than minimal in our checks, for ~1-2 s more per set.
    llm_thinking_level: str = "medium"
    llm_mock_delay_seconds: float = 0.8  # simulated latency of the mock provider
    # USD per 1M tokens; used to estimate the cost of each call
    llm_price_input_per_mtok: float = 0.0
    llm_price_output_per_mtok: float = 0.0

    # Database
    database_url: str = "postgresql+psycopg://polylang:polylang@localhost:5432/polylang"

    # Limits
    rate_limit_per_ip_per_hour: int = 20
    daily_generation_limit: int = 500


@lru_cache
def get_settings() -> Settings:
    return Settings()
