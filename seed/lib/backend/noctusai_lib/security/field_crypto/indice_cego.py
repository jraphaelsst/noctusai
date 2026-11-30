"""Blind-index normalization: the SAME person typed two ways must produce the same index.

``cpf`` digits · ``cnpj`` alphanumerics upper (the 2026 alphanumeric CNPJ) · ``telefone`` E.164 via
`noctusai_lib.primitives.phone.normalize_phone` · ``email`` trim + lower · ``rg`` digits (+ a final ``X`` check digit)
+ UF (given in the value, ``"12.345.678-X SP"``, or as ``uf=``). A value that normalizes to nothing is REFUSED -- an
index of the empty string would match every blank.
"""
from __future__ import annotations

import re
from typing import Optional

from noctusai_lib.primitives.phone import normalize_phone

TIPOS_INDICE = ("cpf", "cnpj", "telefone", "email", "rg")
TAMANHO_INDICE_BYTES = 16
_UFS = frozenset(
    "AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split()
)


def _rg(valor: str, uf: Optional[str]) -> str:
    texto = valor.upper()
    m = re.search(r"([A-Z]{2})\s*$", texto)
    uf_valor = m.group(1) if m and m.group(1) in _UFS else None
    if uf_valor:
        texto = texto[: m.start()]
    uf_final = (uf or uf_valor or "").strip().upper()
    if uf_final not in _UFS:
        raise ValueError("rg blind index needs the issuing UF (uf= or a trailing UF in the value)")
    numero = re.sub(r"[^0-9X]", "", texto)
    if not numero or "X" in numero[:-1]:
        raise ValueError("rg has no digits")
    return numero + uf_final


def normalizar_para_indice(tipo: str, valor: object, *, uf: Optional[str] = None) -> str:
    texto = str(valor or "").strip()
    if tipo == "cpf":
        out = re.sub(r"\D", "", texto)
    elif tipo == "cnpj":
        out = re.sub(r"[^0-9A-Za-z]", "", texto).upper()
    elif tipo == "telefone":
        out = normalize_phone(texto) or ""
    elif tipo == "email":
        out = texto.lower()
        if "@" not in out:
            out = ""
    elif tipo == "rg":
        out = _rg(texto, uf)
    else:
        raise ValueError(f"unknown blind-index tipo {tipo!r}; expected one of {TIPOS_INDICE}")
    if not out:
        raise ValueError(f"{tipo} value normalizes to nothing; refusing to index it")
    return out


__all__ = ["TAMANHO_INDICE_BYTES", "TIPOS_INDICE", "normalizar_para_indice"]
