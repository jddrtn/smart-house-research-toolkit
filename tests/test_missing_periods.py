from datetime import timedelta

import pandas as pd
import pytest

from smarthouse.analysis import detect_missing_periods


@pytest.mark.parametrize("size", [0, 1, 4])
def test_empty_single_and_regular_series_have_no_gaps(size):
    data = pd.DataFrame({"time": pd.date_range("2025-01-01", periods=size, freq="5min")})
    result = detect_missing_periods(data, "time", "5min")
    assert result.empty
    assert list(result) == ["gap_start", "gap_end", "gap_duration"]


def test_unsorted_observations_with_duplicates_and_multiple_gaps():
    times = pd.date_range("2025-01-01", periods=8, freq="5min", tz="UTC")
    data = pd.DataFrame({"observed": times[[7, 1, 0, 4, 4]]}, index=[3, 2, 1, 0, 0])
    original = data.copy()
    gaps = detect_missing_periods(data, "observed", "5min")
    assert list(gaps.itertuples(index=False, name=None)) == [
        (times[1], times[4], timedelta(minutes=15)),
        (times[4], times[7], timedelta(minutes=15)),
    ]
    pd.testing.assert_frame_equal(data, original)


def test_frequency_is_explicit_and_threshold_is_exclusive():
    data = pd.DataFrame({"time": ["2025-01-01 23:55", "2025-01-02 00:05"]})
    gaps = detect_missing_periods(data, "time", timedelta(minutes=5))
    assert gaps["gap_duration"].tolist() == [timedelta(minutes=10)]
    assert detect_missing_periods(data, "time", "10min").empty


@pytest.mark.parametrize("invalid", [None, "not a timestamp", pd.NaT])
def test_rejects_missing_or_invalid_timestamps(invalid):
    with pytest.raises(ValueError, match="timestamp"):
        detect_missing_periods(pd.DataFrame({"time": [invalid]}), "time", "5min")


@pytest.mark.parametrize("frequency", [None, 5])
def test_requires_a_frequency_with_units(frequency):
    with pytest.raises(TypeError):
        detect_missing_periods(pd.DataFrame({"time": []}), "time", frequency)


@pytest.mark.parametrize("frequency", ["NaT", "0s", "-1h", "invalid"])
def test_rejects_invalid_frequencies(frequency):
    with pytest.raises(ValueError):
        detect_missing_periods(pd.DataFrame({"time": []}), "time", frequency)
