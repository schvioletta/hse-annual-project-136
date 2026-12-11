"""Общие фикстуры тестов сервиса.

client       TestClient с тестовой базой SQLite, без токена
auth_client  тот же клиент, но get_current_user подменён на пользователя user
db_session   сессия той же базы: подготовить данные или проверить запись
user         пользователь в тестовой базе
"""

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import Engine
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.orm import sessionmaker

from dayahead.service.api.deps import get_current_user
from dayahead.service.api.deps import get_db
from dayahead.service.config import Settings
from dayahead.service.config import get_settings
from dayahead.service.db import users
from dayahead.service.db.base import Base
from dayahead.service.db.models import User
from dayahead.service.main import create_app


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    # _env_file=None: тесты не читают локальный .env
    return Settings(
        _env_file=None,
        database_url=f"sqlite:///{tmp_path / 'test.db'}",
        jwt_secret=SecretStr("test-secret-not-for-production-0123456789"),
    )


@pytest.fixture
def engine(settings: Settings) -> Iterator[Engine]:
    engine = create_engine(settings.database_url)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def db_session(engine: Engine) -> Iterator[Session]:
    with Session(engine, expire_on_commit=False) as session:
        yield session


@pytest.fixture
def app(engine: Engine, settings: Settings) -> FastAPI:
    app = create_app()
    factory = sessionmaker(bind=engine, expire_on_commit=False)

    def override_db() -> Iterator[Session]:
        with factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_settings] = lambda: settings
    return app


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    with TestClient(app) as c:
        yield c


@pytest.fixture
def user(db_session: Session) -> User:
    return users.create(db_session, "tester", hashed_password="!")


@pytest.fixture
def auth_client(app: FastAPI, user: User) -> Iterator[TestClient]:
    app.dependency_overrides[get_current_user] = lambda: user
    with TestClient(app) as c:
        yield c
