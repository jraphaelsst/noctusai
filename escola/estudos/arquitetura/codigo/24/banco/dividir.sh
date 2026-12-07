#!/usr/bin/env bash
# Divide um banco em dois sem parar: a tabela de saldos sai do banco "loja" e vai para o banco "estoque".
source "$(dirname "$0")/comum.sh"
passo() { printf '\n[%s]\n' "$1"; }
foto()  { echo "  antigo: $(val loja    "SELECT string_agg(sku||'='||saldo, ' ' ORDER BY sku) FROM saldos")"
          echo "  novo:   $(val estoque "SELECT string_agg(sku||'='||saldo, ' ' ORDER BY sku) FROM saldos")"; }
resumo() { val "$1" "SELECT md5(string_agg(sku||'='||saldo, ',' ORDER BY sku)) FROM saldos"; }
alcancar() {  # espera a cópia aplicar tudo o que o banco antigo já gravou
  local alvo; alvo=$(val loja "SELECT pg_current_wal_lsn()")
  for _ in $(seq 100); do
    [ "$(val loja "SELECT confirmed_flush_lsn >= '$alvo' FROM pg_replication_slots WHERE slot_name='mudanca'")" = t ] && return
    sleep 0.1
  done; echo "a cópia não alcançou"; exit 1; }
copiou() {  # espera a cópia inicial das linhas que já existiam
  for _ in $(seq 100); do
    [ "$(val estoque "SELECT srsubstate = 'r' FROM pg_subscription_rel")" = t ] && return
    sleep 0.1
  done; echo "a cópia inicial não terminou"; exit 1; }

psql -X -q -U dono -d postgres <<'SQL'
CREATE ROLE loja LOGIN; CREATE ROLE estoque LOGIN;
CREATE DATABASE loja; CREATE DATABASE estoque;
\c loja
CREATE TABLE saldos (sku text PRIMARY KEY, saldo int NOT NULL CHECK (saldo >= 0));
CREATE TABLE pedidos (id int PRIMARY KEY, sku text REFERENCES saldos, qtd int);
INSERT INTO saldos VALUES ('cafe', 5), ('caneca', 10);
INSERT INTO pedidos VALUES (1, 'cafe', 1);
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA public TO loja;
SQL

passo "1. cortar o que amarra: a chave estrangeira entre pedidos e saldos"
sql dono loja "ALTER TABLE pedidos DROP CONSTRAINT pedidos_sku_fkey"

passo "2. criar a tabela vazia no banco novo"
sql dono estoque "CREATE TABLE saldos (sku text PRIMARY KEY, saldo int NOT NULL CHECK (saldo >= 0))"
sql dono estoque "GRANT SELECT ON saldos TO estoque"     # ainda SEM escrita

passo "3. ligar a captura de mudanças (antigo -> novo)"
sql dono loja "CREATE PUBLICATION p FOR TABLE saldos"
val loja "SELECT 'posição criada: ' || slot_name FROM pg_create_logical_replication_slot('mudanca', 'pgoutput')"
sql dono estoque "CREATE SUBSCRIPTION s CONNECTION 'host=$PGHOST dbname=loja user=dono' PUBLICATION p WITH (create_slot=false, slot_name='mudanca')"
copiou
foto

passo "4. a loja continua vendendo no banco antigo; a cópia acompanha"
sql loja loja "UPDATE saldos SET saldo = saldo - 2 WHERE sku = 'cafe'"
alcancar; foto
[ "$(resumo loja)" = "$(resumo estoque)" ] && echo "  conferência: iguais"

passo "5. a virada: fechar a escrita no antigo, esperar a cópia, abrir no novo"
sql dono loja "REVOKE INSERT, UPDATE ON saldos FROM loja"
sql dono loja "BEGIN; LOCK TABLE saldos IN SHARE MODE; COMMIT"   # espera terminar quem já estava escrevendo
alcancar
[ "$(resumo loja)" = "$(resumo estoque)" ] && echo "  conferência: iguais"
sql dono estoque "DROP SUBSCRIPTION s"
sql dono estoque "GRANT INSERT, UPDATE ON saldos TO estoque"
echo "  alguém esquecido ainda escreve no antigo:"; sql loja loja "UPDATE saldos SET saldo = 99 WHERE sku = 'cafe'"
sql estoque estoque "UPDATE saldos SET saldo = saldo - 1 WHERE sku = 'cafe'"
foto

passo "6. dias depois, sem ninguém lendo o antigo: apagar"
sql dono loja "DROP PUBLICATION p"; sql dono loja "DROP TABLE saldos"
sql loja loja "SELECT * FROM saldos"
