"""The sale checklist's files live in their OWNER BOX (owner 2026-12-16 / 2026-12-18): personal papers on the person, the property's on the imóvel,
a company's on the empresa; only what is born of the deal stays on the sale.

AC-NC1 every row of the checklist says, explicitly, which tipo of which box it is (or that it is the deal's own).
AC-NC2 confirming an upload files it in the box of the ONE owner its row can be about, by reference, once.
AC-NC3 no owner known, or more than one: nothing is refused, the file counts as before, marked `sem_dono`; linking the party files it by itself.
AC-NC4 a file in the box answers the row in every sale of that person / property; a certidão only for 30 days.
AC-NC5 a failure of the boxes never loses an upload nor blocks a command, and the next run files it.
All data is synthetic."""
from __future__ import annotations

import pytest

from app.modules.card_hub.proveniencia import fontes
from app.modules.processos import documentos_etapas as de
from app.modules.processos.caixas import destino
from app.modules.processos.leads_das_partes import DocumentoSW, EmpresaSW

from .conftest import CORRETOR_A, GILSON, JOSI, ORG, OUTRA_ORG
from .test_documentos import BYTES, put_bytes
from .test_envolvidos import ANA, BRUNO, CARLA, FIRMA, conjuge, gente, ligar

IMOVEL = "AP001"


def anexar(mundo, pid, categoria, parte="vendedor", tipo="pessoal", nome="arquivo.pdf"):
    corpo = {"parte": parte, "tipo": tipo, "categoria": categoria, "nome": nome, "mime": "application/pdf", "tamanho_bytes": len(BYTES),
             "responsavel_coleta_tipo": "escritorio"}
    r = mundo.post(f"/{pid}/documentos/uploads", corpo)
    assert r.status_code == 201, r.text
    doc = r.json()["data"]["documento_id"]
    assert put_bytes(mundo, pid, doc).status_code == 200
    r = mundo.post(f"/{pid}/documentos/{doc}/confirmar", {})
    assert r.status_code == 200, r.text
    return r.json()["data"]


def linhas(mundo, pid):
    r = mundo.get(f"/{pid}/documentos-dos-leads")
    assert r.status_code == 200, r.text
    return {x["chave"]: x for x in r.json()["data"]["linhas"]}


def soltos(mundo, pid):
    return mundo.get(f"/{pid}/documentos-dos-leads").json()["data"]["sem_dono"]


def situacao(mundo, pid, chave):
    return next(i["situacao"] for e in de.checklist(mundo.servico.carregar(ORG, pid), hoje=mundo.servico.hoje()) for i in e["itens"] if i["chave"] == chave)


def firma(mundo):
    mundo.leads_sw.adicionar_empresa(ORG, EmpresaSW(FIRMA, "11222333000181", "Empresa Exemplo Ltda"))


def ligar_firma(mundo, pid, lado="vendedor"):
    return mundo.ok(pid, "participante_vinculado", {"papel": lado, "tipo": "empresa", "id": FIRMA})


# --------------------------------------------------------------------------- AC-NC1 the catalog


def test_ac_nc1_every_file_row_of_the_checklist_is_mapped_and_nothing_else_is():
    arquivos = {i["chave"] for itens in de.catalogo().values() for i in itens if not i["dado"]} | {c for eq in de.CATEGORIAS_EQUIVALENTES.values() for c in eq}
    assert set(fontes.TIPO_DO_CHECKLIST) == arquivos
    assert {fontes.caixa_do_tipo(t) for t in fontes.TIPO_DO_CHECKLIST.values() if t} == {"pessoa", "empresa", "imovel"}


def test_ac_nc1_only_what_is_born_of_the_deal_stays_on_the_sale():
    do_negocio = {i["chave"] for itens in de.catalogo().values() for i in itens if not i["dado"] and i["parte"] == "venda"}
    assert {c for c, t in fontes.TIPO_DO_CHECKLIST.items() if t is None} == do_negocio


