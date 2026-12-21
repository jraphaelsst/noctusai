"""Strict bodies: the configuration content and one model per command (`extra="forbid"`: a misspelt field is a 422, never silently dropped).

Every configuration key is optional: `{}` is a valid configuration and gives a usable screen (module off, no reasons, no intake).
"""
from __future__ import annotations

import re
from datetime import date, datetime, time
from typing import Annotated, Any, Literal, Optional
from uuid import UUID

from pydantic import AwareDatetime, Field, StrictBool, StrictInt, StrictStr, field_validator

from noctusai_lib.integrations.documents import cpf as cpf_doc
from noctusai_lib.primitives.phone import normalize_phone

from noctusai_lib.api import StrictHttpModel

from app.modules import documentos_coleta as coleta

from . import catalogo as cat

CHAVE = r"^[a-z][a-z0-9_.\-]{0,59}$"
SLUG = r"^[a-z0-9][a-z0-9_\-]{0,59}$"
Texto = Optional[StrictStr]


# --------------------------------------------------------------------------- configuration (data)


class EntradaCfg(StrictHttpModel):
    ativo: StrictBool = False
    desde: Optional[datetime | date] = None
    #: leads whose submission day (`data_entrada`) is BEFORE this day open as `conferir` (imported, to be checked by a person); later ones open as `novo`
    conferir_ate: Optional[date] = None
    fontes: list[StrictStr] = Field(default_factory=list, max_length=30)
    #: the roster broker (`lead_corretores.id`) under whom a lead waits until the coordination distributes it (the org's head). DATA: shown as
    #: "Responsável" while a case has no broker, never an event, never a notification; validated against the roster when published.
    responsavel_id: Optional[UUID] = None


class MotivoCfg(StrictHttpModel):
    chave: StrictStr = Field(pattern=CHAVE)
    rotulo: Optional[StrictStr] = Field(default=None, max_length=120)


class RotulosCfg(StrictHttpModel):
    situacoes: dict[StrictStr, StrictStr] = Field(default_factory=dict)


def _envio_padrao() -> dict[str, list[str]]:
    return {papel: list(etapas) for papel, etapas in cat.ENVIO_DOCUMENTOS_PADRAO.items()}


class DocumentosCfg(StrictHttpModel):
    """Who may upload a lead document at which lead stage: `{papel: [etapa...]}` (a role absent = the default for it). Data, not code: the
    business model of the operation is still being defined (owner 2026-12-11)."""
    enviar: dict[StrictStr, list[StrictStr]] = Field(default_factory=_envio_padrao)

    @field_validator("enviar")
    @classmethod
    def _valido(cls, v: dict[str, list[str]]) -> dict[str, list[str]]:
        for papel, etapas in v.items():
            if papel not in cat.PAPEIS_DE_ENVIO:
                raise ValueError(f"papel desconhecido: {papel}")
            if any(e not in cat.ETAPAS_DOCUMENTO for e in etapas):
                raise ValueError(f"etapa desconhecida para {papel}")
        return {**_envio_padrao(), **{k: list(dict.fromkeys(e)) for k, e in v.items()}}


class ConfigConteudo(StrictHttpModel):
    ativo: StrictBool = False
    entrada: EntradaCfg = Field(default_factory=EntradaCfg)
    motivos: list[MotivoCfg] = Field(default_factory=list, max_length=60)
    rotulos: RotulosCfg = Field(default_factory=RotulosCfg)
    documentos: DocumentosCfg = Field(default_factory=DocumentosCfg)


class ConfigIn(StrictHttpModel):
    versao_base: StrictInt = Field(ge=0)
    conteudo: dict[str, Any]


class PapeisIn(StrictHttpModel):
    papeis: list[Literal["coordenacao", "gerencia"]] = Field(max_length=2)


# --------------------------------------------------------------------------- commands


class Base(StrictHttpModel):
    expected_version: Optional[StrictInt] = Field(default=None, ge=0)


class DesignarIn(Base):
    corretor_id: UUID


