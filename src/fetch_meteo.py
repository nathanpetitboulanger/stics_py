#!/usr/bin/env python3
"""Récupère les données météo journalières depuis l'API Open-Meteo et les sauvegarde en CSV."""

import argparse
import math
import sys
from datetime import date, datetime
from pathlib import Path

import httpx
import pandas as pd

TOULOUSE_LAT = 43.6047
TOULOUSE_LON = 1.4442

DAILY_VARIABLES = [
    "temperature_2m_max",
    "temperature_2m_min",
    "shortwave_radiation_sum",
    "et0_fao_evapotranspiration",
    "precipitation_sum",
    "wind_speed_10m_mean",
    "dew_point_2m_mean",
]

ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"


def compute_vapour_pressure(td_celsius: float) -> float:
    """Pression de vapeur (mbar) à partir du point de rosée (formule de Magnus)."""
    if math.isnan(td_celsius):
        return float("nan")
    return 6.108 * math.exp(17.27 * td_celsius / (td_celsius + 237.3))


def fetch_daily_weather(
    lat: float, lon: float, start_date: str, end_date: str
) -> pd.DataFrame:
    """Interroge l'API Open-Meteo et retourne un DataFrame avec les données journalières."""
    end_dt = datetime.strptime(end_date, "%Y-%m-%d").date()
    today = date.today()

    # Choisir le bon endpoint selon les dates
    if end_dt < today:
        base_url = ARCHIVE_URL
    else:
        base_url = FORECAST_URL

    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start_date,
        "end_date": end_date,
        "daily": ",".join(DAILY_VARIABLES),
        "timezone": "auto",
    }

    print(f"Requête vers {base_url}...", file=sys.stderr)
    resp = httpx.get(base_url, params=params, timeout=30)
    resp.raise_for_status()
    data = resp.json()

    if "daily" not in data:
        reason = data.get("reason", "Réponse inattendue de l'API")
        raise RuntimeError(f"Erreur API Open-Meteo : {reason}")

    daily = data["daily"]
    df = pd.DataFrame({"date": daily["time"]})
    for var in DAILY_VARIABLES:
        df[var] = daily.get(var)

    # Calculer la pression de vapeur depuis le point de rosée
    df["vapour_pressure_mbar"] = df["dew_point_2m_mean"].apply(compute_vapour_pressure)

    # Résumé
    n_days = len(df)
    n_missing = df.isna().sum()
    print(f"{n_days} jours récupérés.", file=sys.stderr)
    missing_cols = n_missing[n_missing > 0]
    if not missing_cols.empty:
        print("Valeurs manquantes :", file=sys.stderr)
        for col, count in missing_cols.items():
            print(f"  {col}: {count}/{n_days}", file=sys.stderr)

    return df


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Télécharge les données météo journalières depuis Open-Meteo."
    )
    current_year = date.today().year
    parser.add_argument("--lat", type=float, default=TOULOUSE_LAT, help="Latitude (défaut: Toulouse)")
    parser.add_argument("--lon", type=float, default=TOULOUSE_LON, help="Longitude (défaut: Toulouse)")
    parser.add_argument("--start-date", default=f"{current_year}-01-01", help="Date de début (YYYY-MM-DD)")
    parser.add_argument("--end-date", default=f"{current_year}-12-31", help="Date de fin (YYYY-MM-DD)")
    parser.add_argument("--station-name", default="Toulouse", help="Nom de la station")
    parser.add_argument("-o", "--output", default=None, help="Chemin du fichier CSV de sortie")
    return parser.parse_args()


def main():
    args = parse_args()

    df = fetch_daily_weather(args.lat, args.lon, args.start_date, args.end_date)
    df.insert(1, "station_name", args.station_name)

    if args.output:
        output_path = Path(args.output)
    else:
        data_dir = Path(__file__).resolve().parent.parent / "data"
        data_dir.mkdir(exist_ok=True)
        output_path = data_dir / f"meteo_raw_{args.station_name}_{args.start_date}_{args.end_date}.csv"

    df.to_csv(output_path, index=False)
    print(f"CSV sauvegardé : {output_path}", file=sys.stderr)


if __name__ == "__main__":
    main()
