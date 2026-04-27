#!/usr/bin/env python3
"""
Heatmaps des caractéristiques de la culture : année x date de semis.
Variante de heat_map_stress.py centrée sur les résultats agronomiques
(rendement, biomasse, composantes du grain, nutrition azotée).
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
OUTPUT_DIR = _ROOT / "plot" / "heatmaps_culture"
PATTERN = "resultats_semis_soja_*.csv"

# Variables de la culture à tracer (aucun chevauchement avec stress/climat)
CULTURE_VARIABLES = [
    # A. Rendement & biomasse
    "grain_yield_0pct_t_ha",
    "grain_yield_Xpct_t_ha",
    "aerial_biomass_0pct_t_ha",
    "senescent_biomass_t_ha",
    "harvest_index",
    # B. Composantes du grain
    "nb_grains_m2",
    "grain_weight_g",
    "dry_matter_content_pct_FW",
    "plant_density_m2",
    "nb_emerged_leaves",
    # C. Azote & protéines
    "N_crop_kg_ha",
    "N_grains_kg_ha",
    "N_roots_kg_ha",
    "N_content_whole_pct_DM",
    "N_conc_grains_pct_DM",
    "protein_content_pct_DM",
    "N_fertiliser_efficiency",
]


def load_data(data_dir: Path, pattern: str) -> pd.DataFrame:
    """Charge les fichiers CSV et concatène les données.

    Args:
        data_dir: Répertoire contenant les fichiers CSV.
        pattern: Pattern pour matcher les fichiers.

    Returns:
        DataFrame concaténé avec toutes les années.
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

    return df_all


def get_palette(var_name: str) -> str:
    """Retourne la palette adaptée selon la nature de la variable.

    Convention : rouge = mauvais / indésirable, vert = bon / désirable.

    Args:
        var_name: Nom de la variable agronomique.

    Returns:
        Nom de la palette seaborn/matplotlib.
    """
    # "Plus" indésirable : biomasse sénescente, grain trop sec
    if var_name in {"senescent_biomass_t_ha", "dry_matter_content_pct_FW"}:
        return "Reds"

    # Indicateurs physiologiques sans "bon/mauvais" clair
    if var_name in {"N_roots_kg_ha", "nb_emerged_leaves"}:
        return "YlGn"

    # Par défaut : plus = mieux (rendement, biomasse, qualité, azote utile)
    return "RdYlGn"


def get_culture_label(var_name: str) -> str:
    """Retourne le libellé lisible de la variable culture."""
    labels = {
        "grain_yield_0pct_t_ha": "Rendement grain (t/ha, 0% humidité)",
        "grain_yield_Xpct_t_ha": "Rendement grain (t/ha, humidité commerciale)",
        "aerial_biomass_0pct_t_ha": "Biomasse aérienne (t/ha, 0% humidité)",
        "senescent_biomass_t_ha": "Biomasse sénescente (t/ha)",
        "harvest_index": "Indice de récolte",
        "nb_grains_m2": "Nombre de grains / m²",
        "grain_weight_g": "Poids du grain (g)",
        "dry_matter_content_pct_FW": "Teneur en matière sèche du grain (%)",
        "plant_density_m2": "Densité de plantes / m²",
        "nb_emerged_leaves": "Nombre de feuilles émergées",
        "N_crop_kg_ha": "Azote total plante (kg/ha)",
        "N_grains_kg_ha": "Azote des grains (kg/ha)",
        "N_roots_kg_ha": "Azote racinaire (kg/ha)",
        "N_content_whole_pct_DM": "Teneur en N plante entière (% MS)",
        "N_conc_grains_pct_DM": "Concentration N du grain (% MS)",
        "protein_content_pct_DM": "Teneur en protéines (% MS)",
        "N_fertiliser_efficiency": "Efficience agronomique de l'azote",
    }
    return labels.get(var_name, var_name)


def create_heatmap(df: pd.DataFrame, var_col: str, output_path: Path) -> None:
    """Crée une heatmap année x date de semis pour une variable culture."""
    pivot = df.pivot_table(
        index="year", columns="jour_julien", values=var_col, aggfunc="mean"
    )

    full_julian = range(
        int(df["jour_julien"].min()), int(df["jour_julien"].max()) + 1
    )
    pivot = pivot.reindex(columns=full_julian)
    pivot = pivot.interpolate(method="linear", axis=1, limit_direction="both")

    # Années décroissantes -> passé en bas, futur en haut
    pivot = pivot.sort_index(ascending=False)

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
    var_label = get_culture_label(var_col)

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
        f"Heatmap culture : {var_label}\n(Année x Date de semis)",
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

    print(f"\nGénération des {len(CULTURE_VARIABLES)} heatmaps culture...")

    for i, var_col in enumerate(CULTURE_VARIABLES, 1):
        if var_col not in df.columns:
            print(f"⚠ Variable '{var_col}' non trouvée, ignorée")
            continue

        if df[var_col].dropna().empty:
            print(f"⚠ Variable '{var_col}' entièrement vide, ignorée")
            continue

        output_path = OUTPUT_DIR / f"heatmap_{var_col}.png"
        create_heatmap(df, var_col, output_path)
        print(f"  ({i}/{len(CULTURE_VARIABLES)})")

    print(f"\n✓ Toutes les heatmaps ont été sauvegardées dans : {OUTPUT_DIR}")

    years_range = f"{df['year'].min()}-{df['year'].max()}"
    julian_range = f"{df['jour_julien'].min()}-{df['jour_julien'].max()}"
    print("\nRésumé:")
    print(f"  - Période : {years_range}")
    print(f"  - Jours julien : {julian_range}")
    print(
        f"  - Variables traitées : {len([c for c in CULTURE_VARIABLES if c in df.columns])}"
    )


if __name__ == "__main__":
    main()
