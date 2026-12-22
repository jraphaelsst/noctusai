"""Migration ``documentos_da_venda_caixas`` (438) on a REAL Postgres (PGlite), after 435: the RPC that files a checklist upload in its owner box.

One transaction writes the box row over the same storage object, the pointer on the receipt and the event; running it again files nothing; the
same object already in the box is linked, not copied; a merged person is answered by the survivor; another org's owner is refused with nothing
written. Skips (visibly) when node / the PGlite install is missing -- a skip is not a pass (CI sets NOC_REQUIRE_REAL_PG=1)."""
from __future__ import annotations

import uuid
from pathlib import Path

import pytest
from noctusai_lib.testing.migrations import migration_path
from noctusai_lib.testing.pglite import PgliteClient, PgliteError, pglite_available

from app.modules.card_hub.proveniencia import fontes
from app.modules.processos.caixas import Destino, SupabaseCaixas
from app.services.documento_caixas import Sujeitos
from tests.modules.card_hub.test_documentos_caixa_migration import IMOVEL, MIGRATION, ORG, OUTRA_ORG, PESSOA, PRELUDE, USER

RAIZ = Path(__file__).resolve().parents[3]
FIRMA = "00000000-0000-4000-8000-0000000000e1"
ABSORVIDA = "00000000-0000-4000-8000-0000000000c9"

VENDA = f"""
SET search_path = social_wiring, public;
CREATE TABLE social_wiring.empresas (id uuid PRIMARY KEY, org_id uuid NOT NULL);
CREATE TABLE social_wiring.empresa_documentos (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), org_id uuid NOT NULL,
  empresa_id uuid NOT NULL REFERENCES social_wiring.empresas(id), storage_path text NOT NULL, nome_original text NOT NULL,
  mime_type text NOT NULL, tamanho_bytes bigint NOT NULL, tipo_documento text NOT NULL, retencao_ate date, enviado_por uuid,
  deleted_at timestamptz, created_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE social_wiring.cliente_merges (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), org_id uuid NOT NULL,
  cliente_id_sobrevivente uuid NOT NULL, cliente_id_absorvido uuid NOT NULL, desfeito_em timestamptz, created_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE social_wiring.processo_documentos (documento_id uuid PRIMARY KEY, org_id uuid NOT NULL, processo_id uuid NOT NULL,
  parte text NOT NULL CHECK (parte IN ('comprador', 'vendedor', 'imovel', 'venda')), tipo text NOT NULL, categoria text, nome text NOT NULL,
  mime text NOT NULL, tamanho_bytes bigint NOT NULL, storage_key text NOT NULL, estado text NOT NULL DEFAULT 'pendente', enviado_por uuid NOT NULL,
  criado_em timestamptz NOT NULL DEFAULT now(), confirmado_em timestamptz);
CREATE TABLE social_wiring.pre_venda_documentos (documento_id uuid PRIMARY KEY, org_id uuid NOT NULL, nome text NOT NULL, mime text NOT NULL,
  tamanho_bytes bigint NOT NULL, storage_key text NOT NULL, estado text NOT NULL DEFAULT 'pendente', enviado_por uuid NOT NULL,
  criado_em timestamptz NOT NULL DEFAULT now());
INSERT INTO social_wiring.empresas VALUES ('{FIRMA}', '{ORG}');
INSERT INTO social_wiring.cliente_merges (org_id, cliente_id_sobrevivente, cliente_id_absorvido) VALUES ('{ORG}', '{PESSOA}', '{ABSORVIDA}');
"""


@pytest.fixture(scope="module")
def db():
    if not pglite_available():
        pytest.skip("PGlite unavailable (needs `node` and mcp/noctusai/node/node_modules)")
    client = PgliteClient("social_wiring")
    client.exec(PRELUDE)
    client.exec(MIGRATION.read_text(encoding="utf-8"))
    client.exec(VENDA)
    sql = migration_path(RAIZ, "documentos_da_venda_caixas").read_text(encoding="utf-8")
    client.exec(sql)
    client.exec(sql)  # idempotent
    yield client
    client.close()


def _recibo(db, estado="confirmado", parte="vendedor", chave=None) -> str:
    did = str(uuid.uuid4())
    db.exec(f"INSERT INTO social_wiring.processo_documentos (documento_id, org_id, processo_id, parte, tipo, nome, mime, tamanho_bytes, storage_key, "
            f"estado, enviado_por, criado_em) VALUES ('{did}', '{ORG}', gen_random_uuid(), '{parte}', 'pessoal', 'a.pdf', 'application/pdf', 10, "
            f"'{chave or f'{ORG}/processos/{did}'}', '{estado}', '{USER}', '2026-12-01T10:00:00Z')")
    return did


def _guardar(db, did, tipo="documento_identidade", tabela="processo_documentos", org=ORG, movido=False, **suj) -> str:
    suj = suj or {"cliente_id": uuid.UUID(PESSOA)}
    return SupabaseCaixas(db).guardar(org, tabela, did, Destino(tipo, fontes.caixa_do_tipo(tipo), Sujeitos(**suj)), movido=movido, por=USER)


def _um(db, tabela, onde):
    (r,) = db.query(f"SELECT * FROM social_wiring.{tabela} WHERE {onde}")
    return r


