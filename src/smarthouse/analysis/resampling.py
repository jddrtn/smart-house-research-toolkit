"""Resample time-stamped sensor measurements."""

import pandas as pd


def resample_timeseries(
    data: pd.DataFrame,
    timestamp_column: str,
    frequency: str,
    aggregation: str,
) -> pd.DataFrame:
    """Group numeric measurements by time and return a new, time-indexed frame.

    Pass a pandas frequency such as "1h" or "1D" and one of "mean", "median",
    "min", "max" or "sum". Empty intervals stay missing even for sums.
    Timestamps must be datetime values or parseable strings. Parse numeric
    epochs with an explicit unit before calling this function.
    """
    if timestamp_column not in data.columns:
        raise ValueError(f"Timestamp column not found: {timestamp_column}")
    if aggregation not in ("mean", "median", "min", "max", "sum"):
        raise ValueError(f"Unsupported aggregation: {aggregation}")

    values = data[timestamp_column]
    if pd.api.types.is_numeric_dtype(values):
        raise ValueError("Convert numeric timestamps to datetimes with an explicit unit")
    try:
        timestamps = pd.to_datetime(values, errors="raise")
    except (ValueError, TypeError, OverflowError) as exc:
        raise ValueError(f"Invalid timestamps in {timestamp_column}") from exc
    if timestamps.isna().any():
        raise ValueError(f"Missing timestamps in {timestamp_column}")
    if not pd.api.types.is_datetime64_any_dtype(timestamps):
        raise ValueError("Timestamps must use a consistent time zone")

    measurements = data.drop(columns=timestamp_column).select_dtypes(include="number")
    if measurements.columns.empty:
        raise ValueError("No numeric measurement columns to resample")
    groups = measurements.set_index(timestamps).resample(frequency)
    if aggregation == "sum":
        return groups.sum(min_count=1)
    return groups.aggregate(aggregation)
