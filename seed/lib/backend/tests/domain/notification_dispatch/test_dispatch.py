"""Scheduler + dispatcher contract, on the Fake AND the Real ledger (see conftest). Nothing is ever sent for real."""
from __future__ import annotations

import asyncio
from datetime import time, timedelta

import pytest

from noctusai_lib.domain.notification_dispatch import (
    Actor,
    DelegatingComposer,
    EnvioFalhou,
    Mensagem,
    NotificationError,
    Principal,
    Ref,
    TemplateComposer,
    TipoNotificacao,
    Template,
    fim_do_silencio,
)
from noctusai_lib.domain.notification_dispatch.store import T_EVENTS, T_NOTIFICACOES

from .conftest import DONO, MEMBRO, ORG_A, ORG_B

EV = Ref("agenda_evento", "ev-1")
CTX = {"titulo": "Visita no Ed. Aurora", "hora": "14:00"}


def _prefs(h, org=ORG_A, user=DONO, **kw):
    row = {"principal_kind": "user", "principal_id": user, "canais": ["whatsapp", "email"], "whatsapp_e164": "+5511999998888",
           "email": "dono@example.com", **kw}
    return h.store.ledger.salvar_preferencias(org, row)


def _agendar(h, org=ORG_A, user=DONO, quando=None, canais=None, **kw):
    return h.scheduler.agendar(org, Principal.user(user), quando or h.clock.now - timedelta(minutes=1), "agenda.lembrete", EV,
                               canais, contexto=CTX, **kw)


def _run(h):
    return asyncio.run(h.dispatcher.processar())


def _events(h, org=ORG_A, nid=None):
    rows = h.store.tables.select(T_EVENTS, org)
    return [r for r in rows if nid is None or r.get("notificacao_id") == nid]


def _row(h, nid, org=ORG_A):
    return h.store.tables.get(T_NOTIFICACOES, org, nid)


# -- scheduling ---------------------------------------------------------------------------------------------------

def test_scheduling_is_idempotent_and_records_one_agendada_event(h):
    a = _agendar(h)
    b = _agendar(h)
    assert a["id"] == b["id"]
    evs = _events(h, nid=a["id"])
    assert [e["evento"] for e in evs] == ["agendada"]
    assert evs[0]["remetente"] == "notificacoes-test"


def test_unknown_tipo_channel_or_external_principal_is_refused(h):
    with pytest.raises(NotificationError) as e1:
        h.scheduler.agendar(ORG_A, Principal.user(DONO), h.clock.now, "nao.existe", EV)
    assert e1.value.code == "tipo_desconhecido"
    with pytest.raises(NotificationError) as e2:
        h.scheduler.agendar(ORG_A, Principal.user(DONO), h.clock.now, "demanda.atribuida", EV, ["email"])
    assert e2.value.code == "canal_nao_permitido"
    with pytest.raises(NotificationError) as e3:
        h.scheduler.agendar(ORG_A, Principal("agent", "julia"), h.clock.now, "agenda.lembrete", EV)
    assert e3.value.code == "destinatario_nao_interno"
    with pytest.raises(ValueError):
        h.scheduler.agendar(ORG_A, Principal.user(DONO), h.clock.now.replace(tzinfo=None), "agenda.lembrete", EV)


def test_cancel_and_reschedule_by_ref(h):
    n = _agendar(h, quando=h.clock.now + timedelta(hours=2))
    novo = h.clock.now + timedelta(hours=3)
    [r] = h.scheduler.reagendar(ORG_A, novo, ref=EV, tipo="agenda.lembrete")
    assert r["agendada_para"] == novo.isoformat()
    [c] = h.scheduler.cancelar(ORG_A, ref=EV, motivo="evento_cancelado", actor=Actor("user", DONO))
    assert c["status"] == "cancelada"
    assert [e["evento"] for e in _events(h, nid=n["id"])] == ["agendada", "reagendada", "cancelada"]
    with pytest.raises(NotificationError) as exc:
        h.scheduler.cancelar(ORG_A, notificacao_id=n["id"])
    assert exc.value.code == "estado_invalido"
    assert h.scheduler.cancelar(ORG_A, ref=EV) == []  # nothing pending any more


