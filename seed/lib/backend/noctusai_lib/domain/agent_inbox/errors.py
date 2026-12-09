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
LEMBRETE_REPETIDO = "lembrete_repetido"
RASCUNHO_OBRIGATORIO = "rascunho_obrigatorio"


class AgentInboxError(OrganError):
    """An agent-inbox refusal carrying its stable machine `code`."""


invalid, conflict = error_factories(AgentInboxError)


class _LedgerRefusal(AgentInboxError):
    """What the atomic RPCs raise: an `AgentInboxError` (so an API layer renders it) that also names the database marker it came from."""

    CODE, MESSAGE, STATUS = "invalido", "Pedido inválido.", 422

    def __init__(self, text: str = "") -> None:
        super().__init__(self.CODE, self.MESSAGE, self.STATUS)
        self.ledger_text = text

    def __str__(self) -> str:
        return self.ledger_text or self.message


class LeaseLost(_LedgerRefusal):
    """The run's lease is gone: a newer generation owns the inbox, the lease expired, or the run is not running. Stop working."""

    CODE, MESSAGE, STATUS = LEASE_PERDIDA, "A execução perdeu a posse da caixa de entrada.", 409


class RunNotFound(_LedgerRefusal):
    """No run with that id in this org (a foreign org's run is indistinguishable from a missing one)."""

    CODE, MESSAGE, STATUS = EXECUCAO_NAO_ENCONTRADA, "Execução não encontrada.", 404


class RunAlreadyFinished(_LedgerRefusal):
    """The run already ended with a different outcome."""

    CODE, MESSAGE, STATUS = EXECUCAO_JA_ENCERRADA, "A execução já foi encerrada com outro resultado.", 409


class TimerCapReached(_LedgerRefusal):
    """The inbox already holds the maximum number of active timers."""

    CODE, MESSAGE, STATUS = LIMITE_DE_TEMPORIZADORES, "Limite de lembretes ativos atingido.", 409


class TimerNotFound(_LedgerRefusal):
    """No such timer in this org (or in this inbox)."""

    CODE, MESSAGE, STATUS = TEMPORIZADOR_NAO_ENCONTRADO, "Lembrete não encontrado.", 404


class ApprovalNotFound(_LedgerRefusal):
    """No such pending approval in this org."""

    CODE, MESSAGE, STATUS = APROVACAO_NAO_ENCONTRADA, "Aprovação não encontrada.", 404


class SendNotAllowed(_LedgerRefusal):
    """A send was attempted in a run whose approval event is not an approved, in-time decision, or the mode forbids it."""

    CODE, MESSAGE, STATUS = ENVIO_NAO_PERMITIDO, "O envio não é permitido neste momento.", 409


class SwitchOff(SendNotAllowed):
    """The agent's switch is off at the moment of the decision: nothing was sent, and the run's events are released, not lost."""

    CODE, MESSAGE, STATUS = "agente_desligado", "O agente está desligado.", 409


class SourceConflict(_LedgerRefusal):
    """The same (agent, source, source_id) is already stored under ANOTHER subject: a source reusing an id is a bug to see, not a repeat."""

    CODE, MESSAGE, STATUS = ORIGEM_EM_CONFLITO, "Esta origem já registrou este identificador para outro assunto.", 409


class TimerLabelReused(AgentInboxError):
    """A run set a second timer under a label it already used, with a different due time: a real second reminder must not be folded into
    the first one silently. Raised by the run's `RunContext` on EVERY attempt of the run (it sees the whole run; the ledger sees one call at a
    time and treats a repeat of a cause + label as a replay). A repeat with the SAME due time is the same timer."""

    def __init__(self) -> None:
        super().__init__(LEMBRETE_REPETIDO, "Este rótulo de lembrete já foi usado nesta execução com outro horário.", 409)


class HopLimitReached(_LedgerRefusal):
    """A timer set at the hop limit would only fire refused: it is refused when set, so the reminder is never silently lost."""

    CODE, MESSAGE, STATUS = LIMITE_DE_SALTOS, "O encadeamento de lembretes atingiu o limite de saltos.", 409


class PayloadTooLarge(_LedgerRefusal):
    """The event or timer payload is larger than `max_payload_bytes`."""

    CODE, MESSAGE, STATUS = "carga_grande_demais", "A carga do evento é grande demais.", 413


class PepperRequired(_LedgerRefusal):
    """The org has erased source ids and this call carried no host secret: nothing can be told apart (a host configuration error, not bad input)."""

    CODE, MESSAGE, STATUS = "tombstone_pepper_ausente", "Configure tombstone_pepper: esta organização já apagou dados.", 500


class LedgerInvalid(_LedgerRefusal):
    """The database refused the shape of a call (blank reason, missing draft, unknown outcome)."""


__all__ = [
    "APROVACAO_NAO_ENCONTRADA", "AgentInboxError", "ApprovalNotFound", "ENVIO_NAO_PERMITIDO", "EXECUCAO_JA_ENCERRADA",
    "EXECUCAO_NAO_ENCONTRADA", "LEASE_PERDIDA", "LIMITE_DE_TEMPORIZADORES", "LeaseLost", "LedgerInvalid", "PepperRequired", "MOTIVO_OBRIGATORIO",
    "RASCUNHO_OBRIGATORIO", "ORIGEM_EM_CONFLITO", "LIMITE_DE_SALTOS", "HopLimitReached", "PayloadTooLarge", "SourceConflict", "TimerLabelReused", "LEMBRETE_REPETIDO", "RunAlreadyFinished", "RunNotFound", "SendNotAllowed", "SwitchOff", "TEMPORIZADOR_NAO_ENCONTRADO",
    "TimerCapReached", "TimerNotFound", "conflict", "invalid",
]
