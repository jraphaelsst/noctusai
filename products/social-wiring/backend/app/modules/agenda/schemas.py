"""HTTP contract of /api/agenda (StrictHttpModel — unknown keys are 422)."""
from __future__ import annotations

from datetime import date, datetime, time
from typing import Literal, Optional

from noctusai_lib.api import StrictHttpModel
from pydantic import Field, field_validator

Cor = Field(default=None, pattern=r"^#[0-9a-fA-F]{6}$")
EnviarConvites = Literal["all", "externalOnly", "none"]


class Lembrete(StrictHttpModel):
    metodo: Literal["popup", "email", "whatsapp"]
    minutos: int = Field(ge=0, le=40320)


class Convidado(StrictHttpModel):
    email: str = Field(min_length=3, max_length=320, pattern=r"^[^@\s]+@[^@\s]+$")
    nome: Optional[str] = Field(default=None, max_length=200)
    user_id: Optional[str] = None
    opcional: bool = False
    resposta: Optional[Literal["pendente", "aceito", "recusado", "talvez"]] = None


class CalendarioCriar(StrictHttpModel):
    nome: str = Field(min_length=1, max_length=120)
    escopo: Literal["org", "usuario"] = "usuario"
    descricao: Optional[str] = Field(default=None, max_length=2000)
    cor: Optional[str] = Cor
    fuso: str = "America/Sao_Paulo"
    criar_tarefas: bool = True


class CalendarioAtualizar(StrictHttpModel):
    nome: Optional[str] = Field(default=None, min_length=1, max_length=120)
    descricao: Optional[str] = Field(default=None, max_length=2000)
    cor: Optional[str] = Cor
    visivel: Optional[bool] = None
    fuso: Optional[str] = None
    criar_tarefas: Optional[bool] = None
    versao: Optional[int] = None


class CompromissoCriar(StrictHttpModel):
    calendario_id: str
    titulo: str = Field(min_length=1, max_length=500)
    inicio: datetime
    fim: datetime
    dia_inteiro: bool = False
    fuso: Optional[str] = None
    rrule: Optional[str] = Field(default=None, max_length=500)
    descricao: Optional[str] = Field(default=None, max_length=20000)
    local: Optional[str] = Field(default=None, max_length=1000)
    cor: Optional[str] = Cor
    visibilidade: Literal["padrao", "publico", "privado"] = "padrao"
    disponibilidade: Literal["ocupado", "livre"] = "ocupado"
    status: Literal["confirmado", "provisorio"] = "confirmado"
    lembretes: list[Lembrete] = Field(default_factory=list, max_length=10)
    convidados: list[Convidado] = Field(default_factory=list, max_length=200)
    conferencia_url: Optional[str] = Field(default=None, max_length=2000)
    conferencia_meet: bool = False
    notificar_convidados: Optional[EnviarConvites] = None


class CompromissoAtualizar(StrictHttpModel):
    calendario_id: Optional[str] = None
    titulo: Optional[str] = Field(default=None, min_length=1, max_length=500)
    inicio: Optional[datetime] = None
    fim: Optional[datetime] = None
    dia_inteiro: Optional[bool] = None
    fuso: Optional[str] = None
    rrule: Optional[str] = Field(default=None, max_length=500)
    descricao: Optional[str] = Field(default=None, max_length=20000)
    local: Optional[str] = Field(default=None, max_length=1000)
    cor: Optional[str] = Cor
    visibilidade: Optional[Literal["padrao", "publico", "privado"]] = None
    disponibilidade: Optional[Literal["ocupado", "livre"]] = None
    status: Optional[Literal["confirmado", "provisorio", "cancelado"]] = None
    lembretes: Optional[list[Lembrete]] = Field(default=None, max_length=10)
    convidados: Optional[list[Convidado]] = Field(default=None, max_length=200)
    conferencia_url: Optional[str] = Field(default=None, max_length=2000)
    conferencia_meet: Optional[bool] = None
    # recurring edits
    escopo: Literal["todos", "este", "seguintes"] = "todos"
    ocorrencia: Optional[datetime] = None
    versao: Optional[int] = None
    notificar_convidados: Optional[EnviarConvites] = None


