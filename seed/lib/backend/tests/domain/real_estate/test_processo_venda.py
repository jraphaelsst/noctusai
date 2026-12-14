"""The processo_venda pack: structure (every machine exhaustive, reachable, event names valid + unambiguous), the §7
vocabulary, the guards the spec calls out, and the derived rules."""
from __future__ import annotations

import re
import uuid
from datetime import date

import pytest

from noctusai_lib.domain.event_store import FakeEventStore, NewEvent
from noctusai_lib.domain.event_store.config import EVENT_TYPE_PATTERN
from noctusai_lib.domain.real_estate import processo_venda as pv
from noctusai_lib.domain.state_machine import Code, assert_machine_exhaustive

ALL = (pv.PROCESSO, *(t.machine for t in pv.TRILHAS))

# SPEC §7, written out independently of the pack (the contract the pack must honour).
SPEC_7_EVENTS = {
    "proposta_registrada", "proposta_avaliada", "proposta_devolvida_ao_corretor", "contraproposta_registrada",
    "proposta_aceita", "proposta_recusada", "documentos_solicitados", "certidao_positiva_analisada",
    "minuta_enviada_para_aprovacao", "minuta_aprovada", "minuta_devolvida", "minuta_enviada_as_partes",
    "apontamento_registrado", "apontamento_decidido", "ccv_assinado", "sinal_pago", "credito_aprovado",
    "laudo_emitido", "contrato_banco_aprovado", "escritura_assinada", "itbi_pago", "registro_concluido",
    "vendedor_pago", "chaves_entregues", "nota_fiscal_emitida", "processo_encerrado", "processo_cancelado",
    "subetapa_corrigida", "campos_da_trilha_atualizados", "proxima_acao_definida", "comentario_adicionado",
    "documento_anexado", "documento_vinculado", "contraproposta_do_vendedor_registrada",
    "contraproposta_do_comprador_registrada", "proposta_expirada", "proposta_renovada", "acesso_concedido", "acesso_revogado", "contrato_versao_gerada", "imported_initial_state",
}


@pytest.mark.parametrize("m", ALL, ids=lambda m: m.name)
def test_every_machine_is_exhaustive_and_fully_reachable(m):
    assert_machine_exhaustive(m, initial=[None])


def test_process_creation_edges_are_named_and_the_machine_is_one_process():
    assert pv.PROCESSO.apply(None, "proposta_registrada") == "recebida"
    assert pv.PROCESSO.apply(None, "imported_initial_state") == "em_andamento"
    assert pv.PROCESSO.terminal_states == {"recusada", "desistida", "preterida", "encerrado", "cancelado"}


def test_the_whole_spec_7_vocabulary_is_declared():
    assert SPEC_7_EVENTS <= pv.todos_os_eventos()


def test_every_event_name_is_a_valid_event_store_type_and_appendable():
    es, sid = FakeEventStore(), str(uuid.uuid4())
    rx = re.compile(EVENT_TYPE_PATTERN)
    for name in sorted(pv.todos_os_eventos()):
        assert rx.match(name), name
        out = es.append(str(uuid.UUID(int=1)), pv.PROCESSO_VENDA_STREAM_TYPE, sid, [NewEvent(name, {})])
        assert out.ok, (name, out)


def test_an_event_name_means_one_thing_across_the_tracks():
    """A policy subscribes by event name: two tracks never share one (except the opening edge), unless they are
    mutually exclusive by modality (the two T4 variants share the ITBI events)."""
    seen: dict[str, pv.TrilhaDef] = {}
    for t in pv.TRILHAS:
        for ev in t.machine.events:
            if ev == pv.ABERTURA_DAS_TRILHAS:
                continue
            if ev in seen:
                other = seen[ev]
                assert (ev in pv.ITBI_EVENTOS and other.modalidades and t.modalidades
                        and not (other.modalidades & t.modalidades)), f"{ev!r} declared by {other.chave!r} and {t.chave!r}"
            seen[ev] = t
    assert not (set(pv.PROCESSO.events) & set(seen)), set(pv.PROCESSO.events) & set(seen)


