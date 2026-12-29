"""Load WeatherLink data from the DigiTech Smart House Data Pack."""

from pathlib import Path

import pandas as pd

WEATHERLINK_ENCODING = "cp1252"
WEATHERLINK_HEADER_ROWS = 5


def load_weatherlink(file_path: str | Path) -> pd.DataFrame:
    """Load observations from a WeatherLink CSV export.

    WeatherLink files in the DigiTech Smart House Data Pack contain five
    metadata rows before the actual CSV header. They are also encoded using
    Windows-1252 rather than UTF-8.
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"WeatherLink file not found: {path}")

    try:
        data = pd.read_csv(
            path,
            encoding=WEATHERLINK_ENCODING,
            skiprows=WEATHERLINK_HEADER_ROWS,
        )
    except (pd.errors.EmptyDataError, pd.errors.ParserError) as exc:
        raise ValueError(
            "The file does not appear to be a supported WeatherLink export."
        ) from exc

    if "Date & Time" not in data.columns:
        raise ValueError(
            "The file does not appear to be a supported WeatherLink export."
        )

    return data


def parse_weatherlink_timestamps(
    data: pd.DataFrame, *, timestamp_format: str
) -> pd.DataFrame:
    """Return a copy with the WeatherLink Date & Time column parsed.

    Supply the strftime format used by the export so day and month order
    are explicit. Missing times become NaT; invalid dates raise ValueError.
    No timezone or year is inferred from the file's location.
    """
    result = data.copy()
    result["Date & Time"] = pd.to_datetime(
        data["Date & Time"], format=timestamp_format, errors="raise"
    )
    return result
