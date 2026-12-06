"""Feature derivation shared by training (ml/train.py) and the Flask API.

The dataset contains many engineered columns. They are deterministic functions
of a handful of raw match-state values, so the web form only asks for the raw
values and this module rebuilds the full model input. The formulas were
reverse-engineered from the dataset and are verified against dataset rows in
backend/tests/test_features.py.
"""
from __future__ import annotations

CATEGORICAL = [
    "venue", "city", "batting_team", "bowling_team", "toss_winner",
    "toss_decision", "match_phase", "innings_stage", "run_rate_category",
]
NUMERIC = [
    "season_year", "over", "ball_number", "current_score", "wickets_lost",
    "current_run_rate", "last_5_runs", "last_5_wickets", "is_powerplay",
    "is_death_over", "balls_remaining_in_innings", "partnership_proxy",
    "pressure_index", "over_progress", "score_velocity",
    "boundary_pressure_proxy", "wicket_pressure", "score_wicket_ratio",
    "balls_completed_percentage", "batter_recent_run_average",
    "bowler_recent_wicket_rate", "team_average_match_score_state",
    "venue_average_score_state", "toss_advantage",
]
MODEL_FEATURES = CATEGORICAL + NUMERIC

# Raw values the user (or the web form) provides.
RAW_FIELDS = [
    "season_year", "venue", "batting_team", "bowling_team", "toss_winner",
    "toss_decision", "over", "ball_in_over", "current_score", "wickets_lost",
    "last_5_runs", "last_5_wickets",
    "batter_recent_run_average", "bowler_recent_wicket_rate",
]
OPTIONAL_RAW = ["batter_recent_run_average", "bowler_recent_wicket_rate"]


def season_to_year(season) -> int:
    """'2007/08' -> 2007, '2025' -> 2025."""
    return int(str(season).split("/")[0])


def run_rate_category(crr: float) -> str:
    if crr <= 5:
        return "Low"
    if crr <= 8:
        return "Medium"
    if crr <= 12:
        return "High"
    return "Very High"


def derive_features(raw: dict, lookups: dict) -> dict:
    """Turn raw match state into the full feature dict used by the model."""
    over = int(raw["over"])
    ball_in_over = int(raw["ball_in_over"])
    score = float(raw["current_score"])
    wickets = int(raw["wickets_lost"])
    l5_runs = float(raw["last_5_runs"])
    l5_wk = float(raw["last_5_wickets"])

    ball_number = over * 6 + ball_in_over
    crr = round(score / (ball_number / 6), 2)

    stage = "Powerplay" if over < 6 else ("Middle Overs" if over < 15 else "Death Overs")
    phase = "Powerplay" if over < 6 else ("Middle" if over < 16 else "Death")
    venue = raw["venue"]
    batting_team = raw["batting_team"]
    defaults = lookups["defaults"]

    def opt(name):
        v = raw.get(name)
        return float(defaults[name]) if v is None or v == "" else float(v)

    return {
        "venue": venue,
        "city": lookups["venue_city"].get(venue, "Unknown"),
        "batting_team": batting_team,
        "bowling_team": raw["bowling_team"],
        "toss_winner": raw["toss_winner"],
        "toss_decision": raw["toss_decision"],
        "match_phase": phase,
        "innings_stage": stage,
        "run_rate_category": run_rate_category(crr),
        "season_year": int(raw["season_year"]),
        "over": over,
        "ball_number": ball_number,
        "current_score": score,
        "wickets_lost": wickets,
        "current_run_rate": crr,
        "last_5_runs": l5_runs,
        "last_5_wickets": l5_wk,
        "is_powerplay": int(over < 6),
        "is_death_over": int(over >= 16),
        "balls_remaining_in_innings": 120 - ball_number,
        "partnership_proxy": score / (wickets + 1),
        "pressure_index": (wickets + 1) / (crr + 1),
        "over_progress": over / 20,
        "score_velocity": crr / (over + 1),
        "boundary_pressure_proxy": l5_runs / 5,
        "wicket_pressure": (wickets + 1) * l5_wk,
        "score_wicket_ratio": score / ((10 - wickets) + 1),
        "balls_completed_percentage": ball_number / 120,
        "batter_recent_run_average": opt("batter_recent_run_average"),
        "bowler_recent_wicket_rate": opt("bowler_recent_wicket_rate"),
        "team_average_match_score_state": float(
            lookups["team_avg"].get(batting_team, defaults["team_average_match_score_state"])),
        "venue_average_score_state": float(
            lookups["venue_avg"].get(venue, defaults["venue_average_score_state"])),
        "toss_advantage": int(raw["toss_winner"] == batting_team),
    }