def test_every_track_opens_on_the_acceptance_event():
    for t in pv.TRILHAS:
        assert t.machine.legal_events(None) == (pv.ABERTURA_DAS_TRILHAS,)
        assert t.estado_inicial in t.machine.states


def test_fields_have_no_free_text_type_and_text_is_a_reference():
    assert "texto" not in pv.CAMPO_TIPOS and "string" not in pv.CAMPO_TIPOS
    with pytest.raises(ValueError):
        pv.CampoDef("obs", "texto")
    with pytest.raises(ValueError):
        pv.CampoDef("banco", "enum")
    for t in pv.TRILHAS:
        names = [c.nome for c in t.campos]
        assert len(names) == len(set(names)), t.chave


def test_modalidade_picks_financing_or_deed_never_both():
    for mod in pv.MODALIDADES:
        keys = [t.chave for t in pv.trilhas_para(mod)]
        assert keys.count("documentos") == keys.count("contrato") == keys.count("sinal") == keys.count("encerramento") == 1
        # rev10: the registry is OUR track only in a financed sale (in cash the notary clerk arranges it)
        assert keys.count("registro") == (1 if mod in pv.MODALIDADES_FINANCIAMENTO else 0), (mod, keys)
        assert ("financiamento" in keys) != ("escritura" in keys), (mod, keys)
    assert "financiamento" in [t.chave for t in pv.trilhas_para("financiado")]
    assert "escritura" in [t.chave for t in pv.trilhas_para("a_vista")]
    with pytest.raises(ValueError):
        pv.trilhas_para("troca")


def test_registro_demands_ccv_and_bank_contract_or_deed():
    m = pv.trilha("registro").machine
    a = "registro_a_protocolar"
    d = m.decide(a, "registro_protocolado", facts={"registro_pela_one"})
    assert d.code is Code.GUARD_FAILED and d.failed_guard == "ccv_assinado"
    d = m.decide(a, "registro_protocolado", facts={"registro_pela_one", "ccv_assinado"})
    assert d.code is Code.GUARD_FAILED and d.failed_guard == "contrato_banco_ou_escritura_assinado"
    d = m.decide(a, "registro_protocolado", facts={"registro_pela_one", "ccv_assinado", "contrato_banco_ou_escritura_assinado"})
    assert d.code is Code.GUARD_FAILED and d.failed_guard == "itbi_pago"  # D27: no protocol without the ITBI paid
    ok = m.decide(a, "registro_protocolado", facts={"registro_pela_one", "ccv_assinado", "contrato_banco_ou_escritura_assinado", "itbi_pago"})
    assert ok.allowed


def test_payment_and_keys_are_guarded_not_ordered_by_the_list():
    m = pv.trilha("encerramento").machine
    assert m.decide("pagamento_aguardando_liberacao", "vendedor_pago", facts={"sem_devolucao_ao_banco"}).failed_guard == "registro_concluido_ou_nao_financiado"
    assert m.decide("vendedor_pago", "chaves_agendadas").failed_guard == "pagamento_ou_escritura_assinada"


def test_only_a_minuta_approver_approves_and_proposal_review_needs_its_grant():
    t2 = pv.trilha("contrato").machine
    assert t2.decide("aguardando_aprovacao", "minuta_aprovada").code is Code.MISSING_GRANT
    assert t2.decide("aguardando_aprovacao", "minuta_aprovada", grants={pv.GRANT_APROVAR_MINUTA}).allowed
    assert pv.PROCESSO.decide("em_avaliacao", "proposta_avaliada").code is Code.MISSING_GRANT
    assert pv.PROCESSO.decide("em_avaliacao", "proposta_avaliada", grants={pv.GRANT_AVALIAR_PROPOSTA}).allowed


