PY := .venv/bin/python
.PHONY: video live setup dev check test demo stop reset web e2e

setup:  ## Install everything (once)
	test -d .venv || python3 -m venv .venv
	$(PY) -m pip install -r requirements-dev.txt
	cd web && npm ci

demo:   ## Start the database, update its tables, add made-up data
	./scripts/db.sh start
	$(PY) -m alembic upgrade head
	$(PY) -m app.demo

web:    ## Build the web pages
	cd web && npm run build

dev: demo web  ## Run the app
	DEMO=true $(PY) -m uvicorn app.main:app --reload

test:   ## Run the tests
	./scripts/db.sh start
	$(PY) -m pytest -q

check: test  ## Everything the pipeline checks
	$(PY) -m ruff check .
	$(PY) -m ruff format --check .

e2e: web  ## Play a whole pickup in real browsers
	./scripts/db.sh start
	cd web && npm run e2e

video:  ## Film the real app again after a change (needs ffmpeg)
	./scripts/db.sh start
	./scripts/film.sh

live:   ## Play the visitor stories on the real site
	cd web && LIVE_URL=https://guardian-gate.onrender.com npm run e2e

stop:   ## Stop the database
	./scripts/db.sh stop

reset:  ## Delete the demo data on this computer and start fresh
	./scripts/db.sh reset
	$(MAKE) demo
