from typing import Annotated

from fastapi import APIRouter
from fastapi import Query
from fastapi import status

from service.api.deps import CurrentUser
from service.api.deps import DbSession
from service.db import predictions
from service.schemas.history import DeleteResponse
from service.schemas.history import HistoryFilters
from service.schemas.history import HistoryItem
from service.schemas.history import HistoryQuery
from service.schemas.history import HistoryResponse
from service.schemas.history import StatsResponse
from service.services.history import get_stats

router = APIRouter(
    tags=["history"],
    responses={status.HTTP_401_UNAUTHORIZED: {"description": "Нет токена или он неверный"}},
)


@router.get("/history", summary="История прогнозов текущего пользователя")
def history(
    db: DbSession, user: CurrentUser, query: Annotated[HistoryQuery, Query()]
) -> HistoryResponse:
    """Сначала последние запросы. total показывает число записей до пагинации."""
    total, rows = predictions.get_history(db, user.id, query)
    return HistoryResponse(
        total=total,
        limit=query.limit,
        offset=query.offset,
        items=[HistoryItem.model_validate(row) for row in rows],
    )


@router.get("/stats", summary="Статистика прогнозов текущего пользователя")
def stats(
    db: DbSession, user: CurrentUser, filters: Annotated[HistoryFilters, Query()]
) -> StatsResponse:
    """Количество запросов и часов прогноза, среднее время расчёта и перцентили в мс."""
    return get_stats(db, user.id, filters)


@router.delete("/history", summary="Удалить свои прогнозы")
def delete_history(
    db: DbSession, user: CurrentUser, filters: Annotated[HistoryFilters, Query()]
) -> DeleteResponse:
    """Без фильтров удаляет всю историю текущего пользователя."""
    deleted = predictions.delete_history(db, user.id, filters)
    return DeleteResponse(deleted=deleted)