def test_cancel_from_any_open_state_needs_a_reason_and_close_needs_every_track_done():
    for s in ("recebida", "em_avaliacao", "devolvida_ao_corretor", "em_negociacao", "contraproposta", "em_andamento"):
        assert pv.PROCESSO.decide(s, "processo_cancelado").failed_guard == "tem_motivo"
        assert pv.PROCESSO.decide(s, "processo_cancelado", facts={"tem_motivo"}).to_state == "cancelado"
    assert pv.PROCESSO.decide("encerrado", "processo_cancelado", facts={"tem_motivo"}).allowed is False
    assert pv.PROCESSO.decide("em_andamento", "processo_encerrado").failed_guard == "todas_as_trilhas_concluidas"


def test_happy_path_of_the_contract_track_walks_to_signed():
    m = pv.trilha("contrato").machine
    s = m.apply(None, "proposta_aceita")
    assert s == "certidoes_a_emitir"   # rev10: a new sale starts on the certidoes, THEN the contract is assembled
    for ev in ("certidoes_do_contrato_emitidas", "certidao_positiva_do_contrato_encontrada", "certidao_positiva_do_contrato_analisada",
               "certidoes_do_contrato_aprovadas", "minuta_enviada_para_aprovacao", "minuta_devolvida", "minuta_enviada_para_aprovacao",
               "minuta_aprovada", "minuta_enviada_as_partes", "minuta_devolvida", "minuta_enviada_para_aprovacao", "minuta_aprovada",
               "minuta_enviada_as_partes", "partes_de_acordo", "ccv_enviado_para_assinatura", "ccv_assinado",
               "certificado_de_assinatura_enviado"):
        s = m.apply(s, ev)
    assert s == "certificado_enviado" and s in m.terminal_states


def test_etapa_principal_is_the_first_unfinished_track_in_order():
    est = {"sinal": "aguardando_pagamento", "documentos": "solicitados", "contrato": "em_revisao_pelas_partes",
           "financiamento": "credito_aprovado", "registro": "registro_a_protocolar", "encerramento": "pagamento_aguardando_liberacao"}
    assert [t.chave for t in sorted(pv.TRILHAS, key=lambda t: (t.ordem, t.chave))] == [
        "sinal", "documentos", "contrato", "escritura", "financiamento", "registro", "encerramento"]  # D31
    assert pv.etapa_principal(est) == "sinal"
    est["sinal"] = "pago"
    assert pv.etapa_principal(est) == "documentos"
    est["documentos"] = "aprovado_pelo_juridico"
    assert pv.etapa_principal(est) == "contrato"
    assert pv.etapa_principal({"documentos": "documentos_conferidos", "contrato": "certificado_enviado", "sinal": "pago",
                               "escritura": "compradores_avisados_da_escritura", "registro": "compradores_avisados_do_registro",
                               "encerramento": "encerramento_concluido"}) is None
    assert pv.etapa_principal({}) is None


def test_etapa_principal_tie_goes_to_the_nearest_due_date():
    twin = pv.TrilhaDef("escritura", "Escritura", 4, pv.trilha("escritura").machine, ())  # same ordem as financiamento
    declared = (pv.trilha("financiamento"), twin)
    est = {"financiamento": "simulacao", "escritura": "data_agendada"}
    assert pv.etapa_principal(est, {"financiamento": date(2026, 12, 30), "escritura": date(2026, 12, 10)},
                              trilhas=declared) == "escritura"
    assert pv.etapa_principal(est, {"financiamento": date(2026, 12, 1), "escritura": None}, trilhas=declared) == "financiamento"


def test_manual_correction_is_permissive_inside_the_track_but_needs_a_reason():
    assert pv.correcao_valida("contrato", "assinado", True)
    assert not pv.correcao_valida("contrato", "assinado", False)
    assert not pv.correcao_valida("contrato", "itbi_pago", True)  # another track's sub-stage
    assert pv.estado_importado_valido("registro", "registro_em_exigencia")
    assert not pv.estado_importado_valido("registro", "inventado")
    with pytest.raises(KeyError):
        pv.trilha("nao_existe")


# ---------------------------------------------------------------- ITBI inside T4 (D27), registry entry date

@pytest.mark.parametrize("chave,antes,depois", [("financiamento", "contrato_banco_assinado", "assinado"),
                                                  ("escritura", "minuta_com_escrevente", "data_agendada")])
