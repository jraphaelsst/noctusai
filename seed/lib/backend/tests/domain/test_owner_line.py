"""Owner line: notify_owner outcomes, the Supabase recipient source TTL, the WAHA transport."""
from __future__ import annotations

import logging

import pytest

from noctusai_lib.domain.notification_catalog import (
    FakeNotificationGate,
    FakeOwnerLineTransport,
    FakeOwnerRecipientSource,
    NotificationKind,
    OwnerLineNumberMismatch,
    OwnerLineNumberUnknown,
    OwnerRecipient,
    SupabaseOwnerRecipientSource,
    UndeclaredNotificationKind,
    WahaOwnerLineTransport,
    configure_owner_line,
    declare_kinds,
    make_owner_line,
    notify_owner,
    reset_declarations_for_tests,
)

P = "owner-line-test-product"
R1, R2 = OwnerRecipient("+5511999990001", "A"), OwnerRecipient("+5511999990002")


@pytest.fixture(autouse=True)
def _clean():
    reset_declarations_for_tests(P)
    declare_kinds(P, [NotificationKind(kind="aviso", titulo="Aviso", descricao="d", gatilho="g", audiencia="cliente")])
    configure_owner_line()
    yield
    reset_declarations_for_tests(P)
    configure_owner_line()


def _send(gate, recipients, transport, **kw):
    return notify_owner(P, "aviso", "oi", gate=gate, recipients=recipients, transport=transport, **kw)


def test_switched_off_suppressed_and_nothing_sent():
    gate, tr = FakeNotificationGate(P, disabled={"aviso"}), FakeOwnerLineTransport()
    d = _send(gate, FakeOwnerRecipientSource([R1]), tr)
    assert d.status == "suppressed" and tr.sent == []
    assert gate.sends[-1]["status"] == "suppressed"


def test_no_recipients():
    gate = FakeNotificationGate(P)
    d = _send(gate, FakeOwnerRecipientSource([]), FakeOwnerLineTransport())
    assert (d.status, d.recipients, d.reason) == ("no_recipient", 0, "nenhum destinatário do dono configurado")
    assert gate.sends[-1]["status"] == "no_recipient"


def test_transportless_failed_and_error_logged(caplog):
    gate = FakeNotificationGate(P)
    with caplog.at_level(logging.ERROR):
        d = _send(gate, FakeOwnerRecipientSource([R1]), None)
    assert (d.status, d.reason, d.delivered) == ("failed", "linha_noc_nao_configurada", 0)
    assert f"seed.owner_line.nao_configurada product={P} kind=aviso" in caplog.text
    assert gate.sends[-1]["reason"] == "linha_noc_nao_configurada"


def test_all_some_none_delivered():
    src = FakeOwnerRecipientSource([R1, R2])
    gate = FakeNotificationGate(P)
    tr = FakeOwnerLineTransport()
    assert _send(gate, src, tr, org_id="o1").status == "sent"
    assert [n for n, _ in tr.sent] == [R1.numero, R2.numero]
    part = _send(gate, src, FakeOwnerLineTransport(fail_numbers={R2.numero}))
    assert (part.status, part.delivered, part.recipients) == ("partial", 1, 2)
    none = _send(gate, src, FakeOwnerLineTransport(fail_numbers={R1.numero, R2.numero}))
    assert (none.status, none.delivered) == ("failed", 0)
    for d in (part, none):
        assert "oi" not in d.reason and R1.numero not in d.reason and len(d.reason) <= 300
    assert [s["status"] for s in gate.sends] == ["sent", "partial", "failed"]


def test_undeclared_kind_raises():
    with pytest.raises(UndeclaredNotificationKind):
        notify_owner(P, "nope", "x", gate=FakeNotificationGate(P), recipients=FakeOwnerRecipientSource([R1]),
                     transport=FakeOwnerLineTransport())


def test_unreadable_recipients_failed_not_raised():
    class Boom:
        def active(self):
            raise RuntimeError("core down")

    d = _send(FakeNotificationGate(P), Boom(), FakeOwnerLineTransport())
    assert d.status == "failed"


def test_defaults_use_configured_line():
    tr = FakeOwnerLineTransport()
    configure_owner_line(recipients=FakeOwnerRecipientSource([R1]), transport=tr)
    assert notify_owner(P, "aviso", "oi", gate=FakeNotificationGate(P)).status == "sent"
    assert tr.sent == [(R1.numero, "oi")]