def test_ac_nc1_what_the_checklist_files_in_a_box_answers_the_same_row_from_the_box():
    onde = {"pessoa": "cliente", "imovel": "imovel"}
    for chave, tipo in fontes.TIPO_DO_CHECKLIST.items():
        if tipo is None or (caixa := fontes.caixa_do_tipo(tipo)) == "empresa":
            continue
        linha = next(k for k in de.DO_CARD if chave in de.CATEGORIAS_EQUIVALENTES.get(k, (k,)))
        aceitos = {t for o, ts in de.DO_CARD[linha][1] if o == onde[caixa] for t in ts}
        assert tipo in aceitos or chave == "cpf_comprador", (chave, tipo)      # the old "CPF" row alone is not a whole identity


@pytest.mark.parametrize("tipo,parte,esperado", [("pessoal", "comprador", "outro"), ("certidao", "vendedor", "outro"), ("contrato", "venda", None),
                                                 ("pessoal", "imovel", None)])
def test_ac_nc1_the_old_coarse_rows_have_an_explicit_place_and_no_guess(tipo, parte, esperado):
    d = destino({"categoria": None, "tipo": tipo, "parte": parte}, (), "AP001")
    assert (d.tipo if d else None) == esperado


# --------------------------------------------------------------------------- AC-NC2 filed in the owner's box


def test_ac_nc2_a_sellers_identity_goes_to_the_person_by_reference_and_once(mundo):
    gente(mundo, ANA)
    pid = mundo.registrar()
    assert ligar(mundo, pid, "vendedor", ANA).status_code == 200
    d = anexar(mundo, pid, "identidade_vendedor")
    assert d["caixa"] == "pessoa" and d["sem_dono"] is False and d["estado"] == "confirmado"
    (g,) = mundo.caixas.guardados
    assert (g["caixa"], g["dono"], g["tipo"]) == ("pessoa", ANA, "documento_identidade")
    assert g["storage_key"] == mundo.repo.docs[d["documento_id"]]["storage_key"]                      # the same object, no copy
    assert mundo.post(f"/{pid}/documentos/{d['documento_id']}/confirmar", {}).status_code == 200      # a double click
    assert [e["tipo_evento"] for e in mundo.caixas.eventos] == ["documento_guardado"]
    assert situacao(mundo, pid, "identidade_vendedor") == "recebido"
    assert mundo.post(f"/{pid}/documentos/{d['documento_id']}/acesso", {}, JOSI).status_code == 200    # still opens from the sale


def test_ac_nc2_the_property_the_spouse_and_the_deal_each_in_its_place(mundo):
    gente(mundo, ANA, BRUNO)
    pid = mundo.registrar()
    ligar(mundo, pid, "vendedor", ANA)
    assert conjuge(mundo, pid, ANA, BRUNO).status_code == 200
    assert anexar(mundo, pid, "matricula", "imovel", "certidao")["caixa"] == "imovel"
    assert anexar(mundo, pid, "identidade_conjuge_vendedor", "conjuge_vendedor")["caixa"] == "pessoa"
    d = anexar(mundo, pid, "guia_itbi", "venda", "contrato")
    assert d["caixa"] is None and d["sem_dono"] is False                                             # the deal's own paper
    assert [(g["dono"], g["tipo"]) for g in mundo.caixas.guardados] == [(IMOVEL, "matricula"), (BRUNO, "documento_identidade")]


def test_ac_nc2_a_company_seller_keeps_its_certidoes_and_cnpj_on_the_company(mundo):
    firma(mundo)
    pid = mundo.registrar()
    ligar_firma(mundo, pid)
    assert anexar(mundo, pid, "cartao_cnpj", tipo="certidao")["caixa"] == "empresa"
    assert anexar(mundo, pid, "certidao_tjsp_esaj", tipo="certidao")["caixa"] == "empresa"
    assert [(g["dono"], g["tipo"]) for g in mundo.caixas.guardados] == [(FIRMA, "cartao_cnpj"), (FIRMA, "certidao_empresa")]


