#!/usr/bin/env bash
# Apply the REAL migration chains (core -> social-wiring -> assistant) to the test Postgres, in numeric order, one psql
# session per file (the way migrate_product applies them).
#  * strict first (ON_ERROR_STOP). A file that fails is looked up in known-residue.txt (`product/file  # reason -> destination`):
#    a DECLARED residue is re-applied leniently (statement errors skipped, the rest of the file still lands -- the shape the
#    live database has, since history was applied incrementally); an UNDECLARED failure fails the run. Never a silent skip.
#  * the extensions the platform provides (vector, pg_cron, ...) are created first; pg_trgm/unaccent are left to the migrations
#    (025 creates pg_trgm INSIDE social_wiring, and 392 relies on exactly that).
set -u
ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
export PGPASSWORD="${PGPASSWORD:-postgres}"
BASE=(psql -h "${PGHOST:-127.0.0.1}" -p "${PGPORT:-54322}" -U postgres -d postgres -X -q)
STRICT=("${BASE[@]}" -v ON_ERROR_STOP=1)
LENIENT=("${BASE[@]}" -v ON_ERROR_STOP=0)
RESIDUE_FILE="$ROOT/tests/campo_de_provas/stack/known-residue.txt"

for ext in "vector WITH SCHEMA extensions" "pg_cron" "pgcrypto WITH SCHEMA extensions" \
           "btree_gist WITH SCHEMA extensions" "citext WITH SCHEMA extensions"; do
  "${STRICT[@]}" -c "CREATE EXTENSION IF NOT EXISTS $ext" 2>&1 | head -2 || true
done

declared() { sed 's/#.*//; s/[[:space:]]*$//' "$RESIDUE_FILE" 2>/dev/null | grep -qxF "$1"; }

fail=0; applied=0; lenient=0
for product in core social-wiring assistant; do
  dir="$ROOT/products/$product/backend/migrations"
  while IFS= read -r f; do
    name="$(basename "$f")"
    if out="$("${STRICT[@]}" -f "$f" 2>&1)"; then
      applied=$((applied+1))
    elif declared "$product/$name"; then
      "${LENIENT[@]}" -f "$f" >/dev/null 2>&1
      lenient=$((lenient+1)); echo "::warning::declared residue applied leniently: $product/$name"
    else
      echo "::error::migration failed: $product/$name"; echo "$out" | grep -E "ERROR|DETAIL" | head -4; fail=$((fail+1))
    fi
  done < <(ls "$dir"/*.sql | sort -V)
done
# expose the product schemas to PostgREST (what noctus.dev.ensure_schema_exposure does in production), then reload
"${STRICT[@]}" -c "ALTER ROLE authenticator SET pgrst.db_schemas = 'public,storage,graphql_public,social_wiring,assistant'" \
  -c "NOTIFY pgrst, 'reload config'" -c "NOTIFY pgrst, 'reload schema'" >/dev/null
# wait until PostgREST really serves the new tables (its schema cache reloads asynchronously): a measured wait, not a sleep
for _ in $(seq 1 40); do
  code=$(curl -s -o /dev/null -w '%{http_code}' -H "apikey: ${SUPABASE_SERVICE_ROLE_KEY:-x}" -H "Authorization: Bearer ${SUPABASE_SERVICE_ROLE_KEY:-x}" \
    -H "Accept-Profile: social_wiring" "${SUPABASE_URL:-http://127.0.0.1:54321}/rest/v1/processo_indice?limit=0" || true)
  [ "$code" = 200 ] && break; sleep 2
done
[ "$code" = 200 ] || { echo "::error::PostgREST does not serve social_wiring.processo_indice after the reload (last status $code)"; fail=$((fail+1)); }
echo "migrations applied clean: $applied, declared residue (lenient): $lenient, UNDECLARED failures: $fail"
[ "$fail" -eq 0 ]