class _Q:
    def __init__(self, db, name):
        self.db, self.name, self.span = db, name, None

    def select(self, *_a):
        return self

    def eq(self, *_a):
        return self

    def order(self, *_a):
        return self

    def range(self, a, b):
        self.span = (a, b)
        return self

    def execute(self):
        if self.name == "notification_recipient_kind_canais":
            if self.db.kinds_error:
                raise self.db.kinds_error
            a, b = self.span or (0, len(self.db.kind_rows))
            data = self.db.kind_rows[a:b + 1]
        else:
            self.db.reads += 1
            data = self.db.rows

        class _R:
            pass

        _R.data = data
        return _R()


class _Db:
    def __init__(self, rows, kind_rows=(), kinds_error=None):
        self.rows, self.reads, self.kind_rows, self.kinds_error = rows, 0, list(kind_rows), kinds_error

    def table(self, name):
        assert name in ("notification_owner_recipients", "notification_recipient_kind_canais")
        return _Q(self, name)


def test_supabase_source_ttl_cache():
    db, now = _Db([{"numero": "+5511999990001", "nome": "A"}]), [0.0]
    src = SupabaseOwnerRecipientSource(lambda: db, ttl_seconds=60, clock=lambda: now[0])
    assert src.active() == [OwnerRecipient("+5511999990001", "A")]
    src.active()
    assert db.reads == 1
    now[0] = 61.0
    db.rows = []
    assert src.active() == [] and db.reads == 2


EXPECTED = "+5511999990099"


def _waha(factory, me="5511999990099@c.us"):
    return WahaOwnerLineTransport(factory, expected_numero=EXPECTED, me_fetch=lambda: me)


def test_waha_transport_sends_to_phone_and_propagates_errors():
    calls = []

    class C:
        def send_text_to_phone_sync(self, phone, text):
            calls.append((phone, text))

    _waha(lambda: C()).send_text("+5511999990001", "oi")
    assert calls == [("+5511999990001", "oi")]

    class Bad:
        def send_text_to_phone_sync(self, *_a):
            raise ConnectionError("down")

    with pytest.raises(ConnectionError):
        _waha(lambda: Bad()).send_text("+5511999990001", "oi")
    with pytest.raises(ValueError):
        _waha(lambda: C()).send_text("abc", "oi")
    assert len(calls) == 1


def test_not_installed_default_fails_loudly(caplog):
    gate = FakeNotificationGate(P)
    with caplog.at_level(logging.ERROR):
        d = notify_owner(P, "aviso", "oi", gate=gate)
    assert (d.status, d.reason) == ("failed", "linha_noc_nao_instalada")
    assert f"seed.owner_line.nao_instalada product={P} kind=aviso" in caplog.text
    assert gate.sends[-1]["reason"] == "linha_noc_nao_instalada"
    # switch off still wins over "not installed"
    off = FakeNotificationGate(P, disabled={"aviso"})
    assert notify_owner(P, "aviso", "oi", gate=off).status == "suppressed"


def test_make_owner_line_without_core_client_fails_not_fakes():
    line = make_owner_line(None, lambda: object())
    configure_owner_line(recipients=line.recipients, transport=line.transport)
    gate = FakeNotificationGate(P)
    d = notify_owner(P, "aviso", "oi", gate=gate)
    assert d.status == "failed" and d.status != "no_recipient"


def test_make_owner_line_transport_presence():
    assert make_owner_line(lambda: _Db([]), None).transport is None
    ok = make_owner_line(lambda: _Db([]), lambda: object(), expected_numero=EXPECTED, me_fetch=lambda: "x")
    assert ok.transport is not None


def test_waha_url_without_expected_number_has_no_transport(caplog):
    with caplog.at_level(logging.ERROR):
        line = make_owner_line(lambda: _Db([]), lambda: object())
    assert line.transport is None
    configure_owner_line(recipients=FakeOwnerRecipientSource([R1]), transport=line.transport,
                         transport_reason=line.transport_reason)
    gate = FakeNotificationGate(P)
    d = notify_owner(P, "aviso", "oi", gate=gate)
    assert (d.status, d.reason) == ("failed", "linha_noc_numero_nao_declarado")


