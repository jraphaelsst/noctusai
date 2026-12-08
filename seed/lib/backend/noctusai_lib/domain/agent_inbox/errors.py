"""Agent-inbox errors. `AgentInboxError` is an `AppException` (pt-BR, stable `code`); the ledger exceptions are what the atomic RPCs raise."""
from __future__ import annotations

from noctusai_lib.domain._organ_common import OrganError, error_factories

MOTIVO_OBRIGATORIO = "motivo_obrigatorio"
LEASE_PERDIDA = "lease_perdida"
EXECUCAO_NAO_ENCONTRADA = "execucao_nao_encontrada"
EXECUCAO_JA_ENCERRADA = "execucao_ja_encerrada"
LIMITE_DE_TEMPORIZADORES = "limite_de_temporizadores"
TEMPORIZADOR_NAO_ENCONTRADO = "temporizador_nao_encontrado"
APROVACAO_NAO_ENCONTRADA = "aprovacao_nao_encontrada"
ENVIO_NAO_PERMITIDO = "envio_nao_permitido"
ORIGEM_EM_CONFLITO = "origem_em_conflito"
LIMITE_DE_SALTOS = "limite_de_saltos"
RASCUNHO_OBRIGATORIO = "rascunho_obrigatorio"


class AgentInboxError(OrganError):
    """An agent-inbox refusal carrying its stable machine `code`."""


invalid, conflict = error_factories(AgentInboxError)


class LeaseLost(Exception):
    """The run's lease is gone: a newer generation owns the inbox, the lease expired, or the run is not running. Stop working."""


class RunNotFound(Exception):
    """No run with that id in this org (a foreign org's run is indistinguishable from a missing one)."""


class RunAlreadyFinished(Exception):
    """The run already ended with a different outcome."""


class TimerCapReached(Exception):
    """The inbox already holds the maximum number of active timers."""


class TimerNotFound(Exception):
    """No such timer in this org."""


class ApprovalNotFound(Exception):
    """No such pending approval in this org."""


class SendNotAllowed(Exception):
    """A send was attempted in a run whose approval event is not an approved, in-time decision."""


class SwitchOff(SendNotAllowed):
    """The agent's switch is off at the moment of the decision: nothing was sent, and the run's events are released, not lost."""


class SourceConflict(Exception):
    """The same (agent, source, source_id) is already stored under ANOTHER subject: a source reusing an id is a bug to see, not a repeat."""


class HopLimitReached(Exception):
    """A timer set at the hop limit would only fire refused: it is refused when set, so the reminder is never silently lost."""


class LedgerInvalid(Exception):
    """The database refused the shape of a call (blank reason, missing draft, unknown outcome)."""


__all__ = [
    "APROVACAO_NAO_ENCONTRADA", "AgentInboxError", "ApprovalNotFound", "ENVIO_NAO_PERMITIDO", "EXECUCAO_JA_ENCERRADA",
    "EXECUCAO_NAO_ENCONTRADA", "LEASE_PERDIDA", "LIMITE_DE_TEMPORIZADORES", "LeaseLost", "LedgerInvalid", "MOTIVO_OBRIGATORIO",
    "RASCUNHO_OBRIGATORIO", "ORIGEM_EM_CONFLITO", "LIMITE_DE_SALTOS", "HopLimitReached", "SourceConflict", "RunAlreadyFinished", "RunNotFound", "SendNotAllowed", "SwitchOff", "TEMPORIZADOR_NAO_ENCONTRADO",
    "TimerCapReached", "TimerNotFound", "conflict", "invalid",
]
