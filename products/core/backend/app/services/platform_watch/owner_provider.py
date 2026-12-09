"""The platform watch's provider: hands a released draft to the existing `notify_owner`, and nothing else.

There is NO recipient parameter anywhere in this module, so the provider cannot be pointed at a person. What `notify_owner` does with the
declared `interno` kind is to resolve the owner's own list and e-mail EVERY active recipient of that list that has an internal e-mail
(the channel is e-mail only, never WhatsApp). "Only the owner" therefore means "the people the owner put on that list", not one address.

Right before it sends, the provider asks again whether the product the alert is about is still awake: a product may be put to sleep
between the verdict and the delivery (a retry can come hours later). If that read fails, nothing is sent (`ProviderNotSent`, retried).
"""
from __future__ import annotations

from typing import Callable

from noctusai_lib.domain.agent_inbox import ProviderNotSent, ProviderRefused, ProviderUncertain, ResolvedSend
from noctusai_lib.domain.notification_catalog import notify_owner
from noctusai_lib.domain.notification_catalog.owner_line import REASON_NO_EMAIL_TRANSPORT, REASON_NOT_INSTALLED

from app.notification_kinds import KIND_VIGIA_PLATAFORMA, PRODUCT

# a failure that happened before any message could leave (no e-mail transport is installed counts: nothing was handed to anybody)
_BEFORE_SENDING = (REASON_NOT_INSTALLED, REASON_NO_EMAIL_TRANSPORT, "leitura falhou")


def make_owner_provider(notify: Callable[..., object] = notify_owner, asleep: Callable[[str], bool] = lambda product: False) -> Callable[[ResolvedSend, str], None]:
    def provider(send: ResolvedSend, idem_key: str) -> None:
        draft = send.draft or {}
        product = str(draft.get("produto") or "")
        try:
            gone = bool(product) and asleep(product)
        except Exception as exc:  # noqa: BLE001 -- nothing was sent: the outbox retries, never a guess
            raise ProviderNotSent("verificacao_falhou") from exc
        if gone:
            raise ProviderRefused("produto_adormecido")
        out = notify(PRODUCT, KIND_VIGIA_PLATAFORMA, str(draft.get("texto") or ""), assunto=str(draft.get("assunto") or "") or None)
        status = getattr(out, "status", "")
        if status in ("sent", "partial"):
            return
        if status in ("suppressed", "no_recipient"):
            raise ProviderRefused(f"notify_{status}")
        if status == "failed" and str(getattr(out, "reason", "") or "").startswith(_BEFORE_SENDING):
            raise ProviderNotSent("notify_not_sent")
        raise ProviderUncertain("notify_uncertain")
    return provider
