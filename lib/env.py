from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env.local", extra="ignore")
    app_env: str = "development"
    port: int = 8000
    host: str = "0.0.0.0"
    core_api_base_url: str = "https://node.cs.retospotless.co.uk"
    assistant_service_secret: str = "change_me_long_random_secret"
    openai_api_key: str = ""
    openai_model: str = "gpt-6-luna"


settings = Settings()
