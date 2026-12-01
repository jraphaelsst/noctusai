"""skill-scout notices: a declared core INTERNAL kind — e-mail ONLY from the platform no-reply sender (never\nWhatsApp / bell; owner rule 2026-11-30), sent through the seed notify_owner."""
from __future__ import annotations

from app import notification_kinds as kinds
from app.services import skill_scout_notice_service as svc
from noctusai_lib.domain.notification_catalog import (
    FakeNotificationGate,
    FakeOwnerEmailTransport,
    FakeOwnerLineTransport,
    FakeOwnerRecipientSource,
    OwnerRecipient,
    declared_kinds,
)


def test_kind_is_declared_for_core_internal_and_email_only():
    (k,) = [k for k in declared_kinds("core") if k.kind == kinds.KIND_SKILL_SCOUT_NOVO_SKILL]
    assert k.canais == ("email",) and k.audiencia == "interno"


def test_notice_goes_out_by_email_only_with_name_summary_and_link():
    transport, mail = FakeOwnerLineTransport(), FakeOwnerEmailTransport()
    out = svc.avisar_novo_skill(
        nome="pdf-forms", resumo="Preenche formulários PDF.", fonte_url="https://example.com/pdf-forms",
        gate=FakeNotificationGate("core"),
        recipients=FakeOwnerRecipientSource([OwnerRecipient("+5511900000000", email="dono@example.test")]),
        transport=transport, email_transport=mail,
    )
    assert (out.status, out.delivered) == ("sent", 1)
    assert transport.sent == []  # never WhatsApp
    (email, assunto, texto), = mail.sent
    assert email == "dono@example.test" and assunto == "skill-scout: pdf-forms"
    assert "pdf-forms" in texto and "Preenche formulários PDF." in texto and "https://example.com/pdf-forms" in texto


def test_switched_off_is_suppressed_and_sends_nothing():
    gate = FakeNotificationGate("core")
    gate.disabled.add(kinds.KIND_SKILL_SCOUT_NOVO_SKILL)
    transport = FakeOwnerLineTransport()
    out = svc.avisar_novo_skill(
        nome="x", resumo="y", fonte_url=None, gate=gate,
        recipients=FakeOwnerRecipientSource([OwnerRecipient("+5511900000000")]), transport=transport,
    )
    assert out.status == "suppressed" and transport.sent == []
