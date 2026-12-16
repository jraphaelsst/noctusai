"""Migration 433 (`lead_pessoa_intencao`) on a REAL Postgres (PGlite): the backfill rule and its counts, the atendimento trigger that keeps
`leads.cliente_id` going forward, the same-org guard, the funil CHECK + generated columns, and the transition log driven through the real
adapter by `lead_funil` (intention switch, stage moves, dated history, a sale closing both leads).

A mock cannot show any of it: every rule here is SQL that runs inside the writing transaction. Skips (visibly) when node / PGlite is
missing — a skip is not a pass (CI sets NOC_REQUIRE_REAL_PG=1). Synthetic ids only.
"""
from __future__ import annotations

import uuid
from pathlib import Path

import pytest
from noctusai_lib.domain.transition_log import make_transition_log
from noctusai_lib.domain.transition_log.sql import configs_in_migration, transition_log_migration
from noctusai_lib.testing.migrations import migration_path
from noctusai_lib.testing.pglite import PgliteClient, PgliteError, pglite_available

from app.modules.leads.services import lead_funil as lf

MIGRATION = migration_path(Path(__file__).resolve().parents[3], "lead_pessoa_intencao")
ORG = "00000000-0000-4000-8000-00000000000a"
OUTRA = "00000000-0000-4000-8000-00000000000b"
USER = "00000000-0000-4000-8000-0000000000a1"


def _u() -> str:
    return str(uuid.uuid4())


C1, C2, C_OUTRA = _u(), _u(), _u()
L_UM, L_DOIS, L_OUTRA_ORG, L_SEM, L_REPETIDO = _u(), _u(), _u(), _u(), _u()

PRELUDE = f"""
CREATE SCHEMA IF NOT EXISTS social_wiring;
GRANT USAGE ON SCHEMA social_wiring TO service_role;
SET search_path = social_wiring, public;
CREATE TABLE social_wiring.clientes (id uuid PRIMARY KEY, org_id uuid NOT NULL);
CREATE TABLE social_wiring.leads (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), org_id uuid NOT NULL,
  created_at timestamptz NOT NULL DEFAULT '2026-01-02 10:00+00', updated_at timestamptz);
CREATE TABLE social_wiring.atendimentos (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), org_id uuid NOT NULL, cliente_id uuid, lead_id uuid);
INSERT INTO social_wiring.clientes VALUES ('{C1}', '{ORG}'), ('{C2}', '{ORG}'), ('{C_OUTRA}', '{OUTRA}');
INSERT INTO social_wiring.leads (id, org_id) VALUES ('{L_UM}', '{ORG}'), ('{L_DOIS}', '{ORG}'), ('{L_OUTRA_ORG}', '{ORG}'),
  ('{L_SEM}', '{ORG}'), ('{L_REPETIDO}', '{ORG}');
INSERT INTO social_wiring.atendimentos (org_id, cliente_id, lead_id) VALUES
  ('{ORG}', '{C1}', '{L_UM}'),
  ('{ORG}', '{C1}', '{L_DOIS}'), ('{ORG}', '{C2}', '{L_DOIS}'),
  ('{ORG}', '{C_OUTRA}', '{L_OUTRA_ORG}'),
  ('{ORG}', NULL, '{L_SEM}'),
  ('{ORG}', '{C2}', '{L_REPETIDO}'), ('{ORG}', '{C2}', '{L_REPETIDO}');
"""


@pytest.fixture(scope="module")
def db():
    if not pglite_available():
        pytest.skip("PGlite unavailable (needs `node` and mcp/noctusai/node/node_modules)")
    client = PgliteClient("social_wiring")
    client.exec(PRELUDE)
    sql = MIGRATION.read_text(encoding="utf-8")
    client.exec(sql)
    client.exec(sql)  # idempotent
    yield client
    client.close()


def _cliente(db, lead_id: str):
    return db.query("SELECT cliente_id::text AS c FROM social_wiring.leads WHERE id = $1", [lead_id])[0]["c"]


def _novo_lead(db) -> str:
    lid = _u()
    db.exec(f"INSERT INTO social_wiring.leads (id, org_id) VALUES ('{lid}', '{ORG}')")
    return lid


def test_render_is_current_and_config_matches_the_code():
    sql = MIGRATION.read_text(encoding="utf-8")
    assert configs_in_migration(sql) == [lf.LOG]
    assert transition_log_migration(lf.LOG) in sql
    assert lf.check_sql() in sql


def test_backfill_sets_only_a_single_same_org_person(db):
    assert _cliente(db, L_UM) == C1
    assert _cliente(db, L_REPETIDO) == C2  # two atendimentos, one distinct person
    assert _cliente(db, L_DOIS) is None  # ambiguous: a human resolves it
    assert _cliente(db, L_OUTRA_ORG) is None  # a person of another org is never picked
    assert _cliente(db, L_SEM) is None
    contagem = db.query("SELECT count(*) FILTER (WHERE cliente_id IS NOT NULL) AS com, count(*) FILTER (WHERE cliente_id IS NULL) AS sem "
                        "FROM social_wiring.leads WHERE id = ANY($1::uuid[])", [[L_UM, L_DOIS, L_OUTRA_ORG, L_SEM, L_REPETIDO]])[0]
    assert (contagem["com"], contagem["sem"]) == (2, 3)


