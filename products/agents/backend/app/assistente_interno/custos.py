"""Bia's own monthly cost cap (CONTRACT §8.4): separate from Julia's budget, fails closed.

Before the model: the month's spend is read from the cost ledger. 100% stops the turn (``429 limite_mensal_bia``, no model
downgrade); 80% lets it run and tells the owner ONCE per month; a cap that cannot be read stops the turn
(``503 orcamento_nao_verificavel``) -- never a silent "go ahead". Every model call of the turn is booked after it ran."""
from __future__ import annotations

import asyncio
import logging
from typing import Any
from uuid import UUID

from app.assistente_interno.repositorio import BiaRepositorio, OrcamentoEstado
from app.notification_kinds import KIND_BIA_ORCAMENTO_AVISO, KIND_BIA_ORCAMENTO_ESTOURADO

logger = logging.getLogger(__name__)

__all__ = ["BiaRecusa", "checar_orcamento", "registrar_passo"]


class BiaRecusa(Exception):
    """A refusal BEFORE the first frame: a normal HTTP error ``{detail, code}`` (no stream is opened)."""

    def __init__(self, status: int, codigo: str, detalhe: str, headers: dict[str, str] | None = None) -> None:
        super().__init__(codigo)
        self.status, self.codigo, self.detalhe, self.headers = status, codigo, detalhe, headers


def _avisar_dono(sink: Any, org_id: UUID, kind: str, titulo: str, mensagem: str, estado: OrcamentoEstado) -> None:
    try:
        for uid in sink.platform_admin_ids():
            sink.send(uid, kind=kind, title=titulo, message=mensagem,
                      metadata={"custo_usd": estado.custo_usd, "teto_usd": estado.teto_usd, "pct": estado.pct}, org_id=org_id)
    except Exception:  # noqa: BLE001 -- the notice failing must not decide the turn; the cap itself already did
        logger.exception("agents.bia.orcamento.aviso_falhou org_id=%s kind=%s", org_id, kind)


async def checar_orcamento(repo: BiaRepositorio, org_id: UUID, teto_usd: float, sink: Any) -> OrcamentoEstado:
    try:
        estado = await asyncio.to_thread(repo.orcamento, org_id, teto_usd, 80)
    except Exception as exc:  # noqa: BLE001 -- unreadable ledger = unverifiable = refused
        logger.exception("agents.bia.orcamento.ilegivel org_id=%s", org_id)
        raise BiaRecusa(503, "orcamento_nao_verificavel", "Não foi possível verificar o limite de uso agora.") from exc
    if estado.estado == "estourado":
        if await asyncio.to_thread(repo.marcar_orcamento, org_id, "estouro", estado.custo_usd, estado.teto_usd) and sink is not None:
            _avisar_dono(sink, org_id, KIND_BIA_ORCAMENTO_ESTOURADO, "Bia parada: limite mensal atingido",
                         "A Bia chegou a 100% do limite mensal de custo e parou até o próximo mês.", estado)
        raise BiaRecusa(429, "limite_mensal_bia", "A Bia atingiu o limite de uso deste mês.")
    if estado.estado == "aviso":
        if await asyncio.to_thread(repo.marcar_orcamento, org_id, "aviso", estado.custo_usd, estado.teto_usd) and sink is not None:
            _avisar_dono(sink, org_id, KIND_BIA_ORCAMENTO_AVISO, "Bia chegou a 80% do limite mensal",
                         "A Bia já usou 80% do limite mensal de custo.", estado)
    return estado


async def registrar_passo(
    repo: BiaRepositorio, org_id: UUID, *, origem: str, correlation_id: str, chamada: int, passo: Any,
) -> None:
    """Book one model call. A call whose price is unknown books 0 and says so (never a made-up number)."""
    custo = passo.custo_usd
    if custo is None:
        logger.warning("agents.bia.custo_sem_preco modelo=%s", passo.modelo)
        custo = 0.0
    await asyncio.to_thread(
        repo.registrar_custo, org_id, origem, correlation_id, chamada, passo.modelo, passo.tokens_entrada,
        passo.tokens_saida, custo)
