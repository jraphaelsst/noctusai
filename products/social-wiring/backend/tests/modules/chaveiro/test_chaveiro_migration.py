"""Migration ``chaveiro`` on a REAL Postgres (PGlite): idempotent apply, the label reference, the imóvel FK through
the registry, every CHECK / UNIQUE guard, the seed transition log over ``chaves.status`` (state + event in one
call, compare-and-set, append-only) and the closed event vocabulary. Skips (visibly) when node / the PGlite
install is unavailable -- a skip is not a pass."""
from __future__ import annotations

from pathlib import Path

import pytest
from noctusai_lib.testing.migrations import migration_path
from noctusai_lib.testing.pglite import PgliteClient, PgliteError, pglite_available

from app.modules.chaveiro.repo import chave_log_config

MIGRATION = migration_path(Path(__file__).resolve().parents[3], "chaveiro")
ORG = "00000000-0000-4000-8000-00000000c4a1"

PRELUDE = f"""
CREATE SCHEMA IF NOT EXISTS social_wiring;
CREATE TABLE IF NOT EXISTS public.organizations (id uuid PRIMARY KEY);
INSERT INTO public.organizations VALUES ('{ORG}');
CREATE TABLE social_wiring.imovel_registry (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), org_id uuid NOT NULL, codigo_canonical text NOT NULL,
  CONSTRAINT uq_imovel_registry_org_codigo UNIQUE (org_id, codigo_canonical));
INSERT INTO social_wiring.imovel_registry (org_id, codigo_canonical) VALUES ('{ORG}', 'ONE10520');
CREATE TABLE social_wiring.lead_corretores (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), org_id uuid NOT NULL, nome text);
CREATE TABLE social_wiring.status_pagina (nome_pagina text PRIMARY KEY, status text, descricao text);
CREATE TABLE social_wiring.imobiliaria_parceira (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), org_id uuid NOT NULL,
  nome text NOT NULL, UNIQUE (org_id, id));
"""

_EV = {"p_actor_id": None, "p_actor_kind": "user", "p_correlation_id": None, "p_event_id": None, "p_occurred_at": None}


@pytest.fixture(scope="module")
def db():
    if not pglite_available():
        pytest.skip("PGlite unavailable (needs `node` and mcp/noctusai/node/node_modules)")
    client = PgliteClient("social_wiring")
    client.exec(PRELUDE)
    sql = MIGRATION.read_text()
    client.exec(sql)
    client.exec(sql)  # forward-only + idempotent
    yield client
    client.close()


def _refused(db, sql: str, code: str) -> None:
    with pytest.raises(PgliteError) as exc:
        db.exec(f"SET search_path = social_wiring, public; {sql}")
    assert exc.value.code == code, (exc.value.code, str(exc.value))


def _criar(db) -> str:
    out = db.rpc("chave_create", {
        "p_org": ORG, "p_row": {"codigo_imovel": "ONE10520", "tipo": "portao", "status": "no_escritorio"},
        "p_data": {}, **_EV,
    }).execute().data
    assert out["status"] == "ok", out
    return out["event"]["entity_id"]


def _status(db, chave_id: str) -> str:
    return db.query("SELECT status FROM social_wiring.chaves WHERE id = $1", [chave_id])[0]["status"]


def test_referencia_is_the_label_id(db):
    chave_id = _criar(db)
    row = db.query("SELECT numero, referencia FROM social_wiring.chaves WHERE id = $1", [chave_id])[0]
    assert row["referencia"] == f"CH-{int(row['numero']):06d}"


def test_imovel_must_be_in_the_registry(db):
    _refused(db, f"INSERT INTO chaves (org_id, codigo_imovel) VALUES ('{ORG}', 'NAO_EXISTE')", "23503")


@pytest.mark.parametrize("col,val", [
    ("tipo", "'castelo'"), ("status", "'emprestada'"), ("descricao", "repeat('x', 201)"),
])
def test_chaves_checks(db, col, val):
    _refused(db, f"INSERT INTO chaves (org_id, codigo_imovel, {col}) VALUES ('{ORG}', 'ONE10520', {val})", "23514")


@pytest.mark.parametrize("col,val", [
    ("cpf", "'123.456.789-01'"), ("creci", "repeat('x', 31)"), ("telefone", "repeat('9', 33)"),
    ("nome", "' x '"), ("rg", "repeat('9', 21)"), ("email", "'sem-arroba'"),
    ("imobiliaria_cnpj", "'12.345.678/0001-95'"),
])
def test_parceiros_checks(db, col, val):
    base = {"nome": "'Pessoa Teste'"}
    base[col] = val
    _refused(db, f"INSERT INTO corretores_parceiros (org_id, {', '.join(base)}) VALUES ('{ORG}', {', '.join(base.values())})",
             "23514")


