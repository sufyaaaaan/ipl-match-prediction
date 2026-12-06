# Lab-by-lab evidence

Repository: https://github.com/sufyaaaaan/ipl-match-prediction  - Lab 3 practice repo: https://github.com/sufyaaaaan/git-repo 

Legend: **Done** = executed and verified here | **Partly** = done with a stated difference | **You** = needs something only you can supply.

## Lab 0 / Lab 1 - dataset, two models, web app, GitHub
| Requirement | Status | Evidence |
|---|---|---|
| Dataset >= 100k rows, >= 35 features | Done | 290,752 x 40, `docs/eda_summary.txt` |
| Understand inputs, identify target | Done | target `target_team_won`; `docs/research_validation.md` |
| Validate through research papers; pick two models | Done | `docs/research_validation.md` (papers found by search; abstracts only) |
| Train/test 80/20, Precision/Accuracy/Recall/F1/AUC-ROC/Confusion matrix | Done | `ml/train.py`, `output/model_results.csv`, `docs/figures/` |
| Compare and select best, save `.pkl` | Done | Random Forest -> `backend/models/ipl_best_model.pkl` |
| Web app taking inputs, calling the model, showing prediction | Done | Angular form + Flask API (verified in browser) |
| GitHub repo with source, `.pkl`, requirements, README | Done | repo root |

## Lab 3 (manual titled "Lab 03 - Git and GitHub") - separate repo `git-repo`
Done: init, status, add, commit, remote, push, edit-and-push, remote edit, pull/fetch, **real merge conflict resolved**, history graph, `.gitignore`.
Full command transcript: `docs/lab3_git_transcript.txt`.
Partly: Git was driven from the command line, not Git Bash/VS Code buttons; the GitHub Desktop step (sections 61-70) is a GUI, so the same commit was made with the CLI. Remote edits were made through the GitHub contents API (what the web editor calls). Install and sign-in steps (6, 8, 62-63) are yours.

## Lab 4 (manual titled "Lab 2") - collaborative ML on GitHub
| Part | Status | Evidence |
|---|---|---|
| A-C prepare project, README, requirements, `.gitignore` | Done | repo root |
| D-E repository and upload | Done | commit history on `main` |
| F-G collaborator | Partly | No second GitHub account available; documented self-review (you chose this) |
| H branch + controlled ML change | Done | branch `improve-random-forest` |
| I-J Pull Request, review, merge | Partly | [PR #5](https://github.com/sufyaaaaan/ipl-match-prediction/pull/5) merged; GitHub blocks self-approval so there is a review comment, not an Approve |
| K metrics tracking, comparison, history, tags | Done | `output/*.csv`, `docs/model_comparison.md`, tags `v1.0`, `v1.1` |
| L Issues linked to PR | Done | issues #1-#4; PR #5 closed #1 |
| M GitHub Actions CI incl. failing test then fix | Done | `.github/workflows/python-test.yml`; branch `practice/failing-ci-demo` has the failing run followed by the passing run |

## Lab 11 - Docker (separate: `labs/lab11-docker-flask/`)
Done and verified **locally with Docker Desktop 29.10.1** and again on a GitHub runner: Dockerfile (slim base, ordered COPY, EXPOSE, CMD); `/info` endpoint filled with Muhammad Sufyan Shafiq / 231982 / BSSE-VII-B; images `flask-demo:v1` (no `/info`, returns 404) and `flask-demo:v2`; both containers running at once.
Difference: macOS AirPlay Receiver occupies host port 5000 (and 5001 was in use), so locally v1 ran on **5002** and v2 on **5003**; the CI job uses the lab's 5000/5001. Take your screenshots from `docker --version`, `docker ps`, `docker images` and http://localhost:5003/info.
Bug found and fixed while verifying: the Dockerfile ignored `--build-arg APP`, so v1 was secretly running v2's code; CI now asserts v1 returns 404 on `/info`.
Still yours: the optional Docker Hub push (`docker login` needs your credentials).

## Lab 12 manual (ML Full-Stack CI/CD: Flask + Angular + Actions + Pages)
| Stage | Status | Evidence |
|---|---|---|
| 1-3 plan, tools, workspace | Done | `docs/environment.txt` |
| 4-5 bundle, payload, direct inference | Done | model bundle + `backend/test_payload.json`, `data/sample_inputs.csv` |
| 6-7 Flask API, API tests | Done | `backend/app.py`, `backend/tests/` (13 pass) |
| 8-10 Angular form, proxy, end-to-end | Done | `frontend/`; verified live in a browser |
| 11-12 root repo, push | Done | |
| 13 CI | Done | `ci.yml`: backend tests incl. model tests, Angular tests + build + artifact |
| 14 GitHub Pages | Done | Repo made public; `pages.yml` deploys the static Angular build - live at https://sufyaaaaan.github.io/ipl-match-prediction/ (form renders, prediction button disabled with a notice, as the manual specifies) |
| 15 README, report | Done | `README.md`, `docs/technical_report.md` |
Differences: Python 3.12 / Node 24 / Angular 22.3 on macOS instead of Windows paths; the "Terminal 1/2/3" setup was run as background processes.

## Lab 13 - Angular + Flask + Docker + Compose + Actions
Done: Angular frontend, Flask backend with Flask-CORS, `/api` routes, Dockerfiles + `.dockerignore`, `compose.yaml`, one root repo, `docker-build.yml` (builds both images, starts the stack, smoke-tests the API through nginx).
Evidence: green runs of *Full Stack Docker Build*: https://github.com/sufyaaaaan/ipl-match-prediction/actions/runs/47666404241 (after merge) and .../47665668197 (first push).
Differences from the manual: the frontend image is a production nginx build (multi-stage) rather than `ng serve`; the browser calls `/api/...` and nginx forwards to Flask, so Flask-CORS is only needed for direct calls on port 4200->5000.
Also verified locally with `docker compose up --build --wait`: both containers healthy; `/api/health`, `/api/predict` and the page answered through nginx on :4200. Set `BACKEND_PORT=5004` locally because AirPlay uses 5000 (`BACKEND_PORT=5004 docker compose up --build`).
