.PHONY: install dev run api gigsim test eval seed demo lint worker clean clean-deep

PYTHON ?= python
PIP ?= $(PYTHON) -m pip

install:
	$(PIP) install -e ".[dev]"

# One command: free ports, start all services, open browser
run:
	$(PYTHON) run.py

dev: run

api:
	$(PYTHON) -m uvicorn apps.api.main:app --reload --host 0.0.0.0 --port 8000

gigsim:
	$(PYTHON) -m uvicorn gigsim.app:app --reload --host 0.0.0.0 --port 8081

worker:
	$(PYTHON) -m worker.scout

test:
	$(PYTHON) -m pytest -q

eval:
	$(PYTHON) -m evals.runners.run_demo_eval

seed:
	$(PYTHON) -m gigsim.seed
	$(PYTHON) -m rag.ingest.loaders --persona ai_ml_engineer

demo: seed
	@echo "Demo ready."
	@echo "  GigSim:  http://localhost:8081/docs"
	@echo "  API:     http://localhost:8000/docs"
	@echo "  Login:   reviewer@gigbid.local / GigBidReviewer2026!"

lint:
	ruff check agent rag apps gigsim mcp_servers worker tests evals

clean:
	$(PYTHON) scripts/clean_temp.py

clean-deep:
	$(PYTHON) scripts/clean_temp.py --deep
