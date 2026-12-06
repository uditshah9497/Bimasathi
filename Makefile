.PHONY: setup seed test dev ingest evals clean

PYTHON := .venv/bin/python
ifeq ($(OS),Windows_NT)
	PYTHON := .venv/Scripts/python.exe
endif

setup:
	$(PYTHON) -m pip install -r backend/requirements.txt
	cd frontend && npm install

seed:
	$(PYTHON) -m backend.app.db.seed
	$(PYTHON) -m backend.app.kb.ingest

ingest:
	$(PYTHON) -m backend.app.kb.ingest

test:
	$(PYTHON) -m pytest backend/tests -v

dev:
	@echo "Starting Bima Saathi backend (8000) and frontend (5173)..."
	$(PYTHON) -m uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000 & \
	(cd frontend && npm run dev -- --host 0.0.0.0 --port 5173) & \
	wait

evals:
	$(PYTHON) -m backend.app.kb.eval_runner
