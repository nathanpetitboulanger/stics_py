from pathlib import Path

import pandas as pd
import pytest

from format_meteo_stics import convert_to_stics


def _base_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "date": pd.date_range("2001-01-01", periods=365, freq="D"),
            "temperature_2m_min": 1.0,
            "temperature_2m_max": 10.0,
            "shortwave_radiation_sum": 12.0,
            "et0_fao_evapotranspiration": 2.0,
            "precipitation_sum": 0.5,
            "wind_speed_10m_mean": 3.0,
            "vapour_pressure_mbar": 8.0,
        }
    )


def test_convert_to_stics_sorts_and_writes_one_file(tmp_path: Path):
    df = _base_df().sample(frac=1, random_state=0).reset_index(drop=True)

    files = convert_to_stics(df, "Station", 421.0, tmp_path)

    assert files == [tmp_path / "Station.2001"]
    lines = files[0].read_text(encoding="utf-8").splitlines()
    assert len(lines) == 365
    assert lines[0].startswith("Station 2001 1 1 1 ")
    assert lines[-1].startswith("Station 2001 12 31 365 ")


def test_convert_to_stics_rejects_duplicate_dates(tmp_path: Path):
    df = _base_df()
    df.loc[1, "date"] = df.loc[0, "date"]

    with pytest.raises(ValueError, match="dupliquées"):
        convert_to_stics(df, "Station", 421.0, tmp_path)


def test_convert_to_stics_rejects_missing_dates(tmp_path: Path):
    df = _base_df().drop(index=10).reset_index(drop=True)

    with pytest.raises(ValueError, match="Dates manquantes"):
        convert_to_stics(df, "Station", 421.0, tmp_path)
