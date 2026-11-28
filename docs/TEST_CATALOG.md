# GigBid — saved test catalog

All cases below live in the repo and are re-runnable.

## How to run

| Goal | Command |
|------|---------|
| Everything | `.\scripts\run_all_tests.ps1` |
| Fast demo check | `.\scripts\run_demo_tests.ps1` |
| Pytest only | `.\.venv\Scripts\python.exe -m pytest tests -q` |
| E2E only | `cd apps\web; npx playwright test` |
| Live UI demo steps | See `docs/DEMO_PLAYBOOK.md` |

---

## A) Pytest — unit

| File | Cases / purpose |
|------|-----------------|
| `tests/unit/test_auth_db.py` | Seed users, register, login, duplicate 409, case email, empty fields, bad password |
| `tests/unit/test_auth_destructive.py` | Weird emails, SQLi-ish login, mass register, race duplicates, password spaces |
| `tests/unit/test_db_tables.py` | users / settings / runs SQLite CRUD |
| `tests/unit/test_risk.py` | scam high risk, injection block, clean job proceed |
| `tests/unit/test_risk_destructive.py` | empty/huge/garbage jobs, injection variants, claim verify edges |
| `tests/unit/test_claim_verify.py` | split claims, supported vs unsupported |
| `tests/unit/test_handoffs.py` | JobSpec / RiskReport / ProposalDraft defaults |
| `tests/unit/test_modules_smoke.py` | llm resolve, RAG verify, handoffs, GigSim store, personas |
| `tests/unit/test_gigsim_fallback.py` | search/get_job when GigSim HTTP is down |

## B) Pytest — integration

| File | Cases / purpose |
|------|-----------------|
| `tests/integration/test_api_auth.py` | health, login reviewer/student, register+dup, me, jobs auth |
| `tests/integration/test_api_destructive.py` | protected routes, garbage token, bad JSON, settings, unknown API 404 |
| `tests/integration/test_smoke.py` | GigSim seed size, RAG ingest/retrieve, bid graph offline |

## C) Pytest — contract + demo

| File | Cases / purpose |
|------|-----------------|
| `tests/contract/test_schema_snapshot.py` | schema snapshot stability |
| `tests/demo/test_demo_feature_walk.py` | **Demo path:** health → login → jobs → settings/analytics/pipeline → dup register → new user |

## D) Playwright e2e (`apps/web/tests/e2e/`)

| File | What it shows |
|------|----------------|
| `login-first.spec.ts` | Always login; deep links redirect; favicon |
| `demo-walkthrough.spec.ts` | **Demo screens:** login → inbox → nav → studio approve UI |
| `onboarding.spec.ts` | Persona / rates / connects onboarding |
| `approve-proposal.spec.ts` | Approve draft |
| `edit-draft.spec.ts` | Edit cover letter |
| `reject-with-reason.spec.ts` | Reject requires reason |
| `degraded-banner.spec.ts` | Marketplace unavailable banner |

## E) Live demo (manual)

Follow **`docs/DEMO_PLAYBOOK.md`** — minute-by-minute what to click and what to say.
