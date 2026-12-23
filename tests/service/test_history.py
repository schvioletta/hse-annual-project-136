from datetime import UTC
from datetime import datetime
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from dayahead.features import FORECASTS
from service.db import users
from service.db.models import Prediction
from service.db.models import User

DAY = datetime(2027, 1, 15, tzinfo=UTC)


def add_prediction(
    db: Session,
    user: User,
    created_at: datetime = DAY,
    *,
    model: str = "lasso",
    version: str = "1",
    n_points: int = 1,
    duration_ms: float = 10.0,
) -> int:
    start = DAY + timedelta(days=1)
    row = Prediction(
        user_id=user.id,
        created_at=created_at,
        model_name=model,
        model_version=version,
        target_start=start,
        target_end=start + timedelta(hours=n_points - 1),
        n_points=n_points,
        predictions=[
            {"timestamp": (start + timedelta(hours=i)).isoformat(), "price_eur_mwh": 80.0}
            for i in range(n_points)
        ],
        duration_ms=duration_ms,
    )
    db.add(row)
    db.commit()
    return row.id


def test_forward_appears_in_history(auth_client: TestClient) -> None:
    point = {"timestamp": DAY.isoformat(), **dict.fromkeys(FORECASTS, 100.0)}
    prices = [
        {"timestamp": (DAY - timedelta(hours=h)).isoformat(), "price_eur_mwh": 90.0}
        for h in range(1, 169)
    ]
    response = auth_client.post("/forward", json={"points": [point], "price_history": prices})
    assert response.status_code == 200
    forecast = response.json()

    response = auth_client.get("/history")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    item = body["items"][0]
    assert item["id"] == forecast["id"]
    assert item["predictions"] == forecast["predictions"]
    assert item["target_start"] == item["target_end"] == "2027-01-15T00:00:00Z"
    assert item["n_points"] == 1
    assert item["created_at"].endswith("Z")


def test_history_filters_and_pagination(
    auth_client: TestClient, db_session: Session, user: User
) -> None:
    tomorrow = DAY + timedelta(days=1)
    add_prediction(db_session, user, DAY - timedelta(seconds=1))
    first = add_prediction(db_session, user, DAY)
    second = add_prediction(db_session, user, DAY)
    last = add_prediction(db_session, user, tomorrow - timedelta(microseconds=1))
    add_prediction(db_session, user, tomorrow)
    add_prediction(db_session, user, model="naive")
    add_prediction(db_session, user, version="2")

    params = {
        "date_from": "2027-01-15",
        "date_to": "2027-01-15",
        "model_name": "lasso",
        "model_version": "1",
        "limit": 2,
    }
    page = auth_client.get("/history", params=params).json()
    assert page["total"] == 3
    assert [row["id"] for row in page["items"]] == [last, second]

    page = auth_client.get("/history", params={**params, "offset": 2}).json()
    assert page["total"] == 3
    assert [row["id"] for row in page["items"]] == [first]
    assert auth_client.get("/history", params={**params, "offset": 3}).json()["items"] == []


def test_stats(auth_client: TestClient, db_session: Session, user: User) -> None:
    add_prediction(db_session, user, n_points=24, duration_ms=10)
    add_prediction(db_session, user, n_points=3, duration_ms=30)
    add_prediction(db_session, user, model="naive", duration_ms=100)

    response = auth_client.get("/stats", params={"model_name": "lasso"})
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 2
    assert body["total_points"] == 27
    assert body["duration_ms"] == pytest.approx(
        {"mean": 20, "p50": 20, "p90": 28, "p95": 29, "p99": 29.8}
    )


def test_history_only_for_current_user(
    auth_client: TestClient, db_session: Session, user: User
) -> None:
    other = users.create(db_session, "other", hashed_password="!")
    other_id = add_prediction(db_session, other, duration_ms=100)
    own_id = add_prediction(db_session, user)

    history = auth_client.get("/history").json()
    assert history["total"] == 1
    assert [row["id"] for row in history["items"]] == [own_id]
    stats = auth_client.get("/stats").json()
    assert stats["total"] == stats["total_points"] == 1
    assert stats["duration_ms"]["p95"] == 10

    response = auth_client.delete("/history")
    assert response.status_code == 200
    assert response.json() == {"deleted": 1}
    assert db_session.scalars(select(Prediction.id)).all() == [other_id]
    assert auth_client.get("/history").json()["items"] == []
    assert auth_client.get("/stats").json() == {"total": 0, "total_points": 0, "duration_ms": None}
    assert auth_client.delete("/history").json() == {"deleted": 0}


def test_delete_with_filters(auth_client: TestClient, db_session: Session, user: User) -> None:
    add_prediction(db_session, user)
    keep = add_prediction(db_session, user, DAY + timedelta(days=1))
    params = {"date_to": "2027-01-15"}
    assert auth_client.delete("/history", params=params).json() == {"deleted": 1}
    assert db_session.scalars(select(Prediction.id)).all() == [keep]


@pytest.mark.parametrize(
    ("method", "path"), [("GET", "/history"), ("GET", "/stats"), ("DELETE", "/history")]
)
def test_history_without_token(
    client: TestClient, db_session: Session, user: User, method: str, path: str
) -> None:
    row_id = add_prediction(db_session, user)
    assert client.request(method, path).status_code == 401
    assert db_session.scalars(select(Prediction.id)).all() == [row_id]


@pytest.mark.parametrize("query", ["limit=0", "limit=101", "offset=-1", "date_from=2027-02-30"])
def test_invalid_history_query(auth_client: TestClient, query: str) -> None:
    assert auth_client.get(f"/history?{query}").status_code == 422


@pytest.mark.parametrize("query", ["date_from=2027-01-16&date_to=2027-01-15", "model_nam=lasso"])
def test_invalid_filter_does_not_delete_history(
    auth_client: TestClient, db_session: Session, user: User, query: str
) -> None:
    row_id = add_prediction(db_session, user)
    assert auth_client.delete(f"/history?{query}").status_code == 422
    assert db_session.scalars(select(Prediction.id)).all() == [row_id]
