#!/usr/bin/env bash
# Apply the REAL migration chains (core -> social-wiring -> assistant) to the test Postgres, in numeric order, one psql
# session per file (the way migrate_product applies them). A file that fails is listed; the run fails unless the file is
# in known-residue.txt (each entry carries a reason + a destination) -- never a silent skip.
set -u
ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
export PGPASSWORD="${PGPASSWORD:-postgres}"
PSQL=(psql -h "${PGHOST:-127.0.0.1}" -p "${PGPORT:-54322}" -U postgres -d postgres -X -q -v ON_ERROR_STOP=1)
RESIDUE_FILE="$ROOT/tests/campo_de_provas/stack/known-residue.txt"
fail=0; applied=0
for product in core social-wiring assistant; do
  dir="$ROOT/products/$product/backend/migrations"
  while IFS= read -r f; do
    name="$(basename "$f")"
    if out="$("${PSQL[@]}" -f "$f" 2>&1)"; then
      applied=$((applied+1))
    elif grep -qxF "$product/$name" "$RESIDUE_FILE" 2>/dev/null; then
      echo "::warning::known residue (declared) $product/$name"
    else
      echo "::error::migration failed: $product/$name"; echo "$out" | head -8; fail=$((fail+1))
    fi
  done < <(ls "$dir"/*.sql | sort -V)
done
# expose the product schemas to PostgREST (what noctus.dev.ensure_schema_exposure does in production), then reload
"${PSQL[@]}" -c "ALTER ROLE authenticator SET pgrst.db_schemas = 'public,storage,graphql_public,social_wiring,assistant'" \
  -c "NOTIFY pgrst, 'reload config'" -c "NOTIFY pgrst, 'reload schema'" >/dev/null
sleep 3
echo "migrations applied: $applied, failed: $fail"
[ "$fail" -eq 0 ]
