"""App settings, read from environment variables (or a .env file).

Keeping config out of the code means the same app runs locally with SQLite
and in production with Postgres, just by changing DATABASE_URL.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Notes API"
    # SQLite file locally; e.g. postgresql+psycopg://user:pass@host:5432/notes in prod
    database_url: str = "sqlite:///./notes.db"
    # Used to sign login tokens. MUST be overridden in production.
    secret_key: str = "change-me-in-production-use-a-long-random-string"
    access_token_expire_minutes: int = 60
    sql_echo: bool = False


@lru_cache
def get_settings() -> Settings:
    return Settings()
