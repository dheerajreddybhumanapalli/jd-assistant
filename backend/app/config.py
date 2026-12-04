from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "JD Assistant"
    database_url: str = "sqlite:///./jd.db"
    cors_origins: str = "http://localhost:5173"

    llm_provider: str = "openai"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_base_url: str | None = None

    ats_provider: str = "mock"
    workday_base_url: str = ""
    workday_tenant: str = ""
    workday_client_id: str = ""
    workday_client_secret: str = ""
    workday_job_posting_url: str = ""

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
