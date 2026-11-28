# AI usage disclosure

This project was built with AI coding assistance (Cursor) for scaffolding, repetitive corpus generation, and boilerplate wiring. Human direction covered architecture choices, assignment constraints, GigSim behavior, and review of risk/claim logic.

## What AI helped with

- Directory scaffold and FastAPI/LangGraph wiring  
- Synthetic persona case studies and GigSim job seed diversity  
- First-pass docs and eval harness  

## What stayed intentional / hand-checked

- Marketplace port + interrupt-before-write policy  
- Risk signals for scam/injection/unpaid trials  
- Claim verification labeling approach  
- Offline fallback so demos work without LLM keys  
- Reviewer credentials and README pitch  

No production secrets were placed in the repo. `.env.example` only.
