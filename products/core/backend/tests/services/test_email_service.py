"""Core's email service, over the seed `ResendEmailSender`.

The Real sender runs end to end: its HTTP boundary is an `httpx.MockTransport`
(handed in through the service's `_sender_factory` seam), so every assertion is
on the wire request Resend would receive (URL, bearer key, JSON body).
"""
import json

import httpx
import pytest

import app.services.email_service as mod
from app.config import settings
from app.services.email_service import (
    FROM_EMAIL,
    _send,
    send_billing_alert,
    send_invitation_email,
    send_owner_brief,
    send_welcome_email,
)
from noctusai_lib.integrations.email.resend_adapter import ResendConfig, ResendEmailSender


class _Resend:
    """A scripted Resend API: records requests, can be told to fail."""

    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []
        self.status = 200

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.status != 200:
            return httpx.Response(self.status, json={"message": "nope"})
        return httpx.Response(200, json={"id": "em_1"})

    @property
    def bodies(self) -> list[dict]:
        return [json.loads(r.content) for r in self.requests]


def _real_sender(handler):
    return ResendEmailSender(
        ResendConfig(api_key="re_test_key", from_email="noreply@noctusai.com", from_name="NoctusAI"),
        http_client_factory=lambda: httpx.AsyncClient(transport=httpx.MockTransport(handler)),
    )


@pytest.fixture
def resend():
    api = _Resend()
    previous = mod.set_sender_factory(lambda: _real_sender(api.handle))
    yield api
    mod.set_sender_factory(previous)


@pytest.fixture
def unconfigured():
    # Production resolution with no RESEND_API_KEY in the test environment.
    assert not settings.resend_api_key, "test env must not carry a Resend key"
    previous = mod.set_sender_factory(None)
    yield
    mod.set_sender_factory(previous)


class TestSendInternal:
    def test_returns_false_when_no_provider(self, unconfigured):
        assert _send("user@example.com", "Subject", "<p>Body</p>") is False

    def test_wire_request_matches_what_the_resend_sdk_sent(self, resend):
        assert _send("user@example.com", "Test Subject", "<p>Hello</p>") is True
        (req,) = resend.requests
        assert (req.method, str(req.url)) == ("POST", "https://api.resend.com/emails")
        assert req.headers["Authorization"] == "Bearer re_test_key"
        assert resend.bodies[0] == {
            "from": FROM_EMAIL,
            "to": ["user@example.com"],
            "subject": "Test Subject",
            "html": "<p>Hello</p>",
        }

    def test_returns_false_on_vendor_error(self, resend):
        resend.status = 422
        assert _send("user@example.com", "Subject", "<p>Body</p>") is False

    def test_returns_false_on_transport_error(self):
        def boom(request):
            raise httpx.ConnectError("down")

        previous = mod.set_sender_factory(lambda: _real_sender(boom))
        try:
            assert _send("user@example.com", "S", "<p>B</p>") is False
        finally:
            mod.set_sender_factory(previous)

    def test_works_when_called_inside_a_running_event_loop(self, resend):
        """The callers are sync functions invoked from async route handlers."""
        import asyncio

        async def in_loop():
            return _send("user@example.com", "S", "<p>B</p>")

        assert asyncio.run(in_loop()) is True
        assert len(resend.requests) == 1

    def test_sender_is_cached(self, resend):
        _send("a@e.com", "S", "<p>B</p>")
        first = mod._sender
        _send("b@e.com", "S", "<p>B</p>")
        assert mod._sender is first

    def test_unconfigured_state_is_cached_as_false(self, unconfigured):
        assert mod._get_sender() is None
        assert mod._sender is False


class TestSendInvitationEmail:
    def test_sends_invitation_email(self, resend):
        assert send_invitation_email(
            to="new@example.com", org_name="Acme Corp", invite_token="tok-abc", invited_by="John",
        ) is True
        body = resend.bodies[0]
        assert body["to"] == ["new@example.com"]
        assert "Acme Corp" in body["subject"]
        assert "invite/tok-abc" in body["html"]
        assert "John" in body["html"]

    def test_uses_custom_base_url(self, resend):
        send_invitation_email(
            to="new@example.com", org_name="Acme", invite_token="tok-xyz", invited_by="Jane",
            base_url="https://app.noctusai.com",
        )
        assert "https://app.noctusai.com/invite/tok-xyz" in resend.bodies[0]["html"]

    def test_returns_false_when_not_configured(self, unconfigured):
        assert send_invitation_email(
            to="new@example.com", org_name="Acme", invite_token="tok", invited_by="Admin",
        ) is False


class TestSendWelcomeEmail:
    def test_sends_welcome_email(self, resend):
        assert send_welcome_email(to="user@example.com", user_name="Maria", org_name="StartupX") is True
        body = resend.bodies[0]
        assert "Maria" in body["subject"]
        assert "StartupX" in body["html"]

    def test_returns_false_when_not_configured(self, unconfigured):
        assert send_welcome_email("u@e.com", "User", "Org") is False


class TestSendBillingAlert:
    @pytest.mark.parametrize(
        "event_type,needle",
        [
            ("invoice.payment_failed", "Falha no pagamento"),
            ("customer.subscription.deleted", "cancelada"),
            ("customer.subscription.updated", "atualizada"),
            ("some.unknown.event", "Alerta de cobrança"),
        ],
    )
    def test_subject_per_event(self, resend, event_type, needle):
        assert send_billing_alert(to="admin@example.com", event_type=event_type, org_name="CorpZ") is True
        subject = resend.bodies[0]["subject"]
        assert needle in subject and "CorpZ" in subject

    def test_returns_false_when_not_configured(self, unconfigured):
        assert send_billing_alert("a@e.com", "invoice.payment_failed", "Org") is False


class TestSendOwnerBrief:
    def test_goes_through_the_same_channel(self, resend):
        assert send_owner_brief("owner@e.com", "Brief", "<p>x</p>") is True
        assert resend.bodies[0]["subject"] == "Brief"


def test_what_a_person_typed_is_text_never_markup(resend):
    send_invitation_email(to="a@x.com", org_name="<img src=x>", invite_token="t", invited_by="<a href=evil>")
    send_welcome_email(to="a@x.com", user_name="<b>", org_name="<i>")
    html = "".join(b["html"] for b in resend.bodies)
    assert "<img" not in html and "<a href=evil>" not in html and "<b>" not in html and "<i>" not in html


@pytest.mark.parametrize("status", [200, 500])
def test_the_address_never_reaches_the_logs(resend, caplog, status):
    resend.status = status
    with caplog.at_level("DEBUG", logger="app"):
        _send("pessoa@example.com", "Oi, Pessoa", "<p>pessoa</p>")
    assert "Failed" in caplog.text or "sent" in caplog.text
    assert "pessoa@example.com" not in caplog.text and "Oi, Pessoa" not in caplog.text
