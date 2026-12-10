"""Link previews are for the org's OWN site only (owner decision 2026-12-10): the allowlist comes from the org's saved
"Perfil do WhatsApp > site", never from code, and one foreign link in a message turns the preview off."""
from __future__ import annotations

from types import SimpleNamespace
from uuid import uuid4

import pytest
from noctusai_lib.integrations.whatsapp import FakeWahaClient
from noctusai_lib.testing import MockSupabaseClient

from app.services import julia_conhecimento_service as conhecimento
from app.services import julia_envio_gate, julia_relatorio_service as rel
from app.services.julia_lead_turn_service import LeadSender

ORG = uuid4()
CONN_ID = uuid4()
SITE = "https://www.imobiliaria-exemplo.test"
OWN_LINK = "https://www.imobiliaria-exemplo.test/imovel/casa-ABC123"
FOREIGN_LINK = "https://evil.example/x"


def _scoped(site: str | None):
    sw = MockSupabaseClient().schema("social_wiring")
    if site is not None:
        conhecimento.salvar_secao(sw, ORG, "perfil_whatsapp", {**conhecimento.padrao("perfil_whatsapp"), "site": site}, 0)
    return sw


def test_hosts_come_from_the_saved_site_and_cover_www_and_subdomains():
    assert conhecimento.link_preview_hosts(_scoped(SITE), ORG) == ["imobiliaria-exemplo.test"]
    assert conhecimento.link_preview_hosts(_scoped("imobiliaria-exemplo.test/"), ORG) == ["imobiliaria-exemplo.test"]


def test_an_org_without_a_site_has_no_hosts():
    assert conhecimento.link_preview_hosts(_scoped(None), ORG) == []
    assert conhecimento.link_preview_hosts(_scoped(""), ORG) == []


def test_unreadable_settings_mean_no_hosts_not_an_error():
    class Boom:
        def table(self, _):
            raise RuntimeError("db down")

    assert conhecimento.link_preview_hosts(Boom(), ORG) == []


def _lead_sender(site, waha):
    deps = SimpleNamespace(
        scoped=_scoped(site), message_store_factory=lambda org: SimpleNamespace(record=lambda **kw: {}), bus=None)
    conn = SimpleNamespace(id=CONN_ID, org_id=ORG)
    lib = julia_envio_gate.Liberacao(
        org_id=str(ORG), connection_id=str(CONN_ID), fluxo=julia_envio_gate.Fluxo.LEAD, selo=julia_envio_gate._SELO)
    return LeadSender(connection=conn, waha=waha, deps=deps, liberacao=lib)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("site", "text", "preview"),
    [
        (SITE, f"Veja {OWN_LINK}", True),
        (SITE, f"Veja {OWN_LINK} e {FOREIGN_LINK}", False),
        (SITE, f"Veja {FOREIGN_LINK}", False),
        (None, f"Veja {OWN_LINK}", False),
    ],
)
async def test_lead_reply_previews_only_the_orgs_own_site(site, text, preview):
    waha = FakeWahaClient()
    try:
        await _lead_sender(site, waha).send_reply("5511@c.us", text)
    except Exception:  # the post-send bookkeeping is not under test; the wire body is
        pass
    assert [m["linkPreview"] for m in waha.sent_messages] == [preview]


@pytest.mark.asyncio
async def test_staff_notice_previews_only_the_orgs_own_site():
    class Store:
        def registrar_interno_enviado(self, **kw):
            return None

    class Redis:
        def set(self, *a, **k): ...
        def expire(self, *a, **k): ...

    lib = julia_envio_gate.Liberacao(
        org_id=str(ORG), connection_id=str(CONN_ID), fluxo=julia_envio_gate.Fluxo.INTERNO, selo=julia_envio_gate._SELO)
    waha = FakeWahaClient()
    sender = rel.InternoSender(
        connection=SimpleNamespace(id=CONN_ID, org_id=ORG), waha=waha, redis=Redis(), liberacao=lib, message_store=Store(),
        link_preview_hosts=conhecimento.link_preview_hosts(_scoped(SITE), ORG))
    await sender.send_reply("5511@c.us", f"Veja {OWN_LINK}")
    await sender.send_reply("5511@c.us", f"Veja {OWN_LINK} {FOREIGN_LINK}")
    assert [m["linkPreview"] for m in waha.sent_messages] == [True, False]
