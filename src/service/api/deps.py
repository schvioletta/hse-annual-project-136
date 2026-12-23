"""Общие зависимости маршрутов. В маршрутах использовать готовые типы:

def route(db: DbSession, user: CurrentUser, predictor: ModelDep, settings: SettingsDep)
"""

from collections.abc import Iterator
from functools import lru_cache
from pathlib import Path
from typing import Annotated

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from service.config import Settings
from service.config import get_settings
from service.db import users
from service.db.models import User
from service.db.session import get_session_factory
from service.services.lasso import load_predictor
from service.services.predictor import Predictor

# адрес входа для кнопки Authorize в Swagger; сам маршрут в блоке авторизации
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

STUB_USERNAME = "stub"


def get_db() -> Iterator[Session]:
    with get_session_factory()() as session:
        yield session


SettingsDep = Annotated[Settings, Depends(get_settings)]


@lru_cache
def _load_model(path: Path | None) -> Predictor:
    return load_predictor(path)


def get_predictor(settings: SettingsDep) -> Predictor:
    # модель из MODEL_PATH; без него работает заглушка (цена сутки назад)
    return _load_model(settings.model_path)


DbSession = Annotated[Session, Depends(get_db)]
ModelDep = Annotated[Predictor, Depends(get_predictor)]


def get_current_user(token: Annotated[str, Depends(oauth2_scheme)], db: DbSession) -> User:
    """Пользователь по токену из заголовка Authorization: Bearer <токен>.

    Без заголовка oauth2_scheme сам отвечает 401.

    ВРЕМЕННАЯ ЗАГЛУШКА до блока авторизации, в итоговый PR в main в таком виде не идёт:
    токен не проверяется, любой токен даёт пользователя stub.
    Блок авторизации заменяет тело функции:
      1. username = decode_access_token(token, settings); None -> HTTPException 401
         с заголовком {"WWW-Authenticate": "Bearer"}
      2. user = users.get_by_username(db, username); нет или не is_active -> 401
      3. return user
    """
    user = users.get_by_username(db, STUB_USERNAME)
    if user is None:
        user = users.create(db, STUB_USERNAME, hashed_password="!")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
