"""Request bodies of the partner-corretor API. Responses are plain dicts built by ``service``."""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ParceiroNovo(BaseModel):
    """A partner corretor to register: the owner's minimum (nome, CPF, RG, e-mail, telefone, the agency)."""

    model_config = ConfigDict(extra="forbid")

    nome: str = Field(min_length=2, max_length=120)
    cpf: str = Field(min_length=11, max_length=20)
    rg: str = Field(min_length=3, max_length=20)
    email: str = Field(min_length=5, max_length=254)
    telefone: str = Field(min_length=8, max_length=32)
    #: the agency they represent, by name: an existing partner agency (same folded name) or a new one
    imobiliaria: str = Field(min_length=1, max_length=120)
    imobiliaria_cnpj: Optional[str] = Field(default=None, max_length=20)
    creci: Optional[str] = Field(default=None, max_length=30)


class ParceiroPatch(BaseModel):
    """Edit: only the fields sent change. A blank CPF / RG keeps the stored one (the screen never sees the digits)."""

    model_config = ConfigDict(extra="forbid")

    nome: Optional[str] = Field(default=None, min_length=2, max_length=120)
    cpf: Optional[str] = Field(default=None, max_length=20)
    rg: Optional[str] = Field(default=None, max_length=20)
    email: Optional[str] = Field(default=None, min_length=5, max_length=254)
    telefone: Optional[str] = Field(default=None, min_length=8, max_length=32)
    imobiliaria: Optional[str] = Field(default=None, min_length=1, max_length=120)
    imobiliaria_cnpj: Optional[str] = Field(default=None, max_length=20)
    creci: Optional[str] = Field(default=None, max_length=30)
