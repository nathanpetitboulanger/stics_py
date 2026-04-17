import pandas as pd
from pathlib import Path

import plotly.express as px

dfs = [pd.read_csv(path, sep=";") for path in Path("./data/resultats").glob("*.csv")]
df = pd.concat(dfs)


df = pd.read_csv("./data/all_results.csv", sep=";")


px.scatter(df.groupby("year")["grain_yield_0pct_t_ha"].mean())


px.scatter(df, "jour_julien", "protein_content_pct_DM", color="year")


px.scatter(df.groupby("jour_julien")["protein_content_pct_DM"].mean())


df.columns

px.scatter(df, "date_semis", "swfac_after_floraison")
