"""Vocabulary of the notification-dispatch organ (closed enums the DDL CHECKs mirror) + its value types."""
from __future__ import annotations

import re
import string
from dataclasses import dataclass, field
from datetime import time
from typing import Any, Mapping, Optional

CANAL_WHATSAPP = "whatsapp"
CANAL_EMAIL = "email"
CANAIS = (CANAL_WHATSAPP, CANAL_EMAIL)

STATUS_AGENDADA = "agendada"
STATUS_ENVIANDO = "enviando"
STATUS_ENVIADA = "enviada"
STATUS_PARCIAL = "parcial"
STATUS_FALHOU = "falhou"
STATUS_CANCELADA = "cancelada"
STATUS_SUPRIMIDA = "suprimida"
STATUSES = (STATUS_AGENDADA, STATUS_ENVIANDO, STATUS_ENVIADA, STATUS_PARCIAL, STATUS_FALHOU, STATUS_CANCELADA, STATUS_SUPRIMIDA)
FINAIS = (STATUS_ENVIADA, STATUS_PARCIAL, STATUS_FALHOU, STATUS_CANCELADA, STATUS_SUPRIMIDA)

EV_AGENDADA = "agendada"
EV_REAGENDADA = "reagendada"
EV_CANCELADA = "cancelada"
EV_EM_ENVIO = "em_envio"
EV_ENVIADA = "enviada"
EV_FALHOU = "falhou"
EV_SUPRIMIDA = "suprimida"
EV_ADIADA = "adiada"
EV_LIDA = "lida"
EV_PREFERENCIAS = "preferencias_alteradas"
EV_CONFIG = "config_alterada"
EVENTOS = (EV_AGENDADA, EV_REAGENDADA, EV_CANCELADA, EV_EM_ENVIO, EV_ENVIADA, EV_FALHOU, EV_SUPRIMIDA, EV_ADIADA, EV_LIDA,
           EV_PREFERENCIAS, EV_CONFIG)

MODO_DESLIGADO = "desligado"
MODO_SOMENTE_DONO = "somente_dono"
MODO_EQUIPE = "equipe"
MODOS = (MODO_DESLIGADO, MODO_SOMENTE_DONO, MODO_EQUIPE)
#: kill switch per org: ON, but only the owner receives -- until the org widens it to its team
MODO_PADRAO = MODO_SOMENTE_DONO

PRINCIPAL_USER = "user"
PRINCIPAL_AGENT = "agent"
PRINCIPAL_KINDS = (PRINCIPAL_USER, PRINCIPAL_AGENT)

#: who may receive: internal staff only (org members) -- never leads / customers
AUDIENCIA_INTERNO = "interno"
AUDIENCIAS = (AUDIENCIA_INTERNO,)

FUSO_PADRAO = "America/Sao_Paulo"
_TIPO = re.compile(r"^[a-z][a-z0-9_]{0,38}(\.[a-z][a-z0-9_]{0,38}){0,2}$")
_FIELD = re.compile(r"^[a-z_][a-z0-9_]*$")
_REF_KIND = re.compile(r"^[a-z][a-z0-9_]{0,39}$")


def validar_tipo(tipo: str) -> str:
    if not isinstance(tipo, str) or not _TIPO.match(tipo):
        raise ValueError(f"notification tipo {tipo!r} must be dotted lowercase words (e.g. 'agenda.lembrete')")
    return tipo


@dataclass(frozen=True)
class Principal:
    """Who a notification is for: a platform user (or, later, an agent). `id` is the user/agent id as text."""

    kind: str
    id: str

    def __post_init__(self) -> None:
        if self.kind not in PRINCIPAL_KINDS:
            raise ValueError(f"principal kind must be one of {PRINCIPAL_KINDS}, got {self.kind!r}")
        if not str(self.id or "").strip():
            raise ValueError("principal id is empty")

    @classmethod
    def user(cls, user_id: Any) -> "Principal":
        return cls(PRINCIPAL_USER, str(user_id))


@dataclass(frozen=True)
class Ref:
    """What a notification is ABOUT (an agenda event, a task, a demand): the host's own kind + id."""

    kind: str
    id: str

    def __post_init__(self) -> None:
        if not _REF_KIND.match(self.kind or ""):
            raise ValueError(f"ref kind {self.kind!r} must be a lowercase word")
        if not str(self.id or "").strip():
            raise ValueError("ref id is empty")


def template_fields(texto: str) -> tuple[str, ...]:
    """The `{campo}` placeholders of a template -- plain identifiers only (no attribute/index access, no conversions)."""
    out: list[str] = []
    for _lit, name, spec, conv in string.Formatter().parse(texto):
        if name is None:
            continue
        if not _FIELD.match(name) or spec or conv:
            raise ValueError(f"template placeholder {{{name}}} must be a bare lowercase identifier")
        out.append(name)
    return tuple(dict.fromkeys(out))