def test_itbi_is_a_substage_of_t4_with_overdue_and_late_payment(chave, antes, depois):
    m = pv.trilha(chave).machine
    s = m.apply(m.apply(antes, "itbi_guia_emitida"), "itbi_pagamento_aguardado")
    assert m.apply(s, "itbi_pago") == "itbi_pago" == m.apply(m.apply(s, "itbi_vencido"), "itbi_pago")
    assert m.apply("itbi_pago", "financiamento_concluido" if chave == "financiamento" else "escritura_agendada") == depois
    assert not m.can_transition(antes, "escritura_agendada" if chave == "escritura" else "assinatura_banco_agendada")


def test_itbi_is_not_in_the_closing_track_any_more():
    f = pv.trilha("registro")
    assert not any(st.startswith("itbi") for st in f.machine.states)
    assert not any(c.nome.startswith("itbi") for c in f.campos)
    assert {"data_entrada_cartorio", "protocolo"} <= {c.nome for c in f.campos}
    for chave in ("financiamento", "escritura"):
        assert {"itbi_valor", "itbi_prazo_legal", "itbi_guia", "itbi_comprovante"} <= {c.nome for c in pv.trilha(chave).campos}


def test_itbi_legal_term_is_pack_data_per_municipality_never_a_guess():
    assert pv.prazo_legal_itbi("cidade_a", "2026-12-01", {"cidade_a": 30}) == "2026-12-31"
    with pytest.raises(KeyError):
        pv.prazo_legal_itbi("cidade_b", "2026-12-01", {})
    with pytest.raises(KeyError):
        pv.prazo_legal_itbi("cidade_a", "2026-12-01")  # the shipped table is empty: the agency declares its own


# ---------------------------------------------------------------- D28-D33: order, sinal due date, installments, versions

def test_closing_is_split_into_registro_and_encerramento_tracks():
    assert {t.chave for t in pv.TRILHAS} >= {"registro", "encerramento"} and "fechamento" not in {t.chave for t in pv.TRILHAS}
    assert "compradores_avisados_do_registro" in pv.trilha("registro").estados_finais
    assert pv.trilha("encerramento").estado_inicial == "pagamento_aguardando_liberacao"
    nomes = {c.nome for c in pv.trilha("registro").campos}
    assert "data_entrada_cartorio" in nomes and not any(n.startswith("nota_fiscal") for n in nomes)


def test_sinal_has_a_due_date_kind_and_banks_are_the_declared_list():
    c = {c.nome: c for c in pv.trilha("sinal").campos}
    assert c["vencimento"].opcoes == ("na_assinatura", "ate_24h", "ate_48h", "data")
    assert set(pv._BANCOS) == {"itau", "bradesco", "santander", "caixa", "banco_do_brasil", "c6", "inter", "outro"}


def test_entradas_none_after_the_financing_signing_and_composition_adds_up():
    ok = [{"valor": 5000000, "marco": "na_assinatura"},
          {"valor": 3000000, "marco": "na_assinatura_do_contrato_de_financiamento"},
          {"valor": 1000000, "marco": "data", "data": "2026-12-10"}]
    assert pv.validar_entradas(ok, assinatura_financiamento="2026-12-20") == []
    late = [*ok[:2], {"valor": 1000000, "marco": "data", "data": "2026-12-21"}]
    assert any("after the financing" in p for p in pv.validar_entradas(late, assinatura_financiamento="2026-12-20"))
    assert any("proposed value" in p for p in pv.validar_entradas(ok, valor_proposto=100, sinal=1))
    assert pv.validar_entradas(ok, valor_proposto=20000000, sinal=1000000, saldo_financiado=10000000) == []
    for bad in ({"valor": 12.5, "marco": "na_assinatura"}, {"valor": 1, "marco": "depois"}, {"valor": 1, "marco": "data"},
                {"valor": 1, "marco": "na_assinatura", "data": "2026-12-01"}):
        assert pv.validar_entradas([bad])


