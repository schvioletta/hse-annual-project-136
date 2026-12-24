from fastapi import APIRouter
from fastapi import HTTPException
from fastapi import status

from service.api.deps import CurrentUser
from service.api.deps import DbSession
from service.api.deps import ModelDep
from service.schemas.forward import ForwardRequest
from service.schemas.forward import ForwardResponse
from service.services.forward import make_forecast
from service.services.predictor import InsufficientHistoryError

router = APIRouter(tags=["forward"])


@router.post(
    "/forward",
    summary="Прогноз цены на часы следующих суток",
    responses={
        status.HTTP_400_BAD_REQUEST: {"description": "В price_history не хватает цен"},
        status.HTTP_401_UNAUTHORIZED: {"description": "Нет токена или он неверный"},
    },
)
def forward(
    body: ForwardRequest, db: DbSession, user: CurrentUser, predictor: ModelDep
) -> ForwardResponse:
    """Принимает прогнозные факторы и историю цены, возвращает цену на каждый час
    и записывает прогноз в базу."""
    try:
        return make_forecast(db, user, predictor, body)
    except InsufficientHistoryError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
