"""Модель Lasso в сервисе: признаки совпадают с обучением, загрузка файла. Числа выдуманные."""

from datetime import UTC
from datetime import timedelta
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest

from dayahead.features import FORECASTS
from dayahead.features import TARGET
from dayahead.features import build_features
from dayahead.model import MODEL_NAME
from dayahead.model import add_features
from dayahead.model import make_lasso
from service.schemas.forward import ForecastPoint
from service.schemas.forward import PricePoint
from service.services.lasso import LassoPredictor
from service.services.lasso import build_frame
from service.services.lasso import load_predictor
from service.services.predictor import InsufficientHistoryError
from service.services.predictor import NaivePredictor

TZ = "Europe/Budapest"


@pytest.fixture(scope="module")
def raw() -> pd.DataFrame:
    """Выдуманный ряд с января по апрель 2027, в нём есть перевод часов 28 марта."""
    rng = np.random.default_rng(0)
    idx = pd.date_range("2027-01-01", "2027-04-30 23:00", freq="h", tz="UTC").tz_convert(TZ)
    df = pd.DataFrame(
        {name: rng.uniform(0, 1000, len(idx)) for name in FORECASTS},
        index=pd.DatetimeIndex(idx, name="timestamp"),
    )
    df[TARGET] = rng.uniform(-20, 200, len(idx))
    return df


@pytest.fixture(scope="module")
def reference(raw: pd.DataFrame) -> pd.DataFrame:
    """Признаки так, как их считает обучение."""
    return add_features(build_features(raw)).dropna()


def _request(
    raw: pd.DataFrame, start: str, n_hours: int
) -> tuple[list[ForecastPoint], list[PricePoint]]:
    first = pd.Timestamp(start, tz="UTC")
    stamps = [first + timedelta(hours=k) for k in range(n_hours)]
    points = [
        ForecastPoint(
            timestamp=ts.to_pydatetime(), **raw.loc[ts.tz_convert(TZ), FORECASTS].to_dict()
        )
        for ts in stamps
    ]
    before = raw.index[raw.index < first.tz_convert(TZ)]
    history = [
        PricePoint(timestamp=ts.to_pydatetime(), price_eur_mwh=float(raw.loc[ts, TARGET]))
        for ts in before
    ]
    return points, history


@pytest.mark.parametrize(
    ("start", "n_hours"),
    [("2027-02-10T23:00", 24), ("2027-03-27T23:00", 23)],
    ids=["обычные сутки", "сутки перевода часов, 23 ч"],
)
def test_service_features_match_training(
    raw: pd.DataFrame, reference: pd.DataFrame, start: str, n_hours: int
) -> None:
    points, history = _request(raw, start, n_hours)
    columns = [c for c in reference.columns if c != TARGET]

    frame = build_frame(points, history, columns)

    expected = reference.loc[[p.timestamp.astimezone(UTC) for p in points], columns]
    np.testing.assert_allclose(frame.to_numpy(float), expected.to_numpy(float), rtol=1e-9)


def test_predictor_matches_pipeline(raw: pd.DataFrame, reference: pd.DataFrame) -> None:
    columns = [c for c in reference.columns if c != TARGET]
    pipeline = make_lasso(columns).fit(reference[columns], reference[TARGET])
    predictor = LassoPredictor(pipeline, columns, MODEL_NAME, "test")
    points, history = _request(raw, "2027-03-10T23:00", 24)

    result = predictor.predict(points, history)

    expected = pipeline.predict(
        reference.loc[[p.timestamp.astimezone(UTC) for p in points], columns]
    )
    assert len(result) == 24
    np.testing.assert_allclose(result, expected, rtol=1e-9)


def test_missing_history_raises(raw: pd.DataFrame, reference: pd.DataFrame) -> None:
    columns = [c for c in reference.columns if c != TARGET]
    points, history = _request(raw, "2027-03-10T23:00", 24)

    with pytest.raises(InsufficientHistoryError):
        build_frame(points, history[-10:], columns)


def test_load_predictor(tmp_path: Path, reference: pd.DataFrame) -> None:
    columns = [c for c in reference.columns if c != TARGET]
    pipeline = make_lasso(columns).fit(reference[columns], reference[TARGET])
    path = tmp_path / "model.joblib"
    joblib.dump(
        {"name": MODEL_NAME, "version": "1.2.3", "columns": columns, "pipeline": pipeline}, path
    )

    predictor = load_predictor(path)

    assert (predictor.name, predictor.version) == (MODEL_NAME, "1.2.3")


def test_load_predictor_without_path_is_stub() -> None:
    assert isinstance(load_predictor(None), NaivePredictor)


def test_load_predictor_missing_file_fails_loudly(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_predictor(tmp_path / "nope.joblib")
