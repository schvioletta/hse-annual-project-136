"""Модель для сервиса: Lasso с новыми признаками из ЧП3 (ml/ML.ipynb, разделы 5 и 6).

add_features и make_lasso повторяют код ноутбука. Сервис считает те же признаки сам
(service/services/lasso.py), совпадение проверяет tests/service/test_lasso.py.
"""

from collections.abc import Sequence
from pathlib import Path

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import Lasso
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.preprocessing import StandardScaler

from dayahead.data import DEFAULT_RAW
from dayahead.features import TARGET
from dayahead.metrics import evaluate
from dayahead.split import load_features
from dayahead.split import make_splits

MODEL_NAME = "lasso_features"
MODEL_VERSION = "0.1.0"

# alpha подобран LassoCV на train по скользящему окну (ml/ML.ipynb, раздел 6)
ALPHA = 1.0826
# категории, записанные числами: кодируются one-hot
CALENDAR = ["hour", "dow", "season", "month"]
EXTRA_FEATURES = ["price_mean_24h", "price_std_24h", "solar_weekend"]


def add_features(feat: pd.DataFrame) -> pd.DataFrame:
    """Новые признаки поверх базовых. Только прошлое: окно цен с t-47 по t-24."""
    out = feat.copy()
    window = out["price_lag_24"].rolling(24)
    out["price_mean_24h"] = window.mean()
    out["price_std_24h"] = window.std()
    out["solar_weekend"] = out["solar_forecast_mwh"] * out["is_weekend"]
    return out


def make_lasso(columns: Sequence[str], alpha: float = ALPHA) -> Pipeline:
    """Масштабирование, one-hot календаря и Lasso. is_weekend не берём: он задаётся dow."""
    numeric = [c for c in columns if c not in CALENDAR + ["is_weekend"]]
    pre = ColumnTransformer(
        [
            ("num", StandardScaler(), numeric),
            ("cat", OneHotEncoder(drop="first", sparse_output=False), CALENDAR),
        ]
    )
    return Pipeline([("pre", pre), ("model", Lasso(alpha=alpha, max_iter=100_000))])


def train(
    data_path: str | Path = DEFAULT_RAW,
) -> tuple[dict[str, object], dict[str, dict[str, float]]]:
    """Обучает модель сервиса и считает метрики, как в ЧП3.

    Метрики на validation: модель обучена на train. На test: на train + validation.
    В файл сохраняется модель, обученная на train + validation.
    """
    s = make_splits(add_features(load_features(data_path)))
    columns = list(s.X_train.columns)

    on_val = make_lasso(columns).fit(s.X_train, s.y_train)
    final = make_lasso(columns).fit(s.X_trainval, s.y_trainval)
    metrics = {
        "validation": evaluate(s.y_val, on_val.predict(s.X_val)),
        "test": evaluate(s.y_test, final.predict(s.X_test)),
    }
    artifact: dict[str, object] = {
        "name": MODEL_NAME,
        "version": MODEL_VERSION,
        "target": TARGET,
        "columns": columns,
        "pipeline": final,
        "metrics": metrics,
    }
    return artifact, metrics


def save(artifact: dict[str, object], path: str | Path) -> Path:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(artifact, out)
    return out