# -- dispatch -----------------------------------------------------------------------------------------------------

def test_owner_gets_both_channels_rendered_paced_and_recorded(h):
    _prefs(h)
    n = _agendar(h)
    rel = _run(h)
    assert rel.resultados == {"enviada": 1}
    [(org, addr, msg)] = h.whatsapp.enviados
    assert (org, addr) == (ORG_A, "+5511999998888")
    assert msg.texto == "Lembrete: Visita no Ed. Aurora às 14:00." and msg.composto_por == "template"
    [(_, eaddr, emsg)] = h.email.enviados
    assert eaddr == "dono@example.com" and emsg.assunto == "Lembrete: Visita no Ed. Aurora" and emsg.html
    assert h.paced == [f"notificacoes:{ORG_A}:whatsapp", f"notificacoes:{ORG_A}:email"]
    row = _row(h, n["id"])
    assert row["status"] == "enviada" and sorted(row["canais_entregues"]) == ["email", "whatsapp"]
    evs = _events(h, nid=n["id"])
    assert [e["evento"] for e in evs] == ["agendada", "em_envio", "enviada", "enviada"]
    assert {e["canal"] for e in evs if e["evento"] == "enviada"} == {"whatsapp", "email"}
    assert all(e["remetente"] == "notificacoes-test" for e in evs if e["evento"] == "enviada")
    assert h.gate.sends[-1]["status"] == "sent" and h.gate.sends[-1]["kind"] == "agenda_lembrete"
    assert _run(h).reivindicadas == 0  # nothing re-sent


def test_future_notifications_are_not_claimed_and_proxima_is_reported(h):
    _prefs(h)
    quando = h.clock.now + timedelta(minutes=30)
    _agendar(h, quando=quando)
    rel = _run(h)
    assert rel.reivindicadas == 0 and rel.proxima is not None
    assert not h.whatsapp.enviados


def test_default_mode_is_owner_only_a_member_is_suppressed(h):
    _prefs(h, user=MEMBRO)
    n = _agendar(h, user=MEMBRO)
    assert _run(h).resultados == {"suprimida:destinatario": 1}
    assert _row(h, n["id"])["status"] == "suprimida"
    assert not h.whatsapp.enviados and not h.email.enviados
    h.store.ledger.salvar_config(ORG_A, {"modo": "equipe"})
    n2 = h.scheduler.agendar(ORG_A, Principal.user(MEMBRO), h.clock.now, "agenda.lembrete", Ref("agenda_evento", "ev-2"),
                             contexto=CTX)
    assert _run(h).resultados == {"enviada": 1}
    assert _row(h, n2["id"])["status"] == "enviada"


def test_a_non_member_is_never_a_recipient_even_in_team_mode(h):
    h.store.ledger.salvar_config(ORG_A, {"modo": "equipe"})
    _prefs(h, user="33333333-3333-4333-8333-333333333333")
    _agendar(h, user="33333333-3333-4333-8333-333333333333")
    assert _run(h).resultados == {"suprimida:destinatario": 1}
    assert not h.whatsapp.enviados


def test_org_kill_switch_and_core_switch_and_default_off_tipos_suppress(h):
    _prefs(h)
    h.store.ledger.salvar_config(ORG_A, {"modo": "desligado"})
    _agendar(h)
    assert _run(h).resultados == {"suprimida:org_desligada": 1}
    h.store.ledger.salvar_config(ORG_A, {"modo": "somente_dono"})
    h.gate.disabled.add("agenda_lembrete")
    h.scheduler.agendar(ORG_A, Principal.user(DONO), h.clock.now, "agenda.lembrete", Ref("agenda_evento", "ev-3"), contexto=CTX)
    assert _run(h).resultados == {"suprimida:desligado_no_core": 1}
    assert h.gate.sends[-1]["status"] == "suppressed"
    h.scheduler.agendar(ORG_A, Principal.user(DONO), h.clock.now, "demanda.atribuida", Ref("demanda", "d1"),
                        contexto={"titulo": "x"})
    assert _run(h).resultados == {"suprimida:tipo_desligado_na_org": 1}
    h.store.ledger.salvar_config(ORG_A, {"modo": "somente_dono", "tipos": {"demanda.atribuida": True}})
    h.scheduler.agendar(ORG_A, Principal.user(DONO), h.clock.now, "demanda.atribuida", Ref("demanda", "d2"),
                        contexto={"titulo": "x"})
    assert _run(h).resultados == {"enviada": 1}
    assert not h.email.enviados  # demanda.atribuida is WhatsApp-only


