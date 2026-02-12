"""Application configuration using pydantic-settings."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # App
    app_env: Literal["development", "production", "testing"] = "development"
    debug: bool = False
    log_level: str = "INFO"

    # Database
    database_url: str = Field(default="postgresql://localhost:5432/trading_db")
    redis_url: str = Field(default="redis://localhost:6379/0")

    # AI APIs
    openai_api_key: SecretStr = Field(default=SecretStr(""))
    gemini_api_key: SecretStr = Field(default=SecretStr(""))
    anthropic_api_key: SecretStr = Field(default=SecretStr(""))

    # Reddit
    reddit_client_id: str = ""
    reddit_client_secret: SecretStr = Field(default=SecretStr(""))
    reddit_user_agent: str = "AgenticTrader/1.0"

    # Groww
    groww_username: str = ""
    groww_password: SecretStr = Field(default=SecretStr(""))

    # Alpha Vantage
    alpha_vantage_api_key: str = ""

    # RapidAPI (Yahoo Finance + Reddit)
    rapidapi_key: str = ""

    # Trading Settings
    initial_capital: float = 500000.0
    max_position_pct: float = 0.15
    max_risk_per_trade_pct: float = 0.02
    max_positions: int = 7
    max_sector_pct: float = 0.30

    # Mode
    paper_trading: bool = True

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


settings = get_settings()
