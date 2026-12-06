# Step 1: official lightweight Python base image
FROM python:3.12-slim
# Step 2: working directory inside the container
WORKDIR /app
# Step 3: copy requirements first to leverage Docker layer caching
COPY requirements.txt .
# Step 4: install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt
# Step 5: copy the rest of the source
COPY . .
# Step 6: document the port
EXPOSE 5000
# Step 7: default command. APP selects v1 (app_v1.py) or v2 (app.py, default)
ARG APP=app.py
ENV APP=$APP
CMD ["sh", "-c", "python $APP"]
