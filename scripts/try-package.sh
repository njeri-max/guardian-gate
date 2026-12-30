#!/usr/bin/env bash
# Runs the finished package against an empty database and checks that it answers.
set -euo pipefail
docker run -d --name try-guardian --network host -e PORT=10000 -e DEMO=true \
  -e SECURE_COOKIES=true -e HISTORY_KEY="$(openssl rand -hex 32)" \
  -e DATABASE_URL=postgresql://guardian@127.0.0.1:5432/guardian guardian-gate
trap 'docker logs try-guardian; docker rm -f try-guardian >/dev/null' EXIT
curl -fsS --retry 30 --retry-delay 1 --retry-all-errors http://127.0.0.1:10000/health
curl -fsS http://127.0.0.1:10000/ | grep -q '<div id="root">'
curl -fsS -X POST http://127.0.0.1:10000/api/demo | grep -q '"key"'
[ "$(docker exec try-guardian id -un)" = guardian ]
echo "The package works."
