"""Que transação aberta segura o VACUUM? Uma fica aberta; outra atualiza 1.000 linhas; o VACUUM tenta recolher as versões velhas."""
from comum import conectar, sql

CASOS = [
    ("nenhuma transação aberta", []),
    ("BEGIN e mais nada", ["BEGIN"]),
    ("READ COMMITTED: leu e parou", ["BEGIN", "SELECT count(*) FROM outra"]),
    ("READ COMMITTED: gravou e parou", ["BEGIN", "INSERT INTO outra VALUES (1)"]),
    ("REPEATABLE READ: leu e parou", ["BEGIN ISOLATION LEVEL REPEATABLE READ", "SELECT count(*) FROM outra"]),
]

for nome, comandos in CASOS:
    sql("""drop table if exists alvo, outra; create table outra (x int);
           create table alvo (id int primary key, v int) with (autovacuum_enabled = off);
           insert into alvo select g, 0 from generate_series(1, 1000) g""")
    parada = conectar()
    cur = parada.cursor()
    for c in comandos:
        cur.execute(c)
    sql("update alvo set v = v + 1")
    quem = sql("select backend_xid, backend_xmin from pg_stat_activity where pid = %s", parada.get_backend_pid())[0]
    v = conectar()
    v.cursor().execute("vacuum (verbose) alvo")
    aviso = " ".join(v.notices)
    v.close()
    parada.close()
    print(f"{nome:<34}", next(x.strip() for x in aviso.splitlines() if x.startswith("tuples:")),
          f"(xid={quem[0]}, xmin={quem[1]})")
