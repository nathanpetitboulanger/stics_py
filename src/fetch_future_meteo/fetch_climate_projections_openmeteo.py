#!/usr/bin/env python3
"""Télécharge les projections climatiques journalières (CMIP6) depuis l'API Open-Meteo
et les sauvegarde en CSV brut dans data/future_climat_raw/.

API utilisée : Open-Meteo Climate Change API
  URL : https://climate-api.open-meteo.com/v1/climate
  Documentation : https://open-meteo.com/en/docs/climate-api
  Couverture temporelle : 1950–2050
  Accès : gratuit, sans clé API
  Modèles : CMIP6 haute résolution (~14–25 km, projet HighResMIP)

Note sur l'ET0 : l'API Climate Change ne fournit PAS et0_fao_evapotranspiration
(contrairement à l'API archive). L'ET0 est donc calculée ici via la formule
complète de Penman-Monteith FAO-56 (Allen et al. 1998).
"""

import argparse
import math
import sys
from pathlib import Path

import httpx
import pandas as pd

# ---------------------------------------------------------------------------
# Coordonnées par défaut : Toulouse (proche station INRAE Auzeville)
# ---------------------------------------------------------------------------
TOULOUSE_LAT = 43.6047
TOULOUSE_LON = 1.4442

CLIMATE_URL = "https://climate-api.open-meteo.com/v1/climate"

# Variables demandées à l'API.
# Note : et0_fao_evapotranspiration n'est PAS disponible dans le Climate API,
# on télécharge donc les variables nécessaires au calcul manuel FAO-56.
DAILY_VARIABLES = [
    "temperature_2m_max",       # Tmax journalière (°C)
    "temperature_2m_min",       # Tmin journalière (°C)
    "shortwave_radiation_sum",  # Rayonnement global incident (MJ m-2 j-1)
    "precipitation_sum",        # Cumul pluie (mm j-1)
    "wind_speed_10m_mean",      # Vent moyen à 10 m (m s-1)
    "relative_humidity_2m_max", # HR max journalière (%) — pour VP et ET0
    "relative_humidity_2m_min", # HR min journalière (%) — pour VP et ET0
]

# ---------------------------------------------------------------------------
# CO2 atmosphérique (ppm) selon le scénario SSP2-4.5 (« milieu de route »).
#
# Source : IPCC AR6 WG1, Annexe II, Table AII.1.2
#   https://www.ipcc.ch/report/ar6/wg1/
# Valeurs clés retenues (concentrations annuelles moyennes) :
#   2020 : 414 ppm (observé)
#   2025 : 422 ppm
#   2030 : 434 ppm
#   2040 : 457 ppm
#   2050 : 478 ppm
#
# Entre ces années, interpolation linéaire — suffisant pour STICS qui
# ne modélise pas de sensibilité fine sub-annuelle au CO2.
# ---------------------------------------------------------------------------
CO2_SSP245_ANCHORS: dict[int, float] = {
    2020: 414.0,
    2025: 422.0,
    2030: 434.0,
    2040: 457.0,
    2050: 478.0,
}

# Modèles CMIP6 disponibles dans l'API Open-Meteo Climate Change.
# Ces modèles haute résolution (~14–25 km) sont issus du projet HighResMIP/CMIP6.
AVAILABLE_MODELS = [
    "CMCC_CM2_VHR4",    # Centre Euro-Méditerranéen, Italie (~25 km)
    "FGOALS_f3_H",      # LASG/IAP, Chine (~25 km)
    "HiRAM_SIT_HR",     # GFDL / Academia Sinica (~25 km)
    "MRI_AGCM3_2_S",    # Météorological Research Institute, Japon (~20 km)
    "EC_Earth3P_HR",    # Consortium européen EC-Earth (~25 km)
    "MPI_ESM1_2_XR",    # Max-Planck-Institut, Allemagne (~25 km)
    "NICAM16_8S",       # Université de Tokyo (~14 km, très haute résolution)
]
DEFAULT_MODEL = "MRI_AGCM3_2_S"


