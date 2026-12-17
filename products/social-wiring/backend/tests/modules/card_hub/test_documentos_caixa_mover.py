"""`POST /api/documentos/caixas/mover` (`noctus.sw.documentos_para_caixa`): the deal's personal papers moved to the person.

Tier PLATFORM: strict `== 401` without a credential, 403 for an org user, 200 for a platform service key. Dry run by default
(ZERO writes: no RPC, no run fact). Confirmed runs follow the owner's staged rollout (piloto 1 person -> teste 2+ -> geral),
each refused (409) until the previous stages moved >= 1 document. Duplicates (same tipo + same storage path or same sha256)
are linked, not copied. A row already moved is never a candidate again. The per-document transaction itself (person row,
legacy row soft-deleted, event) is proven on real Postgres in `test_documentos_caixa_migration.py`; here the RPC is the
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
    scoped.set_table_data("documento_caixa_lotes", [])
    scoped.set_rpc_data("documento_mover_para_pessoa", str(uuid4()))
    return pessoas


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
    assert d["confirmado"] is False and d["etapa"] == "piloto"
    assert d["contagens"] == {"documentos": 1, "novos": 1, "duplicados": 0, "pessoas": 1, "movidos": 0}
    assert [(ln["tipo_documento"], ln["cliente_id"], ln["destino"]) for ln in d["linhas"]] == [
        ("extratos_fgts", pessoas[0][0], "novo")]
    assert scoped.rpc_calls == []
    assert scoped.table("documento_caixa_lotes").select("*").execute().data == []


def test_all_is_refused_before_the_pilot_and_the_test_stage(client, scoped, fake_storage, como):
    _mundo(scoped)
    como(CHAVE)
    r = client.post(URL, json={"todos": True, "dry_run": False}, headers={"Authorization": "Bearer t"})
    assert r.status_code == 409
    assert "piloto" in r.text and "teste" in r.text
    assert scoped.rpc_calls == []


def test_the_stages_unlock_in_order_and_each_run_is_recorded(client, scoped, fake_storage, como):
    pessoas = _mundo(scoped)
    como(CHAVE)
    h = {"Authorization": "Bearer t"}
    two = [pessoas[1][0], pessoas[2][0]]
    assert client.post(URL, json={"cliente_ids": two, "dry_run": False}, headers=h).status_code == 409
    piloto = client.post(URL, json={"cliente_ids": [pessoas[0][0]], "dry_run": False}, headers=h).json()["data"]
    assert piloto["confirmado"] is True and piloto["contagens"]["movidos"] == 1
    assert [c[0] for c in scoped.rpc_calls] == ["documento_mover_para_pessoa"]
    assert client.post(URL, json={"todos": True, "dry_run": False}, headers=h).status_code == 409
    teste = client.post(URL, json={"cliente_ids": two, "dry_run": False}, headers=h).json()["data"]
    assert teste["etapa"] == "teste" and sorted(teste["cliente_ids"]) == sorted(two)
    lotes = scoped.table("documento_caixa_lotes").select("*").execute().data
    assert sorted((x["etapa"], x["pessoas"], x["documentos_movidos"]) for x in lotes) == [("piloto", 1, 1), ("teste", 2, 2)]
    # the deal's own document (guia_itbi) was never a candidate
    assert {c[1]["p_tipo"] for c in scoped.rpc_calls} == {"extratos_fgts"}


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
