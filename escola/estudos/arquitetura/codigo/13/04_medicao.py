"""Mede os consertos sob disputa. Todas as estratégias recebem a MESMA lista de pedidos.
Uso: python 04_medicao.py [pedidos] [processos] [repetições]"""
import multiprocessing as mp
import random
import statistics as st
import sys
import time
import psycopg2
from comum import conectar, sql

INI = "timestamptz '2027-03-01 08:00+00' + %s * interval '15 min'"
CONFLITO = (f"SELECT 1 FROM visita WHERE corretor_id = %s AND status = 'marcada' "
            f"AND inicio < {INI} + interval '30 min' AND fim > {INI} LIMIT 1")
GRAVA = f"INSERT INTO visita (corretor_id, cliente, inicio, fim) VALUES (%s, 'x', {INI}, {INI} + interval '30 min')"
NIVEL = {"serializable": "SERIALIZABLE", "serializable_idx": "SERIALIZABLE", "quebrada_rr": "REPEATABLE READ"}
REFAZER = {"40001", "40P01"}
# O INSERT comum na exclusão pode entrar em impasses seguidos, de 1 s cada; com muitas tentativas, a medição não acaba.
TENTATIVAS = {"exclusao": 3}
ESTRATEGIAS = ["quebrada", "quebrada_rr", "serializable", "serializable_idx", "trava_linha", "trava_consultiva", "exclusao",
               "exclusao_conflict"]


def uma(cur, estrategia, corretor, vaga, pausa):
    """Devolve True se marcou, False se estava ocupado. Deixa subir erro de banco."""
    cur.execute("BEGIN ISOLATION LEVEL " + NIVEL.get(estrategia, "READ COMMITTED"))
    if estrategia == "trava_linha":
        cur.execute("SELECT 1 FROM corretor WHERE id = %s FOR NO KEY UPDATE", (corretor,))
    elif estrategia == "trava_consultiva":
        cur.execute("SELECT pg_advisory_xact_lock(13, %s)", (corretor,))
    if not estrategia.startswith("exclusao"):
        cur.execute(CONFLITO, (corretor, vaga, vaga))
        ocupado = cur.fetchone()
    else:
        ocupado = None
    if pausa:
        time.sleep(pausa)            # trabalho do programa com a transação aberta
    if ocupado:
        cur.execute("ROLLBACK")
        return False
    cur.execute(GRAVA + (" ON CONFLICT DO NOTHING" if estrategia == "exclusao_conflict" else ""), (corretor, vaga, vaga))
    marcou = cur.rowcount == 1
    cur.execute("COMMIT")
    return marcou


def operario(estrategia, pedidos, pausa, largada, saida):
    c = conectar()
    cur = c.cursor()
    if estrategia == "serializable_idx":     # força o índice: o banco vigia um pedaço, não a tabela toda
        cur.execute("SET enable_seqscan = off")
    tempos, refeitas, desistiu = [], 0, 0
    largada.wait()
    for corretor, vaga in pedidos:
        t0 = time.perf_counter()
        for tentativa in range(TENTATIVAS.get(estrategia, 50)):
            try:
                uma(cur, estrategia, corretor, vaga, pausa)
                break
            except psycopg2.Error as e:
                cur.execute("ROLLBACK")
                if e.pgcode == "23P01":      # exclusão: horário ocupado, resposta normal
                    break
                if e.pgcode not in REFAZER:
                    raise
                refeitas += 1
                time.sleep(random.uniform(0, min(0.1, 0.002 * 2 ** tentativa)))
        else:
            desistiu += 1
        tempos.append(time.perf_counter() - t0)
    saida.put((tempos, refeitas, desistiu))
    c.close()


def rodada(estrategia, corretores, pausa, total, n):
    sql("""create extension if not exists btree_gist; drop table if exists visita; drop table if exists corretor;
      create table corretor (id int primary key); insert into corretor select generate_series(1, 100);
      create table visita (id bigint generated always as identity primary key,
        corretor_id int not null references corretor(id), cliente text, inicio timestamptz, fim timestamptz,
        status text not null default 'marcada');
      create index on visita (corretor_id, inicio);""")
    if estrategia.startswith("exclusao"):
        sql("""alter table visita add exclude using gist
               (corretor_id with =, tstzrange(inicio, fim) with &&) where (status = 'marcada')""")
    rnd = random.Random(13)
    vagas = max(40, 2 * total // corretores)
    pedidos = [(rnd.randint(1, corretores), rnd.randrange(vagas)) for _ in range(total)]
    for i in range(0, total - 1, 2):         # pares idênticos e vizinhos: duas pessoas, o mesmo horário
        pedidos[i + 1] = pedidos[i]
    largada, saida = mp.Event(), mp.Queue()
    ps = [mp.Process(target=operario, args=(estrategia, pedidos[i::n], pausa, largada, saida)) for i in range(n)]
    for p in ps:
        p.start()
    time.sleep(1.0)                          # todo mundo conectado antes da largada
    t0 = time.perf_counter()
    largada.set()
    res = [saida.get(timeout=300) for _ in ps]
    dt = time.perf_counter() - t0
    for p in ps:
        p.join()
        assert p.exitcode == 0
    tempos = sorted(x for r in res for x in r[0])
    duplas = sql("""select count(*) from visita a join visita b on a.corretor_id = b.corretor_id and a.id < b.id
                    and tstzrange(a.inicio, a.fim) && tstzrange(b.inicio, b.fim)""")[0][0]
    return (total / dt, tempos[total // 2] * 1e3, tempos[int(total * .95)] * 1e3,
            sum(r[1] for r in res), sum(r[2] for r in res), duplas)


if __name__ == "__main__":
    total, n, rep = (list(map(int, sys.argv[1:])) + [1600, 16, 3][len(sys.argv) - 1:])
    # sem a pausa, cada rodada dura décimos de segundo e o ruído da máquina domina o resultado
    print(f"{total} pedidos, {n} processos, mediana de {rep} rodadas")
    for corretores, pausa in [(100, .005), (1, .005)]:
        print(f"\n--- {corretores} corretor(es), pausa de {pausa * 1000:.0f} ms dentro da transação")
        print(f"{'estratégia':<18}{'pedidos/s':>10}{'[min–max]':>14}{'p50 ms':>9}{'p95 ms':>9}{'refeitas':>10}{'desistiu':>10}{'duplas':>8}")
        for e in ESTRATEGIAS:
            rs = [rodada(e, corretores, pausa, total, n) for _ in range(rep)]
            m = [st.median(x) for x in zip(*rs)]
            faixa = f"{min(r[0] for r in rs):.0f}–{max(r[0] for r in rs):.0f}"
            print(f"{e:<18}{m[0]:>10.0f}{faixa:>14}{m[1]:>9.1f}{m[2]:>9.1f}{m[3]:>10.0f}{m[4]:>10.0f}{m[5]:>8.0f}", flush=True)
