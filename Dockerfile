# Container for Google Cloud Run
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Cloud Run sets $PORT (8080). One worker keeps memory low; threads handle concurrent users.
CMD exec gunicorn --bind :$PORT --workers 1 --threads 8 --timeout 0 app:server
