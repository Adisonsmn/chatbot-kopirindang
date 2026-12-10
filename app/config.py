"""Konfigurasi terpusat, dibaca dari environment / file .env."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Sumopod (OpenAI-compatible)
    sumopod_api_key: str = ""
    sumopod_base_url: str = "https://ai.sumopod.com/v1"
    llm_model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"

    # PostgreSQL
    postgres_user: str = "kopi"
    postgres_password: str = ""
    postgres_db: str = "kopi_rindang"
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    # Opsional: user read-only untuk tool SQL bot (lihat db/readonly_user.sql)
    postgres_ro_user: str = ""
    postgres_ro_password: str = ""

    # Telegram
    telegram_bot_token: str = ""
    telegram_webhook_secret: str = ""
    public_base_url: str = ""

    log_level: str = "INFO"

    @property
    def database_url(self) -> str:
        """URL psycopg3 untuk SQLAlchemy / langchain-postgres."""
        return (
            f"postgresql+psycopg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def psycopg_dsn(self) -> str:
        """DSN biasa untuk psycopg / LangGraph PostgresSaver."""
        return (
            f"postgresql://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