def test_ac_nc2_a_certidao_of_a_side_with_a_person_and_a_company_has_no_single_owner(mundo):
    gente(mundo, ANA)
    firma(mundo)
    pid = mundo.registrar()
    ligar(mundo, pid, "vendedor", ANA)
    ligar_firma(mundo, pid)
    assert anexar(mundo, pid, "certidao_tjsp_esaj", tipo="certidao")["sem_dono"] is True
    assert anexar(mundo, pid, "identidade_vendedor")["caixa"] == "pessoa"                             # an identity is only ever a person's


# --------------------------------------------------------------------------- AC-NC3 no owner yet


def test_ac_nc3_without_the_party_the_upload_is_accepted_and_filed_when_the_party_is_linked(mundo):
    gente(mundo, ANA)
    pid = mundo.registrar()
    d = anexar(mundo, pid, "identidade_vendedor")
    assert d["caixa"] is None and d["sem_dono"] is True and situacao(mundo, pid, "identidade_vendedor") == "recebido"
    assert soltos(mundo, pid) == [d["documento_id"]] and mundo.caixas.guardados == []
    assert ligar(mundo, pid, "vendedor", ANA).status_code == 200
    assert soltos(mundo, pid) == [] and mundo.caixas.guardados[0]["dono"] == ANA
    assert mundo.caixas.eventos[0]["tipo_evento"] == "documento_movido"
    lista = mundo.get(f"/{pid}/documentos").json()["data"]
    assert [(x["documento_id"], x["caixa"], x["sem_dono"]) for x in lista] == [(d["documento_id"], "pessoa", False)]


def test_ac_nc3_two_people_on_the_side_are_never_guessed(mundo):
    gente(mundo, ANA, BRUNO)
    pid = mundo.registrar()
    ligar(mundo, pid, "vendedor", ANA)
    ligar(mundo, pid, "vendedor", BRUNO)
    assert anexar(mundo, pid, "identidade_vendedor")["sem_dono"] is True and mundo.caixas.guardados == []


def test_ac_nc3_the_spouse_linked_later_receives_her_file(mundo):
    gente(mundo, ANA, BRUNO)
    pid = mundo.registrar()
    ligar(mundo, pid, "vendedor", ANA)
    assert anexar(mundo, pid, "identidade_conjuge_vendedor", "conjuge_vendedor")["sem_dono"] is True
    assert conjuge(mundo, pid, ANA, BRUNO).status_code == 200
    assert mundo.caixas.guardados[0]["dono"] == BRUNO


# --------------------------------------------------------------------------- AC-NC4 the box answers every sale


def test_ac_nc4_a_file_sent_in_one_sale_answers_the_next_sale_of_the_same_person_and_property(mundo):
    gente(mundo, ANA)
    a, b = mundo.registrar(), mundo.registrar()
    ligar(mundo, a, "vendedor", ANA)
    doc = anexar(mundo, a, "identidade_vendedor")
    anexar(mundo, a, "matricula", "imovel", "certidao")
    assert "identidade_vendedor" not in linhas(mundo, b)                                              # not her sale yet
    assert linhas(mundo, b)["matricula"]["completo"] is True                                         # the property is the same: no party needed
    ligar(mundo, b, "vendedor", ANA)
    x = linhas(mundo, b)["identidade_vendedor"]
    assert x["completo"] is True and [d["origem"] for d in x["documentos"]] == ["cliente"]
    assert x["documentos"][0]["documento_id"] == mundo.repo.docs[doc["documento_id"]]["caixa_documento_id"]


