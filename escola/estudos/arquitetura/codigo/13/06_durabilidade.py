"""Quanto custa o COMMIT, e o que sobra depois de uma queda. Uso: python 06_durabilidade.py [custo|queda]"""
import subprocess
import sys
import time
from pathlib import Path

from comum import conectar, sql

AQUI = Path(__file__).parent


def custo(n=1000):
    padrao = sql("show wal_sync_method")[0][0]
    print("wal_sync_method padrão:", padrao)
    sql("drop table if exists diario; create table diario (id bigserial, t text)")

    def rodar(rotulo, modo, por_commit):
        c = conectar(); cur = c.cursor()
        cur.execute(f"set synchronous_commit = {modo}")
        t0 = time.perf_counter()
        for _ in range(n // por_commit):
            cur.execute("BEGIN")
            for _ in range(por_commit):
                cur.execute("insert into diario (t) values ('x')")
            cur.execute("COMMIT")
        dt = time.perf_counter() - t0
        c.close()
        print(f"{rotulo:<58}{n / dt:>9.0f} linhas/s {dt / (n // por_commit) * 1e3:>8.2f} ms por transação", flush=True)

    rodar(f"{padrao}, 1 linha por COMMIT", "on", 1)
    metodo = padrao
    try:
        if sys.platform == "darwin":          # método que o manual recomenda no macOS; o Linux não o tem
            metodo = "fsync_writethrough"
            sql(f"alter system set wal_sync_method = '{metodo}'"); sql("select pg_reload_conf()"); time.sleep(1)
            assert sql("show wal_sync_method")[0][0] == metodo
            rodar(f"{metodo}, 1 linha por COMMIT", "on", 1)
        rodar(f"{metodo}, 100 linhas por COMMIT", "on", 100)
        rodar(f"{metodo}, 1 linha por COMMIT, synchronous_commit = off", "off", 1)
    finally:
        if metodo != padrao:
            sql("alter system reset wal_sync_method"); sql("select pg_reload_conf()")


def queda():
    sql("drop table if exists livro; create table livro (id int primary key, t text); checkpoint")
    c = conectar(); cur = c.cursor()
    cur.execute("insert into livro values (1, 'confirmada')")          # autocommit: já valeu
    cur.execute("BEGIN")
    cur.execute("insert into livro select g, 'sem commit' from generate_series(2, 50000) g")
    print("antes da queda, dentro da transação:", end=" ")
    cur.execute("select count(*) from livro"); print(cur.fetchone()[0], "linhas")
    subprocess.run([AQUI / "cluster.sh", "queda"], check=True, stdout=subprocess.DEVNULL)
    subprocess.run([AQUI / "cluster.sh", "subir"], check=True, stdout=subprocess.DEVNULL)
    print("depois da recuperação:", sql("select * from livro"))
    import comum
    for linha in Path(comum.RAIZ, "log.txt").read_text().splitlines()[-12:]:
        if any(p in linha for p in ("interrupted", "recovery", "redo")):
            print("  log:", linha.split("LOG:")[-1].strip())


if __name__ == "__main__":
    {"custo": custo, "queda": queda}[sys.argv[1] if len(sys.argv) > 1 else "queda"]()
