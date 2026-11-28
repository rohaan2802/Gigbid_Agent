# Data card

## Personas (`data/personas/`)

| Persona | Freelancer | Corpus |
|---------|------------|--------|
| `ai_ml_engineer` | Ayesha Rahman / `fl-ai-ml` | CV, 20 case studies, reviews, past proposals |
| `fullstack_web` | Jordan Lee / `fl-fullstack` | same shape |
| `data_analyst` | Priya Nair / `fl-analyst` | same shape |
| `_github/<login>/` | X3 imports | Draft case studies from public GitHub repos + README |

Past proposals include outcomes: `won` / `replied` / `ignored` / `rejected`.

## GigSim seed

- ~220 synthetic jobs (AI/ML, web, data) + planted scam / injection / unpaid_trial
- **+ ~250 Kaggle-sampled Upwork posts** from `asaniczka/upwork-job-postings-dataset-2024-50k-records` (CSV under `data/external/upwork_50k/`; clearly tagged `kaggle` in job tags)
- ~40 clients, 3 freelancers, rate limits + occasional 503s

## External / real-world sample

| Source | License / use | How we use it |
|--------|---------------|---------------|
| Kaggle Upwork 50k (asaniczka) | Kaggle dataset terms | Sampled, tech-filtered rows → GigSim jobs; attribution in job description footer |
| GitHub public API | Public data | X3 only; no private repos |

## Policy pack

`data/policy_pack/marketplace_policy.md` + `risk_signals.yaml` drive risk/compliance heuristics.

## Synthetic vs real

Persona CVs/case studies are **synthetic** for demo. Kaggle rows are **real historical public postings** (sampled). X3 GitHub imports are **real public repo metadata + README**, drafted into markdown — edit before treating as ground-truth bid claims.
