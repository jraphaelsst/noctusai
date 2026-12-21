"""`POST /api/documentos/caixas/mover` (`noctus.sw.documentos_para_caixa`): the deal's personal papers moved to the person.

Tier PLATFORM: strict `== 401` without a credential, 403 for an org user, 200 for a platform service key. Dry run by default
(ZERO writes: no RPC, no run fact). A confirmed run of any scope -- people, imóveis or `todos` -- is allowed (owner
2026-12-18: no staged gate) and recorded in `documento_caixa_lotes` as telemetry. Person tipos on a deal go to the person;
imóvel tipos on a deal or a person go to the NEGOTIATION'S imóvel, and a row whose imóvel is not unambiguous is reported
`sem_imovel`, never moved. Duplicates (same tipo + same storage path or same sha256) are linked, not copied. A row already
moved is never a candidate again. The per-document transactions (box row, legacy row soft-deleted, event) are proven on
real Postgres in `test_documentos_caixa_migration.py`; here the RPC is the
mock's recorded call (`rpc_calls`), nothing of ours is patched.
"""
from __future__ import annotations

import asyncio
from uuid import UUID, uuid4

import pytest
from noctusai_lib.api.auth.session import PLATFORM_ADMIN_SCOPE, PLATFORM_TOKEN_ISSUER, AuthContext

from tests.modules.card_hub.conftest import ORG_ID, cliente_row
from tests.modules.card_hub.test_financiamento import _atendimento

URL = "/api/documentos/caixas/mover"
CHAVE = AuthContext(org_id=UUID(ORG_ID), caller_kind="product", user_id=None, scopes=[PLATFORM_ADMIN_SCOPE],
                    raw_token="t", api_token_id=uuid4(), issuer=PLATFORM_TOKEN_ISSUER, label="mcp-tools")
PESSOA = AuthContext(org_id=UUID(ORG_ID), caller_kind="user", user_id=UUID("00000000-0000-4000-8000-0000000000c1"),
                     scopes=[], raw_token="test-token", api_token_id=None)


@pytest.fixture
def como(client):
    from app.dependencies import get_auth_context
    from app.main import app

    def _set(ctx):
        app.dependency_overrides[get_auth_context] = lambda: ctx

    yield _set
    app.dependency_overrides.pop(get_auth_context, None)


def _doc(aid, tipo, *, path=None, tamanho=3, **extra):
    did = str(uuid4())
    return {"id": did, "org_id": ORG_ID, "atendimento_id": aid, "tipo_documento": tipo, "nome_original": "x.pdf",
            "mime_type": "application/pdf", "tamanho_bytes": tamanho, "categoria_lgpd": "financeiro",
            "storage_path": path or f"{ORG_ID}/atendimentos/{aid}/{did}", "enviado_por": None, "deleted_at": None,
            "movido_para_documento_id": None, "created_at": "2026-01-01T00:00:00+00:00", **extra}


def _mundo(scoped, n_pessoas=3):
    pessoas = [(str(uuid4()), str(uuid4())) for _ in range(n_pessoas)]
    scoped.set_table_data("clientes", [cliente_row(c, nome=f"P{i}") for i, (c, _) in enumerate(pessoas)])
    scoped.set_table_data("atendimentos", [_atendimento(a, c) for c, a in pessoas])
    scoped.set_table_data("atendimento_documentos", [_doc(a, "extratos_fgts") for _, a in pessoas]
                          + [_doc(pessoas[0][1], "guia_itbi")])  # a deal document never moves
    scoped.set_table_data("cliente_documentos", [])
    scoped.set_table_data("atendimento_negociacao", [])
    scoped.set_table_data("imovel_registry", [])
    scoped.set_table_data("imovel_documentos", [])
    scoped.set_table_data("documento_caixa_lotes", [])
    scoped.set_rpc_data("documento_mover_para_pessoa", str(uuid4()))
    scoped.set_rpc_data("documento_mover_para_imovel", str(uuid4()))
    return pessoas


def _negocio(scoped, aid, codigo):
    rows = scoped.table("atendimento_negociacao").select("*").execute().data
    scoped.set_table_data("atendimento_negociacao", rows + [{"atendimento_id": aid, "org_id": ORG_ID, "imovel_codigo": codigo}])
    reg = scoped.table("imovel_registry").select("*").execute().data
    if codigo and not any(r["codigo_canonical"] == codigo for r in reg):
        scoped.set_table_data("imovel_registry", reg + [{"org_id": ORG_ID, "codigo_canonical": codigo}])


