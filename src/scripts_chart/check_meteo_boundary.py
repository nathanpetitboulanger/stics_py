#!/usr/bin/env python3
"""Compare les météos historique et future autour de la frontière temporelle."""

from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

STICS_PY_ROOT = Path(__file__).resolve().parent.parent.parent

COLS = [
    "station",
    "year",
    "month",
    "day",
    "doy",
    "tmin",
    "tmax",
    "rg",
    "etp",
    "rain",
    "wind",
    "vpress",
    "co2",
]
VARIABLES = ["tmin", "tmax", "rg", "etp", "rain", "wind", "vpress", "co2"]


def load_dir(directory: Path, source: str) -> pd.DataFrame:
    """Charge tous les fichiers météo STICS d'un dossier."""
    if not directory.exists():
        raise FileNotFoundError(f"Dossier météo introuvable : {directory}")

    frames = []
    for f in sorted(directory.iterdir()):
        if not f.is_file():
            continue
        df = pd.read_csv(f, sep=r"\s+", header=None, names=COLS, engine="python")
        frames.append(df)
    if not frames:
        raise FileNotFoundError(f"Aucun fichier météo lisible dans {directory}")

    out = pd.concat(frames, ignore_index=True)
    out = out.replace(-999.9, pd.NA)
    out["date"] = pd.to_datetime(
        dict(year=out["year"], month=out["month"], day=out["day"]),
        errors="coerce",
    )
    if out["date"].isna().any():
        raise ValueError(f"Dates invalides dans {directory}")
    out["source"] = source
    return out


def build_figures(df: pd.DataFrame) -> tuple[go.Figure, go.Figure, go.Figure]:
    """Construit les trois figures de diagnostic météo."""
    mask = (df["date"] >= "2023-01-01") & (df["date"] <= "2100-12-31")
    df_zoom = df.loc[mask, ["date", "source"] + VARIABLES].copy()
    df_long = df_zoom.melt(
        id_vars=["date", "source"], var_name="variable", value_name="valeur"
    ).dropna(subset=["valeur"])

    fig = px.line(
        df_long,
        x="date",
        y="valeur",
        color="source",
        facet_col="variable",
        facet_col_wrap=2,
        title="Bordure météo passé / futur (2023-2100)",
    )
    fig.update_yaxes(matches=None, showticklabels=True)
    fig.for_each_annotation(lambda a: a.update(text=a.text.split("=")[-1]))
    fig.update_layout(height=300 * ((len(VARIABLES) + 1) // 2))

    df_month = df[["date", "source"] + VARIABLES].copy()
    df_month["mois"] = df_month["date"].dt.month
    agg = (
        df_month.melt(
            id_vars=["mois", "source"],
            value_vars=VARIABLES,
            var_name="variable",
            value_name="valeur",
        )
        .dropna(subset=["valeur"])
        .groupby(["variable", "source", "mois"], as_index=False)["valeur"]
        .mean()
    )
    fig2 = px.line(
        agg,
        x="mois",
        y="valeur",
        color="source",
        facet_col="variable",
        facet_col_wrap=2,
        markers=True,
        title="Moyennes mensuelles — détection de biais de niveau",
    )
    fig2.update_yaxes(matches=None, showticklabels=True)
    fig2.for_each_annotation(lambda a: a.update(text=a.text.split("=")[-1]))
    fig2.update_layout(height=300 * ((len(VARIABLES) + 1) // 2))

    df_year_long = (
        df[["year", "source"] + VARIABLES]
        .melt(id_vars=["year", "source"], var_name="variable", value_name="valeur")
        .dropna(subset=["valeur"])
    )
    rain_mask = df_year_long["variable"] == "rain"
    agg_rain = (
        df_year_long[rain_mask]
        .groupby(["variable", "source", "year"], as_index=False)["valeur"]
        .sum()
    )
    agg_other = (
        df_year_long[~rain_mask]
        .groupby(["variable", "source", "year"], as_index=False)["valeur"]
        .mean()
    )
    agg_year = pd.concat([agg_rain, agg_other], ignore_index=True).sort_values(
        ["variable", "year"]
    )

    fig3 = px.line(
        agg_year,
        x="year",
        y="valeur",
        color="source",
        facet_col="variable",
        facet_col_wrap=2,
        markers=True,
        title="Évolution annuelle — rain en cumul, autres en moyenne",
    )
    fig3.update_yaxes(matches=None, showticklabels=True)
    fig3.for_each_annotation(lambda a: a.update(text=a.text.split("=")[-1]))
    fig3.update_layout(height=300 * ((len(VARIABLES) + 1) // 2))
    return fig, fig2, fig3


def main() -> None:
    past = load_dir(STICS_PY_ROOT / "data" / "meteo_stics", "passé")
    future = load_dir(STICS_PY_ROOT / "data" / "climat_drias", "futur")
    df = pd.concat([past, future], ignore_index=True).sort_values(["date", "source"])
    fig, fig2, fig3 = build_figures(df)

    out_dir = STICS_PY_ROOT / "charts"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "meteo_boundary.html"
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(fig.to_html(full_html=True, include_plotlyjs="cdn"))
        fh.write(fig2.to_html(full_html=False, include_plotlyjs=False))
        fh.write(fig3.to_html(full_html=False, include_plotlyjs=False))

    print(f"Écrit : {out_path}")
    fig.show()
    fig2.show()
    fig3.show()


if __name__ == "__main__":
    main()
