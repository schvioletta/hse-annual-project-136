"""Схемы авторизации. Блок авторизации добавляет сюда схемы регистрации и токена."""

from datetime import datetime

from pydantic import BaseModel
from pydantic import ConfigDict


class UserRead(BaseModel):
    """Пользователь в ответах API. Хеша пароля здесь нет и быть не должно."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    is_active: bool
    created_at: datetime
