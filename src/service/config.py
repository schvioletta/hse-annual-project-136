"""Настройки сервиса из переменных окружения. Список переменных в .env.example."""

from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings
from pydantic_settings import SettingsConfigDict


class Settings(BaseSettings):
    # .env читается только при локальном запуске; в Docker переменные задаёт compose
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore", protected_namespaces=()
    )

    database_url: str
    jwt_secret: SecretStr
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    # файл обученной модели; пока не задан, работает заглушка
    model_path: Path | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
