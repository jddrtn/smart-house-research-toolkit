"""Identify periods of elevated particulate matter in prepared observations."""

from datetime import timedelta
from math import isfinite
from numbers import Real

import numpy as np
import pandas as pd
from pandas.api.types import is_datetime64_any_dtype, is_float_dtype, is_integer_dtype


def detect_pm_events(
    data: pd.DataFrame,
    timestamp_column: str,
    measurement_column: str,
    threshold: float,
    *,
    max_gap: timedelta | None = None,
) -> pd.DataFrame:
    """Group consecutive readings strictly above a caller-supplied threshold.

    Supply one series with unique, non-missing datetime timestamps and finite
    numeric concentrations in the same units as the threshold. Readings are
    ordered by time without modifying the input dataframe.

    Missing measurements and readings at or below the threshold end a run.
    By default, consecutive rows can be any time apart. Supply a positive
    ``max_gap`` to split a run when the time between readings exceeds it.

    Return one row per event with ``event_start``, ``event_end``, ``duration``
    and ``maximum``. Duration is the elapsed time between the first and last
    elevated readings, so a single observation has zero duration.
    """
    if (
        isinstance(threshold, bool)
        or not isinstance(threshold, Real)
        or not isfinite(threshold)
    ):
        raise ValueError("threshold must be a finite number.")
    if max_gap is not None and (
        not isinstance(max_gap, timedelta) or max_gap <= timedelta(0)
    ):
        raise ValueError("max_gap must be a positive timedelta.")

    samples = data[[timestamp_column, measurement_column]].reset_index(drop=True)
    if not samples.columns.is_unique:
        raise ValueError("Choose two distinct, unambiguous columns.")
    if not is_datetime64_any_dtype(samples[timestamp_column]):
        raise TypeError("The timestamp column must have a datetime dtype.")
    values = samples[measurement_column]
    if not (is_integer_dtype(values) or is_float_dtype(values)):
        if values.notna().any():
            raise TypeError("The measurement column must be numeric.")
        # An entirely missing column can have object dtype.
        samples[measurement_column] = float("nan")
    if np.isinf(samples[measurement_column]).any():
        raise ValueError("Measurements must be finite or missing.")

    samples = samples.sort_values(timestamp_column)
    times = samples[timestamp_column]
    if times.isna().any() or not times.is_unique:
        raise ValueError("Missing or duplicate timestamps are ambiguous.")

    elevated = samples[measurement_column].gt(threshold).fillna(False)
    breaks = ~elevated
    if max_gap is not None:
        breaks |= times.diff().gt(max_gap)
    groups = breaks.cumsum()

    events = (
        samples.loc[elevated]
        .groupby(groups[elevated], sort=False)
        .agg(
            event_start=(timestamp_column, "first"),
            event_end=(timestamp_column, "last"),
            maximum=(measurement_column, "max"),
        )
        .reset_index(drop=True)
    )
    events.insert(2, "duration", events["event_end"] - events["event_start"])
    return events
