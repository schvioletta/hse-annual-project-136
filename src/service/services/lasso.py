"""Предиктор на обученной модели Lasso.

Клиент присылает прогнозные факторы и историю цены. Календарь по времени Будапешта, лаги цены
и скользящие признаки сервис считает сам, теми же правилами, что при обучении
(dayahead.model.add_features). Совпадение проверяет tests/service/test_lasso.py.
"""

from collections.abc import Sequence
from datetime import UTC
from datetime import datetime
from datetime import timedelta
from pathlib import Path
from statistics import mean
from statistics import stdev
from typing import Any
from zoneinfo import ZoneInfo

import joblib
import pandas as pd

from service.schemas.forward import ForecastPoint
from service.schemas.forward import PricePoint
from service.services.predictor import InsufficientHistoryError
from service.services.predictor import NaivePredictor
from service.services.predictor import Predictor

BUDAPEST = ZoneInfo("Europe/Budapest")
HOUR = timedelta(hours=1)
WINDOW_HOURS = range(24, 48)  # окно цен с t-47 по t-24: среднее и разброс за сутки


def _price(prices: dict[datetime, float], ts: datetime) -> float:
    try:
        return prices[ts]
    except KeyError:
        raise InsufficientHistoryError(f"в price_history нет цены за {ts.isoformat()}") from None


def feature_row(point: ForecastPoint, prices: dict[datetime, float]) -> dict[str, float]:
    """Все признаки модели для одного часа. prices: цена по времени в UTC."""
    local = point.timestamp.astimezone(BUDAPEST)
    utc = point.timestamp.astimezone(UTC)
    dow = local.weekday()
    is_weekend = int(dow >= 5)
    window = [_price(prices, utc - h * HOUR) for h in WINDOW_HOURS]
    return {
        "demand_forecast_mwh": point.demand_forecast_mwh,
        "solar_forecast_mwh": point.solar_forecast_mwh,
        "wind_forecast_mwh": point.wind_forecast_mwh,
        "nuclear_forecast_mwh": point.nuclear_forecast_mwh,
        "temperature_forecast_c": point.temperature_forecast_c,
        "net_exchange_forecast_mwh": point.net_exchange_forecast_mwh,
        "hour": local.hour,
        "dow": dow,
        "is_weekend": is_weekend,
        "season": local.month % 12 // 3,
        "month": local.month,
        "residual_load": (
            point.demand_forecast_mwh
            - point.solar_forecast_mwh
            - point.wind_forecast_mwh
            - point.nuclear_forecast_mwh
        ),
        "price_lag_24": _price(prices, utc - 24 * HOUR),
        "price_lag_168": _price(prices, utc - 168 * HOUR),
        "price_mean_24h": mean(window),
        "price_std_24h": stdev(window),
        "solar_weekend": point.solar_forecast_mwh * is_weekend,
    }


def build_frame(
    points: Sequence[ForecastPoint], history: Sequence[PricePoint], columns: Sequence[str]
) -> pd.DataFrame:
    """Таблица признаков в порядке столбцов, на которых обучена модель."""
    prices = {p.timestamp.astimezone(UTC): p.price_eur_mwh for p in history}
    rows = [feature_row(p, prices) for p in points]
    return pd.DataFrame(rows)[list(columns)]


class LassoPredictor:
    def __init__(self, pipeline: Any, columns: Sequence[str], name: str, version: str) -> None:
        self.pipeline = pipeline
        self.columns = list(columns)
        self.name = name
        self.version = version

    def predict(
        self, points: Sequence[ForecastPoint], history: Sequence[PricePoint]
    ) -> list[float]:
        frame = build_frame(points, history, self.columns)
        return [float(v) for v in self.pipeline.predict(frame)]


def load_predictor(path: Path | None) -> Predictor:
    """Модель из файла, который сохранил scripts/train_model.py. Без пути работает заглушка."""
    if path is None:
        return NaivePredictor()
    if not path.is_file():
        raise FileNotFoundError(f"MODEL_PATH={path}: файл модели не найден")
    artifact = joblib.load(path)
    return LassoPredictor(
        pipeline=artifact["pipeline"],
        columns=artifact["columns"],
        name=str(artifact["name"]),
        version=str(artifact["version"]),
    )
