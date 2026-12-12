"""Shared SSE frame vocabulary for the Bia / help-chat stream (Bia v0 S1).

One vocabulary for agents->BFF and BFF->browser (CONTRACT §2). This module is
the Python half; the TypeScript half is
`seed/lib/frontend/src/components/screen-context/frames.ts`. Both are written
from the same table in the contract.

Wire format (one JSON object on ONE line):

    event: <tipo>
    data: {...}
    <blank line>

Grammar of a turn (any other order is an emitter bug):

    turno := conversa contexto pensando? passo* mensagem titulo? ( done | erro )
    passo := ferramenta* delta* | card
    (`erro` may replace `mensagem ... done` at any point after `conversa`;
     `card` appears 0..2 times and only after the last `delta`.)
"""
from __future__ import annotations

import json
import re
from typing import Any

#: The closed set of frame types (CONTRACT §2 table order).
FRAME_TIPOS: tuple[str, ...] = (
    "conversa",
    "contexto",
    "pensando",
    "ferramenta",
    "delta",
    "card",
    "proposta",
    "mensagem",
    "titulo",
    "done",
    "erro",
)

#: Frames only agents emits to the BFF (never seen by the browser).
FRAMES_SO_AGENTS: frozenset[str] = frozenset({"proposta"})

# One letter per browser-visible frame, so the grammar is a plain regex.
_LETRA: dict[str, str] = {
    "conversa": "C",
    "contexto": "X",
    "pensando": "P",
    "ferramenta": "F",
    "delta": "D",
    "card": "K",
    "mensagem": "M",
    "titulo": "T",
    "done": "Z",
    "erro": "E",
}

# C X P? (F|D)* K{0,2} M T? Z  — tool/delta runs, then cards only after the last delta.
_TURNO_OK = re.compile(r"^CXP?[FD]*K{0,2}MT?Z$")
# `erro` ends the turn anywhere after `conversa`, replacing `mensagem ... done`.
_TURNO_ERRO = re.compile(r"^C(?:XP?[FD]*K{0,2}(?:MT?)?)?E$")


class FrameGramaticaInvalida(ValueError):
    """An unknown frame type or a turn that breaks the grammar."""


def formatar_frame(tipo: str, dados: dict[str, Any]) -> str:
    """Serialize one frame as SSE text. Unknown `tipo` is refused."""
    if tipo not in FRAME_TIPOS:
        raise FrameGramaticaInvalida(f"quadro desconhecido: {tipo!r}")
    linha = json.dumps(dados, ensure_ascii=False)
    return f"event: {tipo}\ndata: {linha}\n\n"


def validar_gramatica(tipos: list[str]) -> bool:
    """True when `tipos` (the frame types of ONE turn, in order) is a valid turn."""
    try:
        letras = "".join(_LETRA[t] for t in tipos)
    except KeyError:
        return False
    return bool(_TURNO_OK.match(letras) or _TURNO_ERRO.match(letras))


__all__ = [
    "FRAME_TIPOS",
    "FRAMES_SO_AGENTS",
    "FrameGramaticaInvalida",
    "formatar_frame",
    "validar_gramatica",
]
