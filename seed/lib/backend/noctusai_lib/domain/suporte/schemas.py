"""Request bodies of the Suporte API (unknown fields are refused: `extra="forbid"`)."""
from __future__ import annotations

from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from . import config as cfg
from .lifecycle import CATEGORIAS, MOTIVOS_RESOLUCAO, ORIGENS, PRIORIDADES


class _Body(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


def _um_de(valor: Optional[str], validos: tuple[str, ...], nome: str) -> Optional[str]:
    if valor is not None and valor not in validos:
        raise ValueError(f"{nome} inválido")
    return valor


class AbrirChamado(_Body):
    titulo: str = Field(min_length=cfg.TITULO_MIN, max_length=cfg.TITULO_MAX)
    descricao: str = Field(min_length=1, max_length=cfg.DESCRICAO_MAX)
    categoria: Optional[str] = None
    pagina_atual: Optional[str] = Field(default=None, max_length=300)
    conversa_id: Optional[UUID] = None
    origem: Optional[str] = None

    @field_validator("categoria")
    @classmethod
    def _categoria(cls, v):
        return _um_de(v, CATEGORIAS, "categoria")

    @field_validator("origem")
    @classmethod
    def _origem(cls, v):
        return _um_de(v, ORIGENS, "origem")


class NovaMensagem(_Body):
    conteudo: str = Field(min_length=1, max_length=cfg.MENSAGEM_MAX)


class Avaliacao(_Body):
    nota: int = Field(ge=1, le=5)
    comentario: Optional[str] = Field(default=None, max_length=cfg.COMENTARIO_AVALIACAO_MAX)


class MensagemEquipe(_Body):
    conteudo: str = Field(min_length=1, max_length=cfg.MENSAGEM_MAX)
    interna: bool = False


class AguardarCliente(_Body):
    conteudo: Optional[str] = Field(default=None, min_length=1, max_length=cfg.MENSAGEM_MAX)


class Resolver(_Body):
    motivo_resolucao: str
    conteudo: Optional[str] = Field(default=None, min_length=1, max_length=cfg.MENSAGEM_MAX)

    @field_validator("motivo_resolucao")
    @classmethod
    def _motivo(cls, v):
        return _um_de(v, MOTIVOS_RESOLUCAO, "motivo_resolucao")


class Fechar(_Body):
    motivo_resolucao: Optional[str] = None

    @field_validator("motivo_resolucao")
    @classmethod
    def _motivo(cls, v):
        return _um_de(v, MOTIVOS_RESOLUCAO, "motivo_resolucao")


class Triar(_Body):
    categoria: Optional[str] = None
    prioridade: Optional[str] = None

    @field_validator("categoria")
    @classmethod
    def _categoria(cls, v):
        return _um_de(v, CATEGORIAS, "categoria")

    @field_validator("prioridade")
    @classmethod
    def _prioridade(cls, v):
        return _um_de(v, PRIORIDADES, "prioridade")