@dataclass(frozen=True)
class Template:
    """One channel's pt-BR message. `assunto` is the email subject (required for email, ignored by WhatsApp)."""

    texto: str
    assunto: Optional[str] = None

    def __post_init__(self) -> None:
        if not self.texto.strip():
            raise ValueError("template texto is empty")
        template_fields(self.texto)
        if self.assunto is not None:
            template_fields(self.assunto)

    @property
    def campos(self) -> tuple[str, ...]:
        assunto = template_fields(self.assunto) if self.assunto else ()
        return tuple(dict.fromkeys(template_fields(self.texto) + assunto))


@dataclass(frozen=True)
class TipoNotificacao:
    """One notification kind, declared as DATA: what it is, where it may go, what it says per channel, whether an org has it
    on by default, and who may receive it. `titulo`/`descricao`/`gatilho` are shown verbatim on core's Notificações page."""

    tipo: str
    titulo: str
    descricao: str
    gatilho: str
    canais_permitidos: tuple[str, ...]
    templates: Mapping[str, Template]
    ativo_padrao: bool = True
    audiencia: str = AUDIENCIA_INTERNO

    def __post_init__(self) -> None:
        validar_tipo(self.tipo)
        for name in ("titulo", "descricao", "gatilho"):
            if not getattr(self, name).strip():
                raise ValueError(f"tipo {self.tipo!r}: {name} is empty")
        if not self.canais_permitidos or set(self.canais_permitidos) - set(CANAIS):
            raise ValueError(f"tipo {self.tipo!r}: canais_permitidos must be a non-empty subset of {CANAIS}")
        if set(self.templates) != set(self.canais_permitidos):
            raise ValueError(f"tipo {self.tipo!r}: one template per allowed channel (got {sorted(self.templates)})")
        email = self.templates.get(CANAL_EMAIL)
        if email is not None and not (email.assunto or "").strip():
            raise ValueError(f"tipo {self.tipo!r}: the email template needs an assunto")
        if self.audiencia not in AUDIENCIAS:
            raise ValueError(f"tipo {self.tipo!r}: audiencia must be one of {AUDIENCIAS}")

    @property
    def core_kind(self) -> str:
        """The key on core's notification catalog (`[a-z0-9_]`): dots become underscores."""
        return self.tipo.replace(".", "_")

    def as_dict(self) -> dict:
        return {
            "tipo": self.tipo, "titulo": self.titulo, "descricao": self.descricao, "gatilho": self.gatilho,
            "canais_permitidos": list(self.canais_permitidos), "ativo_padrao": self.ativo_padrao, "audiencia": self.audiencia,
            "templates": {c: {"texto": t.texto, "assunto": t.assunto, "campos": list(t.campos)} for c, t in self.templates.items()},
        }


@dataclass(frozen=True)
class Mensagem:
    texto: str
    assunto: Optional[str] = None
    html: Optional[str] = None
    #: "template" | "agente:<agent_key>" -- who composed it (recorded on the event)
    composto_por: str = "template"


@dataclass(frozen=True)
class Preferencias:
    """A principal's delivery preferences in one org."""

    principal: Principal
    canais: tuple[str, ...] = CANAIS
    whatsapp_e164: Optional[str] = None
    email: Optional[str] = None
    silencio_inicio: Optional[time] = None
    silencio_fim: Optional[time] = None
    fuso: str = FUSO_PADRAO
    tipos_desligados: tuple[str, ...] = ()
    ativo: bool = True

    def endereco(self, canal: str) -> Optional[str]:
        if canal == CANAL_WHATSAPP:
            return self.whatsapp_e164
        if canal == CANAL_EMAIL:
            return self.email
        return None


@dataclass(frozen=True)
class ConfigOrg:
    """An org's switch: `modo` (desligado | somente_dono | equipe) and per-tipo on/off overrides of `ativo_padrao`."""

    modo: str = MODO_PADRAO
    tipos: Mapping[str, bool] = field(default_factory=dict)


__all__ = [
    "AUDIENCIAS", "AUDIENCIA_INTERNO", "CANAIS", "CANAL_EMAIL", "CANAL_WHATSAPP", "ConfigOrg", "EVENTOS", "EV_ADIADA", "EV_AGENDADA",
    "EV_CANCELADA", "EV_CONFIG", "EV_EM_ENVIO", "EV_ENVIADA", "EV_FALHOU", "EV_LIDA", "EV_PREFERENCIAS", "EV_REAGENDADA",
    "EV_SUPRIMIDA", "FINAIS", "FUSO_PADRAO", "MODOS", "MODO_DESLIGADO", "MODO_EQUIPE", "MODO_PADRAO", "MODO_SOMENTE_DONO",
    "Mensagem", "PRINCIPAL_AGENT", "PRINCIPAL_KINDS", "PRINCIPAL_USER", "Preferencias", "Principal", "Ref", "STATUSES",
    "STATUS_AGENDADA", "STATUS_CANCELADA", "STATUS_ENVIADA", "STATUS_ENVIANDO", "STATUS_FALHOU", "STATUS_PARCIAL",
    "STATUS_SUPRIMIDA", "Template", "TipoNotificacao", "template_fields", "validar_tipo",
]
