"""Маршруты авторизации: регистрация, вход, текущий пользователь.

  POST /auth/register  JSON {username, password} -> 201 и UserRead; занятое имя -> 400
  POST /auth/login     форма OAuth2PasswordRequestForm -> {access_token, token_type: "bearer"};
                       неверная пара -> 401
  GET /auth/me         пользователь из токена; без токена или с неверным -> 401
Схемы запросов и ответов в schemas/auth.py, хеш и токен в services/security.py,
запросы к базе в db/users.py. В маршруте только разбор запроса и коды ответа.
"""

from typing import Annotated

from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
from fastapi import status
from fastapi.security import OAuth2PasswordRequestForm

from service.api.deps import CurrentUser
from service.api.deps import DbSession
from service.api.deps import SettingsDep
from service.db import users
from service.schemas.auth import Token
from service.schemas.auth import UserCreate
from service.schemas.auth import UserRead
from service.services.security import create_access_token
from service.services.security import hash_password
from service.services.security import verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get(
    "/me",
    summary="Текущий пользователь",
    responses={status.HTTP_401_UNAUTHORIZED: {"description": "Нет токена или он неверный"}},
)
def me(user: CurrentUser) -> UserRead:
    """Пользователь из токена. Токен проверяет зависимость CurrentUser."""
    return UserRead.model_validate(user)


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    summary="Регистрация",
    responses={status.HTTP_400_BAD_REQUEST: {"description": "Имя пользователя уже занято"}},
)
def register(data: UserCreate, db: DbSession) -> UserRead:
    """Создаёт пользователя. Имя проверяется до хеширования: Argon2 медленный."""
    taken = HTTPException(status.HTTP_400_BAD_REQUEST, detail="Имя пользователя уже занято")
    if users.get_by_username(db, data.username) is not None:
        raise taken
    try:
        user = users.create(db, data.username, hashed_password=hash_password(data.password))
    except users.UsernameTakenError as exc:
        # имя занял параллельный запрос уже после проверки выше
        raise taken from exc
    return UserRead.model_validate(user)


@router.post(
    "/login",
    summary="Логин (OAuth2)",
    responses={status.HTTP_401_UNAUTHORIZED: {"description": "Неверное имя или пароль"}},
)
def login(
    # форма OAuth2 (username, password): её ждёт кнопка Authorize в Swagger
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: DbSession,
    settings: SettingsDep,
) -> Token:
    """Выдаёт JWT. На неверное имя и неверный пароль ответ одинаковый: 401."""
    user = users.get_by_username(db, form.username)
    # при user is None пароль не проверяется, такой ответ приходит быстрее
    if user is None or not verify_password(form.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверное имя пользователя или пароль",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return Token(access_token=create_access_token(user.username, settings))
