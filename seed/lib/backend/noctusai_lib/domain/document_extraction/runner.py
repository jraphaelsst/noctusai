"""Run ONE extraction under the org's budget, attributed to the extraction feature.

    resultado = await executar_sob_orcamento(orcamento, org_id, lambda: registry.extrair(...))

What it adds around the run, and nothing else:
- asks the budget first. Spending past the limit only notifies the owner, the run pays as usual. Only an UNREADABLE meter
  (`orcamento_indisponivel`) runs the SAME callable inside `sem_leitura_paga()` -- the free text layer still answers, no
  vision / LLM call is made (the ladder returns `orcamento_esgotado`, which the product's job runner records as pending);
- attributes every LLM call the run makes to `FEATURE_EXTRACAO` + the org, so the central ledger can answer "what did
  reading documents cost this org this month";
- re-checks (fresh) after the run, so the 100 % notice goes out right after the read that crossed it instead of at the next
  upload.

It never raises on the budget's account (`verificar` never raises; the post-run re-check is logged and swallowed); the
wrapped callable's own exceptions propagate unchanged.
"""
from __future__ import annotations

import logging
from typing import Any, Awaitable, Callable, Optional

from noctusai_lib.integrations.documents.leitura_paga import sem_leitura_paga
from noctusai_lib.integrations.llm.attribution import llm_usage_context

from .budget import FEATURE_EXTRACAO, OrcamentoExtracao

logger = logging.getLogger(__name__)

__all__ = ["executar_sob_orcamento"]


async def executar_sob_orcamento(
    orcamento: Optional[OrcamentoExtracao],
    org_id: Any,
    rodar: Callable[[], Awaitable[Any]],
) -> Any:
    """`orcamento=None` = no budget configured: the run is only attributed (a product that has not wired one is unchanged)."""
    org = str(org_id)
    with llm_usage_context(feature=FEATURE_EXTRACAO, org_id=org):
        if orcamento is None:
            return await rodar()
        veredito = await orcamento.verificar(org)
        if veredito.permitido:
            resultado = await rodar()
        else:
            logger.info("document_extraction: paid reads refused for org=%s (%s)", org, veredito.motivo)
            with sem_leitura_paga():
                resultado = await rodar()
        try:
            await orcamento.verificar(org, fresco=True)
        except Exception:  # noqa: BLE001 - the post-run check only fires notices; never fail the finished run
            logger.exception("document_extraction: post-run budget check failed org=%s", org)
        return resultado
