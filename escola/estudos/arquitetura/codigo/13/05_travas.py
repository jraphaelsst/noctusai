"""Impasse (deadlock), fila com SKIP LOCKED e a fila de espera que um ALTER TABLE cria."""
from comum import Sessao, sql

sql("""drop table if exists conta; create table conta (id int primary key, saldo int);
       insert into conta values (1, 500), (2, 500);
       drop table if exists tarefa; create table tarefa (id int primary key, estado text default 'pendente');
       insert into tarefa select generate_series(1, 4);""")

print("=== IMPASSE: cada um segura o que o outro quer")
a, b = Sessao("A"), Sessao("B")
a.faz("BEGIN"); b.faz("BEGIN")
a.faz("UPDATE conta SET saldo = saldo - 10 WHERE id = 1")
b.faz("UPDATE conta SET saldo = saldo - 10 WHERE id = 2")
ra = a.faz("UPDATE conta SET saldo = saldo + 10 WHERE id = 2")
rb = b.faz("UPDATE conta SET saldo = saldo + 10 WHERE id = 1", prazo=5)
if ra == "ESPERANDO":
    a.termina()
a.faz("ROLLBACK"); b.faz("ROLLBACK")

print("\n=== FILA: dois operários, nenhuma tarefa repetida, ninguém espera")
pega = ("UPDATE tarefa SET estado = 'fazendo' WHERE id = (SELECT id FROM tarefa WHERE estado = 'pendente' "
        "ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED) RETURNING id")
a.faz("BEGIN"); b.faz("BEGIN")
a.faz(pega); b.faz(pega)
a.faz("COMMIT"); b.faz("ROLLBACK")
print("  B falhou e desfez: a tarefa dele volta sozinha para a fila")
a.faz(pega)

print("\n=== ALTER TABLE atrás de uma leitura longa para a tabela inteira")
c = Sessao("C")
a.faz("BEGIN"); a.faz("SELECT count(*) FROM conta")
b.faz("ALTER TABLE conta ADD COLUMN obs text")
c.faz("SELECT count(*) FROM conta")
print("  quem espera quem:", sql("select pid, pg_blocking_pids(pid), left(query, 30) from pg_stat_activity "
                                 "where cardinality(pg_blocking_pids(pid)) > 0 order by pid"))
a.faz("COMMIT"); b.termina(); c.termina()
for s in (a, b, c):
    s.fecha()