def _da_pessoa(cid, tipo, **extra):
    did = str(uuid4())
    return {"id": did, "org_id": ORG_ID, "cliente_id": cid, "tipo_documento": tipo, "nome_original": "f.jpg",
            "mime_type": "image/jpeg", "tamanho_bytes": 5, "storage_path": f"{ORG_ID}/clientes/{cid}/{did}",
            "enviado_por": None, "deleted_at": None, "atendimento_origem_id": None,
            "movido_para_imovel_documento_id": None, "created_at": "2026-01-01T00:00:00+00:00", **extra}


def test_no_credential_is_strictly_401(anon_client):
    assert anon_client.post(URL, json={"todos": True}).status_code == 401


def test_an_org_user_is_403(client, scoped, como):
    _mundo(scoped)
    como(PESSOA)
    assert client.post(URL, json={"todos": True}, headers={"Authorization": "Bearer test-token"}).status_code == 403


def test_dry_run_lists_rows_and_targets_and_writes_nothing(client, scoped, fake_storage, como):
    pessoas = _mundo(scoped)
    como(CHAVE)
    r = client.post(URL, json={"cliente_ids": [pessoas[0][0]]}, headers={"Authorization": "Bearer t"})
    assert r.status_code == 200
    d = r.json()["data"]
    assert d["confirmado"] is False and "etapa" not in d
    assert d["contagens"] == {"documentos": 1, "novos": 1, "duplicados": 0, "pessoas": 1, "imoveis": 0, "movidos": 0,
                              "sem_imovel": 0}
    assert [(ln["tipo_documento"], ln["cliente_id"], ln["destino"]) for ln in d["linhas"]] == [
        ("extratos_fgts", pessoas[0][0], "novo")]
    assert scoped.rpc_calls == []
    assert scoped.table("documento_caixa_lotes").select("*").execute().data == []


def test_all_runs_at_once_and_every_confirmed_run_is_recorded(client, scoped, fake_storage, como):
    """No staged gate (owner 2026-12-18, D-003 vetoed): `todos` moves on the first call; each run is telemetry."""
    pessoas = _mundo(scoped)
    como(CHAVE)
    h = {"Authorization": "Bearer t"}
    d = client.post(URL, json={"todos": True, "dry_run": False}, headers=h).json()["data"]
    assert d["confirmado"] is True and d["contagens"]["movidos"] == 3
    assert [c[0] for c in scoped.rpc_calls] == ["documento_mover_para_pessoa"] * 3
    # the deal's own document (guia_itbi) was never a candidate
    assert {c[1]["p_tipo"] for c in scoped.rpc_calls} == {"extratos_fgts"}
    um = client.post(URL, json={"cliente_ids": [pessoas[0][0]], "dry_run": False}, headers=h).json()["data"]
    assert um["confirmado"] is True
    lotes = scoped.table("documento_caixa_lotes").select("*").execute().data
    assert sorted((x["todos"], x["pessoas"], x["documentos_movidos"]) for x in lotes) == [(False, 1, 1), (True, 3, 3)]
    assert all("etapa" not in x for x in lotes)


def test_imovel_tipos_go_to_the_negotiations_imovel(client, scoped, fake_storage, como):
    """A foto do imóvel on the person card and on its deal goes to the deal's imóvel box (owner 2026-12-18)."""
    pessoas = _mundo(scoped, n_pessoas=1)
    cid, aid = pessoas[0]
    _negocio(scoped, aid, "ONE100")
    foto = _da_pessoa(cid, "foto_imovel")
    scoped.set_table_data("cliente_documentos", [foto])
    como(CHAVE)
    d = client.post(URL, json={"cliente_ids": [cid], "dry_run": False}, headers={"Authorization": "Bearer t"}).json()["data"]
    imovel = [ln for ln in d["linhas"] if ln["caixa"] == "imovel"]
    assert [(ln["documento_id"], ln["origem_tabela"], ln["imovel_codigo"]) for ln in imovel] == [
        (foto["id"], "cliente_documentos", "ONE100")]
    chamadas = {c[0]: c[1] for c in scoped.rpc_calls}
    assert chamadas["documento_mover_para_imovel"]["p_codigo"] == "ONE100"
    assert chamadas["documento_mover_para_imovel"]["p_origem_tabela"] == "cliente_documentos"
    assert d["contagens"]["imoveis"] == 1 and d["contagens"]["sem_imovel"] == 0


