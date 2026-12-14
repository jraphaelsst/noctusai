"""Social Wiring's wiring of the seed's per-org monthly extraction budget (`noctusai_lib.domain.document_extraction`).

The organ owns the rules (thresholds, once-per-month owner notices; passing the limit notifies and never stops a read); this module only supplies the
product's collaborators:

- config + alert claims: `social_wiring.document_extraction_org_config` / `..._budget_alerts` (migration 415);
- spend: the central ledger `public.ai_usage` through the product's core client -- NOT a second meter;
- the owner notice: the declared notification kind `orcamento_extracao` (`app/services/notification_kinds.py`) through the
  owner line -- to the platform owner only, never to a customer.

Under pytest the organ's in-memory Fakes are used (the same posture the seed takes for every IO seam); a test that needs
different collaborators calls `configurar(...)`.
"""
from __future__ import annotations

import logging
from typing import Any, Optional

from noctusai_lib.api.audit import running_under_pytest
from noctusai_lib.domain.document_extraction import (
    InMemoryAlertStore,
    InMemoryConfigStore,
    InMemorySpendReader,
    LedgerSpendReader,
    OrcamentoExtracao,
    OwnerLineNotifier,
    RecordingNotifier,
    TableAlertStore,
    TableConfigStore,
)

from app.services import table_reads

logger = logging.getLogger(__name__)

PRODUCT = "social-wiring"
#: The owner notification kind (declared in `app/services/notification_kinds.py`).
KIND_AVISO = "orcamento_extracao"

_instancia: Optional[OrcamentoExtracao] = None


def configurar(orcamento: Optional[OrcamentoExtracao]) -> None:
    """Install (or, with None, clear) the process-wide budget. Tests and boot code use it."""
    global _instancia
    _instancia = orcamento


def _construir() -> OrcamentoExtracao:
    if running_under_pytest():
        return OrcamentoExtracao(
            config=InMemoryConfigStore(), spend=InMemorySpendReader(), alerts=InMemoryAlertStore(),
            notifier=RecordingNotifier(),
        )
    from app.dependencies import get_admin_client, get_core_client

    def tabela(nome: str) -> Any:
        return table_reads.table(get_admin_client(), nome)

    return OrcamentoExtracao(
        config=TableConfigStore(tabela),
        spend=LedgerSpendReader(get_core_client),
        alerts=TableAlertStore(tabela),
        notifier=OwnerLineNotifier(PRODUCT, KIND_AVISO),
    )


def get_orcamento() -> OrcamentoExtracao:
    """The process's budget, built on first use."""
    global _instancia
    if _instancia is None:
        _instancia = _construir()
    return _instancia


__all__ = ["KIND_AVISO", "PRODUCT", "configurar", "get_orcamento"]
