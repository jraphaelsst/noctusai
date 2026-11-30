"""Field token format + the AAD contexts.

Token (a TEXT column, never bytea): ``enc:v1:<kid>:<b64url(nonce||ct||tag)>`` -- ``kid`` is the cofre id (the DEK).
AAD of a field: ``org_id|schema.table.column|row_id|cofre_id`` -- copying a token to another row, column, org or cofre
makes it unreadable (the AEAD tag fails). AAD of a media object: ``org_id|midia:<object path>|cofre_id``.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .aead import b64d, b64e
from .erros import AberturaFalhou

PREFIXO_TOKEN = "enc:v1:"
PREFIXO_MIDIA = b"NCFv1\x00"
_COLUNA_RE = re.compile(r"^[a-z_][a-z0-9_]*\.[a-z_][a-z0-9_]*\.[a-z_][a-z0-9_]*$")


def _sem_separador(nome: str, valor: str) -> str:
    texto = str(valor or "")
    if not texto or "|" in texto:
        raise ValueError(f"{nome} must be non-empty and contain no '|'")
    return texto


def validar_coluna(coluna: str) -> str:
    if not _COLUNA_RE.match(coluna or ""):
        raise ValueError(f"coluna must be 'schema.table.column', got {coluna!r}")
    return coluna


@dataclass(frozen=True)
class CampoCtx:
    """Where a field value lives. Every part is bound into the AAD."""

    org_id: str
    coluna: str
    row_id: str
    cofre_id: str

    def __post_init__(self) -> None:
        validar_coluna(self.coluna)
        for nome in ("org_id", "row_id", "cofre_id"):
            _sem_separador(nome, getattr(self, nome))

    def aad(self) -> bytes:
        return f"{self.org_id}|{self.coluna}|{self.row_id}|{self.cofre_id}".encode("utf-8")


@dataclass(frozen=True)
class MidiaCtx:
    """A media object (storage bucket path) encrypted under a cofre; the path is bound into the AAD."""

    org_id: str
    cofre_id: str
    caminho: str

    def __post_init__(self) -> None:
        for nome in ("org_id", "cofre_id", "caminho"):
            _sem_separador(nome, getattr(self, nome))

    def aad(self) -> bytes:
        return f"{self.org_id}|midia:{self.caminho}|{self.cofre_id}".encode("utf-8")


def e_selado(valor: object) -> bool:
    return isinstance(valor, str) and valor.startswith(PREFIXO_TOKEN)


def codificar(kid: str, blob: bytes) -> str:
    return f"{PREFIXO_TOKEN}{kid}:{b64e(blob)}"


def decodificar(token: str) -> tuple[str, bytes]:
    if not e_selado(token):
        raise AberturaFalhou("not a field_crypto token")
    kid, sep, corpo = token[len(PREFIXO_TOKEN):].partition(":")
    if not sep or not kid or not corpo:
        raise AberturaFalhou("malformed field_crypto token")
    return kid, b64d(corpo)


__all__ = ["CampoCtx", "MidiaCtx", "PREFIXO_MIDIA", "PREFIXO_TOKEN", "codificar", "decodificar", "e_selado",
           "validar_coluna"]
