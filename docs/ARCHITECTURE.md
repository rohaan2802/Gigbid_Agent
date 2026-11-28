# Architecture

## Overview

```
Reviewer UI / API clients
        │
        ▼
   GigBid API (FastAPI)
        │
        ├── LangGraph bid_graph / conversation_graph
        │         ├── parallel Send: analyst | risk | fit
        │         ├── pricing → writer → claim verify → critic (≤2)
        │         ├── compliance → interrupt(approval)
        │         └── memory store + promotion rules
        ├── RAG (persona corpus → BM25+dense variants)
        ├── MCP tools (portfolio / marketplace / workspace)
        └── MarketplacePort → GigSim adapter (Upwork stub)
                    │
                    ▼
                 GigSim :8081
```

## Bid graph

1. **Scout** — hydrate job from GigSim if needed  
2. **Parallel** — Job Analyst, Risk Assessor, Fit Matcher (`Send`)  
3. **Decision** — bid / skip / review from thresholds  
4. **Pricing → Writer → Verify claims → Critic** (loop max 2)  
5. **Compliance Guard**  
6. **Interrupt** — human approval before proposal / Connects  

Checkpointer: `MemorySaver` by default; set `CHECKPOINT_BACKEND=sqlite` for durable demo.

## Data flow for evidence

Persona files under `data/personas/<id>/` → ingest chunks → `HybridIndex` → variant retriever → fit matcher + writer + claim verification.
