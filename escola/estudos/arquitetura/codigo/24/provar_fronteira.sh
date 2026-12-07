#!/usr/bin/env bash
# Fura a fronteira da etapa 3 de três jeitos, numa cópia, e mostra o que o import-linter vê.
set -u
AQUI=$(cd "$(dirname "$0")" && pwd); TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
export PYTHONDONTWRITEBYTECODE=1
lint() { (cd "$TMP/e" && lint-imports --no-cache 2>&1 | grep -E 'KEPT|BROKEN|^- |Contracts:'); }
copiar() { rm -rf "$TMP/e"; cp -R "$AQUI/etapa3_modular" "$TMP/e"; echo; echo "== $1"; }

copiar "0. sem furo"; lint
copiar "1. pedidos importa a gaveta do estoque"
echo 'from loja.estoque._interno import devolver' >> "$TMP/e/loja/pedidos/_interno.py"; lint
copiar "2. estoque passa a usar pedidos (ciclo)"
echo 'from loja import pedidos' >> "$TMP/e/loja/estoque/_interno.py"; lint
copiar "3. pedidos lê a TABELA do estoque por SQL"
echo 'SQL = "SELECT saldo FROM estoque_saldos"' >> "$TMP/e/loja/pedidos/_interno.py"; lint
