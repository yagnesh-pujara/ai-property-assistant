from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql://postgres:postgres@localhost:5432/property"
    test_database_url: str = "postgresql://postgres:postgres@localhost:5432/property_test"
    openrouter_api_key: str = ""
    llm_model: str = ""
    admin_key: str = "dev-admin"
    session_cap: int = 30
    daily_cap: int = 300


@lru_cache
def get_settings() -> Settings:
    return Settings()