"""Saldo disputado: 8 threads tiram R$ 1 de uma conta, 50 vezes cada. Começa em 1000, o certo é acabar em 600."""
import random
import threading
import time

import psycopg2
from comum import conectar, sql

REFAZER = {"40001", "40P01"}


def em_transacao(conn, fn, nivel="SERIALIZABLE", tentativas=50):
    """Roda fn(cur) numa transação e refaz TUDO quando o banco pede. fn não pode ter efeito fora do banco."""
    for n in range(tentativas):
        cur = conn.cursor()
        try:
            cur.execute("BEGIN ISOLATION LEVEL " + nivel)
            r = fn(cur)
            cur.execute("COMMIT")             # o erro 40001 também pode aparecer AQUI
            return r, n
        except psycopg2.Error as e:
            if conn.closed:                   # a conexão caiu: um ROLLBACK agora esconderia o erro de verdade
                raise
            cur.execute("ROLLBACK")
            if e.pgcode not in REFAZER or n == tentativas - 1:
                raise
            time.sleep(random.uniform(0, min(0.1, 0.002 * 2 ** n)))   # espera sorteada, para não baterem juntos de novo


def le_e_grava(cur):
    cur.execute("SELECT saldo FROM carteira WHERE id = 1")
    saldo = cur.fetchone()[0]
    cur.execute("UPDATE carteira SET saldo = %s WHERE id = 1", (saldo - 1,))


def ingenuo(conn):
    return em_transacao(conn, le_e_grava, "READ COMMITTED")[1]


def serializavel(conn):
    return em_transacao(conn, le_e_grava, "SERIALIZABLE")[1]


def relativo(conn):
    cur = conn.cursor()
    cur.execute("UPDATE carteira SET saldo = saldo - 1 WHERE id = 1 AND saldo >= 1")
    return 0


def por_versao(conn):
    cur = conn.cursor()
    for n in range(1000):
        cur.execute("SELECT saldo, versao FROM carteira WHERE id = 1")
        saldo, versao = cur.fetchone()
        cur.execute("UPDATE carteira SET saldo = %s, versao = versao + 1 WHERE id = 1 AND versao = %s", (saldo - 1, versao))
        if cur.rowcount == 1:
            return n
        time.sleep(random.uniform(0, 0.005))
    raise RuntimeError("desisti")


if __name__ == "__main__":
    for nome, fn in [("ler, calcular, gravar", ingenuo), ("serializable + refazer", serializavel),
                     ("UPDATE relativo", relativo), ("coluna de versão", por_versao)]:
        sql("drop table if exists carteira; create table carteira (id int primary key, saldo int, versao int default 1);"
            "insert into carteira values (1, 1000)")
        refeitas = []

        def trabalho():
            c = conectar()
            for _ in range(50):
                refeitas.append(fn(c))
            c.close()
        ts = [threading.Thread(target=trabalho) for _ in range(8)]
        [t.start() for t in ts]; [t.join() for t in ts]
        assert len(refeitas) == 400
        saldo = sql("select saldo from carteira")[0][0]
        print(f"{nome:<24} saldo final {saldo:>4} ({'certo' if saldo == 600 else 'ERRADO'}), {sum(refeitas)} tentativas refeitas")
