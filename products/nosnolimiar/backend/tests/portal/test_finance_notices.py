"""AC9 (finance) and AC10 (what the clinic is told, with the real channels over fake transports)."""
from __future__ import annotations

from datetime import timedelta
from types import SimpleNamespace
from typing import Any
from uuid import uuid4

import pytest

from noctusai_lib.domain.client_portal import NoticeUndeliverable, deliver_notices
from noctusai_lib.integrations.whatsapp import FakeWahaClient

from app.portal.notices import KINDS, WHATSAPP_TEXT, bell_channel, whatsapp_channel

from .conftest import ORG_A, ORG_B, STAFF

PHONE = "+5511988887777"


class Core:
    """The shared user and notification tables, as the bell uses them."""

    def __init__(self, admins: list[str]) -> None:
        self.admins, self.sent = admins, []

    def table(self, name: str) -> Any:
        return _Q(self, name)


class _Q:
    def __init__(self, core: Core, name: str) -> None:
        self.core, self.name, self.rows = core, name, None

    def select(self, *_: Any) -> "_Q":
        return self

    eq = in_ = order = range = select

    def insert(self, rows: list) -> "_Q":
        self.core.sent += rows
        return self

    def execute(self) -> Any:
        return SimpleNamespace(data=[{"id": a} for a in self.core.admins] if self.name == "noctus_users" else [])


class Lines:
    def __init__(self, *records: Any) -> None:
        self.records = records

    def list_connections(self, *, org_id):
        return [r for r in self.records if r.org_id == str(org_id)]

    def get_connection(self, *, connection_id, org_id, decrypt=False):
        return next((r for r in self.list_connections(org_id=org_id) if r.id == connection_id), None)


def line(org: str = ORG_A, **kw: Any) -> Any:
    return SimpleNamespace(**{"id": uuid4(), "org_id": org, "app_enabled": True, "base_url": "http://waha", "api_key": "k", "session_name": "default", **kw})


class Client:
    def __init__(self, status: str) -> None:
        self.status, self.sent = status, []

    async def get_session(self) -> dict:
        return {"status": self.status}

    def send_text_to_phone_sync(self, phone: str, text: str) -> dict:
        self.sent.append((phone, text))
        return {}


def deliver(p, whatsapp, core=None) -> tuple[Core, list[dict]]:
    core = core or Core([STAFF["monica"][0]])
    later = p.clock() + timedelta(days=365)  # the outbox is stamped by the database's clock
    deliver_notices(p.store, bell=bell_channel(lambda: core), whatsapp=whatsapp, clock=lambda: later)
    return core, p.store.select("portal_notices", eq={"org_id": ORG_A})


def test_the_news_reaches_the_bell_and_the_line_without_a_name(p):
    cid = p.patient("ana")
    e = p.call("ana", "POST", "/diary", {"happened": "segredo", "question_id": "p1", "bring": "sim"}).json()["data"]
    p.call("ana", "POST", f"/diary/{e['id']}/conclude", {})
    client = Client("WORKING")
    core, rows = deliver(p, whatsapp_channel(lambda: Lines(line()), PHONE, client_factory=lambda **k: client))
    assert {r["bell_status"] for r in rows} == {"enviado"} and client.sent == [(PHONE, WHATSAPP_TEXT)] * 3  # who may read, the account to confirm, the entry
    assert [n["metadata"]["link"] for n in core.sent if "leitura" in n["metadata"]["link"]] == ["/configuracoes/leitura"]
    [told] = [n for n in core.sent if n["metadata"]["link"].endswith("anotacoes")]
    assert told["metadata"]["link"] == f"/pacientes/{cid}?aba=anotacoes" and told["user_id"] == STAFF["monica"][0]
    assert "Ana" not in str(core.sent) and "segredo" not in str(core.sent)


