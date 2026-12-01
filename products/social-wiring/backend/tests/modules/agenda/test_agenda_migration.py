"""Migration ``agenda_tarefas`` on a REAL Postgres (PGlite): idempotent apply, the ``agenda_aplicar`` unit-of-work
contract (the same one ``MemoriaAgendaRepo`` fakes), the append-only intent log, CHECKs and the grant posture.
Skips (visibly) when node / the PGlite install is unavailable — a skip is not a pass."""
from __future__ import annotations

import json
import uuid
from pathlib import Path

import pytest
from noctusai_lib.testing.migrations import migration_path
from noctusai_lib.testing.pglite import PgliteClient, PgliteError, pglite_available

from app.modules.agenda.repo import TABELAS

MIGRATION = migration_path(Path(__file__).resolve().parents[3], "agenda_tarefas")
ORG = "00000000-0000-4000-8000-00000000000a"
ORG2 = "00000000-0000-4000-8000-00000000000b"


@pytest.fixture(scope="module")
def db():
    if not pglite_available():
        pytest.skip("PGlite unavailable (needs `node` and mcp/noctusai/node/node_modules)")
    client = PgliteClient("social_wiring")
    client.exec("CREATE SCHEMA IF NOT EXISTS social_wiring; CREATE TABLE IF NOT EXISTS public.organizations (id uuid PRIMARY KEY);"
                f"INSERT INTO public.organizations VALUES ('{ORG}'), ('{ORG2}');")
    sql = MIGRATION.read_text()
    client.exec(sql)
    client.exec(sql)  # forward-only + idempotent
    yield client
    client.close()


def _aplicar(db, ops, org=ORG):
    return db.rpc("agenda_aplicar", {"p_org": org, "p_ops": ops}).execute().data


def _cal(db, **kw) -> str:
    cid = str(uuid.uuid4())
    _aplicar(db, [{"op": "inserir", "tabela": "agenda_calendarios",
                   "linha": {"id": cid, "org_id": ORG, "dono_tipo": "org", "nome": "Equipe", **kw}}])
    return cid


def _evento(entidade_id, intencao="calendario_criado", org=ORG):
    return {"op": "inserir", "tabela": "agenda_eventos", "linha": {
        "org_id": org, "entidade": "calendario", "entidade_id": entidade_id, "intencao": intencao, "ator_tipo": "usuario",
        "dados": {"x": 1}}}


def test_python_table_whitelist_matches_the_sql_function():
    sql = MIGRATION.read_text()
    for t in TABELAS:
        assert f"'{t}'" in sql.split("v_tabelas CONSTANT TEXT[] := ARRAY[")[1].split("];")[0]


def test_batch_is_one_transaction(db):
    cid = str(uuid.uuid4())
    ok = [{"op": "inserir", "tabela": "agenda_calendarios", "linha": {"id": cid, "org_id": ORG, "dono_tipo": "org", "nome": "A"}},
          _evento(cid)]
    assert _aplicar(db, ok) == {"aplicadas": 2}
    cid2 = str(uuid.uuid4())
    ruim = [{"op": "inserir", "tabela": "agenda_calendarios", "linha": {"id": cid2, "org_id": ORG, "dono_tipo": "org", "nome": "B"}},
            {"op": "inserir", "tabela": "agenda_eventos", "linha": {"org_id": ORG, "entidade": "calendario", "entidade_id": cid2,
                                                                     "intencao": "nao_existe", "ator_tipo": "usuario"}}]
    with pytest.raises(PgliteError):
        _aplicar(db, ruim)
    assert db.query(f"SELECT count(*)::int AS n FROM social_wiring.agenda_calendarios WHERE id = '{cid2}'")[0]["n"] == 0


def test_optimistic_version_conflict_is_AG409_and_missing_is_AG404(db):
    cid = _cal(db)
    _aplicar(db, [{"op": "atualizar", "tabela": "agenda_calendarios", "versao_esperada": 1,
                   "linha": {"id": cid, "org_id": ORG, "nome": "B", "versao": 2}}])
    with pytest.raises(PgliteError) as e:
        _aplicar(db, [{"op": "atualizar", "tabela": "agenda_calendarios", "versao_esperada": 1,
                       "linha": {"id": cid, "org_id": ORG, "nome": "C", "versao": 2}}])
    assert e.value.code == "AG409"
    with pytest.raises(PgliteError) as e:
        _aplicar(db, [{"op": "atualizar", "tabela": "agenda_calendarios", "linha": {"id": str(uuid.uuid4()), "org_id": ORG, "nome": "x"}}])
    assert e.value.code == "AG404"
    row = db.query(f"SELECT nome, versao, cor FROM social_wiring.agenda_calendarios WHERE id = '{cid}'")[0]
    assert row == {"nome": "B", "versao": 2, "cor": "#1a73e8"}, "only the columns sent are written"


