# IPL Live Match Predictor

End-to-end machine-learning project: predict the chance that the **batting side wins an IPL match**
from the current ball-by-ball state. It covers the DevOps lab series: Git/GitHub, collaborative ML
workflow, CI, Angular + Flask, Docker and Docker Compose.

```
Browser (Angular, :4200)  -->  /api/predict  -->  Flask API (:5000)  -->  Random Forest pipeline (.pkl)
```

**Live static demo (form only, predictions disabled):** https://sufyaaaaan.github.io/ipl-match-prediction/

## Dataset
`IPL_Dynamic_Match_Prediction_Final_Dataset.csv`: 290,752 rows x 40 columns, target `target_team_won`
(1 = batting team wins). The file (104 MB) is **not committed** (GitHub's limit is 100 MB). Place it at
`data/ipl_dynamic_match_prediction.csv` to retrain. `data/fixture_rows.csv` (300 rows) is committed for tests.
Literature validation and model rationale: [docs/research_validation.md](docs/research_validation.md).

## Models and results (80/20, whole matches held out)
Two models were trained and compared (Random Forest, XGBoost) on 33 model features.

| Experiment | Model | Accuracy | Precision | Recall | F1 | ROC-AUC |
|------------|-------|---------:|----------:|-------:|---:|--------:|
| baseline | Random Forest | 0.6438 | 0.6347 | 0.6403 | 0.6375 | 0.7021 |
| baseline | XGBoost | 0.5984 | 0.5900 | 0.5858 | 0.5879 | 0.6424 |
| tuned-rf | **Random Forest** | 0.6426 | 0.6356 | 0.6310 | 0.6333 | **0.7037** |
| tuned-rf | XGBoost | 0.5984 | 0.5900 | 0.5858 | 0.5879 | 0.6424 |

The tuned Random Forest changed results by under one percentage point ([comparison](docs/model_comparison.md)).

**Selected model: Random Forest (tuned-rf)**, saved to `backend/models/ipl_best_model.pkl`.
A plain random row split gives XGBoost 0.905 accuracy because rows from the same match leak between
train and test; that number is *not* a fair estimate, which is why matches are grouped.
Confusion matrices and ROC curves are in `docs/figures/`; raw numbers in `output/model_results.csv`.
These are results for this dataset and evaluation only, not a general claim about match prediction.

## Run locally
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements.txt
python backend/app.py                       # Terminal 1 - API on :5000
cd frontend && npm ci
npx ng serve --proxy-config proxy.conf.json # Terminal 2 - UI on :4200
```
Retrain: `python ml/train.py` (needs the dataset). API check:
`curl -X POST localhost:5000/predict -H "Content-Type: application/json" --data-binary @backend/test_payload.json`

## Run with Docker
```bash
docker compose up --build      # on macOS use BACKEND_PORT=5004 (AirPlay owns :5000). UI http://localhost:4200, API http://localhost:5000/health
docker compose down
```

## Tests
```bash
python -m pytest -q backend/tests            # API + feature-derivation tests
python -m unittest discover -s tests -v      # Lab 4 utility tests
cd frontend && npm test -- --watch=false     # Angular unit tests
```

## Repository layout
`backend/` Flask API, features, model | `frontend/` Angular app | `ml/` EDA + training |
`output/` metrics CSVs | `docs/` research notes, figures, lab evidence | `labs/lab11-docker-flask/` Lab 11 |
`.github/workflows/` CI | `compose.yaml` Docker Compose.

## Limitations
Research/teaching prototype. Ball-by-ball state does not capture the chase target, player quality,
or pitch conditions, so accuracy is modest (about 64% on unseen matches). Not betting advice.
