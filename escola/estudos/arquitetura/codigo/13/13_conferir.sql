-- Quatro perguntas ao banco, só de leitura. Troque 'visita' pela tabela que interessa.
\echo '1) A regra está mesmo no banco? (restrições e índices únicos da tabela)'
select conname as nome, pg_get_constraintdef(oid) as regra from pg_constraint where conrelid = 'visita'::regclass
union all
select indexrelid::regclass::text, pg_get_indexdef(indexrelid) from pg_index
 where indrelid = 'visita'::regclass and indisunique and not indisprimary;
\echo '2) Há transação parada? (xid ou xmin preenchido = pode segurar o vacuum)'
select pid, state, now() - xact_start as aberta_ha, backend_xid as xid, backend_xmin as xmin, left(query, 60) as ultimo_comando
  from pg_stat_activity where xact_start is not null and pid <> pg_backend_pid() order by xact_start;
\echo '3) Quantos impasses desde a última zerada das estatísticas?'
select deadlocks, stats_reset from pg_stat_database where datname = current_database();
\echo '4) Quem espera por quem, agora?'
select pid, pg_blocking_pids(pid) as espera_por, left(query, 60) as comando
  from pg_stat_activity where cardinality(pg_blocking_pids(pid)) > 0;
