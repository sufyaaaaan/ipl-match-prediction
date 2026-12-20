"""Build the match-scenario catalog used by the PHP backend (record/catalog tier).

Takes a seeded random sample of ball-by-ball states from the full research
dataset and keeps the 14 raw model inputs plus the real outcome, so the UI can
list scenarios, show details, and compare a model prediction with the truth.

Usage (repo root):  python dataset/scripts/make_catalog_sample.py
Outputs: dataset/catalog_sample.csv and backend-php/resources/catalog.csv (same file).
"""
from pathlib import Path
import shutil
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from features import season_to_year  # noqa: E402

SRC = ROOT / "data" / "ipl_dynamic_match_prediction.csv"
OUT = ROOT / "dataset" / "catalog_sample.csv"
N, SEED = 240, 42

df = pd.read_csv(SRC)
df["season_year"] = df["season"].map(season_to_year)
df["ball_in_over"] = df["ball_number"] - df["over"] * 6
df = df[df["ball_in_over"].between(1, 6)]
sample = df.sample(N, random_state=SEED).sort_values(["season_year", "venue"])
cols = ["season_year", "venue", "batting_team", "bowling_team", "toss_winner",
        "toss_decision", "over", "ball_in_over", "current_score", "wickets_lost",
        "last_5_runs", "last_5_wickets"]
out = sample[cols].copy()
out["actual_outcome"] = sample["target_team_won"].astype(int)
out.insert(0, "id", range(1, len(out) + 1))
out.to_csv(OUT, index=False)
shutil.copy(OUT, ROOT / "backend-php" / "resources" / "catalog.csv")
print(f"wrote {len(out)} rows to {OUT}")
