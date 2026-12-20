# Python research-model microservice (Flask + gunicorn + the saved .pkl).
# Build context is ../backend (see compose.yaml): the source of this service is
# the Lab 1 Flask API, reused unchanged as the internal inference tier.
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py features.py ./
COPY models ./models
ENV HOST=0.0.0.0
EXPOSE 5000
HEALTHCHECK --interval=10s --timeout=5s --retries=6 CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/health')"
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "app:app"]
