"""Generate rich synthetic personas under data/personas/."""

from __future__ import annotations

import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PERSONAS_DIR = ROOT / "data" / "personas"
RNG = random.Random(2026)

OUTCOMES = ["won", "replied", "ignored", "rejected"]


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def dump(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2), encoding="utf-8")


# --- AI/ML Engineer ---------------------------------------------------------

AI_CASES = [
    ("rag-support-bot", "RAG Support Bot for SaaS Docs", ["Python", "LangChain", "OpenAI", "FAISS", "FastAPI"],
     "Reduced L1 ticket volume 28% by grounding answers in Notion + Confluence."),
    ("churn-baseline", "Customer Churn Baseline", ["Python", "scikit-learn", "SHAP", "pandas"],
     "Built reproducible churn model; AUC 0.84 with clear feature attributions."),
    ("cv-defect", "Defect Detection CV Pipeline", ["PyTorch", "YOLO", "Docker", "MLOps"],
     "Trained detector on factory images; F1 0.91 on held-out shift data."),
    ("llm-eval", "LLM Eval Harness", ["Python", "promptfoo", "pytest", "LangSmith"],
     "Automated regression suite for prompts; caught 3 silent quality regressions."),
    ("recsys-mvp", "Content Recsys MVP", ["Python", "implicit", "Redis", "FastAPI"],
     "Collaborative filtering MVP; +12% CTR in two-week A/B."),
    ("asr-cleanup", "ASR Cleanup Pipeline", ["Whisper", "spaCy", "Python"],
     "Post-processed transcripts with domain glossary; WER down 9 pts."),
    ("embeddings-kb", "Knowledge Base Embeddings", ["sentence-transformers", "pgvector", "Python"],
     "Indexed 12k docs; p95 retrieval latency 180ms."),
    ("fraud-rules-ml", "Hybrid Fraud Scoring", ["XGBoost", "Python", "Airflow"],
     "Combined rules + model; false positives cut 22%."),
    ("ner-contracts", "Contract NER", ["spaCy", "Hugging Face", "Python"],
     "Extracted parties/dates/amounts; 0.88 micro-F1."),
    ("mlops-retrain", "Scheduled Model Retrain", ["MLflow", "Docker", "GitHub Actions"],
     "Weekly retrain with drift checks and Slack alerts."),
    ("vision-ocr", "Invoice OCR + Parsing", ["Tesseract", "LayoutLM", "Python"],
     "Automated AP intake; 4h/week saved for finance ops."),
    ("agent-tools", "Tool-Using Research Agent", ["LangGraph", "MCP", "Python"],
     "Agent with search + cite tools; grounded answers with source IDs."),
    ("sentiment-api", "Review Sentiment API", ["FastAPI", "Transformers", "Docker"],
     "Multilingual sentiment; 99.5% uptime over 90 days."),
    ("feature-store", "Lightweight Feature Store", ["Feast", "Redis", "Python"],
     "Online/offline parity for 40 features used by 3 models."),
    ("prompt-router", "Intent Prompt Router", ["Python", "embeddings", "FastAPI"],
     "Routed queries to specialist prompts; cost -18%."),
    ("dataset-qc", "Dataset QC Dashboard", ["Streamlit", "Great Expectations", "pandas"],
     "Caught schema drift before training; 2 bad releases blocked."),
    ("speech-agent", "Voice Notes Summarizer", ["Whisper", "LLM", "React"],
     "Summaries with action items for field sales team."),
    ("anomaly-iot", "IoT Anomaly Detection", ["Prophet", "Python", "Grafana"],
     "Detected sensor spikes; MTTR improved for ops."),
    ("code-assist", "Internal Code Q&A", ["RAG", "tree-sitter", "Python"],
     "Answers from monorepo READMEs with file citations."),
    ("pricing-elasticity", "Price Elasticity Model", ["statsmodels", "Python", "SQL"],
     "Informed promo calendar; +4% margin on pilot SKUs."),
]

