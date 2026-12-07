"""Ana e Bruno pedem a mesma corretora no mesmo horário. Primeiro quebrado, depois consertado de seis jeitos."""
from comum import Sessao, sql

LIVRE = ("SELECT count(*) FROM visita WHERE corretor_id = 1 AND status = 'marcada' "
         "AND inicio < '2027-03-01 11:00' AND fim > '2027-03-01 10:00'")


def grava(cliente, ini="10:00", fim="11:00", extra=""):
    return (f"INSERT INTO visita (corretor_id, cliente, inicio, fim) "
            f"VALUES (1, '{cliente}', '2027-03-01 {ini}', '2027-03-01 {fim}'){extra}")


def preparar(extra=""):
    sql("""
      create extension if not exists btree_gist;
      drop table if exists visita; drop table if exists corretor;
      create table corretor (id int primary key, nome text);
      insert into corretor values (1, 'Carla');
      create table visita (
        id bigint generated always as identity primary key,
        corretor_id int not null references corretor(id),
        cliente text not null,
        inicio timestamptz not null, fim timestamptz not null check (fim > inicio),
        status text not null default 'marcada');
      create index on visita (corretor_id, inicio);
    """ + extra)


def cena(titulo, roteiro, extra=""):
    print(f"\n=== {titulo}")
    preparar(extra)
    a, b = Sessao("Ana"), Sessao("Bruno")
    roteiro(a, b)
    a.fecha(); b.fecha()
    print("  NO BANCO:", sql("select cliente, inicio::time::text, fim::time::text from visita order by id"))


def checa_e_grava(nivel):
    def roteiro(a, b):
        a.faz(f"BEGIN ISOLATION LEVEL {nivel}")
        b.faz(f"BEGIN ISOLATION LEVEL {nivel}")
        a.faz(LIVRE)
        b.faz(LIVRE)
        a.faz(grava("Ana"))
        b.faz(grava("Bruno"))
        a.faz("COMMIT")
        b.faz("COMMIT")
    return roteiro


def com_trava(nivel, trava):
    def roteiro(a, b):
        a.faz(f"BEGIN ISOLATION LEVEL {nivel}")
        b.faz(f"BEGIN ISOLATION LEVEL {nivel}")
        a.faz(trava)
        b.faz(trava)                 # fica esperando Ana
        a.faz(LIVRE)
        a.faz(grava("Ana"))
        a.faz("COMMIT")
        b.termina()
        r = b.faz(LIVRE)
        if r == [(0,)]:
            b.faz(grava("Bruno"))
            b.faz("COMMIT")
        else:
            b.faz("ROLLBACK")
    return roteiro


def so_grava(ini_b="10:30", fim_b="11:30"):
    def roteiro(a, b):
        a.faz("BEGIN"); b.faz("BEGIN")
        a.faz(grava("Ana"))
        r = b.faz(grava("Bruno", ini_b, fim_b))
        a.faz("COMMIT")
        if r == "ESPERANDO":
            b.termina()
        b.faz("COMMIT")
    return roteiro


def condicional(a, b):
    tomar = ("UPDATE vaga SET cliente = '{}' WHERE corretor_id = 1 "
             "AND inicio = '2027-03-01 10:00' AND cliente IS NULL")
    a.faz("BEGIN"); b.faz("BEGIN")
    a.faz(tomar.format("Ana"))
    b.faz(tomar.format("Bruno"))
    a.faz("COMMIT")
    b.termina()                      # UPDATE 0: alguém chegou antes
    b.faz("ROLLBACK")
    print("  VAGA:", sql("select inicio::time::text, cliente from vaga"))


VAGA = """; drop table if exists vaga;
  create table vaga (corretor_id int, inicio timestamptz, cliente text, primary key (corretor_id, inicio));
  insert into vaga values (1, '2027-03-01 10:00', null);"""
EXCLUSAO = """; alter table visita add constraint visita_sem_sobreposicao
  exclude using gist (corretor_id with =, tstzrange(inicio, fim) with &&) where (status = 'marcada');"""
UNICO = "; create unique index visita_vaga_uq on visita (corretor_id, inicio) where status = 'marcada';"
LINHA = "SELECT id FROM corretor WHERE id = 1 FOR NO KEY UPDATE"
AVISO = "SELECT pg_advisory_xact_lock(hashtextextended('corretor:1', 0))"

if __name__ == "__main__":
    cena("QUEBRADO 1: checar e gravar, READ COMMITTED", checa_e_grava("READ COMMITTED"))
    cena("QUEBRADO 2: checar e gravar, REPEATABLE READ", checa_e_grava("REPEATABLE READ"))
    cena("QUEBRADO 3: trava da linha, mas em REPEATABLE READ", com_trava("REPEATABLE READ", LINHA))
    cena("QUEBRADO 4: índice único no início deixa passar sobreposição", so_grava(), UNICO)
    cena("CONSERTO 1: SERIALIZABLE", checa_e_grava("SERIALIZABLE"))
    cena("CONSERTO 2: trava da linha da corretora (READ COMMITTED)", com_trava("READ COMMITTED", LINHA))
    cena("CONSERTO 3: trava consultiva (READ COMMITTED)", com_trava("READ COMMITTED", AVISO))
    cena("CONSERTO 4: restrição de exclusão", so_grava(), EXCLUSAO)
    cena("CONSERTO 5: índice único, se os horários são fixos", so_grava("10:00", "11:00"), UNICO)
    cena("CONSERTO 6: escrita condicional numa tabela de vagas", condicional, VAGA)
