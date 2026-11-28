# GigBid — API + React UI + GigSim (Render / Docker)
FROM node:20-bookworm-slim AS web
WORKDIR /web
COPY apps/web/package.json apps/web/package-lock.json ./
RUN npm ci
COPY apps/web/ ./
# Same-origin API (UI + FastAPI on one Render URL) — do not bake localhost
ENV VITE_API_URL=
ENV VITE_USE_MOCKS=false
RUN npm run build

FROM python:3.12-slim-bookworm
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APP_ENV=production \
    MARKETPLACE_MODE=gigsim \
    EMBEDDING_BACKEND=hash \
    RAG_VARIANT=v2_hybrid \
    MODEL_PROFILE=open \
    PORT=8000

RUN apt-get update && apt-get install -y --no-install-recommends build-essential \
  && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md ./
COPY agent ./agent
COPY apps ./apps
COPY docs ./docs
COPY evals ./evals
COPY gigsim ./gigsim
COPY mcp_servers ./mcp_servers
COPY rag ./rag
COPY scripts ./scripts
COPY tests ./tests
COPY worker ./worker
COPY data ./data
COPY infra ./infra
COPY assignment-materials ./assignment-materials
COPY run.py Makefile ./

COPY --from=web /web/dist ./apps/web/dist

RUN pip install --no-cache-dir -e ".[dev]" \
  && python -c "from gigsim.bootstrap import ensure_gigsim_ready; print(ensure_gigsim_ready(force=True))"

EXPOSE 8000
# Warm STORE again at boot (ephemeral disk / stale image snapshots)
CMD ["sh", "-c", "python -c \"from gigsim.bootstrap import ensure_gigsim_ready; ensure_gigsim_ready(min_jobs=200, min_messages=20)\" && uvicorn apps.api.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
