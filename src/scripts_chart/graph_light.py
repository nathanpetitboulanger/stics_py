#!/usr/bin/env python3
"""Version allégée de graph.py : facet plot des sorties agronomiques clés."""

from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

_ROOT = Path(__file__).resolve().parent.parent.parent
DATA_DIR = _ROOT / "data" / "resultats"
OUTPUT_DIR = _ROOT / "charts"
PATTERN = "resultats_semis_soja_*.csv"

KEY_VARIABLES = [
    "grain_yield_0pct_t_ha",
    "date_harvest",
    "date_flo",
    "aerial_biomass_0pct_t_ha",
    "harvest_index",
    "protein_content_pct_DM",
    "cum_rain_irrig_mm",
    "stress_rep_swfac",
]


def load_results(data_dir: Path, pattern: str) -> pd.DataFrame:
    """Charge le premier CSV trouvé, filtre les lignes ok, parse date_semis.

    Args:
        data_dir: Répertoire contenant les fichiers CSV.
        pattern: Pattern glob pour matcher les fichiers.

    Returns:
        DataFrame trié par date de semis, limité aux simulations réussies.

    Raises:
        FileNotFoundError: Si aucun fichier ne correspond au pattern.
    """

    files = sorted(data_dir.glob(pattern))
    if not files:
        raise FileNotFoundError(
            f"Aucun fichier trouvé dans {data_dir} avec le pattern {pattern}"
        )

    df = pd.read_csv(files[0], sep=";")
    df["date_semis"] = pd.to_datetime(df["date_semis"], dayfirst=True)
    df = df[df["status"] == "ok"].copy()
    df = df.sort_values("date_semis").reset_index(drop=True)
    return df


def build_long(df: pd.DataFrame, variables: list[str]) -> pd.DataFrame:
    """Transforme le DataFrame en format long pour un facet plot.

    Args:
        df: DataFrame source avec colonne date_semis.
        variables: Colonnes à conserver pour le melt.

    Returns:
        DataFrame long (date_semis, variable, valeur), sans NaN.
    """

    df_long = df[["date_semis"] + variables].melt(
        id_vars="date_semis", var_name="variable", value_name="valeur"
    )
    df_long = df_long.dropna(subset=["valeur"])
    return df_long


def plot_light(df_long: pd.DataFrame, output_path: Path | None = None) -> go.Figure:
    """Construit un facet plot Plotly des variables clés.

    Args:
        df_long: DataFrame au format long (date_semis, variable, valeur).
        output_path: Chemin HTML de sortie (optionnel).

    Returns:
        Figure Plotly.
    """

    fig = px.line(
        df_long,
        x="date_semis",
        y="valeur",
        facet_col="variable",
        facet_col_wrap=4,
        labels={"date_semis": "Date de semis", "valeur": "Valeur"},
        title="Sorties clés soja selon la date de semis",
    )

    fig.update_yaxes(matches=None, showticklabels=True)
    fig.for_each_annotation(lambda a: a.update(text=a.text.split("=")[-1]))
    fig.update_layout(height=600)

    if output_path:
        fig.write_html(output_path)

    return fig


def main() -> None:
    """Point d'entrée : charge les données, génère et affiche le graphe light."""
    df = load_results(DATA_DIR, PATTERN)
    df_long = build_long(df, KEY_VARIABLES)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = OUTPUT_DIR / "graph_light.html"
    fig = plot_light(df_long, output_path)
    fig.show()

    print(f"Graph saved to {output_path}")
    print(f"Variables: {KEY_VARIABLES}")


if __name__ == "__main__":
    main()
