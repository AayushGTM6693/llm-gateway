FROM python:3.12-slim

LABEL description="LLM GATEWAY POC"

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt



COPY auth/ ./auth/
COPY cache/ ./cache/
COPY logging_utils/ ./logging_utils/
COPY models/ ./models/
COPY providers/ ./providers/
COPY main.py .
COPY config.py .

ENV PYTHONUNBUFFERED=1 \
    REDIS_URL=redis://redis:6379/0 \
    CACHE_TTL_SECONDS=3600


HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import httpx; httpx.get('http://localhost:8000/health')" || exit 1


CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]


