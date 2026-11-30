"""Request bodies for the work-queue routes (`StrictHttpModel`, `extra="forbid"`: an unknown field is a 422, never dropped)."""
from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import Field

from noctusai_lib.api import StrictHttpModel

from .types import ASSUNTO_TIPOS, ORIGENS, PRINCIPAL_KINDS, SOLICITANTE_TIPOS

_SLUG = r"^[a-z][a-z0-9_]*$"
Origem = Literal[ORIGENS]  # type: ignore[valid-type]
SolicitanteTipo = Literal[SOLICITANTE_TIPOS]  # type: ignore[valid-type]
AssuntoTipo = Literal[ASSUNTO_TIPOS]  # type: ignore[valid-type]
PrincipalKind = Literal[PRINCIPAL_KINDS]  # type: ignore[valid-type]


class PrincipalBody(StrictHttpModel):
    kind: PrincipalKind
    id: str = Field(min_length=1, max_length=120)


class DemandaBody(StrictHttpModel):
    origem: Origem
    solicitante_tipo: SolicitanteTipo
    solicitante_ref: Optional[str] = Field(default=None, max_length=200)
    assunto_tipo: AssuntoTipo = "outro"
    assunto_ref: Optional[str] = Field(default=None, max_length=200)
    descricao: str = Field(min_length=1, max_length=4000)
    frente: str = Field(min_length=1, max_length=60, pattern=_SLUG)
    nivel: int = Field(ge=1, le=4)
    proxima_acao: Optional[str] = Field(default=None, max_length=1000)
    prazo: Optional[datetime] = None
    entrada_em: Optional[datetime] = None
    chave_origem: Optional[str] = Field(default=None, min_length=1, max_length=200)
    responsavel: Optional[PrincipalBody] = None


class TriarBody(StrictHttpModel):
    frente: Optional[str] = Field(default=None, min_length=1, max_length=60, pattern=_SLUG)
    nivel: Optional[int] = Field(default=None, ge=1, le=4)
    assunto_tipo: Optional[AssuntoTipo] = None
    assunto_ref: Optional[str] = Field(default=None, max_length=200)
    prazo: Optional[datetime] = None


class AtribuirBody(StrictHttpModel):
    responsavel: PrincipalBody


class ProximaAcaoBody(StrictHttpModel):
    proxima_acao: str = Field(min_length=1, max_length=1000)
    prazo: Optional[datetime] = None


class ConferirBody(StrictHttpModel):
    conferir_retorno_em: Optional[datetime] = None


class RetornoBody(StrictHttpModel):
    retorno: str = Field(min_length=1, max_length=4000)


class PropostaBody(StrictHttpModel):
    aprovacao_ref: str = Field(min_length=1, max_length=200)


class NivelPatch(StrictHttpModel):
    rotulo: Optional[str] = Field(default=None, min_length=1, max_length=60)
    prazo_padrao_segundos: Optional[int] = Field(default=None, gt=0, le=366 * 24 * 3600)