def test_entradas_new_marcos_and_dias_corridos():
    assert pv.MARCOS_DA_ENTRADA == (
        "na_assinatura", "na_entrega_das_certidoes_dos_vendedores", "na_apresentacao_do_boleto", "na_assinatura_da_escritura",
        "na_assinatura_do_contrato_de_financiamento", "dias_corridos", "data")
    # boleto + deed exist only in a cash sale; the bank contract only in a financed one
    for m in ("na_apresentacao_do_boleto", "na_assinatura_da_escritura"):
        e = [{"valor": 1, "marco": m}]
        assert pv.validar_entradas(e, financiado=False) == []
        assert pv.validar_entradas(e, financiado=True)
        assert pv.validar_entradas(e) == []        # kind of sale unknown: not judged
    assert pv.validar_entradas([{"valor": 1, "marco": "na_assinatura_do_contrato_de_financiamento"}], financiado=False)
    assert pv.validar_entradas([{"valor": 1, "marco": "na_assinatura"}], financiado=True) == []
    # dias_corridos: dias >= 1 AND apos an applicable event marco; only it carries dias/apos
    ok = {"valor": 1, "marco": "dias_corridos", "dias": 30, "apos": "na_assinatura"}
    assert pv.validar_entradas([ok], financiado=True) == []
    assert pv.validar_entradas([{**ok, "apos": "na_apresentacao_do_boleto"}], financiado=False) == []
    assert pv.validar_entradas([{**ok, "apos": "na_apresentacao_do_boleto"}], financiado=True)       # boleto does not exist
    for bad in ({**ok, "dias": 0}, {**ok, "dias": -3}, {**ok, "dias": 1.5}, {**ok, "dias": True}, {**ok, "dias": None},
                {**ok, "apos": None}, {**ok, "apos": "data"}, {**ok, "apos": "dias_corridos"}, {**ok, "apos": "x"},
                {**ok, "data": "2026-12-01"}, {"valor": 1, "marco": "na_assinatura", "dias": 3},
                {"valor": 1, "marco": "na_assinatura", "apos": "na_assinatura"}):
        assert pv.validar_entradas([bad]), bad
    # counted from the financing signing: it necessarily falls after it -> always refused
    fin = {**ok, "apos": "na_assinatura_do_contrato_de_financiamento"}
    assert any("after the financing" in p for p in pv.validar_entradas([fin], financiado=True))
    assert any("after the financing" in p for p in pv.validar_entradas([fin]))


def test_contract_versions_carry_number_and_a_timestamp_with_hour():
    c = {c.nome: c for c in pv.trilha("contrato").campos}
    assert pv.validar_campo(c["versao_vigente"], 4)
    assert pv.validar_campo(c["versao_gerada_em"], "2026-12-05T14:32:10-03:00")
    for bad in ("2026-12-05", "2026-12-05T14:32:10", "ontem", 1):
        assert not pv.validar_campo(c["versao_gerada_em"], bad)


def test_rev6_the_owner_decides_straight_from_recebida_and_em_avaliacao():
    """Live defect 2: no proposal could be accepted because the pack had no edge out of `recebida` / `em_avaliacao`."""
    for src in ("recebida", "em_avaliacao"):
        assert pv.PROCESSO.decide(src, "proposta_aceita").to_state == "em_andamento"
        assert pv.PROCESSO.decide(src, "proposta_recusada").to_state == "recusada"
        for ev in ("contraproposta_do_vendedor_registrada", "contraproposta_do_comprador_registrada"):
            assert pv.PROCESSO.decide(src, ev).to_state == "contraproposta"


def test_rev6_bank_spelling_is_the_catalog_one_and_bb_is_only_an_alias():
    assert "banco_do_brasil" in pv.BANCOS and "bb" not in pv.BANCOS
    assert pv.BANCO_ALIAS == {"bb": "banco_do_brasil"}
    campo = next(c for c in pv.trilha("financiamento").campos if c.nome == "banco")
    assert campo.opcoes == pv.BANCOS


# ---------------------------------------------------------------- rev10: stages and documents, old streams still fold

