#!/usr/bin/env bash
# Banco descartável do capítulo 13: só socket Unix, sem porta de rede.
# Uso: ./cluster.sh subir | parar | queda | psql | apagar
set -euo pipefail
RAIZ="${CAP13_DIR:-/tmp/cap13}"
DADOS="$RAIZ/dados"; SOCK="$RAIZ/sock"; PORTA="${CAP13_PORTA:-55413}"
case "${1:-}" in
  subir)
    mkdir -p "$SOCK"; chmod 700 "$SOCK"
    [ -d "$DADOS" ] || initdb -D "$DADOS" -U postgres -A trust --locale=C -E UTF8 >/dev/null
    pg_ctl -D "$DADOS" -l "$RAIZ/log.txt" -w -o "-c listen_addresses='' -k $SOCK -p $PORTA -c max_connections=100" start >/dev/null
    psql -h "$SOCK" -p "$PORTA" -U postgres -Atc "select version()" ;;
  parar)  pg_ctl -D "$DADOS" -m fast stop ;;
  queda)  pg_ctl -D "$DADOS" -m immediate stop ;;   # sai sem checkpoint: a próxima subida faz recuperação
  psql)   shift; exec psql -h "$SOCK" -p "$PORTA" -U postgres "$@" ;;
  apagar) pg_ctl -D "$DADOS" -m fast stop 2>/dev/null || true; rm -rf "$DADOS" "$SOCK" "$RAIZ/log.txt" ;;
  *) sed -n 2,3p "$0"; exit 2 ;;
esac
