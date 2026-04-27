#!/usr/bin/env python3
"""Facet plot de toutes les variables simulées du premier CSV de résultats."""

from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

STICS_PY_ROOT = Path(__file__).resolve().parent.parent.parent
RESULT_DIR = STICS_PY_ROOT / "data" / "resultats"


def load_first_result(result_dir: Path) -> pd.DataFrame:
    """Charge le premier CSV de résultats disponible."""
    files = sorted(result_dir.glob("*.csv"))
    if not files:
        raise FileNotFoundError(f"Aucun CSV trouvé dans {result_dir}")

    df = pd.read_csv(files[0], sep=";")
    df["date_semis"] = pd.to_datetime(df["date_semis"], dayfirst=True)
    df = df[df["status"] == "ok"].copy()
    return df.sort_values("date_semis").reset_index(drop=True)


def build_figure(df: pd.DataFrame) -> go.Figure:
    """Construit le facet plot Plotly."""
    exclude = {"jour_julien", "date_semis", "status"}
    variables = [c for c in df.columns if c not in exclude]
    if not variables:
        raise ValueError("Aucune variable à tracer")

    df_long = df[["date_semis"] + variables].melt(
        id_vars="date_semis", var_name="variable", value_name="valeur"
    )
    df_long = df_long.dropna(subset=["valeur"])

    fig = px.line(
        df_long,
        x="date_semis",
        y="valeur",
        facet_col="variable",
        facet_col_wrap=6,
        labels={"date_semis": "Date de semis", "valeur": "Valeur"},
        title="Variables simulées du soja selon la date de semis",
    )
    fig.update_yaxes(matches=None, showticklabels=True)
    fig.for_each_annotation(lambda a: a.update(text=a.text.split("=")[-1]))
    fig.update_layout(height=300 * ((len(variables) + 3) // 4))
    return fig


def main() -> None:
    df = load_first_result(RESULT_DIR)
    fig = build_figure(df)
    fig.show()


if __name__ == "__main__":
    main()