# ---------------------------------------------------------------------------
# Calcul de la pression de vapeur effective
# ---------------------------------------------------------------------------

def compute_vapour_pressure(
    t_max: float, t_min: float, rh_max: float, rh_min: float
) -> float:
    """Pression de vapeur effective (mbar) selon FAO-56 équation 17.

    Méthode : Allen et al. 1998, FAO Irrigation and Drainage Paper No. 56,
    équation 17.

      ea = [e°(Tmin)·RHmax/100 + e°(Tmax)·RHmin/100] / 2

    où e°(T) = 0.6108 · exp(17.27·T / (T+237.3))  [kPa]

    Justification du choix de la méthode :
    - On associe RHmax au moment de Tmin (tôt le matin) et RHmin au moment de
      Tmax (après-midi), ce qui reflète mieux l'asymétrie diurne que la simple
      combinaison T_mean × RH_mean.
    - Cette formulation est recommandée par la FAO quand seules RHmax et RHmin
      sont disponibles (cas des modèles climatiques).

    Retourne la valeur en mbar (1 kPa = 10 mbar).
    Retourne NaN si l'une des entrées est NaN.
    """
    if any(v is None or math.isnan(v) for v in (t_max, t_min, rh_max, rh_min)):
        return float("nan")

    # Pression de vapeur saturante (kPa) à Tmin et Tmax
    e0_tmin = 0.6108 * math.exp(17.27 * t_min / (t_min + 237.3))
    e0_tmax = 0.6108 * math.exp(17.27 * t_max / (t_max + 237.3))

    ea_kpa = (e0_tmin * rh_max / 100.0 + e0_tmax * rh_min / 100.0) / 2.0

    return ea_kpa * 10.0  # kPa → mbar


# ---------------------------------------------------------------------------
# Calcul de l'ET0 Penman-Monteith FAO-56
# ---------------------------------------------------------------------------

# Constante solaire (MJ m-2 min-1)
_GSC = 0.0820
# Constante de Stefan-Boltzmann (MJ m-2 j-1 K-4)
_SIGMA = 4.903e-9
# Albédo de la culture de référence (gazon)
_ALBEDO = 0.23


