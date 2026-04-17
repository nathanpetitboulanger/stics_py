#!/usr/bin/env python3
"""
Nuages de points : top 10 corrélations de Pearson avec grain_yield_0pct_t_ha.
Sortie dans plot/dot_plot_yields/.
"""

from pathlib import Path
from typing import cast

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

_ROOT = Path(__file__).resolve().parent.parent.parent
DATA_DIR = _ROOT / "data" / "resultats"
OUTPUT_DIR = _ROOT / "plot" / "dot_plot_yields"
PATTERN = "resultats_semis_soja_*.csv"

TARGET = "grain_yield_0pct_t_ha"
EXCLUDED = {TARGET, "grain_yield_Xpct_t_ha"}
TOP_N = 10

UNIT_SUFFIXES = [
    ("_t_ha", "t/ha"),
    ("_kg_ha", "kg/ha"),
    ("_mm", "mm"),
    ("_cm", "cm"),
    ("_pct_DM", "% MS"),
    ("_pct_FW", "% MF"),
    ("_pct", "%"),
    ("_g", "g"),
    ("_m2", "n/m²"),
    ("_mg_m2_j", "mg/m²/j"),
    ("_days", "j"),
]


def load_data(data_dir: Path, pattern: str) -> pd.DataFrame:
    """Charge les CSV de résultats et concatène toutes les années.

    Args:
        data_dir: Répertoire contenant les CSV.
        pattern: Pattern glob pour matcher les fichiers.

    Returns:
        DataFrame concaténé, filtré sur status == "ok".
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
    df_all = df_all.loc[df_all["status"] == "ok"].copy()
    assert isinstance(df_all, pd.DataFrame)
    return df_all


def get_unit(col: str) -> str:
    """Déduit l'unité d'une variable à partir de son suffixe."""
    for suffix, unit in UNIT_SUFFIXES:
        if col.endswith(suffix):
            return unit
    return ""


def pretty_label(col: str) -> str:
    """Retourne un libellé d'axe avec l'unité entre parenthèses si dispo."""
    unit = get_unit(col)
    return f"{col} ({unit})" if unit else col


def compute_correlations(df: pd.DataFrame, target: str) -> pd.Series:
    """Calcule les corrélations de Pearson entre target et toutes les variables numériques.

    Args:
        df: DataFrame source.
        target: Nom de la variable cible.

    Returns:
        Série indexée par variable, valeurs = coefficient de Pearson, triée par |r| décroissant,
        excluant la cible et les variables redondantes.
    """
    df_num = df.select_dtypes(include="number").copy()
    df_num = df_num.dropna(subset=[target])

    corr_series = cast(pd.Series, df_num.corr(method="pearson")[target])
    corr_series = corr_series.drop(
        labels=[c for c in EXCLUDED if c in corr_series.index], errors="ignore"
    ).dropna()
    abs_sorted = corr_series.abs().sort_values(ascending=False)
    return corr_series.reindex(abs_sorted.index)


def scatter_one(
    df: pd.DataFrame,
    var: str,
    target: str,
    r: float,
    rank: int,
    output_path: Path,
) -> None:
    """Crée un nuage de points var vs target avec droite de régression."""
    sub = cast(pd.DataFrame, df[[var, target, "year"]].dropna())
    n = len(sub)

    fig, ax = plt.subplots(figsize=(8, 6))

    sns.scatterplot(
        data=sub,
        x=var,
        y=target,
        hue="year",
        palette="viridis",
        s=22,
        alpha=0.55,
        edgecolor="none",
        ax=ax,
        legend="brief",
    )

    sns.regplot(
        data=sub,
        x=var,
        y=target,
        scatter=False,
        ax=ax,
        line_kws={"color": "black", "linewidth": 1.4},
        ci=95,
    )

    ax.set_xlabel(pretty_label(var), fontsize=11)
    ax.set_ylabel(pretty_label(target), fontsize=11)
    ax.set_title(
        f"#{rank} — {var} vs rendement",
        fontsize=12,
        fontweight="bold",
        pad=10,
    )

    ax.text(
        0.03,
        0.97,
        f"r = {r:+.3f}\nn = {n:,}".replace(",", " "),
        transform=ax.transAxes,
        ha="left",
        va="top",
        fontsize=10,
        family="monospace",
        bbox=dict(
            boxstyle="round,pad=0.4",
            facecolor="white",
            edgecolor="0.7",
            alpha=0.85,
        ),
    )

    leg = ax.get_legend()
    if leg is not None:
        leg.set_title("Année")
        leg.get_frame().set_alpha(0.85)
        for txt in leg.get_texts():
            txt.set_fontsize(8)

    sns.despine(ax=ax)
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def summary_grid(
    df: pd.DataFrame,
    top_corr: pd.Series,
    target: str,
    output_path: Path,
) -> None:
    """Grille 2x5 récapitulative des 10 nuages de points."""
    fig, axes = plt.subplots(2, 5, figsize=(22, 9), sharey=True)
    axes = axes.flatten()

    for i, (var_h, r) in enumerate(top_corr.items()):
        var = str(var_h)
        ax = axes[i]
        sub = cast(pd.DataFrame, df[[var, target]].dropna())

        ax.scatter(
            sub[var],
            sub[target],
            s=8,
            alpha=0.35,
            color="#2c7fb8",
            edgecolor="none",
        )

        if len(sub) >= 2:
            slope, intercept = np.polyfit(sub[var], sub[target], 1)
            xs = np.linspace(sub[var].min(), sub[var].max(), 100)
            ax.plot(xs, slope * xs + intercept, color="black", linewidth=1.2)

        ax.set_title(f"#{i + 1} {var}", fontsize=9, fontweight="bold")
        ax.set_xlabel(get_unit(var) or "", fontsize=8)
        if i % 5 == 0:
            ax.set_ylabel(pretty_label(target), fontsize=9)
        ax.text(
            0.04,
            0.96,
            f"r={r:+.2f}",
            transform=ax.transAxes,
            ha="left",
            va="top",
            fontsize=9,
            family="monospace",
            bbox=dict(
                boxstyle="round,pad=0.25",
                facecolor="white",
                edgecolor="0.7",
                alpha=0.85,
            ),
        )
        ax.tick_params(axis="both", labelsize=7)

    fig.suptitle(
        f"Top {TOP_N} variables corrélées (Pearson) à {target}",
        fontsize=14,
        fontweight="bold",
        y=1.00,
    )
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def main():
    """Point d'entrée principal."""
    sns.set_theme(style="whitegrid", context="paper")

    print("Chargement des données...")
    df = load_data(DATA_DIR, PATTERN)
    print(
        f"✓ Données chargées : {len(df):,} lignes sur {df['year'].nunique()} années "
        f"({df['year'].min()}-{df['year'].max()})".replace(",", " ")
    )

    if TARGET not in df.columns:
        raise KeyError(f"Colonne cible '{TARGET}' absente du DataFrame.")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print(f"\nCalcul des corrélations de Pearson avec '{TARGET}'...")
    corr = compute_correlations(df, TARGET)

    corr_df = corr.rename("pearson_r").to_frame()
    corr_df["abs_r"] = corr_df["pearson_r"].abs()
    corr_df.index.name = "variable"
    corr_df.to_csv(OUTPUT_DIR / "pearson_correlations.csv", sep=";")
    print(f"✓ Tableau complet sauvé : pearson_correlations.csv ({len(corr_df)} variables)")

    top_corr = corr.head(TOP_N)
    print(f"\nTop {TOP_N} corrélations (|r|) :")
    for i, (var, r) in enumerate(top_corr.items(), 1):
        print(f"  {i:2d}. {var:<35s}  r = {r:+.3f}")

    print(f"\nGénération des {TOP_N} nuages de points...")
    for i, (var_h, r) in enumerate(top_corr.items(), 1):
        var = str(var_h)
        out = OUTPUT_DIR / f"scatter_{i:02d}_{var}.png"
        scatter_one(df, var, TARGET, float(r), i, out)
        print(f"  ({i}/{TOP_N}) ✓ {out.name}")

    summary_path = OUTPUT_DIR / "_summary_top10.png"
    summary_grid(df, top_corr, TARGET, summary_path)
    print(f"\n✓ Figure récapitulative : {summary_path.name}")
    print(f"\n✓ Tous les fichiers sont dans : {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
