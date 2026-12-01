from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql://postgres:postgres@127.0.0.1:5432/property"
    test_database_url: str = "postgresql://postgres:postgres@127.0.0.1:5432/property_test"
    llm_base_url: str = "https://api.groq.com/openai/v1"
    admin_key: str = "dev-admin"
    session_cap: int = 30
    daily_cap: int = 300
    llm_api_key: str = ""
    llm_model: str = "openai/gpt-oss-20b"


@lru_cache
def get_settings() -> Settings:
    return Settings()