def test_linking_an_atendimento_sets_the_lead_person_going_forward(db):
    lid = _novo_lead(db)
    aid = _u()
    db.exec(f"INSERT INTO social_wiring.atendimentos (id, org_id, cliente_id, lead_id) VALUES ('{aid}', '{ORG}', NULL, '{lid}')")
    assert _cliente(db, lid) is None
    db.exec(f"UPDATE social_wiring.atendimentos SET cliente_id = '{C1}' WHERE id = '{aid}'")
    assert _cliente(db, lid) == C1
    # a merge repoints the atendimento: the lead follows
    db.exec(f"UPDATE social_wiring.atendimentos SET cliente_id = '{C2}' WHERE id = '{aid}'")
    assert _cliente(db, lid) == C2


def test_a_second_person_on_the_same_lead_keeps_the_first(db):
    lid = _novo_lead(db)
    db.exec(f"INSERT INTO social_wiring.atendimentos (org_id, cliente_id, lead_id) VALUES ('{ORG}', '{C1}', '{lid}')")
    db.exec(f"INSERT INTO social_wiring.atendimentos (org_id, cliente_id, lead_id) VALUES ('{ORG}', '{C2}', '{lid}')")
    assert _cliente(db, lid) == C1


def test_guard_refuses_a_person_of_another_org(db):
    with pytest.raises(PgliteError, match="nao pertence a org do lead"):
        db.exec(f"UPDATE social_wiring.leads SET cliente_id = '{C_OUTRA}' WHERE id = '{L_SEM}'")


def test_deleting_the_person_nulls_the_link(db):
    cid, lid = _u(), _novo_lead(db)
    db.exec(f"INSERT INTO social_wiring.clientes VALUES ('{cid}', '{ORG}'); UPDATE social_wiring.leads SET cliente_id = '{cid}' WHERE id = '{lid}';"
            f"DELETE FROM social_wiring.clientes WHERE id = '{cid}'")
    assert _cliente(db, lid) is None


def test_funil_default_generated_columns_and_check(db):
    row = db.query("SELECT funil, intencao, estagio FROM social_wiring.leads WHERE id = $1", [L_UM])[0]
    assert row == {"funil": "comprar:chegou", "intencao": "comprar", "estagio": "chegou"}
    with pytest.raises(PgliteError, match="leads_funil_valido"):
        db.exec(f"UPDATE social_wiring.leads SET funil = 'vender:fechado' WHERE id = '{L_UM}'")


def _log(db):
    return make_transition_log("supabase", cfg=lf.LOG, client=db)


def test_intention_switch_and_stages_are_dated_events(db):
    lid, log, ator = _novo_lead(db), _log(db), lf.Ator(USER)
    lf.mudar_intencao(log, ORG, lid, atual="comprar:chegou", para_intencao="vender", ator=ator)
    lf.mudar_estagio(log, ORG, lid, atual="vender:chegou", para="perfil_coletado", ator=ator)
    lf.mudar_estagio(log, ORG, lid, atual="vender:perfil_coletado", para="chegou", ator=ator)
    row = db.query("SELECT intencao, estagio FROM social_wiring.leads WHERE id = $1", [lid])[0]
    assert row == {"intencao": "vender", "estagio": "chegou"}
    hist = lf.historico(log, ORG, lid)
    assert [h["evento"] for h in hist] == ["imported_initial_state", "intencao_alterada", "perfil_do_imovel_coletado", "estagio_corrigido"]
    assert hist[0]["em"].startswith("2026-01-02")  # the synthetic first event is dated by the lead's own created_at
    with pytest.raises(lf.FunilRecusado) as stale:
        lf.mudar_estagio(log, ORG, lid, atual="vender:perfil_coletado", para="fotos", ator=ator)
    assert stale.value.codigo == "estagio_mudou" and stale.value.atual == "vender:chegou"


def test_a_closed_sale_moves_both_leads_once(db):
    comprador, vendedor, log = _novo_lead(db), _novo_lead(db), _log(db)
    lf.mudar_intencao(log, ORG, vendedor, atual="comprar:chegou", para_intencao="vender", ator=lf.Ator(USER))

    def ler(lead_id: str):
        rows = db.query("SELECT funil FROM social_wiring.leads WHERE id = $1", [lead_id])
        return rows[0]["funil"] if rows else None

    out = lf.registrar_venda_fechada(log, ORG, venda_ref="venda-1", ler_funil=ler, lead_comprador_id=comprador,
                                     lead_vendedor_id=vendedor, ator=lf.Ator(USER))
    assert out == {comprador: "ok", vendedor: "ok"}
    assert (ler(comprador), ler(vendedor)) == ("comprar:fechado", "vender:vendido")
    again = lf.registrar_venda_fechada(log, ORG, venda_ref="venda-1", ler_funil=ler, lead_comprador_id=comprador,
                                       lead_vendedor_id=vendedor, ator=lf.Ator(USER))
    assert again == {comprador: "ja_estava", vendedor: "ja_estava"}
    assert [h["evento"] for h in lf.historico(log, ORG, comprador)] == ["imported_initial_state", "compra_fechada"]
