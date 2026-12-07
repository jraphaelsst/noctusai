-- MVCC visto por dentro: cada UPDATE cria outra versão da linha.
create extension if not exists pageinspect;
drop table if exists imovel;
create table imovel (id int primary key, preco int) with (fillfactor = 50, autovacuum_enabled = off);
insert into imovel values (1, 500);
select ctid, xmin, xmax, * from imovel;
update imovel set preco = 510 where id = 1;
update imovel set preco = 520 where id = 1;
\echo '--- o que o SELECT enxerga'
select ctid, xmin, xmax, * from imovel;
\echo '--- o que está na página (lp = posição)'
select lp, lp_flags, t_xmin, t_xmax, t_ctid from heap_page_items(get_raw_page('imovel', 0));
select pg_stat_force_next_flush();
select n_tup_upd, n_tup_hot_upd from pg_stat_user_tables where relname = 'imovel';
\echo '--- depois do VACUUM'
vacuum imovel;
select lp, lp_flags, t_xmin, t_xmax, t_ctid from heap_page_items(get_raw_page('imovel', 0));

\echo '--- inchaço: 100 mil linhas, 5 atualizações em todas, autovacuum desligado'
drop table if exists inchada;
create table inchada (id int primary key, n int) with (autovacuum_enabled = off);
insert into inchada select g, 0 from generate_series(1, 100000) g;
select pg_size_pretty(pg_relation_size('inchada')) as antes;
update inchada set n = n + 1; update inchada set n = n + 1; update inchada set n = n + 1;
update inchada set n = n + 1; update inchada set n = n + 1;
select pg_size_pretty(pg_relation_size('inchada')) as depois_de_5_updates;
vacuum inchada;
select pg_size_pretty(pg_relation_size('inchada')) as depois_do_vacuum;
update inchada set n = n + 1;
select pg_size_pretty(pg_relation_size('inchada')) as depois_de_mais_um_update;
vacuum full inchada;
select pg_size_pretty(pg_relation_size('inchada')) as depois_do_vacuum_full;

\echo '--- idade em XIDs do banco'
select datname, age(datfrozenxid) from pg_database where datname = 'postgres';
