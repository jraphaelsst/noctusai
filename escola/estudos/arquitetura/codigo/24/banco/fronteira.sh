#!/usr/bin/env bash
# O banco como guarda da fronteira: um schema e um usuário por módulo.
source "$(dirname "$0")/comum.sh"
psql -X -q -v ON_ERROR_STOP=1 -U dono -d postgres <<'SQL'
CREATE DATABASE loja;
\c loja
CREATE ROLE pedidos LOGIN; CREATE ROLE estoque LOGIN;
CREATE SCHEMA pedidos AUTHORIZATION pedidos;
CREATE SCHEMA estoque AUTHORIZATION estoque;
SET ROLE estoque;
CREATE TABLE estoque.saldos (sku text PRIMARY KEY, saldo int CHECK (saldo >= 0));
INSERT INTO estoque.saldos VALUES ('cafe', 5);
-- A porta pública: uma função que roda com os direitos do dono do módulo.
CREATE FUNCTION estoque.reservar(p_sku text, p_qtd int) RETURNS boolean
LANGUAGE sql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
  WITH m AS (UPDATE estoque.saldos SET saldo = saldo - p_qtd WHERE sku = p_sku AND saldo >= p_qtd AND p_qtd > 0 RETURNING 1)
  SELECT EXISTS (SELECT 1 FROM m) $$;
REVOKE EXECUTE ON FUNCTION estoque.reservar FROM PUBLIC;
GRANT USAGE ON SCHEMA estoque TO pedidos;
GRANT EXECUTE ON FUNCTION estoque.reservar TO pedidos;
SQL
echo "pedidos tenta ler a tabela do estoque:"; deve_falhar "permission denied" pedidos loja "SELECT * FROM estoque.saldos"
echo "pedidos usa a porta pública:";          sql pedidos loja "SELECT estoque.reservar('cafe', 2)"
echo "a porta entra na transação de quem chama (reserva 1 e desfaz):"
sql pedidos loja "BEGIN; SELECT estoque.reservar('cafe', 1); ROLLBACK"
echo "quantidade negativa é recusada:";       sql pedidos loja "SELECT estoque.reservar('cafe', -1)"
echo "saldo, visto pelo dono:";               sql estoque loja "SELECT * FROM estoque.saldos"
