"""Cada anomalia, com duas sessões intercaladas de verdade, em cada nível de isolamento do Postgres."""
import sys

from comum import Sessao, sql

NIVEIS = ["READ UNCOMMITTED", "READ COMMITTED", "REPEATABLE READ", "SERIALIZABLE"]


def preparar():
    sql("""
      drop table if exists conta, plantao;
      create table conta (id int primary key, dono text, saldo int);
      insert into conta values (1, 'corrente', 500), (2, 'poupanca', 500);
      create table plantao (corretor text primary key, ativo bool);
      insert into plantao values ('Carla', true), ('Davi', true);
    """)


def abrir(nivel):
    a, b = Sessao("A"), Sessao("B")
    for s in (a, b):
        s.faz(f"BEGIN ISOLATION LEVEL {nivel}")
    return a, b


def leitura_suja(a, b):
    a.faz("UPDATE conta SET saldo = 0 WHERE id = 1")
    visto = b.faz("SELECT saldo FROM conta WHERE id = 1")
    a.faz("ROLLBACK")
    b.faz("COMMIT")
    return visto == [(0,)]


def leitura_nao_repetivel(a, b):
    v1 = a.faz("SELECT saldo FROM conta WHERE id = 1")
    b.faz("UPDATE conta SET saldo = 100 WHERE id = 1")
    b.faz("COMMIT")
    v2 = a.faz("SELECT saldo FROM conta WHERE id = 1")
    a.faz("COMMIT")
    return v1 != v2


def fantasma(a, b):
    v1 = a.faz("SELECT count(*) FROM conta WHERE saldo >= 500")
    b.faz("INSERT INTO conta VALUES (3, 'nova', 900)")
    b.faz("COMMIT")
    v2 = a.faz("SELECT count(*) FROM conta WHERE saldo >= 500")
    a.faz("COMMIT")
    return v1 != v2


def leitura_torta(a, b):
    v1 = a.faz("SELECT saldo FROM conta WHERE id = 1")
    b.faz("UPDATE conta SET saldo = saldo + 100 WHERE id = 1")
    b.faz("UPDATE conta SET saldo = saldo - 100 WHERE id = 2")
    b.faz("COMMIT")
    v2 = a.faz("SELECT saldo FROM conta WHERE id = 2")
    a.faz("COMMIT")
    return v1[0][0] + v2[0][0] != 1000


def atualizacao_perdida(a, b):
    a.faz("SELECT saldo FROM conta WHERE id = 1")
    b.faz("SELECT saldo FROM conta WHERE id = 1")
    a.faz("UPDATE conta SET saldo = 400 WHERE id = 1")      # 500 - 100, calculado no programa
    r = b.faz("UPDATE conta SET saldo = 300 WHERE id = 1")  # 500 - 200, calculado no programa
    a.faz("COMMIT")
    if r == "ESPERANDO":
        b.termina()
    b.faz("COMMIT")
    return sql("select saldo from conta where id = 1")[0][0] == 300


def escrita_torta(a, b):
    a.faz("SELECT count(*) FROM plantao WHERE ativo")
    b.faz("SELECT count(*) FROM plantao WHERE ativo")
    a.faz("UPDATE plantao SET ativo = false WHERE corretor = 'Carla'")
    b.faz("UPDATE plantao SET ativo = false WHERE corretor = 'Davi'")
    a.faz("COMMIT")
    b.faz("COMMIT")
    return sql("select count(*) from plantao where ativo")[0][0] == 0


CASOS = [leitura_suja, leitura_nao_repetivel, fantasma, leitura_torta, atualizacao_perdida, escrita_torta]

if __name__ == "__main__":
    filtro = sys.argv[1] if len(sys.argv) > 1 else ""
    tabela = {}
    for caso in CASOS:
        if filtro and caso.__name__ != filtro:
            continue
        for nivel in NIVEIS:
            print(f"\n=== {caso.__name__} em {nivel}")
            preparar()
            a, b = abrir(nivel)
            ocorreu = caso(a, b)
            a.fecha(); b.fecha()
            print("  RESULTADO:", "ANOMALIA ACONTECEU" if ocorreu else "não aconteceu")
            tabela[caso.__name__, nivel] = "SIM" if ocorreu else "não"
    print("\nMATRIZ (a anomalia aconteceu?)")
    print(f"{'':<24}" + "".join(f"{n:<18}" for n in NIVEIS))
    for caso in CASOS:
        if (caso.__name__, NIVEIS[0]) in tabela:
            print(f"{caso.__name__:<24}" + "".join(f"{tabela[caso.__name__, n]:<18}" for n in NIVEIS))
