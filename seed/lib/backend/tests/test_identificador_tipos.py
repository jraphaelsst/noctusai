"""Pydantic identifier types: ONE stored form per type, asserted strictly (KB § PATTERNS/common/canonical-identifiers.md).

Telefone -> E.164 (``+5511994573387``); CPF -> ``000.000.000-00``; CNPJ -> ``00.000.000/0000-00``.
A value that does not fit is a validation error, never a guess and never a silent passthrough.
"""
from __future__ import annotations

from typing import Optional

import pytest
from pydantic import BaseModel, ValidationError

from noctusai_lib.primitives.identificador_tipos import CNPJ, CPF, Telefone

CPF_VALIDO = "412.954.238-98"  # the shared case table's canonical CPF
CNPJ_VALIDO = "11.222.333/0001-81"


class Pessoa(BaseModel):
    tel: Telefone
    cpf: CPF
    cnpj: Optional[CNPJ] = None


@pytest.mark.parametrize(
    "raw",
    ["+5511994573387", "11 99457.3387", "(11) 99457-3387", "011994573387", "5511994573387", 11994573387],
)
def test_telefone_every_spelling_is_stored_as_e164(raw):
    assert Pessoa(tel=raw, cpf=CPF_VALIDO).tel == "+5511994573387"


@pytest.mark.parametrize("raw", ["1199457", "não informado", "", "+55115072510"])
def test_telefone_unresolvable_is_rejected(raw):
    with pytest.raises(ValidationError):
        Pessoa(tel=raw, cpf=CPF_VALIDO)


@pytest.mark.parametrize("raw", ["412.954.238-98", "41295423898", " 412 954 238 98 "])
def test_cpf_every_spelling_is_stored_punctuated(raw):
    assert Pessoa(tel="+5511994573387", cpf=raw).cpf == "412.954.238-98"


@pytest.mark.parametrize("raw", ["412.954.238-99", "111.111.111-11", "123", "", "abc"])
def test_cpf_bad_check_digit_or_shape_is_rejected(raw):
    with pytest.raises(ValidationError):
        Pessoa(tel="+5511994573387", cpf=raw)


def test_cpf_rejects_a_cnpj_instead_of_storing_it():
    with pytest.raises(ValidationError):
        Pessoa(tel="+5511994573387", cpf=CNPJ_VALIDO)


@pytest.mark.parametrize("raw", ["11.222.333/0001-81", "11222333000181"])
def test_cnpj_every_spelling_is_stored_punctuated(raw):
    assert Pessoa(tel="+5511994573387", cpf=CPF_VALIDO, cnpj=raw).cnpj == "11.222.333/0001-81"


def test_cnpj_alphanumeric_is_accepted_in_punctuated_form():
    # the 2026 alphanumeric CNPJ: 12 alnum base + 2 digits; reuse the registry's own canonical reading
    from noctusai_lib.primitives import identificador as ident

    leitura = ident.ler("cnpj", "12.ABC.345/01DE-35")
    assert leitura.cabe, "fixture must be a valid alphanumeric CNPJ for this test to mean anything"
    assert Pessoa(tel="+5511994573387", cpf=CPF_VALIDO, cnpj="12ABC34501DE35").cnpj == "12.ABC.345/01DE-35"


def test_cnpj_bad_check_digit_is_rejected_and_cpf_is_not_a_cnpj():
    with pytest.raises(ValidationError):
        Pessoa(tel="+5511994573387", cpf=CPF_VALIDO, cnpj="11.222.333/0001-82")
    with pytest.raises(ValidationError):
        Pessoa(tel="+5511994573387", cpf=CPF_VALIDO, cnpj=CPF_VALIDO)


def test_optional_none_passes_through_and_stored_form_is_idempotent():
    p = Pessoa(tel="+5511994573387", cpf=CPF_VALIDO)
    assert p.cnpj is None
    again = Pessoa(**p.model_dump())
    assert again == p


def test_error_message_never_echoes_the_document_value():
    with pytest.raises(ValidationError) as exc:
        Pessoa(tel="+5511994573387", cpf="412.954.238-99")
    msgs = " ".join(str(e["msg"]) for e in exc.value.errors())
    assert "412" not in msgs and "238" not in msgs


def test_json_schema_documents_the_stored_form():
    schema = Pessoa.model_json_schema()
    assert "E.164" in schema["properties"]["tel"]["description"]
    assert "000.000.000-00" in schema["properties"]["cpf"]["description"]


def test_stored_form_matches_the_registry_canonical_exactly():
    from noctusai_lib.primitives import identificador as ident
    from noctusai_lib.primitives.phone import normalize_phone

    p = Pessoa(tel="(11) 99457-3387", cpf="41295423898", cnpj="11222333000181")
    assert p.tel == normalize_phone("(11) 99457-3387")
    assert p.cpf == ident.canonico("cpf", "41295423898")
    assert p.cnpj == ident.canonico("cnpj", "11222333000181")
