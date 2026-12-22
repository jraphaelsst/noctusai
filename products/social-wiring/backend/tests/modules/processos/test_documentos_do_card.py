"""The documents the LINKED card holds count for the sale (owner decision 2026-12-14: one place for the data), and a contract made outside the
system passes the same document gate as a generated one. All data is synthetic."""
from __future__ import annotations

from dataclasses import replace

import pytest

from app.modules.card_hub import financiamento_service, pacto_antenupcial_service
from app.modules.card_hub.contrato_gerador.frases import CERTIDAO_UNICA_SP, CERTIDOES_SUBSTITUIDAS_PELA_UNICA_SP
from app.modules.card_hub.proveniencia.fontes import FONTES_REGISTRO, TIPO_DO_CHECKLIST, caixa_do_tipo
from app.modules.imovel_hub import documentos_service as imovel_documentos
from app.modules.processos.documentos_card import Arquivos
from app.modules.processos.documentos_etapas import DO_CARD, catalogo, checklist
from tests.modules.card_hub import contrato_gerador_fixtures as fx

from .conftest import CORRETOR_A, ORG
from .test_vinculo_atendimento import atendimento, card_v1, confirmar, gerar, prontidao, venda

VENDEDOR, COMPRADORA = fx.vendedor().cliente_id, fx.compradora().cliente_id
# the FGTS certificate is a company's in the generator's rule and a seller's row in the checklist: no person of the card can hold it
CERTIDOES_DO_CHECKLIST = tuple(c for c in DO_CARD if c.startswith("certidao_") and not c.endswith("_comprador") and not c.startswith("certidao_estado_civil") and c != "certidao_fgts_regularidade")


def card_com_certidoes(*pessoas_extra):
    """The complete card, every seller's certidão result with its own id (`<client>:<type>`)."""
    c = card_v1()
    sellers = [*c.vendedores, *pessoas_extra]
    return replace(c, vendedores=[replace(p, certidoes=[replace(x, resultado_id=f"{p.cliente_id}:{x.tipo}") for x in p.certidoes]) for p in sellers])


def no_card(mundo, clientes=None, *, atendimento_docs=None, imovel=None, certidoes=()):
    """What the sale's only atendimento holds."""
    [(org, aid)] = mundo.atendimentos.linhas
    mundo.atendimentos.guardados[aid] = Arquivos(clientes=clientes or {}, atendimento=atendimento_docs or {}, imovel=imovel or {}, certidoes=frozenset(certidoes))


def faltam(mundo, pid):
    return {f["chave"]: f for f in prontidao(mundo, pid)["documentos_faltando"]}


def linhas(mundo, pid):
    r = mundo.get(f"/{pid}/documentos-do-atendimento")
    assert r.status_code == 200, r.text
    return {x["chave"]: x for x in r.json()["data"]["linhas"]}


def sem(mundo, *chaves, card=None, **kw):
    pid = venda(mundo, card, documentos=False, **kw)
    mundo.documentar(pid, menos=chaves)
    return pid


def test_a_document_of_the_card_satisfies_the_gate_and_says_where_it_came_from(mundo):
    pid = sem(mundo, "identidade_vendedor", "matricula")
    assert set(faltam(mundo, pid)) == {"identidade_vendedor", "matricula"}
    no_card(mundo, {VENDEDOR: {"cnh": ("d1",)}}, imovel={"matricula": ("m1",)})
    assert faltam(mundo, pid) == {} and prontidao(mundo, pid)["pronto"]
    assert linhas(mundo, pid)["identidade_vendedor"] == {"chave": "identidade_vendedor", "rotulo": "Documento de identidade do vendedor (RG e CPF, CNH ou CIN)",
                                                             "parte": "vendedor", "completo": True, "documento_ids": ["d1"], "falta_de": [],
                                                             "vencidas": []}
    assert linhas(mundo, pid)["matricula"]["completo"]
    assert gerar(mundo, pid).status_code == 201
    fatos = str([e.data for e in mundo.servico.carregar(ORG, pid).eventos])
    assert "'d1'" not in fatos and "'m1'" not in fatos                              # read at the moment, never copied