@pytest.mark.parametrize("lines,phone,status,reason", [
    ([], PHONE, "WORKING", "linha_desconectada"), ([line()], PHONE, "SCAN_QR_CODE", "linha_desconectada"),
    ([line(app_enabled=False)], PHONE, "WORKING", "linha_desconectada"), ([line(ORG_B)], PHONE, "WORKING", "linha_desconectada"),
    ([line()], "", "WORKING", "sem_numero"),
])
def test_ac10_whatsapp_failing_leaves_her_action_saved_and_a_recorded_failure(p, lines, phone, status, reason):
    p.patient("ana")
    e = p.call("ana", "POST", "/diary", {"happened": "x", "question_id": "p1", "bring": "sim"}).json()["data"]
    assert p.call("ana", "POST", f"/diary/{e['id']}/conclude", {}).status_code == 200
    client = Client(status)
    _, rows = deliver(p, whatsapp_channel(lambda: Lines(*lines), phone, client_factory=lambda **k: client))
    assert sorted((r["kind"], r["bell_status"], r["whatsapp_status"], r["reason"]) for r in rows) == [
        (kind, "enviado", "falhou", f"whatsapp:{reason}") for kind in ("anotacao_concluida", "conta_aguardando", "leitura_autorizada")]
    [saved] = p.call("ana", "GET", "/diary").json()["data"]
    assert client.sent == [] and (saved["id"], saved["status"]) == (e["id"], "concluida")


def test_nobody_to_tell_is_a_failure_not_a_success(p):
    p.patient("ana")
    _, rows = deliver(p, whatsapp_channel(lambda: Lines(), PHONE), Core([]))
    assert rows and {(r["bell_status"], r["reason"]) for r in rows} == {("falhou", "bell:sem_destinatario;whatsapp:linha_desconectada")}


def test_the_fake_transport_has_the_calls_the_channel_makes():
    assert all(callable(getattr(FakeWahaClient, m)) for m in ("get_session", "send_text_to_phone_sync"))


def test_every_kind_the_portal_writes_has_its_words():
    import re
    from pathlib import Path

    import noctusai_lib.domain.client_portal as organ

    sources = [*Path(organ.__file__).parent.glob("*.py"), *Path(__file__).resolve().parents[2].glob("app/portal/*.py")]
    written = {k for f in sources for k in re.findall(r'notice\((?:ctx\.)?org_id, "(\w+)"', f.read_text(encoding="utf-8"))}
    assert written == set(KINDS)
    with pytest.raises(NoticeUndeliverable):
        bell_channel(lambda: Core(["x"]))({"kind": "outra", "org_id": ORG_A})


# -- finance -----------------------------------------------------------------------------------------


def test_ac9_finance_shows_only_her_own_and_only_what_she_needs(p):
    ana, _ = p.patient("ana"), p.patient("bia")
    for days, cents in ((-40, 20000), (-10, 15000)):
        p.clients.create_session(ORG_A, ana, {"starts_at": p.clock() + timedelta(days=days), "duration_min": 50, "price_cents": cents, "status": "realizada"})
    account = str(uuid4())
    p.clients.record_payment(ORG_A, ana, {"amount_cents": 20000, "method": "pix", "paid_on": p.clock().date(), "account_id": account})
    got = p.call("ana", "GET", "/finance").json()["data"]
    assert set(got) == {"paid_cents", "open_cents", "overdue_cents", "entries"}
    assert (got["paid_cents"], got["open_cents"]) == (20000, 15000)
    assert [set(e) for e in got["entries"]] == [{"session_starts_at", "amount_cents", "settled_cents", "due_date", "status", "overdue"}] * 2
    assert [(e["session_starts_at"], e["amount_cents"], e["settled_cents"]) for e in got["entries"]] == [
        ("2026-12-11T09:00:00-03:00", 15000, 0), ("2026-11-11T09:00:00-03:00", 20000, 20000)]
    assert p.call("bia", "GET", "/finance").json()["data"] == {"paid_cents": 0, "open_cents": 0, "overdue_cents": 0, "entries": []}
    for method in ("POST", "PUT", "PATCH", "DELETE"):
        assert p.call("ana", method, "/finance", {}).status_code == 405
