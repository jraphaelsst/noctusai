"""Everyone of a sale and their role (owner decisions 2026-12-16): spouses PER NEGOTIATION, companies as parties, procurador / anuente /
interveniente / representante legal; qualified in the sale track `documentos` (the owner's "qualificação").

AC-EV1 a sale recorded before this model (`parte_vinculada_ao_lead` facts) reads the same: its people are comprador / vendedor.
AC-EV2 a spouse is a FACT of the sale: the same person may be married to X in sale Z and to Y in sale W; swap / regime change / removal are
       corrections; taking a party off takes its spouse off.
AC-EV3 the spouse rules: only of a person on a side; one per person per sale; never the person itself, never someone of the other side, never
       the spouse of another party; a broker cannot link.
AC-EV4 a company is a party (comprador / vendedor) with its representante legal; a procurador of a party; an anuente / interveniente.
AC-EV5 the qualification (once the proposal is accepted): the estado civil is asked first, then a married party with no spouse here is a WARNING;
       a spouse recorded in another sale is only SUGGESTED.
AC-EV6 the spouse's identity is a row of the qualification stage, answered from the spouse's OWN box; a seller's spouse is certified too.
AC-EV7 the projection `processo_envolvidos` (Python twin of migration 434) says which sales a person / company is in, whatever the role.
All data is synthetic."""
from __future__ import annotations

from datetime import date
from urllib.parse import quote

from app.modules.card_hub.contrato_gerador.dados import Certidao
from app.modules.processos import envolvidos as env
from app.modules.processos.leads_das_partes import DocumentoSW, EmpresaSW, PessoaSW

from .conftest import CORRETOR_A, GILSON, ORG, OUTRA_ORG
from .test_documentos_do_card import CERTIDOES_DO_CHECKLIST, faltam, no_card, sem

ANA = "a1111111-1111-4111-8111-111111111111"
BRUNO = "b2222222-2222-4222-8222-222222222222"
CARLA = "c3333333-3333-4333-8333-333333333333"
DIEGO = "d4444444-4444-4444-8444-444444444444"
ELISA = "e5555555-5555-4555-8555-555555555555"
FIRMA = "f6666666-6666-4666-8666-666666666666"
CNPJ_VALIDO = "11222333000181"


def gente(mundo, *ids, org=ORG, over=None):
    """Synthetic SW people; everyone is `casado` unless `over={id: {"estado_civil": ...}}` says otherwise."""
    nomes = {ANA: "Ana Exemplo", BRUNO: "Bruno Exemplo", CARLA: "Carla Exemplo", DIEGO: "Diego Exemplo", ELISA: "Elisa Exemplo"}
    for cid in ids:
        x = dict((over or {}).get(cid, {}))
        arquivos, ec = x.pop("arquivos", ()), x.pop("estado_civil", "casado")
        mundo.leads_sw.adicionar(org, PessoaSW(cid, nomes.get(cid, "Pessoa Exemplo"), estado_civil=ec, **x), arquivos=arquivos)


def ligar(mundo, pid, lado, cid, user=GILSON):
    return mundo.comando(pid, "parte_vinculada_ao_lead", {"lado": lado, "cliente_id": cid}, user)


def conjuge(mundo, pid, de, cid, user=GILSON, **extra):
    return mundo.comando(pid, "conjuge_vinculado", {"conjuge_de": de, "cliente_id": cid, **extra}, user)


def participante(mundo, pid, corpo, user=GILSON, evento="participante_vinculado"):
    return mundo.comando(pid, evento, corpo, user)


def envolvidos(mundo, pid):
    r = mundo.get(f"/{pid}/partes/envolvidos")
    assert r.status_code == 200, r.text
    return r.json()["data"]


def fold(mundo, pid):
    return mundo.servico.carregar(ORG, pid).envolvidos


# --------------------------------------------------------------------------- AC-EV1 the old facts read the same


