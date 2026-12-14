"""Who should have collected a document, who handed it over and how: ONE vocabulary for the lead's documents (`pre_venda.documentos`)
and the sale's documents (`processos.documentos`), so a report reads both flows the same way.

Every staff upload of a checklist document records, on its row and on its `documento_anexado` event (ids/enums only, LGPD):
  - `responsavel_coleta_tipo`        corretor | escritorio -- who SHOULD HAVE collected it (required on a staff upload);
  - `responsavel_coleta_corretor_id` the roster broker (`lead_corretores.id`) when the type is `corretor`;
  - `recebido_de_corretor_id`        optional: the roster broker who actually handed it over;
  - `canal`                          optional: how it arrived (whatsapp | email | presencial | sistema | outro).
The screen pre-fills the broker of the case (one click). Brokers are a roster (`lead_corretores`), not users: a processo's broker login is
mapped to the roster through `lead_corretores.user_id` (the same read the lead uses).

The rule lives here; each module turns a `ColetaRecusada` into its own error envelope (same code, same message, same field key).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal, Optional

#: How a document reached the office.
CANAIS: tuple[str, ...] = ("whatsapp", "email", "presencial", "sistema", "outro")
#: Who should have collected it.
TIPOS_RESPONSAVEL: tuple[str, ...] = ("corretor", "escritorio")
#: The four fields, in the order they are recorded.
CAMPOS: tuple[str, ...] = ("responsavel_coleta_tipo", "responsavel_coleta_corretor_id", "recebido_de_corretor_id", "canal")

Canal = Literal["whatsapp", "email", "presencial", "sistema", "outro"]
TipoResponsavel = Literal["corretor", "escritorio"]

assert set(Canal.__args__) == set(CANAIS) and set(TipoResponsavel.__args__) == set(TIPOS_RESPONSAVEL), "one list per enum"


@dataclass
class ColetaRecusada(Exception):
    """A refused origin: `codigo` (campo_invalido | corretor_invalido), the pt-BR `mensagem` (None = the module's default for the code) and
    the field it is about."""
    codigo: str
    chave: str
    mensagem_campo: str
    mensagem: Optional[str] = None
    campos: list[dict[str, str]] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.campos = [{"chave": self.chave, "mensagem": self.mensagem_campo}]


def validar(body: dict[str, Any], roster_ativo: set[str], *, exige_responsavel: bool = True) -> None:
    """Check the four fields of a staff upload against the org's ACTIVE roster. Raises `ColetaRecusada`; returns None when valid.
    `exige_responsavel=False` (a file that is no checklist document, e.g. the contract the office drafted) lets the type be omitted,
    but a value that IS sent is still checked."""
    tipo, quem = body.get("responsavel_coleta_tipo"), body.get("responsavel_coleta_corretor_id")
    if tipo is None:
        if exige_responsavel:
            raise ColetaRecusada("campo_invalido", "responsavel_coleta_tipo", "Escolha o corretor ou o escritório.",
                                 "Diga quem deveria ter coletado este documento.")
        if quem:
            raise ColetaRecusada("corretor_invalido", "responsavel_coleta_corretor_id", "Escolha um corretor ativo da lista.")
    elif (tipo == "corretor") != bool(quem) or (quem and quem not in roster_ativo):
        raise ColetaRecusada("corretor_invalido", "responsavel_coleta_corretor_id", "Escolha um corretor ativo da lista.")
    if body.get("recebido_de_corretor_id") and body["recebido_de_corretor_id"] not in roster_ativo:
        raise ColetaRecusada("corretor_invalido", "recebido_de_corretor_id", "Escolha um corretor ativo da lista.")


def do_corretor(corretor_id: Optional[str]) -> dict[str, Any]:
    """The four fields of a broker's OWN upload: he collected it and handed it over himself, through the system."""
    return {"responsavel_coleta_tipo": "corretor", "responsavel_coleta_corretor_id": corretor_id,
            "recebido_de_corretor_id": corretor_id, "canal": "sistema"}


def campos_de(fonte: dict[str, Any]) -> dict[str, Any]:
    """The four fields of a row / event / body (missing = None)."""
    return {k: fonte.get(k) for k in CAMPOS}


def ativos(roster: list[dict[str, Any]]) -> set[str]:
    return {str(c["id"]) for c in roster if c.get("ativo", True)}
