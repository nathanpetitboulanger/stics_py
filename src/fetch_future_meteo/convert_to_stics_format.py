"""
Convert future climate CSV to STICS .clim format.

Input:  data/future_climat_raw/future_climate_*.csv
Output: data/meteo_future_stics/{station_name}.{year}  (one file per year)

STICS column order:
  1  station name
  2  year
  3  month
  4  day
  5  julian day
  6  Tmin (°C)
  7  Tmax (°C)
  8  global radiation (MJ m-2 j-1)
  9  Penman PET (mm j-1)
  10 rainfall (mm j-1)
  11 wind (m s-1)
  12 vapour pressure (mbar)
  13 CO2 (ppm)
"""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
INPUT_DIR = ROOT / "data" / "future_climat_raw"
OUTPUT_DIR = ROOT / "data" / "meteo_future_stics"

STICS_COLUMNS = [
    "station_name",
    "year",
    "month",
    "day",
    "julian_day",
    "temperature_2m_min",
    "temperature_2m_max",
    "shortwave_radiation_sum",
    "et0_fao_evapotranspiration",
    "precipitation_sum",
    "wind_speed_10m_mean",
    "vapour_pressure_mbar",
    "co2_ppm",
]

NUMERIC_COLS = STICS_COLUMNS[1:]  # all except station_name
INT_COLS = {"year", "month", "day", "julian_day"}


def format_value(col: str, val) -> str:
    if pd.isna(val):
        return "-999" if col in INT_COLS else "-999.9"
    if col in INT_COLS:
        return str(int(val))
    return f"{val:.1f}"


def convert_csv(csv_path: Path) -> None:
    df = pd.read_csv(csv_path)

    missing = [c for c in STICS_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Missing columns in {csv_path.name}: {missing}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    for year, group in df.groupby("year"):
        station = group["station_name"].iloc[0]
        out_path = OUTPUT_DIR / f"{station}.{year}"

        with out_path.open("w") as fh:
            for _, row in group.iterrows():
                fields = [str(row["station_name"])]
                for col in NUMERIC_COLS:
                    fields.append(format_value(col, row[col]))
                fh.write(" ".join(fields) + " \n")

        print(f"  Written {out_path.name} ({len(group)} rows)")


def main() -> None:
    csv_files = sorted(INPUT_DIR.glob("*.csv"))
    if not csv_files:
        print(f"No CSV files found in {INPUT_DIR}")
        return

    for csv_path in csv_files:
        print(f"Converting {csv_path.name} …")
        convert_csv(csv_path)

    print(f"\nDone. Files written to {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
