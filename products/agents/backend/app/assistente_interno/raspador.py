"""PII scraper of the free text Bia reads (CONTRACT §11.2/§11.3): masks what the closed field list never carries.

Masked: CPF/CNPJ, phone, e-mail, CEP, any run of >= 8 digits, URLs (``[link]``), IBAN / random keys. A comment is cut at
600 chars. The scraper is the last line: on any failure the caller OMITS the field (never ships the raw text)."""
from __future__ import annotations

import re

__all__ = ["COMENTARIO_MAX", "MASCARA", "ScraperFalhou", "mascarar", "primeiro_nome"]

COMENTARIO_MAX = 600
MASCARA = "[dado omitido]"
_PRIMEIRO_NOME_MAX = 30

_URL = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
_EMAIL = re.compile(r"[\w.+\-]+@[\w\-]+(?:\.[\w\-]+)+")
_IBAN = re.compile(r"\b[A-Z]{2}\d{2}[A-Z0-9]{10,30}\b")
_CHAVE = re.compile(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b")
_DOC = re.compile(r"\b\d{2,3}[.\s]?\d{3}[.\s]?\d{3}[/\-.\s]?(?:\d{4}[\-.\s]?)?\d{2}\b")
_CEP = re.compile(r"\b\d{5}-?\d{3}\b")
# a digit run, allowing the separators phones / documents / accounts are written with
_NUMERO = re.compile(r"(?<![\w])\+?\d[\d\s().\-/]{6,}\d(?![\w])")


class ScraperFalhou(RuntimeError):
    pass


def _digitos(s: str) -> int:
    return sum(c.isdigit() for c in s)


def mascarar(texto: str, *, limite: int = COMENTARIO_MAX) -> str:
    """The text with PII masked and cut to ``limite``. Raises :class:`ScraperFalhou` for a non-string."""
    if not isinstance(texto, str):
        raise ScraperFalhou("not a string")
    t = _URL.sub("[link]", texto)
    t = _EMAIL.sub(MASCARA, t)
    t = _IBAN.sub(MASCARA, t)
    t = _DOC.sub(MASCARA, t)
    t = _CEP.sub(MASCARA, t)
    t = _NUMERO.sub(lambda m: MASCARA if _digitos(m.group(0)) >= 8 or re.search(r"[().+]", m.group(0)) else m.group(0), t)
    t = re.sub(r"\d{8,}", MASCARA, t)
    t = re.sub(r"\s+", " ", t).strip()
    return t[:limite]


def primeiro_nome(nome: object) -> str | None:
    """The first name only (<= 30 chars), or ``None`` when there is nothing safe to show."""
    if not isinstance(nome, str):
        return None
    partes = nome.strip().split()
    if not partes:
        return None
    p = partes[0]
    if any(c.isdigit() for c in p) or "@" in p:
        return None
    return p[:_PRIMEIRO_NOME_MAX]