def test_rev10_financing_opens_with_the_credit_approved_and_a_refusal_is_a_correction():
    m = pv.trilha("financiamento").machine
    assert pv.trilha("financiamento").estado_inicial == "credito_aprovado"
    assert m.apply("credito_aprovado", "credito_reprovado") == "credito_reprovado"
    assert m.apply("credito_reprovado", "documentos_do_comprador_pedidos") == "documentacao_do_comprador"   # the old first steps stay reachable


def test_rev10_the_bank_contract_is_signed_before_the_itbi():
    m = pv.trilha("financiamento").machine
    s = "contrato_banco_aprovado"
    for ev in ("assinatura_banco_agendada", "contrato_banco_assinado", "itbi_guia_emitida", "itbi_pagamento_aguardado", "itbi_pago", "financiamento_concluido"):
        s = m.apply(s, ev)
    assert s == "assinado" and s in m.terminal_states
    assert not m.can_transition("contrato_banco_aprovado", "itbi_guia_emitida")   # no guide before the signature
    # a bank that does the ITBI and the registry itself (Itau digital): the signature closes the financing without the ITBI
    d = m.decide("contrato_banco_assinado", "itbi_e_registro_com_o_banco")
    assert d.failed_guard == "registro_pelo_banco"
    assert m.decide("contrato_banco_assinado", "itbi_e_registro_com_o_banco", facts={"registro_pelo_banco"}).to_state == "assinado"


def test_rev10_old_streams_still_fold_through_their_old_edges():
    """A sale opened before rev10 carries `para` states of the old order; every one of them is still a declared state with a way out."""
    fin = pv.trilha("financiamento").machine
    for velho in ("documentacao_do_comprador", "simulacao", "analise_de_credito", "itbi_guia_emitida", "itbi_pago"):
        assert velho in fin.states and fin.legal_events(velho)
    assert fin.apply("itbi_pago", "assinatura_banco_agendada") == "assinatura_banco_agendada"    # the old ITBI-before-signature order
    assert fin.apply("assinatura_banco_agendada", "contrato_banco_assinado") == "contrato_banco_assinado"
    con = pv.trilha("contrato").machine
    assert con.apply("em_redacao", "minuta_enviada_para_aprovacao") == "aguardando_aprovacao"
    assert con.apply("em_revisao_pelas_partes", "ccv_enviado_para_assinatura") == "aguardando_assinatura"     # old: no "De acordo" step


def test_rev10_registry_in_a_financed_sale_ends_with_the_buyers_told_and_cash_has_none():
    r = pv.trilha("registro").machine
    s = "registro_concluido"
    for ev in ("registro_retirado_do_cartorio", "compradores_avisados_do_registro"):
        s = r.apply(s, ev)
    assert s in r.terminal_states
    assert r.apply("registro_a_protocolar", "registro_feito_pelo_banco") == "registro_com_o_banco"
    assert r.decide("registro_a_protocolar", "registro_feito_pelo_banco").failed_guard == "registro_pelo_banco"
    assert "registro" not in [t.chave for t in pv.trilhas_para("a_vista")]


def test_rev10_cash_deed_comes_back_and_the_buyers_are_told():
    e = pv.trilha("escritura").machine
    s = e.apply("escritura_assinada", "escritura_devolvida_pelo_cartorio")
    assert e.apply(s, "compradores_avisados_da_escritura") in e.terminal_states


def test_rev10_return_to_the_bank_then_the_bank_pays_then_keys_then_many_invoices():
    m = pv.trilha("encerramento").machine
    assert m.decide("pagamento_aguardando_liberacao", "contrato_devolvido_ao_banco", facts={"devolve_ao_banco"}).failed_guard == "registro_retirado_ou_dispensado"
    s = m.apply("pagamento_aguardando_liberacao", "contrato_devolvido_ao_banco")
    for ev in ("vendedor_pago", "chaves_agendadas", "chaves_entregues", "nota_fiscal_solicitada", "nota_fiscal_emitida",
               "nota_fiscal_solicitada", "nota_fiscal_emitida", "notas_fiscais_concluidas"):
        s = m.apply(s, ev)
    assert s == "encerramento_concluido" and s in m.terminal_states
    assert "chaves_prazo_dias" in {c.nome for c in pv.trilha("encerramento").campos}      # typed, never a default


