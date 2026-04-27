#!/usr/bin/env python3
"""
Heatmaps des variables de stress soja : année x date de semis.
Génère des heatmaps pour tous les types de stress (végétatif et reproductif).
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
OUTPUT_DIR = _ROOT / "plot" / "heatmaps_stress"
PATTERN = "resultats_semis_soja_*.csv"

# Variables de stress à traiter
STRESS_VARIABLES = [
    # Phase végétative
    "stress_veg_swfac",
    "stress_veg_turfac",
    "stress_veg_inns",
    "stress_veg_tcult_tair",
    "stress_veg_exofac",
    "stress_veg_etr_etm",
    "stress_veg_etm_etr",
    # Phase reproductive
    "stress_rep_swfac",
    "stress_rep_turfac",
    "stress_rep_inns",
    "stress_rep_tcult_tair",
    "stress_rep_exofac",
    "stress_rep_etr_etm",
    "stress_rep_etm_etr",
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

    # Ne garder que les simulations qui ont fonctionné
    df_all = df_all[df_all["status"] == "ok"].copy()

    return df_all


def get_palette(stress_name: str) -> str:
    """Retourne la palette adaptée selon le type de stress.

    Convention : rouge = mauvais pour la culture, vert = bon.

    Args:
        stress_name: Nom de la variable de stress.

    Returns:
        Nom de la palette seaborn/matplotlib.
    """
    # Indices [0..1] où 1 = pas de stress, 0 = stress fort
    if any(x in stress_name for x in ["swfac", "turfac", "inns", "exofac", "etr_etm"]):
        return "RdYlGn"  # bas=rouge (stress) -> haut=vert (ok)

    # Ratios/écarts où les valeurs hautes = stress (etm_etr >= 1, tcult_tair > 0)
    if "etm_etr" in stress_name or "tcult_tair" in stress_name:
        return "RdYlGn_r"  # bas=vert (ok) -> haut=rouge (stress)

    return "RdYlGn"


def get_stress_label(stress_name: str) -> str:
    """Retourne le libellé lisible du stress.

    Args:
        stress_name: Nom de la variable de stress.

    Returns:
        Libellé formaté.
    """
    labels = {
        "swfac": "Stress eau (SWFAC)",
        "turfac": "Stress turgor (TURFAC)",
        "inns": "Stress azote (INNS)",
        "tcult_tair": "Stress thermique (Tc-Tair)",
        "exofac": "Stress exogène (EXOFAC)",
        "etr_etm": "Ratio ETR/ETM",
        "etm_etr": "Ratio ETM/ETR",
    }

    for key, label in labels.items():
        if key in stress_name:
            phase = "Végétatif" if "veg" in stress_name else "Reproductif"
            return f"{label} - Phase {phase}"

    return stress_name


def create_heatmap(df: pd.DataFrame, stress_col: str, output_path: Path) -> None:
    """Crée une heatmap pour une variable de stress.

    Args:
        df: DataFrame avec les données.
        stress_col: Nom de la colonne de stress.
        output_path: Chemin pour sauvegarder l'image.
    """
    # Pivot direct depuis le long-format (une cellule manquante reste NaN)
    pivot = df.pivot_table(
        index="year", columns="jour_julien", values=stress_col, aggfunc="mean"
    )

    # Réindexer sur la grille complète de jours juliens pour exposer tous les trous
    full_julian = range(
        int(df["jour_julien"].min()), int(df["jour_julien"].max()) + 1
    )
    pivot = pivot.reindex(columns=full_julian)

    # Interpolation linéaire par année (le long de l'axe jour_julien)
    pivot = pivot.interpolate(method="linear", axis=1, limit_direction="both")

    # Années décroissantes -> passé en bas, futur en haut
    pivot = pivot.sort_index(ascending=False)

    # Créer le mapping jour julien -> date pour les labels
    df_dates = df[["jour_julien", "date_semis"]].drop_duplicates()
    df_dates["date_semis_dt"] = pd.to_datetime(df_dates["date_semis"], dayfirst=True)
    julian_to_date = {
        int(row["jour_julien"]): row["date_semis_dt"].strftime("%d/%m")
        for _, row in df_dates.iterrows()
    }

    # Sélectionner les ticks tous les ~15 jours
    julian_days = list(pivot.columns)
    tick_step = max(1, len(julian_days) // 20)  # Environ 20 ticks sur l'axe X
    tick_positions = julian_days[::tick_step]
    tick_labels = [julian_to_date.get(j, str(j)) for j in tick_positions]

    # Créer la figure
    plt.figure(figsize=(16, 10))

    # Choisir la palette
    cmap = get_palette(stress_col)

    color_range = get_color_range(stress_col)
    vmin, vmax = color_range if color_range is not None else (None, None)

    # Créer la heatmap avec une échelle fixe par variable pour comparer les runs
    ax = sns.heatmap(
        pivot,
        cmap=cmap,
        vmin=vmin,
        vmax=vmax,
        cbar_kws={"label": "Indice de stress"},
        xticklabels=False,  # On va les configurer manuellement
        yticklabels=True,
        linewidths=0,
        linecolor=None,
    )

    # Configurer les labels de l'axe X
    ax.set_xticks([pivot.columns.get_loc(j) + 0.5 for j in tick_positions])
    ax.set_xticklabels(tick_labels, rotation=45, ha="right")

    # Titre et labels
    stress_label = get_stress_label(stress_col)
    plt.title(
        f"Heatmap du stress : {stress_label}\n(Année x Date de semis)",
        fontsize=14,
        fontweight="bold",
        pad=20,
    )
    plt.xlabel("Date de semis", fontsize=12)
    plt.ylabel("Année", fontsize=12)

    # Ajuster la mise en page
    plt.tight_layout()

    # Sauvegarder
    plt.savefig(output_path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close()

    print(f"✓ Heatmap créée : {output_path.name}")


def main():
    """Point d'entrée principal."""
    print("Chargement des données...")
    df = load_data(DATA_DIR, PATTERN)
    print(f"✓ Données chargées : {len(df)} lignes sur {df['year'].nunique()} années")

    # Créer le dossier de sortie si nécessaire
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Générer les heatmaps pour chaque variable de stress
    print(f"\nGénération des {len(STRESS_VARIABLES)} heatmaps de stress...")

    for i, stress_col in enumerate(STRESS_VARIABLES, 1):
        if stress_col not in df.columns:
            print(f"⚠ Variable '{stress_col}' non trouvée, ignorée")
            continue

        output_path = OUTPUT_DIR / f"heatmap_{stress_col}.png"
        create_heatmap(df, stress_col, output_path)
        print(f"  ({i}/{len(STRESS_VARIABLES)})")

    print(f"\n✓ Toutes les heatmaps ont été sauvegardées dans : {OUTPUT_DIR}")

    # Afficher un résumé
    years_range = f"{df['year'].min()}-{df['year'].max()}"
    julian_range = f"{df['jour_julien'].min()}-{df['jour_julien'].max()}"
    print("\nRésumé:")
    print(f"  - Période : {years_range}")
    print(f"  - Jours julien : {julian_range}")
    print(
        f"  - Variables traitées : {len([c for c in STRESS_VARIABLES if c in df.columns])}"
    )


if __name__ == "__main__":
    main()