def test_rows_are_pinned_to_the_calling_org(db):
    cid = _cal(db)
    with pytest.raises(PgliteError) as e:
        _aplicar(db, [{"op": "inserir", "tabela": "agenda_calendarios", "linha": {"org_id": ORG2, "dono_tipo": "org", "nome": "x"}}])
    assert e.value.code == "42501"
    with pytest.raises(PgliteError):
        _aplicar(db, [{"op": "atualizar", "tabela": "agenda_calendarios", "linha": {"id": cid, "org_id": ORG2, "nome": "x"}}], org=ORG2)
    # an upsert from another org can never overwrite this org's row
    _aplicar(db, [{"op": "upsert", "tabela": "agenda_calendarios", "linha": {"id": cid, "org_id": ORG2, "dono_tipo": "org", "nome": "hack"}}], org=ORG2)
    assert db.query(f"SELECT nome, org_id::text FROM social_wiring.agenda_calendarios WHERE id = '{cid}'")[0]["org_id"] == ORG


def test_unknown_table_refused(db):
    with pytest.raises(PgliteError):
        _aplicar(db, [{"op": "inserir", "tabela": "credentials", "linha": {"org_id": ORG}}])


def test_intent_log_is_append_only(db):
    cid = _cal(db)
    _aplicar(db, [_evento(cid)])
    with pytest.raises(PgliteError):
        _aplicar(db, [{"op": "atualizar", "tabela": "agenda_eventos", "linha": {"id": str(uuid.uuid4()), "org_id": ORG}}])
    for stmt in (f"UPDATE social_wiring.agenda_eventos SET dados = '{{}}'::jsonb WHERE entidade_id = '{cid}'",
                 f"DELETE FROM social_wiring.agenda_eventos WHERE entidade_id = '{cid}'"):
        with pytest.raises(PgliteError) as e:
            db.exec(stmt)
        assert e.value.code == "42501"


def test_upsert_writes_only_sent_columns(db):
    cid = _cal(db)
    eid = str(uuid.uuid4())
    linha = {"id": eid, "org_id": ORG, "calendario_id": cid, "titulo": "A", "inicio": "2026-12-03T13:00:00+00:00",
             "fim": "2026-12-03T14:00:00+00:00", "lembretes": [{"metodo": "email", "minutos": 10}],
             "excecoes": ["2026-12-10T13:00:00+00:00"], "rrule": "RRULE:FREQ=WEEKLY"}
    _aplicar(db, [{"op": "inserir", "tabela": "agenda_compromissos", "linha": linha}])
    _aplicar(db, [{"op": "upsert", "tabela": "agenda_compromissos", "linha": {**linha, "titulo": "B"}}])
    row = db.query(f"SELECT titulo, lembretes, excecoes::text[] AS ex, status, versao FROM social_wiring.agenda_compromissos WHERE id = '{eid}'")[0]
    lem = row["lembretes"] if isinstance(row["lembretes"], list) else json.loads(row["lembretes"])
    assert (row["titulo"], lem, row["status"], row["versao"]) == ("B", [{"metodo": "email", "minutos": 10}], "confirmado", 1)


@pytest.mark.parametrize("linha,motivo", [
    ({"inicio": "2026-12-03T14:00:00+00:00", "fim": "2026-12-03T13:00:00+00:00"}, "fim antes do inicio"),
    ({"serie_id": None, "original_inicio": "2026-12-03T13:00:00+00:00"}, "override sem serie"),
    ({"origem": "vista"}, "origem fora do enum"),
    ({"lembretes": {"x": 1}}, "lembretes nao e lista"),
])
def test_event_checks(db, linha, motivo):
    cid = _cal(db)
    base = {"org_id": ORG, "calendario_id": cid, "titulo": "A", "inicio": "2026-12-03T13:00:00+00:00", "fim": "2026-12-03T14:00:00+00:00"}
    with pytest.raises(PgliteError):
        _aplicar(db, [{"op": "inserir", "tabela": "agenda_compromissos", "linha": {**base, **linha}}])


def test_task_checks_and_unique_default_calendar(db):
    lid = str(uuid.uuid4())
    _aplicar(db, [{"op": "inserir", "tabela": "agenda_listas", "linha": {"id": lid, "org_id": ORG, "dono_tipo": "org", "nome": "L"}}])
    with pytest.raises(PgliteError):
        _aplicar(db, [{"op": "inserir", "tabela": "agenda_tarefas", "linha": {"org_id": ORG, "lista_id": lid, "titulo": "x", "hora": "10:00"}}])
    _cal(db, padrao=True, dono_tipo="usuario", dono_user_id="00000000-0000-4000-8000-0000000000c1")
    with pytest.raises(PgliteError):
        _cal(db, padrao=True, dono_tipo="usuario", dono_user_id="00000000-0000-4000-8000-0000000000c1")


def test_grants_service_role_only_and_tier_comments(db):
    for t in TABELAS:
        tier = db.query(f"SELECT obj_description('social_wiring.{t}'::regclass, 'pg_class') AS c")[0]["c"]
        assert tier == "tier:org", t
        for role in ("anon", "authenticated"):
            assert not db.query(f"SELECT has_table_privilege('{role}', 'social_wiring.{t}', 'SELECT') AS p")[0]["p"], (t, role)
    assert not db.query("SELECT has_table_privilege('service_role', 'social_wiring.agenda_eventos', 'UPDATE') AS p")[0]["p"]
    for role in ("anon", "authenticated"):
        assert not db.query(f"SELECT has_function_privilege('{role}', 'social_wiring.agenda_aplicar(uuid, jsonb)', 'EXECUTE') AS p")[0]["p"]
