# IPL Live Match Predictor - Multi-Technology DevOps & Reproducible Research Capstone

**Author:** Muhammad Sufyan Shafiq, 231982, BSSE-VII-B - Department of Creative Technologies, BSSE Semester VII (Fall 2026)
**Repository:** https://github.com/sufyaaaaan/ipl-match-prediction (single monorepo; branches `main`, `develop`, `feature/*`)

| Tier | Technology | Folder |
|---|---|---|
| User interface | Angular 22 (served by nginx) | [`frontend/`](frontend) |
| Application backend | **PHP 8.3** (Composer, PHPUnit, PHPStan) on Apache, SQLite | [`backend-php/`](backend-php) |
| Research model service | Python / Flask / scikit-learn Random Forest `.pkl` | [`ml-service/`](ml-service) (source in [`backend/`](backend)) |
| Dataset | IPL ball-by-ball, 290,752 x 40 (documented sample committed) | [`dataset/`](dataset) |
| Configuration management | Ansible | [`ansible/`](ansible) |
| Journal manuscript | LaTeX (IEEEtran) + compiled PDF | [`paper/`](paper) |
| Pipelines | GitHub Actions (3 + 2 supporting) | [`.github/workflows/`](.github/workflows) |

The earlier lab series (Git, Flask+Angular, Docker, Pages) is documented in [docs/LABS.md](docs/LABS.md) and
[docs/lab-readme.md](docs/lab-readme.md).

**Project report (PDF for submission):** [report/Project_Report.pdf](report/Project_Report.pdf) (LaTeX source in [`report/`](report)) - covers all five modules with screenshots and terminal evidence.

---

## 1. Research contribution and dataset

**Title:** Dynamic IPL Match Outcome Prediction from Ball-by-Ball State using Random Forest and XGBoost.
**Problem:** after any delivery of an IPL innings, estimate the probability that the batting side goes on to win.
**Baseline literature:** ball-by-ball and pre-match IPL prediction studies (Goel et al., *J. Sports Analytics* 7(3), 2021;
Srikantaiah et al., arXiv:2110.01395; Chakwate & Madhan, arXiv:2011.02122) - see
[docs/research_validation.md](docs/research_validation.md).
**Contribution:** (i) a match-grouped evaluation that avoids ball-by-ball leakage (XGBoost scores 0.905 accuracy on a random
row split but 0.598 on held-out matches); (ii) a Random Forest model served through a production-style PHP + Angular + Docker
pipeline with reproducible CI/CD, cloud deployment and Ansible configuration.

**Dataset:** 290,752 rows x 40 columns, 1,198 matches, 2007/08-2025, target `target_team_won` (51.1 % / 48.9 %). The 104 MB file
exceeds GitHub's 100 MB limit, so [`dataset/`](dataset) holds a seeded 5,000-row sample with the same schema, the 240-scenario catalogue
used by the app, a [data dictionary](dataset/DATA_DICTIONARY.md) and validation scripts.

**Empirical evaluation** (80/20 split holding out whole matches, seed 42; `output/model_results.csv`):

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| **Random Forest (selected)** | 0.6426 | 0.6356 | 0.6310 | 0.6333 | **0.7037** |
| XGBoost | 0.5984 | 0.5900 | 0.5858 | 0.5879 | 0.6424 |

Confusion matrices and ROC curves: [docs/figures/](docs/figures). Technical report: [docs/technical_report.md](docs/technical_report.md).
These numbers describe this dataset and protocol only; the app is a research prototype, not betting advice.

## 2. Multi-technology architecture

```mermaid
flowchart LR
  B[Browser] -->|HTTP :4200 / :80| N["frontend<br/>nginx + Angular"]
  N -->|"/api/* proxy"| P["php-backend<br/>Apache + PHP 8.3"]
  P -->|"curl HTTP /predict /schema"| M["ml-service<br/>Flask + gunicorn + .pkl"]
  P --- D[("SQLite volume<br/>users, sessions, catalog,<br/>prediction history")]
  subgraph net["Docker bridge network ipl-net"]
    N
    P
    M
    D
  end
```

* **Angular -> PHP:** the UI calls relative `/api/...`; nginx proxies to `php-backend` (`API_UPSTREAM`). The PHP API also answers
  directly on `:8080` with CORS limited to `CORS_ORIGINS` (pre-flight, `Authorization` and `Content-Type` allowed).
* **PHP -> Flask:** PHP owns accounts (bcrypt hashes, expiring bearer tokens), the catalogue and prediction history, then calls the model
  service over the private network (`ML_SERVICE_URL=http://ml-service:5000`) and stores each result. Model validation errors become 422,
  an outage becomes 502.
* **Flask:** loads `ipl_best_model.pkl`, rebuilds 33 features from 14 raw inputs ([`backend/features.py`](backend/features.py)).

