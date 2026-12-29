from pathlib import Path

import pandas as pd
import pytest

from smarthouse.data import load_weatherlink, parse_weatherlink_timestamps


@pytest.fixture
def weatherlink_csv(tmp_path: Path) -> Path:
    """Create a minimal WeatherLink export matching the real file structure."""
    file_path = tmp_path / "weatherlink.csv"

    # The fixture reproduces WeatherLink's metadata preamble so the test
    # verifies our parser without redistributing the original dataset.
    content = (
        '"DigiTech Smart House"\n'
        '"1/1/25 00:00 : 1 Year"\n'
        '"","DigiTech Smart House"\n'
        '"","AirLink"\n'
        '"",""\n'
        '"Date & Time","AQI","PM 2.5 - ug/m²"\n'
        '"1/1/25 00:00","1,16","1,8"\n'
    )

    file_path.write_text(content, encoding="cp1252")

    return file_path


def test_load_weatherlink_skips_metadata(weatherlink_csv: Path):
    """The WeatherLink metadata preamble should not become dataframe rows."""
    data = load_weatherlink(weatherlink_csv)

    assert list(data.columns) == [
        "Date & Time",
        "AQI",
        "PM 2.5 - ug/m²",
    ]
    assert len(data) == 1


def test_load_weatherlink_rejects_non_weatherlink_file(tmp_path: Path):
    """Files without the expected WeatherLink header should fail clearly."""
    file_path = tmp_path / "invalid.csv"
    file_path.write_text("name,value\nTemperature,20\n", encoding="utf-8")

    with pytest.raises(
        ValueError,
        match="supported WeatherLink export",
    ):
        load_weatherlink(file_path)


def test_load_weatherlink_rejects_missing_file(tmp_path: Path):
    """Missing dataset files should produce an informative error."""
    missing_file = tmp_path / "missing.csv"

    with pytest.raises(FileNotFoundError, match="WeatherLink file not found"):
        load_weatherlink(missing_file)


@pytest.mark.parametrize(
    ("timestamp_format", "expected"),
    [
        ("%d/%m/%y %H:%M", "2024-04-03 12:15"),
        ("%m/%d/%y %H:%M", "2024-03-04 12:15"),
    ],
)
def test_parse_weatherlink_timestamps(tmp_path, timestamp_format, expected):
    path = tmp_path / "2025.csv"
    path.write_text(
        "metadata\n" * 5
        + '"Date & Time","AQI"\n'
        + '"03/04/24 12:15","1,16"\n'
        + '"","2,80"\n',
        encoding="cp1252",
    )
    raw = load_weatherlink(path)
    original = raw.copy()

    parsed = parse_weatherlink_timestamps(raw, timestamp_format=timestamp_format)

    times = parsed["Date & Time"]
    assert pd.api.types.is_datetime64_any_dtype(times)
    assert times.iloc[0] == pd.Timestamp(expected)
    assert times.dt.tz is None
    assert pd.isna(times.iloc[1])
    pd.testing.assert_series_equal(parsed["AQI"], raw["AQI"])
    pd.testing.assert_frame_equal(raw, original)


def test_parse_weatherlink_timestamps_rejects_invalid_date():
    data = pd.DataFrame({"Date & Time": ["31/02/25 12:15"]})
    with pytest.raises(ValueError):
        parse_weatherlink_timestamps(data, timestamp_format="%d/%m/%y %H:%M")
