"""Atendimentos (services) of ONE lead conversation, derived from the participant event log.

A lead has ONE thread (uniqueness, idempotency and the LGPD erase stay as they are). Inside it the agent serves the
lead in numbered *atendimentos*: a service starts when the participant becomes ``ativo`` for the first time or is
reopened out of ``encerrado`` / ``concluido`` / ``transferido`` / a hand-off ``pausado``, and ends when the agent ends
it (``encerrado``), hands it to the team (``concluido`` / ``transferido`` / a hand-off pause) or a person takes the
line over. Nothing new is stored: ``agents.thread_participante_eventos`` already records every transition, and the
reopen event names the service (``novo_atendimento:<n>:<estado anterior>``).

Two questions answered here, both pure:

* :func:`entrega_a_equipe` -- is a ``pausado`` a HAND-OFF to the team (the agent handed over, the lead asked for a
  person, a person typed on the line) or a person's explicit pause (the toggle)? Told by recorded data only
  (``ator_tipo`` / ``motivo``), never by guessing.
* :func:`derivar_atendimentos` -- the numbered services with start, end, reason and who holds the conversation now.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Sequence
from uuid import UUID

__all__ = [
    "Atendimento",
    "JANELA_EQUIPE_PADRAO",
    "MOTIVO_ATENDENTE_ASSUMIU",
    "MOTIVO_NOVO_ATENDIMENTO",
    "MOTIVOS_PAUSA_DE_SEGURANCA",
    "ContextoAtendimento",
    "contexto_do_atendimento",
    "derivar_atendimentos",
    "entrega_a_equipe",
    "inicio_do_atendimento_atual",
    "ja_entregue",
    "motivo_do_reinicio",
    "numero_do_proximo",
]

#: Owner rule (2026-12-07): once the lead writes again after a hand-off, the agent stays silent while anyone from the
#: team wrote in the thread within this window; otherwise it opens a new service and answers. ONE place.
JANELA_EQUIPE_PADRAO = timedelta(hours=24)

#: The recorded ``motivo`` of the pause a person typing on the line causes (social-wiring's takeover).
MOTIVO_ATENDENTE_ASSUMIU = "atendente_assumiu"
#: A reopen event's ``motivo`` is ``novo_atendimento:<n>:<estado anterior>``.
MOTIVO_NOVO_ATENDIMENTO = "novo_atendimento"
#: Hand-offs the agent made for the platform's own protection: not "a service handed to the team", so they never
#: reopen on their own clock (a person lifts them).
MOTIVOS_PAUSA_DE_SEGURANCA = frozenset({"seguranca"})

#: States a service can be reopened out of (the event's ``de``).
_ESTADOS_DE_FIM = ("encerrado", "concluido", "transferido")


def _get(ev: Any, nome: str) -> Any:
    return ev.get(nome) if isinstance(ev, dict) else getattr(ev, nome, None)


def entrega_a_equipe(ator_tipo: str | None, motivo: str | None) -> bool:
    """A ``pausado`` that is a hand-off to the team: the AGENT paused itself (a hand-off note, the lead asking for a
    person) or a person took the line over (``atendente_assumiu``). Everything else -- a person's toggle (``usuario``
    + any other motivo), a token, the system -- is an explicit pause and stays silent. A platform-protection hand-off
    (``seguranca``) is not handed to the team either."""
    if motivo == MOTIVO_ATENDENTE_ASSUMIU:
        return True
    return ator_tipo == "agente" and (motivo or "") not in MOTIVOS_PAUSA_DE_SEGURANCA


def motivo_do_reinicio(numero: int, estado_anterior: str) -> str:
    """The reopen event's ``motivo``: names the NEW service and why it opened (how the previous one ended)."""
    return f"{MOTIVO_NOVO_ATENDIMENTO}:{numero}:{estado_anterior}"


def _e_inicio(ev: Any) -> bool:
    de, para, motivo = _get(ev, "de"), _get(ev, "para"), _get(ev, "motivo") or ""
    if para != "ativo":
        return False
    if de is None or de in _ESTADOS_DE_FIM:
        return True
    return de == "pausado" and motivo.startswith(MOTIVO_NOVO_ATENDIMENTO + ":")


def _e_fim(ev: Any) -> bool:
    para = _get(ev, "para")
    if para in _ESTADOS_DE_FIM:
        return True
    return para == "pausado" and entrega_a_equipe(_get(ev, "ator_tipo"), _get(ev, "motivo"))