def test_ac_ev1_parte_vinculada_facts_fold_as_comprador_and_vendedor(mundo):
    gente(mundo, ANA, BRUNO, CARLA)
    pid = mundo.registrar()
    assert ligar(mundo, pid, "comprador", ANA).status_code == 200
    assert ligar(mundo, pid, "vendedor", BRUNO).status_code == 200
    mundo.ok(pid, "vinculo_da_parte_corrigido", {"lado": "vendedor", "cliente_id": BRUNO, "novo_cliente_id": CARLA})
    p = mundo.servico.carregar(ORG, pid)
    assert [(e["papel"], e["tipo"], e["id"], e["lado"]) for e in p.envolvidos] == [("comprador", "pessoa", ANA, "comprador"),
                                                                                    ("vendedor", "pessoa", CARLA, "vendedor")]
    assert {k: [v["cliente_id"] for v in vs] for k, vs in p.partes_leads.items()} == {"comprador": [ANA], "vendedor": [CARLA]}
    arvore = envolvidos(mundo, pid)
    assert [x["id"] for x in arvore["lados"]["comprador"]] == [ANA] and arvore["lados"]["vendedor"][0]["nome"] == "Carla Exemplo"


# --------------------------------------------------------------------------- AC-EV2 a spouse per negotiation


def test_ac_ev2_the_same_person_has_spouse_x_in_one_sale_and_spouse_y_in_another(mundo):
    gente(mundo, ANA, BRUNO, DIEGO)
    z, w = mundo.registrar(), mundo.registrar()
    ligar(mundo, z, "vendedor", ANA)
    ligar(mundo, w, "comprador", ANA)
    assert conjuge(mundo, z, ANA, BRUNO, regime_de_bens="comunhao_parcial", data_casamento="2010-05-20").status_code == 200
    assert conjuge(mundo, w, ANA, DIEGO, regime_de_bens="separacao_total").status_code == 200
    [cz] = [e for e in fold(mundo, z) if e["papel"] == "conjuge"]
    [cw] = [e for e in fold(mundo, w) if e["papel"] == "conjuge"]
    assert (cz["id"], cz["de_id"], cz["lado"], cz["regime_de_bens"], cz["data_casamento"]) == (BRUNO, ANA, "vendedor", "comunhao_parcial", "2010-05-20")
    assert (cw["id"], cw["lado"], cw["regime_de_bens"]) == (DIEGO, "comprador", "separacao_total")
    assert envolvidos(mundo, z)["lados"]["vendedor"][0]["conjuge"]["id"] == BRUNO
    # the event carries ids and enums only
    [e] = [e for e in mundo.servico.carregar(ORG, z).eventos if e.tipo == "conjuge_vinculado"]
    assert set(e.data) == {"conjuge_de", "cliente_id", "regime_de_bens", "data_casamento", "como"}


def test_ac_ev2_spouse_corrections_swap_change_regime_and_remove(mundo):
    gente(mundo, ANA, BRUNO, DIEGO)
    pid = mundo.registrar()
    ligar(mundo, pid, "vendedor", ANA)
    conjuge(mundo, pid, ANA, BRUNO)
    corr = lambda **c: mundo.comando(pid, "vinculo_do_conjuge_corrigido", {"conjuge_de": ANA, **c})  # noqa: E731
    assert corr(cliente_id=BRUNO, novo_cliente_id=BRUNO, regime_de_bens="comunhao_universal").status_code == 200
    assert env.conjuge_de(fold(mundo, pid), ANA)["regime_de_bens"] == "comunhao_universal"
    assert corr(cliente_id=BRUNO, novo_cliente_id=DIEGO).status_code == 200
    assert env.conjuge_de(fold(mundo, pid), ANA)["id"] == DIEGO
    r = corr(cliente_id=BRUNO, novo_cliente_id=None)
    assert r.status_code == 409 and r.json()["code"] == "conjuge_sem_vinculo"
    assert corr(cliente_id=DIEGO, novo_cliente_id=None).status_code == 200
    assert env.conjuge_de(fold(mundo, pid), ANA) is None


