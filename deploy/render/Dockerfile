# syntax=docker/dockerfile:1
# SafeSpeak PES for a free single-container host (Render): nginx + FastAPI + the React build.
# PostgreSQL is external (DATABASE_URL). See docs/deployment.md. Build context: repository root.
#   docker build -f deploy/render/Dockerfile -t safespeak-online .

FROM node:22-bookworm-slim AS web
WORKDIR /src
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
ENV VITE_API_BASE_URL=/api/v1
RUN npm run build

FROM python:3.13-slim AS deps
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
RUN python -m venv /opt/venv
COPY backend/requirements.txt /tmp/requirements.txt
RUN /opt/venv/bin/pip install -r /tmp/requirements.txt && /opt/venv/bin/python -m compileall -q /opt/venv

FROM python:3.13-slim AS runtime
ENV PATH=/opt/venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    MODEL_DIR=/app/ml/artifacts/v3 \
    REPORTS_DIR=/app/ml/reports/v3 \
    MEDIA_DIR=/app/media \
    PORT=10000
RUN apt-get update && apt-get install -y --no-install-recommends nginx-light \
 && rm -rf /var/lib/apt/lists/* \
 && groupadd --system --gid 10001 app \
 && useradd --system --uid 10001 --gid app --home-dir /app --no-create-home --shell /usr/sbin/nologin app
COPY --from=deps /opt/venv /opt/venv
WORKDIR /app/backend
COPY backend/alembic.ini ./alembic.ini
COPY backend/alembic ./alembic
COPY backend/app ./app
COPY backend/seed ./seed
COPY deploy/render/prepare.py ./prepare.py
COPY deploy/render/nginx.conf /app/nginx.conf
COPY --chmod=0755 deploy/render/start.sh /app/start.sh
COPY ml/artifacts/v3 /app/ml/artifacts/v3
COPY ml/reports /app/ml/reports
COPY --from=web /src/dist /app/web
RUN python -m compileall -q app seed prepare.py \
 && mkdir -p /app/media && chown app:app /app/media && chmod 0750 /app/media
USER app
EXPOSE 10000
CMD ["/app/start.sh"]
