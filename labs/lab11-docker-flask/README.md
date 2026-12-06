# Lab 11 - Docker & containerization (Flask microservice)

Separate from the main project. Implements the graded exercise:

| Task | Where |
|------|-------|
| A - `/info` endpoint with student + research metadata | `app.py`, `student_info.json` |
| B - rebuild as `flask-demo:v2` | `docker build -t flask-demo:v2 .` |
| C - v1 on port 5000, v2 on port 5001 concurrently | commands below |
| D - verify both endpoints | `curl localhost:5000`, `curl localhost:5001/info` |

```bash
docker build --build-arg APP=app_v1.py -t flask-demo:v1 .   # v1: original app, no /info
docker build -t flask-demo:v2 .
docker run -d -p 5000:5000 --name flask-container-v1 flask-demo:v1
docker run -d -p 5001:5000 --name flask-container-v2 flask-demo:v2
curl http://localhost:5000
curl http://localhost:5001/info
docker ps && docker images
```

Edit `student_info.json` with your name, roll number and section before taking
your screenshots. CI (`.github/workflows/docker-build.yml`) builds both image
versions and runs both containers side by side as an automated verification.