class MarcarVisitaIn(Base):
    #: the day of the visit: a future day books it; a PAST day back-fills a visit that was booked and not recorded in time (bounded in `decidir`)
    data: date
    #: the hour of the visit when known (America/Sao_Paulo wall time): "A visita aconteceu" takes it as the real moment once it has passed
    hora: Optional[time] = None
    #: the property the visit is about (optional: older visits and a lead that has not chosen one carry none)
    imovel_codigo: Optional[StrictStr] = Field(default=None, max_length=60)

    @field_validator("imovel_codigo")
    @classmethod
    def _codigo(cls, v: Optional[str]) -> Optional[str]:
        return (v or "").strip() or None


class VisitaResultadoIn(Base):
    aconteceu: StrictBool
    #: the REAL moment the visit happened (with its offset; only with `aconteceu=true`). Omitted = the booked moment once it has passed, else now.
    #: Never in the future; it becomes the event's `occurred_at` (its `recorded_at` stays the server's now).
    realizada_em: Optional[AwareDatetime] = None


class ContinuarConversaIn(Base):
    proximo_passo: StrictStr = Field(min_length=1, max_length=600)
    volta_em: date


class TentarDepoisIn(Base):
    volta_em: date


class EncerrarIn(Base):
    motivo: Optional[StrictStr] = Field(default=None, max_length=300)
    motivo_chave: Optional[StrictStr] = Field(default=None, pattern=CHAVE)


class ProcessoIn(Base):
    processo_id: UUID
    #: how the person pays. Omitted = the lead's own record decides (and a lead that never said is treated as financed: the credit comes first)
    forma_pagamento: Optional[Literal["financiado", "a_vista"]] = None


class PedirCreditoIn(Base):
    """What decides the documents of the financing (Marina 2026-12-21). All optional: an unanswered one never stops the step."""
    banco: Optional[StrictStr] = Field(default=None, max_length=40)
    usa_fgts: Optional[StrictBool] = None
    clt: Optional[StrictBool] = None


class RecusarCreditoIn(Base):
    proximo: Literal["tentar_de_novo", "pagar_a_vista", "encerrar"]
    volta_em: Optional[date] = None                      # only "tentar_de_novo"
    motivo: Optional[StrictStr] = Field(default=None, max_length=300)                     # only "encerrar"
    motivo_chave: Optional[StrictStr] = Field(default=None, pattern=CHAVE)


class ConferirIn(Base):
    situacao: Literal["novo", "com_corretor", "visita_marcada", "visitou", "sem_resposta"]
    data: Optional[date] = None             # the visit day, only for `visita_marcada`
    corretor_id: Optional[UUID] = None      # who already has the lead: required when the case has no broker and the situation is not `novo`


class AnotarIn(Base):
    texto: StrictStr = Field(min_length=1, max_length=2000)


class SalvarPerfilIn(Base):
    campos: dict[StrictStr, Any]


class LeadNovoIn(StrictHttpModel):
    """`POST /leads`: few fields, all plain. Name and phone and source are required; the property and the broker are optional."""

    nome: StrictStr = Field(min_length=1, max_length=120)
    telefone: StrictStr = Field(max_length=40)
    origem: StrictStr = Field(pattern=SLUG)
    imovel_codigo: Optional[StrictStr] = Field(default=None, max_length=60)
    corretor_id: Optional[UUID] = None
    #: when the lead REALLY arrived (with its offset), for a lead typed in late. Omitted = now. Never in the future; it becomes the case's
    #: `entrou_em`, the event's `occurred_at` and the lead's `data_entrada` (its day in America/Sao_Paulo).
    chegou_em: Optional[AwareDatetime] = None

    @field_validator("nome")
    @classmethod
    def _nome(cls, v: str) -> str:
        v = " ".join(v.split())
        if not v:
            raise ValueError("Digite o nome do cliente.")
        return v

    @field_validator("telefone")
    @classmethod
    def _telefone(cls, v: str) -> str:
        if not normalize_phone(v):
            raise ValueError("Digite o telefone com DDD.")
        return v.strip()

    @field_validator("imovel_codigo")
    @classmethod
    def _codigo(cls, v: Optional[str]) -> Optional[str]:
        return (v.strip() or None) if v is not None else None