def test_no_preferences_is_a_named_failure_never_a_guessed_address(h):
    n = _agendar(h)
    assert _run(h).resultados == {"falhou:sem_destino": 1}
    assert _row(h, n["id"])["ultimo_erro"] == "sem_destino"
    assert h.gate.sends[-1]["status"] == "no_recipient"


def test_recipient_opt_outs_and_channel_choice(h):
    _prefs(h, canais=["email"])
    _agendar(h)
    _run(h)
    assert not h.whatsapp.enviados and len(h.email.enviados) == 1
    _prefs(h, tipos_desligados=["agenda.lembrete"])
    h.scheduler.agendar(ORG_A, Principal.user(DONO), h.clock.now, "agenda.lembrete", Ref("agenda_evento", "ev-9"), contexto=CTX)
    assert _run(h).resultados == {"suprimida:tipo_desligado_pelo_destinatario": 1}


def test_quiet_hours_defer_to_the_window_end_without_spending_an_attempt(h):
    h.clock.now = h.clock.now.replace(hour=2)  # 23:00 in São Paulo
    _prefs(h, silencio_inicio="22:00", silencio_fim="07:00")
    n = _agendar(h)
    assert _run(h).resultados == {"adiada:silencio": 1}
    row = _row(h, n["id"])
    assert row["status"] == "agendada" and row["tentativas"] == 0
    assert row["agendada_para"].startswith("2026-12-01T10:00:00")  # 07:00 local
    assert not h.whatsapp.enviados


def test_a_transient_failure_retries_only_the_failed_channel_with_backoff(h):
    _prefs(h)
    h.whatsapp.falhas["+5511999998888"] = "waha:Timeout"
    n = _agendar(h)
    assert _run(h).resultados == {"reagendada:retry": 1}
    row = _row(h, n["id"])
    assert row["status"] == "agendada" and row["canais"] == ["whatsapp"] and row["canais_entregues"] == ["email"]
    assert row["agendada_para"] == (h.clock.now + timedelta(seconds=60)).isoformat()
    del h.whatsapp.falhas["+5511999998888"]
    h.clock.now += timedelta(seconds=61)
    assert _run(h).resultados == {"enviada": 1}
    assert len(h.email.enviados) == 1 and len(h.whatsapp.enviados) == 1  # email never re-sent
    assert sorted(_row(h, n["id"])["canais_entregues"]) == ["email", "whatsapp"]


def test_attempts_are_bounded_and_end_partial(h):
    _prefs(h)
    h.whatsapp.falhas["+5511999998888"] = "waha:Timeout"
    n = _agendar(h)
    for _ in range(h.cfg.max_tentativas):
        _run(h)
        h.clock.now += timedelta(hours=2)
    row = _row(h, n["id"])
    assert row["status"] == "parcial" and row["tentativas"] == h.cfg.max_tentativas
    assert h.gate.sends[-1]["status"] == "partial"


def test_a_permanent_failure_is_not_retried(h):
    _prefs(h, canais=["whatsapp"])
    h.whatsapp.falhas["+5511999998888"] = "numero_invalido"
    h.whatsapp.permanentes.add("+5511999998888")
    n = _agendar(h, canais=["whatsapp"])
    assert _run(h).resultados == {"falhou": 1}
    assert _row(h, n["id"])["status"] == "falhou"


def test_a_missing_template_field_fails_named_and_sends_nothing(h):
    _prefs(h, canais=["whatsapp"])
    n = h.scheduler.agendar(ORG_A, Principal.user(DONO), h.clock.now, "agenda.lembrete", EV, ["whatsapp"],
                            contexto={"titulo": "x"})
    _run(h)
    assert not h.whatsapp.enviados
    assert _row(h, n["id"])["ultimo_erro"] == "composicao:campo_ausente:hora"


