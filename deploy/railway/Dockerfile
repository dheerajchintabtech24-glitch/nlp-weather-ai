FROM python:3.13-slim

RUN apt-get update && apt-get install -y --no-install-recommends libsndfile1 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements-railway.txt .
# CPU-only torch (the default PyPI wheel pulls in ~2 GB of CUDA libraries).
RUN pip install --no-cache-dir torch==2.11.0 --index-url https://download.pytorch.org/whl/cpu \
 && pip install --no-cache-dir -r requirements-railway.txt

COPY . .
# MALLOC_ARENA_MAX=2: glibc otherwise keeps one malloc arena per request thread, which inflates resident
# memory of a threaded server without changing what it computes.
ENV PYTHONUNBUFFERED=1 \
    PYTHONIOENCODING=utf-8 \
    HF_HOME=/app/.cache/huggingface \
    MALLOC_ARENA_MAX=2

# Fetches the MuRIL weights from the Railway bucket (too large for `railway up`), then starts the site on $PORT.
CMD ["python", "fetch_model.py"]
