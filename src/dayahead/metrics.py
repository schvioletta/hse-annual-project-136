"""Метрики качества прогноза цены."""

import numpy as np

PEAK = 300  # EUR/MWh, порог скачка из EDA


def evaluate(y_true, y_pred) -> dict[str, float]:
    """MAE, RMSE, WAPE и MAE отдельно на часах с ценой <= 0 и > 300.

    WAPE = sum|y - y_pred| / sum|y|, доля от 0 до 1 и выше. В знаменателе модуль:
    цена бывает отрицательной. MAPE не считаем: цена бывает нулевой.
    """
    y_true = np.asarray(y_true, dtype=float)
    err = y_true - np.asarray(y_pred, dtype=float)

    def mae(mask) -> float:
        return float(np.abs(err[mask]).mean()) if mask.any() else float("nan")

    denom = np.abs(y_true).sum()
    return {
        "MAE": float(np.abs(err).mean()),
        "RMSE": float(np.sqrt((err**2).mean())),
        "WAPE": float(np.abs(err).sum() / denom) if denom > 0 else float("nan"),
        "MAE_le0": mae(y_true <= 0),
        "MAE_gt300": mae(y_true > PEAK),
    }
