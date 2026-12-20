# ml-service

The research inference microservice. It is the Flask API from Lab 1 (`../backend/app.py`,
`features.py`, `models/ipl_best_model.pkl`) packaged as its own Docker image. The PHP backend
calls it over the private Docker network (`http://ml-service:5000`).

`compose.yaml` builds it with `context: ./backend` and `dockerfile: ../ml-service/Dockerfile`, so
there is a single copy of the model code. Endpoints used by PHP: `GET /schema`, `POST /predict`,
`GET /health`.
