"""Fingerprint + skip-if-unchanged for PAID provider work.

The rule (owner, 2026-12-09): never pay twice for work whose input did not
change, and never keep a result whose input did. Guaranteed by this tool, not
by a caller remembering to clear or to skip.

A piece of paid work (an embedding, an LLM extraction) is a pure function of
``(input text, provider, model)``. Store the fingerprint of the input next to
the result; the result is "done" iff the fingerprint of the CURRENT text and
the stored scope both match. Nothing else — not an edit timestamp, not a
"touched" flag — decides, so an edit to an unrelated column costs nothing and
a change to the real input is always caught (including changes made upstream
of the row, e.g. a catalog listing the text is built from).

Pure: no IO, no DB, no provider call. The caller recomputes the text at run
time, calls :func:`plan_work`, spends only on ``plan.todo``, and writes the
``sha`` it was handed back together with the result.
"""
from __future__ import annotations

import hashlib
import unicodedata
from dataclasses import dataclass, field
from typing import Any, Hashable, Iterable, Optional

#: Scope = whatever else changes the meaning of a result besides the text.
#: Conventionally ``(provider, model)``; compared by equality, never parsed.
Scope = tuple


def fingerprint(texto: Optional[str]) -> str:
    """sha256 hex of ``texto``, normalised so cosmetic noise never re-bills.

    NFC + surrounding whitespace stripped. Case and inner spacing are kept:
    those can change what a model returns, so they ARE a change.
    """
    normal = unicodedata.normalize("NFC", (texto or "")).strip()
    return hashlib.sha256(normal.encode("utf-8")).hexdigest()


def is_current(
    *,
    texto: Optional[str],
    sha_guardado: Optional[str],
    escopo: Scope,
    escopo_guardado: Scope,
    tem_resultado: bool = True,
) -> bool:
    """Is the stored result still the answer for ``texto`` under ``escopo``?

    A missing result, a missing/unknown fingerprint (a row written before
    fingerprints existed) or a different scope is NOT current — re-doing it
    once is cheaper than keeping an unattributable result forever.
    """
    if not tem_resultado or not sha_guardado:
        return False
    if escopo != escopo_guardado:
        return False
    return sha_guardado == fingerprint(texto)


@dataclass(frozen=True)
class Item:
    """One unit of work. ``chave`` identifies it (row id, side, ...)."""

    chave: Hashable
    texto: Optional[str]
    sha_guardado: Optional[str] = None
    escopo_guardado: Scope = ()
    tem_resultado: bool = False


@dataclass(frozen=True)
class Todo:
    chave: Hashable
    texto: str
    #: Fingerprint to store with the result — compute once, write what was spent on.
    sha: str
    #: True when a result existed but is being replaced (input or scope changed).
    refazendo: bool


@dataclass(frozen=True)
class Plan:
    todo: list[Todo] = field(default_factory=list)
    #: Keys whose stored result is current — zero spend.
    reaproveitados: list[Hashable] = field(default_factory=list)
    #: Keys with no input text: nothing to spend on. ``tem_resultado`` ones are
    #: listed in ``orfaos`` so the caller can clear a result whose input vanished.
    vazios: list[Hashable] = field(default_factory=list)
    orfaos: list[Hashable] = field(default_factory=list)


def plan_work(itens: Iterable[Item], *, escopo: Scope, forcar: bool = False) -> Plan:
    """Split ``itens`` into spend / reuse / nothing-to-do.

    ``forcar`` redoes everything that has text (an explicit operator override);
    it never invents work for empty input.
    """
    todo: list[Todo] = []
    reuso: list[Hashable] = []
    vazios: list[Hashable] = []
    orfaos: list[Hashable] = []
    for it in itens:
        texto = (it.texto or "").strip()
        if not texto:
            vazios.append(it.chave)
            if it.tem_resultado:
                orfaos.append(it.chave)
            continue
        if not forcar and is_current(
            texto=texto,
            sha_guardado=it.sha_guardado,
            escopo=escopo,
            escopo_guardado=it.escopo_guardado,
            tem_resultado=it.tem_resultado,
        ):
            reuso.append(it.chave)
            continue
        todo.append(
            Todo(it.chave, texto, fingerprint(texto), refazendo=it.tem_resultado)
        )
    return Plan(todo, reuso, vazios, orfaos)


__all__: list[Any] = ["Item", "Plan", "Scope", "Todo", "fingerprint", "is_current", "plan_work"]
