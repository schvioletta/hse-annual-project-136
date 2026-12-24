"""Общие зависимости маршрутов. В маршрутах использовать готовые типы:

def route(db: DbSession, user: CurrentUser, predictor: ModelDep, settings: SettingsDep)
"""

from collections.abc import Iterator
from functools import lru_cache
from pathlib import Path
from typing import Annotated

from fastapi import Depends
from fastapi import HTTPException
from fastapi import status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from service.config import Settings
from service.config import get_settings
from service.db import users
from service.db.models import User
from service.db.session import get_session_factory
from service.services.lasso import load_predictor
from service.services.predictor import Predictor
from service.services.security import decode_access_token

# адрес входа для кнопки Authorize в Swagger; сам маршрут в блоке авторизации
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

STUB_USERNAME = "stub"


def get_db() -> Iterator[Session]:
    """Сессия базы на время запроса.

    Session как менеджер контекста: закрывается сама после ответа,
    включая случай исключения в середине обработки.
    """
    with get_session_factory()() as session:
        yield session


SettingsDep = Annotated[Settings, Depends(get_settings)]


@lru_cache
def _load_model(path: Path | None) -> Predictor:
    """Загружает модель из файла не чаще одного раза на путь (lru_cache).

    Если path не задан, load_predictor возвращает заглушку.
    """
    return load_predictor(path)


def get_predictor(settings: SettingsDep) -> Predictor:
    # модель из MODEL_PATH; без него работает заглушка (цена сутки назад)
    return _load_model(settings.model_path)


DbSession = Annotated[Session, Depends(get_db)]
ModelDep = Annotated[Predictor, Depends(get_predictor)]


def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: DbSession,
    settings: SettingsDep,
) -> User:
    """Пользователь по токену из заголовка Authorization: Bearer <токен>.

    Без заголовка oauth2_scheme сам отвечает 401.
    """
    # Первый фильтр: токен подписан нами, не просрочен и разборчив
    username = decode_access_token(token, settings)
    if username is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Недействительный токен",
            # WWW-Authenticate обязателен по стандарту OAuth2 для ответов 401
            headers={"WWW-Authenticate": "Bearer"},
        )
    # Второй фильтр: пользователь существует и активен. Он ловит случай,
    # когда учётку удалили или отключили после выдачи токена — токен ещё
    # подписан нами, но ходить с ним уже нельзя
    user = users.get_by_username(db, username)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Недействительный токен",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
