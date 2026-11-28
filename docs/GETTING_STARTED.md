# Getting started

## Prerequisites

- Python 3.11+ (3.12 recommended; 3.13/3.14 should work with pinned deps)
- Optional: Docker, OpenRouter API key

## Setup

```bash
pip install -e ".[dev]"
cp .env.example .env
```

Leave `OPENROUTER_API_KEY` empty for offline heuristic mode.

## Run locally

1. Start GigSim on port 8081: `make gigsim`
2. Start API on port 8000: `make api`
3. Open http://localhost:8000/docs
4. `POST /api/auth/login` with reviewer credentials
5. `GET /api/jobs` then `POST /api/runs/bid` with a `job_id`
6. Approve via `POST /api/approvals/decide` with the returned `thread_id`

## Seed / eval / test

```bash
make seed
make test
make eval
```