def test_an_expired_lease_is_reclaimed_and_a_stale_worker_cannot_overwrite(h):
    _prefs(h)
    n = _agendar(h)
    claim = h.store.ledger.reivindicar("dead-worker", 10, 60)
    assert [r["id"] for r in claim["itens"]] == [n["id"]]
    assert h.store.ledger.reivindicar("w1", 10, 60)["itens"] == []  # leased
    h.clock.now += timedelta(seconds=61)
    assert _run(h).resultados == {"enviada": 1}
    from noctusai_lib.domain.notification_dispatch import LeaseLost, InvalidState

    with pytest.raises((LeaseLost, InvalidState)):
        h.store.ledger.transicionar(ORG_A, n["id"], de=["enviando"], para="falhou", patch={"worker_id": "dead-worker"},
                                    eventos=[{"evento": "falhou"}])


def test_orgs_are_isolated(h):
    _prefs(h)
    n = _agendar(h)
    with pytest.raises(NotificationError) as exc:
        h.scheduler.cancelar(ORG_B, notificacao_id=n["id"])
    assert exc.value.code == "notificacao_nao_encontrada"


def test_preferences_and_config_changes_are_logged_without_pii(h):
    out = _prefs(h)
    assert out["changed"]
    assert not _prefs(h)["changed"]  # same values -> no event
    _prefs(h, email="outro@example.com")
    evs = [e for e in _events(h) if e["evento"] == "preferencias_alteradas"]
    assert len(evs) == 2 and evs[-1]["detalhe"]["campos"] == ["email"]
    assert "outro@example.com" not in repr(evs) and "+5511999998888" not in repr(evs)
    h.store.ledger.salvar_config(ORG_A, {"modo": "equipe"})
    [cfg_ev] = [e for e in _events(h) if e["evento"] == "config_alterada"]
    assert cfg_ev["detalhe"]["modo_de"] == "somente_dono" and cfg_ev["detalhe"]["modo_para"] == "equipe"


def test_marcar_lida_only_after_delivery(h):
    _prefs(h)
    n = _agendar(h)
    with pytest.raises(NotificationError):
        h.scheduler.marcar_lida(ORG_A, n["id"], actor=Actor("user", DONO))
    _run(h)
    h.scheduler.marcar_lida(ORG_A, n["id"], actor=Actor("user", DONO))
    assert _events(h, nid=n["id"])[-1]["evento"] == "lida"


# -- composition seam ---------------------------------------------------------------------------------------------

class _Agent:
    def __init__(self, out=None, boom=False):
        self.out, self.boom, self.pedidos = out, boom, []

    async def compor(self, pedido):
        self.pedidos.append(pedido)
        if self.boom:
            raise RuntimeError("model down")
        return self.out


def test_the_agent_composes_and_is_recorded_as_the_author(h):
    agent = _Agent(Mensagem("Oi! Às 14:00 você tem a visita no Ed. Aurora.", assunto="Visita hoje"))
    h.dispatcher.composer = DelegatingComposer(agent, agent_key="notificacoes-test")
    _prefs(h, canais=["whatsapp"])
    n = _agendar(h, canais=["whatsapp"])
    _run(h)
    assert h.whatsapp.enviados[0][2].texto.startswith("Oi!")
    assert agent.pedidos[0].remetente_agent_key == "notificacoes-test" and agent.pedidos[0].contexto == CTX
    [ev] = [e for e in _events(h, nid=n["id"]) if e["evento"] == "enviada"]
    assert ev["detalhe"]["composto_por"] == "agente:notificacoes-test"


def test_a_failing_or_empty_agent_falls_back_to_the_template(h):
    for agent in (_Agent(boom=True), _Agent(Mensagem("  "))):
        composer = DelegatingComposer(agent, agent_key="notificacoes-test", fallback=TemplateComposer())
        from noctusai_lib.domain.notification_dispatch import PedidoComposicao
        from .conftest import LEMBRETE

        msg = asyncio.run(composer.compor(PedidoComposicao(ORG_A, LEMBRETE, "whatsapp", CTX, Principal.user(DONO), "x")))
        assert msg.composto_por == "template" and msg.texto == "Lembrete: Visita no Ed. Aurora às 14:00."


