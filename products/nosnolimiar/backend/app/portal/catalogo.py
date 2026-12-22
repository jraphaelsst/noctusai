"""Catalogs of the seven-step diary. Ids are fixed; the question texts are Mônica's, VERBATIM from
`projects/app/entre-sessoes/guia-diario-entre-sessoes/01-produto/04-textos-oficiais.md` (a test compares them)."""
from __future__ import annotations

from typing import Literal

Emocao = Literal[
    "ansiedade", "tristeza", "medo", "vergonha", "culpa", "raiva", "frustracao", "solidao", "alegria", "paz", "amor", "carinho",
    "gratidao", "alivio", "orgulho", "nao-sei",
]
Pergunta = Literal["p1", "p2", "p3", "p4", "p5"]
Despertar = Literal["d1", "d2", "d3", "d4", "d5", "d6"]
Levar = Literal["sim", "talvez", "nao"]

PERGUNTAS: dict[str, str] = {
    "p1": "O que você gosta de fazer simplesmente porque sente prazer, mesmo que isso não tenha nenhuma utilidade prática?",
    "p2": "Quando foi a última vez que você se surpreendeu positivamente com alguma atitude sua? O que aconteceu?",
    "p3": "Existe alguma coisa que você faz por costume, mas que hoje talvez já não combine tanto com quem você é?",
    "p4": "Em quais momentos do seu dia você sente que pode ser você mesma, sem se preocupar tanto com o que os outros vão pensar?",
    "p5": "Se você pudesse dar um pouco mais de espaço para uma vontade sua nesta semana, qual seria?",
}

__all__ = ["Despertar", "Emocao", "Levar", "PERGUNTAS", "Pergunta"]
