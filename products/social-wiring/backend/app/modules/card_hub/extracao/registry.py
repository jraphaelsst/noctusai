"""THE one `tipo_documento -> extractor` interface (CONTRACT §7.4) -- Social Wiring's instance of the seed organ's
`ExtratorRegistry` (`noctusai_lib.domain.document_extraction`).

WHY. Every card document is read by `identidade_extracao_service.extrair_identidade`, which itself branches on the type
(ficha cadastral, pacto, Crednet, else the generic identity vision read). Three callers need to start "the extraction of this
document": the card upload route, the re-run route and the unattended sweep -- and the WhatsApp intake. They all call this
seam, so replacing one type's reader (the owner's next-phase goal: ONE rule-based parser per type) touches nothing else:

    extrator_para(tipo)  -> an async callable with `extrair_identidade`'s signature
    registrar(tipo, fn)  -> swap one type's extractor

A replacement extractor MUST honour the same contract as the default: never raise (record a terminal `extracao_status`),
stamp `processando`/terminal status on the document row, and return the outcome dict.

WHAT THIS ADDS OVER THE ORGAN (Social Wiring's two choices):
- the default reader and the "is it extractable" rule (`identidade_extracao_service`);
- every run goes through `executar_sob_orcamento`: attributed to the extraction feature in the central ledger and counted
  against the org's monthly extraction budget. Passing the limit only notifies the owner; paid reads are refused only while the
  org's spend cannot be read (the document then stays `pendente` with `orcamento_esgotado`). See `orcamento.py`.
"""
from __future__ import annotations

from typing import Any, Callable, Optional
from uuid import UUID

from noctusai_lib.domain.document_extraction import (
    ExtratorDocumento,
    ExtratorRegistry,
    TipoNaoExtraivel,
    executar_sob_orcamento,
)

from app.modules.card_hub.extracao import orcamento as _orcamento

__all__ = [
    "ExtratorDocumento",
    "TipoNaoExtraivel",
    "deve_extrair",
    "extrair",
    "extrator_para",
    "registrar",
]


async def _leitura_padrao(*args: Any, **kwargs: Any) -> dict:
    # Deferred import: `identidade_extracao_service` imports `card_hub.deps`
    # and (lazily) this package's callers; resolving it at call time keeps the
    # dependency one-way and lets the sweep inside that module use the registry.
    from app.modules.card_hub import identidade_extracao_service as svc

    return await svc.extrair_identidade(*args, **kwargs)


def _deve_extrair_padrao(tipo_documento: str) -> bool:
    from app.modules.card_hub import identidade_extracao_service as svc

    return svc.deve_extrair(tipo_documento)


_REGISTRY = ExtratorRegistry(padrao=_leitura_padrao, deve_extrair=_deve_extrair_padrao)
#: Per-type overrides. EMPTY today: every extractable type uses the default. (The registry's own dict -- one object.)
_REGISTRO = _REGISTRY.overrides


def deve_extrair(tipo_documento: str) -> bool:
    """Is there an extractor for this type? (the registry's own answer)"""
    return _REGISTRY.deve_extrair(tipo_documento)


def extrator_para(tipo_documento: str) -> ExtratorDocumento:
    """The extractor for one type. Raises `TipoNaoExtraivel` when there is none (e.g. `a_classificar`, `outro`) --
    callers gate on `deve_extrair` first."""
    return _REGISTRY.extrator_para(tipo_documento)


def registrar(tipo_documento: str, extrator: ExtratorDocumento) -> None:
    """Replace one type's extractor (next phase: a rule-based parser)."""
    _REGISTRY.registrar(tipo_documento, extrator)


async def extrair(
    tipo_documento: str,
    client: Any,
    storage: Any,
    org_id: UUID,
    cliente_id: UUID,
    documento_id: UUID,
    *,
    extractor_factory: Optional[Callable[[Optional[str], Optional[str]], Any]] = None,
    notification_service: Optional[Any] = None,
    cep_lookup: Optional[Any] = None,
) -> dict:
    """Run the registered extractor for `tipo_documento` on one stored document.

    `extractor_factory(org_id, tipo)` builds the LLM-reading extractor the default path needs; a parser-based replacement
    simply ignores it. The run is under the org's monthly extraction budget (see the module docstring)."""

    async def rodar() -> dict:
        return await _REGISTRY.extrair(
            tipo_documento, client, storage, org_id, cliente_id, documento_id,
            extractor_factory=extractor_factory,
            org_id=org_id,
            notification_service=notification_service,
            cep_lookup=cep_lookup,
        )

    return await executar_sob_orcamento(_orcamento.get_orcamento(), org_id, rodar)
