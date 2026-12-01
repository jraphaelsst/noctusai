"""skill-scout notices — a NoctusAI-internal notice: e-mail ONLY, from the platform no-reply sender (never WhatsApp,
never the bell — owner rule 2026-11-30 for every `interno` kind; it superseded the earlier WhatsApp-only choice).

Sent through the seed `notify_owner`: the switch on the Notificações page, the shared recipient list in core (each
person's `canais_interno`) and the send ledger all apply. The kind is declared in `app/notification_kinds.py`
(`audiencia=interno`, `canais=("email",)`).
"""
from __future__ import annotations

from typing import Any, Optional

from noctusai_lib.domain.notification_catalog import OwnerDispatch, notify_owner

from app.notification_kinds import KIND_SKILL_SCOUT_NOVO_SKILL, PRODUCT

_NOME_MAX = 120
_RESUMO_MAX = 400
_URL_MAX = 300


def _clip(value: Optional[str], limit: int) -> str:
    return " ".join((value or "").split())[:limit]


def montar_texto(*, nome: str, resumo: str, fonte_url: Optional[str]) -> str:
    linhas = ["🔎 skill-scout — skill nova encontrada", f"Skill: {_clip(nome, _NOME_MAX)}", f"Resumo: {_clip(resumo, _RESUMO_MAX)}"]
    if fonte_url:
        linhas.append(f"Fonte: {_clip(fonte_url, _URL_MAX)}")
    return "\n".join(linhas)


def avisar_novo_skill(
    *, nome: str, resumo: str, fonte_url: Optional[str], gate: Any = None, recipients: Any = None, transport: Any = None,
    email_transport: Any = None,
) -> OwnerDispatch:
    """One e-mail notice for one recommended skill. The seams (`gate`/`recipients`/`transport`/`email_transport`) are the
    seed's own."""
    return notify_owner(
        PRODUCT, KIND_SKILL_SCOUT_NOVO_SKILL, montar_texto(nome=nome, resumo=resumo, fonte_url=fonte_url),
        assunto=f"skill-scout: {_clip(nome, _NOME_MAX)}",
        gate=gate, recipients=recipients, transport=transport, email_transport=email_transport,
    )


__all__ = ["avisar_novo_skill", "montar_texto"]
