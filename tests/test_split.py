import numpy as np
import pandas as pd
import pytest

from dayahead.data import TZ
from dayahead.features import BASE_FEATURES
from dayahead.features import FORECASTS
from dayahead.features import TARGET
from dayahead.features import build_features
from dayahead.features import holiday_flag
from dayahead.features import lag
from dayahead.metrics import evaluate
from dayahead.split import TEST_START
from dayahead.split import VAL_START
from dayahead.split import make_splits
from dayahead.split import time_cv


@pytest.fixture
def raw():
    """Синтетика в формате load_raw: два года по часам, цена равна номеру строки."""
    idx = pd.date_range("2023-12-31 23:00", "2025-12-31 22:00", freq="h", tz="UTC").tz_convert(TZ)
    df = pd.DataFrame({c: 1.0 for c in FORECASTS}, index=idx)
    df[TARGET] = np.arange(len(df), dtype=float)
    return df


def test_lags_use_only_past(raw):
    feat = build_features(raw).dropna()
    assert (feat[TARGET] - feat["price_lag_24"] == 24).all()
    assert (feat[TARGET] - feat["price_lag_168"] == 168).all()


def test_short_lag_rejected(raw):
    with pytest.raises(ValueError):
        lag(raw[TARGET], 23)


def test_splits_ordered_and_complete(raw):
    s = make_splits(build_features(raw))
    assert list(s.X_train.columns) == BASE_FEATURES
    assert s.X_train.index.max() < VAL_START <= s.X_val.index.min()
    assert s.X_val.index.max() < TEST_START <= s.X_test.index.min()
    # validation и test без потерь строк: 181 и 184 суток
    assert len(s.X_val) == 181 * 24 - 1  # переход на летнее время
    assert len(s.X_test) == 184 * 24 + 1  # переход на зимнее время
    assert not s.X_train.isna().any().any()


def test_trainval_is_train_plus_validation(raw):
    s = make_splits(build_features(raw))
    assert len(s.X_trainval) == len(s.X_train) + len(s.X_val)
    assert s.X_trainval.index.equals(s.y_trainval.index)
    assert s.X_trainval.index.is_monotonic_increasing
    assert s.X_trainval.index.max() < TEST_START


def test_time_cv_expanding_and_ordered(raw):
    s = make_splits(build_features(raw))
    folds = time_cv(s.X_trainval, n_splits=4)
    assert len(folds) == 4
    prev = 0
    for tr, va in folds:
        assert tr[0] == 0 and len(tr) > prev  # окно расширяется от начала
        assert va[0] == tr[-1] + 1  # validation сразу после train
        assert s.X_trainval.index[va].max() < TEST_START
        prev = len(tr)


def test_time_cv_rejects_test(raw):
    s = make_splits(build_features(raw))
    with pytest.raises(ValueError):
        time_cv(pd.concat([s.X_trainval, s.X_test]))
    with pytest.raises(ValueError):
        time_cv(s.X_train.iloc[::-1])


def test_nan_in_validation_is_error(raw):
    feat = build_features(raw)
    feat["far_lag"] = feat[TARGET].shift(24 * 400)
    with pytest.raises(ValueError):
        make_splits(feat)


def test_holiday_not_in_features(raw):
    assert "is_holiday" not in build_features(raw).columns
    flag = holiday_flag(raw.index)
    assert flag.loc["2024-03-15"].all()  # национальный праздник Венгрии
    assert not flag.loc["2024-03-14"].any()


def test_season_by_local_date(raw):
    season = build_features(raw)["season"]
    assert (season.loc["2024-12-01":"2025-02-28"] == 0).all()
    assert (season.loc["2024-03-01":"2024-05-31"] == 1).all()
    assert (season.loc["2024-06-01":"2024-08-31"] == 2).all()
    assert (season.loc["2024-09-01":"2024-11-30"] == 3).all()
    # 31.12 23:00 UTC это уже 1 января по Будапешту
    assert season.iloc[0] == 0 and raw.index[0].month == 1


def test_month_by_local_date(raw):
    month = build_features(raw)["month"]
    assert month.between(1, 12).all()
    assert (month.loc["2024-07-01":"2024-07-31"] == 7).all()
    # 31.12 23:00 UTC это уже 1 января по Будапешту
    assert month.iloc[0] == 1 and month.iloc[-1] == 12


def test_evaluate():
    m = evaluate([-10, 0, 100, 400], [0, 0, 110, 380])
    assert m["MAE"] == 10
    assert m["RMSE"] == pytest.approx(np.sqrt(150))
    # знаменатель по модулю: 10 + 0 + 100 + 400, отрицательная цена его не уменьшает
    assert m["WAPE"] == pytest.approx(40 / 510)
    assert m["MAE_le0"] == 5
    assert m["MAE_gt300"] == 20
    assert np.isnan(evaluate([1, 2], [1, 2])["MAE_gt300"])
    assert np.isnan(evaluate([0, 0], [1, 2])["WAPE"])
