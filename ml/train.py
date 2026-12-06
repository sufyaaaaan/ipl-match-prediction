"""Train and compare Random Forest and XGBoost on the IPL dataset (Lab 1).

Two 80/20 evaluations are reported for every model:
  * grouped  - whole matches are held out together (no ball-by-ball leakage).
               This is the PRIMARY result and is used to pick the best model.
  * random   - plain stratified 80/20 over rows, reported only to show how
               much ball-by-ball rows from the same match inflate the score.

Usage (repo root):
    python ml/train.py                       # tuned RF (current defaults)
    python ml/train.py --experiment baseline --rf-n-estimators 100 --rf-max-depth 10 --rf-min-samples-leaf 20  # original baseline
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (ConfusionMatrixDisplay, RocCurveDisplay,
                             accuracy_score, confusion_matrix, f1_score,
                             precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import GroupShuffleSplit, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from xgboost import XGBClassifier

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
from features import CATEGORICAL, MODEL_FEATURES, NUMERIC, season_to_year  # noqa: E402

SEED = 42
DATA = ROOT / "data" / "ipl_dynamic_match_prediction.csv"
OUT_DIR = ROOT / "output"
FIG_DIR = ROOT / "docs" / "figures"
MODEL_PATH = ROOT / "backend" / "models" / "ipl_best_model.pkl"
SCHEMA_PATH = ROOT / "backend" / "models" / "feature_schema.json"
TARGET = "target_team_won"


def load() -> pd.DataFrame:
    df = pd.read_csv(DATA)
    df["season_year"] = df["season"].map(season_to_year)
    df["city"] = df["city"].fillna("Unknown")
    # Match key: season + venue + the two teams (order-free) + toss winner.
    a = np.where(df.batting_team < df.bowling_team,
                 df.batting_team + "|" + df.bowling_team,
                 df.bowling_team + "|" + df.batting_team)
    df["match_key"] = (df["season"].astype(str) + "|" + df["venue"] + "|" + a
                       + "|" + df["toss_winner"])
    return df


def make_pipeline(estimator) -> Pipeline:
    pre = ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
        ("num", "passthrough", NUMERIC),
    ])
    return Pipeline([("preprocess", pre), ("model", estimator)])


def evaluate(pipe, X_te, y_te) -> dict:
    proba = pipe.predict_proba(X_te)[:, 1]
    pred = (proba >= 0.5).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_te, pred).ravel()
    return {
        "accuracy": accuracy_score(y_te, pred),
        "precision": precision_score(y_te, pred, zero_division=0),
        "recall": recall_score(y_te, pred, zero_division=0),
        "f1_score": f1_score(y_te, pred, zero_division=0),
        "roc_auc": roc_auc_score(y_te, proba),
        "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
    }


def build_lookups(df: pd.DataFrame) -> dict:
    venue_city = (df[df.city != "Unknown"].groupby("venue")["city"]
                  .agg(lambda s: s.mode().iloc[0]).to_dict())
    return {
        "venue_city": venue_city,
        "team_avg": df.groupby("batting_team")["team_average_match_score_state"].mean().to_dict(),
        "venue_avg": df.groupby("venue")["venue_average_score_state"].mean().to_dict(),
        "defaults": {
            "batter_recent_run_average": float(df["batter_recent_run_average"].median()),
            "bowler_recent_wicket_rate": float(df["bowler_recent_wicket_rate"].median()),
            "team_average_match_score_state": float(df["team_average_match_score_state"].median()),
            "venue_average_score_state": float(df["venue_average_score_state"].median()),
        },
    }


def build_schema(df: pd.DataFrame) -> dict:
    def opts(col):
        return df[col].value_counts().index.tolist()

    teams = sorted(set(df.batting_team) | set(df.bowling_team))
    last = int(df.season_year.max())
    return {
        "fields": [
            {"name": "season_year", "label": "Season (year)", "kind": "number",
             "min": int(df.season_year.min()), "max": last + 1, "default": last},
            {"name": "venue", "label": "Venue", "kind": "category", "options": sorted(df.venue.unique())},
            {"name": "batting_team", "label": "Batting team", "kind": "category", "options": teams},
            {"name": "bowling_team", "label": "Bowling team", "kind": "category", "options": teams},
            {"name": "toss_winner", "label": "Toss winner", "kind": "category", "options": teams},
            {"name": "toss_decision", "label": "Toss decision", "kind": "category", "options": ["bat", "field"]},
            {"name": "over", "label": "Over completed/in progress (0-19)", "kind": "number", "min": 0, "max": 19},
            {"name": "ball_in_over", "label": "Ball in over (1-6)", "kind": "number", "min": 1, "max": 6},
            {"name": "current_score", "label": "Current score", "kind": "number", "min": 0, "max": 300},
            {"name": "wickets_lost", "label": "Wickets lost", "kind": "number", "min": 0, "max": 10},
            {"name": "last_5_runs", "label": "Runs in last 5 balls", "kind": "number", "min": 0, "max": 30},
            {"name": "last_5_wickets", "label": "Wickets in last 5 balls", "kind": "number", "min": 0, "max": 5},
            {"name": "batter_recent_run_average", "label": "Batter recent runs/ball avg (optional)",
             "kind": "number", "min": 0, "max": 15, "required": False},
            {"name": "bowler_recent_wicket_rate", "label": "Bowler recent wicket rate (optional)",
             "kind": "number", "min": 0, "max": 1, "required": False},
        ]
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--experiment", default="tuned-rf")
    ap.add_argument("--rf-n-estimators", type=int, default=300)
    ap.add_argument("--rf-max-depth", type=int, default=8)
    ap.add_argument("--rf-min-samples-leaf", type=int, default=50)
    ap.add_argument("--xgb-n-estimators", type=int, default=300)
    ap.add_argument("--xgb-max-depth", type=int, default=6)
    ap.add_argument("--no-save", action="store_true", help="skip writing the model files")
    args = ap.parse_args()

    df = load()
    X, y, groups = df[MODEL_FEATURES], df[TARGET], df["match_key"]
    print(f"rows={len(df):,} features={len(MODEL_FEATURES)} matches={groups.nunique():,}")

    gss = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=SEED)
    g_tr, g_te = next(gss.split(X, y, groups))
    r_tr, r_te = train_test_split(np.arange(len(df)), test_size=0.2,
                                  random_state=SEED, stratify=y)
    splits = {"grouped": (g_tr, g_te), "random": (r_tr, r_te)}

    estimators = {
        "Random Forest": lambda: RandomForestClassifier(
            n_estimators=args.rf_n_estimators, max_depth=args.rf_max_depth,
            min_samples_leaf=args.rf_min_samples_leaf, n_jobs=-1, random_state=SEED),
        "XGBoost": lambda: XGBClassifier(
            n_estimators=args.xgb_n_estimators, max_depth=args.xgb_max_depth,
            learning_rate=0.1, subsample=0.8, colsample_bytree=0.8,
            tree_method="hist", eval_metric="logloss", n_jobs=-1, random_state=SEED),
    }

    rows, fitted = [], {}
    for name, make in estimators.items():
        for split_name, (tr, te) in splits.items():
            pipe = make_pipeline(make())
            pipe.fit(X.iloc[tr], y.iloc[tr])
            m = evaluate(pipe, X.iloc[te], y.iloc[te])
            rows.append({"experiment": args.experiment, "model": name, "split": split_name, **m})
            print(f"{name:14s} {split_name:8s} acc={m['accuracy']:.4f} "
                  f"prec={m['precision']:.4f} rec={m['recall']:.4f} "
                  f"f1={m['f1_score']:.4f} auc={m['roc_auc']:.4f}")
            if split_name == "grouped":
                fitted[name] = pipe

    res = pd.DataFrame(rows)
    OUT_DIR.mkdir(exist_ok=True)
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    res.round(4).to_csv(OUT_DIR / "model_results.csv", index=False)

    log_path = OUT_DIR / "experiment_log.csv"
    log = pd.read_csv(log_path) if log_path.exists() else pd.DataFrame()
    if len(log):
        log = log[log["experiment"] != args.experiment]
    pd.concat([log, res.round(4)], ignore_index=True).to_csv(log_path, index=False)

    # Pick the best model on the primary (grouped) split by ROC-AUC.
    g = res[res.split == "grouped"].set_index("model")
    best_name = g["roc_auc"].idxmax()
    print(f"\nBest model (grouped ROC-AUC): {best_name}")

    # Charts for the best and for both models.
    te = splits["grouped"][1]
    fig, ax = plt.subplots(figsize=(6, 5))
    for name, pipe in fitted.items():
        RocCurveDisplay.from_predictions(y.iloc[te], pipe.predict_proba(X.iloc[te])[:, 1],
                                         name=name, ax=ax)
    ax.set_title(f"ROC curves - held-out matches ({args.experiment})")
    fig.tight_layout()
    fig.savefig(FIG_DIR / f"roc_{args.experiment}.png", dpi=120)
    plt.close(fig)
    for name, pipe in fitted.items():
        fig, ax = plt.subplots(figsize=(4.5, 4))
        ConfusionMatrixDisplay.from_predictions(y.iloc[te], pipe.predict(X.iloc[te]), ax=ax)
        ax.set_title(f"{name} - confusion matrix")
        fig.tight_layout()
        fig.savefig(FIG_DIR / f"confusion_{name.replace(' ', '_').lower()}_{args.experiment}.png", dpi=120)
        plt.close(fig)

    if args.no_save:
        return

    bundle = {
        "pipeline": fitted[best_name],
        "features": MODEL_FEATURES,
        "task": "classification",
        "model_name": best_name,
        "model_version": "1.0",
        "classes": {"0": "Batting team loses", "1": "Batting team wins"},
        "lookups": build_lookups(df),
        "metrics": {k: float(v) for k, v in g.loc[best_name].items()
                    if k in ("accuracy", "precision", "recall", "f1_score", "roc_auc")},
        "experiment": args.experiment,
    }
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, MODEL_PATH, compress=3)
    SCHEMA_PATH.write_text(json.dumps(build_schema(df), indent=2), encoding="utf-8")
    print(f"Saved {MODEL_PATH.relative_to(ROOT)} ({MODEL_PATH.stat().st_size/1e6:.1f} MB)")


if __name__ == "__main__":
    main()
