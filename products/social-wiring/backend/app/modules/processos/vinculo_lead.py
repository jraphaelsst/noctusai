"""Every proposal is born from a lead (owner 2026-12-11/12: "a proposta deve vir de visitas de imóveis que aconteceram"; one client may have several
proposals at the same time). The create command NAMES the lead's case (`caso_id`) and the link is written IN the processo's first event
(`proposta_registrada.caso_id`): one append, one transaction -- a processo can no longer exist without its lead.

Before that append the lead's own rule is asked (`pre_venda.domain.decidir("registrar_proposta")`: the case is open, the credit of a financed
sale was approved, the same processo is never linked twice), so a refused link never leaves a processo behind. After it, the lead's timeline
(`pre_venda_caso`) mirrors the link with its `proposta_vinculada` event, whose event id derives from the processo's first event id: a retried
create (same Idempotency-Key, the processo append comes back `replayed`) repeats it harmlessly until it lands. The source of truth of the link
is the processo's own first event; the mirror is how the lead's screen and its column move.
"""
from __future__ import annotations

import logging
import uuid
from datetime import datetime
from typing import Any, Callable, Optional

from noctusai_lib.domain.event_store import NewEvent
from noctusai_lib.domain.real_estate import processo_venda as pack

from app.modules.pre_venda import catalogo as cat_pv
from app.modules.pre_venda import domain as dom_pv

from .errors import DomainError, invalid

logger = logging.getLogger(__name__)

TENTATIVAS = 3


def forma_do_lead(forma: Optional[str]) -> str:
    """The lead's two-way form of payment from the processo's modality: a bank financing (`financiado`/`fgts`) asks for credit, anything else does not."""
    return "financiado" if forma in pack.MODALIDADES_FINANCIAMENTO else "a_vista"


class VinculoDoLead:
    """The lead side of a new proposal, over the SAME event store as the processo (both streams live in the product's schema)."""

    def __init__(self, store: Any, config_versao: Callable[[str], int]) -> None:
        self.store, self.config_versao = store, config_versao

    def carregar(self, org_id: str, caso_id: str) -> dom_pv.Caso:
        return dom_pv.fold(org_id, caso_id, self.store.load(org_id, cat_pv.STREAM, caso_id).events)

    def _decidir(self, org_id: str, caso: dom_pv.Caso, processo_id: str, forma: Optional[str], agora: datetime, chave: str) -> list[tuple[str, dict[str, Any]]]:
        ctx = dom_pv.Ctx(agora=agora, config_versao=self.config_versao(org_id), comando_id=chave)
        return dom_pv.decidir("registrar_proposta", {"processo_id": processo_id, "forma_pagamento": forma_do_lead(forma)}, caso, ctx).eventos

    def exige(self, org_id: str, caso_id: str, processo_id: str, forma: Optional[str], agora: datetime, chave: str) -> dom_pv.Caso:
        """The lead may take this proposal: refuses (422 `lead_invalido`, 409 `transicao_invalida` / `credito_nao_aprovado`) BEFORE the processo exists.
        A case that already lists this processo (a retried create) is accepted as is."""
        caso = self.carregar(org_id, caso_id)
        if not caso.existe:
            raise invalid("lead_invalido")
        if processo_id not in caso.processos:
            self._decidir(org_id, caso, processo_id, forma, agora, chave)
        return caso

    def espelhar(self, org_id: str, caso_id: str, processo_id: str, forma: Optional[str], agora: datetime, chave: str, primeiro_evento_id: str,
                 actor_id: str) -> None:
        """Append the lead's `proposta_vinculada` (idempotent: its id derives from the processo's first event). A case that moved meanwhile is
        re-read and decided again; a refusal is an ERROR + 503 (the caller retries with the same key: the processo append replays)."""
        meta = {"actor_id": actor_id, "actor_kind": "user", "correlation_id": chave, "causation_id": primeiro_evento_id}
        for _ in range(TENTATIVAS):
            caso = self.carregar(org_id, caso_id)
            if processo_id in caso.processos:
                return
            eventos = [NewEvent(t, d, event_id=str(uuid.uuid5(uuid.UUID(primeiro_evento_id), f"lead{i}")), metadata=meta, occurred_at=agora.isoformat())
                       for i, (t, d) in enumerate(self._decidir(org_id, caso, processo_id, forma, agora, chave))]
            out = self.store.append(org_id, cat_pv.STREAM, caso_id, eventos, expected_version=caso.versao)
            if out.status in ("ok", "replayed"):
                return
            if out.status != "conflict":
                break
        logger.error("processos: lead link of processo %s not mirrored on case %s (org %s)", processo_id, caso_id, org_id)
        raise DomainError(503, "servico_indisponivel")