def test_matching_paired_number_sends_and_is_cached():
    calls, fetches = [], []

    class C:
        def send_text_to_phone_sync(self, phone, text):
            calls.append(phone)

    t = WahaOwnerLineTransport(lambda: C(), expected_numero=EXPECTED,
                               me_fetch=lambda: fetches.append(1) or "5511999990099@c.us")
    t.send_text(R1.numero, "a")
    t.send_text(R2.numero, "b")
    assert len(calls) == 2 and len(fetches) == 1


@pytest.mark.parametrize("me", ["5511888880000@c.us", None, ""])
def test_divergent_or_unknown_paired_number_sends_nothing(me):
    calls = []

    class C:
        def send_text_to_phone_sync(self, phone, text):
            calls.append(phone)

    t = WahaOwnerLineTransport(lambda: C(), expected_numero=EXPECTED, me_fetch=lambda: me)
    d = notify_owner(P, "aviso", "oi", gate=FakeNotificationGate(P), recipients=FakeOwnerRecipientSource([R1]),
                     transport=t)
    assert (d.status, d.reason) == ("failed", "1 de 1 falharam: linha_noc_numero_divergente")
    assert calls == []


def test_send_failure_log_never_carries_the_number(caplog):
    class Leaky:
        def send_text(self, numero, texto):
            raise RuntimeError(f"number {numero} is not on WhatsApp")

    with caplog.at_level(logging.DEBUG):
        d = _send(FakeNotificationGate(P), FakeOwnerRecipientSource([R1]), Leaky())
    assert d.status == "failed"
    import re
    for rec in caplog.records:
        text = rec.getMessage() + (rec.exc_text or "") + str(rec.exc_info)
        assert not re.search(r"\+?\d{10,15}", text), text
    assert any("0001" in r.getMessage() for r in caplog.records)


@pytest.mark.parametrize("expected,me,sends", [
    ("+5511999990099", "551199990099@c.us", True),    # declared with the 9, paired without it
    ("+551199990099", "5511999990099@c.us", True),    # declared without, paired with
    ("+5511999990099", "5511999990098@c.us", False),  # differs in a non-9 digit
    ("+5511999990099", "551199990098@c.us", False),
    ("+14155550123", "14155550123@c.us", True),       # foreign: exact digits
    ("+14155550123", "14155550124@c.us", False),
])
def test_paired_number_match_uses_br_variants(expected, me, sends):
    calls = []

    class C:
        def send_text_to_phone_sync(self, phone, text):
            calls.append(phone)

    t = WahaOwnerLineTransport(lambda: C(), expected_numero=expected, me_fetch=lambda: me)
    if sends:
        t.send_text(R1.numero, "oi")
        assert calls == [R1.numero]
    else:
        with pytest.raises(OwnerLineNumberMismatch):
            t.send_text(R1.numero, "oi")
        assert calls == []


class _Ok:
    def __init__(self):
        self.calls = []

    def send_text_to_phone_sync(self, phone, text):
        self.calls.append(phone)


def test_device_suffixed_me_id_matches():
    """WAHA docs (waha.devlike.pro, GET /api/sessions/{session}/me) show ``{"id": "11111111111@c.us", "pushName":
    ..., "reachoutTimelock": null, "messageCapping": null}`` and return null when the session is stopped; the docs
    do not mention ``:<device>`` or ``@lid`` forms (newer engines emit them), so both are parsed defensively."""
    c = _Ok()
    WahaOwnerLineTransport(lambda: c, expected_numero=EXPECTED, me_fetch=lambda: "5511999990099:12@c.us"
                           ).send_text(R1.numero, "oi")
    assert c.calls == [R1.numero]


def test_lid_me_id_fails_closed_unknown(caplog):
    c = _Ok()
    t = WahaOwnerLineTransport(lambda: c, expected_numero=EXPECTED, me_fetch=lambda: "123456789012345@lid")
    with caplog.at_level(logging.ERROR):
        d = notify_owner(P, "aviso", "oi", gate=FakeNotificationGate(P),
                         recipients=FakeOwnerRecipientSource([R1]), transport=t)
    assert d.reason == "1 de 1 falharam: linha_noc_numero_desconhecido" and c.calls == []
    assert "linha_noc_numero_desconhecido" in caplog.text
    assert issubclass(OwnerLineNumberUnknown, Exception)


