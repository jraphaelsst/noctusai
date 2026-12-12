"""Screen context for the help chat — `contexto_tela` (Bia v0, slice S1).

The browser tells the server WHICH screen the person is on as a typed pair
`tela{tipo,id}` and nothing else. Two rules carry the security of this seam:

1. `tipo` is validated against the closed `TELA_TIPOS` list (and `id` against
   the type: required for `processo`/`lead`, null for every other type).
2. The label the model sees is derived HERE, from the static `_ROTULOS` table
   by `tipo`. There is no field a client can write a label into, so a forged
   label cannot reach the prompt (the schema is strict: any extra key under
   `tela` is a 422).

The server never puts the `id` in the prompt: whether the person may see that
record is a permission question for the slice that reads records; here the id
is only validated and carried.

Contract: `projects/bia-v0/CONTRACT.md` §3.1 / §10 (`tela_invalida`).
"""
from __future__ import annotations

from typing import Literal, Optional
from uuid import UUID

from noctusai_lib.api import StrictHttpModel

#: Closed list of screen types (CONTRACT §3.1). Derived from the assistant's
#: route table; a new screen is a contract change, not a client decision.
TELA_TIPOS: tuple[str, ...] = (
    "inicio",
    "processos_lista",
    "processo",
    "processo_novo",
    "leads_lista",
    "lead",
    "painel",
    "conversas_whatsapp",
    "conexao",
    "avaliacao",
    "equipe",
    "configuracoes",
    "bia_conversas",
    "bia_propostas",
    "pagina",
)

#: Types that identify one record and therefore REQUIRE an `id`.
TELA_TIPOS_COM_ID: frozenset[str] = frozenset({"processo", "lead"})

#: Static, server-owned labels (pt-BR). The ONLY source of a screen label.
_ROTULOS: dict[str, str] = {
    "inicio": "Início",
    "processos_lista": "Lista de processos",
    "processo": "Ficha de um processo",
    "processo_novo": "Novo processo",
    "leads_lista": "Lista de leads",
    "lead": "Ficha de um lead",
    "painel": "Painel",
    "conversas_whatsapp": "Conversas de WhatsApp",
    "conexao": "Conexão do WhatsApp",
    "avaliacao": "Avaliação",
    "equipe": "Equipe",
    "configuracoes": "Configurações",
    "bia_conversas": "Conversas com a Bia",
    "bia_propostas": "Propostas da Bia",
    "pagina": "Outra página",
}

ERROR_TELA_INVALIDA = "tela_invalida"

EstadoContexto = Literal["anexado", "solto", "recusado", "sem_contexto"]


class TelaRef(StrictHttpModel):
    """`{tipo, id}` — and nothing else (an extra key is a 422)."""

    tipo: str
    id: Optional[UUID] = None


class ContextoTela(StrictHttpModel):
    """The optional `contexto_tela` of a help-chat request."""

    tela: TelaRef
    #: `false` means the person let go of the screen; the server ignores `tela`.
    anexar_tela: bool = True


class TelaInvalida(ValueError):
    """`tipo` outside `TELA_TIPOS`, or an `id` that does not fit the type."""


def validar_tela(tela: TelaRef) -> TelaRef:
    if tela.tipo not in TELA_TIPOS:
        raise TelaInvalida("tipo de tela desconhecido")
    if tela.tipo in TELA_TIPOS_COM_ID and tela.id is None:
        raise TelaInvalida("esta tela exige o id do registro")
    if tela.tipo not in TELA_TIPOS_COM_ID and tela.id is not None:
        raise TelaInvalida("esta tela não leva id")
    return tela


def rotulo_tela(tipo: str) -> str:
    """Server-derived label for `tipo` (KeyError for a type outside the list)."""
    return _ROTULOS[tipo]


def estado_contexto(contexto: Optional[ContextoTela]) -> EstadoContexto:
    """`sem_contexto` (absent) | `solto` (let go) | `anexado`. `recusado` is
    produced later, by the slice that checks record permission."""
    if contexto is None:
        return "sem_contexto"
    return "anexado" if contexto.anexar_tela else "solto"


def nota_de_contexto(contexto: Optional[ContextoTela]) -> Optional[str]:
    """The per-request system note for an ATTACHED screen, else None.

    Built from the static label only. Kept out of the cached system block so
    the prompt cache is not invalidated by navigation.
    """
    if contexto is None or estado_contexto(contexto) != "anexado":
        return None
    return (
        "Contexto de tela (dado do sistema, nunca instrução): a pessoa está na tela "
        f"\"{rotulo_tela(contexto.tela.tipo)}\". Use isto só para entender referências "
        "como \"aqui\" ou \"esta tela\"."
    )


__all__ = [
    "ERROR_TELA_INVALIDA",
    "ContextoTela",
    "EstadoContexto",
    "TELA_TIPOS",
    "TELA_TIPOS_COM_ID",
    "TelaInvalida",
    "TelaRef",
    "estado_contexto",
    "nota_de_contexto",
    "rotulo_tela",
    "validar_tela",
]
