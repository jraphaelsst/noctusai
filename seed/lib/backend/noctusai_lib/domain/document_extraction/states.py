"""The lifecycle of ONE document's extraction -- declared once, as data.

    pendente -> processando -> concluida | falhou | descartada      (+ processando -> pendente when a run is deferred)
    falhou   -> processando   (a bounded retry / a human re-run)
    concluida -> processando  (a human re-run)

`Estado` is the closed state set; `Resultado` is the closed OUTCOME enum a run (and every transition event) carries -- the
measurable half: success rate per document type, cost per document type, time to extract are all `GROUP BY` over it.

A product keeps its OWN column vocabulary (social-wiring stores `ok | sem_dados | erro | pendente | processando`); the
`VocabularioStatus` below is the one translation table between that column and `(Estado, Resultado)`, so the machine never
learns a product's spelling and a product never re-declares the machine.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Mapping, Optional

from noctusai_lib.domain.state_machine import Edge, StateMachine

__all__ = [
    "EVENTOS_POR_RESULTADO",
    "MAQUINA",
    "Estado",
    "Resultado",
    "VOCABULARIO_PADRAO",
    "VocabularioStatus",
]


class Estado(str, Enum):
    PENDENTE = "pendente"
    PROCESSANDO = "processando"
    CONCLUIDA = "concluida"
    FALHOU = "falhou"
    DESCARTADA = "descartada"


class Resultado(str, Enum):
    """How a run ended (or, on a non-terminal transition, why it moved)."""

    #: Read, something was found and applied.
    OK = "ok"
    #: Read cleanly, nothing worth keeping was in the document (retrying is pointless).
    SEM_DADOS = "sem_dados"
    #: The read or the apply failed; `motivo` carries the code.
    ERRO = "erro"
    #: No paid read ran and the document waits (`pendente`): today only because the org's spend could not be read; before
    #: 2026-12-14 also because the monthly limit was reached (the value is kept for those rows and the event CHECK).
    ORCAMENTO_ESGOTADO = "orcamento_esgotado"
    #: A run started (non-terminal transition).
    INICIADA = "iniciada"
    #: The sweep gave up after the attempt cap.
    ABANDONADA = "abandonada"
    #: Not extracted by design (type without an extractor, or the document was deleted first).
    DESCARTADA = "descartada"


#: event -> (source, target) edges. `iniciar` is the only way into `processando`; a deferred run goes back to `pendente`.
MAQUINA = StateMachine(
    "document_extraction",
    states=Estado,
    edges=[
        Edge("iniciar", Estado.PENDENTE, Estado.PROCESSANDO),
        Edge("reiniciar", Estado.FALHOU, Estado.PROCESSANDO),
        Edge("reler", Estado.CONCLUIDA, Estado.PROCESSANDO),
        Edge("concluir", Estado.PROCESSANDO, Estado.CONCLUIDA),
        Edge("falhar", Estado.PROCESSANDO, Estado.FALHOU),
        Edge("adiar", Estado.PROCESSANDO, Estado.PENDENTE),
        Edge("abandonar", Estado.PENDENTE, Estado.FALHOU),
        Edge("abandonar_processando", Estado.PROCESSANDO, Estado.FALHOU),
        Edge("descartar", Estado.PENDENTE, Estado.DESCARTADA),
    ],
)

#: Which machine event a terminal/deferred `Resultado` corresponds to (used to validate an emitted transition).
EVENTOS_POR_RESULTADO: Mapping[Resultado, str] = {
    Resultado.OK: "concluir",
    Resultado.SEM_DADOS: "concluir",
    Resultado.ERRO: "falhar",
    Resultado.ORCAMENTO_ESGOTADO: "adiar",
}


@dataclass(frozen=True)
class VocabularioStatus:
    """A product's `extracao_status` column <-> `(Estado, Resultado)`."""

    #: column value -> (state, outcome-or-None)
    de_coluna: Mapping[str, tuple[Estado, Optional[Resultado]]] = field(default_factory=dict)

    def estado(self, valor: Optional[str]) -> Optional[Estado]:
        """The state a stored value means (`None`/unknown/never-read -> None, i.e. no extraction recorded yet)."""
        if valor is None:
            return None
        achado = self.de_coluna.get(str(valor))
        return achado[0] if achado else None

    def resultado(self, valor: Optional[str]) -> Optional[Resultado]:
        if valor is None:
            return None
        achado = self.de_coluna.get(str(valor))
        return achado[1] if achado else None

    def coluna(self, estado: Estado, resultado: Optional[Resultado] = None) -> str:
        """The stored spelling of `(estado, resultado)`; raises `KeyError` for a pair the vocabulary cannot spell."""
        for valor, (e, r) in self.de_coluna.items():
            if e is estado and r is resultado:
                return valor
        for valor, (e, r) in self.de_coluna.items():  # a state with a single spelling (pendente / processando)
            if e is estado and r is None:
                return valor
        raise KeyError((estado, resultado))


#: The vocabulary social-wiring's `*_documentos.extracao_status` already uses. A product with other spellings passes its own.
VOCABULARIO_PADRAO = VocabularioStatus(
    de_coluna={
        "pendente": (Estado.PENDENTE, None),
        "processando": (Estado.PROCESSANDO, None),
        "ok": (Estado.CONCLUIDA, Resultado.OK),
        "sem_dados": (Estado.CONCLUIDA, Resultado.SEM_DADOS),
        "erro": (Estado.FALHOU, Resultado.ERRO),
    }
)
