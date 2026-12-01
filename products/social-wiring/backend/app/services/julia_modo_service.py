"""THE rule for when Julia may START (or re-open) a conversation -- one named rule, used by every SW-side direct sender.

Owner rule (2026-12-01). Julia's mode lives in agents (`modo_operacao`: `ligado | drenando | desligado`, plus the platform kill
`desligado_plataforma`):

  * `ligado`    -- answers the open conversations AND takes new leads;
  * `drenando`  -- answers ONLY the conversations that are already open; a new lead is ignored;
  * `desligado` -- answers nobody (and the platform kill is `desligado` for every org);
  * NO RETROACTIVE REPLIES -- whatever arrived while Julia was NOT `ligado` (a new lead during `drenando`, any message during
    `desligado`) is never answered later, when she is switched back to `ligado`. She answers only what arrives while she is in a
    mode that serves it.

Two sides, one table:

  * INBOUND (a lead writes first, or an open conversation): decided by agents on every turn --
    `products/agents/backend/app/channels/controles.py::decidir`. SW only transports: a turn agents refuses sends nothing and
    the batch is CLOSED (`julia_lead_turn_service.process_lead_batch` -> `close_run`), so it is never sent to agents again.
  * OUTBOUND-FIRST (SW speaks first, with no agents turn in between): the Meta lead-form opener, the portal opener (OLX /
    ImovelWeb / ZAP, including its deferred run) and the first-contact template sender. They ask agents for the LIVE status
    through this module, and ONLY `modo == "ligado"` and not platform-killed may start a conversation (`recusa_para_falar_primeiro`).
    `drenando` is NOT enough: a new lead is exactly what draining refuses. The regua's re-engagement TEMPLATE (no agents turn
    either) is held to the same rule (`recusa_para_falar_primeiro`): it re-speaks to a lead, it does not answer one.
    So is every other PUSH to a contact that no agents turn decides: the mass dispatch (`julia_disparos_service.disparar`), the owner
    request (`solicitar_proprietario`), the review ask (`julia_avaliacoes_service.executar_pedido`) and the visit notice to a lead
    (`julia_visitas_service.avisar_lead`) -- operator-triggered or not, a push needs a `ligado` Julia. Notices to the org's OWN team
    (report / alerts / own-team groups) and a message a person types in Conversas are not Julia talking to a contact: exempt.
    The keeper `tests/services/test_julia_envio_gate_keeper.py` classifies every send site against this rule.

FAIL CLOSED: no agents client, an unreadable status or an unknown mode is never "ligado" -> `agents_indisponivel` (nothing sent).

A lead that ARRIVES while Julia is not `ligado` ends there with a TERMINAL status (`julia_nao_ligada`, `motivo` = the mode -- or
`agents_indisponivel`): the openers never defer it, and a later delivery of the SAME lead (a retried event, a redrive) finds the
recorded refusal (`ja_recusado`) and is refused again, so it can never be greeted after she is switched back on. A lead deferred
for business hours (portal) re-reads the mode when the job fires: not `ligado` then = terminal, not sent.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Optional
from uuid import UUID

from app.clients.agents import AgentsClient
from app.services import julia_envio_gate, julia_eventos_service as eventos

logger = logging.getLogger(__name__)

MODO_LIGADO = "ligado"
MODO_DRENANDO = "drenando"
MODO_DESLIGADO = "desligado"
MODOS = (MODO_LIGADO, MODO_DRENANDO, MODO_DESLIGADO)

#: Terminal outcome of a lead that arrived while Julia was not `ligado` (`motivo` = `drenando` | `desligado` |
#: `desligado_plataforma` | `modo_desconhecido` | `recusada_antes`).
STATUS_NAO_LIGADA = "julia_nao_ligada"
#: Terminal outcome when agents' status could not be read (no client / transport error / not published): nothing is sent.
STATUS_AGENTS_INDISPONIVEL = "agents_indisponivel"
#: Every status a refusal can carry -- also what `ja_recusado` looks for.
STATUS_RECUSADOS = frozenset({STATUS_NAO_LIGADA, STATUS_AGENTS_INDISPONIVEL})

MOTIVO_PLATAFORMA = "desligado_plataforma"
MOTIVO_MODO_DESCONHECIDO = "modo_desconhecido"
#: The same lead was already refused while Julia was not on: it stays refused after she is switched back on.
MOTIVO_RECUSADA_ANTES = "recusada_antes"

#: How many of an org's newest events of one opener type `ja_recusado` reads (a redelivery is minutes/hours old).
_JANELA_LEITURA = 200


@dataclass(frozen=True)
class Recusa:
    """Why SW must not speak first: `status` is one of `STATUS_RECUSADOS`; `motivo` says which mode / failure."""

    status: str
    motivo: Optional[str] = None

    def as_dict(self) -> dict[str, Any]:
        return {"status": self.status, "motivo": self.motivo}


def recusa_do_status(st: Any) -> Optional[Recusa]:
    """The decision on an agents status object. None = may speak first: ONLY `ligado` and not platform-killed. `drenando` is
    refused too -- a new lead is exactly what draining turns away. The platform kill beats everything; an unknown / missing mode
    (an older agents build) is refused (fail closed)."""
    if getattr(st, "desligado_plataforma", None) is True:
        return Recusa(STATUS_NAO_LIGADA, MOTIVO_PLATAFORMA)
    modo = getattr(st, "modo", None)
    if modo == MODO_LIGADO:
        return None
    if modo in (MODO_DRENANDO, MODO_DESLIGADO):
        return Recusa(STATUS_NAO_LIGADA, modo)
    return Recusa(STATUS_NAO_LIGADA, MOTIVO_MODO_DESCONHECIDO)


async def recusa_para_falar_primeiro(agents: Optional[AgentsClient], agent_key: str) -> Optional[Recusa]:
    """May SW SPEAK FIRST on its own (a new lead's opener / first-contact template, a re-engagement TEMPLATE -- no agents turn
    in between)? None = yes (agents says `ligado`, read live, never cached); otherwise the `Recusa` to record. A re-engagement
    TURN in `drenando` is decided by agents per thread (`controles.decidir`); a template has no such decision, so it is held to
    the same `ligado`-only rule. Never raises."""
    if agents is None:
        logger.error("julia: no agents client -- cannot confirm Julia is on, nothing is sent first (key=%s)", agent_key)
        return Recusa(STATUS_AGENTS_INDISPONIVEL, "sem_cliente")
    try:
        st = await agents.agent_status(agent_key)
    except Exception as exc:  # noqa: BLE001 -- fail closed on ANY failure, named in the log
        logger.warning("julia: agents status unreadable (%s) key=%s -- nothing is sent first", type(exc).__name__, agent_key)
        return Recusa(STATUS_AGENTS_INDISPONIVEL, type(exc).__name__)
    return recusa_do_status(st)


async def recusa_da_conexao(
    agents: Optional[AgentsClient], client: Any, org_id: UUID | str, connection_id: Any,
) -> Optional[Recusa]:
    """`recusa_para_falar_primeiro` for a sender that holds only the org + the connection id (a job at fire time): reads the
    line's agent key (`whatsapp_connections.agente_leads_key`, default `julia`) and asks that agent's live status. A line that
    cannot be read is `agents_indisponivel` (fail closed) -- never "assume the default agent is on"."""
    from app.services.julia_agente_service import DEFAULT_AGENT_KEY

    if not connection_id:
        return Recusa(STATUS_AGENTS_INDISPONIVEL, "sem_conexao")
    try:
        rows = (
            client.table(julia_envio_gate.T_CONEXOES).select("agente_leads_key").eq("org_id", str(org_id))
            .eq("id", str(connection_id)).limit(1).execute().data or []
        )
    except Exception as exc:  # noqa: BLE001 -- fail closed on ANY failure, named in the log
        logger.warning("julia: connection unreadable (%s) org=%s -- nothing is sent", type(exc).__name__, org_id)
        return Recusa(STATUS_AGENTS_INDISPONIVEL, type(exc).__name__)
    if not rows:
        return Recusa(STATUS_AGENTS_INDISPONIVEL, "sem_conexao")
    return await recusa_para_falar_primeiro(agents, rows[0].get("agente_leads_key") or DEFAULT_AGENT_KEY)


def ja_recusado(client: Any, org_id: UUID | str, tipo_evento: str, origem_lead_id: Any) -> bool:
    """Was THIS lead already refused (`STATUS_RECUSADOS`) by an opener of event type `tipo_evento`? A redelivery of a lead that
    arrived while Julia was off must not be greeted after she is switched back on. Looks at the org's newest events of that type
    for `payload.origem_lead_id == origem_lead_id`. A lead without an id cannot be matched (False). Never raises: an unreadable
    history is reported by the caller's own flow (the mode check already passed), so it is logged and read as 'not refused'."""
    if origem_lead_id in (None, ""):
        return False
    try:
        rows = (
            client.table(eventos.TABLE).select("payload").eq("org_id", str(org_id)).eq("tipo", tipo_evento)
            .order("created_at", desc=True).limit(_JANELA_LEITURA).execute().data or []
        )
    except Exception as exc:  # noqa: BLE001 -- the live mode check already ran; this is the redelivery net only
        logger.error("julia: could not read the refused-lead history org=%s (%s)", org_id, type(exc).__name__)
        return False
    alvo = str(origem_lead_id)
    for r in rows:
        p = r.get("payload") or {}
        if str(p.get("origem_lead_id")) == alvo and p.get("status") in STATUS_RECUSADOS:
            return True
    return False


def registrar_bloqueio(
    client: Any, org_id: UUID | str, contato_id: Any, fluxo: str, recusa: Recusa, connection_id: Any = None,
) -> None:
    """The refuse-not-null record of a send held back by the mode where there is no opener event of its own (the regua
    template): WARNING log + one `envio_bloqueado` event. Never silent."""
    julia_envio_gate.registrar_bloqueio_opt_out(
        client, org_id, contato_id, fluxo, f"{recusa.status}:{recusa.motivo}", connection_id)


__all__ = [
    "MODOS", "MODO_DESLIGADO", "MODO_DRENANDO", "MODO_LIGADO", "MOTIVO_MODO_DESCONHECIDO", "MOTIVO_PLATAFORMA",
    "MOTIVO_RECUSADA_ANTES", "Recusa", "STATUS_AGENTS_INDISPONIVEL", "STATUS_NAO_LIGADA", "STATUS_RECUSADOS",
    "ja_recusado", "recusa_da_conexao", "recusa_do_status", "recusa_para_falar_primeiro", "registrar_bloqueio",
]
