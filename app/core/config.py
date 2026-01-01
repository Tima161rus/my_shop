from pydantic_settings import BaseSettings, SettingsConfigDict
import dotenv
from functools import lru_cache
import os
dotenv.load_dotenv()

class Settings(BaseSettings):
    app_name: str = "My FastAPI Application!"
    admin_email: str = "tyhyhyrt@gmail.com"

    db_url: str = "None"
    redis_cache_url: str = "redis://localhost:6379/0"
    redis_tasks_url: str = "redis://localhost:6379/1"
    redis_buffer_url: str = "redis://localhost:6379/2"

    secret_key_jwt: str = "fallback-secret-key"
    access_token_expire_minutes: int = 30
    access_token_expire_days: int = 7
    algorithm: str = "HS256"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

@lru_cache()
def get_settings() -> Settings:
    print("Загрузка настроек...")
    cfg = Settings()
    if not cfg.db_url:
        raise RuntimeError("DB_URL не задан")
    return cfg

settings = get_settings()

ASYNC_DATABASE_URL = settings.db_url