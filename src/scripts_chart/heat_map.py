#!/usr/bin/env python3
"""
Heatmap des rendements soja : année x jour julien x rendement.
"""

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go

try:
    from color_scales import get_color_range
except ImportError:  # pragma: no cover
    from .color_scales import get_color_range

_ROOT = Path(__file__).resolve().parent.parent.parent
DATA_DIR = _ROOT / "data" / "resultats"
OUTPUT_DIR = _ROOT / "charts"
PATTERN = "resultats_semis_soja_*.csv"


def load_consecutive_years(data_dir: Path, pattern: str) -> pd.DataFrame:
    """Charge les fichiers CSV et filtre pour les années consécutives.

    Args:
        data_dir: Répertoire contenant les fichiers CSV.
        pattern: Pattern pour matcher les fichiers (ex: "resultats_semis_soja_*.csv").

    Returns:
        DataFrame filtré contenant uniquement les années consécutives à partir de la première.

    Raises:
        FileNotFoundError: Si aucun fichier ne correspond au pattern.
        ValueError: Si le DataFrame n'est pas valide.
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

    if not isinstance(df_all, pd.DataFrame):
        raise ValueError("THis is not a df")

    consecutive_years = _get_consecutive_years(df_all)

    df_filtered = df_all[df_all["year"].isin(consecutive_years)].copy()

    if not isinstance(df_filtered, pd.DataFrame):
        raise ValueError("THis is not a df")

    return df_filtered


def _get_consecutive_years(df: pd.DataFrame) -> list[int]:
    """Extrait la séquence d'années consécutives à partir de la première année.

    Args:
        df: DataFrame contenant une colonne 'year'.

    Returns:
        Liste des années consécutives (s'arrête à la première interruption).
    """

    years = sorted(df["year"].unique())
    if len(years) <= 1:
        return years

    consecutive = [years[0]]
    for i in range(1, len(years)):
        if years[i] == years[i - 1] + 1:
            consecutive.append(years[i])
        else:
            break

    return consecutive


def build_heatmap_data(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[int, str]]:
    """Construit la table pivot et le mapping jour julien -> date pour la heatmap.

    Args:
        df: DataFrame contenant 'year', 'jour_julien', 'date_semis' et 'grain_yield_0pct_t_ha'.

    Returns:
        Tuple contenant:
            - pivot_table: Table pivot avec années en index et jours julien en colonnes.
            - julian_to_date: Dictionnaire mapping jour julien -> date formatée (dd/mm).
    """

    # Create julian day to date label mapping from the first available year.
    df = df.copy()
    df["date_semis_dt"] = pd.to_datetime(df["date_semis"], dayfirst=True)
    ref_year = int(df["year"].min())
    ref_df = df[df["year"] == ref_year][["jour_julien", "date_semis_dt"]].drop_duplicates()
    julian_to_date = {
        int(row["jour_julien"]): row["date_semis_dt"].strftime("%d/%m")
        for _, row in ref_df.iterrows()
    }

    pivot = (
        df.groupby(["year", "jour_julien"])["grain_yield_0pct_t_ha"]
        .mean()
        .reset_index()
    )
    pivot_table = pivot.pivot(
        index="year", columns="jour_julien", values="grain_yield_0pct_t_ha"
    )
    return pivot_table, julian_to_date


def plot_heatmap(
    pivot_table: pd.DataFrame,
    julian_to_date: dict[int, str],
    output_path: Path | None = None,
) -> go.Figure:
    """Génère la heatmap des rendements avec Plotly.

    Args:
        pivot_table: Table pivot des rendements (années x jours julien).
        julian_to_date: Dictionnaire mapping jour julien -> libellé date.
        output_path: Chemin pour sauvegarder la figure HTML (optionnel).

    Returns:
        Figure Plotly de la heatmap.
    """

    # Create tick positions and labels
    julian_days = list(pivot_table.columns)
    tick_positions = julian_days[::10]
    tick_labels = [julian_to_date.get(j, str(j)) for j in tick_positions]

    color_range = get_color_range("grain_yield_0pct_t_ha")
    zmin, zmax = color_range if color_range is not None else (0, pivot_table.values.max())
    fig = go.Figure(
        data=go.Heatmap(
            x=julian_days,
            y=pivot_table.index,
            z=pivot_table.values,
            colorbar=dict(title="Rendement (t/ha)"),
            colorscale=[
                [0.0, "rgb(215,48,39)"],
                [0.5, "rgb(255,255,191)"],
                [1.0, "rgb(49,163,84)"],
            ],
            zmin=zmin,
            zmax=zmax,
        )
    )

    fig.update_layout(
        title="Rendement du soja : année x date de semis",
        xaxis=dict(
            title="Date de semis",
            tickmode="array",
            tickvals=tick_positions,
            ticktext=tick_labels,
            tickangle=45,
        ),
        yaxis=dict(title="Année", tickmode="linear"),
        width=1400,
        height=700,
    )

    if output_path:
        fig.write_html(output_path)

    return fig


def main():
    """Point d'entrée principal : charge les données, génère et affiche la heatmap."""
    df = load_consecutive_years(DATA_DIR, PATTERN)
    pivot_table, julian_to_date = build_heatmap_data(df)

    output_path = OUTPUT_DIR / "heatmap_soja.html"
    fig = plot_heatmap(pivot_table, julian_to_date, output_path)
    fig.show()

    print(f"Heatmap saved to {output_path}")
    print(f"Years included: {sorted(pivot_table.index.unique())}")
    print(
        f"Julian days range: {pivot_table.columns.min()} - {pivot_table.columns.max()}"
    )


if __name__ == "__main__":
    main()
