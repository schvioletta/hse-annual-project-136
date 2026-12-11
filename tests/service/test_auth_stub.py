"""Закрытый маршрут на заглушке. Блок авторизации заменяет второй тест своими."""

from fastapi.testclient import TestClient


def test_protected_route_requires_token(client: TestClient) -> None:
    r = client.get("/auth/me")
    assert r.status_code == 401
    assert r.headers["www-authenticate"] == "Bearer"


def test_protected_route_with_user(auth_client: TestClient) -> None:
    r = auth_client.get("/auth/me")
    assert r.status_code == 200
    body = r.json()
    assert body["username"] == "tester"
    assert "hashed_password" not in body
