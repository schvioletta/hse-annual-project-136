"""Интерфейс модели для /forward и запасной вариант без файла модели.

Основная модель в services/lasso.py. Если MODEL_PATH не задан, работает NaivePredictor.
Новая модель: класс с теми же полями и методом predict, подключается в api/deps.py:get_predictor.
"""

from collections.abc import Sequence
from datetime import UTC
from datetime import datetime
from datetime import timedelta
from typing import Protocol

from service.schemas.forward import ForecastPoint
from service.schemas.forward import PricePoint


class InsufficientHistoryError(ValueError):
    """В price_history нет цены за нужный час. Маршрут отвечает на это кодом 400."""


class Predictor(Protocol):
    name: str
    version: str

    def predict(
        self, points: Sequence[ForecastPoint], history: Sequence[PricePoint]
    ) -> list[float]:
        """Цена EUR/MWh на каждый час из points, в том же порядке."""
        ...


def price_at(history: Sequence[PricePoint], ts: datetime) -> float:
    """Цена за час ts из истории. Сравнение в UTC."""
    target = ts.astimezone(UTC)
    for p in history:
        if p.timestamp.astimezone(UTC) == target:
            return p.price_eur_mwh
    raise InsufficientHistoryError(f"в price_history нет цены за {ts.isoformat()}")


class NaivePredictor:
    """Заглушка: цена сутки назад (бейзлайн lag_24 из ЧП3)."""

    name = "naive_lag24"
    version = "0.1.0"

    def predict(
        self, points: Sequence[ForecastPoint], history: Sequence[PricePoint]
    ) -> list[float]:
        return [price_at(history, p.timestamp - timedelta(hours=24)) for p in points]
