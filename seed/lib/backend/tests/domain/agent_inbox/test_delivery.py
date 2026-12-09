"""`AgentSendDelivery`: the outbox handler that resolves a send at delivery and returns codes only, and the refusal reasons behind it.

One contract over the Fake, the Real adapter and the generated SQL (the `env` fixture is parametrized).
"""
from __future__ import annotations

import asyncio
import json
from datetime import timedelta

from noctusai_lib.domain.agent_inbox import (
    AgentSendDelivery, FakeSendSink, ProviderNotSent, ProviderRefused, ProviderUncertain, SendDecision,
)
from noctusai_lib.domain.outbox.types import Mensagem

from .conftest import AGENT, ORG_A, U1, Env

SECRET = "Maria Souza"


def sent_run(env: Env, *, mode: str = "auto") -> str:
    env.enable(send_mode=mode)
    env.receive("e1", payload={"x": SECRET})
    env.decider._queue.append(SendDecision("send", "told", draft={"text": f"hello {SECRET}"}))
    run = env.svc.claim(ORG_A, "w1", agent_key=AGENT)
    env.svc._sink = FakeSendSink(fail_times=1)  # keep it out of the outbox: this file drives the handler itself
    env.svc.finish(run, SendDecision("send", "told", draft={"text": f"hello {SECRET}"}))
    return run.run_id


def msg(run_id: str) -> Mensagem:
    return Mensagem(id="m1", org_id=ORG_A, destino="wa", operacao="send", payload={"agent_key": AGENT, "run_id": run_id, "hop": 0},
                    idem_key=f"ain:{run_id}", motivo="agent run", autor="agent_inbox", status="pendente")


class Provider:
    def __init__(self, raises: BaseException | None = None) -> None:
        self.calls: list[tuple] = []
        self.raises = raises

    def __call__(self, send, idem_key):
        self.calls.append((send.draft, send.subject_key, idem_key))
        if self.raises:
            raise self.raises


def deliver(env: Env, run_id: str, provider: Provider):
    return asyncio.run(AgentSendDelivery(env.svc, provider, destino="wa", operacao="send").entregar(msg(run_id)))


def test_a_released_send_is_delivered_with_the_idempotency_key_and_only_a_code_is_returned(env):
    run_id = sent_run(env)
    p = Provider()
    out = deliver(env, run_id, p)
    assert out.resultado == "entregue" and dict(out.resposta) == {"ok": True} and out.erro is None
    assert p.calls == [({"text": f"hello {SECRET}"}, "customer-1", f"ain:{run_id}")]  # the provider got the key to dedupe on
    assert [l["event"] for l in env.svc._s.tables.select("events", ORG_A)].count("send_resolved") == 1
    deliver(env, run_id, p)  # resolving is not claiming: a second delivery also resolves, so the provider MUST dedupe on the key
    assert len(p.calls) == 2 and p.calls[0][2] == p.calls[1][2]


def test_what_the_handler_returns_never_holds_the_drafts_words_even_when_the_provider_fails(env):
    run_id = sent_run(env)
    for exc in (RuntimeError(f"cannot send to {SECRET}"), ProviderRefused("blocked"), ProviderUncertain("timeout"), ValueError(SECRET)):
        out = deliver(env, run_id, Provider(exc))
        assert SECRET not in json.dumps([out.resultado, out.erro, dict(out.resposta or {})])
    assert deliver(env, run_id, Provider(ProviderRefused("blocked"))).resultado == "definitivo"
    assert deliver(env, run_id, Provider(ProviderUncertain("timeout"))).resultado == "incerto"
    crashed = deliver(env, run_id, Provider(RuntimeError(f"to {SECRET}")))
    assert crashed.resultado == "incerto" and crashed.erro == "provider_runtimeerror"  # may have gone out: never retried blindly