def test_ac_ev2_taking_a_party_off_takes_its_spouse_and_procurador_off(mundo):
    gente(mundo, ANA, BRUNO, CARLA, DIEGO)
    pid = mundo.registrar()
    ligar(mundo, pid, "vendedor", ANA)
    conjuge(mundo, pid, ANA, BRUNO)
    assert participante(mundo, pid, {"papel": "procurador", "tipo": "pessoa", "id": CARLA, "de_tipo": "pessoa", "de_id": ANA}).status_code == 200
    mundo.ok(pid, "vinculo_da_parte_corrigido", {"lado": "vendedor", "cliente_id": ANA, "novo_cliente_id": DIEGO})
    assert [(e["papel"], e["id"]) for e in fold(mundo, pid)] == [("vendedor", DIEGO)]


# --------------------------------------------------------------------------- AC-EV3 refusals


def test_ac_ev3_spouse_refusals_by_name(mundo):
    gente(mundo, ANA, BRUNO, CARLA, DIEGO)
    gente(mundo, ELISA, org=OUTRA_ORG)
    pid = mundo.registrar()
    ligar(mundo, pid, "vendedor", ANA)
    ligar(mundo, pid, "comprador", CARLA)
    casos = [
        ({"conjuge_de": BRUNO, "cliente_id": DIEGO}, 422, "conjuge_de_fora_da_venda"),
        ({"conjuge_de": ANA, "cliente_id": ANA}, 422, "conjuge_e_a_propria_pessoa"),
        ({"conjuge_de": ANA, "cliente_id": CARLA}, 409, "parte_ja_vinculada"),
        ({"conjuge_de": ANA, "cliente_id": ELISA}, 422, "lead_nao_encontrado"),
        ({"conjuge_de": ANA, "cliente_id": BRUNO, "regime_de_bens": "qualquer"}, 422, None),
        ({"conjuge_de": ANA, "cliente_id": BRUNO, "data_casamento": "20/05/2010"}, 422, None),
    ]
    for corpo, status, code in casos:
        r = mundo.comando(pid, "conjuge_vinculado", corpo)
        assert r.status_code == status, (corpo, r.text)
        if code:
            assert r.json()["code"] == code, corpo
    assert conjuge(mundo, pid, ANA, BRUNO).status_code == 200
    r = conjuge(mundo, pid, ANA, DIEGO)
    assert r.status_code == 409 and r.json()["code"] == "conjuge_ja_vinculado"
    r = conjuge(mundo, pid, CARLA, BRUNO)
    assert r.status_code == 409 and r.json()["code"] == "conjuge_de_outra_parte"
    # the spouse of a seller is never put on the buyer's side
    r = ligar(mundo, pid, "comprador", BRUNO)
    assert r.status_code == 409 and r.json()["code"] == "parte_ja_vinculada"


def test_ac_ev3_a_broker_cannot_link_a_spouse_or_a_participant(mundo):
    gente(mundo, ANA, BRUNO)
    pid = mundo.registrar()
    ligar(mundo, pid, "vendedor", ANA)
    r = conjuge(mundo, pid, ANA, BRUNO, user=CORRETOR_A)
    assert r.status_code == 403 and r.json()["code"] == "papel_insuficiente"
    r = participante(mundo, pid, {"papel": "anuente", "tipo": "pessoa", "id": BRUNO}, user=CORRETOR_A)
    assert r.status_code == 403
    assert mundo.get(f"/{pid}/partes/envolvidos", CORRETOR_A).status_code == 403


# --------------------------------------------------------------------------- AC-EV4 companies and the other roles


