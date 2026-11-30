"""Delivery channels (Protocol + Fake + Real + factory, `KB § PATTERNS/backend/seed-fake-real-adapter.md`).

A channel delivers ONE composed message to ONE address and either returns or raises `EnvioFalhou(motivo, permanente=...)`.
`motivo` is a short machine reason -- never a phone number, an email address or message text (they end up in the event log).

* `WahaWhatsAppChannel` -- through the ORG'S OWN WAHA line (`client_for_org(org_id)` returns a seed WAHA client bound to it:
  the host decides which line; social-wiring passes Julia's line). The client paces every call through
  `rate_limit` ("whatsapp" bucket) and enforces the line's send policy.
* `DigestEmailChannel` -- the seed email integration (`integrations.email.send_to_one`: Resend/SMTP, org credential chain).
  An unconfigured transport answers dry-run, which is a PERMANENT failure here (nothing was delivered).
"""
from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Mapping, Optional, Protocol, runtime_checkable

from noctusai_lib.primitives.phone import is_valid_phone

from .errors import EnvioFalhou
from .types import CANAL_EMAIL, CANAL_WHATSAPP, Mensagem

logger = logging.getLogger(__name__)


@runtime_checkable
class Channel(Protocol):
    canal: str

    async def enviar(self, org_id: str, endereco: str, mensagem: Mensagem) -> None: ...


@dataclass
class FakeChannel:
    """Records deliveries in `enviados`; an address in `falhas` raises `EnvioFalhou(falhas[addr])` (permanent when the
    address is also in `permanentes`)."""

    canal: str
    enviados: list[tuple[str, str, Mensagem]] = field(default_factory=list)
    falhas: dict[str, str] = field(default_factory=dict)
    permanentes: set[str] = field(default_factory=set)

    async def enviar(self, org_id: str, endereco: str, mensagem: Mensagem) -> None:
        if endereco in self.falhas:
            raise EnvioFalhou(self.falhas[endereco], permanente=endereco in self.permanentes)
        self.enviados.append((str(org_id), endereco, mensagem))


class WahaWhatsAppChannel:
    """WhatsApp over the org's own WAHA line. `client_for_org(org_id)` may raise (no line / ambiguous line): that is a
    retryable failure named by the exception's `motivo` (or its class) -- the line may be connected before the next try."""

    canal = CANAL_WHATSAPP

    def __init__(self, client_for_org: Callable[[str], Any]) -> None:
        self._client_for_org = client_for_org

    async def enviar(self, org_id: str, endereco: str, mensagem: Mensagem) -> None:
        if not is_valid_phone(endereco):
            raise EnvioFalhou("numero_invalido", permanente=True)
        try:
            client = await asyncio.to_thread(self._client_for_org, str(org_id))
        except Exception as exc:  # noqa: BLE001 - named, retryable (a line may be paired before the next attempt)
            raise EnvioFalhou(f"linha_indisponivel:{getattr(exc, 'motivo', None) or type(exc).__name__}") from exc
        try:
            await client.send_text_to_phone(endereco, mensagem.texto)
        except Exception as exc:  # noqa: BLE001 - the vendor message may carry the number: only the class is kept
            raise EnvioFalhou(f"waha:{type(exc).__name__}") from exc


EmailSend = Callable[..., Awaitable[Mapping[str, Any]]]


async def _send_to_one(*, org_id: str, to: str, assunto: str, texto: str, html: Optional[str]) -> Mapping[str, Any]:
    from noctusai_lib.integrations.email import Digest, send_to_one  # local: keeps the organ importable without email deps

    return await send_to_one(Digest(subject=assunto, text=texto, html=html or texto), recipient=to, org_id=org_id,
                             log_prefix="NOTIFICACOES")


class DigestEmailChannel:
    """Email through the seed email integration. `send` is the DI seam (default: `send_to_one`)."""

    canal = CANAL_EMAIL

    def __init__(self, send: Optional[EmailSend] = None) -> None:
        self._send = send or _send_to_one

    async def enviar(self, org_id: str, endereco: str, mensagem: Mensagem) -> None:
        if "@" not in (endereco or ""):
            raise EnvioFalhou("email_invalido", permanente=True)
        try:
            result = await self._send(org_id=str(org_id), to=endereco, assunto=mensagem.assunto or "Aviso",
                                      texto=mensagem.texto, html=mensagem.html)
        except Exception as exc:  # noqa: BLE001 - send_to_one never raises; anything here is transport-level, retryable
            raise EnvioFalhou(f"email:{type(exc).__name__}") from exc
        if result.get("sent"):
            return
        if result.get("dry_run"):
            raise EnvioFalhou("email_nao_configurado", permanente=True)
        raise EnvioFalhou("email_falhou")


def make_channels(
    *, use_fake: bool = False, whatsapp_client_for_org: Optional[Callable[[str], Any]] = None,
    email_send: Optional[EmailSend] = None,
) -> dict[str, Channel]:
    """Fakes (`use_fake=True`) or the Real channels. A Real WhatsApp channel needs the host's line resolver -- no resolver
    means no WhatsApp channel (the dispatcher records `canal_indisponivel`), never a silent Fake."""
    if use_fake:
        return {CANAL_WHATSAPP: FakeChannel(CANAL_WHATSAPP), CANAL_EMAIL: FakeChannel(CANAL_EMAIL)}
    channels: dict[str, Channel] = {CANAL_EMAIL: DigestEmailChannel(email_send)}
    if whatsapp_client_for_org is not None:
        channels[CANAL_WHATSAPP] = WahaWhatsAppChannel(whatsapp_client_for_org)
    else:
        logger.error("notification channels: no WhatsApp line resolver -- WhatsApp deliveries will fail as canal_indisponivel")
    return channels


__all__ = ["Channel", "DigestEmailChannel", "EmailSend", "FakeChannel", "WahaWhatsAppChannel", "make_channels"]
