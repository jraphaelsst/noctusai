"""Notices ride an outbox: the request path only enqueues `pendente`; the consumer sends, retries, and records the outcome."""
from __future__ import annotations

import asyncio

from app.modules.processos.avisos import FakeStaffLineSender, MAX_TENTATIVAS

from .conftest import CORRETOR_A, GILSON, ORG


def drenar(mundo):
    return asyncio.run(mundo.avisos.drenar())


def test_request_path_never_sends_it_only_enqueues(mundo):
    mundo.registrar(CORRETOR_A)
    assert mundo.sender.enviados == []
    pend = [e for e in mundo.repo.envios if e["status"] == "pendente"]
    assert pend and all(e["chave"] == "proposta_registrada" and e["destinatario_user_id"] == GILSON for e in pend)
    assert all("telefone" not in e and "texto" not in e for e in mundo.repo.envios)          # no phone / text is ever stored


def test_consumer_sends_once_marks_enviado_and_a_second_pass_does_nothing(mundo):
    mundo.registrar(CORRETOR_A)
    assert drenar(mundo) == {"enviado": 1}
    assert len(mundo.sender.enviados) == 1
    org, telefone, texto = mundo.sender.enviados[0]
    assert org == ORG and telefone == "+5511999990001" and "AP001" in texto and "Maria" not in texto      # PII-free template
    assert drenar(mundo) == {} and len(mundo.sender.enviados) == 1


def test_retried_command_does_not_double_queue(mundo):
    from app.modules.processos.domain import AvisoPedido

    pid = mundo.registrar(CORRETOR_A)
    ev = mundo.repo.envios[0]["event_id"]
    assert mundo.avisos.preparar(ORG, pid, ev, [AvisoPedido("proposta_registrada", (GILSON,), "AP001")], ator_id=CORRETOR_A) == 0
    assert len(mundo.repo.envios) == 1


def test_failure_is_retried_then_falhou_and_logged(mundo, caplog):
    mundo.sender.falha = "waha_fora"
    mundo.registrar(CORRETOR_A)
    for i in range(MAX_TENTATIVAS):
        drenar(mundo)
        assert mundo.repo.envios[0]["status"] == ("pendente" if i < MAX_TENTATIVAS - 1 else "falhou")
    assert mundo.repo.envios[0]["tentativas"] == MAX_TENTATIVAS
    assert drenar(mundo) == {}                                                                 # a falhou row is not picked up again
    assert any("not delivered" in r.message for r in caplog.records)


def test_muted_after_enqueue_is_honoured_at_send_time_and_no_phone_is_recorded(mundo):
    mundo.registrar(CORRETOR_A)
    mundo.chamar("PUT", "/avisos/preferencias", GILSON, {"silenciados": ["proposta_registrada"]})
    assert drenar(mundo) == {"silenciado": 1} and mundo.sender.enviados == []


def test_dry_run_sender_records_simulado(mundo):
    from app.modules.processos.avisos import AvisoService, DryRunStaffLineSender

    mundo.avisos.sender = DryRunStaffLineSender()
    mundo.registrar(CORRETOR_A)
    # born FINAL: a dry-run notice is never `pendente`, so a later switch to the real sender cannot send it; the drain finds nothing
    assert mundo.repo.envios[0]["status"] == "simulado" and drenar(mundo) == {}
    assert isinstance(mundo.sender, FakeStaffLineSender) and AvisoService
