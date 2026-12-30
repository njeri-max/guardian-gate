PY := .venv/bin/python
.PHONY: setup dev check test demo stop reset

setup:  ## Install everything (once)
	test -d .venv || python3 -m venv .venv
	$(PY) -m pip install -r requirements-dev.txt

demo:   ## Start the database, update its tables, add made-up data
	./scripts/db.sh start
	$(PY) -m alembic upgrade head
	$(PY) -m app.demo

dev: demo  ## Run the app
	$(PY) -m uvicorn app.main:app --reload

test:   ## Run the tests
	./scripts/db.sh start
	$(PY) -m pytest -q

check: test  ## Everything the pipeline checks
	$(PY) -m ruff check .
	$(PY) -m ruff format --check .

stop:   ## Stop the database
	./scripts/db.sh stop

reset:  ## Delete the demo data on this computer and start fresh
	./scripts/db.sh reset
	$(MAKE) demo