WEB_CASES = [
    ("saas-billing", "SaaS Billing Dashboard", ["Next.js", "Stripe", "TypeScript", "PostgreSQL"],
     "Shipped subscription portal; reduced billing tickets 35%."),
    ("realtime-chat", "Realtime Support Chat", ["Node.js", "WebSocket", "Redis", "React"],
     "Sub-second message delivery; horizontal scale to 5k concurrent."),
    ("design-system", "Component Design System", ["React", "Storybook", "Tailwind"],
     "40+ accessible components; cut UI inconsistency across 3 apps."),
    ("graphql-migrate", "REST to GraphQL Migration", ["Apollo", "Node.js", "TypeScript"],
     "Migrated 28 endpoints; client payload size -40%."),
    ("auth-multitenant", "Multi-tenant Auth", ["NextAuth", "Postgres", "RLS"],
     "Org isolation with row-level security; SOC2 evidence pack."),
    ("cwv-perf", "Core Web Vitals Overhaul", ["Next.js", "CDN", "Lighthouse"],
     "LCP 4.2s → 1.8s on marketing pages."),
    ("shopify-app", "Shopify Inventory Sync", ["Remix", "Shopify API", "Prisma"],
     "Bi-directional sync; stockouts down for seasonal SKUs."),
    ("booking-cal", "Booking Calendar", ["React", "FullCalendar", "Node"],
     "Timezone-aware scheduling for clinics."),
    ("admin-inventory", "Inventory Admin", ["React", "TanStack Table", "Postgres"],
     "Bulk edits + audit trail for warehouse staff."),
    ("vite-monorepo", "Vite Monorepo Split", ["Vite", "pnpm", "Turborepo"],
     "Build times 11m → 3m; shared UI package."),
    ("email-templates", "Transactional Email System", ["React Email", "SES", "Node"],
     "Versioned templates; bounce rate monitored."),
    ("feature-flags", "Feature Flag Service", ["Unleash", "Node", "Redis"],
     "Gradual rollouts with kill switches."),
    ("maps-delivery", "Delivery Map Tracker", ["Mapbox", "React", "WebSocket"],
     "Live courier positions for ops dashboard."),
    ("cms-headless", "Headless CMS Integration", ["Sanity", "Next.js", "ISR"],
     "Editors ship pages without deploys."),
    ("a11y-audit", "Accessibility Remediation", ["axe", "React", "ARIA"],
     "WCAG 2.1 AA on critical flows."),
    ("job-queue", "Background Job Queue", ["BullMQ", "Redis", "Node"],
     "Reliable PDF generation with retries."),
    ("analytics-sdk", "Product Analytics SDK", ["TypeScript", "Segment", "React"],
     "Typed event catalog; reduced bad events."),
    ("kyc-upload", "Secure KYC Upload", ["S3", "presigned URLs", "Node"],
     "Encrypted uploads with virus scan hook."),
    ("i18n-rollout", "i18n Rollout", ["next-intl", "React"],
     "EN/ES/DE with ICU plurals."),
    ("pwa-offline", "Offline-Capable PWA", ["Workbox", "React"],
     "Field techs sync when connectivity returns."),
]

DATA_CASES = [
    ("dbt-subs", "Subscription Metrics dbt Pack", ["dbt", "Snowflake", "SQL"],
     "MRR/churn models with tests; finance trusted numbers."),
    ("tableau-funnel", "Sales Funnel Tableau", ["Tableau", "SQL", "Python"],
     "Stage conversion dashboard used in weekly ops."),
    ("ab-pricing", "Pricing A/B Analysis", ["Python", "statistics", "SQL"],
     "Bayesian summary; recommended holdout extension."),
    ("crm-clean", "CRM Export Cleanup", ["pandas", "BigQuery", "dbt"],
     "Deduped 180k contacts; match rate +19%."),
    ("retention-cohorts", "Retention Cohort Automation", ["Python", "Looker", "SQL"],
     "Weekly Slack digest of cohort curves."),
    ("snowflake-cost", "Snowflake Cost Review", ["Snowflake", "SQL"],
     "Warehouse right-sizing; -$2.4k/mo."),
    ("looker-explores", "Product Analytics Explores", ["Looker", "BigQuery"],
     "Self-serve explores for PMs; ad-hoc tickets -30%."),
    ("stripe-etl", "Stripe → Warehouse ETL", ["Airflow", "Python", "dbt"],
     "Daily incremental loads with freshness SLAs."),
    ("prophet-demand", "Weekly Demand Forecast", ["Prophet", "Python", "Excel"],
     "MAPE 12% on top SKUs; informed purchasing."),
    ("ge-checks", "Data Quality GE Suite", ["Great Expectations", "Airflow"],
     "Blocked bad loads before dashboards broke."),
    ("excel-finance", "Finance Close Workbook", ["Excel", "Power Query", "Python"],
     "Cut close prep from 2 days to 4 hours."),
    ("powerbi-ops", "Ops Power BI Pack", ["Power BI", "SQL"],
     "SLA and backlog views for support leads."),
    ("segment-taxonomy", "Event Taxonomy Cleanup", ["Segment", "SQL", "dbt"],
     "Normalized event names; clearer funnels."),
    ("ltv-model", "Simple LTV Model", ["Python", "SQL", "statistics"],
     "Segment LTV for paid acquisition decisions."),
    ("pipeline-lineage", "Pipeline Lineage Doc", ["dbt", "docs", "YAML"],
     "Onboarding time for new analysts halved."),
    ("survey-analysis", "NPS Survey Deep Dive", ["Python", "pandas", "Tableau"],
     "Theme clustering surfaced top 3 drivers."),
    ("ads-attribution", "Ads Attribution Rebuild", ["BigQuery", "SQL", "dbt"],
     "Last-touch vs position-based comparison."),
    ("inventory-sql", "Inventory Health SQL", ["PostgreSQL", "Metabase"],
     "Aging stock alerts; write-offs reduced."),
    ("hr-headcount", "Headcount Planning Model", ["Excel", "Python"],
     "Scenario planner for 3 growth cases."),
    ("fraud-sql", "Fraud Pattern SQL Alerts", ["SQL", "Airflow", "Slack"],
     "Nightly anomaly queries with thresholds."),
]


