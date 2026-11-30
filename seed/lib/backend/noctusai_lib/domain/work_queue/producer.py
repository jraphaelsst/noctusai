"""The producer hook: how OTHER modules and agents put work on the queue (`criar_demanda`), plus the level-4 periodic emitter.

Producers (Julia, automations, integrations, process agents, a routine) never build rows or call RPCs: they call
`criar_demanda(service, org_id, ...)`. Pass `chave_origem` whenever the producer can be retried (a webhook id, a message
id, `periodico:<rotina>:<periodo>`) -- the same key in the same org never creates a second demand (the call answers the
existing one and runs no assignment again).

    from noctusai_lib.domain.work_queue import Principal, criar_demanda

    criar_demanda(svc, org_id, origem="whatsapp", solicitante_tipo="cliente", descricao="Cliente pediu 2ª via do boleto",
                  frente="sistemas_controle", nivel=2, ator=Principal("agent", "julia"), chave_origem=f"waha:{msg_id}")

Level 4 (periodic) demands come from a schedule: a routine / scheduler job calls `emitir_periodica(svc, org_id, spec)`
once per period; the period is part of the key, so a job that fires twice in a period still yields ONE demand.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Optional

from .service import Principal, WorkQueueService
from .types import NIVEL_PERIODICO, SLUG_RE


def criar_demanda(
    service: WorkQueueService,
    org_id: str,
    *,
    origem: str,
    solicitante_tipo: str,
    descricao: str,
    frente: str,
    nivel: int,
    ator: Principal,
    solicitante_ref: Optional[str] = None,
    assunto_tipo: str = "outro",
    assunto_ref: Optional[str] = None,
    proxima_acao: Optional[str] = None,
    prazo: Optional[datetime] = None,
    entrada_em: Optional[datetime] = None,
    chave_origem: Optional[str] = None,
    responsavel: Optional[Principal] = None,
) -> dict:
    """Put one demand on the queue (`criada`, then `atribuida` when `responsavel` is given or the resolver picks one).

    Refusals raise `WorkQueueError` (422 bad input); a repeated `chave_origem` returns the existing demand unchanged."""
    dados: dict[str, Any] = {
        "origem": origem, "solicitante_tipo": solicitante_tipo, "solicitante_ref": solicitante_ref, "assunto_tipo": assunto_tipo,
        "assunto_ref": assunto_ref, "descricao": descricao, "frente": frente, "nivel": nivel, "proxima_acao": proxima_acao,
        "prazo": prazo, "entrada_em": entrada_em, "chave_origem": chave_origem,
    }
    return service.criar(org_id, dados, ator=ator, responsavel=responsavel)


@dataclass(frozen=True)
class PeriodicDemand:
    """A recurring level-4 demand: `chave` names it (stable, lowercase identifier), the rest is the demand to create."""

    chave: str
    descricao: str
    frente: str
    solicitante_tipo: str = "interno"
    assunto_tipo: str = "outro"
    assunto_ref: Optional[str] = None
    responsavel: Optional[Principal] = None

    def __post_init__(self) -> None:
        if not SLUG_RE.match(self.chave or ""):
            raise ValueError(f"PeriodicDemand.chave must be a lowercase identifier, got {self.chave!r}")


def emitir_periodica(
    service: WorkQueueService, org_id: str, spec: PeriodicDemand, *, periodo: Optional[str] = None, quando: Optional[datetime] = None
) -> dict:
    """Create this period's occurrence of `spec` (idempotent per period). `periodo` defaults to the LOCAL date of `quando`."""
    when = quando or datetime.now(timezone.utc)
    period = periodo or service.dia_local(when).isoformat()
    return criar_demanda(
        service, org_id, origem="sistema", solicitante_tipo=spec.solicitante_tipo, descricao=spec.descricao, frente=spec.frente,
        nivel=NIVEL_PERIODICO, ator=Principal.sistema("rotina"), assunto_tipo=spec.assunto_tipo, assunto_ref=spec.assunto_ref,
        entrada_em=when, chave_origem=f"periodico:{spec.chave}:{period}", responsavel=spec.responsavel,
    )


__all__ = ["PeriodicDemand", "criar_demanda", "emitir_periodica"]