class Mover(StrictHttpModel):
    """Drag (move) or resize: send the new start and/or end."""

    inicio: Optional[datetime] = None
    fim: Optional[datetime] = None
    calendario_id: Optional[str] = None
    dia_inteiro: Optional[bool] = None
    escopo: Literal["todos", "este", "seguintes"] = "todos"
    ocorrencia: Optional[datetime] = None
    versao: Optional[int] = None
    notificar_convidados: Optional[EnviarConvites] = None


class Rsvp(StrictHttpModel):
    resposta: Literal["aceito", "recusado", "talvez", "pendente"]
    email: Optional[str] = None


class ListaCriar(StrictHttpModel):
    nome: str = Field(min_length=1, max_length=120)
    escopo: Literal["org", "usuario"] = "usuario"


class ListaAtualizar(StrictHttpModel):
    nome: Optional[str] = Field(default=None, min_length=1, max_length=120)
    posicao: Optional[float] = None


class TarefaCriar(StrictHttpModel):
    lista_id: str
    titulo: str = Field(min_length=1, max_length=1000)
    notas: Optional[str] = Field(default=None, max_length=20000)
    data: Optional[date] = None
    hora: Optional[time] = None
    fuso: str = "America/Sao_Paulo"
    duracao_minutos: int = Field(default=30, ge=1, le=1440)
    favorita: bool = False
    pai_id: Optional[str] = None
    lembretes: list[Lembrete] = Field(default_factory=list, max_length=10)

    @field_validator("hora")
    @classmethod
    def _sem_segundos(cls, v: Optional[time]) -> Optional[time]:
        return v.replace(second=0, microsecond=0) if v else v


class TarefaAtualizar(StrictHttpModel):
    lista_id: Optional[str] = None
    titulo: Optional[str] = Field(default=None, min_length=1, max_length=1000)
    notas: Optional[str] = Field(default=None, max_length=20000)
    data: Optional[date] = None
    hora: Optional[time] = None
    fuso: Optional[str] = None
    duracao_minutos: Optional[int] = Field(default=None, ge=1, le=1440)
    favorita: Optional[bool] = None
    lembretes: Optional[list[Lembrete]] = Field(default=None, max_length=10)
    versao: Optional[int] = None


class Concluir(StrictHttpModel):
    concluida: bool = True


class Reordenar(StrictHttpModel):
    depois_de: Optional[str] = None
    lista_id: Optional[str] = None
    pai_id: Optional[str] = None
    mudar_pai: bool = False


class Conectar(StrictHttpModel):
    escopo: Literal["org", "usuario"] = "usuario"


class VinculoCriar(StrictHttpModel):
    conexao_id: str
    calendario_id: str
    google_calendar_id: str = Field(min_length=1, max_length=1024)
    google_calendar_nome: Optional[str] = Field(default=None, max_length=500)
    direcao: Literal["bidirecional", "enviar", "receber"] = "bidirecional"
    enviar_convites: EnviarConvites = "all"


class VinculoAtualizar(StrictHttpModel):
    direcao: Optional[Literal["bidirecional", "enviar", "receber"]] = None
    enviar_convites: Optional[EnviarConvites] = None


__all__ = [
    "CalendarioAtualizar",
    "CalendarioCriar",
    "CompromissoAtualizar",
    "CompromissoCriar",
    "Concluir",
    "Conectar",
    "Convidado",
    "Cor",
    "EnviarConvites",
    "Lembrete",
    "ListaAtualizar",
    "ListaCriar",
    "Mover",
    "Reordenar",
    "Rsvp",
    "TarefaAtualizar",
    "TarefaCriar",
    "VinculoAtualizar",
    "VinculoCriar",
]
