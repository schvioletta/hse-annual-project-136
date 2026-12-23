"""Запросы к таблице predictions."""

from collections.abc import Sequence
from datetime import UTC
from datetime import datetime
from datetime import time

from sqlalchemy import ColumnElement
from sqlalchemy import delete
from sqlalchemy import func
from sqlalchemy import select
from sqlalchemy.orm import Session

from service.db.models import Prediction
from service.schemas.history import HistoryFilters
from service.schemas.history import HistoryQuery


def create(
    db: Session,
    *,
    user_id: int,
    model_name: str,
    model_version: str,
    target_start: datetime,
    target_end: datetime,
    n_points: int,
    predictions: list[dict[str, str | float]],
    duration_ms: float,
) -> Prediction:
    record = Prediction(
        user_id=user_id,
        model_name=model_name,
        model_version=model_version,
        target_start=target_start,
        target_end=target_end,
        n_points=n_points,
        predictions=predictions,
        duration_ms=duration_ms,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def _filters(user_id: int, filters: HistoryFilters) -> list[ColumnElement[bool]]:
    conditions = [Prediction.user_id == user_id]
    if filters.date_from:
        start = datetime.combine(filters.date_from, time.min, tzinfo=UTC)
        conditions.append(Prediction.created_at >= start)
    if filters.date_to:
        end = datetime.combine(filters.date_to, time.max, tzinfo=UTC)
        conditions.append(Prediction.created_at <= end)
    if filters.model_name:
        conditions.append(Prediction.model_name == filters.model_name)
    if filters.model_version:
        conditions.append(Prediction.model_version == filters.model_version)
    return conditions


def get_history(db: Session, user_id: int, query: HistoryQuery) -> tuple[int, Sequence[Prediction]]:
    conditions = _filters(user_id, query)
    total = db.scalar(select(func.count(Prediction.id)).where(*conditions)) or 0
    if query.offset >= total:
        return total, []

    stmt = (
        select(Prediction)
        .where(*conditions)
        .order_by(Prediction.created_at.desc(), Prediction.id.desc())
        .limit(query.limit)
        .offset(query.offset)
    )
    return total, db.scalars(stmt).all()


def get_stats_data(db: Session, user_id: int, filters: HistoryFilters) -> tuple[int, list[float]]:
    stmt = select(Prediction.n_points, Prediction.duration_ms).where(*_filters(user_id, filters))
    total_points = 0
    durations = []
    for n_points, duration_ms in db.execute(stmt):
        total_points += n_points
        durations.append(duration_ms)
    return total_points, durations


def delete_history(db: Session, user_id: int, filters: HistoryFilters) -> int:
    stmt = delete(Prediction).where(*_filters(user_id, filters))
    result = db.connection().execute(stmt)
    db.commit()
    return result.rowcount
