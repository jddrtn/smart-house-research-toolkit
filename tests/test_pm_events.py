from datetime import timedelta

import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from smarthouse.air_quality import detect_pm_events


def test_consecutive_readings_above_threshold_form_one_event():
    times = pd.date_range("2025-01-01", periods=5, freq="5min")
    data = pd.DataFrame({"time": times, "PM2.5": [7, 21, 32, 24, 12]})

    events = detect_pm_events(data, "time", "PM2.5", threshold=20)

    expected = pd.DataFrame(
        {
            "event_start": times[[1]],
            "event_end": times[[3]],
            "duration": [times[3] - times[1]],
            "maximum": [32],
        }
    )
    assert_frame_equal(events, expected)


def test_threshold_is_exclusive_and_no_events_still_have_columns():
    times = pd.date_range("2025-01-01", periods=3, freq="min")
    data = pd.DataFrame({"time": times, "PM10": [11, 10, 12]})

    events = detect_pm_events(data, "time", "PM10", threshold=10)

    assert events["event_start"].tolist() == [times[0], times[2]]
    assert events["event_end"].tolist() == [times[0], times[2]]
    assert events["duration"].tolist() == [timedelta(0), timedelta(0)]
    assert events["maximum"].tolist() == [11, 12]

    for samples in (data, data.iloc[:0]):
        empty = detect_pm_events(samples, "time", "PM10", threshold=15)
        assert empty.empty
        assert list(empty.columns) == [
            "event_start",
            "event_end",
            "duration",
            "maximum",
        ]


def test_an_entirely_missing_column_produces_no_events():
    times = pd.date_range("2025-01-01", periods=2, freq="min")
    data = pd.DataFrame({"time": times, "PM10": [None, None]})

    assert detect_pm_events(data, "time", "PM10", threshold=10).empty


@pytest.mark.parametrize("dtype", ["float64", "Float64"])
def test_missing_values_break_events_in_time_order_without_mutating_input(dtype):
    times = pd.date_range("2025-01-01", periods=5, freq="min", tz="Australia/Sydney")
    data = pd.DataFrame(
        {
            "observed": times[[4, 1, 3, 0, 2]],
            "dust": pd.array([31, 32, 40, 30, None], dtype=dtype),
        },
        index=[0, 3, 3, 2, 1],
    )
    original = data.copy(deep=True)

    events = detect_pm_events(data, "observed", "dust", threshold=25)

    assert events["event_start"].tolist() == [times[0], times[3]]
    assert events["event_end"].tolist() == [times[1], times[4]]
    assert events["maximum"].tolist() == [32, 40]
    assert_frame_equal(data, original)


def test_max_gap_is_optional_and_splits_only_longer_gaps():
    times = pd.date_range("2025-01-01", periods=6, freq="5min")
    data = pd.DataFrame({"time": times[[0, 1, 4, 5]], "PM10": [9, 11, 10, 8]})

    combined = detect_pm_events(data, "time", "PM10", threshold=7)
    events = detect_pm_events(
        data, "time", "PM10", threshold=7, max_gap=timedelta(minutes=5)
    )

    assert combined["duration"].tolist() == [timedelta(minutes=25)]
    assert events["event_start"].tolist() == [times[0], times[4]]
    assert events["duration"].tolist() == [timedelta(minutes=5)] * 2
    assert events["maximum"].tolist() == [11, 10]


@pytest.mark.parametrize("second", [pd.NaT, pd.Timestamp("2025-01-01")])
def test_missing_or_duplicate_timestamps_are_ambiguous(second):
    data = pd.DataFrame({"time": [pd.Timestamp("2025-01-01"), second], "PM10": [9, 10]})

    with pytest.raises(ValueError, match="timestamps"):
        detect_pm_events(data, "time", "PM10", threshold=8)


def test_requires_prepared_observations_and_explicit_settings():
    data = pd.DataFrame({"time": [pd.Timestamp("2025-01-01")], "PM10": [3]})

    with pytest.raises(ValueError, match="distinct"):
        detect_pm_events(data, "PM10", "PM10", threshold=2)
    with pytest.raises(TypeError, match="datetime"):
        detect_pm_events(data.astype({"time": str}), "time", "PM10", threshold=2)
    with pytest.raises(TypeError, match="numeric"):
        detect_pm_events(data.astype({"PM10": str}), "time", "PM10", threshold=2)
    with pytest.raises(ValueError, match="finite"):
        detect_pm_events(data.assign(PM10=float("inf")), "time", "PM10", threshold=2)
    with pytest.raises(ValueError, match="threshold"):
        detect_pm_events(data, "time", "PM10", threshold=float("nan"))
    with pytest.raises(ValueError, match="max_gap"):
        detect_pm_events(data, "time", "PM10", threshold=2, max_gap=timedelta(0))
