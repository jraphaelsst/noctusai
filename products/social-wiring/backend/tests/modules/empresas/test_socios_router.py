"""The EMPRESA box's people (owner decisions 2026-12-16), through HTTP: `/api/empresas/{empresa_id}/socios`, `/negociacoes` and the person's
side `/api/empresas/pessoa/{cliente_id}/vinculos`.

AC-EM1 a person is linked to a company with one or more roles (sócio, administrador, representante legal), a share and dates; every change
       (link, change, end) is ONE `empresa_eventos` row written with the row (migration 434's functions; the contract fakes in rpc_fakes).
AC-EM2 an unknown role / a share over 100 is refused; a person or company of another org is a 404.
AC-EM3 the company's sales and, per person, the spouse of EACH sale come from `processo_envolvidos` (ids only).
AC-EM4 the company's box takes its own documents (contrato social, alterações, certidões), not only the Cartão CNPJ.
Auth is covered by `test_empresas_auth_boundary.py` (every mounted route, strict 401). All data is synthetic."""
from __future__ import annotations

from uuid import uuid4

from app.modules.empresas import documentos_service

from tests.modules.empresas.conftest import ORG_ID, auth, empresa_row

OUTRA_ORG = str(uuid4())


def _pessoa(scoped, nome="Ana Exemplo", org=ORG_ID):
    cid = str(uuid4())
    linhas = list(scoped.table("clientes").select("*").execute().data or [])
    scoped.set_table_data("clientes", [*linhas, {"id": cid, "org_id": org, "nome": nome, "nome_oficial": None}])
    return cid


def _empresa(scoped, org=ORG_ID):
    eid = str(uuid4())
    linhas = list(scoped.table("empresas").select("*").execute().data or [])
    scoped.set_table_data("empresas", [*linhas, {**empresa_row(eid), "org_id": org}])
    return eid


def _eventos(scoped):
    return [(e["evento"], e["cliente_id"]) for e in scoped.table("empresa_eventos").select("*").execute().data or []]


def test_ac_em1_link_change_and_end_each_write_one_event(client, scoped):
    eid, ana = _empresa(scoped), _pessoa(scoped)
    r = client.post(f"/api/empresas/{eid}/socios", json={"cliente_id": ana, "papeis": ["socio", "administrador"], "participacao_pct": 50,
                                                          "desde": "2019-03"}, headers=auth())
    assert r.status_code == 201, r.text
    assert r.json()["evento"] == "socio_vinculado"
    r = client.post(f"/api/empresas/{eid}/socios", json={"cliente_id": ana, "papeis": ["socio", "administrador"], "participacao_pct": 50,
                                                          "desde": "2019-03"}, headers=auth())
    assert r.status_code == 201 and r.json()["evento"] is None                      # nothing changed, nothing recorded
    r = client.post(f"/api/empresas/{eid}/socios", json={"cliente_id": ana, "papeis": ["representante_legal"], "participacao_pct": 50,
                                                          "desde": "2019-03"}, headers=auth())
    assert r.json()["evento"] == "socio_alterado"
    lista = client.get(f"/api/empresas/{eid}/socios", headers=auth()).json()
    assert [(i["cliente_id"], i["papeis"], i["nome"]) for i in lista["items"]] == [(ana, ["representante_legal"], "Ana Exemplo")]
    r = client.delete(f"/api/empresas/{eid}/socios/{ana}", headers=auth())
    assert r.status_code == 200 and r.json()["evento"] == "socio_desvinculado"
    assert client.get(f"/api/empresas/{eid}/socios", headers=auth()).json()["items"] == []
    assert _eventos(scoped) == [("socio_vinculado", ana), ("socio_alterado", ana), ("socio_desvinculado", ana)]
    assert client.delete(f"/api/empresas/{eid}/socios/{ana}", headers=auth()).status_code == 404


def test_ac_em2_refusals(client, scoped):
    eid, ana = _empresa(scoped), _pessoa(scoped)
    alheia, alheio = _empresa(scoped, org=OUTRA_ORG), _pessoa(scoped, org=OUTRA_ORG)
    r = client.post(f"/api/empresas/{eid}/socios", json={"cliente_id": ana, "papeis": ["dono"]}, headers=auth())
    assert r.status_code == 422
    r = client.post(f"/api/empresas/{eid}/socios", json={"cliente_id": ana, "papeis": []}, headers=auth())
    assert r.status_code == 422
    r = client.post(f"/api/empresas/{eid}/socios", json={"cliente_id": ana, "papeis": ["socio"], "participacao_pct": 120}, headers=auth())
    assert r.status_code == 422
    assert client.post(f"/api/empresas/{alheia}/socios", json={"cliente_id": ana, "papeis": ["socio"]}, headers=auth()).status_code == 404
    assert client.post(f"/api/empresas/{eid}/socios", json={"cliente_id": alheio, "papeis": ["socio"]}, headers=auth()).status_code == 404
    assert _eventos(scoped) == []


def test_ac_em3_the_companys_sales_and_the_spouse_of_each_sale(client, scoped):
    eid, ana, bruno, diego = _empresa(scoped), _pessoa(scoped), _pessoa(scoped, "Bruno Exemplo"), _pessoa(scoped, "Diego Exemplo")
    z, w, x = str(uuid4()), str(uuid4()), str(uuid4())
    base = {"org_id": ORG_ID, "de_tipo": None, "de_id": None, "regime_de_bens": None, "data_casamento": None}
    scoped.set_table_data("processo_envolvidos", [
        {**base, "processo_id": x, "papel": "vendedor", "tipo": "empresa", "envolvido_id": eid, "lado": "vendedor", "desde": "2026-12-01T10:00:00+00:00"},
        {**base, "processo_id": z, "papel": "conjuge", "tipo": "pessoa", "envolvido_id": bruno, "de_tipo": "pessoa", "de_id": ana, "lado": "vendedor",
         "regime_de_bens": "comunhao_parcial", "desde": "2026-12-02T10:00:00+00:00"},
        {**base, "processo_id": w, "papel": "conjuge", "tipo": "pessoa", "envolvido_id": ana, "de_tipo": "pessoa", "de_id": diego, "lado": "comprador",
         "desde": "2026-12-03T10:00:00+00:00"},
    ])
    scoped.set_table_data("processo_indice", [{"org_id": ORG_ID, "processo_id": p, "imovel_codigo": f"AP{i}", "terminal": False}
                                              for i, p in enumerate((x, z, w))])
    vendas = client.get(f"/api/empresas/{eid}/negociacoes", headers=auth()).json()["items"]
    assert [(v["processo_id"], v["papel"], v["imovel_codigo"]) for v in vendas] == [(x, "vendedor", "AP0")]
    d = client.get(f"/api/empresas/pessoa/{ana}/vinculos", headers=auth()).json()
    assert [(c["processo_id"], c["conjuge_nome"], c["regime_de_bens"]) for c in d["conjuges_por_venda"]] == [
        (w, "Diego Exemplo", None), (z, "Bruno Exemplo", "comunhao_parcial")]          # spouse Y in sale W, spouse X in sale Z


def test_ac_em4_the_company_box_takes_its_own_documents():
    for tipo in ("contrato_social", "alteracao_contratual", "certidao_empresa", "cartao_cnpj"):
        documentos_service.validar_upload(tipo_documento=tipo, content_type="application/pdf", tamanho_bytes=10)
    assert documentos_service.deve_extrair("cartao_cnpj") and not documentos_service.deve_extrair("contrato_social")
