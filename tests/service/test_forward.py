"""POST /forward: прогноз, запись в базу, коды ответа. Числа выдуманные."""

from collections.abc import Callable
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from pathlib import Path
from typing import Any

import joblib
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from dayahead.model import make_lasso
from service.api.deps import get_predictor
from service.config import Settings
from service.config import get_settings
from service.db.models import Prediction
from service.db.models import User
from service.schemas.forward import ForwardRequest
from service.services.lasso import build_frame
from service.services.lasso import feature_row

HOUR = timedelta(hours=1)
BUDAPEST_WINTER = timezone(timedelta(hours=1))
FIRST = datetime(2027, 1, 15, 0, tzinfo=BUDAPEST_WINTER)


def make_payload(n_points: int = 24, history_hours: int = 168) -> dict[str, Any]:
    """Сутки прогноза и неделя истории перед ними."""
    points = [
        {
            "timestamp": (FIRST + k * HOUR).isoformat(),
            "demand_forecast_mwh": 5000.0 + k,
            "solar_forecast_mwh": 100.0,
            "wind_forecast_mwh": 200.0,
            "nuclear_forecast_mwh": 1900.0,
            "temperature_forecast_c": 3.0,
            "net_exchange_forecast_mwh": -50.0,
        }
        for k in range(n_points)
    ]
    history = [
        {"timestamp": (FIRST - h * HOUR).isoformat(), "price_eur_mwh": 80.0 + h % 24}
        for h in range(1, history_hours + 1)
    ]
    return {"points": points, "price_history": history}


def test_forward_returns_forecast_and_saves_it(
    auth_client: TestClient, db_session: Session, user: User
) -> None:
    response = auth_client.post("/forward", json=make_payload())

    assert response.status_code == 200
    body = response.json()
    assert body["model_name"] == "naive_lag24"
    assert len(body["predictions"]) == 24
    # заглушка возвращает цену за сутки до часа: для первого часа это FIRST - 24 ч (h=24 -> 80)
    assert body["predictions"][0]["price_eur_mwh"] == 80.0

    rows = db_session.scalars(select(Prediction)).all()
    assert len(rows) == 1
    assert rows[0].id == body["id"]
    assert rows[0].user_id == user.id
    assert rows[0].n_points == 24
    assert len(rows[0].predictions) == 24


def test_forward_without_token_is_401(client: TestClient, db_session: Session) -> None:
    response = client.post("/forward", json=make_payload())

    assert response.status_code == 401
    assert db_session.scalars(select(Prediction)).all() == []


def _off_hour(p: dict[str, Any]) -> None:
    p["points"][0]["timestamp"] = (FIRST + timedelta(minutes=30)).isoformat()


def _gap(p: dict[str, Any]) -> None:
    del p["points"][5]


def _too_many(p: dict[str, Any]) -> None:
    p.update(make_payload(n_points=26))


def _naive_timestamp(p: dict[str, Any]) -> None:
    p["points"][0]["timestamp"] = "2027-01-15T00:00:00"


def _missing_field(p: dict[str, Any]) -> None:
    del p["points"][0]["demand_forecast_mwh"]


def _no_points(p: dict[str, Any]) -> None:
    p["points"] = []


@pytest.mark.parametrize(
    "break_payload",
    [_off_hour, _gap, _too_many, _naive_timestamp, _missing_field, _no_points],
    ids=["не на начало часа", "пропуск часа", "больше 25 часов", "без пояса", "нет поля", "пусто"],
)
def test_forward_invalid_request_is_422(
    auth_client: TestClient,
    db_session: Session,
    break_payload: Callable[[dict[str, Any]], None],
) -> None:
    payload = make_payload()
    break_payload(payload)

    response = auth_client.post("/forward", json=payload)

    assert response.status_code == 422
    assert db_session.scalars(select(Prediction)).all() == []


def test_forward_not_enough_history_is_400(auth_client: TestClient, db_session: Session) -> None:
    payload = make_payload()
    payload["price_history"] = payload["price_history"][:5]  # цен за 24 ч до часов нет

    response = auth_client.post("/forward", json=payload)

    assert response.status_code == 400
    assert "price_history" in response.json()["detail"]
    assert db_session.scalars(select(Prediction)).all() == []


def test_forward_uses_model_from_dependency(
    app: FastAPI, auth_client: TestClient, db_session: Session
) -> None:
    class FixedModel:
        name = "fixed"
        version = "9.9"

        def predict(self, points: Any, history: Any) -> list[float]:
            return [42.0 for _ in points]

    app.dependency_overrides[get_predictor] = FixedModel

    response = auth_client.post("/forward", json=make_payload(n_points=3))

    body = response.json()
    assert response.status_code == 200
    assert [p["price_eur_mwh"] for p in body["predictions"]] == [42.0] * 3
    saved = db_session.scalars(select(Prediction)).one()
    assert (saved.model_name, saved.model_version) == ("fixed", "9.9")


def test_forward_loads_model_file_from_settings(
    app: FastAPI,
    auth_client: TestClient,
    db_session: Session,
    settings: Settings,
    tmp_path: Path,
) -> None:
    """MODEL_PATH из настроек: сервис берёт модель из файла, а не заглушку."""
    payload = make_payload()
    request = ForwardRequest.model_validate(payload)
    prices = {p.timestamp: p.price_eur_mwh for p in request.price_history}
    columns = list(feature_row(request.points[0], prices))
    frame = build_frame(request.points, request.price_history, columns)
    pipeline = make_lasso(columns).fit(frame, [50.0 + i for i in range(len(frame))])
    path = tmp_path / "model.joblib"
    joblib.dump(
        {"name": "lasso_features", "version": "t1", "columns": columns, "pipeline": pipeline},
        path,
    )
    app.dependency_overrides[get_settings] = lambda: settings.model_copy(
        update={"model_path": path}
    )

    response = auth_client.post("/forward", json=payload)

    assert response.status_code == 200
    assert response.json()["model_name"] == "lasso_features"
    assert db_session.scalars(select(Prediction)).one().model_version == "t1"
