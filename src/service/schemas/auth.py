"""Схемы авторизации: регистрация, пользователь, токен."""

from datetime import datetime

from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field


class UserCreate(BaseModel):
    """Запрос на регистрацию. Нарушение длины даёт 422."""

    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=8, max_length=128)


class UserRead(BaseModel):
    """Пользователь в ответах API. Хеша пароля здесь нет и быть не должно."""

    # схема собирается из атрибутов модели SQLAlchemy
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    is_active: bool
    created_at: datetime


class Token(BaseModel):
    """Ответ на успешный вход в формате OAuth2."""

    access_token: str
    token_type: str = "bearer"
