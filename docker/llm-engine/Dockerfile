FROM python:3.11-slim

ENV PORT=8000
ENV HF_HOME=/app/hf_cache

WORKDIR /app

RUN apt-get update && apt-get install -y \
    build-essential \
    cmake \
    git \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY ./app ./app

COPY test_app.py .

CMD uvicorn app.main:app --host 0.0.0.0 --port $PORT