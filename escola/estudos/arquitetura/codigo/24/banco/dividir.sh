#!/usr/bin/env bash
# Divide um banco em dois, com uma janela curta sem escrita: a tabela de saldos sai do banco "loja" e vai para o banco "estoque".
source "$(dirname "$0")/comum.sh"
# "dividir.sh sabotar" estraga a cópia de propósito: a virada tem de ser cancelada, e o roteiro termina com erro.
SABOTAR=${1:-}
passo() { printf '\n[%s]\n' "$1"; }
foto()  { echo "  antigo: $(val loja    "SELECT string_agg(sku||'='||saldo, ' ' ORDER BY sku) FROM saldos")"
          echo "  novo:   $(val estoque "SELECT string_agg(sku||'='||saldo, ' ' ORDER BY sku) FROM saldos")"; }
conferir() {  # vazio conta como diferente: consulta que falhou não pode passar por "iguais"
  local a b; a=$(resumo loja); b=$(resumo estoque)
  if [ -n "$a" ] && [ "$a" = "$b" ]; then echo "  conferência: iguais"; else echo "  conferência: DIFERENTES"; return 1; fi; }
resumo() { val "$1" "SELECT md5(string_agg(sku||'='||saldo, ',' ORDER BY sku)) FROM saldos"; }
alcancar() {  # espera a cópia aplicar tudo o que o banco antigo já gravou
  local alvo; alvo=$(val loja "SELECT pg_current_wal_lsn()")
  for _ in $(seq 100); do
    [ "$(val loja "SELECT confirmed_flush_lsn >= '$alvo' FROM pg_replication_slots WHERE slot_name='mudanca'")" = t ] && return
    sleep 0.1
  done; echo "  a cópia não alcançou"; return 1; }
copiou() {  # espera a cópia inicial das linhas que já existiam
  for _ in $(seq 100); do
    [ "$(val estoque "SELECT srsubstate = 'r' FROM pg_subscription_rel")" = t ] && return
    sleep 0.1
  done; echo "a cópia inicial não terminou"; exit 1; }

psql -X -q -v ON_ERROR_STOP=1 -U dono -d postgres <<'SQL'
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
conferir
if [ "$SABOTAR" = sabotar ]; then sql dono estoque "UPDATE saldos SET saldo = saldo + 1 WHERE sku = 'caneca'"; fi

passo "5. a virada: fechar a escrita no antigo, esperar a cópia, abrir no novo"
sql dono loja "REVOKE INSERT, UPDATE ON saldos FROM loja"                 # começa a janela sem escrita
inicio=$(val loja "SELECT extract(epoch FROM clock_timestamp())")
# o LOCK espera terminar quem já estava escrevendo, por no máximo 5 s
if ! { sql dono loja "BEGIN; SET LOCAL lock_timeout = '5s'; LOCK TABLE saldos IN SHARE MODE; COMMIT" && alcancar && conferir; }; then
  sql dono loja "GRANT INSERT, UPDATE ON saldos TO loja"                  # a volta: o antigo ainda tem tudo
  sql loja loja "UPDATE saldos SET saldo = saldo - 1 WHERE sku = 'cafe'"  # prova: o antigo voltou a vender
  echo "  virada CANCELADA: escrita reaberta no antigo"; exit 1
fi
sql dono estoque "DROP SUBSCRIPTION s"
sql dono estoque "GRANT INSERT, UPDATE ON saldos TO estoque"             # termina a janela
echo "  janela sem escrita: $(val loja "SELECT round(extract(epoch FROM clock_timestamp()) - $inicio, 2)") s"
echo "  alguém esquecido ainda escreve no antigo:"; deve_falhar "permission denied" loja loja "UPDATE saldos SET saldo = 99 WHERE sku = 'cafe'"
# PONTO SEM VOLTA: a partir da primeira gravação no novo, o antigo está desatualizado
sql estoque estoque "UPDATE saldos SET saldo = saldo - 1 WHERE sku = 'cafe'"
foto

passo "6. dias depois, sem ninguém lendo o antigo: apagar"
sql dono loja "DROP PUBLICATION p"; sql dono loja "DROP TABLE saldos"
deve_falhar "does not exist" loja loja "SELECT * FROM saldos"
