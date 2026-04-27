#!/usr/bin/env python3
"""
Heatmaps des indicateurs liés au réchauffement climatique : année x date de semis.
Variante de heat_map_stress.py centrée sur les variables qui devraient évoluer
visiblement avec le climat (jours chauds/froids, gel, demande évaporative,
décalage et raccourcissement du cycle phénologique, accumulation thermique).
"""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

try:
    from color_scales import get_color_range
except ImportError:  # pragma: no cover
    from .color_scales import get_color_range

_ROOT = Path(__file__).resolve().parent.parent.parent
DATA_DIR = _ROOT / "data" / "resultats"
OUTPUT_DIR = _ROOT / "plot" / "heatmaps_climate"
PATTERN = "resultats_semis_soja_*.csv"

# Variables d'indicateurs climatiques à tracer (aucune ne chevauche heat_map_stress.py)
CLIMATE_VARIABLES = [
    # A. Signaux climatiques directs
    "nb_hot_cold_days",
    "frost_damage_before_amf_pct",
    "frost_damage_after_amf_pct",
    # B. Bilan hydrique / demande évaporative
    "cum_etmax_mm",
    "cum_aet_mm",
    "cum_transp_mm",
    "cum_evap_mm",
    "cum_rain_irrig_mm",
    "water_reserve_used_mm",
    # C. Phénologie - décalage et raccourcissement
    "cycle_length_days",
    "date_flo_doy",
    "date_mat_doy",
    "duree_semis_floraison",
    "duree_floraison_maturite",
    # D. Accumulation thermique
    "cumunits_flo",
    "cumunits_mat",
    # E. Croissance
    "growth_rate_mg_m2_j",
    "max_rooting_depth_cm",
]


def load_data(data_dir: Path, pattern: str) -> pd.DataFrame:
    """Charge les fichiers CSV, concatène, filtre les simulations OK et calcule
    les colonnes phénologiques dérivées (jour julien et durées de phases).
    """
    files = sorted(data_dir.glob(pattern))
    if not files:
        raise FileNotFoundError(
            f"Aucun fichier trouvé dans {data_dir} avec le pattern {pattern}"
        )

    frames = []
    for f in files:
        year = int(f.stem.split("_")[-1])
        df = pd.read_csv(f, sep=";")
        df["year"] = year
        frames.append(df)

    df_all = pd.concat(frames, ignore_index=True)
    df_all = df_all[df_all["status"] == "ok"].copy()

    # Conversion des dates phénologiques (format dd/mm/yyyy) -> datetime
    for col in ["date_sowing", "date_flo", "date_mat"]:
        df_all[f"{col}_dt"] = pd.to_datetime(
            df_all[col], dayfirst=True, errors="coerce"
        )

    # Jours juliens (day of year) pour la floraison et la maturité
    df_all["date_flo_doy"] = df_all["date_flo_dt"].dt.dayofyear
    df_all["date_mat_doy"] = df_all["date_mat_dt"].dt.dayofyear

    # Durées des sous-périodes en jours
    df_all["duree_semis_floraison"] = (
        df_all["date_flo_dt"] - df_all["date_sowing_dt"]
    ).dt.days
    df_all["duree_floraison_maturite"] = (
        df_all["date_mat_dt"] - df_all["date_flo_dt"]
    ).dt.days

    return df_all


def get_palette(var_name: str) -> str:
    """Retourne la palette adaptée selon le type d'indicateur climatique."""
    # Stress thermique / gel : plus = pire
    if var_name in {
        "nb_hot_cold_days",
        "frost_damage_before_amf_pct",
        "frost_damage_after_amf_pct",
    }:
        return "Reds"

    # Demande évaporative atmosphérique
    if var_name in {"cum_etmax_mm", "cum_evap_mm"}:
        return "YlOrRd"

    # Eau disponible / consommée par la plante
    if var_name in {
        "cum_aet_mm",
        "cum_transp_mm",
        "cum_rain_irrig_mm",
        "water_reserve_used_mm",
    }:
        return "YlGnBu"

    # Accumulation thermique (degrés-jours)
    if var_name.startswith("cumunits_"):
        return "YlOrRd"

    # Phénologie (dates et durées) et croissance
    return "viridis"


