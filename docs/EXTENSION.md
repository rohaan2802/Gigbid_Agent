# Extension X3 — Portfolio builder (GitHub → case studies)

## What it does (one sentence)

You type a GitHub username → GigBid calls the public GitHub API → skips forks → for each recent repo it reads **name, description, language/topics, stars**, and the **README** → writes a markdown case study under `data/personas/_github/<login>/` → indexes it for RAG so Fit Matcher / Writer can cite real repo evidence.

## Flow

1. UI: **Settings → X3 Portfolio builder** (or `POST /api/settings/portfolio/github`)
2. API: `mcp_servers/portfolio/handlers.py` → `github_to_case_studies`
3. Persist: `case_studies/*.md` + `case_studies.json`
4. Ingest: `ingest_persona_path` so retrieval can find the new evidence

## API

```json
{ "github_login": "rohaan2802", "max_repos": 6 }
```

Also exposed as MCP tool `github_to_case_studies`.

## Why it fits GigBid

Cold-start portfolios are empty; X3 turns public code into bid-ready evidence without inventing experience. README pull is the “verified against the code/repo” part of the assignment brief.

## Limits

- Public GitHub API only (unauthenticated rate limits)
- Draft text — edit before treating as ground truth
- Forks skipped; private repos never accessed 
