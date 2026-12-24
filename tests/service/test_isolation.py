"""Доступ к чужой истории: два пользователя с настоящими токенами, без подмены зависимостей."""

from datetime import UTC
from datetime import datetime
from datetime import timedelta

from fastapi.testclient import TestClient

from dayahead.features import FORECASTS

HOUR = datetime(2027, 1, 15, tzinfo=UTC)
PAYLOAD = {
    "points": [{"timestamp": HOUR.isoformat(), **dict.fromkeys(FORECASTS, 100.0)}],
    "price_history": [
        {"timestamp": (HOUR - timedelta(hours=h)).isoformat(), "price_eur_mwh": 90.0}
        for h in range(1, 169)
    ],
}


def login(client: TestClient, username: str) -> dict[str, str]:
    credentials = {"username": username, "password": "strong-pass-123"}
    assert client.post("/auth/register", json=credentials).status_code == 201
    response = client.post("/auth/login", data=credentials)
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_user_cannot_see_or_delete_foreign_history(client: TestClient) -> None:
    alice = login(client, "alice")
    bob = login(client, "bob")
    forecast = client.post("/forward", json=PAYLOAD, headers=alice)
    assert forecast.status_code == 200

    # B не видит прогноз A
    assert client.get("/history", headers=bob).json()["total"] == 0
    assert client.get("/stats", headers=bob).json()["total"] == 0

    # DELETE от B ничего не удаляет у A
    response = client.delete("/history", headers=bob)
    assert response.status_code == 200
    assert response.json()["deleted"] == 0
    history = client.get("/history", headers=alice).json()
    assert [item["id"] for item in history["items"]] == [forecast.json()["id"]]

    # сам A свою запись удаляет
    assert client.delete("/history", headers=alice).json()["deleted"] == 1