def test_the_document_of_a_client_who_is_not_a_party_never_counts_nor_is_read(mundo):
    pid = sem(mundo, "identidade_vendedor")
    no_card(mundo, {"outro-cliente-do-card": {"rg": ("x1",), "cnh": ("x2",)}, COMPRADORA: {"rg": ("c1",)}})
    assert set(faltam(mundo, pid)) == {"identidade_vendedor"}                      # nor the buyer's for the seller's row
    assert gerar(mundo, pid).status_code == 201                                     # a missing document only warns (2026-12-16)
    assert all("outro-cliente-do-card" not in ids for ids in mundo.atendimentos.clientes_lidos)


def test_a_card_type_the_table_does_not_name_satisfies_nothing(mundo):
    pid = sem(mundo, "identidade_vendedor", "matricula")
    no_card(mundo, {VENDEDOR: {"cpf": ("d1",), "outro": ("d2",), "a_classificar": ("d3",), "contrato": ("d4",)}}, imovel={"outro": ("i1",)})
    assert set(faltam(mundo, pid)) == {"identidade_vendedor", "matricula"}


def test_a_side_whose_confirmed_person_is_another_never_uses_the_cards_documents(mundo):
    pid = sem(mundo, "identidade_vendedor", "identidade_comprador")
    no_card(mundo, {VENDEDOR: {"cnh": ("d1",)}, COMPRADORA: {"cnh": ("c1",)}})
    confirmar(mundo, pid, "vendedor", {"cpf": "39053344705", "nome_oficial": "Outra Pessoa"})
    assert set(faltam(mundo, pid)) == {"identidade_vendedor"}


def test_every_person_who_signs_needs_the_document_and_the_screen_names_who_lacks_it(mundo):
    outro = replace(fx.vendedor(), cliente_id="cli-v2", parte_id="cli-v2", nome="Sicrano de Tal", cpf="390.533.447-05")
    c = card_com_certidoes(outro)
    pid = sem(mundo, "identidade_vendedor", "comprovante_endereco_vendedor", card=c)
    no_card(mundo, {VENDEDOR: {"cnh": ("d1",), "comprovante_endereco": ("e1",)}})
    f = faltam(mundo, pid)
    assert f["identidade_vendedor"]["falta_de"] == ["Sicrano de Tal"] and f["comprovante_endereco_vendedor"]["falta_de"] == ["Sicrano de Tal"]
    assert not linhas(mundo, pid)["identidade_vendedor"]["completo"]
    no_card(mundo, {VENDEDOR: {"cnh": ("d1",), "comprovante_endereco": ("e1",)}, "cli-v2": {"rg": ("d2",), "comprovante_endereco": ("e2",)}})
    assert faltam(mundo, pid) == {}


def test_a_couple_shares_the_marriage_certificate_and_the_address_but_not_the_identity(mundo):
    c = card_com_certidoes()
    v = replace(c.vendedores[0], conjuge_cliente_id="cli-v2")
    conjuge = replace(v, cliente_id="cli-v2", parte_id="cli-v2", nome="Conjuge de Tal", cpf="390.533.447-05", conjuge_cliente_id=VENDEDOR)
    pid = sem(mundo, "identidade_vendedor", "certidao_estado_civil_vendedor", "comprovante_endereco_vendedor", card=replace(c, vendedores=[v, conjuge]))
    no_card(mundo, {VENDEDOR: {"certidao_casamento": ("k1",), "comprovante_endereco": ("e1",), "rg": ("d1",)}})
    assert faltam(mundo, pid)["identidade_vendedor"]["falta_de"] == ["Conjuge de Tal"]
    assert set(faltam(mundo, pid)) == {"identidade_vendedor"}
    no_card(mundo, {VENDEDOR: {"certidao_nascimento": ("k1",), "comprovante_endereco": ("e1",), "rg": ("d1",)}, "cli-v2": {"rg": ("d2",)}})
    # married: only the marriage certificate counts, a birth certificate answers nothing for either spouse (Marina 2026-12-21)
    assert "certidao_estado_civil_vendedor" in faltam(mundo, pid) and "certidao_estado_civil_vendedor" not in linhas(mundo, pid)


