"""Request bodies of the chaveiro API (migration 432). Responses are plain dicts built by ``service``."""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field, model_validator

TipoChave = Literal["porta", "portao", "apartamento", "controle_remoto", "cadeado", "tag", "outra"]
TipoPortador = Literal["corretor", "corretor_parceiro", "proprietario", "novo_proprietario"]


class ChaveCriarBody(BaseModel):
    codigo_imovel: str = Field(min_length=1, max_length=40)
    tipo: TipoChave = "outra"
    descricao: Optional[str] = Field(default=None, max_length=200)
    #: how many identical keys to register at once (e.g. 3 copies of the portão key); each gets its own label
    quantidade: int = Field(default=1, ge=1, le=20)


class ChavePatchBody(BaseModel):
    tipo: Optional[TipoChave] = None
    descricao: Optional[str] = Field(default=None, max_length=200)


class ParceiroNovo(BaseModel):
    """A partner corretor not yet registered (the only holder kind the chaveiro keeps itself)."""

    nome: str = Field(min_length=2, max_length=120)
    creci: Optional[str] = Field(default=None, max_length=30)
    telefone: Optional[str] = Field(default=None, max_length=32)
    cpf: Optional[str] = Field(default=None, max_length=20)


class ClienteNovo(BaseModel):
    """An owner / new owner who is not yet a SW cliente: created as one (clientes are the people's source of truth)."""

    nome: str = Field(min_length=2, max_length=120)
    celular: Optional[str] = Field(default=None, max_length=32)
    cpf: Optional[str] = Field(default=None, max_length=20)


class PortadorRef(BaseModel):
    """Who takes / receives the key -- always a REFERENCE to where the person lives:

    * ``corretor``           -> ``corretor_id`` (lead_corretores)
    * ``corretor_parceiro``  -> ``parceiro_id`` (chave_corretores_parceiros) or ``novo_parceiro``
    * ``proprietario`` / ``novo_proprietario`` -> ``cliente_id`` (SW clientes) or ``novo_cliente``
    """

    tipo: TipoPortador
    corretor_id: Optional[str] = None
    parceiro_id: Optional[str] = None
    cliente_id: Optional[str] = None
    novo_parceiro: Optional[ParceiroNovo] = None
    novo_cliente: Optional[ClienteNovo] = None

    @model_validator(mode="after")
    def _um_so(self) -> "PortadorRef":
        campos = {
            "corretor_id": self.corretor_id, "parceiro_id": self.parceiro_id, "cliente_id": self.cliente_id,
            "novo_parceiro": self.novo_parceiro, "novo_cliente": self.novo_cliente,
        }
        if self.tipo == "corretor":
            permitidos: tuple[str, ...] = ("corretor_id",)
            erro = "Um corretor da casa é escolhido pela lista de corretores."
        elif self.tipo == "corretor_parceiro":
            permitidos = ("parceiro_id", "novo_parceiro")
            erro = "Escolha um corretor parceiro já cadastrado ou cadastre um novo."
        else:
            permitidos = ("cliente_id", "novo_cliente")
            erro = "Escolha a pessoa entre os clientes (ou proprietários do imóvel) ou cadastre uma nova."
        preenchidos = [k for k, v in campos.items() if v]
        if len(preenchidos) != 1 or preenchidos[0] not in permitidos:
            raise ValueError(erro)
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