class RemarcarIn(Base):
    volta_em: date


class DefinirPassoIn(Base):
    texto: Optional[StrictStr] = Field(default=None, max_length=cat.PASSO_LIVRE_MAX)       # blank / null = back to the standard step


class VazioIn(Base):
    pass


MODELOS: dict[str, type[Base]] = {
    "designar": DesignarIn, "marcar_visita": MarcarVisitaIn, "visita_resultado": VisitaResultadoIn, "continuar_conversa": ContinuarConversaIn,
    "marcar_sem_resposta": VazioIn, "cliente_respondeu": VazioIn, "tentar_depois": TentarDepoisIn, "encerrar": EncerrarIn, "reabrir": VazioIn,
    "registrar_proposta": ProcessoIn, "pedir_credito": PedirCreditoIn, "credito_ja_aprovado": VazioIn, "aprovar_credito": VazioIn, "recusar_credito": RecusarCreditoIn,
    "conferir": ConferirIn, "anotar": AnotarIn, "salvar_perfil": SalvarPerfilIn,
    "remarcar": RemarcarIn, "definir_passo": DefinirPassoIn,
}
assert set(MODELOS) == set(cat.COMANDOS), "every command has a body model"


class DocumentoLeadIn(StrictHttpModel):
    """POST /{caso}/documentos/uploads: metadata of ONE file of a lead, filed under a row of the lead stages (`categoria`). Who handed it
    over (`recebido_de_corretor_id`, a roster broker) and how (`canal`) are optional ids/enums: the office uploads on a broker's behalf.
    WHO SHOULD HAVE COLLECTED it (`responsavel_coleta_tipo` corretor|escritorio + the broker when `corretor`) is required on a staff upload
    (the screen pre-fills the lead's broker: one click); a broker's own upload records the broker himself."""
    categoria: StrictStr = Field(min_length=1, max_length=60)
    nome: StrictStr = Field(min_length=1, max_length=200)
    mime: StrictStr = Field(min_length=3, max_length=100, pattern=r"^[\w.+-]+/[\w.+-]+$")
    tamanho_bytes: StrictInt = Field(ge=1)
    recebido_de_corretor_id: Optional[UUID] = None
    canal: Optional[coleta.Canal] = None
    responsavel_coleta_tipo: Optional[coleta.TipoResponsavel] = None
    responsavel_coleta_corretor_id: Optional[UUID] = None


assert set(DocumentoLeadIn.model_fields["canal"].annotation.__args__[0].__args__) == set(cat.CANAIS_DOCUMENTO), "one channel list"


# --------------------------------------------------------------------------- the sellers of the lead's imóvel (migration 439)


Curto = Optional[Annotated[StrictStr, Field(max_length=120)]]
Fone = Optional[Annotated[StrictStr, Field(max_length=40)]]

MENSAGENS_VENDEDOR = {
    "nome": "Digite o nome completo.", "celular": "Digite o telefone com DDD.", "email": "Confira o e-mail.", "cpf": "Confira o CPF.",
    "data_nascimento": "Confira a data de nascimento.", "endereco.uf": "Use a sigla do estado, com duas letras.", "endereco.cep": "O CEP tem 8 números.",
}
MENSAGENS_VENDEDOR |= {f"conjuge.{k}": v for k, v in MENSAGENS_VENDEDOR.items()}


class EnderecoIn(StrictHttpModel):
    cep: Curto = None
    logradouro: Optional[Annotated[StrictStr, Field(max_length=200)]] = None
    numero: Curto = None
    complemento: Curto = None
    bairro: Curto = None
    cidade: Curto = None
    uf: Curto = None

    @field_validator("cep")
    @classmethod
    def _cep(cls, v: Optional[str]) -> Optional[str]:
        if v and v.strip() and len(so_digitos(v)) != 8:
            raise ValueError("cep")
        return v

    @field_validator("uf")
    @classmethod
    def _uf(cls, v: Optional[str]) -> Optional[str]:
        if v and v.strip() and not re.fullmatch(r"[A-Za-z]{2}", v.strip()):
            raise ValueError("uf")
        return v.strip().upper() if v else v


