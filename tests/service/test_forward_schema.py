"""Схемы /forward и заглушка модели. Числа выдуманные."""

from datetime import datetime
from datetime import timedelta
from zoneinfo import ZoneInfo

import pytest
from pydantic import ValidationError

from dayahead.service.schemas.forward import ForecastPoint
from dayahead.service.schemas.forward import ForwardRequest
from dayahead.service.schemas.forward import PricePoint
from dayahead.service.services.predictor import InsufficientHistoryError
from dayahead.service.services.predictor import NaivePredictor

TZ = ZoneInfo("Europe/Budapest")
HOUR = timedelta(hours=1)
DAY_START = datetime(2027, 1, 15, tzinfo=TZ)


def point(ts: datetime) -> dict[str, object]:
    return {
        "timestamp": ts.isoformat(),
        "demand_forecast_mwh": 5000.0,
        "solar_forecast_mwh": 0.0,
        "wind_forecast_mwh": 200.0,
        "nuclear_forecast_mwh": 1900.0,
        "temperature_forecast_c": 1.0,
        "net_exchange_forecast_mwh": 1500.0,
    }


def make_payload(n_points: int = 24, history_hours: int = 168) -> dict[str, object]:
    """Сутки прогноза и история до конца предыдущих суток; цена равна номеру часа истории."""
    hist_start = DAY_START - history_hours * HOUR
    return {
        "points": [point(DAY_START + i * HOUR) for i in range(n_points)],
        "price_history": [
            {"timestamp": (hist_start + i * HOUR).isoformat(), "price_eur_mwh": float(i)}
            for i in range(history_hours)
        ],
    }


def test_valid_request() -> None:
    req = ForwardRequest.model_validate(make_payload())
    assert len(req.points) == 24
    assert len(req.price_history) == 168


def test_naive_timestamp_rejected() -> None:
    payload = make_payload(n_points=1)
    payload["points"] = [point(datetime(2027, 1, 15))]
    with pytest.raises(ValidationError):
        ForwardRequest.model_validate(payload)


def test_not_on_the_hour_rejected() -> None:
    with pytest.raises(ValidationError):
        PricePoint.model_validate({"timestamp": "2027-01-15T00:30:00+01:00", "price_eur_mwh": 1.0})


def test_gap_in_points_rejected() -> None:
    payload = make_payload(n_points=1)
    payload["points"] = [point(DAY_START), point(DAY_START + 2 * HOUR)]
    with pytest.raises(ValidationError, match="подряд"):
        ForwardRequest.model_validate(payload)


def test_too_many_points_rejected() -> None:
    with pytest.raises(ValidationError):
        ForwardRequest.model_validate(make_payload(n_points=26))


def test_dst_day_has_25_hours() -> None:
    # 31.10.2027 в Будапеште перевод на зимнее время: локальные сутки длятся 25 часов
    start = datetime(2027, 10, 30, 22, tzinfo=ZoneInfo("UTC"))
    points = [
        ForecastPoint.model_validate(point((start + i * HOUR).astimezone(TZ))) for i in range(25)
    ]
    history = [PricePoint(timestamp=start - 24 * HOUR, price_eur_mwh=1.0)]
    req = ForwardRequest(points=points, price_history=history)
    assert len(req.points) == 25


def test_naive_predictor_returns_price_24h_ago() -> None:
    req = ForwardRequest.model_validate(make_payload())
    preds = NaivePredictor().predict(req.points, req.price_history)
    # история: часы 0..167, сутки назад от первого часа прогноза это час 144
    assert preds == [float(i) for i in range(144, 168)]


def test_naive_predictor_needs_history() -> None:
    req = ForwardRequest.model_validate(make_payload(history_hours=12))
    with pytest.raises(InsufficientHistoryError):
        NaivePredictor().predict(req.points, req.price_history)