def test_verification_expires_after_15_minutes_and_refetches():
    now, fetches, c = [0.0], [], _Ok()
    t = WahaOwnerLineTransport(lambda: c, expected_numero=EXPECTED, clock=lambda: now[0],
                               me_fetch=lambda: fetches.append(1) or "5511999990099@c.us")
    t.send_text(R1.numero, "a")
    now[0] = 899.0
    t.send_text(R1.numero, "b")
    assert len(fetches) == 1
    now[0] = 901.0
    t.send_text(R1.numero, "c")
    assert len(fetches) == 2


def test_repair_to_another_number_is_caught_after_expiry():
    now, me, c = [0.0], ["5511999990099@c.us"], _Ok()
    t = WahaOwnerLineTransport(lambda: c, expected_numero=EXPECTED, clock=lambda: now[0], me_fetch=lambda: me[0])
    t.send_text(R1.numero, "a")
    me[0], now[0] = "5511888880000@c.us", 1000.0
    with pytest.raises(OwnerLineNumberMismatch):
        t.send_text(R1.numero, "b")


def test_send_failure_drops_the_verification_cache():
    fetches = []

    class Flaky:
        n = 0

        def send_text_to_phone_sync(self, phone, text):
            Flaky.n += 1
            if Flaky.n == 1:
                raise ConnectionError("down")

    t = WahaOwnerLineTransport(lambda: Flaky(), expected_numero=EXPECTED,
                               me_fetch=lambda: fetches.append(1) or "5511999990099@c.us")
    with pytest.raises(ConnectionError):
        t.send_text(R1.numero, "a")
    t.send_text(R1.numero, "b")
    assert len(fetches) == 2


# ── audiences + channels (owner rule 2026-11-30) ─────────────────────────────────────────────────────────────────
from noctusai_lib.domain.notification_catalog import (  # noqa: E402
    FakeOwnerEmailTransport,
    InProcessNotificationPacer,
    make_owner_email_transport,
)

OWNER = OwnerRecipient("+5511999990001", "Dono", email="dono@example.test",
                       canais_cliente=("whatsapp",), canais_interno=("email",))
SAC = OwnerRecipient("+5511999990003", "SAC", canais_cliente=("whatsapp",), canais_interno=())


def _declare_interno():
    declare_kinds(P, [NotificationKind(kind="ops", titulo="Ops", descricao="d", gatilho="g", canais=("email",),
                                       audiencia="interno")])


def test_interno_goes_by_email_only_never_whatsapp_even_if_the_row_says_so():
    _declare_interno()
    rogue = OwnerRecipient("+5511999990004", "R", email="r@example.test", canais_interno=("whatsapp", "email"))
    wa, mail, gate = FakeOwnerLineTransport(), FakeOwnerEmailTransport(), FakeNotificationGate(P)
    d = notify_owner(P, "ops", "falhou", gate=gate, recipients=FakeOwnerRecipientSource([OWNER, SAC, rogue]),
                     transport=wa, email_transport=mail)
    assert wa.sent == []
    assert [(e, a) for e, a, _ in mail.sent] == [("dono@example.test", "[NoctusAI] Ops"),
                                                 ("r@example.test", "[NoctusAI] Ops")]
    assert (d.status, d.recipients, d.delivered) == ("sent", 2, 2)


def test_cliente_follows_each_recipients_channels():
    wa, mail = FakeOwnerLineTransport(), FakeOwnerEmailTransport()
    both = OwnerRecipient("+5511999990005", "B", email="b@example.test", canais_cliente=("whatsapp", "email"))
    d = notify_owner(P, "aviso", "oi", assunto="Assunto", gate=FakeNotificationGate(P),
                     recipients=FakeOwnerRecipientSource([OWNER, SAC, both]), transport=wa, email_transport=mail)
    assert [n for n, _ in wa.sent] == [OWNER.numero, SAC.numero, both.numero]
    assert mail.sent == [("b@example.test", "Assunto", "oi")]  # the owner's client notices no longer go by e-mail
    assert d.recipients == 4 and d.status == "sent"


