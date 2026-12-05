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
    assert pv.PROCESSO.terminal_states == {"recusada", "preterida", "encerrado", "cancelado"}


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
        assert keys.count("documentos") == keys.count("contrato") == keys.count("sinal") == keys.count("fechamento") == 1
        assert ("financiamento" in keys) != ("escritura" in keys), (mod, keys)
    assert "financiamento" in [t.chave for t in pv.trilhas_para("financiado")]
    assert "escritura" in [t.chave for t in pv.trilhas_para("a_vista")]
    with pytest.raises(ValueError):
        pv.trilhas_para("troca")


def test_registro_demands_ccv_and_bank_contract_or_deed():
    m = pv.trilha("fechamento").machine
    a = "registro_a_protocolar"
    d = m.decide(a, "registro_protocolado")
    assert d.code is Code.GUARD_FAILED and d.failed_guard == "ccv_assinado"
    d = m.decide(a, "registro_protocolado", facts={"ccv_assinado"})
    assert d.code is Code.GUARD_FAILED and d.failed_guard == "contrato_banco_ou_escritura_assinado"
    d = m.decide(a, "registro_protocolado", facts={"ccv_assinado", "contrato_banco_ou_escritura_assinado"})
    assert d.code is Code.GUARD_FAILED and d.failed_guard == "itbi_pago"  # D27: no protocol without the ITBI paid
    ok = m.decide(a, "registro_protocolado", facts={"ccv_assinado", "contrato_banco_ou_escritura_assinado", "itbi_pago"})
    assert ok.allowed


def test_payment_and_keys_are_guarded_not_ordered_by_the_list():
    m = pv.trilha("fechamento").machine
    assert m.decide("pagamento_aguardando_liberacao", "vendedor_pago").failed_guard == "registro_concluido_ou_nao_financiado"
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
    for ev in ("minuta_enviada_para_aprovacao", "minuta_devolvida", "minuta_enviada_para_aprovacao", "minuta_aprovada",
               "minuta_enviada_as_partes", "ccv_enviado_para_assinatura", "ccv_assinado"):
        s = m.apply(s, ev)
    assert s == "assinado" and s in m.terminal_states


def test_etapa_principal_is_the_first_unfinished_track_in_order():
    est = {"documentos": "aprovado_pelo_juridico", "contrato": "em_revisao_pelas_partes", "sinal": "aguardando_pagamento",
           "financiamento": "simulacao", "fechamento": "registro_a_protocolar"}
    assert pv.etapa_principal(est) == "contrato"
    est["contrato"] = "assinado"
    assert pv.etapa_principal(est) == "sinal"
    assert pv.etapa_principal({"documentos": "aprovado_pelo_juridico", "contrato": "assinado", "sinal": "pago",
                               "escritura": "escritura_assinada", "fechamento": "nota_fiscal_emitida"}) is None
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
    assert pv.estado_importado_valido("fechamento", "registro_em_exigencia")
    assert not pv.estado_importado_valido("fechamento", "inventado")
    with pytest.raises(KeyError):
        pv.trilha("nao_existe")


# ---------------------------------------------------------------- ITBI inside T4 (D27), registry entry date

@pytest.mark.parametrize("chave,antes,depois", [("financiamento", "contrato_banco_aprovado", "assinatura_banco_agendada"),
                                                  ("escritura", "minuta_com_escrevente", "data_agendada")])
def test_itbi_is_a_substage_of_t4_with_overdue_and_late_payment(chave, antes, depois):
    m = pv.trilha(chave).machine
    s = m.apply(m.apply(antes, "itbi_guia_emitida"), "itbi_pagamento_aguardado")
    assert m.apply(s, "itbi_pago") == "itbi_pago" == m.apply(m.apply(s, "itbi_vencido"), "itbi_pago")
    assert m.apply("itbi_pago", "assinatura_banco_agendada" if chave == "financiamento" else "escritura_agendada") == depois
    assert not m.can_transition(antes, "assinatura_banco_agendada" if chave == "financiamento" else "escritura_agendada")


def test_itbi_is_not_in_the_closing_track_any_more():
    f = pv.trilha("fechamento")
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
