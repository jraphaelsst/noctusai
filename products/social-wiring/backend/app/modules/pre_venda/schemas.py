"""Strict bodies: the configuration content and one model per command (`extra="forbid"`: a misspelt field is a 422, never silently dropped).

Every configuration key is optional: `{}` is a valid configuration and gives a usable screen (module off, no scripts, no deadlines).
"""
from __future__ import annotations

import re
from datetime import date, datetime
from typing import Any, Literal, Optional
from uuid import UUID

from pydantic import Field, StrictBool, StrictInt, StrictStr

from noctusai_lib.api import StrictHttpModel

from . import catalogo as cat

CHAVE = r"^[a-z][a-z0-9_.\-]{0,59}$"
SLUG = r"^[a-z0-9][a-z0-9_\-]{0,59}$"
Texto = Optional[StrictStr]


# --------------------------------------------------------------------------- configuration (data)


class EntradaCfg(StrictHttpModel):
    ativo: StrictBool = False
    desde: Optional[datetime | date] = None
    fontes: list[StrictStr] = Field(default_factory=list, max_length=30)


class RoteiroCfg(StrictHttpModel):
    chave: Optional[StrictStr] = Field(default=None, pattern=CHAVE)
    titulo: Optional[StrictStr] = Field(default=None, max_length=120)
    quando_usar: Optional[StrictStr] = Field(default=None, max_length=400)
    mensagens: list[StrictStr] = Field(default_factory=list, max_length=20)
    proxima_acao: Optional[StrictStr] = Field(default=None, max_length=400)


class MotivoCfg(StrictHttpModel):
    chave: StrictStr = Field(pattern=CHAVE)
    rotulo: Optional[StrictStr] = Field(default=None, max_length=120)


class PrazosCfg(StrictHttpModel):
    primeiro_contato_horas: Optional[StrictInt] = Field(default=None, ge=1, le=24 * 60)
    coordenacao_horas: Optional[StrictInt] = Field(default=None, ge=1, le=24 * 60)
    aceite_horas: Optional[StrictInt] = Field(default=None, ge=1, le=24 * 60)
    retorno_nutrir_dias: Optional[StrictInt] = Field(default=None, ge=1, le=365)


class DocumentoCfg(StrictHttpModel):
    chave: StrictStr = Field(pattern=CHAVE)
    rotulo: Optional[StrictStr] = Field(default=None, max_length=120)


class RotulosCfg(StrictHttpModel):
    etapas: dict[StrictStr, StrictStr] = Field(default_factory=dict)
    com_quem: dict[StrictStr, StrictStr] = Field(default_factory=dict)


class ConfigConteudo(StrictHttpModel):
    ativo: StrictBool = False
    entrada: EntradaCfg = Field(default_factory=EntradaCfg)
    roteiros: list[RoteiroCfg] = Field(default_factory=list, max_length=100)
    motivos: list[MotivoCfg] = Field(default_factory=list, max_length=60)
    prazos: PrazosCfg = Field(default_factory=PrazosCfg)
    documentos_visita: list[DocumentoCfg] = Field(default_factory=list, max_length=40)
    rotulos: RotulosCfg = Field(default_factory=RotulosCfg)


class ConfigIn(StrictHttpModel):
    versao_base: StrictInt = Field(ge=0)
    conteudo: dict[str, Any]


class PapeisIn(StrictHttpModel):
    papeis: list[Literal["primeiro_contato", "coordenacao", "gerencia"]] = Field(max_length=3)


# --------------------------------------------------------------------------- commands


class Base(StrictHttpModel):
    expected_version: Optional[StrictInt] = Field(default=None, ge=0)


class RegistrarContatoIn(Base):
    canal: Literal["whatsapp", "telefone", "email", "presencial", "outro"]
    resultado: Literal["respondeu", "sem_resposta", "numero_errado"]


class SalvarPerfilIn(Base):
    campos: dict[StrictStr, Any]


class DefinirEtapaIn(Base):
    para: StrictStr
    retorno_em: Optional[date] = None


class EncaminharIn(Base):
    proximo_passo: Optional[StrictStr] = Field(default=None, max_length=600)
    interesse: Texto = Field(default=None, max_length=600)
    orcamento: Texto = Field(default=None, max_length=300)
    prazo: Texto = Field(default=None, max_length=300)
    situacao: Texto = Field(default=None, max_length=600)
    observacoes: Texto = Field(default=None, max_length=1000)
    temperatura: Optional[Literal["quente", "morno", "frio"]] = None


class MotivoIn(Base):
    motivo: Optional[StrictStr] = Field(default=None, max_length=300)
    motivo_chave: Optional[StrictStr] = Field(default=None, pattern=CHAVE)


class SugerirDescarteIn(MotivoIn):
    desfecho: Literal["descartado", "nao_e_lead"] = "descartado"


class DesignarIn(Base):
    user_id: UUID


class VazioIn(Base):
    pass


class AgendarVisitaIn(Base):
    data: datetime | date
    roteiro_chave: Optional[StrictStr] = Field(default=None, pattern=CHAVE)


class VisitaResultadoIn(Base):
    resultado: Literal["realizada_com_interesse", "realizada_sem_interesse", "nao_compareceu", "remarcada", "cancelada"]


class ProcessoIn(Base):
    processo_id: UUID


class ClassificarIn(Base):
    tipo_contato: Literal["comprador", "parceria", "proprietario", "fornecedor", "outro"]


MODELOS: dict[str, type[Base]] = {
    "registrar_contato": RegistrarContatoIn, "salvar_perfil": SalvarPerfilIn, "definir_etapa": DefinirEtapaIn, "encaminhar": EncaminharIn,
    "devolver_ao_contato": MotivoIn, "designar": DesignarIn, "aceitar": VazioIn, "recusar": MotivoIn, "devolver": MotivoIn,
    "agendar_visita": AgendarVisitaIn, "visita_resultado": VisitaResultadoIn, "sugerir_descarte": SugerirDescarteIn,
    "confirmar_descarte": VazioIn, "recusar_descarte": MotivoIn, "reabrir": MotivoIn, "registrar_proposta": ProcessoIn,
    "proposta_desfeita": ProcessoIn, "classificar_contato": ClassificarIn, "registrar_cobranca": VazioIn,
}
assert set(MODELOS) == set(cat.COMANDOS), "every command has a body model"


def so_digitos(texto: str) -> str:
    return re.sub(r"\D", "", texto or "")
