"""Тесты маршрутов /auth/register, /auth/login и /auth/me.

Все тесты идут через настоящий путь: регистрация пишет в ту же SQLite-базу,
что и тестовый клиент, логин выписывает реальный JWT с тестовым секретом,
/auth/me проверяет его через настоящий get_current_user. Подмены зависимостей
здесь не нужны — так тестируется именно код авторизации, а не заглушки.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from service.db import users

# любая пара, проходящая ограничения UserCreate (3..32 / 8..128 символов)
GOOD_CREDENTIALS = {"username": "alice", "password": "strong-pass-123"}


def test_register_created(client: TestClient) -> None:
    """Успешная регистрация: 201, поля ответа, хеш не утёк в JSON."""
    response = client.post("/auth/register", json=GOOD_CREDENTIALS)
    assert response.status_code == 201
    body = response.json()
    assert body["username"] == "alice"
    assert body["is_active"] is True
    assert "hashed_password" not in body


def test_register_duplicate_username(client: TestClient) -> None:
    """Повторная регистрация с тем же именем — 400."""
    client.post("/auth/register", json=GOOD_CREDENTIALS)
    response = client.post("/auth/register", json=GOOD_CREDENTIALS)
    assert response.status_code == 400


def test_register_parallel_same_username(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Имя заняли между проверкой и записью: 400 от уникального индекса, а не 500."""
    client.post("/auth/register", json=GOOD_CREDENTIALS)
    monkeypatch.setattr(users, "get_by_username", lambda db, username: None)
    response = client.post("/auth/register", json=GOOD_CREDENTIALS)
    assert response.status_code == 400


def test_register_validation(client: TestClient) -> None:
    """Слишком короткие имя и пароль отвергает схема UserCreate — 422."""
    response = client.post("/auth/register", json={"username": "a", "password": "1"})
    assert response.status_code == 422


def test_login_success(client: TestClient) -> None:
    """Логин после регистрации: 200 и непустой токен.

    data=, а не json=: OAuth2PasswordRequestForm читает form-data.
    """
    client.post("/auth/register", json=GOOD_CREDENTIALS)
    response = client.post("/auth/login", data=GOOD_CREDENTIALS)
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert len(body["access_token"]) > 0


def test_login_wrong_password(client: TestClient) -> None:
    """Существующее имя, неверный пароль — 401, а не 400/500."""
    client.post("/auth/register", json=GOOD_CREDENTIALS)
    response = client.post("/auth/login", data={"username": "alice", "password": "wrong-password"})
    assert response.status_code == 401


def test_login_unknown_user(client: TestClient) -> None:
    """Несуществующее имя — тот же 401, что и при неверном пароле."""
    response = client.post(
        "/auth/login", data={"username": "nobody", "password": "strong-pass-123"}
    )
    assert response.status_code == 401


def test_me_with_token(client: TestClient) -> None:
    """Полный цикл: регистрация -> логин -> /auth/me с Bearer-токеном."""
    client.post("/auth/register", json=GOOD_CREDENTIALS)
    login = client.post("/auth/login", data=GOOD_CREDENTIALS)
    token = login.json()["access_token"]
    response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["username"] == "alice"


def test_me_without_token(client: TestClient) -> None:
    """Без заголовка Authorization oauth2_scheme отвечает 401 сам."""
    response = client.get("/auth/me")
    assert response.status_code == 401


def test_me_with_invalid_token(client: TestClient) -> None:
    """Мусор вместо токена — 401: decode_access_token вернул None."""
    response = client.get("/auth/me", headers={"Authorization": "Bearer not-a-token"})
    assert response.status_code == 401


def test_created_user_in_db(client: TestClient, db_session: Session) -> None:
    """Регистрация реально пишет пользователя в базу с настоящим хешем.

    Argon2-хеши начинаются с "$" — проверяем, что в базе не лежит
    пароль в открытом виде.
    """
    client.post("/auth/register", json=GOOD_CREDENTIALS)
    user = users.get_by_username(db_session, "alice")
    assert user is not None
    assert user.is_active is True
    assert user.hashed_password.startswith("$")