def reviews_for(name: str, domain: str) -> list[dict]:
    templates = [
        f"{name} delivered ahead of schedule and documented everything clearly.",
        "Strong communication and solid technical judgment under ambiguity.",
        "Would hire again — clean handoff and measurable impact.",
        "Good at translating messy requirements into a scoped MVP.",
        "Reliable on async updates; code quality was production-ready.",
    ]
    out = []
    for i, t in enumerate(templates, 1):
        out.append({
            "review_id": f"rev-{domain}-{i}",
            "rating": RNG.choice([4, 5, 5, 5]),
            "client": RNG.choice(["Helio Commerce", "Orbit Finance", "Cedar Analytics", "NovaRetail"]),
            "text": t,
            "date": f"202{RNG.randint(3, 5)}-{RNG.randint(1, 12):02d}-15",
        })
    return out


def proposals_for(persona: str, cases: list) -> list[dict]:
    props = []
    for i in range(18):
        case = cases[i % len(cases)]
        outcome = OUTCOMES[i % len(OUTCOMES)]
        props.append({
            "proposal_id": f"past-{persona}-{i+1:02d}",
            "job_title": f"Need help with {case[1]}",
            "submitted_at": f"2024-{(i % 12) + 1:02d}-{10 + (i % 15):02d}",
            "bid_amount": 300 + i * 40,
            "outcome": outcome,
            "cover_letter_excerpt": f"Relevant work: {case[1]}. {case[3]} Happy to share the case study `{case[0]}`.",
            "case_study_ids": [case[0]],
            "notes": {
                "won": "Hired after one clarifying call.",
                "replied": "Client asked for timeline; no hire.",
                "ignored": "No response after 7 days.",
                "rejected": "Went with another freelancer on rate.",
            }[outcome],
        })
    return props


def case_markdown(case_id: str, title: str, skills: list[str], impact: str, persona: str) -> str:
    return f"""# {title}

**ID:** `{case_id}`  
**Persona:** {persona}  
**Skills:** {', '.join(skills)}

## Problem
Client needed a practical solution without a six-month research project. Scope was time-boxed to a working MVP plus clear docs.

## Approach
1. Clarified success metrics and constraints in a short kickoff.
2. Built a thin vertical slice first, then hardened the risky parts.
3. Added tests / evaluation where it mattered for trust.
4. Documented runbooks and handed off with a recorded walkthrough.

## Stack
{chr(10).join('- ' + s for s in skills)}

## Outcome
{impact}

## Evidence notes
- Synthetic portfolio case for GigBid demos and RAG retrieval.
- Safe to cite in proposals when skills overlap the job.
"""


