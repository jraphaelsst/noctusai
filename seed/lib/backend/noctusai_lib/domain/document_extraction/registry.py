"""The ONE `tipo_documento -> extractor` seam.

Several callers start "the extraction of this document" (the upload route, the manual re-run route, the unattended sweep,
the WhatsApp intake). They must call a single seam instead of an extractor by name, so that replacing one type's reader
(an LLM read -> a rule-based parser, the next-phase move) touches nothing else. An `ExtratorRegistry` is that seam:

    reg = ExtratorRegistry(padrao=leitura_padrao, deve_extrair=product_says_extractable)
    reg.extrator_para(tipo)      # callable, or TipoNaoExtraivel
    reg.registrar(tipo, fn)      # per-type override

A replacement MUST honour the default's contract: never raise (record a terminal status), stamp `processando` / the terminal
status on the document row, and return the outcome dict. The registry runs it, it does not wrap it.

A product holds ONE instance (module level); a second consumer (another document table) builds its own with its own
`deve_extrair`. `overrides` is exposed (not copied) so a test can restore it deterministically.
"""
from __future__ import annotations

from typing import Any, Awaitable, Callable, Optional

__all__ = ["ExtratorDocumento", "ExtratorRegistry", "TipoNaoExtraivel"]

#: `(client, storage, org_id, owner_id, documento_id, *, extractor=, ...) -> dict` -- the product's shape.
ExtratorDocumento = Callable[..., Awaitable[dict]]


class TipoNaoExtraivel(ValueError):
    """No extractor is defined for this `tipo_documento`."""


class ExtratorRegistry:
    def __init__(
        self,
        *,
        padrao: ExtratorDocumento,
        deve_extrair: Callable[[str], bool],
    ) -> None:
        self._padrao = padrao
        self._padrao_deve_extrair = deve_extrair
        self.overrides: dict[str, ExtratorDocumento] = {}

    def deve_extrair(self, tipo_documento: str) -> bool:
        """Is there an extractor for this type? (the registry's own answer: an override, or the product's default rule)"""
        return tipo_documento in self.overrides or self._padrao_deve_extrair(tipo_documento)

    def extrator_para(self, tipo_documento: str) -> ExtratorDocumento:
        if tipo_documento in self.overrides:
            return self.overrides[tipo_documento]
        if self._padrao_deve_extrair(tipo_documento):
            return self._padrao
        raise TipoNaoExtraivel(tipo_documento)

    def registrar(self, tipo_documento: str, extrator: ExtratorDocumento) -> None:
        self.overrides[tipo_documento] = extrator

    async def extrair(
        self,
        tipo_documento: str,
        *args: Any,
        extractor_factory: Optional[Callable[[Optional[str], Optional[str]], Any]] = None,
        org_id: Any = None,
        **kwargs: Any,
    ) -> dict:
        """Run the registered extractor. `extractor_factory(org_id, tipo)` builds the LLM-reading extractor the default
        path needs; a parser-based replacement simply ignores it. `args` are the product's positional ids."""
        fn = self.extrator_para(tipo_documento)
        extractor = extractor_factory(str(org_id), tipo_documento) if extractor_factory else None
        return await fn(*args, extractor=extractor, **kwargs)
