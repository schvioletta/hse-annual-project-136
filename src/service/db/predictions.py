"""Запросы к таблице predictions.

Запись одного прогноза сделана блоком прогноза, чтобы /forward можно было проверить.
Запросы на чтение и удаление (история, статистика) добавляет блок истории.
"""

from datetime import datetime

from sqlalchemy.orm import Session

from service.db.models import Prediction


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
