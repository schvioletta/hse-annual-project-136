"""Формат запроса и ответа POST /forward.

Клиент присылает прогнозные факторы на нужные часы и историю цены.
Календарь и лаги сервис считает сам.
"""

from collections.abc import Sequence
from datetime import UTC
from datetime import datetime
from datetime import timedelta
from typing import Self

from pydantic import AwareDatetime
from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field
from pydantic import JsonValue
from pydantic import field_validator
from pydantic import model_validator

HOUR = timedelta(hours=1)
# сутки по локальному времени: 25 часов в день перевода на зимнее время
MAX_POINTS = 25
MAX_HISTORY = 24 * 60


def _on_the_hour(ts: datetime) -> datetime:
    if ts.minute or ts.second or ts.microsecond:
        raise ValueError("timestamp должен быть ровно на начало часа")
    return ts


def _check_hourly(stamps: Sequence[datetime], name: str) -> None:
    """Часы идут подряд, без пропусков и повторов. Сравнение в UTC: переживает перевод часов."""
    utc = [ts.astimezone(UTC) for ts in stamps]
    for prev, cur in zip(utc, utc[1:], strict=False):
        if cur - prev != HOUR:
            raise ValueError(f"{name}: часы должны идти подряд с шагом 1 ч")


class ForecastPoint(BaseModel):
    """Один час, на который нужен прогноз цены. Поля те же, что FORECASTS в dayahead.features."""

    timestamp: AwareDatetime = Field(description="Начало часа, обязательно с часовым поясом")
    demand_forecast_mwh: float
    solar_forecast_mwh: float
    wind_forecast_mwh: float
    nuclear_forecast_mwh: float
    temperature_forecast_c: float
    net_exchange_forecast_mwh: float

    _hour = field_validator("timestamp")(_on_the_hour)


class PricePoint(BaseModel):
    """Известная цена за прошедший час."""

    timestamp: AwareDatetime
    price_eur_mwh: float

    _hour = field_validator("timestamp")(_on_the_hour)


def _example_price(ts: datetime, price: float) -> JsonValue:
    return {"timestamp": ts.isoformat(), "price_eur_mwh": price}


# история для примера в Swagger: цена за 168 ч и все часы с 47 по 24 ч до прогноза, числа выдуманные
EXAMPLE_START = datetime.fromisoformat("2027-01-13T01:00:00+01:00")
EXAMPLE_PRICES = [
    *(84.0, 80.5, 78.0, 77.5, 82.0, 96.5, 118.0, 131.5, 127.0, 115.5, 108.0, 104.5),
    *(101.0, 103.5, 109.0, 121.5, 138.0, 146.5, 142.0, 129.5, 116.0, 107.5, 99.0, 91.5),
]
EXAMPLE_HISTORY: list[JsonValue] = [
    _example_price(datetime.fromisoformat("2027-01-08T00:00:00+01:00"), 95.0),
    *(_example_price(EXAMPLE_START + i * HOUR, price) for i, price in enumerate(EXAMPLE_PRICES)),
]


class ForwardRequest(BaseModel):
    points: list[ForecastPoint] = Field(
        min_length=1, max_length=MAX_POINTS, description="Часы прогноза, подряд"
    )
    price_history: list[PricePoint] = Field(
        min_length=1,
        max_length=MAX_HISTORY,
        description=(
            "Цены прошедших часов. Для каждого часа прогноза нужны цены за 24 и 168 ч до него "
            "и за все часы с 47 по 24 ч до него"
        ),
    )

    @model_validator(mode="after")
    def _hourly(self) -> Self:
        _check_hourly([p.timestamp for p in self.points], "points")
        return self

    # пример для Swagger, числа выдуманные
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "points": [
                    {
                        "timestamp": "2027-01-15T00:00:00+01:00",
                        "demand_forecast_mwh": 5100.0,
                        "solar_forecast_mwh": 0.0,
                        "wind_forecast_mwh": 210.0,
                        "nuclear_forecast_mwh": 1900.0,
                        "temperature_forecast_c": -2.5,
                        "net_exchange_forecast_mwh": 1500.0,
                    }
                ],
                "price_history": EXAMPLE_HISTORY,
            }
        }
    )


class PredictionPoint(BaseModel):
    timestamp: AwareDatetime
    price_eur_mwh: float


class ForwardResponse(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    id: int = Field(description="Номер записи в истории прогнозов")
    model_name: str
    model_version: str
    created_at: datetime
    predictions: list[PredictionPoint]
