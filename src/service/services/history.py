import numpy as np
from sqlalchemy.orm import Session

from service.db import predictions
from service.schemas.history import DurationStats
from service.schemas.history import HistoryFilters
from service.schemas.history import StatsResponse


def get_stats(db: Session, user_id: int, filters: HistoryFilters) -> StatsResponse:
    total_points, durations = predictions.get_stats_data(db, user_id, filters)
    if not durations:
        return StatsResponse(total=0, total_points=0, duration_ms=None)

    p50, p90, p95, p99 = np.percentile(durations, [50, 90, 95, 99])
    return StatsResponse(
        total=len(durations),
        total_points=total_points,
        duration_ms=DurationStats(
            mean=float(np.mean(durations)), p50=p50, p90=p90, p95=p95, p99=p99
        ),
    )