def test_the_imovel_scope_moves_into_that_imovel(client, scoped, fake_storage, como):
    pessoas = _mundo(scoped, n_pessoas=2)
    _negocio(scoped, pessoas[0][1], "ONE100")
    _negocio(scoped, pessoas[1][1], "ONE200")
    scoped.set_table_data("cliente_documentos", [_da_pessoa(pessoas[0][0], "planta_imovel"),
                                                 _da_pessoa(pessoas[1][0], "planta_imovel")])
    como(CHAVE)
    d = client.post(URL, json={"imovel_codigos": ["ONE200"]}, headers={"Authorization": "Bearer t"}).json()["data"]
    assert [(ln["caixa"], ln["imovel_codigo"], ln["cliente_id"]) for ln in d["linhas"]] == [
        ("imovel", "ONE200", pessoas[1][0])]


@pytest.mark.parametrize("caso", ["sem_negocio", "dois_imoveis", "fora_do_cadastro"])
def test_an_imovel_that_is_not_unambiguous_is_reported_never_moved(client, scoped, fake_storage, como, caso):
    pessoas = _mundo(scoped, n_pessoas=1)
    cid, aid = pessoas[0]
    if caso == "dois_imoveis":
        outro = str(uuid4())
        scoped.set_table_data("atendimentos", scoped.table("atendimentos").select("*").execute().data
                              + [_atendimento(outro, cid)])
        _negocio(scoped, aid, "ONE100")
        _negocio(scoped, outro, "ONE200")
    elif caso == "fora_do_cadastro":
        scoped.set_table_data("atendimento_negociacao", [{"atendimento_id": aid, "org_id": ORG_ID, "imovel_codigo": "ONE999"}])
    scoped.set_table_data("cliente_documentos", [_da_pessoa(cid, "foto_imovel")])
    como(CHAVE)
    d = client.post(URL, json={"cliente_ids": [cid], "dry_run": False}, headers={"Authorization": "Bearer t"}).json()["data"]
    assert [ln for ln in d["linhas"] if ln["caixa"] == "imovel"] == []
    assert d["contagens"]["sem_imovel"] == 1
    assert [x["tipo_documento"] for x in d["sem_imovel"]] == ["foto_imovel"]
    assert "documento_mover_para_imovel" not in {c[0] for c in scoped.rpc_calls}
    if caso == "dois_imoveis":
        assert d["sem_imovel"][0]["candidatos"] == ["ONE100", "ONE200"]


def test_a_duplicate_is_linked_not_copied(client, scoped, fake_storage, como):
    pessoas = _mundo(scoped, n_pessoas=1)
    cid, aid = pessoas[0]
    legado = scoped.table("atendimento_documentos").select("*").execute().data[0]
    existente = str(uuid4())
    scoped.table("cliente_documentos").insert({
        "id": existente, "org_id": ORG_ID, "cliente_id": cid, "tipo_documento": "extratos_fgts",
        "storage_path": f"{ORG_ID}/clientes/{cid}/{existente}", "nome_original": "y.pdf", "mime_type": "application/pdf",
        "tamanho_bytes": 3, "categoria_lgpd": "financeiro", "deleted_at": None}).execute()
    asyncio.run(fake_storage.put(bucket="social-wiring-documentos", key=legado["storage_path"], data=b"abc", content_type="application/pdf"))
    asyncio.run(fake_storage.put(bucket="social-wiring-documentos", key=f"{ORG_ID}/clientes/{cid}/{existente}", data=b"abc",
                                 content_type="application/pdf"))
    como(CHAVE)
    d = client.post(URL, json={"cliente_ids": [cid]}, headers={"Authorization": "Bearer t"}).json()["data"]
    assert [(ln["destino"], ln["destino_documento_id"]) for ln in d["linhas"]] == [("duplicado", existente)]
    assert d["contagens"]["duplicados"] == 1


def test_a_row_already_moved_is_never_a_candidate_again(client, scoped, fake_storage, como):
    pessoas = _mundo(scoped, n_pessoas=1)
    cid, aid = pessoas[0]
    scoped.set_table_data("atendimento_documentos", [
        _doc(aid, "extratos_fgts", movido_para_documento_id=str(uuid4()), deleted_at="2026-12-16T00:00:00+00:00")])
    como(CHAVE)
    d = client.post(URL, json={"cliente_ids": [cid], "dry_run": False}, headers={"Authorization": "Bearer t"}).json()["data"]
    assert d["contagens"]["documentos"] == 0 and scoped.rpc_calls == []
