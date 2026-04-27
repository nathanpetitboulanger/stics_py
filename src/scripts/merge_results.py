import re
from pathlib import Path

import pandas as pd

_ROOT = Path(__file__).resolve().parent.parent.parent


def interpolate_errors(df: pd.DataFrame) -> pd.DataFrame:
    """Interpole uniquement les erreurs encadrées par deux valeurs valides.

    Les erreurs en début/fin de série restent manquantes afin de ne pas créer de
    valeurs artificielles par simple propagation. La colonne ``was_error`` garde
    la trace des simulations initialement en erreur.
    """
    df = df.copy()
    error_mask = df["status"] == "error"
    df["was_error"] = error_mask
    if not error_mask.any():
        return df

    numeric_cols = df.select_dtypes(include="number").columns.drop(
        ["year", "jour_julien"], errors="ignore"
    )
    df.loc[error_mask, numeric_cols] = float("nan")

    df[numeric_cols] = df[numeric_cols].interpolate(
        method="linear", limit_area="inside"
    )

    interpolated_mask = error_mask & df[numeric_cols].notna().any(axis=1)
    df.loc[interpolated_mask, "status"] = "interpolated"
    return df


def main():
    result_dir = _ROOT / "data" / "resultats"
    files = sorted(result_dir.glob("resultats_semis_soja_*.csv"))
    if not files:
        raise FileNotFoundError(f"No CSV files found in {result_dir}")

    frames = []
    for fpath in files:
        match = re.search(r"(\d{4})", fpath.name)
        if match is None:
            print(f"  Fichier ignoré (année introuvable) : {fpath}")
            continue
        year = int(match.group(1))
        df = pd.read_csv(fpath, sep=";")
        df.insert(0, "year", year)
        df = interpolate_errors(df)
        frames.append(df)
        n_err = (df["status"] == "interpolated").sum()
        print(f"  {fpath}: {len(df)} rows, {n_err} interpolated")

    if not frames:
        raise FileNotFoundError(f"No usable CSV files found in {result_dir}")

    out_path = _ROOT / "data" / "all_results.csv"
    merged = pd.concat(frames, ignore_index=True)
    merged.to_csv(out_path, sep=";", index=False)
    print(f"\nWrote {len(merged)} rows to {out_path}")


if __name__ == "__main__":
    main()
