"""Documents of a LEAD over the real two-hop door: the checklist per lead stage, the upload (pending -> bytes -> confirm -> one event), who may
upload at which stage (data, not code), who should have collected it (`responsavel_coleta_*`) and who handed it over, the carry-over into the
sale by reference, the responsibility read. Strict 401/403/404; fakes only at the DI seams."""
from __future__ import annotations

import uuid

import pytest

from noctusai_lib.domain.event_store import NewEvent
from noctusai_lib.domain.real_estate.processo_venda import PROCESSO_VENDA_STREAM_TYPE


from .conftest import BR_A, BR_B, BR_INATIVO, COORD, DONO, GERENTE, LEITOR, MEMBRO, ORG

PDF = b"%PDF-1.4 teste"
PROC = "d0000000-0000-4000-8000-0000000000d1"


@pytest.fixture
def m(mundo):
    return mundo


def _meta(categoria="identidade_comprador", **over):
    return {"categoria": categoria, "nome": "doc.pdf", "mime": "application/pdf", "tamanho_bytes": len(PDF),
            "responsavel_coleta_tipo": "corretor", "responsavel_coleta_corretor_id": BR_A, **over}


def _iniciar(m, cid, user=COORD, **over):
    return m.chamar("POST", f"/{cid}/documentos/uploads", user, _meta(**over))


def _put(m, cid, doc, user=COORD, dados=PDF, ct="application/pdf"):
    url = f"/api/assistant/pre-venda/{cid}/documentos/{doc}/conteudo"
    h = {"Authorization": "Bearer tok_ok", "X-Noctus-User-Assertion": m.assinar(user, "PUT", url, dados), "Content-Type": ct}
    return m.client.request("PUT", url, content=dados, headers=h)


def _enviar(m, cid, user=COORD, **over) -> str:
    r = _iniciar(m, cid, user, **over)
    assert r.status_code == 201, r.text
    doc = r.json()["data"]["documento_id"]
    assert _put(m, cid, doc, user).status_code == 200
    r = m.chamar("POST", f"/{cid}/documentos/{doc}/confirmar", user)
    assert r.status_code == 200, r.text
    return doc


def _lead(m, corretor=BR_A):
    cid = m.caso()
    m.ate_corretor(cid, corretor)
    return cid


def _eventos(m, cid, tipo="documento_anexado"):
    return [e for e in m.es.load(ORG, "pre_venda_caso", cid).events if e.event_type == tipo]


# ---------------------------------------------------------------- door


@pytest.mark.parametrize("metodo,rota", [("GET", "/{c}/documentos"), ("POST", "/{c}/documentos/uploads"), ("GET", "/documentos/responsabilidades"),
                                         ("POST", "/{c}/documentos/" + str(uuid.uuid4()) + "/confirmar")])
def test_without_a_token_is_strictly_401(m, metodo, rota):
    cid = _lead(m)
    assert m.chamar(metodo, rota.format(c=cid), COORD, {} if metodo == "POST" else None, token=None).status_code == 401


def test_without_an_assertion_is_strictly_401(m):
    cid = _lead(m)
    assert m.chamar("GET", f"/{cid}/documentos", COORD, assertion=None).status_code == 401


def test_a_read_only_token_cannot_upload_strictly_403(m):
    cid = _lead(m)
    assert m.chamar("POST", f"/{cid}/documentos/uploads", COORD, _meta(), token="tok_read").status_code == 403


# ---------------------------------------------------------------- checklist


def test_the_checklist_shows_what_is_missing_per_stage(m):
    cid = _lead(m)
    d = m.get(f"/{cid}/documentos", COORD).json()["data"]
    assert [e["etapa"] for e in d["etapas"]] == ["primeiro_contato", "antes_da_visita", "credito", "proposta"]
    assert d["etapa_atual"] == "primeiro_contato" and d["pode_enviar"] is True and d["corretor_id"] == BR_A
    contato = {i["chave"]: i["situacao"] for i in d["etapas"][0]["itens"]}
    assert contato["nome_comprador"] == "recebido" and contato["telefone_comprador"] == "recebido"
    assert d["etapas"][1]["faltando"] == 1
    assert d["canais"] == ["whatsapp", "email", "presencial", "sistema", "outro"]


