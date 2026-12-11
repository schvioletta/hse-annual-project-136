"""Маршруты авторизации.

Готов только /auth/me как пример закрытого маршрута: достаточно параметра
user: CurrentUser, и без токена маршрут отвечает 401.

Блок авторизации добавляет сюда:
  POST /auth/register  JSON {username, password} -> 201 и UserRead; занятое имя -> 400
  POST /auth/login     форма OAuth2PasswordRequestForm -> {access_token, token_type: "bearer"};
                       неверная пара -> 401
Схемы запросов и ответов в schemas/auth.py, хеш и токен в services/security.py,
запросы к базе в db/users.py. В маршруте только разбор запроса и коды ответа.
"""

from fastapi import APIRouter

from dayahead.service.api.deps import CurrentUser
from dayahead.service.schemas.auth import UserRead

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/me", summary="Текущий пользователь")
def me(user: CurrentUser) -> UserRead:
    return UserRead.model_validate(user)
