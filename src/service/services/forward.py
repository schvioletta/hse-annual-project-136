"""Сценарий POST /forward: посчитать прогноз и записать его в историю."""

import time
from datetime import UTC

from sqlalchemy.orm import Session

from service.db import predictions
from service.db.models import User
from service.schemas.forward import ForwardRequest
from service.schemas.forward import ForwardResponse
from service.schemas.forward import PredictionPoint
from service.services.predictor import Predictor


def make_forecast(
    db: Session, user: User, predictor: Predictor, request: ForwardRequest
) -> ForwardResponse:
    """Прогноз по запросу. Если в истории не хватает цен, InsufficientHistoryError.

    duration_ms это время расчёта прогноза, без записи в базу.
    """
    started = time.perf_counter()
    prices = predictor.predict(request.points, request.price_history)
    duration_ms = (time.perf_counter() - started) * 1000

    items = [
        PredictionPoint(timestamp=p.timestamp, price_eur_mwh=price)
        for p, price in zip(request.points, prices, strict=True)
    ]
    record = predictions.create(
        db,
        user_id=user.id,
        model_name=predictor.name,
        model_version=predictor.version,
        target_start=request.points[0].timestamp.astimezone(UTC),
        target_end=request.points[-1].timestamp.astimezone(UTC),
        n_points=len(items),
        predictions=[
            {"timestamp": i.timestamp.astimezone(UTC).isoformat(), "price_eur_mwh": i.price_eur_mwh}
            for i in items
        ],
        duration_ms=duration_ms,
    )
    return ForwardResponse(
        id=record.id,
        model_name=record.model_name,
        model_version=record.model_version,
        created_at=record.created_at,
        predictions=items,
    )
