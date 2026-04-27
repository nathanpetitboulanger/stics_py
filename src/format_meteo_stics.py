#!/usr/bin/env python3
"""Convertit un CSV météo en fichiers météo au format STICS."""

import argparse
import sys
from pathlib import Path

import pandas as pd

MISSING_VALUE = -999.9
DEFAULT_CO2 = 421.0


def format_stics_line(
    station: str,
    year: int,
    month: int,
    day: int,
    jday: int,
    tmin: float,
    tmax: float,
    radiation: float,
    pet: float,
    rain: float,
    wind: float,
    vp: float,
    co2: float,
) -> str:
    """Formate une ligne au format météo STICS (13 colonnes, séparées par des espaces)."""
    return (
        f"{station} {year} {month} {day} {jday} "
        f"{tmin:.1f} {tmax:.1f} {radiation:.1f} {pet:.1f} {rain:.1f} "
        f"{wind:.1f} {vp:.1f} {co2:.1f} "
    )


def convert_to_stics(df: pd.DataFrame, station_name: str, co2: float, output_dir: Path):
    """Produit un fichier STICS par année à partir du DataFrame.

    Les dates sont triées et validées afin d'éviter des fichiers météo STICS
    avec doublons ou trous silencieux, difficiles à diagnostiquer ensuite.
    """
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    if df["date"].isna().any():
        n_bad = int(df["date"].isna().sum())
        raise ValueError(f"{n_bad} date(s) invalides dans le CSV météo")
    if df["date"].duplicated().any():
        duplicates = df.loc[df["date"].duplicated(), "date"].dt.strftime("%Y-%m-%d")
        raise ValueError(f"Dates météo dupliquées : {duplicates.head(5).tolist()}")
    df = df.sort_values("date").reset_index(drop=True)
    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.month
    df["day"] = df["date"].dt.day
    df["jday"] = df["date"].dt.dayofyear

    # Colonnes météo avec remplacement des NaN
    meteo_cols = [
        "temperature_2m_min",
        "temperature_2m_max",
        "shortwave_radiation_sum",
        "et0_fao_evapotranspiration",
        "precipitation_sum",
        "wind_speed_10m_mean",
        "vapour_pressure_mbar",
    ]
    for col in meteo_cols:
        if col in df.columns:
            df[col] = df[col].fillna(MISSING_VALUE)
        else:
            df[col] = MISSING_VALUE

    output_dir.mkdir(parents=True, exist_ok=True)
    files_written = []

    for year, group in df.groupby("year"):
        n_days = len(group)
        expected_dates = pd.date_range(group["date"].min(), group["date"].max(), freq="D")
        missing_dates = expected_dates.difference(pd.DatetimeIndex(group["date"]))
        if len(missing_dates) > 0:
            sample = [d.strftime("%Y-%m-%d") for d in missing_dates[:5]]
            raise ValueError(f"Dates manquantes pour {year} : {sample}")
        if n_days < 365:
            raise ValueError(f"{year} n'a que {n_days} jours (année incomplète)")
        if n_days > 366:
            raise ValueError(f"{year} a {n_days} jours (doublons ou période invalide)")

        filename = f"{station_name}.{year}"
        filepath = output_dir / filename
        lines = []

        for _, row in group.iterrows():
            line = format_stics_line(
                station=station_name,
                year=int(row["year"]),
                month=int(row["month"]),
                day=int(row["day"]),
                jday=int(row["jday"]),
                tmin=row["temperature_2m_min"],
                tmax=row["temperature_2m_max"],
                radiation=row["shortwave_radiation_sum"],
                pet=row["et0_fao_evapotranspiration"],
                rain=row["precipitation_sum"],
                wind=row["wind_speed_10m_mean"],
                vp=row["vapour_pressure_mbar"],
                co2=co2,
            )
            lines.append(line)

        filepath.write_text("\n".join(lines) + "\n")
        files_written.append(filepath)
        print(f"  {filepath} ({n_days} jours)", file=sys.stderr)

    return files_written


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Convertit un CSV météo en fichiers au format STICS."
    )
    parser.add_argument("-i", "--input", required=True, help="Chemin du CSV météo")
    parser.add_argument("-o", "--output-dir", default=".", help="Répertoire de sortie pour les fichiers STICS")
    parser.add_argument("--station-name", default=None, help="Nom de station (écrase la valeur du CSV)")
    parser.add_argument("--co2", type=float, default=DEFAULT_CO2, help=f"Concentration CO2 en ppm (défaut: {DEFAULT_CO2})")
    return parser.parse_args()


def main():
    args = parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"Erreur : fichier introuvable : {input_path}", file=sys.stderr)
        sys.exit(1)

    df = pd.read_csv(input_path)

    # Vérifier les colonnes attendues
    required = ["date", "temperature_2m_min", "temperature_2m_max"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        print(f"Erreur : colonnes manquantes dans le CSV : {missing}", file=sys.stderr)
        sys.exit(1)

    station = args.station_name or df.get("station_name", pd.Series(["Toulouse"])).iloc[0]
    station = str(station).replace(" ", "_")

    output_dir = Path(args.output_dir)

    print(f"Conversion vers format STICS (CO2={args.co2} ppm) :", file=sys.stderr)
    files = convert_to_stics(df, station, args.co2, output_dir)

    # Aperçu des premières lignes du premier fichier
    if files:
        print("\nAperçu (3 premières lignes) :", file=sys.stderr)
        first_lines = files[0].read_text().splitlines()[:3]
        for line in first_lines:
            print(f"  {line}", file=sys.stderr)


if __name__ == "__main__":
    main()