def get_climate_label(var_name: str) -> str:
    """Retourne le libellé lisible pour chaque variable climatique."""
    labels = {
        "nb_hot_cold_days": "Nombre de jours chauds/froids",
        "frost_damage_before_amf_pct": "Dégâts de gel avant AMF (%)",
        "frost_damage_after_amf_pct": "Dégâts de gel après AMF (%)",
        "cum_etmax_mm": "Cumul ETP - demande évaporative (mm)",
        "cum_aet_mm": "Cumul ET réelle (mm)",
        "cum_transp_mm": "Cumul transpiration plante (mm)",
        "cum_evap_mm": "Cumul évaporation sol (mm)",
        "cum_rain_irrig_mm": "Cumul pluie + irrigation (mm)",
        "water_reserve_used_mm": "Réserve hydrique du sol utilisée (mm)",
        "cycle_length_days": "Durée totale du cycle (jours)",
        "date_flo_doy": "Date de floraison (jour julien)",
        "date_mat_doy": "Date de maturité (jour julien)",
        "duree_semis_floraison": "Durée semis -> floraison (jours)",
        "duree_floraison_maturite": "Durée floraison -> maturité (jours)",
        "cumunits_flo": "Degrés-jours cumulés à la floraison",
        "cumunits_mat": "Degrés-jours cumulés à la maturité",
        "growth_rate_mg_m2_j": "Vitesse de croissance (mg/m²/j)",
        "max_rooting_depth_cm": "Profondeur racinaire max (cm)",
    }
    return labels.get(var_name, var_name)


def create_heatmap(df: pd.DataFrame, var_col: str, output_path: Path) -> None:
    """Crée une heatmap année x date de semis pour une variable climatique."""
    pivot = df.pivot_table(
        index="year", columns="jour_julien", values=var_col, aggfunc="mean"
    )

    full_julian = range(
        int(df["jour_julien"].min()), int(df["jour_julien"].max()) + 1
    )
    pivot = pivot.reindex(columns=full_julian)
    pivot = pivot.interpolate(method="linear", axis=1, limit_direction="both")

    df_dates = df[["jour_julien", "date_semis"]].drop_duplicates()
    df_dates["date_semis_dt"] = pd.to_datetime(df_dates["date_semis"], dayfirst=True)
    julian_to_date = {
        int(row["jour_julien"]): row["date_semis_dt"].strftime("%d/%m")
        for _, row in df_dates.iterrows()
    }

    julian_days = list(pivot.columns)
    tick_step = max(1, len(julian_days) // 20)
    tick_positions = julian_days[::tick_step]
    tick_labels = [julian_to_date.get(j, str(j)) for j in tick_positions]

    plt.figure(figsize=(16, 10))

    cmap = get_palette(var_col)
    var_label = get_climate_label(var_col)

    color_range = get_color_range(var_col)
    vmin, vmax = color_range if color_range is not None else (None, None)

    ax = sns.heatmap(
        pivot,
        cmap=cmap,
        vmin=vmin,
        vmax=vmax,
        cbar_kws={"label": var_label},
        xticklabels=False,
        yticklabels=True,
        linewidths=0,
        linecolor=None,
    )

    ax.set_xticks([pivot.columns.get_loc(j) + 0.5 for j in tick_positions])
    ax.set_xticklabels(tick_labels, rotation=45, ha="right")

    plt.title(
        f"Heatmap climat : {var_label}\n(Année x Date de semis)",
        fontsize=14,
        fontweight="bold",
        pad=20,
    )
    plt.xlabel("Date de semis", fontsize=12)
    plt.ylabel("Année", fontsize=12)

    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close()

    print(f"✓ Heatmap créée : {output_path.name}")


def main():
    """Point d'entrée principal."""
    print("Chargement des données...")
    df = load_data(DATA_DIR, PATTERN)
    print(f"✓ Données chargées : {len(df)} lignes sur {df['year'].nunique()} années")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print(f"\nGénération des {len(CLIMATE_VARIABLES)} heatmaps climatiques...")

    for i, var_col in enumerate(CLIMATE_VARIABLES, 1):
        if var_col not in df.columns:
            print(f"⚠ Variable '{var_col}' non trouvée, ignorée")
            continue

        output_path = OUTPUT_DIR / f"heatmap_{var_col}.png"
        create_heatmap(df, var_col, output_path)
        print(f"  ({i}/{len(CLIMATE_VARIABLES)})")

    print(f"\n✓ Toutes les heatmaps ont été sauvegardées dans : {OUTPUT_DIR}")

    years_range = f"{df['year'].min()}-{df['year'].max()}"
    julian_range = f"{df['jour_julien'].min()}-{df['jour_julien'].max()}"
    print("\nRésumé:")
    print(f"  - Période : {years_range}")
    print(f"  - Jours julien : {julian_range}")
    print(
        f"  - Variables traitées : {len([c for c in CLIMATE_VARIABLES if c in df.columns])}"
    )


if __name__ == "__main__":
    main()
