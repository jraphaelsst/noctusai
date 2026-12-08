#!/usr/bin/env bash
# Campo de provas -- ONE command: boots the real stack and has robots do the job the way people would.
#   tests/campo_de_provas/run.sh all        # everything (needs docker, ~6 GB free RAM: CI runs it; do not boot it on a small laptop)
#   tests/campo_de_provas/run.sh <step>     # up | migrate | build | seed | launch | volume | journeys | down   (CI runs them as separate steps)
# Stack: Supabase CLI local stack (Postgres + GoTrue + PostgREST + Storage), real migrations, the two real FastAPI apps,
# the built SPA, Playwright. KB § PATTERNS/compliance/campo-de-provas.md.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
RUN="$HERE/.run"
SB=(npx --yes "supabase@${SUPABASE_CLI_VERSION:-2}" --workdir "$HERE")
EXCLUDES="studio,imgproxy,edge-runtime,logflare,vector,mailpit,realtime,postgres-meta,supavisor"

keys() {  # exports SUPABASE_URL / SUPABASE_ANON_KEY / SUPABASE_SERVICE_ROLE_KEY from the running local stack
  local js; js="$("${SB[@]}" status -o json 2>/dev/null)"
  SUPABASE_URL="$(echo "$js" | python3 -c 'import json,sys; d=json.load(sys.stdin); print(d.get("API_URL","http://127.0.0.1:54321"))')"
  SUPABASE_ANON_KEY="$(echo "$js" | python3 -c 'import json,sys; d=json.load(sys.stdin); print(d.get("ANON_KEY") or d.get("PUBLISHABLE_KEY"))')"
  SUPABASE_SERVICE_ROLE_KEY="$(echo "$js" | python3 -c 'import json,sys; d=json.load(sys.stdin); print(d.get("SERVICE_ROLE_KEY") or d.get("SECRET_KEY"))')"
  export SUPABASE_URL SUPABASE_ANON_KEY SUPABASE_SERVICE_ROLE_KEY
}

step_up()      { mkdir -p "$RUN"; "${SB[@]}" start -x "$EXCLUDES"; keys; echo "stack up at $SUPABASE_URL"; }
step_migrate() { keys; mkdir -p "$RUN"; bash "$HERE/stack/migrate.sh" 2>&1 | tee "$RUN/migrate.log"; }
step_build()   {
  keys
  ( cd "$ROOT/products/assistant/frontend" && npm ci --legacy-peer-deps --no-audit --no-fund \
      && VITE_SAME_ORIGIN=1 VITE_CORE_API_URL="http://localhost:8000" VITE_SUPABASE_URL="$SUPABASE_URL" VITE_SUPABASE_PUBLISHABLE_KEY="$SUPABASE_ANON_KEY" npm run build )
}
step_seed()    { keys; mkdir -p "$RUN"; python3 "$HERE/stack/seed_world.py" "$RUN"; }
step_launch()  { python3 "$HERE/stack/launch.py" up "$RUN"; }
step_volume()  { python3 "$HERE/stack/seed_volume.py" "$RUN" "${CAMPO_VOLUME:-60}"; }
step_journeys(){ ( cd "$HERE/e2e" && npm install --no-audit --no-fund && npx playwright test "$@" ); }
step_down()    { python3 "$HERE/stack/launch.py" down "$RUN" || true; "${SB[@]}" stop --no-backup || true; }

cmd="${1:-all}"; shift || true
case "$cmd" in
  up) step_up;; migrate) step_migrate;; build) step_build;; seed) step_seed;; launch) step_launch;; volume) step_volume;;
  journeys) step_journeys "$@";; down) step_down;;
  all) trap step_down EXIT; step_up; step_migrate; step_build; step_seed; step_launch; step_volume; step_journeys "$@";;
  *) echo "unknown step: $cmd" >&2; exit 2;;
esac
