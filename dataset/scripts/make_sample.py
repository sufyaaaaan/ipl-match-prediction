"""Create the committed 5,000-row documented sample of the research dataset.

The full dataset (290,752 rows, 104 MB) exceeds GitHub's 100 MB file limit, so the repository ships
a reproducible random sample (seed 42) with the identical 40-column schema, plus the scripts needed to
regenerate it from the full file.

Usage (repo root):  python dataset/scripts/make_sample.py
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "data" / "ipl_dynamic_match_prediction.csv"
OUT = ROOT / "dataset" / "ipl_sample_5000.csv"

df = pd.read_csv(SRC)
sample = df.sample(5000, random_state=42).sort_index()
sample.to_csv(OUT, index=False)
print(f"wrote {len(sample)} rows ({OUT.stat().st_size / 1e6:.1f} MB); "
      f"target balance {sample.target_team_won.mean():.3f} vs full {df.target_team_won.mean():.3f}")