class PessoaVendedorIn(StrictHttpModel):
    """An owner or a spouse. Only the keys SENT change; `null` or blank clears. CPF and RG are read masked, so the form leaves them out
    unless a person typed a new one."""

    nome: Curto = None
    celular: Fone = None
    email: Optional[Annotated[StrictStr, Field(max_length=200)]] = None
    cpf: Optional[Annotated[StrictStr, Field(max_length=20)]] = None
    rg: Optional[Annotated[StrictStr, Field(max_length=30)]] = None
    rg_orgao_expedidor: Optional[Annotated[StrictStr, Field(max_length=30)]] = None
    data_nascimento: Optional[date] = None
    estado_civil: Optional[Literal["solteiro", "casado", "divorciado", "viuvo", "separado_judicialmente", "uniao_estavel"]] = None
    regime_bens: Optional[Literal["comunhao_parcial", "comunhao_universal", "separacao_total", "separacao_obrigatoria", "participacao_final_aquestos"]] = None
    profissao: Curto = None
    nacionalidade: Curto = None
    endereco: Optional[EnderecoIn] = None

    @field_validator("nome")
    @classmethod
    def _nome(cls, v: Optional[str]) -> str:
        v = " ".join((v or "").split())
        if not v:
            raise ValueError("nome")                            # a name is changed, never cleared
        return v

    @field_validator("celular")
    @classmethod
    def _fone(cls, v: Optional[str]) -> Optional[str]:
        if not v or not v.strip():
            return None
        n = normalize_phone(v)
        if not n:
            raise ValueError("celular")
        return n

    @field_validator("email")
    @classmethod
    def _email(cls, v: Optional[str]) -> Optional[str]:
        v = (v or "").strip().lower()
        if v and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", v):
            raise ValueError("email")
        return v or None

    @field_validator("cpf")
    @classmethod
    def _cpf(cls, v: Optional[str]) -> Optional[str]:
        if not v or not v.strip():
            return None
        if not cpf_doc.is_valid(v):
            raise ValueError("cpf")
        d = so_digitos(v)
        return f"{d[:3]}.{d[3:6]}.{d[6:9]}-{d[9:]}"

    @field_validator("data_nascimento")
    @classmethod
    def _nascimento(cls, v: Optional[date]) -> Optional[date]:
        if v is not None and not (date(1900, 1, 1) <= v <= date.today()):
            raise ValueError("data_nascimento")
        return v

    def campos(self) -> dict[str, Any]:
        """The keys sent, in the names of the record (`endereco_*` flat, dates as text, blank = None)."""
        enviados = self.model_dump(exclude_unset=True, mode="json")
        endereco = enviados.pop("endereco", None)
        conjuge = enviados.pop("conjuge", None)
        saida = {k: (v.strip() or None) if isinstance(v, str) else v for k, v in enviados.items()}
        saida.update({f"endereco_{k}": (v.strip() or None) if isinstance(v, str) else v for k, v in (endereco or {}).items()})
        if conjuge:
            saida["conjuge"] = self.conjuge.campos()            # type: ignore[attr-defined]
        return saida


class VendedorIn(PessoaVendedorIn):
    telefone_principal: Fone = None
    telefone_residencial: Fone = None
    telefone_comercial: Fone = None
    telefone_exterior: Fone = None
    email_comercial: Optional[Annotated[StrictStr, Field(max_length=200)]] = None
    cnh: Curto = None
    observacoes: Optional[Annotated[StrictStr, Field(max_length=2000)]] = None
    #: the spouse: completed when the owner already has one here, registered (and tied both ways) when not
    conjuge: Optional[PessoaVendedorIn] = None


class VendedorNovoIn(VendedorIn):
    nome: Annotated[StrictStr, Field(max_length=120)]


def so_digitos(texto: str) -> str:
    return re.sub(r"\D", "", texto or "")
