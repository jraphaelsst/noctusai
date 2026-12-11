"""SSE frames of a Bia turn (CONTRACT §SSE): encode + the grammar every stream must follow.

``turno := conversa contexto pensando? passo* mensagem titulo? ( done | erro )`` with
``passo := ferramenta* delta* | card`` (``card``: 0..2, only after the last ``delta``). The BFF emits ``conversa``,
``contexto``, ``pensando`` and ``card``; this product emits the rest, so :func:`validar_gramatica` accepts both the
full turn and the agents' subset (``parcial=True``)."""
from __future__ import annotations

import json
from typing import Any

__all__ = [
    "CABECALHOS_SSE", "PING", "QUADROS_AGENTS", "QUADROS_BFF", "ROTULOS_FERRAMENTA", "GramaticaInvalida", "quadro",
    "validar_gramatica",
]

PING = ": ping\n\n"
CABECALHOS_SSE = {
    "Content-Type": "text/event-stream; charset=utf-8", "Cache-Control": "no-store", "X-Accel-Buffering": "no",
}
QUADROS_BFF = ("conversa", "contexto", "pensando", "card")
QUADROS_AGENTS = ("ferramenta", "delta", "proposta", "mensagem", "titulo", "done", "erro")
_TODOS = set(QUADROS_BFF) | set(QUADROS_AGENTS)

#: The static label of each tool frame (the arguments and the result never travel).
ROTULOS_FERRAMENTA: dict[str, str] = {
    "processos_listar": "Consultando seus processos",
    "processo_ver": "Consultando o processo",
    "processo_status": "Verificando o status",
    "processo_historico": "Lendo o histórico",
    "processo_comentarios": "Lendo os comentários",
    "processo_propostas": "Consultando as propostas",
    "processo_participantes": "Consultando os participantes",
    "processo_metricas": "Consultando as métricas",
    "propor_nota": "Preparando a nota para aprovação",
    "propor_lembrete": "Preparando o lembrete para aprovação",
    "sinalizar_melhoria": "Registrando a sugestão",
}


class GramaticaInvalida(ValueError):
    pass


def quadro(tipo: str, dados: dict[str, Any]) -> str:
    """``event: <tipo>\\ndata: <one-line JSON>\\n\\n`` (UTF-8, never a raw newline in the data)."""
    if tipo not in _TODOS:
        raise ValueError(f"unknown frame type {tipo!r}")
    return f"event: {tipo}\ndata: {json.dumps(dados, ensure_ascii=False, separators=(',', ':'))}\n\n"


def validar_gramatica(tipos: list[str], *, parcial: bool = False) -> None:
    """Raise :class:`GramaticaInvalida` unless ``tipos`` is a valid turn."""
    i, n = 0, len(tipos)

    def vem(*alvo: str) -> bool:
        return i < n and tipos[i] in alvo

    if not parcial:
        for obrigatorio in ("conversa", "contexto"):
            if not vem(obrigatorio):
                raise GramaticaInvalida(f"expected {obrigatorio} at {i}")
            i += 1
        if vem("pensando"):
            i += 1
    cards = 0
    while vem("ferramenta", "delta", "card", "proposta"):
        if tipos[i] == "delta" and cards:
            raise GramaticaInvalida("delta after a card")
        if tipos[i] == "card":
            cards += 1
            if cards > 2:
                raise GramaticaInvalida("more than 2 cards")
        i += 1
    if not vem("mensagem"):
        raise GramaticaInvalida(f"expected mensagem at {i}")
    i += 1
    if vem("titulo"):
        i += 1
    if not vem("done", "erro"):
        raise GramaticaInvalida(f"expected done|erro at {i}")
    i += 1
    if i != n:
        raise GramaticaInvalida(f"frame after the terminal one: {tipos[i]}")