def test_an_upload_fills_the_row_and_appends_one_event_with_ids_and_enums_only(m):
    cid = _lead(m)
    doc = _enviar(m, cid, recebido_de_corretor_id=BR_B, canal="whatsapp")
    (ev,) = _eventos(m, cid)
    assert ev.data == {"documento_id": doc, "categoria": "identidade_comprador", "parte": "comprador", "tipo": "pessoal", "etapa": "antes_da_visita",
                       "etapa_do_caso": "primeiro_contato", "sha256": ev.data["sha256"], "responsavel_coleta_tipo": "corretor",
                       "responsavel_coleta_corretor_id": BR_A, "recebido_de_corretor_id": BR_B, "canal": "whatsapp"}
    d = m.get(f"/{cid}/documentos", COORD).json()["data"]
    item = d["etapas"][1]["itens"][0]
    assert item["situacao"] == "recebido" and item["documento_ids"] == [doc] and d["etapas"][1]["faltando"] == 0
    assert d["documentos"][0]["documento_id"] == doc
    assert "Documento recebido: Documento de identidade" in str(m.ler(cid))


def test_a_double_confirm_appends_nothing_more(m):
    cid = _lead(m)
    doc = _enviar(m, cid)
    assert m.chamar("POST", f"/{cid}/documentos/{doc}/confirmar", COORD).status_code == 200
    assert len(_eventos(m, cid)) == 1


def test_confirm_before_the_bytes_is_409(m):
    cid = _lead(m)
    doc = _iniciar(m, cid).json()["data"]["documento_id"]
    r = m.chamar("POST", f"/{cid}/documentos/{doc}/confirmar", COORD)
    assert r.status_code == 409 and r.json()["code"] == "upload_nao_confirmado"


def test_a_short_signed_url_is_logged_first(m):
    cid = _lead(m)
    doc = _enviar(m, cid)
    r = m.chamar("POST", f"/{cid}/documentos/{doc}/acesso", COORD)
    assert r.status_code == 200 and r.json()["data"]["url"]
    assert [a["documento_id"] for a in m.repo.doc_acessos] == [doc]


# ---------------------------------------------------------------- who should have collected it / who handed it over


def test_a_staff_upload_must_say_who_should_have_collected_it(m):
    cid = _lead(m)
    r = _iniciar(m, cid, responsavel_coleta_tipo=None, responsavel_coleta_corretor_id=None)
    assert r.status_code == 422 and r.json()["code"] == "campo_invalido"


def test_the_office_itself_may_be_responsible(m):
    cid = _lead(m)
    _enviar(m, cid, responsavel_coleta_tipo="escritorio", responsavel_coleta_corretor_id=None, canal="email")
    assert _eventos(m, cid)[0].data["responsavel_coleta_tipo"] == "escritorio"


@pytest.mark.parametrize("over", [{"responsavel_coleta_corretor_id": None}, {"responsavel_coleta_corretor_id": BR_INATIVO},
                                  {"responsavel_coleta_tipo": "escritorio"}, {"recebido_de_corretor_id": BR_INATIVO}, {"canal": "telegrama"}])
def test_responsible_and_handed_over_must_be_coherent(m, over):
    cid = _lead(m)
    assert _iniciar(m, cid, **over).status_code == 422


def test_an_unknown_category_or_a_bad_file_is_refused(m):
    cid = _lead(m)
    assert _iniciar(m, cid, categoria="contrato_banco").status_code == 422          # a sale document is not a lead row
    assert _iniciar(m, cid, mime="application/x-msdownload").status_code == 422
    assert _iniciar(m, cid, tamanho_bytes=60 * 1024 * 1024).status_code == 413


def test_the_responsibility_read(m):
    a, b = _lead(m, BR_A), _lead(m, BR_B)
    _enviar(m, a, recebido_de_corretor_id=BR_A, canal="whatsapp")
    _enviar(m, a, categoria="matricula", responsavel_coleta_tipo="escritorio", responsavel_coleta_corretor_id=None)
    _enviar(m, b, responsavel_coleta_corretor_id=BR_B, recebido_de_corretor_id=BR_A, canal="email")
    d = m.get("/documentos/responsabilidades", COORD).json()["data"]
    assert d["total"] == 3
    assert d["por_categoria_etapa"] == [
        {"etapa": "antes_da_visita", "categoria": "identidade_comprador", "corretor": 2, "escritorio": 0, "total": 2},
        {"etapa": "proposta", "categoria": "matricula", "corretor": 0, "escritorio": 1, "total": 1}]
    assert {x["corretor_id"]: (x["deveria_coletar"], x["entregou"]) for x in d["por_corretor"]} == {BR_A: (1, 2), BR_B: (1, 0)}
    assert m.get("/documentos/responsabilidades", MEMBRO).status_code == 404


