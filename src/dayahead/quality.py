"""Проверка ошибочных значений в сырых данных.

Отчёт содержит только счётчики и распределение по часам и месяцам, без строк данных.
"""

import pandas as pd

from dayahead.features import TARGET

SOLAR = "solar_forecast_mwh"
NON_NEGATIVE = [
    "demand_forecast_mwh",
    SOLAR,
    "wind_forecast_mwh",
    "nuclear_forecast_mwh",
]
# цена: технические пределы единого рынка Day-Ahead; температура: шире рекордов Венгрии;
# АЭС: выше установленной мощности Пакша (около 2000 МВт) быть не может
LIMITS = {
    TARGET: (-500, 4000),
    "temperature_forecast_c": (-35, 45),
    "nuclear_forecast_mwh": (0, 2100),
}
NIGHT_SHARE = 0.01  # доля от мощности, ниже которой выработку считаем нулевой
SPIKE_IQR = 3


def solar_night(df: pd.DataFrame) -> pd.Series:
    """Часы, когда солнца быть не должно. Ночь определяется по самим данным.

    Ячейка (месяц, час) ночная, если в 95% случаев выработка в ней ниже 1% мощности.
    Мощность оцениваем как квантиль 99.9% ряда.
    """
    cap = df[SOLAR].quantile(0.999)
    keys = [df.index.month, df.index.hour]
    q95 = df[SOLAR].groupby(keys).transform(lambda x: x.quantile(0.95))
    return q95 <= NIGHT_SHARE * cap


def _spikes(col: pd.Series) -> pd.Series:
    """Одиночный выброс: значение отличается от обоих соседей в одну сторону больше чем на 3 IQR."""
    iqr = col.quantile(0.75) - col.quantile(0.25)
    prev, nxt = col.diff(), -col.diff(-1)
    return (prev.abs() > SPIKE_IQR * iqr) & (nxt.abs() > SPIKE_IQR * iqr) & (prev * nxt < 0)


def _flags(df: pd.DataFrame) -> dict[tuple[str, str], pd.Series]:
    flags = {}
    for c in df.columns:
        flags[("пропуск", c)] = df[c].isna()
        flags[("одиночный скачок", c)] = _spikes(df[c])
    for c in NON_NEGATIVE:
        flags[("отрицательное", c)] = df[c] < 0
    for c, (lo, hi) in LIMITS.items():
        flags[("вне пределов", c)] = (df[c] < lo) | (df[c] > hi)
    night = solar_night(df)
    cap = df[SOLAR].quantile(0.999)
    flags[("солнце ночью > 0", SOLAR)] = night & (df[SOLAR] > 0)
    flags[("солнце ночью > 1% мощности", SOLAR)] = night & (df[SOLAR] > NIGHT_SHARE * cap)
    return flags


def check_quality(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Отчёт по правилам. На вход результат load_raw или load_features(clean=False).

    summary: число и доля часов по каждому правилу, плюс дубли и дыры во времени.
    by_hour, by_month: распределение сработавших правил по локальному часу и месяцу.
    """
    flags = pd.DataFrame(_flags(df))
    flags.columns.names = ["правило", "колонка"]
    counts = flags.sum()
    summary = pd.DataFrame({"часов": counts, "доля, %": (100 * counts / len(df)).round(2)})
    step = df.index.to_series().diff().dropna()
    summary.loc[("дубль времени", "-"), :] = [df.index.duplicated().sum(), 0]
    summary.loc[("дыра во времени", "-"), :] = [(step.dt.total_seconds() != 3600).sum(), 0]
    summary["часов"] = summary["часов"].astype(int)

    hit = flags.loc[:, counts > 0]
    by_hour = hit.groupby(df.index.hour).sum().T.rename_axis(columns="час")
    by_month = hit.groupby(df.index.month).sum().T.rename_axis(columns="месяц")
    return {"summary": summary, "by_hour": by_hour, "by_month": by_month}
