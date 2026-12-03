"""The mechanism-suite COST CAP, derived from the model prices (owner 2026-12-03) and the up-front cost estimate.

Why: the cap was a fixed ``US$ 5`` blind to the agent's model, so a pricier model (Sonnet: US$ 0.0418 per execution, ~US$ 6.3 for
the 150-execution suite) silently became "can never complete, never publish". The cap is now a platform-admin config value
(``EvalLoopConfig.mecanismo_orcamento_usd``, frozen on each run at start) whose DEFAULT is derived here, and a run whose
estimate exceeds the cap is refused BEFORE it is booked. No IO: pure arithmetic over the seed model price catalog.
"""
from __future__ import annotations

import math
from collections.abc import Iterable

from noctusai_lib.integrations.llm.models import base_models_for

__all__ = [
    "MEDIDA_MODELO", "MEDIDA_CUSTO_POR_EXECUCAO_USD", "MEDIDA_EXECUCOES_SUITE", "FOLGA_SUITE", "ARREDONDAR_USD",
    "fator_preco", "custo_por_execucao_referencia", "orcamento_padrao_usd", "estimar_custo_usd", "usd_br", "mensagem_recusa",
]

#: MEASURED, prod run 8b5b28d0 (2026-12-03, agent julia): claude-sonnet-5-5, 75 cases x k=2 = 150 executions, 120 ran at an
#: average of US$ 0.0418 (run cut at US$ 5.0181). Haiku 5.5 on the same suite: US$ 0.0020 / execution (the price ratio predicts 0.0021).
MEDIDA_MODELO = ("anthropic", "claude-sonnet-5-5")
MEDIDA_CUSTO_POR_EXECUCAO_USD = 0.0418
MEDIDA_EXECUCOES_SUITE = 150
#: head-room over the measured suite: the suite grows (cases are added) and the reply length varies run to run.
FOLGA_SUITE = 1.25
#: the derived default is rounded UP to a multiple of this, so the stored number reads as a deliberate figure.
ARREDONDAR_USD = 5.0


def _preco(provider: str, modelo: str) -> tuple[float, float] | None:
    for m in base_models_for(provider, "chat"):
        if m.id == modelo and m.cost_per_1m_input_tokens is not None and m.cost_per_1m_output_tokens is not None:
            return m.cost_per_1m_input_tokens, m.cost_per_1m_output_tokens
    return None


def fator_preco(provider: str, modelo: str) -> float | None:
    """How many times pricier ``modelo`` is than the measured reference model: the larger of the input / output rate ratios
    (conservative: the suite's token mix is not recorded). ``None`` = the model is not priced in the seed catalog."""
    preco, ref = _preco(provider, modelo), _preco(*MEDIDA_MODELO)
    if preco is None or ref is None:
        return None
    return max(preco[0] / ref[0], preco[1] / ref[1])


def custo_por_execucao_referencia(provider: str, modelo: str) -> float | None:
    """Per-execution cost predicted from the measured reference run scaled by price; ``None`` when the model is unpriced."""
    f = fator_preco(provider, modelo)
    return None if f is None else MEDIDA_CUSTO_POR_EXECUCAO_USD * f


def orcamento_padrao_usd(modelos: Iterable[tuple[str, str]] | None = None) -> float:
    """The default cap: the measured full-suite cost on the reference model, scaled to the MOST EXPENSIVE priced allowed agent
    model, plus :data:`FOLGA_SUITE`, rounded up. Today: 150 x 0.0418 x 2.5 (claude-opus-5) x 1.25 = 19.59 -> US$ 20."""
    if modelos is None:
        from app.stores.studio_definitions import OPENAI_MODELS
        from app.studio.models import ANTHROPIC_MODELS

        modelos = [("anthropic", m) for m in ANTHROPIC_MODELS] + [("openai", m) for m in OPENAI_MODELS]
    fatores = [f for f in (fator_preco(p, m) for p, m in modelos) if f is not None]
    maior = max([1.0, *fatores])
    bruto = MEDIDA_EXECUCOES_SUITE * MEDIDA_CUSTO_POR_EXECUCAO_USD * maior * FOLGA_SUITE
    return float(math.ceil(bruto / ARREDONDAR_USD) * ARREDONDAR_USD)


def estimar_custo_usd(execucoes: int, custo_por_execucao: float) -> float:
    return round(execucoes * custo_por_execucao, 4)


def usd_br(v: float) -> str:
    """``US$ 6,27`` (pt-BR decimal comma)."""
    return f"US$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def mensagem_recusa(*, estimativa: float, execucoes: int, por_execucao: float, modelo: str, origem: str, teto: float, nome_teto: str) -> str:
    return (
        f"Esta suíte de mecanismo não cabe no {nome_teto}: estimativa de {usd_br(estimativa)} "
        f"({execucoes} execuções x {usd_br(por_execucao)} por execução, modelo {modelo}; {origem}) contra o teto de {usd_br(teto)}. "
        "Nenhuma execução foi iniciada. Aumente o custo máximo da suíte de mecanismo em Avaliações > Configuração dos loops "
        "(ou, se o teto vem do limite diário ou do orçamento do loop, ajuste-os), ou rode menos casos."
    )
