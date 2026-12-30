#!/usr/bin/env bash
# Runs a PostgreSQL server just for this project, kept in .local/ (never committed).
set -euo pipefail
cd "$(dirname "$0")/.."
export LC_ALL=en_US.UTF-8  # PostgreSQL on macOS needs a language setting to start
DATA="$PWD/.local/postgres"; PORT=54329
case "${1:-start}" in
  start)
    if [ ! -f "$DATA/PG_VERSION" ]; then
      mkdir -p .local
      initdb -D "$DATA" -U guardian --auth=trust --encoding=UTF8 >/dev/null
    fi
    pg_ctl -D "$DATA" status >/dev/null || \
      pg_ctl -D "$DATA" -w -l .local/postgres.log -o "-p $PORT -k /tmp -c listen_addresses=127.0.0.1" start >/dev/null
    for name in guardian guardian_test; do
      psql -h 127.0.0.1 -p $PORT -U guardian -d postgres -Atc "select 1 from pg_database where datname='$name'" | grep -q 1 \
        || createdb -h 127.0.0.1 -p $PORT -U guardian "$name"
    done
    echo "Database ready on port $PORT" ;;
  reset)  # deletes this computer's demo data only
    "$0" start
    dropdb -h 127.0.0.1 -p $PORT -U guardian --force guardian
    createdb -h 127.0.0.1 -p $PORT -U guardian guardian ;;
  stop) pg_ctl -D "$DATA" -w stop ;;
  *) echo "Use: scripts/db.sh start|stop|reset"; exit 1 ;;
esac
