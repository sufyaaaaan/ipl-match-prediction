"""Exploratory data analysis for the IPL dynamic match-prediction dataset.

Writes docs/eda_summary.txt and a few charts to docs/figures/.
Run from the repo root:  python ml/eda.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "ipl_dynamic_match_prediction.csv"
OUT = ROOT / "docs"
FIG = OUT / "figures"
FIG.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(DATA)
lines = []


def log(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    lines.append(s)


log("Shape:", df.shape)
log("\nDtypes:\n", df.dtypes.to_string())
log("\nMissing values per column (non-zero only):")
miss = df.isna().sum()
log(miss[miss > 0].to_string() if (miss > 0).any() else "none")
log("\nTarget distribution (target_team_won):")
log(df["target_team_won"].value_counts(normalize=True).round(4).to_string())
log("\nCardinality of categorical columns:")
for c in df.select_dtypes(include="object").columns:
    log(f"  {c}: {df[c].nunique()}")
log("\nSeasons:", sorted(df["season"].unique().tolist()))
log("\nNumeric summary:\n", df.describe().T.round(3).to_string())

df["target_team_won"].value_counts().plot(kind="bar", title="Target balance")
plt.tight_layout()
plt.savefig(FIG / "target_balance.png", dpi=120)
plt.close()

num = df.select_dtypes(include="number")
corr = num.corr()["target_team_won"].drop("target_team_won").sort_values()
corr.plot(kind="barh", figsize=(7, 9), title="Correlation with target")
plt.tight_layout()
plt.savefig(FIG / "target_correlation.png", dpi=120)
plt.close()
log("\nTop correlations with target:\n", corr.round(3).tail(8).to_string())

(OUT / "eda_summary.txt").write_text("\n".join(lines), encoding="utf-8")
