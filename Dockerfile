FROM python:3.14-slim as builder

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    git \
    libsndfile1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /app/
RUN python -m pip install --upgrade pip
RUN python -m pip install --no-cache-dir --extra-index-url https://download.pytorch.org/whl/cu124 -r requirements.txt

# Pre-download and cache models
COPY download_model.py /app/
RUN python download_model.py

FROM python:3.14-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libsndfile1 \
    && rm -rf /var/lib/apt/lists/*

# Copy entire Python installation from builder (includes site-packages + bin)
COPY --from=builder /usr/local /usr/local

# Copy cached models from builder
COPY --from=builder /root/.cache /root/.cache

COPY server.py /app/

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8000"]