def test_channel_without_address_is_skipped_and_nobody_left_is_no_recipient():
    _declare_interno()
    d = notify_owner(P, "ops", "x", gate=FakeNotificationGate(P), recipients=FakeOwnerRecipientSource([SAC]),
                     transport=FakeOwnerLineTransport(), email_transport=FakeOwnerEmailTransport())
    assert d.status == "no_recipient"


def test_email_transport_missing_fails_loudly(caplog):
    _declare_interno()
    with caplog.at_level(logging.ERROR):
        d = notify_owner(P, "ops", "x", gate=FakeNotificationGate(P), recipients=FakeOwnerRecipientSource([OWNER]),
                         transport=FakeOwnerLineTransport())
    assert (d.status, d.reason) == ("failed", "email_noc_nao_configurado")
    assert f"seed.owner_line.email_nao_configurado product={P} kind=ops" in caplog.text


def test_every_delivery_is_paced_per_channel():
    slept: list[float] = []
    pacer = InProcessNotificationPacer(clock=lambda: 0.0, sleep=slept.append)
    both = OwnerRecipient("+5511999990005", "B", email="b@example.test", canais_cliente=("whatsapp", "email"))
    notify_owner(P, "aviso", "oi", gate=FakeNotificationGate(P),
                 recipients=FakeOwnerRecipientSource([OWNER, SAC, both]), transport=FakeOwnerLineTransport(),
                 email_transport=FakeOwnerEmailTransport(), pacer=pacer)
    assert slept == [10.0, 20.0]  # 3 WhatsApp sends on one line: 0 s, +10 s, +20 s; the single e-mail waits nothing


def test_platform_email_transport_reuses_the_seed_sender_with_the_noreply_from():
    from noctusai_lib.integrations.email import FakeEmailSender

    configs, sender = [], FakeEmailSender()

    def factory(cfg):
        configs.append(cfg)
        return sender

    tr, why = make_owner_email_transport({"RESEND_API_KEY": "k"}, sender_factory=factory)
    assert why is None
    tr.send_email("a@example.test", "S", "T")
    assert configs[0].from_header == "NoctusAI <noreply@noctusai.com>" and configs[0].api_key == "k"
    (sent,) = sender.sent
    assert (list(sent.to), sent.subject, sent.text) == (["a@example.test"], "S", "T")
    assert make_owner_email_transport({}) == (None, "email_noc_nao_configurado")


def test_platform_email_transport_raises_on_send_failure_even_inside_an_event_loop():
    import asyncio

    class Boom:
        async def send(self, _m):
            raise RuntimeError("resend HTTP 500")

    tr, _ = make_owner_email_transport({"RESEND_API_KEY": "k"}, sender_factory=lambda _c: Boom())
    with pytest.raises(RuntimeError):
        tr.send_email("a@example.test", "S", "T")

    async def inside_loop():
        with pytest.raises(RuntimeError):
            tr.send_email("a@example.test", "S", "T")

    asyncio.run(inside_loop())


def test_supabase_source_reads_email_and_channels():
    db = _Db([{"numero": None, "nome": "E", "email": "e@example.test", "canais_cliente": [],
               "canais_interno": ["email"]}])
    (r,) = SupabaseOwnerRecipientSource(lambda: db).active()
    assert (r.numero, r.email, r.canais_cliente, r.canais_interno) == (None, "e@example.test", (), ("email",))
    assert r.canais("interno") == ("email",) and r.canais("cliente") == ()


def test_merge_shared_list_governs_roster_channels_and_adds_people_only_on_anchored_orgs():
    from noctusai_lib.domain.notification_catalog import merge_shared_recipients

    roster = [{"id": "r1", "whatsapp_number": "5511999990001", "email": "dono@example.test"},
              {"id": "r2", "whatsapp_number": "+5511988887777", "email": "corretor@example.test"}]
    out = merge_shared_recipients(roster, [OWNER, SAC], audiencia="cliente")
    assert out[0]["whatsapp_number"] == "5511999990001" and out[0]["email"] is None  # owner: WhatsApp only now
    assert out[1] == roster[1]  # someone not on the shared list is untouched
    assert out[2]["id"] is None and out[2]["whatsapp_number"] == SAC.numero and out[2]["email"] is None
    assert roster[0]["email"] == "dono@example.test"  # never mutates

    other_org = [{"id": "x", "whatsapp_number": "+5521977776666", "email": None}]
    assert merge_shared_recipients(other_org, [OWNER, SAC], audiencia="cliente") == other_org  # no anchor: no SAC


