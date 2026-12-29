"""Utilities for identifying gaps in timestamped observations."""

from datetime import timedelta

import pandas as pd


def detect_missing_periods(
    data: pd.DataFrame,
    timestamp_column: str,
    expected_frequency: str | timedelta,
) -> pd.DataFrame:
    """Report intervals between observations exceeding a fixed sampling period.

    ``gap_start`` and ``gap_end`` are the observations on either side of
    the gap. ``gap_duration`` is the full elapsed time between them. For
    example, two records at 10:00 and 10:15 on a 5-minute cadence give
    a 15-minute gap. No coverage outside the observed range is assumed.

    Timestamps are sorted without modifying ``data``. Duplicate timestamps
    do not create gaps. Missing or invalid timestamps and non-positive or
    invalid durations raise ValueError. Supply a duration such as
    ``"5min"`` or a timedelta; other types raise TypeError.
    """
    if timestamp_column not in data.columns:
        raise ValueError(f"Missing timestamp column: {timestamp_column}")
    if not isinstance(expected_frequency, (str, timedelta)):
        raise TypeError("expected_frequency must be a duration with units")
    frequency = pd.Timedelta(expected_frequency)
    if pd.isna(frequency) or frequency <= pd.Timedelta(0):
        raise ValueError("expected_frequency must be positive")

    timestamps = pd.to_datetime(data[timestamp_column], errors="coerce")
    if timestamps.isna().any():
        raise ValueError(f"Missing or invalid timestamp in {timestamp_column!r}")

    ends = timestamps.sort_values(ignore_index=True)
    durations = ends.diff()
    intervals = pd.DataFrame(
        {"gap_start": ends.shift(), "gap_end": ends, "gap_duration": durations}
    )
    return intervals.loc[durations > frequency].reset_index(drop=True)