def test_ac_nc4_a_file_of_the_property_opens_from_the_sale_and_another_orgs_or_propertys_never(mundo):
    pid = mundo.registrar()
    mundo.leads_sw.do_imovel[(ORG, IMOVEL)] = [DocumentoSW("imovel", "doc-mat", None, "matricula", "m.pdf", None, IMOVEL)]
    mundo.leads_sw.do_imovel[(OUTRA_ORG, IMOVEL)] = [DocumentoSW("imovel", "doc-fora", None, "iptu", "x.pdf", None, IMOVEL)]
    mundo.leads_sw.do_imovel[(ORG, "AP002")] = [DocumentoSW("imovel", "doc-outro", None, "matricula", "y.pdf", None, "AP002")]
    abrir = lambda doc, user=GILSON: mundo.post(f"/{pid}/documentos-dos-leads/imovel/{doc}/acesso", {}, user).status_code  # noqa: E731
    assert abrir("doc-mat") == 200 and mundo.leads_sw.acessos == [(ORG, "imovel", "doc-mat")]
    assert abrir("doc-fora") == 404 and abrir("doc-outro") == 404
    assert abrir("doc-mat", CORRETOR_A) == 403


def test_ac_nc4_the_spouses_listed_file_opens_too(mundo):
    gente(mundo, ANA, BRUNO, over={BRUNO: {"arquivos": (DocumentoSW("cliente", "doc-b", BRUNO, "rg", "rg.pdf"),)}})
    pid = mundo.registrar()
    ligar(mundo, pid, "vendedor", ANA)
    conjuge(mundo, pid, ANA, BRUNO)
    assert linhas(mundo, pid)["identidade_conjuge_vendedor"]["completo"] is True
    assert mundo.post(f"/{pid}/documentos-dos-leads/cliente/doc-b/acesso", {}).status_code == 200


def test_ac_nc4_a_certidao_in_the_box_counts_for_30_days_an_identity_does_not_expire(mundo):
    velha = "2020-01-10T12:00:00+00:00"
    gente(mundo, ANA, over={ANA: {"arquivos": (DocumentoSW("cliente", "d1", ANA, "tjsp_esaj", "c.pdf", velha),
                                               DocumentoSW("cliente", "d2", ANA, "documento_identidade", "i.pdf", velha))}})
    mundo.leads_sw.do_imovel[(ORG, IMOVEL)] = [DocumentoSW("imovel", "d3", None, "matricula", "m.pdf", velha, IMOVEL),
                                               DocumentoSW("imovel", "d4", None, "guia_iptu", "g.pdf", velha, IMOVEL)]
    pid = mundo.registrar()
    ligar(mundo, pid, "vendedor", ANA)
    ls = linhas(mundo, pid)
    assert ls["identidade_vendedor"]["completo"] and ls["iptu"]["completo"]
    for chave in ("certidao_tjsp_esaj", "matricula"):
        assert ls[chave]["completo"] is False and ls[chave]["vencidas"][0]["emitida_em"] == "2020-01-10"


# --------------------------------------------------------------------------- AC-NC5 never a lost upload, never a new block


def test_ac_nc5_a_box_that_fails_loses_nothing_and_the_next_run_files_it(mundo):
    gente(mundo, ANA, CARLA)
    pid = mundo.registrar()
    mundo.caixas.falha = RuntimeError("caixa fora do ar")
    d = anexar(mundo, pid, "identidade_vendedor")
    assert ligar(mundo, pid, "vendedor", ANA).status_code == 200                                      # the link is not stopped either
    assert situacao(mundo, pid, "identidade_vendedor") == "recebido" and soltos(mundo, pid) == [d["documento_id"]]
    mundo.caixas.falha = None
    anexar(mundo, pid, "comprovante_endereco_vendedor")
    assert soltos(mundo, pid) == [] and len(mundo.caixas.guardados) == 2


def test_ac_nc5_a_sale_with_no_property_yet_files_the_matricula_when_the_property_arrives(mundo):
    pid = mundo.registrar(imovel_codigo=None)
    assert anexar(mundo, pid, "matricula", "imovel", "certidao")["sem_dono"] is True
    mundo.ok(pid, "imovel_vinculado", {"imovel_codigo": "AP002"})
    assert mundo.caixas.guardados[0]["dono"] == "AP002" and soltos(mundo, pid) == []
