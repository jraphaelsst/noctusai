"""Request bodies of the chaveiro API (migration 432). Responses are plain dicts built by ``service``."""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field, model_validator

TipoChave = Literal["porta", "portao", "apartamento", "controle_remoto", "cadeado", "tag", "outra"]
TipoPortador = Literal["corretor", "corretor_parceiro", "proprietario", "novo_proprietario"]
TipoPortadorExterno = Literal["corretor_parceiro", "proprietario", "novo_proprietario"]


class ChaveCriarBody(BaseModel):
    codigo_imovel: str = Field(min_length=1, max_length=40)
    tipo: TipoChave = "outra"
    descricao: Optional[str] = Field(default=None, max_length=200)
    #: how many identical keys to register at once (e.g. 3 copies of the portão key); each gets its own label
    quantidade: int = Field(default=1, ge=1, le=20)


class ChavePatchBody(BaseModel):
    tipo: Optional[TipoChave] = None
    descricao: Optional[str] = Field(default=None, max_length=200)


class PortadorNovo(BaseModel):
    tipo: TipoPortadorExterno
    nome: str = Field(min_length=2, max_length=120)
    creci: Optional[str] = Field(default=None, max_length=30)
    telefone: Optional[str] = Field(default=None, max_length=32)
    cpf: Optional[str] = Field(default=None, max_length=20)


class PortadorRef(BaseModel):
    """Who takes / receives the key: an internal corretor (`corretor_id`), a known external person
    (`portador_id`) or a new external person (`novo`)."""

    tipo: TipoPortador
    corretor_id: Optional[str] = None
    portador_id: Optional[str] = None
    novo: Optional[PortadorNovo] = None

    @model_validator(mode="after")
    def _um_so(self) -> "PortadorRef":
        if self.tipo == "corretor":
            if not self.corretor_id or self.portador_id or self.novo:
                raise ValueError("Um corretor da casa é escolhido pela lista de corretores.")
            return self
        if bool(self.portador_id) == bool(self.novo):
            raise ValueError("Escolha uma pessoa já cadastrada ou cadastre uma nova.")
        if self.novo and self.novo.tipo != self.tipo:
            raise ValueError("O tipo da pessoa cadastrada não confere.")
        return self


class TermoPreviaBody(BaseModel):
    acao: Literal["retirar", "entregar_proprietario"] = "retirar"
    portador: PortadorRef
    finalidade: Optional[str] = Field(default=None, max_length=200)


class MovimentoAssinadoBody(TermoPreviaBody):
    """A withdrawal / handover: the holder signs the termo on screen (PNG data URL of the drawn signature)."""

    assinatura_png: str = Field(min_length=32, max_length=600_000)
    observacao: Optional[str] = Field(default=None, max_length=500)


class MovimentoSimplesBody(BaseModel):
    observacao: Optional[str] = Field(default=None, max_length=500)
