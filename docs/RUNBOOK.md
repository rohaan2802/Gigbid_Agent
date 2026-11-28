# Runbook

## Local demo

1. `make gigsim` then `make api`
2. Login as reviewer
3. Pick a normal job → `POST /api/runs/bid`
4. Inspect risk/fit/draft in response; status should be `awaiting_approval` when interrupt hits
5. `POST /api/approvals/decide` with `{thread_id, approved: true, submit: true}`

## Common failures

| Symptom | Fix |
|---------|-----|
| `GigSim unavailable` | Start GigSim; check `GIGSIM_BASE_URL` / token |
| Empty retrieval | `python -m rag.ingest.loaders --persona ai_ml_engineer` |
| Interrupt / resume errors | Reuse same `thread_id`; ensure checkpointer process wasn’t restarted (memory) or use sqlite |
| 429 from GigSim | Lower scout rate / wait 60s |

## Deploy sketch

- `infra/docker-compose.yml` for API + GigSim + worker  
- `infra/render.yaml` for Render web services  
- Set secrets in the host; never commit `.env`

## Crash/resume

Set `CHECKPOINT_BACKEND=sqlite` and `CHECKPOINT_DB=./data/checkpoints.db`, restart API, resume with the same `thread_id`.
