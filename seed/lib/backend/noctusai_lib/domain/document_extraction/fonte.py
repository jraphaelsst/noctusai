"""The `Fonte` catalog seam -- one `tipo_documento`'s extraction contract, declared by the PRODUCT.

The seed owns the SHAPE (so every consumer's catalog is queryable the same way: which types are extractable, which need
every page, which fields a type claims); each product keeps its own ROWS (`social_wiring` declares ~20 types). `dominio`
and `entradas` are plain strings here -- a product narrows them with its own `Literal`s -- so the organ never learns a
product's vocabulary.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Mapping

__all__ = ["Fonte", "catalogo_por_tipo", "tipos_extraiveis", "tipos_leitura_integral"]


@dataclass(frozen=True)
class Fonte:
    """One `tipo_documento`'s extraction contract.

    `campos` is the canonical (seed-vocabulary) field set the product ACTUALLY claims from this type -- it may be narrower
    than what the extractor can read. It is empty for a type with no seed-typed capability behind it; `estrutura_extraivel`
    names that leg instead.
    """

    tipo_documento: str
    #: Which family of documents the type belongs to in the product (e.g. `cliente`, `imovel`).
    dominio: str
    #: Where an instance of the type can come from (e.g. `upload`, `whatsapp`, `feed`).
    entradas: frozenset[str]
    #: Dotted `module.attr` path to the function that reads this type.
    extrator: str
    #: The `<campo>_origem` values this type's readings write.
    origens: frozenset[str]
    #: Canonical fields claimed from this type.
    campos: frozenset[str] = field(default_factory=frozenset)
    #: The vision rung must read EVERY page (a certidao's averbacao can reverse the answer printed on page 1).
    leitura_integral: bool = False
    #: Fields claimed from this type that no seed capability covers (a feed, not a document).
    campos_sem_capacidade: frozenset[str] = field(default_factory=frozenset)
    #: Gets the product's structured read in addition to the field read.
    estrutura_extraivel: bool = False


def catalogo_por_tipo(fontes: Iterable[Fonte]) -> Mapping[str, Fonte]:
    """`tipo_documento -> Fonte`; a duplicated type is a programming error, never a silent last-one-wins."""
    out: dict[str, Fonte] = {}
    for f in fontes:
        if f.tipo_documento in out:
            raise ValueError(f"tipo_documento duplicado no catalogo: {f.tipo_documento!r}")
        out[f.tipo_documento] = f
    return out


def tipos_extraiveis(fontes: Iterable[Fonte], *, dominio: str | None = None) -> frozenset[str]:
    return frozenset(f.tipo_documento for f in fontes if dominio is None or f.dominio == dominio)


def tipos_leitura_integral(fontes: Iterable[Fonte], *, dominio: str | None = None) -> frozenset[str]:
    return frozenset(f.tipo_documento for f in fontes if f.leitura_integral and (dominio is None or f.dominio == dominio))