def test_a_single_persons_birth_certificate_answers_the_civil_status_row(mundo):
    pid = sem(mundo, "certidao_estado_civil_vendedor", card=card_com_certidoes())
    no_card(mundo, {VENDEDOR: {"certidao_nascimento": ("k1",)}})
    assert "certidao_estado_civil_vendedor" not in faltam(mundo, pid)


def test_the_certidoes_of_the_card_count_only_with_their_file(mundo):
    pid = sem(mundo, *CERTIDOES_DO_CHECKLIST, card=card_com_certidoes())
    tipos = [x.removeprefix("certidao_") for x in CERTIDOES_DO_CHECKLIST]
    assert set(faltam(mundo, pid)) == set(CERTIDOES_DO_CHECKLIST)                    # results typed on the card, no file
    no_card(mundo, certidoes=[f"{VENDEDOR}:{t}" for t in tipos])
    assert faltam(mundo, pid) == {}


def test_the_retired_sp_pair_and_the_systems_tjsp_stand_in_as_in_the_generator(mundo):
    c = card_v1()
    hoje = [x for x in fx.certidoes_completas(fx.dias_antes(5)) if x.tipo != CERTIDAO_UNICA_SP]
    velhas = [*(replace(x, resultado_id=f"r:{x.tipo}", tipo="tjsp" if x.tipo == "tjsp_esaj" else x.tipo) for x in hoje),
              *(replace(hoje[0], resultado_id=f"r:{t}", tipo=t) for t in CERTIDOES_SUBSTITUIDAS_PELA_UNICA_SP)]
    pid = sem(mundo, "certidao_certidao_unica_sp", "certidao_tjsp_esaj", card=replace(c, vendedores=[replace(c.vendedores[0], certidoes=velhas)]))
    par = [f"r:{t}" for t in CERTIDOES_SUBSTITUIDAS_PELA_UNICA_SP]
    no_card(mundo, certidoes=["r:tjsp_esaj", par[0]])
    assert set(faltam(mundo, pid)) == {"certidao_certidao_unica_sp"}                # half of the pair is not the pair
    no_card(mundo, certidoes=["r:tjsp_esaj", *par])
    assert faltam(mundo, pid) == {}


def test_an_unlinked_sale_counts_only_its_own_documents(mundo):
    pid = sem(mundo, "identidade_vendedor")
    no_card(mundo, {VENDEDOR: {"cnh": ("d1",)}})
    assert faltam(mundo, pid) == {}
    mundo.ok(pid, "vinculo_do_atendimento_corrigido", {"atendimento_id": None})
    assert set(faltam(mundo, pid)) == {"identidade_vendedor"}
    r = mundo.get(f"/{pid}/documentos-do-atendimento").json()["data"]
    assert r == {"atendimento": None, "linhas": []}


def test_the_rows_are_known_before_the_proposal_is_accepted_and_only_to_the_staff(mundo):
    a = atendimento(mundo)
    mundo.atendimentos.contratos_dados[(a.id, a.contratos[0].id)] = card_v1()
    no_card(mundo, imovel={"matricula": ("m1",)})
    pid = mundo.registrar()
    assert linhas(mundo, pid)["matricula"]["completo"]
    assert mundo.get(f"/{pid}/documentos-do-atendimento", CORRETOR_A).status_code == 403


def test_a_removed_or_merged_atendimento_lends_nothing(mundo):
    pid = sem(mundo, "matricula")
    no_card(mundo, imovel={"matricula": ("m1",)})
    [(chave, a)] = mundo.atendimentos.linhas.items()
    mundo.atendimentos.linhas[chave] = replace(a, substituida_por="outro")
    assert set(faltam(mundo, pid)) == {"matricula"}