def test_ac_ev4_a_company_is_a_party_with_its_legal_representative(mundo):
    gente(mundo, ANA, BRUNO)
    mundo.leads_sw.adicionar_empresa(ORG, EmpresaSW(FIRMA, CNPJ_VALIDO, "Firma Exemplo Ltda", "Firma"))
    pid = mundo.registrar()
    assert participante(mundo, pid, {"papel": "vendedor", "tipo": "empresa", "id": FIRMA}).status_code == 200
    assert participante(mundo, pid, {"papel": "representante_legal", "tipo": "pessoa", "id": ANA, "de_tipo": "empresa",
                                     "de_id": FIRMA}).status_code == 200
    r = participante(mundo, pid, {"papel": "representante_legal", "tipo": "pessoa", "id": BRUNO, "de_tipo": "pessoa", "de_id": ANA})
    assert r.status_code == 422 and r.json()["code"] == "representante_so_de_empresa"
    r = participante(mundo, pid, {"papel": "vendedor", "tipo": "pessoa", "id": BRUNO})
    assert r.status_code == 422 and r.json()["code"] == "pessoa_na_parte_usa_parte_vinculada"
    r = participante(mundo, pid, {"papel": "comprador", "tipo": "empresa", "id": FIRMA})
    assert r.status_code == 409 and r.json()["code"] == "parte_ja_vinculada"
    arvore = envolvidos(mundo, pid)
    [firma] = arvore["lados"]["vendedor"]
    assert firma["tipo"] == "empresa" and firma["nome"] == "Firma Exemplo Ltda" and firma["cnpj"] == "11.222.333/••••-••"
    assert [x["id"] for x in firma["representantes"]] == [ANA] and firma["representantes"][0]["lado"] == "vendedor"
    assert CNPJ_VALIDO not in str(arvore)


def test_ac_ev4_procurador_anuente_and_interveniente(mundo):
    gente(mundo, ANA, BRUNO, CARLA, DIEGO)
    pid = mundo.registrar()
    ligar(mundo, pid, "comprador", ANA)
    assert participante(mundo, pid, {"papel": "procurador", "tipo": "pessoa", "id": BRUNO, "de_tipo": "pessoa", "de_id": ANA}).status_code == 200
    r = participante(mundo, pid, {"papel": "procurador", "tipo": "pessoa", "id": CARLA, "de_tipo": "pessoa", "de_id": DIEGO})
    assert r.status_code == 422 and r.json()["code"] == "principal_fora_da_venda"
    r = participante(mundo, pid, {"papel": "procurador", "tipo": "pessoa", "id": CARLA})
    assert r.status_code == 422 and r.json()["code"] == "participante_sem_principal"
    assert participante(mundo, pid, {"papel": "anuente", "tipo": "pessoa", "id": CARLA, "lado": "vendedor"}).status_code == 200
    assert participante(mundo, pid, {"papel": "interveniente", "tipo": "pessoa", "id": DIEGO}).status_code == 200
    r = participante(mundo, pid, {"papel": "anuente", "tipo": "pessoa", "id": CARLA, "lado": "vendedor"})
    assert r.status_code == 409 and r.json()["code"] == "participante_ja_vinculado"
    arvore = envolvidos(mundo, pid)
    assert arvore["lados"]["comprador"][0]["procuradores"][0]["id"] == BRUNO
    assert [(x["papel"], x["id"], x["lado"]) for x in arvore["outros"]] == [("anuente", CARLA, "vendedor"), ("interveniente", DIEGO, None)]
    assert participante(mundo, pid, {"papel": "anuente", "tipo": "pessoa", "id": CARLA, "lado": "vendedor", "novo_id": None},
                        evento="vinculo_do_participante_corrigido").status_code == 200
    assert [x["id"] for x in envolvidos(mundo, pid)["outros"]] == [DIEGO]


def test_ac_ev4_company_search_and_creation_by_a_valid_cnpj(mundo):
    mundo.leads_sw.adicionar_empresa(ORG, EmpresaSW(FIRMA, CNPJ_VALIDO, "Firma Exemplo Ltda"))
    mundo.leads_sw.adicionar_empresa(OUTRA_ORG, EmpresaSW("99999999-9999-4999-8999-999999999999", "11444777000161", "Firma Exemplo Alheia"))
    pid = mundo.registrar()
    r = mundo.get(f"/{pid}/partes/empresas/busca?q={quote('firma exemplo')}")
    assert r.status_code == 200 and [c["empresa_id"] for c in r.json()["data"]["candidatos"]] == [FIRMA]
    r = mundo.post(f"/{pid}/partes/empresas/cadastro", {"cnpj": "11.222.333/0001-82", "razao_social": "Outra Firma"})
    assert r.status_code == 422 and r.json()["code"] == "cnpj_invalido"
    r = mundo.post(f"/{pid}/partes/empresas/cadastro", {"cnpj": "11.222.333/0001-81", "razao_social": "Qualquer Nome"})
    assert r.status_code == 201 and r.json()["data"]["empresa_id"] == FIRMA          # never a second copy of a company
    r = mundo.post(f"/{pid}/partes/empresas/cadastro", {"cnpj": "11.444.777/0001-61", "razao_social": "Nova Firma"})
    assert r.status_code == 201 and r.json()["data"]["empresa_id"] != "99999999-9999-4999-8999-999999999999"


