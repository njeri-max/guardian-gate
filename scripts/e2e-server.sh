#!/usr/bin/env bash
# Starts the finished app on a fresh, throwaway database for browser tests.
set -euo pipefail
cd "$(dirname "$0")/.."
SERVER="${E2E_SERVER:-postgresql://guardian@127.0.0.1:54329}"
PY="${PYTHON:-.venv/bin/python}"
psql "$SERVER/postgres" -qc 'DROP DATABASE IF EXISTS guardian_e2e WITH (FORCE)' -c 'CREATE DATABASE guardian_e2e'
export DATABASE_URL="${SERVER/postgresql:/postgresql+psycopg:}/guardian_e2e"
export DEMO=true
"$PY" -m alembic upgrade head
"$PY" -m app.demo
exec "$PY" -m uvicorn app.main:app --port 8020
