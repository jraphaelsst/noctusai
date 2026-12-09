"""The platform watch's provider: hands a released draft to the existing `notify_owner`, and nothing else.

There is NO recipient parameter anywhere in this module: `notify_owner` resolves the owner's own list and, for the declared `interno`
kind, sends e-mail only. The provider cannot be pointed at anyone.
"""
from __future__ import annotations

from typing import Callable

from noctusai_lib.domain.agent_inbox import ProviderNotSent, ProviderRefused, ProviderUncertain, ResolvedSend
from noctusai_lib.domain.notification_catalog import notify_owner
from noctusai_lib.domain.notification_catalog.owner_line import REASON_NOT_INSTALLED

from app.notification_kinds import KIND_VIGIA_PLATAFORMA, PRODUCT

_BEFORE_SENDING = (REASON_NOT_INSTALLED, "leitura falhou")  # a failure that happened before any message could leave


def make_owner_provider(notify: Callable[..., object] = notify_owner) -> Callable[[ResolvedSend, str], None]:
    def provider(send: ResolvedSend, idem_key: str) -> None:
        draft = send.draft or {}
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
