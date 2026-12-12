from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "WattWise AI"
    database_url: str = "sqlite:///./wattwise.db"
    litellm_base_url: str = "https://litellm.vezilka.ai/v1"
    litellm_api_key: str = ""
    litellm_model: str = "qwen4-7"
    cors_origins: str = "http://localhost:5173"
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
