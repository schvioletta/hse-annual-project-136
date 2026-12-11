from fastapi import APIRouter
from fastapi import Response
from fastapi import status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from dayahead.features import TARGET
from dayahead.service import __version__
from dayahead.service.api.deps import DbSession
from dayahead.service.api.deps import ModelDep
from dayahead.service.schemas.forward import MAX_POINTS
from dayahead.service.schemas.system import HealthResponse
from dayahead.service.schemas.system import InfoResponse

router = APIRouter(tags=["system"])

DESCRIPTION = (
    "Прогноз почасовых цен рынка электроэнергии Day-Ahead на следующие сутки. "
    "POST /forward принимает прогнозные факторы и историю цены, возвращает цены по часам."
)


@router.get("/info", summary="Назначение сервиса и модель")
def info(predictor: ModelDep) -> InfoResponse:
    return InfoResponse(
        service="dayahead",
        version=__version__,
        description=DESCRIPTION,
        model_name=predictor.name,
        model_version=predictor.version,
        target=TARGET,
        max_points=MAX_POINTS,
    )


@router.get(
    "/health",
    summary="Сервис и база доступны",
    responses={503: {"model": HealthResponse, "description": "База недоступна"}},
)
def health(db: DbSession, response: Response) -> HealthResponse:
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return HealthResponse(status="error", database="error")
    return HealthResponse(status="ok", database="ok")