PHP endpoints: `GET /api/health|hello|schema|matches|matches/{id}`, `POST /api/auth/register|login|logout`, `GET /api/auth/me`,
`POST /api/predict` (auth), `GET /api/predictions[/{id}]` (auth).

## 3. Local and Docker Compose guide

### Docker Compose (one command)
```bash
cp .env.example .env            # optional: every variable has a default; edit ports/origins here
docker compose up -d --build    # builds ml-service, php-backend, frontend and starts them in dependency order
docker compose ps               # all three should be (healthy)
tests/e2e/e2e.sh                # 33 end-to-end checks against the running stack
docker compose down             # add -v to also delete the SQLite volume
```
UI http://localhost:4200 - PHP API http://localhost:8080/api/health - model service http://localhost:5100/health.
macOS reserves port 5000 (AirPlay), hence the `ML_PORT=5100` default. Images are tagged `ipl/<service>:${IMAGE_TAG}` (default
`1.0.0`) and `:latest`. All runtime settings come from `.env` ([`.env.example`](.env.example) documents each one; no secrets are needed).

### Without Docker
```bash
# model service
python -m venv .venv && source .venv/bin/activate && pip install -r backend/requirements.txt
HOST=127.0.0.1 python backend/app.py &                                   # :5000
# PHP backend (needs PHP >= 8.2 with curl + pdo_sqlite, and Composer)
cd backend-php && composer install
ML_SERVICE_URL=http://127.0.0.1:5000 CORS_ORIGINS=http://localhost:4200 php -S 127.0.0.1:8080 -t public &
# frontend (dev server proxies /api to :8080)
cd ../frontend && npm ci && npm start                                    # :4200
```
Tests: `cd backend-php && composer lint && composer stan && composer test` - `cd frontend && npm run lint && npm test -- --watch=false` -
`python -m pytest -q backend/tests && python -m unittest discover -s tests`.

## 4. Decoupled and combined CI/CD evidence

| Pipeline | File | Trigger (path filter) | What it does |
|---|---|---|---|
| 1 Backend | [`backend-ci.yml`](.github/workflows/backend-ci.yml) | `backend-php/**` only | setup PHP 8.3, `composer install`, `php -l`, PHPStan level 8, PHPUnit (13 tests), archive build |
| 2 Frontend | [`frontend-ci.yml`](.github/workflows/frontend-ci.yml) | `frontend/**` only | setup Node 24, `npm ci`, ESLint, unit tests (8), production build |
| 3 Integration | [`integration-e2e.yml`](.github/workflows/integration-e2e.yml) | every push/PR to `main`/`develop` | `docker compose up -d --build --wait`, 33 E2E assertions; **`deploy` job `needs: e2e`** |

Supporting: [`ml-ci.yml`](.github/workflows/ml-ci.yml) (Flask/feature tests), [`python-test.yml`](.github/workflows/python-test.yml) (Lab 4),
[`lab11-docker.yml`](.github/workflows/lab11-docker.yml), [`pages.yml`](.github/workflows/pages.yml) (static demo).

**Failure isolation.** The first two workflows have disjoint path filters and no shared jobs, so a PHP failure cannot start, pass or fail
the frontend pipeline. This is demonstrated on the branch `feature/php-failure-isolation` (see
[docs/evidence/failure-isolation.md](docs/evidence/failure-isolation.md)). **Deployment gate:** the `deploy` job lists `needs: e2e` and only runs on
`main` when the repository variable `DEPLOY_ENABLED=true`, so any failed E2E assertion blocks it.

Green runs (real GitHub Actions pages):

![backend-ci](docs/evidence/actions-backend-ci.png)
![frontend-ci](docs/evidence/actions-frontend-ci.png)
![integration-e2e](docs/evidence/actions-integration-e2e.png)

Local evidence: [`docker compose ps` + image tags](docs/evidence/docker-compose-ps.txt), [E2E run](docs/evidence/e2e-local-run.txt),
[PHPUnit + PHPStan](docs/evidence/phpunit.txt). UI flow (register -> sign in -> catalogue -> prediction -> history):
![sign in](docs/evidence/ui-1-signin.png) ![catalog](docs/evidence/ui-2-catalog.png)
![prediction](docs/evidence/ui-3-prediction.png) ![history](docs/evidence/ui-4-history.png)

## 5. AWS EC2 and Ansible proof of work

### AWS EC2
See [infra/aws/README.md](infra/aws/README.md) for the exact runbook. Summary of the design: Ubuntu 24.04 EC2 instance, key-pair SSH,
Docker Engine + Compose plugin installed by [`bootstrap.sh`](infra/aws/bootstrap.sh), the stack started with
`docker compose` using [`compose.prod.yaml`](compose.prod.yaml) so only nginx on port 80 is published (PHP and Flask bind to loopback).
Security group inbound rules: **22/tcp from the operator's IP only, 80/tcp and 443/tcp from anywhere; nothing else.**

