"""Settings read from environment variables (or .env locally)."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    llm_provider: str = "groq"
    groq_api_key: str = ""
    gemini_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    gemini_model: str = "gemini-3-flash-preview"
    supabase_url: str = ""
    supabase_service_key: str = ""


def get_settings() -> Settings:
    return Settings()
