"""Схемы авторизации. Блок авторизации добавляет сюда схемы регистрации и токена."""

from datetime import datetime

from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field


class UserCreate(BaseModel):
    """Запрос на регистрацию.

    Ограничения на длину — первая линия защиты: они отсекают пустые
    и гигантские запросы ещё до похода в базу. Пароль ограничен сверху
    (128), чтобы не скармливать хешеру необъятные строки, снизу (8) —
    как минимальная политика пароля. Недостающие или слишком длинные
    поля PyJWT/Pydantic превратят в ответ 422 автоматически, руками
    проверять ничего не нужно.
    """

    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=8, max_length=128)


class UserRead(BaseModel):
    """Пользователь в ответах API. Хеша пароля здесь нет и быть не должно.

    Схема сознательно «белый список»: в ответ попадут только перечисленные
    поля, а hashed_password из модели User просто не имеет сюда пути —
    это надёжнее, чем копировать модель целиком и вычёркивать поля.
    """

    # from_attributes: разрешает собирать схему не из словаря, а из
    # атрибутов SQLAlchemy-модели — то, что делает UserRead.model_validate(user)
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    is_active: bool
    created_at: datetime


class Token(BaseModel):
    """Ответ на успешный логин.

    Формат соответствует OAuth2: кнопка Authorize в Swagger и любые
    стандартные клиенты ждут ровно access_token + token_type.
    """

    access_token: str
    # "bearer" по умолчанию: поле попадёт в схему OpenAPI, но в коде его не задаём
    token_type: str = "bearer"