**Live deployment (AWS ap-southeast-2, Sydney):** http://16.178.119.197/ - API health: http://16.178.119.197/api/health
*(a `t3.small` billed hourly; it may be stopped after grading, and the IP changes if it is stopped and restarted)*

| Item | Value |
|---|---|
| Instance | `i-0fac4e3b4c5bc5f86`, `t3.small` (2 vCPU, 2 GiB + 2 GiB swap), Ubuntu 24.04, 20 GiB gp3 |
| Software | Docker Engine 29.10.2 + Compose v5.8.1, installed by [`bootstrap.sh`](infra/aws/bootstrap.sh) |
| Security group `sg-044e51eafdbc47fb5` inbound | **22/tcp from the operator's single IP (/32)**, **80/tcp and 443/tcp from anywhere**, nothing else |
| Exposure | only nginx publishes port 80; PHP (8080) and Flask (5100) bind to loopback - [no response from the internet](docs/evidence/ec2-closed-ports.txt) |
| Verification | **33/33 E2E checks pass against the public IP** ([log](docs/evidence/e2e-aws-run.txt)); `docker compose ps`: all healthy ([host record](docs/evidence/ec2-host.txt)) |

Full record, including two defects the deployment exposed and fixed: [docs/evidence/aws-ec2-details.md](docs/evidence/aws-ec2-details.md).
**Screenshots (taken from the live deployment):**

| Instance details (t3.small, running, public IP, IMDSv2 required) | Security Group inbound rules (22 from one /32, 80, 443) |
|---|---|
| ![instance](docs/evidence/aws-1-instance-details.jpg) | ![sg](docs/evidence/aws-2-security-group-inbound.jpg) |

| Live site served from the EC2 public IP | Public catalog served by the PHP backend from the EC2 host |
|---|---|
| ![home](docs/evidence/aws-3-live-site-home.jpg) | ![catalog](docs/evidence/aws-4-live-site-catalog.jpg) |

### Ansible
```bash
python -m venv ~/.venvs-ansible && ~/.venvs-ansible/bin/pip install ansible-core
ansible-galaxy collection install -r ansible/requirements.yml
cd ansible && ansible-playbook install_monitoring.yml       # installs + verifies htop and curl in all three containers
```
[`inventory.ini`](ansible/inventory.ini) targets `ipl-ml-service`, `ipl-php-backend` and `ipl-frontend` through the
`community.docker.docker` connection plugin (set `DOCKER_HOST=ssh://ubuntu@<ec2-ip>` to run it against the EC2 host). The images contain no Python,
so [`install_monitoring.yml`](ansible/install_monitoring.yml) uses `raw`, detects `apt`/`apk`, and verifies each tool. Captured output:
[first run - `changed=1` per container](docs/ansible_run1.txt), [second run - `changed=0` (idempotent)](docs/ansible_run2.txt).
The same playbook against the **EC2 containers** over `DOCKER_HOST=ssh://`: [run 1](docs/ansible_ec2_run1.txt) `changed=1` x3, [run 2](docs/ansible_ec2_run2.txt) `changed=0` x3.

## 6. Research manuscript and citation

* Source: [`paper/Journal_Manuscript.tex`](paper/Journal_Manuscript.tex), [`paper/references.bib`](paper/references.bib), [`paper/figures/`](paper/figures)
* **Compiled PDF:** [`paper/Journal_Manuscript.pdf`](paper/Journal_Manuscript.pdf) (IEEEtran journal class; compile with `tectonic paper/Journal_Manuscript.tex` or upload `paper/` to Overleaf)
* Cite as: M. S. Shafiq, "Dynamic IPL Match Outcome Prediction from Ball-by-Ball State: A Reproducible Random Forest and XGBoost System with a
  PHP/Angular/Docker/AWS Delivery Pipeline," BSSE Semester VII capstone manuscript, Dept. of Creative Technologies, 2026. Formatted for IEEE journals (IEEEtran); not yet submitted to a journal.

## Repository layout
```
backend-php/  ml-service/  frontend/  dataset/  ansible/  paper/  infra/aws/  tests/e2e/
backend/ (Flask model code, reused by ml-service)   ml/ (EDA + training)   docs/   labs/   output/
.github/workflows/{backend-ci,frontend-ci,integration-e2e}.yml   compose.yaml   compose.prod.yaml   .env.example
```

## Limitations
Ball-by-ball state omits the chase target, player quality and pitch, so accuracy on unseen matches is modest (about 64 %). Authentication is
opaque server-side tokens in SQLite - fine for a prototype, not a hardened identity system. Not betting advice.
