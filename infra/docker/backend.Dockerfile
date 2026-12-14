# ==============================================================================
# GT3 RaceOps Backend — Production-oriented Multi-Stage Dockerfile
# Runtime baseline: Python 3.9-slim (matches verified local Python 3.9.11)
# ==============================================================================

FROM python:3.9-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /build

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY backend/requirements.txt ./requirements.txt
RUN pip install --upgrade pip && pip install -r requirements.txt


FROM python:3.9-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    FLASK_ENV=production \
    FLASK_DEBUG=false \
    HOST=0.0.0.0 \
    PORT=5000 \
    DATABASE_URL=sqlite:////data/raceops.db

WORKDIR /app

RUN groupadd --system raceops && useradd --system --gid raceops --create-home raceops \
    && mkdir -p /data \
    && chown -R raceops:raceops /data /app

COPY --from=builder /opt/venv /opt/venv
COPY --chown=raceops:raceops backend/app ./app
COPY --chown=raceops:raceops backend/run.py ./run.py

USER raceops

EXPOSE 5000

HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import http.client; c = http.client.HTTPConnection('127.0.0.1', 5000, timeout=3); c.request('GET', '/health'); r = c.getresponse(); raise SystemExit(0 if r.status == 200 else 1)"

CMD ["python", "run.py"]