# -- types / policy -----------------------------------------------------------------------------------------------

def test_catalog_types_refuse_incomplete_definitions():
    with pytest.raises(ValueError):
        TipoNotificacao(tipo="a.b", titulo="t", descricao="d", gatilho="g", canais_permitidos=("whatsapp", "email"),
                        templates={"whatsapp": Template("x")})  # no email template
    with pytest.raises(ValueError):
        TipoNotificacao(tipo="a.b", titulo="t", descricao="d", gatilho="g", canais_permitidos=("email",),
                        templates={"email": Template("x")})  # email without assunto
    with pytest.raises(ValueError):
        Template("{a.b}")  # attribute access refused


def test_quiet_window_math():
    from datetime import datetime, timezone

    utc = timezone.utc
    noite = datetime(2026, 12, 1, 2, 0, tzinfo=utc)  # 23:00 SP
    assert fim_do_silencio(noite, time(22), time(7), "America/Sao_Paulo") == datetime(2026, 12, 1, 10, 0, tzinfo=utc)
    madrugada = datetime(2026, 12, 1, 8, 0, tzinfo=utc)  # 05:00 SP
    assert fim_do_silencio(madrugada, time(22), time(7), "America/Sao_Paulo") == datetime(2026, 12, 1, 10, 0, tzinfo=utc)
    meio_dia = datetime(2026, 12, 1, 15, 0, tzinfo=utc)
    assert fim_do_silencio(meio_dia, time(22), time(7), "America/Sao_Paulo") is None
    assert fim_do_silencio(meio_dia, None, time(7), "America/Sao_Paulo") is None
    assert fim_do_silencio(meio_dia, time(12), time(13), "America/Sao_Paulo") == datetime(2026, 12, 1, 16, 0, tzinfo=utc)


# -- channels (Real adapters over DI seams; nothing leaves the process) ------------------------------------------

def test_waha_channel_uses_the_orgs_line_and_names_failures():
    from noctusai_lib.domain.notification_dispatch import WahaWhatsAppChannel

    sent = []

    class Client:
        async def send_text_to_phone(self, phone, text):
            sent.append((phone, text))

    class SemLinha(Exception):
        motivo = "sem_linha"

    lines = {ORG_A: Client()}

    def resolve(org):
        if org not in lines:
            raise SemLinha()
        return lines[org]

    ch = WahaWhatsAppChannel(resolve)
    asyncio.run(ch.enviar(ORG_A, "+5511999998888", Mensagem("oi")))
    assert sent == [("+5511999998888", "oi")]
    with pytest.raises(EnvioFalhou) as e1:
        asyncio.run(ch.enviar(ORG_B, "+5511999998888", Mensagem("oi")))
    assert e1.value.motivo == "linha_indisponivel:sem_linha" and not e1.value.permanente
    with pytest.raises(EnvioFalhou) as e2:
        asyncio.run(ch.enviar(ORG_A, "11 9999", Mensagem("oi")))
    assert e2.value.permanente


def test_email_channel_dry_run_is_permanent_and_sent_is_ok():
    from noctusai_lib.domain.notification_dispatch import DigestEmailChannel

    calls = []

    async def send(**kw):
        calls.append(kw)
        return {"sent": kw["to"] == "ok@example.com", "dry_run": kw["to"] == "dry@example.com"}

    ch = DigestEmailChannel(send)
    asyncio.run(ch.enviar(ORG_A, "ok@example.com", Mensagem("t", assunto="A")))
    with pytest.raises(EnvioFalhou) as e1:
        asyncio.run(ch.enviar(ORG_A, "dry@example.com", Mensagem("t", assunto="A")))
    assert e1.value.motivo == "email_nao_configurado" and e1.value.permanente
    with pytest.raises(EnvioFalhou) as e2:
        asyncio.run(ch.enviar(ORG_A, "bad@example.com", Mensagem("t", assunto="A")))
    assert not e2.value.permanente
    assert calls[0]["assunto"] == "A"