# --------------------------------------------------------------------------- the contract made outside the system


def enviar_contrato(mundo, pid):
    """The three calls the screen makes: open the upload, send the bytes, confirm; then the version."""
    dados = b"%PDF-1.4 contrato"
    doc = mundo.post(f"/{pid}/documentos/uploads", {"parte": "venda", "tipo": "contrato", "nome": "contrato.pdf", "mime": "application/pdf",
                                                    "tamanho_bytes": len(dados), "trilha": "contrato"}).json()["data"]["documento_id"]
    assert mundo.chamar("PUT", f"/{pid}/documentos/{doc}/conteudo", raw=dados, headers={"Content-Type": "application/pdf"}).status_code == 200
    assert mundo.post(f"/{pid}/documentos/{doc}/confirmar", {}).status_code == 200
    return mundo.post(f"/{pid}/minuta/versoes", {"documento_id": doc, "expected_version": mundo.servico.carregar(ORG, pid).versao})


def test_an_uploaded_contract_is_accepted_with_documents_missing_and_they_stay_listed(mundo):
    """Owner 2026-12-16: Marina could not upload a contract with 23 documents missing; the upload never waits for documents."""
    pid = sem(mundo, "matricula")
    assert enviar_contrato(mundo, pid).status_code == 201
    assert len(mundo.servico.carregar(ORG, pid).minuta_versoes) == 1
    assert [f["chave"] for f in prontidao(mundo, pid)["documentos_faltando"]] == ["matricula"]


def test_a_text_written_from_nothing_is_a_first_version_even_with_documents_missing(mundo):
    pid = sem(mundo, "matricula")
    def redigir():
        return mundo.post(f"/{pid}/minuta/comandos/minuta_redigida", {"expected_version": mundo.servico.carregar(ORG, pid).versao,
                                                                      "clausulas": [{"numero": "1", "texto": "Texto."}]})
    assert redigir().status_code == 200 and len(mundo.servico.carregar(ORG, pid).minuta_versoes) == 1


def test_a_version_that_already_exists_stays_readable_and_editable(mundo):
    pid = sem(mundo, "matricula")
    no_card(mundo, imovel={"matricula": ("m1",)})
    assert enviar_contrato(mundo, pid).status_code == 201
    no_card(mundo)                                                                  # the document left the card afterwards
    assert mundo.get(f"/{pid}/minuta/versoes/1").status_code == 200
    r = mundo.post(f"/{pid}/minuta/comandos/minuta_redigida", {"expected_version": mundo.servico.carregar(ORG, pid).versao,
                                                               "clausulas": [{"numero": "1", "texto": "Texto."}]})
    assert r.status_code in (200, 201), r.text


# --------------------------------------------------------------------------- the table


def test_the_table_names_only_rows_of_the_checklist_and_types_the_card_stores():
    linhas_do_checklist = {i["chave"]: i["parte"] for itens in catalogo().values() for i in itens}
    existem = {"cliente": {f.tipo_documento for f in FONTES_REGISTRO if f.dominio == "cliente"} | {pacto_antenupcial_service.TIPO} | set(financiamento_service.TIPOS_DA_PESSOA), "atendimento": set(financiamento_service.TIPOS_DOCUMENTO),
               "imovel": set(imovel_documentos.TIPOS_DOCUMENTO)}
    do_checklist = {t for t in TIPO_DO_CHECKLIST.values() if t}                       # what the checklist itself files in the boxes (2026-12-18)
    existem["cliente"] |= {t for t in do_checklist if caixa_do_tipo(t) == "pessoa"}
    existem["imovel"] |= {t for t in do_checklist if caixa_do_tipo(t) == "imovel"}
    for chave, (parte, fontes) in DO_CARD.items():
        assert linhas_do_checklist[chave] == parte, chave
        for onde, tipos in fontes:
            assert onde == "certidao" or set(tipos) <= existem[onde], (chave, onde, tipos)
