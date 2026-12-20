"""Schema and sanity checks for the research dataset (full file or the committed sample).

Checks: expected columns, no missing values except the documented `city` gaps, binary target, value
ranges, and that the engineered columns follow the formulas used by backend/features.py.

Usage:  python dataset/scripts/validate_dataset.py [path/to/csv]
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dataset" / "ipl_sample_5000.csv"
df = pd.read_csv(path)

EXPECTED = 40
problems = []
if df.shape[1] != EXPECTED:
    problems.append(f"expected {EXPECTED} columns, found {df.shape[1]}")
if set(df["target_team_won"].unique()) - {0, 1}:
    problems.append("target_team_won is not binary")
nulls = df.isna().sum()
unexpected = nulls[(nulls > 0) & (nulls.index != "city")]
if len(unexpected):
    problems.append(f"unexpected missing values: {unexpected.to_dict()}")
if not df["wickets_lost"].between(0, 10).all():
    problems.append("wickets_lost outside 0-10")
if not df["over"].between(0, 19).all():
    problems.append("over outside 0-19")
bn = df["ball_number"]
if not ((df["balls_remaining_in_innings"] == 120 - bn).all()):
    problems.append("balls_remaining_in_innings != 120 - ball_number")
if not ((df["toss_advantage"] == (df["toss_winner"] == df["batting_team"]).astype(int)).all()):
    problems.append("toss_advantage mismatch")

print(f"{path.name}: {len(df):,} rows x {df.shape[1]} columns, "
      f"target balance {df.target_team_won.mean():.3f}")
if problems:
    print("PROBLEMS:\n - " + "\n - ".join(problems))
    sys.exit(1)
print("OK: all checks passed")
