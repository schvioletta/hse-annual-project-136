from collections.abc import Iterator

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from dayahead.service.api.deps import get_db


def test_info(client: TestClient) -> None:
    r = client.get("/info")
    assert r.status_code == 200
    body = r.json()
    assert body["service"] == "dayahead"
    assert body["model_name"]
    assert body["target"] == "price_eur_mwh"


def test_health_ok(client: TestClient) -> None:
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "database": "ok"}


def test_health_db_down(app: FastAPI, client: TestClient) -> None:
    class BrokenSession(Session):
        def execute(self, *args: object, **kwargs: object) -> None:  # type: ignore[override]
            raise OperationalError("SELECT 1", {}, Exception("down"))

    def broken_db() -> Iterator[Session]:
        yield BrokenSession()

    app.dependency_overrides[get_db] = broken_db
    r = client.get("/health")
    assert r.status_code == 503
    assert r.json()["database"] == "error"


def test_docs_available(client: TestClient) -> None:
    assert client.get("/docs").status_code == 200
    paths = client.get("/openapi.json").json()["paths"]
    assert {"/info", "/health", "/auth/me"} <= set(paths)
