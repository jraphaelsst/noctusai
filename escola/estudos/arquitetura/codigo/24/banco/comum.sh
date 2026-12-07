# Cluster Postgres descartável: pasta temporária, só socket local (nenhuma porta de rede), apagado no fim.
set -euo pipefail
export LC_ALL=C PGHOST; TMP=$(mktemp -d /tmp/lab24.XXXXXX); PGHOST=$TMP
trap 'pg_ctl -D "$TMP/d" -m immediate stop >/dev/null 2>&1 || true; rm -rf "$TMP"' EXIT
initdb -D "$TMP/d" -U dono -A trust -E UTF8 >/dev/null
pg_ctl -D "$TMP/d" -l "$TMP/log" -w -o "-c listen_addresses='' -k $TMP -c wal_level=logical" start >/dev/null
sql() { psql -X -q -U "$1" -d "$2" -c "$3" 2>&1; }        # sql usuário banco comando; se falhar, o roteiro para
deve_falhar() {  # deve_falhar "trecho do erro" usuário banco comando; se der certo, ou der outro erro, o roteiro para
  local saida
  if saida=$(sql "$2" "$3" "$4"); then echo "PAREI: deveria ter sido recusado: $4"; exit 1; fi
  echo "$saida"
  case $saida in *"$1"*) ;; *) echo "PAREI: o erro esperado era: $1"; exit 1 ;; esac
}
val() { psql -X -qAt -U dono -d "$1" -c "$2"; }
