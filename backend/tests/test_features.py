"""Verify derive_features() reproduces the dataset's engineered columns."""
import sys
from pathlib import Path

import joblib
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from features import derive_features, season_to_year  # noqa: E402

BUNDLE = joblib.load(ROOT / "backend/models/ipl_best_model.pkl")
ROWS = pd.read_csv(ROOT / "data/fixture_rows.csv")

EXACT = ["match_phase", "innings_stage", "run_rate_category", "is_powerplay",
         "is_death_over", "balls_remaining_in_innings", "toss_advantage", "ball_number"]
CLOSE = ["current_run_rate", "partnership_proxy", "pressure_index", "over_progress",
         "score_velocity", "boundary_pressure_proxy", "wicket_pressure",
         "score_wicket_ratio", "balls_completed_percentage"]


def raw_from_row(r):
    return {
        "season_year": season_to_year(r["season"]), "venue": r["venue"],
        "batting_team": r["batting_team"], "bowling_team": r["bowling_team"],
        "toss_winner": r["toss_winner"], "toss_decision": r["toss_decision"],
        "over": r["over"], "ball_in_over": r["ball_number"] - r["over"] * 6,
        "current_score": r["current_score"], "wickets_lost": r["wickets_lost"],
        "last_5_runs": r["last_5_runs"], "last_5_wickets": r["last_5_wickets"],
        "batter_recent_run_average": r["batter_recent_run_average"],
        "bowler_recent_wicket_rate": r["bowler_recent_wicket_rate"],
    }


def test_derived_columns_match_dataset():
    checked = 0
    for _, r in ROWS.iterrows():
        raw = raw_from_row(r)
        if not 1 <= raw["ball_in_over"] <= 6:  # rare rows with extra balls
            continue
        d = derive_features(raw, BUNDLE["lookups"])
        for c in EXACT:
            assert d[c] == r[c], (c, d[c], r[c])
        for c in CLOSE:
            assert d[c] == pytest.approx(r[c], abs=0.011), (c, d[c], r[c])
        checked += 1
    assert checked > 150


def test_season_to_year():
    assert season_to_year("2007/08") == 2007
    assert season_to_year("2025") == 2025
