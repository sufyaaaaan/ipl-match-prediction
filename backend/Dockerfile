FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py features.py ./
COPY models ./models
EXPOSE 5000
ENV HOST=0.0.0.0
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "app:app"]
