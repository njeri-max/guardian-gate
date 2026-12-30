#!/bin/sh
# Starts the app online: update the tables, delete old pretend schools, serve.
set -eu
python -m alembic upgrade head
python -m app.demo --tidy
exec python -m uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-10000}"