def test_merge_matches_the_9th_digit_variant_and_email_casefold():
    from noctusai_lib.domain.notification_catalog import merge_shared_recipients

    old_spelling = [{"id": "r", "whatsapp_number": "551199990001", "email": None}]  # 8-digit legacy form
    (only,) = [r for r in merge_shared_recipients(old_spelling, [OWNER], audiencia="cliente") if r["id"] == "r"]
    assert only.get("compartilhado") is True
    by_mail = [{"id": "m", "whatsapp_number": None, "email": "DONO@example.test"}]
    # matched by e-mail; the owner's client channels are WhatsApp-only: the row reaches the WhatsApp he registered
    (row,) = merge_shared_recipients(by_mail, [OWNER], audiencia="cliente")
    assert (row["id"], row["whatsapp_number"], row["email"]) == ("m", OWNER.numero, None)


def test_merge_delivers_a_person_on_two_roster_rows_once():
    from noctusai_lib.domain.notification_catalog import merge_shared_recipients

    roster = [{"id": "a", "whatsapp_number": "+5511999990001", "email": None},
              {"id": "b", "whatsapp_number": None, "email": "dono@example.test"}]
    out = merge_shared_recipients(roster, [OWNER], audiencia="cliente")
    assert [r["id"] for r in out] == ["a"]


# ── per-kind choices: recipient × kind × channel (core "Notificações" → each kind) ──────────────────────────────────
def test_per_kind_choice_overrides_the_audience_default_for_that_kind_only():
    tami = OwnerRecipient("+5511999990007", "T", email="t@example.test", canais_cliente=("whatsapp",),
                          canais_por_tipo=((P, "aviso", ("email",)), ("outro", "aviso", ())))
    assert tami.canais("cliente", product=P, kind="aviso") == ("email",)
    assert tami.canais("cliente", product=P, kind="lead") == ("whatsapp",)  # no choice for this kind: default
    assert tami.canais("cliente", product="outro", kind="aviso") == ()  # switched off for that kind
    assert tami.canais("cliente") == ("whatsapp",)
    rogue = OwnerRecipient("+5511999990008", email="r@example.test", canais_por_tipo=((P, "ops", ("whatsapp",)),))
    assert rogue.canais("interno", product=P, kind="ops") == ()  # interno never WhatsApp, even per kind


def test_notify_owner_and_merge_apply_the_per_kind_choice():
    from noctusai_lib.domain.notification_catalog import merge_shared_recipients

    off = OwnerRecipient("+5511999990001", "Dono", canais_por_tipo=((P, "aviso", ()),))
    wa = FakeOwnerLineTransport()
    d = notify_owner(P, "aviso", "oi", gate=FakeNotificationGate(P), recipients=FakeOwnerRecipientSource([off, SAC]),
                     transport=wa, email_transport=FakeOwnerEmailTransport())
    assert [n for n, _ in wa.sent] == [SAC.numero] and d.recipients == 1
    roster = [{"id": "r", "whatsapp_number": "+5511999990001", "email": None}]
    out = merge_shared_recipients(roster, [off, SAC], audiencia="cliente", product=P, kind="aviso")
    assert [r["whatsapp_number"] for r in out] == [SAC.numero]  # the owner switched this kind off; the SAC still gets it


def test_supabase_source_attaches_per_kind_choices_and_survives_their_absence(caplog):
    rows = [{"id": "r1", "numero": "+5511999990001", "nome": "A", "canais_cliente": ["whatsapp"],
             "canais_interno": []}]
    db = _Db(rows, kind_rows=[{"id": "k1", "recipient_id": "r1", "product": P, "kind": "aviso", "canais": ["email"]}])
    (r,) = SupabaseOwnerRecipientSource(lambda: db).active()
    assert r.canais_por_tipo == ((P, "aviso", ("email",)),)
    broken = _Db(rows, kinds_error=RuntimeError("relation does not exist"))
    with caplog.at_level(logging.ERROR):
        (r2,) = SupabaseOwnerRecipientSource(lambda: broken).active()
    assert r2.canais_por_tipo == () and r2.canais("cliente") == ("whatsapp",)
    assert "per-kind channel choices unreadable" in caplog.text
