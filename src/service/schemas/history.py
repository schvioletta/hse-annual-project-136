from datetime import UTC
from datetime import date
from datetime import datetime
from typing import Self

from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field
from pydantic import field_validator
from pydantic import model_validator

from service.schemas.forward import ForwardResponse


class HistoryFilters(BaseModel):
    # Опечатка в фильтре не должна приводить к удалению всей истории.
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    date_from: date | None = Field(None, description="Дата запроса с этого дня включительно, UTC")
    date_to: date | None = Field(None, description="Дата запроса по этот день включительно, UTC")
    model_name: str | None = Field(None, min_length=1, max_length=64)
    model_version: str | None = Field(None, min_length=1, max_length=32)

    @model_validator(mode="after")
    def check_dates(self) -> Self:
        if self.date_from and self.date_to and self.date_from > self.date_to:
            raise ValueError("date_from не может быть позже date_to")
        return self


class HistoryQuery(HistoryFilters):
    limit: int = Field(20, ge=1, le=100)
    offset: int = Field(0, ge=0)


class HistoryItem(ForwardResponse):
    model_config = ConfigDict(from_attributes=True)

    target_start: datetime
    target_end: datetime
    n_points: int
    duration_ms: float

    @field_validator("created_at", "target_start", "target_end")
    @classmethod
    def to_utc(cls, value: datetime) -> datetime:
        # SQLite возвращает время без часового пояса, в таблицу пишем UTC.
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)


class HistoryResponse(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[HistoryItem]


class DurationStats(BaseModel):
    mean: float
    p50: float
    p90: float
    p95: float
    p99: float


class StatsResponse(BaseModel):
    total: int
    total_points: int
    duration_ms: DurationStats | None


class DeleteResponse(BaseModel):
    deleted: int
