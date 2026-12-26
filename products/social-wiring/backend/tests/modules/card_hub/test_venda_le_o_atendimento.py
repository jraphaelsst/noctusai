"""What a SALE reads from a card through `processos.atendimentos.SupabaseAtendimentos` (owner decision 2026-12-14), over the mock DB and the real
loader: the atendimento the team chose and no other one of the same client, and only the files of the people and the property asked for.

All data is synthetic."""
from __future__ import annotations

from uuid import uuid4

import pytest

from app.modules.processos.atendimentos import SupabaseAtendimentos
from tests.modules.card_hub.conftest import ORG_ID
from tests.modules.card_hub.test_contrato_gerador_endpoints import _T0, _rows, _seed_completo


OTHER_ORG_ID = "99999999-9999-4999-8999-999999999999"


def _mais(scoped, tabela: str, *linhas: dict) -> None:
    scoped.set_table_data(tabela, _rows(scoped, tabela) + list(linhas))


def _vendedor(scoped, ids) -> str:
    return next(r["cliente_id"] for r in _rows(scoped, "atendimento_partes") if r["lado"] == "vendedor")


def _doc(cliente_id: str, tipo: str, **over) -> dict:
    return {"id": str(uuid4()), "org_id": ORG_ID, "cliente_id": cliente_id, "tipo_documento": tipo, "deleted_at": None, "created_at": _T0, **over}


def _doc_imovel(tipo: str, **over) -> dict:
    return {"id": str(uuid4()), "org_id": ORG_ID, "codigo": "EX001", "tipo_documento": tipo, "deleted_at": None, "created_at": _T0, **over}


@pytest.fixture
def hub(client, scoped):
    return SupabaseAtendimentos(scoped)


def test_the_chosen_atendimento_is_read_even_when_the_client_has_a_newer_one(scoped, hub):
    ids = _seed_completo(scoped)
    outro = str(uuid4())
    _mais(scoped, "atendimentos", {**_rows(scoped, "atendimentos")[0], "id": outro, "created_at": "2026-02-01T00:00:00+00:00"})
    escolhido = hub.por_id(ORG_ID, ids["atendimento"])
    assert [c.id for c in escolhido.contratos] == [ids["contrato"]]
    dados = hub.dados(ORG_ID, escolhido, ids["contrato"], None)
    assert [p.nome_cadastro or p.nome for p in dados.vendedores] and dados.parcelas and dados.imovel.codigo == "EX001"
    vazio = hub.dados(ORG_ID, hub.por_id(ORG_ID, outro), None, None)                # the other deal of the same person lends nothing of this one
    assert vazio.vendedores == [] and vazio.parcelas == []


def test_an_atendimento_of_another_org_does_not_exist(scoped, hub):
    ids = _seed_completo(scoped)
    assert hub.por_id(OTHER_ORG_ID, ids["atendimento"]) is None
    assert hub.por_id(ORG_ID, ids["atendimento"]) is not None


def test_only_the_files_of_the_people_the_property_and_the_results_asked_for(scoped, hub):
    ids = _seed_completo(scoped)
    v, estranho = _vendedor(scoped, ids), str(uuid4())
    rg, apagado, alheio = _doc(v, "rg"), _doc(v, "cnh", deleted_at=_T0), _doc(estranho, "rg")
    _mais(scoped, "cliente_documentos", rg, apagado, alheio, _doc(v, "cin", org_id=OTHER_ORG_ID))
    boa, encerrada, vista, iptu = (_doc_imovel("matricula"), _doc_imovel("matricula", matricula_encerrada=True),
                                   _doc_imovel("matricula", tipo_documento_matricula="visualizacao"), _doc_imovel("guia_iptu"))
    _mais(scoped, "imovel_documentos", boa, encerrada, vista, iptu, _doc_imovel("cnd_iptu", codigo="EX999"))
    fgts = {"id": str(uuid4()), "org_id": ORG_ID, "atendimento_id": ids["atendimento"], "tipo_documento": "extratos_fgts", "deleted_at": None, "created_at": _T0}
    _mais(scoped, "atendimento_documentos", fgts, {**fgts, "id": str(uuid4()), "atendimento_id": str(uuid4()), "tipo_documento": "guia_itbi"})
    linhas = _rows(scoped, "certidao_resultados")
    com, link, sem, nao_pedida = linhas[:4]
    com["arquivo_url"] = nao_pedida["arquivo_url"] = f"{ORG_ID}/certidoes/a.pdf"
    link["arquivo_url"] = "https://emissor.exemplo.test/a.pdf"
    scoped.set_table_data("certidao_resultados", linhas)

    a = hub.arquivos(ORG_ID, hub.por_id(ORG_ID, ids["atendimento"]), [v], "EX001", [com["id"], link["id"], sem["id"]])

    assert set(a.clientes) == {v} and a.clientes[v]["rg"] == (rg["id"],) and not {"cnh", "cin"} & set(a.clientes[v])
    assert a.imovel == {"matricula": (boa["id"],), "guia_iptu": (iptu["id"],)}
    assert a.atendimento == {"extratos_fgts": (fgts["id"],)}
    assert a.certidoes == {com["id"]}                                               # a link at the issuer, or no file, is not a document here


def test_who_signs_on_each_side_is_read_from_the_card_rows_titular_first_and_no_one_else(scoped, hub):
    ids = _seed_completo(scoped)
    a = hub.por_id(ORG_ID, ids["atendimento"])
    v = _vendedor(scoped, ids)
    antigo, conjuge = str(uuid4()), str(uuid4())
    base = {k: val for k, val in _rows(scoped, "atendimento_partes")[0].items() if k not in ("id", "cliente_id", "lado", "papel")}
    _mais(scoped, "atendimento_partes", {**base, "id": str(uuid4()), "cliente_id": antigo, "lado": "vendedor", "papel": "antigo_proprietario"},
          {**base, "id": str(uuid4()), "cliente_id": conjuge, "lado": "vendedor", "papel": "conjuge"},
          {**base, "id": str(uuid4()), "cliente_id": None, "lado": "vendedor", "papel": "proprietario"})
    lados = hub.partes(ORG_ID, a)
    assert [p.cliente_id for p in lados["comprador"]] == [a.cliente_id]
    assert [p.cliente_id for p in lados["vendedor"]] == [v]                            # a previous owner, a spouse and a company sign apart
    assert lados["vendedor"][0].cpf and (lados["vendedor"][0].nome or lados["vendedor"][0].nome_cadastro)
    assert hub.partes(OTHER_ORG_ID, a) == {}
