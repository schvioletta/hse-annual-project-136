import numpy as np
import pandas as pd
import pytest

from dayahead.data import TZ
from dayahead.features import FORECASTS
from dayahead.features import TARGET
from dayahead.quality import SOLAR
from dayahead.quality import check_quality
from dayahead.quality import solar_night


@pytest.fixture
def raw():
    """Синтетика: год по часам, солнце колоколом с 6 до 18, остальное константы."""
    idx = pd.date_range("2023-12-31 23:00", "2024-12-31 22:00", freq="h", tz="UTC").tz_convert(TZ)
    df = pd.DataFrame({c: 100.0 for c in FORECASTS}, index=idx)
    df["temperature_forecast_c"] = 10.0
    df[TARGET] = 50.0
    df[SOLAR] = (1000 * np.clip(np.sin((idx.hour - 6) / 12 * np.pi), 0, None)).round(6)
    return df


def count(report, rule, col):
    return report["summary"].loc[(rule, col), "часов"]


def test_clean_data_has_no_findings(raw):
    report = check_quality(raw)
    assert report["summary"]["часов"].sum() == 0
    assert report["by_hour"].empty and report["by_month"].empty


def test_night_from_data(raw):
    night = solar_night(raw)
    assert night[raw.index.hour == 2].all()
    assert not night[raw.index.hour == 12].any()


def test_solar_at_night_counted_by_hour_and_month(raw):
    bad = raw.index[(raw.index.hour == 23) & (raw.index.month == 7)][
        :1
    ]  # больше 5% ячейки уже не считалось бы ночью
    raw.loc[bad, SOLAR] = 200.0
    report = check_quality(raw)
    assert count(report, "солнце ночью > 0", SOLAR) == 1
    assert count(report, "солнце ночью > 1% мощности", SOLAR) == 1
    assert report["by_hour"].loc[("солнце ночью > 0", SOLAR), 23] == 1
    assert report["by_month"].loc[("солнце ночью > 0", SOLAR), 7] == 1


def test_negative_range_spike_nan(raw):
    raw.iloc[100, raw.columns.get_loc("wind_forecast_mwh")] = -5.0
    raw.iloc[200, raw.columns.get_loc("temperature_forecast_c")] = 80.0
    raw.iloc[300, raw.columns.get_loc(TARGET)] = 9999.0
    raw.iloc[400, raw.columns.get_loc("demand_forecast_mwh")] = np.nan
    report = check_quality(raw)
    assert count(report, "отрицательное", "wind_forecast_mwh") == 1
    assert count(report, "вне пределов", "temperature_forecast_c") == 1
    assert count(report, "вне пределов", TARGET) == 1
    assert count(report, "одиночный скачок", TARGET) == 1
    assert count(report, "пропуск", "demand_forecast_mwh") == 1


def test_time_gaps_and_duplicates(raw):
    broken = pd.concat([raw.iloc[:50], raw.iloc[49:60], raw.iloc[70:]])
    report = check_quality(broken)
    assert count(report, "дубль времени", "-") == 1
    assert count(report, "дыра во времени", "-") == 2


def test_report_has_no_raw_rows(raw):
    report = check_quality(raw)
    assert all(not isinstance(t.index, pd.DatetimeIndex) for t in report.values())