def test_rev10_certidoes_moved_to_the_contract_and_the_old_documents_path_is_hidden_by_applicability():
    docs = pv.trilha("documentos").machine
    assert docs.apply("completos", "documentos_conferidos") == "documentos_conferidos" and "documentos_conferidos" in docs.terminal_states
    assert docs.decide("completos", "certidoes_emitidas").failed_guard == "fluxo_antigo_de_certidoes"
    assert {"fluxo_antigo_de_certidoes", "fluxo_novo_de_certidoes", "registro_pela_one"} <= pv.GUARDAS_DE_APLICABILIDADE


def test_rev10_registry_via_and_digital_banks_are_pack_data():
    assert pv.REGISTRO_VIAS == ("fisico", "digital") and pv.BANCOS_COM_REGISTRO_DIGITAL == {"caixa", "itau"}
    assert "registro_via" in {c.nome for c in pv.trilha("financiamento").campos}


def test_manual_card_move_is_a_declared_event_and_never_a_machine_edge():
    assert pv.ETAPA_MOVIDA_EVENT == "etapa_movida_manualmente"
    assert pv.ETAPA_MOVIDA_EVENT in pv.todos_os_eventos()
    assert not any(e.event == pv.ETAPA_MOVIDA_EVENT for m in ALL for e in m.edges)     # it moves the card, never a track


def test_manual_card_move_direction_follows_the_boards_columns_not_the_work_order():
    assert [t.chave for t in pv.TRILHAS] == ["documentos", "contrato", "sinal", "financiamento", "escritura", "registro", "encerramento"]
    assert pv.sentido_da_etapa("documentos", "contrato") == "frente"
    assert pv.sentido_da_etapa("contrato", "documentos") == "tras"
    assert pv.sentido_da_etapa("sinal", "sinal") == "mesma"
    assert pv.sentido_da_etapa("contrato", "sinal") == "frente"       # `ordem` puts the down payment first; the board puts it after the contract
    with pytest.raises(KeyError):
        pv.sentido_da_etapa("documentos", "concluida")


# ---- the property's ad (owner 2026-12-12, phase 1: a notice to do it by hand)

def test_aceitar_pede_para_tirar_do_anuncio():
    assert pv.anuncio_apos(None, False, segurava=False, segura=True) == ("retirar", False)


def test_negociacao_que_cai_depois_de_tirado_pede_para_reativar():
    assert pv.anuncio_apos(None, True, segurava=True, segura=False) == ("reativar", True)


def test_negociacao_que_cai_antes_de_tirar_nao_pede_nada():
    """The take-down was never done: the ad never left, so there is nothing to put back (and the take-down is no longer due)."""
    assert pv.anuncio_apos("retirar", False, segurava=True, segura=False) == (None, False)


def test_reabrir_com_reativacao_pendente_so_cancela_a_pendencia():
    """The ad is still off (nobody put it back): reopening the sale needs no new take-down."""
    assert pv.anuncio_apos("reativar", True, segurava=False, segura=True) == (None, True)


def test_reabrir_depois_de_reativado_pede_para_tirar_de_novo():
    assert pv.anuncio_apos(None, False, segurava=False, segura=True) == ("retirar", False)


def test_sem_mudanca_de_posse_nada_muda():
    for pendente, fora in ((None, False), ("retirar", False), ("reativar", True), (None, True)):
        assert pv.anuncio_apos(pendente, fora, segurava=True, segura=True) == (pendente, fora)
        assert pv.anuncio_apos(pendente, fora, segurava=False, segura=False) == (pendente, fora)


def test_feito_fecha_a_pendencia_e_registra_onde_o_anuncio_esta():
    assert pv.anuncio_feito("retirar") == (pv.ANUNCIO_RETIRADO, True)
    assert pv.anuncio_feito("reativar") == (pv.ANUNCIO_REATIVADO, False)
    assert set(pv.EVENTOS_DO_ANUNCIO) <= pv.todos_os_eventos()
    with pytest.raises(ValueError):
        pv.anuncio_feito(None)
