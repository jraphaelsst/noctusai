"""The subject of a chat window: who (by id), their phone canonicalized, the WhatsApp chat id, and the frente.

The phone goes through the seed's ONE phone canon (`noctusai_lib.primitives.phone.normalize_phone`, E.164) before
anything is sent: a malformed number is refused here (`TelefoneInvalido`), never guessed. The WhatsApp id is the bare
digits + `@c.us`; when the conversation already exists under the other Brazilian 9th-digit spelling, the stored chat id
wins (`repository.chat_existente`), so the window shows the stored history instead of starting a twin chat.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from noctusai_lib.primitives.phone import br_mobile_variants, normalize_phone

TipoContato = Literal["lead", "cliente", "corretor"]
Frente = Literal[
    "leads_followup", "agenda", "central_demandas", "publicacao_imoveis", "manutencao_carteira", "permutas", "campanhas",
    "redes_sociais", "juridico", "sistemas_controle",
]
#: The closed frente set (the one-agentic-ops fronts; same list as migration 381's CHECKs and the FE nav table).
FRENTES: tuple[str, ...] = Frente.__args__  # type: ignore[attr-defined]

#: The frente a chat belongs to, by the subject's kind: a lead is follow-up; a cliente / corretor is the demand desk.
FRENTE_DO_TIPO: dict[str, str] = {"lead": "leads_followup", "cliente": "central_demandas", "corretor": "central_demandas"}


class TelefoneInvalido(ValueError):
    """The subject's phone does not canonicalize to E.164."""


@dataclass(frozen=True)
class Contato:
    tipo: str
    ref: str
    nome: str | None
    telefone: str  # E.164, `+55...`
    #: the AREA the window was opened from (an inbox page / a module), when the caller names it
    area: str | None = None

    @property
    def frente(self) -> str:
        """The area's frente when given (the Jurídico inbox sends as `juridico`), else the subject's kind decides."""
        return self.area or FRENTE_DO_TIPO[self.tipo]

    @property
    def chat_id(self) -> str:
        """The default WhatsApp chat id (`<digits>@c.us`)."""
        return f"{self.telefone.lstrip('+')}@c.us"

    def chat_ids_candidatos(self) -> list[str]:
        """Every chat id this person may already have (the number as given first, then the 9th-digit twin)."""
        out = [f"{d}@c.us" for d in br_mobile_variants(self.telefone)]
        return out or [self.chat_id]


def contato_de(tipo: str, ref: str, nome: str | None, telefone: str | None, frente: str | None = None) -> Contato:
    """Build the canonical subject. Raises `TelefoneInvalido` when the phone is not a real number."""
    if tipo not in FRENTE_DO_TIPO:
        raise ValueError(f"tipo desconhecido: {tipo}")
    if frente is not None and frente not in FRENTES:
        raise ValueError(f"frente desconhecida: {frente}")
    canon = normalize_phone(telefone)
    if not canon:
        raise TelefoneInvalido("telefone_invalido")
    return Contato(tipo=tipo, ref=str(ref).strip(), nome=(nome or "").strip() or None, telefone=canon, area=frente)


__all__ = ["Contato", "FRENTES", "FRENTE_DO_TIPO", "Frente", "TelefoneInvalido", "TipoContato", "contato_de"]
