FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential curl libpq-dev \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 1000 appuser \
    && mkdir -p /data/uploads /data/artifacts \
    && chown -R appuser:appuser /data /app

COPY requirements.txt .
# Install without heavy Docling first for faster local deploys; OCR falls back to pypdf/txt
RUN grep -v '^docling==' requirements.txt > /tmp/req.txt \
    && pip install --no-cache-dir -r /tmp/req.txt \
    && rm -f /tmp/req.txt

COPY --chown=appuser:appuser alembic.ini .
COPY --chown=appuser:appuser alembic/ ./alembic/
COPY --chown=appuser:appuser app/ ./app/

ENV PYTHONPATH=/app
ENV SERVICE_ROLE=api

# Run as root in containers so bind/named volumes under /data are writable.
# Harden ownership of shipped app code for non-root local runs if needed.
# USER appuser

CMD ["sh", "-c", "mkdir -p /data/uploads /data/artifacts && if [ \"$SERVICE_ROLE\" = \"migrate\" ]; then alembic upgrade head; elif [ \"$SERVICE_ROLE\" = \"worker\" ]; then celery -A app.workers.tasks.celery_app worker -Q fast,heavy -c 2 -l info; elif [ \"$SERVICE_ROLE\" = \"beat\" ]; then celery -A app.workers.tasks.celery_app beat -l info; else uvicorn app.main:app --host 0.0.0.0 --port 8000; fi"]