def test_one_parceiro_per_cpf(db):
    ins = f"INSERT INTO corretores_parceiros (org_id, nome, cpf) VALUES ('{ORG}', 'Pessoa Um', '00000000191');"
    db.exec(f"SET search_path = social_wiring, public; {ins}")
    _refused(db, ins, "23505")


def test_parceiro_agency_is_of_the_same_org(db):
    outra_org = "00000000-0000-4000-8000-00000000c4a2"
    db.exec(f"INSERT INTO public.organizations VALUES ('{outra_org}');"
            f"INSERT INTO social_wiring.imobiliaria_parceira (id, org_id, nome) "
            f"VALUES ('00000000-0000-4000-8000-0000000000a1', '{outra_org}', 'Outra Casa')")
    _refused(db, f"INSERT INTO corretores_parceiros (org_id, nome, imobiliaria_parceira_id) "
                 f"VALUES ('{ORG}', 'Pessoa Dois', '00000000-0000-4000-8000-0000000000a1')", "23503")
    db.exec(f"INSERT INTO social_wiring.imobiliaria_parceira (id, org_id, nome) "
            f"VALUES ('00000000-0000-4000-8000-0000000000a2', '{ORG}', 'Casa Parceira')")
    db.exec(f"INSERT INTO social_wiring.corretores_parceiros (org_id, nome, cpf, rg, email, imobiliaria_parceira_id, "
            f"imobiliaria_cnpj) VALUES ('{ORG}', 'Pessoa Tres', '52998224725', '12.345.678-9', 'p3@example.test', "
            f"'00000000-0000-4000-8000-0000000000a2', '12345678000195')")


def test_transition_writes_state_and_event_and_compares(db):
    chave_id = _criar(db)
    params = {"p_org": ORG, "p_key": {"entity_id": chave_id}, "p_from": "no_escritorio", "p_to": "retirada",
              "p_event_type": "chave_retirada", "p_data": {"portador": {"tipo": "corretor", "nome": "Corretor Teste"}}, **_EV}
    out = db.rpc("chave_transition", params).execute().data
    assert out["status"] == "ok", out
    assert _status(db, chave_id) == "retirada"
    stale = db.rpc("chave_transition", params).execute().data  # from no_escritorio again: the state moved on
    assert (stale["status"], stale["code"]) == ("refused", "stale_state")
    tipos = [r["event_type"] for r in db.query(
        "SELECT event_type FROM social_wiring.chave_events WHERE entity_id = $1 ORDER BY seq", [chave_id])]
    assert tipos == ["created", "chave_retirada"]


def test_event_vocabulary_is_closed(db):
    chave_id = _criar(db)
    params = {"p_org": ORG, "p_key": {"entity_id": chave_id}, "p_from": "no_escritorio", "p_to": "retirada",
              "p_event_type": "chave_emprestada", "p_data": {}, **_EV}
    with pytest.raises(PgliteError) as exc:
        db.rpc("chave_transition", params).execute()
    assert exc.value.code == "23514"
    assert _status(db, chave_id) == "no_escritorio"  # the whole call rolled back: the state did not move


def test_events_are_append_only(db):
    chave_id = _criar(db)
    with pytest.raises(PgliteError):
        db.exec(f"UPDATE social_wiring.chave_events SET event_type = 'chave_perdida' WHERE entity_id = '{chave_id}'")


def test_python_config_matches_the_rendered_marker():
    from noctusai_lib.domain.transition_log import configs_in_migration

    assert configs_in_migration(MIGRATION.read_text()) == [chave_log_config()]


@pytest.mark.parametrize("pagina", ["chaveiro", "parceiros"])
def test_page_seeded(db, pagina):
    assert db.query("SELECT status FROM social_wiring.status_pagina WHERE nome_pagina = $1", [pagina]) == [
        {"status": "desenvolvimento"}]


def test_no_browser_grants(db):
    rows = db.query("""SELECT grantee, table_name FROM information_schema.role_table_grants
                       WHERE table_schema = 'social_wiring' AND table_name IN ('chaves', 'corretores_parceiros', 'chave_events')
                         AND grantee IN ('anon', 'authenticated')""")
    assert rows == []
