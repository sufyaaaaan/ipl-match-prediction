"""Flask REST API serving the saved IPL match-outcome model.

Endpoints (each is available both at /x and /api/x):
  GET  /health   liveness + model metadata
  GET  /schema   input form schema (field names, ranges, allowed categories)
  GET  /hello    Lab 13 connectivity check
  POST /predict  JSON body of raw match-state fields -> win probability
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import joblib
import pandas as pd
from flask import Blueprint, Flask, jsonify, request
from flask_cors import CORS

from features import MODEL_FEATURES, RAW_FIELDS, OPTIONAL_RAW, derive_features

BASE = Path(__file__).resolve().parent
MODEL_PATH = Path(os.environ.get("MODEL_PATH", BASE / "models" / "ipl_best_model.pkl"))
SCHEMA_PATH = BASE / "models" / "feature_schema.json"

BUNDLE = joblib.load(MODEL_PATH)  # trusted artifact produced by ml/train.py
PIPELINE = BUNDLE["pipeline"]
LOOKUPS = BUNDLE["lookups"]
SCHEMA = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
FIELD_BY_NAME = {f["name"]: f for f in SCHEMA["fields"]}
assert BUNDLE["features"] == MODEL_FEATURES, "model/features.py mismatch"

DISCLAIMER = ("Research/teaching prototype. Estimates the batting side's chance of "
              "winning from the current match state; not betting advice.")

bp = Blueprint("main", __name__)


def validate(data: dict) -> list[str]:
    """Return a list of human-readable validation errors (empty if valid)."""
    errors = []
    for name in RAW_FIELDS:
        spec = FIELD_BY_NAME[name]
        value = data.get(name)
        if value is None or value == "":
            if name not in OPTIONAL_RAW:
                errors.append(f"{name} is required")
            continue
        if spec["kind"] == "category":
            if value not in spec["options"]:
                errors.append(f"{name}: '{value}' is not an allowed value")
        else:
            try:
                num = float(value)
            except (TypeError, ValueError):
                errors.append(f"{name} must be a number")
                continue
            if num < spec["min"] or num > spec["max"]:
                errors.append(f"{name} must be between {spec['min']} and {spec['max']}")
    if not errors:
        if data["batting_team"] == data["bowling_team"]:
            errors.append("batting_team and bowling_team must differ")
        if data["toss_winner"] not in (data["batting_team"], data["bowling_team"]):
            errors.append("toss_winner must be one of the two playing teams")
    return errors


@bp.get("/health")
def health():
    return jsonify(status="ok", model=BUNDLE["model_name"], version=BUNDLE["model_version"],
                   features=len(MODEL_FEATURES), inputs=len(RAW_FIELDS), task=BUNDLE["task"])


@bp.get("/hello")
def hello():
    return jsonify(message="Hello from Flask Backend!", status="success")


@bp.get("/schema")
def schema():
    return jsonify(SCHEMA)


@bp.post("/predict")
def predict():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Expected a JSON object"), 400
    extra = [k for k in data if k not in RAW_FIELDS]
    if extra:
        return jsonify(error="Input schema mismatch", extra=extra), 400
    errors = validate(data)
    if errors:
        return jsonify(error="Invalid input", details=errors), 400
    try:
        row = derive_features(data, LOOKUPS)
        frame = pd.DataFrame([[row[f] for f in MODEL_FEATURES]], columns=MODEL_FEATURES)
        proba = PIPELINE.predict_proba(frame)[0]
        win = float(proba[1])
        prediction = int(win >= 0.5)
        return jsonify(
            prediction=prediction,
            label=BUNDLE["classes"][str(prediction)],
            win_probability=round(win, 4),
            lose_probability=round(1 - win, 4),
            probabilities=[round(1 - win, 4), round(win, 4)],
            task=BUNDLE["task"],
            model=BUNDLE["model_name"],
            derived={k: row[k] for k in ("current_run_rate", "balls_remaining_in_innings",
                                         "match_phase", "run_rate_category")},
            disclaimer=DISCLAIMER,
        )
    except (ValueError, TypeError) as exc:
        return jsonify(error="Invalid input", detail=str(exc)), 400
    except Exception:  # pragma: no cover
        app.logger.exception("Prediction failed")
        return jsonify(error="Prediction processing failed"), 500


def create_app() -> Flask:
    flask_app = Flask(__name__)
    CORS(flask_app, origins=["http://localhost:4200", "http://127.0.0.1:4200"])
    flask_app.register_blueprint(bp)
    flask_app.register_blueprint(bp, url_prefix="/api", name="api")
    return flask_app


app = create_app()

if __name__ == "__main__":
    app.run(host=os.environ.get("HOST", "127.0.0.1"), port=5000, debug=False)