# ---------------------------------------------------------------- who may upload at which stage: data


def test_admin_reads_and_uploads_by_default_and_a_plain_member_sees_nothing(m):
    cid = _lead(m)
    assert m.get(f"/{cid}/documentos", LEITOR).status_code == 200
    assert _iniciar(m, cid, LEITOR).status_code == 201
    assert m.get(f"/{cid}/documentos", MEMBRO).status_code == 404


def test_the_broker_of_the_lead_is_off_by_default_and_on_by_configuration(m):
    m.fontes.vincular_login(ORG, BR_A, MEMBRO)
    cid = _lead(m, BR_A)
    d = m.get(f"/{cid}/documentos", MEMBRO).json()["data"]
    assert d["pode_enviar"] is False
    r = _iniciar(m, cid, MEMBRO)
    assert r.status_code == 403 and r.json()["code"] == "papel_insuficiente"
    m.configurar(documentos={"enviar": {"corretor": ["primeiro_contato", "antes_da_visita"]}})
    assert m.get(f"/{cid}/documentos", MEMBRO).json()["data"]["pode_enviar"] is True
    doc = _enviar(m, cid, MEMBRO, responsavel_coleta_tipo=None, responsavel_coleta_corretor_id=None)
    ev = _eventos(m, cid)[0].data
    assert ev["documento_id"] == doc and ev["responsavel_coleta_corretor_id"] == BR_A and ev["recebido_de_corretor_id"] == BR_A and ev["canal"] == "sistema"


def test_a_broker_never_reaches_a_lead_that_is_not_his(m):
    m.fontes.vincular_login(ORG, BR_A, MEMBRO)
    m.configurar(documentos={"enviar": {"corretor": ["primeiro_contato"]}})
    outro = _lead(m, BR_B)
    assert m.get(f"/{outro}/documentos", MEMBRO).status_code == 404
    assert _iniciar(m, outro, MEMBRO).status_code == 404


def test_a_role_can_be_limited_to_some_stages(m):
    m.configurar(documentos={"enviar": {"coordenacao": ["proposta"]}})
    cid = _lead(m)
    r = _iniciar(m, cid, COORD)
    assert r.status_code == 403 and r.json()["code"] == "papel_insuficiente"
    assert _iniciar(m, cid, GERENTE).status_code == 201                                 # other roles keep their default
    assert _iniciar(m, cid, DONO).status_code == 201


def test_an_unknown_role_or_stage_in_the_configuration_is_refused(m):
    for enviar in ({"estagiario": ["proposta"]}, {"coordenacao": ["contrato"]}):
        r = m.chamar("PUT", "/configuracao", DONO, {"versao_base": 0, "conteudo": {"ativo": True, "documentos": {"enviar": enviar}}})
        assert r.status_code == 422


def test_module_off_is_403(m):
    cid = _lead(m)
    m.configurar(ativo=False)
    r = _iniciar(m, cid)
    assert r.status_code == 403 and r.json()["code"] == "modulo_desligado"


# ---------------------------------------------------------------- the lead becomes a sale


def _a_vista_ate_visita(m) -> str:
    cid = _lead(m)
    m.ok(cid, "marcar_visita", {"data": m.dia(0)}, GERENTE)
    m.ok(cid, "visita_resultado", {"aconteceu": True}, GERENTE)
    return cid


def _abrir_processo(m, pid=PROC):
    m.es.append(ORG, PROCESSO_VENDA_STREAM_TYPE, pid, [NewEvent("processo_aberto", {"processo_id": pid})], expected_version=0)


def test_confirmed_lead_files_go_to_the_sale_by_reference(m):
    cid = _a_vista_ate_visita(m)
    doc = _enviar(m, cid, GERENTE, recebido_de_corretor_id=BR_A, canal="whatsapp")
    _abrir_processo(m)
    m.ok(cid, "registrar_proposta", {"processo_id": PROC, "forma_pagamento": "a_vista"}, GERENTE)
    (pd,) = [d for d in m.proc_repo.docs.values() if d["processo_id"] == PROC]
    assert pd["storage_key"] == m.repo.docs[doc]["storage_key"] and pd["estado"] == "confirmado" and pd["categoria"] == "identidade_comprador"
    evs = [e for e in m.es.load(ORG, PROCESSO_VENDA_STREAM_TYPE, PROC).events if e.event_type == "documento_anexado"]
    assert len(evs) == 1 and evs[0].data["origem"] == "lead" and evs[0].data["origem_documento_id"] == doc and evs[0].data["caso_id"] == cid


