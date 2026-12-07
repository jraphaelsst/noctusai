"""Tell the team that a lead wrote to a conversation the team is attending, and the agent stayed silent on purpose.

The decision table (:func:`app.channels.controles.decidir`) says ``notificar_equipe`` when a lead writes to a thread handed
to the team while someone from it wrote inside the window. The agent does not answer; this module makes sure a person
does not miss it. Reuses the existing in-app notifier (:class:`app.notifications.NotificationSink`, the bell every
product shows). ONE notice per recipient per team message: a burst of lead messages after the same team message is one
notice (the dedup key carries the team message's time), and a new notice only follows a new team message. Best effort:
a lost notice is logged loudly and never changes the turn's answer. No personal data in the notice (counts / ids only).
"""
from __future__ import annotations

import logging
from typing import Any
from uuid import UUID

__all__ = ["KIND_AVISO_EQUIPE", "avisar_equipe", "chave_de_dedup", "destinatarios"]

logger = logging.getLogger(__name__)

KIND_AVISO_EQUIPE = "lead_escreveu_com_equipe"
#: How far back to look for the newest team message's author.
_JANELA_MENSAGENS = 200


def chave_de_dedup(thread_id: UUID, equipe_em: Any) -> str:
    return f"{KIND_AVISO_EQUIPE}:{thread_id}:{equipe_em.isoformat()}"


def _ultima_da_equipe(messages: Any, org_id: UUID, thread_id: UUID) -> Any | None:
    for rec in reversed(messages.list(org_id, thread_id, limite=_JANELA_MENSAGENS)):
        if rec.role == "humano":
            return rec
    return None


def destinatarios(sink: Any, org_id: UUID, ultima: Any) -> list[str]:
    """The person who wrote last when known (they are the one attending), else the org's owners / admins."""
    autor = getattr(ultima, "autor_user_id", None)
    if autor is not None:
        return [str(autor)]
    return list(sink.org_admin_ids(org_id))


def avisar_equipe(*, sink: Any, messages: Any, org_id: UUID, thread: Any, agent_key: str) -> int:
    """Send the notice; returns how many recipients were notified (0 = nobody / already told / a failure, logged)."""
    if sink is None:
        logger.error("agents.channel.aviso_equipe_sem_sink thread_id=%s", getattr(thread, "id", None))
        return 0
    try:
        ultima = _ultima_da_equipe(messages, org_id, thread.id)
        if ultima is None:  # cannot happen when the decision asked for it; never invent a notice
            logger.error("agents.channel.aviso_equipe_sem_mensagem_da_equipe thread_id=%s", thread.id)
            return 0
        chave = chave_de_dedup(thread.id, ultima.created_at)
        enviados = 0
        for destino in destinatarios(sink, org_id, ultima):
            if sink.already_sent(destino, chave):
                continue
            sink.send(
                destino, kind=KIND_AVISO_EQUIPE, title="O lead escreveu e a Julia não respondeu",
                message=(
                    "Um lead escreveu em uma conversa em que a equipe atendeu nas últimas 24 horas. "
                    "A Julia ficou em silêncio para não interromper o atendimento: veja e responda na conversa."),
                metadata={
                    "dedup_key": chave, "agent_key": agent_key, "org_id": str(org_id), "thread_id": str(thread.id),
                    "link": "/julia/conversas",
                },
                org_id=org_id,
            )
            enviados += 1
        return enviados
    except Exception:  # noqa: BLE001 -- a lost notice must be seen; the lead's message is stored regardless
        logger.exception("agents.channel.aviso_equipe_falhou thread_id=%s", getattr(thread, "id", None))
        return 0
