"""The outbox: AC10 (a failed delivery is recorded and never touches what the client did), retries, and one delivery each."""
from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest

from noctusai_lib.domain.client_portal import NoticeUndeliverable, PortalConflict, deliver_notices
from noctusai_lib.domain.client_portal.notices import MAX_ATTEMPTS
from noctusai_lib.domain.client_portal.service import notice

from .conftest import ORG_A


class Channel:
    def __init__(self, *errors: Exception) -> None:
        self.errors, self.got = list(errors), []

    def __call__(self, row) -> None:
        self.got.append(row["kind"])
        if self.errors:
            raise self.errors.pop(0)


def put(w, kind: str = "remarcacao_pedida", **kw) -> str:
    cid = w.client()
    # due now on the test clock (the column default is the database's own clock)
    op = notice(ORG_A, kind, client_id=cid, **kw)
    return str(w.store.apply([replace(op, values={**op.values, "next_attempt_at": w.clock.at.isoformat()})])[0]["id"])


def row(w, rid: str) -> dict:
    return w.store.select("portal_notices", eq={"org_id": ORG_A, "id": rid})[0]


def sweep(w, bell, whatsapp) -> dict:
    return deliver_notices(w.store, bell=bell, whatsapp=whatsapp, clock=w.clock)


def test_both_channels_are_told_once(w):
    rid, bell, wa = put(w), Channel(), Channel()
    assert sweep(w, bell, wa) == {"enviado": 2, "falhou": 0, "pendente": 0}
    w.clock.at += timedelta(days=1)
    sweep(w, bell, wa)
    assert (bell.got, wa.got) == (["remarcacao_pedida"], ["remarcacao_pedida"])
    assert (row(w, rid)["bell_status"], row(w, rid)["whatsapp_status"], row(w, rid)["reason"]) == ("enviado", "enviado", None)


def test_a_bell_only_notice_never_reaches_whatsapp(w):
    rid, wa = put(w, "anotacao_editada", whatsapp=False), Channel()
    sweep(w, Channel(), wa)
    assert wa.got == [] and row(w, rid)["whatsapp_status"] == "nao_se_aplica"


def test_ac10_a_disconnected_line_is_a_recorded_failure_and_the_bell_still_rings(w):
    rid, bell, wa = put(w), Channel(), Channel(NoticeUndeliverable("linha_desconectada"))
    assert sweep(w, bell, wa) == {"enviado": 1, "falhou": 1, "pendente": 0}
    got = row(w, rid)
    assert (got["bell_status"], got["whatsapp_status"], got["reason"]) == ("enviado", "falhou", "whatsapp:linha_desconectada")
    w.clock.at += timedelta(days=1)
    sweep(w, bell, wa)
    assert len(wa.got) == 1  # said once: old news is not sent when the line comes back


def test_a_passing_failure_is_retried_later_and_then_given_up(w, caplog):
    rid, bell = put(w), Channel()
    wa = Channel(*[ConnectionError("+5511999990000 unreachable")] * 99)
    sweep(w, bell, wa)
    assert row(w, rid)["whatsapp_status"] == "pendente" and row(w, rid)["reason"] == "whatsapp:ConnectionError"
    sweep(w, bell, wa)
    assert len(wa.got) == 1  # not before its time
    for _ in range(MAX_ATTEMPTS + 2):
        w.clock.at += timedelta(hours=2)
        sweep(w, bell, wa)
    assert len(wa.got) == MAX_ATTEMPTS and row(w, rid)["whatsapp_status"] == "falhou" and len(bell.got) == 1
    assert "5511999990000" not in caplog.text


def test_two_sweeps_at_once_deliver_it_once(w):
    put(w)
    bell = Channel()

    def bell_while_another_sweep_runs(r) -> None:
        bell(r)
        sweep(w, bell, Channel())

    sweep(w, bell_while_another_sweep_runs, Channel())
    assert len(bell.got) == 1


def test_a_worker_that_read_the_same_row_loses_the_claim(w):
    """Both read the row before either took it: the compare-and-set lets one through."""
    rid = put(w)
    stale = [row(w, rid)]
    bell = Channel()
    sweep(w, bell, Channel(ConnectionError("x")))

    class Late:
        def due_notices(self, now, limit):
            return stale

        def apply(self, ops):
            return w.store.apply(ops)

    assert deliver_notices(Late(), bell=bell, whatsapp=Channel(), clock=w.clock) == {"enviado": 0, "falhou": 0, "pendente": 0}
    assert len(bell.got) == 1


def test_a_client_erased_during_the_delivery_leaves_nothing_behind(w):
    rid = put(w)
    cid = str(row(w, rid)["client_id"])
    sweep(w, lambda r: w.store.erase_client(ORG_A, cid, actor=None), Channel())
    assert w.store.select("portal_notices", eq={"org_id": ORG_A}) == []
    with pytest.raises(PortalConflict):
        w.store.erase_client(ORG_A, "6f1d9d0e-0000-4000-8000-000000000001", actor=None)
