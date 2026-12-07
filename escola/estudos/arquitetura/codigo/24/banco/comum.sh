# Cluster Postgres descartável: pasta temporária, só socket local (nenhuma porta de rede), apagado no fim.
set -euo pipefail
export LC_ALL=C PGHOST; TMP=$(mktemp -d /tmp/lab24.XXXXXX); PGHOST=$TMP
trap 'pg_ctl -D "$TMP/d" -m immediate stop >/dev/null 2>&1 || true; rm -rf "$TMP"' EXIT
initdb -D "$TMP/d" -U dono -A trust -E UTF8 >/dev/null
pg_ctl -D "$TMP/d" -l "$TMP/log" -w -o "-c listen_addresses='' -k $TMP -c wal_level=logical" start >/dev/null
sql() { psql -X -q -U "$1" -d "$2" -c "$3" 2>&1 || true; }        # sql usuário banco comando
val() { psql -X -qAt -U dono -d "$1" -c "$2"; }