# --------------------------------------------------------------------------- AC-EV5 qualification warnings and suggestions


def test_ac_ev5_qualification_asks_the_estado_civil_first_then_the_spouse_only_after_acceptance(mundo):
    gente(mundo, ANA, BRUNO, CARLA, over={BRUNO: {"estado_civil": None}, CARLA: {"estado_civil": "solteiro"}})
    pid = mundo.registrar()
    for lado, cid in (("vendedor", ANA), ("vendedor", BRUNO), ("comprador", CARLA)):
        ligar(mundo, pid, lado, cid)
    q = envolvidos(mundo, pid)["qualificacao"]
    assert q == {"aberta": False, "trilha": "documentos", "pendencias": []}          # before the accept nobody asks for a spouse
    mundo.aceitar(pid)
    q = envolvidos(mundo, pid)["qualificacao"]
    assert q["aberta"] and [(x["cliente_id"], x["codigo"]) for x in q["pendencias"]] == [(ANA, "conjuge_faltando"), (BRUNO, "estado_civil_desconhecido")]
    gente(mundo, DIEGO)
    conjuge(mundo, pid, ANA, DIEGO)
    assert [x["codigo"] for x in envolvidos(mundo, pid)["qualificacao"]["pendencias"]] == ["estado_civil_desconhecido"]


def test_ac_ev5_a_spouse_of_another_sale_is_suggested_never_copied(mundo):
    gente(mundo, ANA, BRUNO)
    z, w = mundo.registrar(), mundo.registrar()
    ligar(mundo, z, "vendedor", ANA)
    conjuge(mundo, z, ANA, BRUNO, regime_de_bens="comunhao_parcial")
    ligar(mundo, w, "comprador", ANA)
    d = envolvidos(mundo, w)
    assert [(s["cliente_id"], s["conjuge"]["cliente_id"], s["processo_id"], s["regime_de_bens"]) for s in d["sugestoes_de_conjuge"]] == [
        (ANA, BRUNO, z, "comunhao_parcial")]
    assert env.conjuge_de(fold(mundo, w), ANA) is None                             # nothing linked by itself
    conjuge(mundo, w, ANA, BRUNO)
    assert envolvidos(mundo, w)["sugestoes_de_conjuge"] == []


# --------------------------------------------------------------------------- AC-EV6 the spouse's rows


def test_ac_ev6_the_spouse_identity_row_exists_only_with_a_spouse_and_reads_the_spouses_own_box(mundo):
    from app.modules.processos.documentos_etapas import checklist

    pid = sem(mundo, "identidade_vendedor")
    no_card(mundo)
    gente(mundo, ANA, BRUNO, over={BRUNO: {"arquivos": [DocumentoSW("cliente", "doc-rg-bruno", BRUNO, "rg")]}})
    mundo.leads_sw.arquivos[(ORG, ANA)] = [DocumentoSW("cliente", "doc-rg-ana", ANA, "rg")]

    def chaves():
        return {i["chave"] for e in checklist(mundo.servico.carregar(ORG, pid), hoje=mundo.servico.hoje()) if e["etapa"] == "documentos" for i in e["itens"]}

    ligar(mundo, pid, "vendedor", ANA)
    assert chaves() == set()
    conjuge(mundo, pid, ANA, BRUNO)
    assert chaves() == {"identidade_conjuge_vendedor"}
    r = mundo.get(f"/{pid}/documentos-dos-leads")
    linhas = {x["chave"]: x for x in r.json()["data"]["linhas"]}
    assert linhas["identidade_conjuge_vendedor"]["completo"] and linhas["identidade_conjuge_vendedor"]["documento_ids"] == ["doc-rg-bruno"]
    assert linhas["identidade_vendedor"]["documento_ids"] == ["doc-rg-ana"]          # the party's row is answered by the party only


