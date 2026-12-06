# Technical report - IPL live match outcome prediction

## 1. Problem and data
Predict, after every delivery, whether the batting side wins the match. 290,752 delivery-level rows, 40 columns, 1,198 matches (inferred from season/venue/teams/toss), 19 seasons, balanced classes.

## 2. Method
Preprocessing: one-hot for 9 categorical columns; 24 numeric columns; player names and three redundant columns dropped. Models: Random Forest and XGBoost (selection rationale: `research_validation.md`). Evaluation: 80/20 split where whole matches are held out (`GroupShuffleSplit`, seed 42); a plain random 80/20 is also reported to expose leakage.

## 3. Results (held-out matches)
| Model | Accuracy | Precision | Recall | F1 | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| Random Forest (tuned) | 0.6426 | 0.6356 | 0.6310 | 0.6333 | 0.7037 |
| XGBoost | 0.5984 | 0.5900 | 0.5858 | 0.5879 | 0.6424 |

On a random row split XGBoost reaches 0.905 accuracy and RF 0.669: rows of one match sit in both sets, so boosted trees memorise match-specific states. Models should be judged on the grouped numbers. Confusion matrices: `figures/`.

## 4. Reproducibility and deployment (Lab 13)
- **Architecture:** Angular 22 single-page app -> nginx (container) -> `/api/*` -> Flask 3.1 + gunicorn (container) -> scikit-learn pipeline loaded from `ipl_best_model.pkl`.
- **Technologies:** Python 3.12, scikit-learn 1.9, XGBoost 3.4, Flask, Node 24, Angular 22.3, Docker, Docker Compose, GitHub Actions.
- **Containers:** `backend/Dockerfile` (python:3.12-slim, gunicorn), `frontend/Dockerfile` (multi-stage node -> nginx), `compose.yaml` (backend healthcheck; frontend waits for it); `.dockerignore` files keep venv, node_modules and caches out of build contexts. The 104 MB dataset is excluded from Git and Docker.
- **Repository / CI:** one root repo; `ci.yml` runs 13 backend tests and 3 Angular tests and builds the app; `python-test.yml` runs the lab's unit tests; `docker-build.yml` builds both images, brings the stack up, and requests `/health`, `/api/predict` and the page through nginx.
- **Evidence:** green runs listed in `LABS.md`.
- **What this does and does not show:** a green run shows the configured images build, the containers start and answer requests on a clean runner. It is not evidence of model accuracy beyond section 3, production readiness, public hosting or continuous deployment. Nothing is pushed to a registry or deployed.
- **Issues met:** `xgboost` needed the OpenMP runtime on macOS (`brew install libomp`); GitHub Pages unavailable on a private repo; no local Docker, so container checks ran on GitHub-hosted runners.

## 5. Limitations
Match-state features omit the chase target, player strength and pitch; `team_average_match_score_state` and `venue_average_score_state` are dataset aggregates whose construction is not documented in the data file. Single split and seed; no confidence intervals. Research prototype only.
