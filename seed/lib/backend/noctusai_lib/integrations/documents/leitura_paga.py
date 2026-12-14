"""Whether the CURRENT task may pay for a vision read -- the one switch behind a per-org extraction budget.

WHY A CONTEXT VARIABLE AND NOT A PARAMETER. A document is read by a ladder of rungs (PDF text layer -> vision), built deep
inside extractors that products construct through their own factories. Threading a boolean through every factory,
extractor and re-read path would touch each of them (and every product's wrapper); the budget decision is one per run and
belongs to the caller that started it. So the caller says it once for the block it runs, `DocumentTextLadder.ler` asks
before the first paid rung, and the free rung (the PDF text layer) never asks -- a budget refusal must not stop what costs
nothing. The organ refuses only when the org's spend cannot be read; passing the monthly limit just notifies the owner.

Default: allowed (nothing changes for a caller that never mentions it). The refusal is a VALUE, never an exception:
`ladder.ler` returns `("orcamento_esgotado", ...)` in `LeituraTexto.error`, which every extractor already turns into
`IdentityFields.error`, so a refused read is recorded like any other failed read instead of crashing a detached job.
"""
from __future__ import annotations

import contextlib
import contextvars
from typing import Iterator

__all__ = ["ERRO_ORCAMENTO_ESGOTADO", "MENSAGEM_ORCAMENTO_ESGOTADO", "leitura_paga_permitida", "sem_leitura_paga"]

#: The `error` code a refused paid read carries (stable: products persist it as the reason a document stays pending).
ERRO_ORCAMENTO_ESGOTADO = "orcamento_esgotado"
MENSAGEM_ORCAMENTO_ESGOTADO = "não foi possível conferir o gasto do mês com leitura de documentos; o documento aguarda para ser lido"

_PERMITIDA: contextvars.ContextVar[bool] = contextvars.ContextVar("noctusai_documents_leitura_paga", default=True)


def leitura_paga_permitida() -> bool:
    """May the current task call a paid (vision / LLM) rung? True unless an enclosing `sem_leitura_paga()` says no."""
    return _PERMITIDA.get()


@contextlib.contextmanager
def sem_leitura_paga() -> Iterator[None]:
    """Inside this block the document ladder serves only its free rungs (the PDF text layer)."""
    token = _PERMITIDA.set(False)
    try:
        yield
    finally:
        _PERMITIDA.reset(token)
