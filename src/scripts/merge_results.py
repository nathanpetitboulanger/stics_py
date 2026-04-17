import re
from pathlib import Path

import pandas as pd

_ROOT = Path(__file__).resolve().parent.parent.parent


def interpolate_errors(df: pd.DataFrame) -> pd.DataFrame:
    error_mask = df["status"] == "error"
    if not error_mask.any():
        return df

    numeric_cols = df.select_dtypes(include="number").columns.drop(
        ["year", "jour_julien"], errors="ignore"
    )
    df.loc[error_mask, numeric_cols] = float("nan")

    df[numeric_cols] = df[numeric_cols].interpolate(method="linear")
    df[numeric_cols] = df[numeric_cols].bfill().ffill()

    df.loc[error_mask, "status"] = "interpolated"
    return df


def main():
    result_dir = _ROOT / "data" / "resultats"
    files = sorted(result_dir.glob("resultats_semis_soja_*.csv"))
    if not files:
        raise FileNotFoundError(f"No CSV files found in {result_dir}")

    frames = []
    for fpath in files:
        year = int(re.search(r"(\d{4})", fpath.name).group(1))
        df = pd.read_csv(fpath, sep=";")
        df.insert(0, "year", year)
        df = interpolate_errors(df)
        frames.append(df)
        n_err = (df["status"] == "interpolated").sum()
        print(f"  {fpath}: {len(df)} rows, {n_err} interpolated")

    out_path = _ROOT / "data" / "all_results.csv"
    merged = pd.concat(frames, ignore_index=True)
    merged.to_csv(out_path, sep=";", index=False)
    print(f"\nWrote {len(merged)} rows to {out_path}")


if __name__ == "__main__":
    main()