def compute_et0_penman_monteith(
    t_max: float,
    t_min: float,
    rs: float,
    rh_max: float,
    rh_min: float,
    u10: float,
    julian_day: int,
    latitude_rad: float,
    elevation: float,
) -> float:
    """Évapotranspiration de référence (mm j-1) selon Penman-Monteith FAO-56.

    Référence complète :
      Allen R.G., Pereira L.S., Raes D., Smith M. (1998).
      Crop evapotranspiration — Guidelines for computing crop water requirements.
      FAO Irrigation and Drainage Paper No. 56. FAO, Rome.

    Paramètres
    ----------
    t_max, t_min    : températures min/max (°C)
    rs              : rayonnement solaire incident (MJ m-2 j-1)
    rh_max, rh_min  : humidité relative min/max (%)
    u10             : vitesse du vent à 10 m (m s-1)
    julian_day      : jour julien (1–366)
    latitude_rad    : latitude en radians
    elevation       : altitude du site (m)

    Étapes du calcul
    ----------------
    1. Température moyenne
    2. Conversion vent 10 m → 2 m
    3. Pression atmosphérique → constante psychrométrique
    4. Pressions de vapeur saturante et effective
    5. Pente de la courbe de pression de vapeur saturante
    6. Rayonnement extraterrestre Ra (intégrale sur la journée)
    7. Rayonnement ciel clair Rso
    8. Rayonnement net (ondes courtes et longues)
    9. Formule PM FAO-56 (équation 6)
    """
    if any(v is None or math.isnan(v) for v in (t_max, t_min, rs, rh_max, rh_min, u10)):
        return float("nan")

    # 1. Température moyenne (°C)
    t_mean = (t_max + t_min) / 2.0

    # 2. Conversion de la vitesse du vent de 10 m à 2 m (FAO-56 eq. 47)
    #    u2 = u10 × 4.87 / ln(67.8×10 - 5.42)
    u2 = u10 * 4.87 / math.log(67.8 * 10 - 5.42)

    # 3. Pression atmosphérique en fonction de l'altitude (FAO-56 eq. 7, kPa)
    #    Suppose un gradient de température standard de 0.0065 K/m
    p_atm = 101.3 * ((293.0 - 0.0065 * elevation) / 293.0) ** 5.26

    # Constante psychrométrique γ (kPa °C-1) — FAO-56 eq. 8
    #   γ = cp × P / (ε × λ) ≈ 0.000665 × P
    #   avec cp = 1.013e-3 MJ kg-1 °C-1 (chaleur massique de l'air humide)
    #        ε = 0.622 (rapport masses molaires eau/air)
    #        λ = 2.45 MJ kg-1 (chaleur latente de vaporisation)
    gamma = 0.000665 * p_atm

    # 4a. Pression de vapeur saturante (kPa) — FAO-56 eq. 11–12
    e0_tmax = 0.6108 * math.exp(17.27 * t_max / (t_max + 237.3))
    e0_tmin = 0.6108 * math.exp(17.27 * t_min / (t_min + 237.3))
    es = (e0_tmax + e0_tmin) / 2.0  # FAO-56 eq. 12

    # 4b. Pression de vapeur effective (kPa) — FAO-56 eq. 17
    ea = (e0_tmin * rh_max / 100.0 + e0_tmax * rh_min / 100.0) / 2.0

    # Déficit de pression de vapeur (kPa)
    vpd = es - ea

    # 5. Pente de la courbe de pression de vapeur saturante (kPa °C-1)
    #    FAO-56 eq. 13 : Δ = 4098 × e0(Tmean) / (Tmean + 237.3)²
    e0_tmean = 0.6108 * math.exp(17.27 * t_mean / (t_mean + 237.3))
    delta = 4098.0 * e0_tmean / (t_mean + 237.3) ** 2

    # 6. Rayonnement extraterrestre Ra (MJ m-2 j-1) — FAO-56 eq. 21–23
    #    dr : facteur de correction distance Terre-Soleil (excentricité orbitale)
    dr = 1.0 + 0.033 * math.cos(2 * math.pi / 365.0 * julian_day)
    #    δ : déclinaison solaire (rad)
    delta_sol = 0.409 * math.sin(2 * math.pi / 365.0 * julian_day - 1.39)
    #    ωs : angle horaire au coucher du soleil (rad)
    cos_ws = -math.tan(latitude_rad) * math.tan(delta_sol)
    # Éviter les erreurs numériques aux hautes latitudes (jours/nuits polaires)
    cos_ws = max(-1.0, min(1.0, cos_ws))
    omega_s = math.acos(cos_ws)
    #    Ra : intégrale du rayonnement solaire sur 24h
    ra = (
        (24.0 / math.pi)
        * _GSC
        * dr
        * (
            omega_s * math.sin(latitude_rad) * math.sin(delta_sol)
            + math.cos(latitude_rad) * math.cos(delta_sol) * math.sin(omega_s)
        )
    )

    # 7. Rayonnement ciel clair Rso (MJ m-2 j-1) — FAO-56 eq. 37
    #    Rso = (0.75 + 2e-5 × élévation) × Ra
    rso = (0.75 + 2e-5 * elevation) * ra

    # 8a. Rayonnement net ondes courtes Rns (MJ m-2 j-1) — FAO-56 eq. 38
    #     Rns = (1 - α) × Rs  avec α = 0.23 (albédo gazon de référence)
    rns = (1.0 - _ALBEDO) * rs

    # 8b. Rayonnement net ondes longues Rnl (MJ m-2 j-1) — FAO-56 eq. 39
    #     Rnl = σ × [(Tmax+273.16)⁴ + (Tmin+273.16)⁴]/2 × (0.34 - 0.14√ea)
    #               × (1.35 × Rs/Rso - 0.35)
    #
    #     Terme de Stefan-Boltzmann : rayonnement du corps noir à Tmax et Tmin
    sb_term = _SIGMA * ((t_max + 273.16) ** 4 + (t_min + 273.16) ** 4) / 2.0
    #     Terme d'humidité : correction pour la vapeur d'eau atmosphérique
    humidity_term = 0.34 - 0.14 * math.sqrt(max(ea, 0.0))
    #     Terme de nébulosité : ratio Rs/Rso (borné à 1 pour éviter Rso ≈ 0)
    cloudiness_term = 1.35 * min(rs / rso, 1.0) - 0.35 if rso > 0.0 else 0.0
    rnl = sb_term * humidity_term * cloudiness_term

    # 8c. Rayonnement net total Rn (MJ m-2 j-1)
    rn = rns - rnl

    # 9. Formule de Penman-Monteith FAO-56 (équation 6)
    #    G = 0 pour un calcul journalier (flux de chaleur dans le sol négligeable)
    #
    #    ET0 = [0.408·Δ·(Rn - G) + γ·(900/(T+273))·u2·VPD]
    #          / [Δ + γ·(1 + 0.34·u2)]
    numerator = 0.408 * delta * rn + gamma * (900.0 / (t_mean + 273.0)) * u2 * vpd
    denominator = delta + gamma * (1.0 + 0.34 * u2)

    et0 = numerator / denominator
    return max(et0, 0.0)  # L'ET0 ne peut pas être négative