def ja_entregue(eventos: Sequence[Any], agent_id: UUID | None = None) -> bool:
    """Was this conversation EVER handed to the team (concluded, transferred, a hand-off pause), in any service?"""
    return any(_e_fim(e) and _get(e, "para") != "encerrado" for e in _ordenados(eventos, agent_id))


@dataclass(frozen=True)
class Atendimento:
    numero: int
    inicio: datetime
    #: ``None`` while the service is open.
    fim: datetime | None
    #: How it opened: ``novo_lead`` / the previous state (``encerrado`` ...) it was reopened out of.
    abertura: str
    #: How it ended: the recorded motivo (``qualificacao_concluida``, ``pedido_humano``, ``atendente_assumiu``,
    #: ``inatividade`` ...) and the state it ended in. ``None`` while open.
    motivo_fim: str | None = None
    estado_fim: str | None = None

    def para_dict(self) -> dict[str, Any]:
        return {
            "numero": self.numero, "inicio": self.inicio.isoformat(),
            "fim": self.fim.isoformat() if self.fim is not None else None,
            "abertura": self.abertura, "motivo_fim": self.motivo_fim, "estado_fim": self.estado_fim,
        }


def _ordenados(eventos: Sequence[Any], agent_id: UUID | None) -> list[Any]:
    proprios = [e for e in eventos if agent_id is None or _get(e, "agent_id") == agent_id]
    return sorted(proprios, key=lambda e: _get(e, "created_at"))


def derivar_atendimentos(eventos: Sequence[Any], agent_id: UUID | None = None) -> list[Atendimento]:
    """The numbered services of one agent in one thread, oldest first. ``eventos`` are the participant events (any
    object / mapping with ``de``, ``para``, ``motivo``, ``ator_tipo``, ``created_at``, ``agent_id``)."""
    out: list[Atendimento] = []
    aberto: dict[str, Any] | None = None
    for ev in _ordenados(eventos, agent_id):
        retomada_apos_entrega = (
            aberto is None and _get(ev, "para") == "ativo" and _get(ev, "de") == "pausado")
        if _e_inicio(ev) or retomada_apos_entrega:
            if aberto is not None:  # a reopen with no recorded end (an old row): close it where the next one opens
                out.append(Atendimento(
                    aberto["numero"], aberto["inicio"], _get(ev, "created_at"), aberto["abertura"],
                    motivo_fim=None, estado_fim=None))
            de = _get(ev, "de")
            aberto = {
                "numero": len(out) + 1, "inicio": _get(ev, "created_at"),
                "abertura": "novo_lead" if de is None else str(de),
            }
        elif aberto is not None and _e_fim(ev):
            out.append(Atendimento(
                aberto["numero"], aberto["inicio"], _get(ev, "created_at"), aberto["abertura"],
                motivo_fim=_get(ev, "motivo"), estado_fim=_get(ev, "para")))
            aberto = None
    if aberto is not None:
        out.append(Atendimento(aberto["numero"], aberto["inicio"], None, aberto["abertura"]))
    return out


def numero_do_proximo(eventos: Sequence[Any], agent_id: UUID | None = None) -> int:
    """The number the NEXT reopen would carry (services so far + 1)."""
    return len(derivar_atendimentos(eventos, agent_id)) + 1


def inicio_do_atendimento_atual(eventos: Sequence[Any], agent_id: UUID | None = None) -> datetime | None:
    """When the newest service started (``None`` = the agent never served the thread)."""
    atendimentos = derivar_atendimentos(eventos, agent_id)
    return atendimentos[-1].inicio if atendimentos else None


@dataclass(frozen=True)
class ContextoAtendimento:
    """Where the turn stands in the lead's services: the current one and the one before it."""

    atual: Atendimento | None
    anterior: Atendimento | None

    @property
    def novo(self) -> bool:
        """The turn answers a lead who was served before and whose previous service ended."""
        return self.atual is not None and self.anterior is not None


def contexto_do_atendimento(eventos: Sequence[Any], agent_id: UUID | None = None) -> ContextoAtendimento:
    todos = derivar_atendimentos(eventos, agent_id)
    return ContextoAtendimento(
        atual=todos[-1] if todos else None, anterior=todos[-2] if len(todos) > 1 else None)