def test_ac_ev6_a_sellers_spouse_is_certified_like_the_seller(mundo):
    certidao = next(c for c in CERTIDOES_DO_CHECKLIST if c != "certidao_certidao_unica_sp")
    tipo = certidao.removeprefix("certidao_")
    pid = sem(mundo, certidao)
    no_card(mundo)
    gente(mundo, ANA, BRUNO)
    mundo.leads_sw.arquivos[(ORG, ANA)] = [DocumentoSW("certidao", "res-ana", ANA, tipo)]
    mundo.leads_sw.certidoes_de[(ORG, ANA)] = [_certidao(tipo, "res-ana")]
    ligar(mundo, pid, "vendedor", ANA)
    assert certidao not in faltam(mundo, pid)
    conjuge(mundo, pid, ANA, BRUNO)
    assert faltam(mundo, pid)[certidao]["falta_de"] == ["Bruno Exemplo"]


def _certidao(tipo, rid):
    return Certidao(tipo=tipo, resultado="negativa", numero=None, emitida_em=date(2026, 12, 1), validade_ate=None, consulta_tipo_documento="cpf",
                    resultado_id=rid)


# --------------------------------------------------------------------------- AC-EV7 the projection


def test_ac_ev7_the_projection_lists_the_sales_of_a_person_by_any_role(mundo):
    gente(mundo, ANA, BRUNO, CARLA)
    z, w = mundo.registrar(), mundo.registrar()
    ligar(mundo, z, "vendedor", ANA)
    conjuge(mundo, z, ANA, BRUNO)
    ligar(mundo, w, "comprador", CARLA)
    participante(mundo, w, {"papel": "procurador", "tipo": "pessoa", "id": BRUNO, "de_tipo": "pessoa", "de_id": CARLA})
    assert mundo.repo.processos_do_envolvido(ORG, "pessoa", BRUNO) == sorted([z, w])
    assert mundo.repo.processos_do_envolvido(ORG, "pessoa", ANA) == [z]
    mundo.ok(z, "vinculo_da_parte_corrigido", {"lado": "vendedor", "cliente_id": ANA, "novo_cliente_id": None})
    assert mundo.repo.processos_do_envolvido(ORG, "pessoa", BRUNO) == [w]            # the spouse went with the party
    assert mundo.repo.processos_do_envolvido(OUTRA_ORG, "pessoa", CARLA) == []


def test_ac_ev7_the_projection_agrees_with_the_fold_event_by_event(mundo):
    gente(mundo, ANA, BRUNO, CARLA, DIEGO)
    mundo.leads_sw.adicionar_empresa(ORG, EmpresaSW(FIRMA, CNPJ_VALIDO, "Firma Exemplo Ltda"))
    pid = mundo.registrar()
    passos = [
        ("parte_vinculada_ao_lead", {"lado": "vendedor", "cliente_id": ANA}),
        ("conjuge_vinculado", {"conjuge_de": ANA, "cliente_id": BRUNO}),
        ("participante_vinculado", {"papel": "comprador", "tipo": "empresa", "id": FIRMA}),
        ("participante_vinculado", {"papel": "representante_legal", "tipo": "pessoa", "id": CARLA, "de_tipo": "empresa", "de_id": FIRMA}),
        ("vinculo_do_conjuge_corrigido", {"conjuge_de": ANA, "cliente_id": BRUNO, "novo_cliente_id": DIEGO}),
        ("vinculo_do_participante_corrigido", {"papel": "comprador", "tipo": "empresa", "id": FIRMA, "novo_id": None}),
    ]
    for evento, corpo in passos:
        mundo.ok(pid, evento, corpo)
        tabela = [r for r in mundo.es.tables["processo_envolvidos"].values() if r["processo_id"] == pid]
        assert sorted((r["papel"], r["tipo"], r["envolvido_id"], r["de_id"], r["lado"]) for r in tabela) == sorted(
            (e["papel"], e["tipo"], e["id"], e["de_id"], e["lado"]) for e in fold(mundo, pid)), evento