def test_a_persons_paper_is_filed_by_reference_with_pointer_and_one_event(db):
    did = _recibo(db)
    novo = _guardar(db, did)
    r = _um(db, "cliente_documentos", f"id = '{novo}'")
    assert (r["cliente_id"], r["storage_path"], r["documento_origem_id"], r["origem_tabela"], r["origem_entrada"], r["retencao_ate"]) == (
        PESSOA, f"{ORG}/processos/{did}", did, "processo_documentos", "upload", None)
    assert str(r["created_at"]).startswith("2026-12-01")                                              # the 30 days count from the upload
    o = _um(db, "processo_documentos", f"documento_id = '{did}'")
    assert (o["estado"], o["caixa"], o["caixa_documento_id"]) == ("confirmado", "pessoa", novo) and o["caixa_em"]
    assert _guardar(db, did) == novo                                                                  # again: the same row, no second event
    ev = db.query(f"SELECT tipo_evento, caixa, tabela, cliente_id, duplicado FROM social_wiring.documento_caixa_eventos WHERE origem_documento_id = '{did}'")
    assert ev == [{"tipo_evento": "documento_guardado", "caixa": "pessoa", "tabela": "cliente_documentos", "cliente_id": PESSOA, "duplicado": False}]


def test_the_property_and_the_company_have_their_own_boxes(db):
    a, b = _recibo(db, parte="imovel"), _recibo(db)
    m = _um(db, "imovel_documentos", f"id = '{_guardar(db, a, 'matricula', imovel_codigo=IMOVEL)}'")
    assert (m["codigo"], m["tipo_documento"], m["origem_tabela"]) == (IMOVEL, "matricula", "processo_documentos")
    e = _um(db, "empresa_documentos", f"id = '{_guardar(db, b, 'certidao_empresa', empresa_id=uuid.UUID(FIRMA), movido=True)}'")
    assert (e["empresa_id"], e["documento_origem_id"]) == (FIRMA, b)
    assert _um(db, "documento_caixa_eventos", f"origem_documento_id = '{b}'")["tipo_evento"] == "documento_movido"


def test_a_merged_person_is_answered_by_the_survivor(db):
    did = _recibo(db)
    novo = _guardar(db, did, cliente_id=uuid.UUID(ABSORVIDA))
    assert _um(db, "cliente_documentos", f"id = '{novo}'")["cliente_id"] == PESSOA


def test_the_same_object_already_in_the_box_is_linked_not_copied(db):
    """The lead's file carried to the sale is the same object: one row in the person's box."""
    did = str(uuid.uuid4())
    db.exec(f"INSERT INTO social_wiring.pre_venda_documentos (documento_id, org_id, nome, mime, tamanho_bytes, storage_key, estado, enviado_por) "
            f"VALUES ('{did}', '{ORG}', 'a.pdf', 'application/pdf', 10, 'k/{did}', 'confirmado', '{USER}')")
    novo = _guardar(db, did, tabela="pre_venda_documentos")
    assert _guardar(db, _recibo(db, chave=f"k/{did}")) == novo
    assert len(db.query(f"SELECT id FROM social_wiring.cliente_documentos WHERE storage_path = 'k/{did}'")) == 1


@pytest.mark.parametrize("caso", ["outra_org", "pessoa_fora", "imovel_fora", "pendente", "tabela"])
def test_a_filing_outside_the_rules_is_refused_with_nothing_written(db, caso):
    did = _recibo(db, estado="pendente" if caso == "pendente" else "confirmado")
    kw = {"outra_org": {"org": OUTRA_ORG}, "pessoa_fora": {"cliente_id": uuid.uuid4()}, "imovel_fora": {"tipo": "matricula", "imovel_codigo": "ONE999"},
          "pendente": {}, "tabela": {"tabela": "clientes"}}[caso]
    motivo = {"pendente": "não está confirmado", "tabela": "não é uma tabela"}.get(caso, "não encontrad")
    with pytest.raises(PgliteError, match=motivo):                                                    # the RPC's own refusal, not any database error
        _guardar(db, did, **kw)
    assert _um(db, "processo_documentos", f"documento_id = '{did}'")["caixa_documento_id"] is None
    assert db.query(f"SELECT 1 AS x FROM social_wiring.documento_caixa_eventos WHERE origem_documento_id = '{did}'") == []


def test_the_spouses_paper_is_accepted_and_a_half_pointer_is_not(db):
    assert _recibo(db, parte="conjuge_vendedor") and _recibo(db, parte="conjuge_comprador")
    did = _recibo(db)
    for errado in ("caixa = 'pessoa'", f"caixa_documento_id = '{did}'", f"caixa = 'gaveta', caixa_documento_id = '{did}', caixa_em = now()"):
        with pytest.raises(PgliteError):
            db.exec(f"UPDATE social_wiring.processo_documentos SET {errado} WHERE documento_id = '{did}'")


def test_every_person_tipo_the_checklist_files_is_registered(db):
    tem = {r["tipo_documento"] for r in db.query("SELECT tipo_documento FROM social_wiring.cliente_documento_tipos")}
    novos = {"documento_identidade", "certidao_estado_civil", "comprovante_renda", "cnd_federal", "trf3_sp", "trf3", "trt2_digital", "trt2_fisico",
             "cnd_trabalhista_tst", "tjsp_esaj", "tjsp_eproc", "cenprot", "certidao_unica_sp"}
    antigos = {"rg", "cpf", "comprovante_endereco", "ficha_cadastral", "pacto_antenupcial", "serasa_crednet", "extratos_fgts", "outro"}   # seeded before 438
    da_pessoa = {t for t in (*fontes.TIPO_DO_CHECKLIST.values(), *fontes.TIPO_SEM_CATEGORIA.values()) if t and fontes.caixa_do_tipo(t) == "pessoa"}
    # every person tipo the checklist files is registered: by the migrations this database replays (435 seeded the financing ones), or before them
    assert novos <= tem and da_pessoa <= tem | antigos, da_pessoa - tem - antigos