def test_carrying_twice_carries_nothing_more(m):
    from app.modules.pre_venda.documentos import levar_ao_processo

    cid = _a_vista_ate_visita(m)
    _enviar(m, cid, GERENTE)
    _abrir_processo(m)
    m.ok(cid, "registrar_proposta", {"processo_id": PROC, "forma_pagamento": "a_vista"}, GERENTE)
    levar_ao_processo(store=m.es, processos_repo=m.proc_repo, docs_repo=m.repo, org_id=ORG, caso=m.servico.carregar(ORG, cid), processo_id=PROC,
                      actor_id=GERENTE, correlation_id=str(uuid.uuid4()))
    evs = [e for e in m.es.load(ORG, PROCESSO_VENDA_STREAM_TYPE, PROC).events if e.event_type == "documento_anexado"]
    assert len(evs) == 1 and len([d for d in m.proc_repo.docs.values() if d["processo_id"] == PROC]) == 1


def test_a_file_confirmed_after_the_proposal_also_goes_to_the_sale(m):
    cid = _a_vista_ate_visita(m)
    _abrir_processo(m)
    m.ok(cid, "registrar_proposta", {"processo_id": PROC, "forma_pagamento": "a_vista"}, GERENTE)
    _enviar(m, cid, GERENTE, categoria="matricula")
    assert [d["categoria"] for d in m.proc_repo.docs.values() if d["processo_id"] == PROC] == ["matricula"]


def test_a_missing_document_never_blocks_the_step_it_only_warns(m):
    cid = _a_vista_ate_visita(m)
    d = m.get(f"/{cid}/documentos", GERENTE).json()["data"]
    assert "Matrícula do imóvel" in d["avisos"]["registrar_proposta"]
    _abrir_processo(m)
    assert m.comando(cid, "registrar_proposta", {"processo_id": PROC, "forma_pagamento": "a_vista"}, GERENTE).status_code == 200


# ---------------------------------------------------------------- the owner's box (owner 2026-12-18)


def test_the_buyers_paper_goes_to_the_leads_person_and_the_propertys_waits_for_the_sale(m):
    cid = _lead(m)
    doc = _enviar(m, cid)
    (g,) = m.caixas.guardados
    assert (g["caixa"], g["dono"], g["tipo"]) == ("pessoa", m.servico.carregar(ORG, cid).cliente_id, "documento_identidade")
    assert m.repo.docs[doc]["caixa_documento_id"] == g["id"] and m.repo.docs[doc]["estado"] == "confirmado"
    assert m.chamar("POST", f"/{cid}/documentos/{doc}/confirmar", COORD).status_code == 200 and len(m.caixas.eventos) == 1


def test_a_box_that_fails_never_refuses_the_leads_upload(m):
    cid = _lead(m)
    m.caixas.falha = RuntimeError("caixa fora do ar")
    doc = _enviar(m, cid)
    assert m.repo.docs[doc]["estado"] == "confirmado" and not m.repo.docs[doc].get("caixa_documento_id")


def test_a_filed_paper_carried_into_the_sale_keeps_its_box_and_the_matricula_is_filed_on_the_property(m):
    cid = _a_vista_ate_visita(m)
    _enviar(m, cid, GERENTE)
    _enviar(m, cid, GERENTE, categoria="matricula")
    assert [g["caixa"] for g in m.caixas.guardados] == ["pessoa"]                                     # the lead does not say which property it is
    m.es.append(ORG, PROCESSO_VENDA_STREAM_TYPE, PROC, [NewEvent("processo_aberto", {"processo_id": PROC}),
                                                          NewEvent("imovel_vinculado", {"imovel_codigo": "AP001"})], expected_version=0)
    m.ok(cid, "registrar_proposta", {"processo_id": PROC, "forma_pagamento": "a_vista"}, GERENTE)
    ds = {d["categoria"]: d for d in m.proc_repo.docs.values() if d["processo_id"] == PROC}
    assert ds["identidade_comprador"]["caixa_documento_id"] == m.caixas.guardados[0]["id"]
    assert ds["matricula"]["caixa"] == "imovel" and [(g["caixa"], g["dono"]) for g in m.caixas.guardados[1:]] == [("imovel", "AP001")]
