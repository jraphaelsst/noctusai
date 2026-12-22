#!/usr/bin/env bash
# Entre Sessões, end to end, in one command: builds both sites, raises everything on localhost, runs the journeys, takes it all down.
#   bash products/nosnolimiar/e2e/run.sh [playwright arguments]      SEM_BUILD=1 keeps the sites of the last run
# Needs: Postgres 16 binaries, the repo's Python venv, Chromium of the pinned Playwright (npx playwright install chromium).
set -euo pipefail
E2E="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$E2E/../../.." && pwd)"
PRIMARY="$(cd "$(git -C "$REPO" rev-parse --path-format=absolute --git-common-dir)/.." && pwd)"
PY="${PYTHON:-$PRIMARY/venv/bin/python}"
[ -d "$E2E/node_modules/@playwright/test" ] || npm ci --prefix "$E2E" --no-audit --no-fund
cd "$E2E"
exec "$PY" "$REPO/mcp/noctusai/tools/noctus/dev/hw_admission.py" run --job e2e:nosnolimiar -- \
  "$PY" stack/subir.py ${SEM_BUILD:+--sem-build} -- npx playwright test "$@"
