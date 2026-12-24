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

from typing import Annotated

from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
from fastapi import status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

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

# Общий префикс /auth и своя группа в Swagger: все маршруты блока видно отдельно
router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/me", summary="Текущий пользователь")
def me(user: CurrentUser) -> UserRead:
    """Возвращает пользователя из токена.

    Вся работа уже сделана зависимостью CurrentUser: она расшифровала токен,
    нашла пользователя в базе и проверила is_active. Без токена сюда попасть
    нельзя — oauth2_scheme ответит 401 до вызова функции.
    """
    return UserRead.model_validate(user)


@router.post("/register", status_code=status.HTTP_201_CREATED, summary="Регистрация")
def register(data: UserCreate, db: DbSession) -> UserRead:
    """Создаёт пользователя с хешированным паролем.

    Порядок важен: сначала проверяем занятость имени, потом хешируем пароль.
    Хеш — самый дорогой шаг (Argon2 намеренно медленный), незачем тратить его
    на запрос, который всё равно упадёт с 400.

    Валидация длин уже сделана схемой UserCreate: сюда попадают только
    корректные по форме данные.
    """
    if users.get_by_username(db, data.username) is not None:
        # 400, а не 409: поведение задано докстрингом маршрута в каркасе
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Имя пользователя уже занято",
        )
    user = users.create(db, data.username, hashed_password=hash_password(data.password))
    return UserRead.model_validate(user)


@router.post("/login", summary="Логин (OAuth2)")
def login(
    # Annotated[..., Depends()] — каноничная запись Form-зависимости в FastAPI:
    # форма username/password из стандарта OAuth2. Именно эта форма нужна кнопке
    # Authorize в Swagger, поэтому не делаем свой JSON-формат логина
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: DbSession,
    settings: SettingsDep,
) -> Token:
    """Проверяет пару логин/пароль и выдаёт JWT-токен.

    На неверное имя и неверный пароль ответ одинаковый (401) — так сообщение
    об ошибке не подсказывает переборщику, существует ли такое имя вообще.
    """
    user = users.get_by_username(db, form.username)
    # verify_password вызывается и при user is None (сравнение с None через
    # короткое замыкание or вернёт False) — время ответа почти не различается
    # для существующего и несуществующего имени
    if user is None or not verify_password(form.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверное имя пользователя или пароль",
            # WWW-Authenticate обязателен по стандарту OAuth2 для ответов 401;
            # Swagger показывает его при ошибках кнопки Authorize
            headers={"WWW-Authenticate": "Bearer"},
        )
    return Token(access_token=create_access_token(user.username, settings))
