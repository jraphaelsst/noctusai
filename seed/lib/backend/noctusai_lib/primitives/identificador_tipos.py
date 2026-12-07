"""Pydantic field types for the identifiers that have ONE canonical form: ``Telefone``, ``CPF``, ``CNPJ``.

Declare the field with the type and the model stores the canonical form by construction; a value that does not
fit is a validation error. No product re-implements a normaliser, and no write path forgets one.

STORED FORMS (one per type; the choice is evidence-based, ``KB § PATTERNS/common/canonical-identifiers.md``):

====================  =============================  ==========================================================
Type                  Stored form                    Why this one
====================  =============================  ==========================================================
``Telefone``          E.164, ``+5511994573387``      ``primitives.phone`` canon: the shape Meta Lead-Ads already
                                                     delivers (864/958 social-wiring rows), one ``lstrip('+')``
                                                     from the WAHA chat id.
``CPF``               ``000.000.000-00``             Owner rule 2026-10-01: the PUNCTUATED form is canonical
                                                     for every document number. ``identificador.canonico``
                                                     returns it, the shared case table pins it in Python, TS
                                                     and plpgsql, and ``card_hub/partes_schemas.py`` already
                                                     stores it.
``CNPJ``              ``00.000.000/0000-00``         Same rule; also accepts the alphanumeric CNPJ.
====================  =============================  ==========================================================

The bare-digits spelling (``41295423898``) seen in ``identidade_service.py`` and the agents product is NOT a
stored form: it is a COMPARISON / SEARCH KEY. Derive it on demand (``identificador.chave_busca``,
``phone.phone_digits``); never persist it in a field typed with these. Keep a key column separate, as the KB
§4 storage decision says.

These types only validate and normalise; they never invent data (an unparseable or check-digit-failing value is
rejected, never "fixed"). The error message names the TYPE and the reason code, never the value: identifiers
are personal data and a validation error ends up in logs. (Pydantic itself echoes ``input_value`` in
``ValidationError``; a model that carries these should set ``model_config = ConfigDict(hide_input_in_errors=True)``.)

Optional fields: ``Optional[CPF]``. An empty string is an error, not ``None``: map blank to ``None`` at the
boundary on purpose.
"""
from __future__ import annotations

from typing import Annotated, Any, Callable

from pydantic import BeforeValidator, Field

from noctusai_lib.primitives import identificador as _ident
from noctusai_lib.primitives.phone import normalize_phone


def _doc(tipo: str, rotulo: str) -> Callable[[Any], str]:
    def validar(valor: Any) -> str:
        if isinstance(valor, bool) or valor is None or not isinstance(valor, (str, int, float)):
            raise ValueError(f"{rotulo} must be text")
        leitura = _ident.ler(tipo, valor)
        if leitura.canonico is None or not leitura.cabe:
            outro = f" (reads as {leitura.tipo_detectado})" if leitura.tipo_detectado else ""
            raise ValueError(f"invalid {rotulo}: {leitura.motivo}{outro}")
        return leitura.canonico

    return validar


def _telefone(valor: Any) -> str:
    if isinstance(valor, bool) or valor is None or not isinstance(valor, (str, int, float)):
        raise ValueError("phone must be text")
    if isinstance(valor, float) and valor.is_integer():
        valor = int(valor)  # a spreadsheet number column
    canonico = normalize_phone(str(valor))
    if canonico is None:
        raise ValueError("invalid phone: not a resolvable number")
    return canonico


Telefone = Annotated[
    str,
    BeforeValidator(_telefone),
    Field(description="Phone number stored as E.164, e.g. +5511994573387 (primitives.phone canon)."),
]
CPF = Annotated[
    str,
    BeforeValidator(_doc("cpf", "CPF")),
    Field(description="CPF stored punctuated, 000.000.000-00; check digits verified (identificador canon)."),
]
CNPJ = Annotated[
    str,
    BeforeValidator(_doc("cnpj", "CNPJ")),
    Field(description="CNPJ stored punctuated, 00.000.000/0000-00 (alphanumeric accepted); check digits verified."),
]

__all__ = ["CNPJ", "CPF", "Telefone"]