def cv_ai() -> str:
    return """# Ayesha Rahman — ML Engineer

**Location:** Remote (UTC+5) · **Rate:** $65/hr · **Availability:** 25–30 hrs/week

## Summary
ML engineer focused on RAG systems, classical ML baselines, and pragmatic MLOps.
I ship evaluation harnesses and production APIs, not just notebooks.

## Skills
Python, PyTorch, scikit-learn, LangChain/LangGraph, FastAPI, Docker, FAISS/pgvector,
feature engineering, model evaluation, Hugging Face, SQL.

## Experience
### Independent / Upwork-style contracts — 2022–present
- Built RAG and LLM tooling for SaaS support and internal knowledge bases.
- Delivered churn, fraud, and CV pilots with clear metrics and handoff docs.

### Applied ML Engineer, DataNest — 2020–2022
- Productionized ranking and NLP models; owned monitoring and retrain loops.

## Education
B.S. Computer Science — focus on ML systems

## Notes for GigBid
Default reviewer persona. Prefer jobs with clear data access and measurable success criteria.
Avoid unpaid trials and off-platform payment requests.
"""


def cv_web() -> str:
    return """# Jordan Lee — Full-Stack Web Engineer

**Location:** Remote (UTC-5 / UTC+0 overlap) · **Rate:** $55/hr · **Availability:** 30 hrs/week

## Summary
Full-stack engineer shipping React/Next.js products with solid Node APIs,
auth, billing, and performance work. Comfortable owning UI polish and backend reliability.

## Skills
TypeScript, React, Next.js, Node.js, PostgreSQL, GraphQL, Tailwind, Docker, AWS, Redis, Prisma.

## Experience
### Freelance product engineering — 2021–present
- SaaS dashboards, Shopify apps, design systems, and migration projects.

### Software Engineer, PixelForge — 2019–2021
- Built customer-facing web apps; introduced Storybook and CI preview deploys.

## Education
B.S. Software Engineering
"""


def cv_data() -> str:
    return """# Priya Nair — Data Analyst

**Location:** Remote (UTC+5:30) · **Rate:** $45/hr · **Availability:** 20–25 hrs/week

## Summary
Analyst who turns messy warehouse tables into trusted metrics, dashboards, and
experiment readouts. Strong in dbt, SQL, and BI tools with enough Python for automation.

## Skills
SQL, Python, pandas, dbt, Tableau, Power BI, Looker, Airflow, Snowflake, BigQuery, A/B testing.

## Experience
### Analytics consulting — 2022–present
- Subscription metrics, funnel dashboards, ETL freshness, and experiment analysis.

### Analyst, BrightPath Health — 2019–2022
- Owned weekly executive packs and self-serve Looker explores.

## Education
M.S. Applied Statistics
"""


def build_persona(key: str, display: str, cv: str, cases: list, freelancer_id: str) -> None:
    base = PERSONAS_DIR / key
    write(base / "cv.md", cv)
    case_objs = []
    for case_id, title, skills, impact in cases:
        write(base / "case_studies" / f"{case_id}.md", case_markdown(case_id, title, skills, impact, key))
        case_objs.append({
            "id": case_id,
            "title": title,
            "skills": skills,
            "impact": impact,
            "path": f"case_studies/{case_id}.md",
        })
    dump(base / "case_studies.json", case_objs)
    dump(base / "reviews.json", reviews_for(display.split("—")[0].strip() if "—" in display else display, key))
    dump(base / "past_proposals.json", proposals_for(key, cases))
    dump(base / "profile.json", {
        "persona": key,
        "display_name": display,
        "freelancer_id": freelancer_id,
        "case_study_count": len(cases),
        "default_for_reviewer": key == "ai_ml_engineer",
        "github_login_hint": {
            "ai_ml_engineer": "ayesha-ml",
            "fullstack_web": "jordanlee-dev",
            "data_analyst": "priya-analytics",
        }[key],
    })
    write(base / "README.md", f"# Persona: {display}\n\nCorpus for GigBid RAG + bidding demos.\n")


def main() -> None:
    build_persona("ai_ml_engineer", "Ayesha Rahman", cv_ai(), AI_CASES, "fl-ai-ml")
    build_persona("fullstack_web", "Jordan Lee", cv_web(), WEB_CASES, "fl-fullstack")
    build_persona("data_analyst", "Priya Nair", cv_data(), DATA_CASES, "fl-analyst")
    print(f"Personas written under {PERSONAS_DIR}")


if __name__ == "__main__":
    main()
