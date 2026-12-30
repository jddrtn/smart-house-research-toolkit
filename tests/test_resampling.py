import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from smarthouse.analysis import resample_timeseries


def _observations():
    return pd.DataFrame(
        {
            "Date & Time": [
                "2025-01-01 11:15",
                "2025-01-01 10:45",
                "2025-01-01 10:00",
                "2025-01-01 13:00",
                "2025-01-01 10:15",
            ],
            "Temperature": [22, 26, 20, 30, 23],
            "Rainfall": [4, 3, 1, 8, 2],
            "Sensor": ["A", "A", "A", "A", "A"],
        }
    )


def _hourly_index():
    return pd.date_range("2025-01-01 10:00", periods=4, freq="1h", name="Date & Time")


def test_resample_mean_sorts_timestamps_and_preserves_input():
    """Hourly means use the observations in each interval without changing the input."""
    data = _observations()
    original = data.copy(deep=True)

    result = resample_timeseries(data, "Date & Time", "1h", "mean")

    expected = pd.DataFrame(
        {
            "Temperature": [23.0, 22.0, float("nan"), 30.0],
            "Rainfall": [2.0, 4.0, float("nan"), 8.0],
        },
        index=_hourly_index(),
    )
    assert_frame_equal(result, expected, check_freq=False)
    assert_frame_equal(data, original)


def test_resample_maximum_uses_requested_frequency():
    """The requested frequency and aggregation determine the result."""
    result = resample_timeseries(_observations(), "Date & Time", "2h", "max")

    expected = pd.DataFrame(
        {"Temperature": [26, 30], "Rainfall": [4, 8]},
        index=pd.date_range(
            "2025-01-01 10:00", periods=2, freq="2h", name="Date & Time"
        ),
    )
    assert_frame_equal(result, expected, check_freq=False)


def test_resample_sum_keeps_empty_intervals_missing():
    """An interval without observations must not be reported as zero rainfall."""
    result = resample_timeseries(_observations(), "Date & Time", "1h", "sum")

    assert result.index.equals(_hourly_index())
    assert result.loc["2025-01-01 10:00", "Rainfall"] == 6
    assert result.loc["2025-01-01 12:00"].isna().all()


@pytest.mark.parametrize(
    "timestamps", [[None, None], ["2025-01-01", "invalid"], ["2025-01-01", None]]
)
def test_resample_rejects_missing_or_invalid_timestamps(timestamps):
    """Missing and invalid timestamps produce a clear error."""
    data = pd.DataFrame({"time": timestamps, "value": [1, 2]})

    with pytest.raises(ValueError, match="timestamps"):
        resample_timeseries(data, "time", "1h", "mean")


def test_resample_rejects_unknown_timestamp_column():
    """A missing timestamp column produces a clear error."""
    with pytest.raises(ValueError):
        resample_timeseries(_observations(), "missing", "1h", "mean")


def test_resample_rejects_invalid_frequency():
    """An invalid frequency is rejected."""
    with pytest.raises(ValueError):
        resample_timeseries(_observations(), "Date & Time", "invalid", "mean")


def test_resample_rejects_unsupported_aggregation():
    """An unsupported aggregation is rejected."""
    with pytest.raises(ValueError):
        resample_timeseries(_observations(), "Date & Time", "1h", "unsupported")
