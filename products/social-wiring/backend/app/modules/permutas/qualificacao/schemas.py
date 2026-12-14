"""Request bodies for the permuta qualification registry.

`StrictHttpModel` forbids unknown keys: a typo in a criterion is a 422 at the boundary, never a silently dropped value.
"""
from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from noctusai_lib.api import StrictHttpModel
from pydantic import Field

OperadorTipo = Literal["humano", "agente"]
Resultado = Literal["qualificado", "parcial", "sem_resposta", "nao_aceita_mais_permuta", "nao_contatar"]
Canal = Literal["whatsapp", "ligacao", "email", "outro"]

RESULTADOS: tuple[str, ...] = (
    "qualificado", "parcial", "sem_resposta", "nao_aceita_mais_permuta", "nao_contatar",
)


class IniciarBody(StrictHttpModel):
    """Open a qualification of one ativo. The operator is data: a person today, the agent later."""

    operador_tipo: OperadorTipo = "humano"
    # Defaults to the signed-in user when omitted.
    operador_nome: Optional[str] = Field(default=None, max_length=120)


class TentativaBody(StrictHttpModel):
    """One contact attempt. `toque` 0 is the first message, 1..3 the follow-ups (the cadence itself is another slice)."""

    toque: int = Field(ge=0, le=3)
    canal: Canal = "whatsapp"
    enviada_em: Optional[datetime] = None


class CriteriosBody(StrictHttpModel):
    """What the owner said, as fields. Every key is optional; a key sent as null clears it."""

    tipos_aceitos: Optional[list[str]] = None
    regioes: Optional[list[str]] = None
    faixa_preco_min: Optional[float] = Field(default=None, ge=0)
    faixa_preco_max: Optional[float] = Field(default=None, ge=0)
    percentual_max: Optional[int] = Field(default=None, ge=0, le=100)
    aceita_completar_diferenca: Optional[bool] = None
    limite_complemento: Optional[float] = Field(default=None, ge=0)
    # No column of their own: kept in the qualification's `criterios` and its event.
    quartos_min: Optional[int] = Field(default=None, ge=0)
    vagas_min: Optional[int] = Field(default=None, ge=0)
    condominio: Optional[str] = Field(default=None, max_length=200)
    aceita_na_planta: Optional[bool] = None
    outros_bens: Optional[str] = Field(default=None, max_length=500)


class RespostaBody(StrictHttpModel):
    """What the owner said: their own words (saved verbatim) and/or the structured criteria."""

    texto: Optional[str] = Field(default=None, max_length=8000)
    criterios: Optional[CriteriosBody] = None


class ConcluirBody(StrictHttpModel):
    resultado: Resultado
    motivo: Optional[str] = Field(default=None, max_length=500)


class NaoContatarBody(StrictHttpModel):
    motivo: Optional[str] = Field(default=None, max_length=500)
    operador_tipo: OperadorTipo = "humano"
    operador_nome: Optional[str] = Field(default=None, max_length=120)