# ---------------------------------------------------------------------------
# Interpolation CO2
# ---------------------------------------------------------------------------

def get_co2_for_year(year: int) -> float:
    """Retourne la concentration CO2 (ppm) pour une année donnée.

    Interpolation linéaire entre les points d'ancrage SSP2-4.5.
    Hors plage 2020–2050 : valeur de la borne la plus proche (pas d'extrapolation).
    """
    anchors = sorted(CO2_SSP245_ANCHORS.items())
    years = [a[0] for a in anchors]
    values = [a[1] for a in anchors]

    if year <= years[0]:
        return values[0]
    if year >= years[-1]:
        return values[-1]

    for i in range(len(years) - 1):
        if years[i] <= year <= years[i + 1]:
            t = (year - years[i]) / (years[i + 1] - years[i])
            return values[i] + t * (values[i + 1] - values[i])

    return float("nan")


# ---------------------------------------------------------------------------
# Appel API
# ---------------------------------------------------------------------------

def fetch_climate_data(
    lat: float,
    lon: float,
    start_date: str,
    end_date: str,
    models: list[str],
) -> tuple[pd.DataFrame, float]:
    """Interroge l'API Open-Meteo Climate Change et retourne (DataFrame brut, élévation).

    Comportement des clés JSON selon le nombre de modèles :
    - 1 modèle  → clés sans suffixe  : "temperature_2m_max"
    - N modèles → clés avec suffixe  : "temperature_2m_max_MRI_AGCM3_2_S"

    Le DataFrame retourné est au format long : une ligne par (date × modèle).
    """
    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start_date,
        "end_date": end_date,
        "models": ",".join(models),
        "daily": ",".join(DAILY_VARIABLES),
        "timezone": "auto",
    }

    print(
        f"Requête Climate API ({start_date} → {end_date}, "
        f"modèle(s) : {', '.join(models)})...",
        file=sys.stderr,
    )

    # Timeout généreux : la plage 2025–2050 représente ~9 100 jours × N modèles
    resp = httpx.get(CLIMATE_URL, params=params, timeout=120)
    resp.raise_for_status()
    data = resp.json()

    if "daily" not in data:
        reason = data.get("reason", "Réponse inattendue de l'API")
        raise RuntimeError(f"Erreur API Open-Meteo Climate : {reason}")

    daily = data["daily"]
    dates = daily["time"]
    elevation: float = data.get("elevation", 0.0)
    n_days = len(dates)

    frames = []
    for model in models:
        df_model = pd.DataFrame({"date": dates, "model": model})
        for var in DAILY_VARIABLES:
            # Avec plusieurs modèles les clés ont un suffixe "_<model>"
            key_with_suffix = f"{var}_{model}"
            if key_with_suffix in daily:
                df_model[var] = daily[key_with_suffix]
            else:
                # Avec un seul modèle, pas de suffixe
                df_model[var] = daily.get(var)
        frames.append(df_model)

    df = pd.concat(frames, ignore_index=True)
    print(
        f"{n_days} jours × {len(models)} modèle(s) = {len(df)} lignes. "
        f"Élévation : {elevation} m",
        file=sys.stderr,
    )

    # Rapport des valeurs manquantes
    missing = df[DAILY_VARIABLES].isna().sum()
    missing_cols = missing[missing > 0]
    if not missing_cols.empty:
        print("Valeurs manquantes :", file=sys.stderr)
        for col, count in missing_cols.items():
            print(f"  {col}: {count}/{len(df)}", file=sys.stderr)

    return df, elevation


