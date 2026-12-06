import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from app import app  # noqa: E402

PAYLOAD = json.loads((ROOT / "backend/test_payload.json").read_text(encoding="utf-8"))
client = app.test_client()


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.get_json()["status"] == "ok"


def test_api_prefix_alias():
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/hello").get_json()["status"] == "success"


def test_schema_lists_fields():
    names = [f["name"] for f in client.get("/schema").get_json()["fields"]]
    assert "venue" in names and "current_score" in names


def test_predict_valid():
    r = client.post("/predict", json=PAYLOAD)
    assert r.status_code == 200, r.get_json()
    body = r.get_json()
    assert body["prediction"] in (0, 1)
    assert abs(body["win_probability"] + body["lose_probability"] - 1) < 1e-3


def test_predict_missing_feature():
    bad = dict(PAYLOAD)
    bad.pop("venue")
    r = client.post("/predict", json=bad)
    assert r.status_code == 400


def test_predict_extra_feature():
    r = client.post("/predict", json={**PAYLOAD, "target_team_won": 1})
    assert r.status_code == 400


def test_predict_out_of_range():
    r = client.post("/predict", json={**PAYLOAD, "wickets_lost": 11})
    assert r.status_code == 400


def test_predict_same_teams():
    r = client.post("/predict", json={**PAYLOAD, "bowling_team": PAYLOAD["batting_team"]})
    assert r.status_code == 400


def test_predict_invalid_json():
    r = client.post("/predict", data="not-json", content_type="application/json")
    assert r.status_code == 400


def test_more_wickets_lowers_win_chance():
    low = client.post("/predict", json={**PAYLOAD, "wickets_lost": 8}).get_json()
    high = client.post("/predict", json={**PAYLOAD, "wickets_lost": 1}).get_json()
    assert high["win_probability"] > low["win_probability"]
