#!/usr/bin/env bash
# Photographs the real app, then records docs/video/guardian-gate.mp4.
set -euo pipefail
cd "$(dirname "$0")/.."
(cd web && npm run build)
./scripts/e2e-server.sh &
trap 'kill -INT %1 2>/dev/null || true' EXIT
curl -fsS --retry 30 --retry-delay 1 --retry-all-errors http://localhost:8020/health
cd web
node video/capture.mjs
npx tsc -p video
node video/record.mjs "${FFMPEG:-ffmpeg}"