# ---------------------------------------------------------------------------
# Construction du DataFrame de sortie
# ---------------------------------------------------------------------------

def build_output_df(
    df_raw: pd.DataFrame,
    station_name: str,
    lat: float,
    elevation: float,
) -> pd.DataFrame:
    """Enrichit le DataFrame brut pour produire les 13 colonnes STICS + model.

    Transformations appliquées :
      1. Décomposition de la date → year, month, day, julian_day
      2. Calcul de l'ET0 Penman-Monteith FAO-56 (remplace la variable absente)
      3. Calcul de la pression de vapeur effective (mbar) — FAO-56 eq. 17
      4. Ajout du CO2 (ppm) par année selon SSP2-4.5
      5. Ajout du nom de station, réordonnancement des colonnes
    """
    df = df_raw.copy()

    # 1. Décomposition de la date
    dates = pd.to_datetime(df["date"])
    df["year"] = dates.dt.year
    df["month"] = dates.dt.month
    df["day"] = dates.dt.day
    # Jour julien (1 = 1er jan). timetuple().tm_yday gère correctement les
    # années bissextiles (max 366).
    df["julian_day"] = dates.apply(lambda d: d.timetuple().tm_yday)

    # Latitude en radians — nécessaire pour le calcul Ra de Penman-Monteith
    lat_rad = math.radians(lat)

    # 2. ET0 Penman-Monteith FAO-56 (mm j-1)
    #    Calculée manuellement car absente du Climate API.
    #    Voir compute_et0_penman_monteith() pour les détails méthodologiques.
    df["et0_fao_evapotranspiration"] = df.apply(
        lambda row: compute_et0_penman_monteith(
            t_max=row["temperature_2m_max"],
            t_min=row["temperature_2m_min"],
            rs=row["shortwave_radiation_sum"],
            rh_max=row["relative_humidity_2m_max"],
            rh_min=row["relative_humidity_2m_min"],
            u10=row["wind_speed_10m_mean"],
            julian_day=int(row["julian_day"]),
            latitude_rad=lat_rad,
            elevation=elevation,
        ),
        axis=1,
    )

    # 3. Pression de vapeur effective (mbar) — FAO-56 eq. 17
    #    Voir compute_vapour_pressure() pour la justification du choix FAO-56
    #    vs. la méthode T_mean × RH_mean.
    df["vapour_pressure_mbar"] = df.apply(
        lambda row: compute_vapour_pressure(
            row["temperature_2m_max"],
            row["temperature_2m_min"],
            row["relative_humidity_2m_max"],
            row["relative_humidity_2m_min"],
        ),
        axis=1,
    )

    # 4. CO2 par année (ppm, SSP2-4.5, interpolation linéaire)
    df["co2_ppm"] = df["year"].apply(get_co2_for_year)

    # 5. Nom de station (colonne 1 STICS)
    df.insert(0, "station_name", station_name)

    # Sélection et ordre final — aligné sur la convention STICS colonnes 1–13 :
    # station | year | month | day | jday | Tmin | Tmax | radiation |
    # PET     | rain | wind  | VP  | CO2  | model (métadonnée)
    output_cols = [
        "station_name",
        "year",
        "month",
        "day",
        "julian_day",
        "temperature_2m_min",          # col 6 : Tmin (°C)
        "temperature_2m_max",          # col 7 : Tmax (°C)
        "shortwave_radiation_sum",     # col 8 : rayonnement (MJ m-2 j-1)
        "et0_fao_evapotranspiration",  # col 9 : PET Penman (mm j-1, calculée)
        "precipitation_sum",           # col 10 : pluie (mm j-1)
        "wind_speed_10m_mean",         # col 11 : vent (m s-1)
        "vapour_pressure_mbar",        # col 12 : pression de vapeur (mbar)
        "co2_ppm",                     # col 13 : CO2 (ppm, SSP2-4.5)
        "model",                       # métadonnée : modèle CMIP6
    ]
    return df[output_cols]


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Télécharge les projections climatiques journalières CMIP6 depuis "
            "l'API Open-Meteo Climate Change (1950–2050) et sauvegarde en CSV."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"Modèles disponibles : {', '.join(AVAILABLE_MODELS)}",
    )
    parser.add_argument("--lat", type=float, default=TOULOUSE_LAT,
                        help="Latitude (défaut : Toulouse 43.6047)")
    parser.add_argument("--lon", type=float, default=TOULOUSE_LON,
                        help="Longitude (défaut : Toulouse 1.4442)")
    parser.add_argument("--start-date", default="2025-01-01",
                        help="Date de début YYYY-MM-DD (défaut : 2025-01-01)")
    parser.add_argument("--end-date", default="2050-12-31",
                        help="Date de fin YYYY-MM-DD (max API : 2050-12-31)")
    parser.add_argument("--station-name", default="Toulouse",
                        help="Nom de la station (colonne 1 STICS)")
    parser.add_argument(
        "--models",
        default=DEFAULT_MODEL,
        help=(
            f"Modèle(s) CMIP6 séparés par des virgules "
            f"(défaut : {DEFAULT_MODEL}). "
            f"Disponibles : {', '.join(AVAILABLE_MODELS)}"
        ),
    )
    parser.add_argument("-o", "--output", default=None,
                        help="Chemin CSV de sortie (auto si absent)")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    models = [m.strip() for m in args.models.split(",")]

    unknown = [m for m in models if m not in AVAILABLE_MODELS]
    if unknown:
        print(
            f"Modèle(s) inconnu(s) : {unknown}. "
            f"Modèles valides : {AVAILABLE_MODELS}",
            file=sys.stderr,
        )
        sys.exit(1)

    df_raw, elevation = fetch_climate_data(
        args.lat, args.lon, args.start_date, args.end_date, models
    )

    df_out = build_output_df(df_raw, args.station_name, args.lat, elevation)

    if args.output:
        output_path = Path(args.output)
    else:
        out_dir = (
            Path(__file__).resolve().parent.parent.parent
            / "data"
            / "future_climat_raw"
        )
        out_dir.mkdir(parents=True, exist_ok=True)
        models_str = "_".join(models)
        filename = (
            f"future_climate_{args.station_name}_"
            f"{args.start_date}_{args.end_date}_{models_str}.csv"
        )
        output_path = out_dir / filename

    df_out.to_csv(output_path, index=False)
    print(f"CSV sauvegardé : {output_path}  ({len(df_out)} lignes)", file=sys.stderr)


if __name__ == "__main__":
    main()
