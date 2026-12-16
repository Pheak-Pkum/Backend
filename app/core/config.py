from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Matching Words API"
    api_v1_prefix: str = "/api/v1"
    # PostgreSQL in production. When unset, a local SQLite file is used so the
    # API works without any database setup.
    database_url: str | None = None
    # Signs access/refresh tokens. Override it with SECRET_KEY outside local dev.
    secret_key: str = "dev-only-secret-change-me"
    access_token_minutes: int = 60
    refresh_token_days: int = 30

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