def test_an_erased_send_is_a_definitive_refusal_and_the_provider_is_never_called(env):
    run_id = sent_run(env)
    env.svc.erase_subject(ORG_A, "customer-1", actor=U1, request_ref="req-1")
    p = Provider()
    out = deliver(env, run_id, p)
    assert (out.resultado, out.erro) == ("definitivo", "erased") and p.calls == []


def test_an_expired_send_is_definitive(env):
    run_id = sent_run(env)
    env.svc._s.ledger.send_expire(ORG_A, env.svc._row(run_id=run_id, reason="send_too_old"))
    p = Provider()
    out = deliver(env, run_id, p)
    assert (out.resultado, out.erro) == ("definitivo", "expired") and p.calls == []


def test_a_send_older_than_the_age_limit_is_refused_in_every_mode(make_env):
    for mode in ("auto", "approval"):
        env = make_env(send_max_age_s=3600)
        run_id = sent_run(env, mode="auto")
        if mode == "approval":
            env.svc.set_switch(ORG_A, AGENT, True, actor=U1, reason="t", send_mode="approval")
        env.clock.advance(7200)
        p = Provider()
        out = deliver(env, run_id, p)
        assert (out.resultado, out.erro) == ("definitivo", "too_old") and p.calls == [], mode


def test_what_may_change_is_transient_and_never_reported_delivered(env):
    run_id = sent_run(env)
    p = Provider()
    env.svc.set_switch(ORG_A, AGENT, False, actor=U1, reason="off")
    assert (deliver(env, run_id, p).resultado, deliver(env, run_id, p).erro) == ("transitorio", "switch_off")
    env.svc.set_switch(ORG_A, AGENT, True, actor=U1, reason="on", send_mode="quiet")
    assert deliver(env, run_id, p).erro == "mode_quiet"
    env.svc.set_switch(ORG_A, AGENT, True, actor=U1, reason="on", send_mode="approval")
    out = deliver(env, run_id, p)
    assert (out.resultado, out.erro) == ("transitorio", "approval_missing") and p.calls == []


def test_a_message_without_a_reference_and_an_unknown_run_are_refused_without_a_false_delivery(env):
    p = Provider()
    handler = AgentSendDelivery(env.svc, p, destino="wa", operacao="send")
    bare = Mensagem(id="m", org_id=ORG_A, destino="wa", operacao="send", payload={}, idem_key="k", motivo="m", autor="a", status="pendente")
    assert asyncio.run(handler.entregar(bare)).resultado == "definitivo"
    assert asyncio.run(handler.entregar(msg("00000000-0000-0000-0000-000000000000"))).resultado == "definitivo"  # a reference to no run
    assert handler.suporta("send") and not handler.suporta("other") and p.calls == []


def test_only_an_explicit_not_sent_is_retried(env):
    run_id = sent_run(env)
    assert deliver(env, run_id, Provider(ProviderNotSent("connection_refused"))).resultado == "transitorio"
    for exc in (TimeoutError("t"), OSError("x"), ValueError("v")):
        assert deliver(env, run_id, Provider(exc)).resultado == "incerto"


def test_a_code_never_keeps_digits_or_words_a_provider_put_in_its_message(env):
    run_id = sent_run(env)
    for text in ("no account for +55 11 99999-0000", "user maria@example.test", "12345", ""):
        out = deliver(env, run_id, Provider(ProviderRefused(text)))
        assert out.erro in ("provider_refused", "provider_error") and not any(c.isdigit() for c in out.erro)
    assert ProviderRefused("blocked").code == "blocked"


def test_the_organ_and_a_sync_provider_run_off_the_event_loop(env):
    import threading
    run_id = sent_run(env)
    seen: list[int] = []

    class Slow(Provider):
        def __call__(self, send, idem_key):
            seen.append(threading.get_ident())

    async def main():
        loop_thread = threading.get_ident()
        await AgentSendDelivery(env.svc, Slow(), destino="wa", operacao="send").entregar(msg(run_id))
        return loop_thread

    loop_thread = asyncio.run(main())
    assert seen and seen[0] != loop_thread
