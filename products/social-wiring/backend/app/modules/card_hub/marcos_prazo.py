"""Marcos de prazo — the ONE vocabulary for "when does it happen" (migration vencimento_marcos).

Used by three places, never copied:

* a parcela's due date (`atendimento_negociacao_parcelas.vencimento_marco` +
  `vencimento_prazo_dias`; the 'data' marco keeps `vencimento` +
  `vencimento_precisao` dia|mes);
* the deal's deadline to sign the financing contract
  (`atendimento_negociacao_termos.financiamento_prazo_*`);
* the deal's deadline to sign the escritura (`escritura_prazo_*`).

Shape mirrors the posse clause (migration 114: `posse_prazo_dias` +
`posse_marco`): a MARCO (the reference event) plus an optional number of
DIAS CORRIDOS counted from it. `prazo_dias` null or 0 = at the marco itself
("na assinatura da escritura"); N > 0 = "em até N dias corridos a contar da
assinatura da escritura". The 'data' marco is a fixed calendar date and never
carries a prazo.

The FE reads the labels from `termos_opcoes.marcos_prazo` (the aggregate
GET), so the pt-BR wording of the options lives here once. The CONTRACT
wording (genitive / concomitant phrasing) lives in
`contrato_gerador.frases.marco_prazo_texto`, keyed by this same vocabulary.
"""
from __future__ import annotations

from datetime import date
from typing import Any, Literal, Optional

from noctusai_lib.primitives.exceptions import ValidationError_

MARCO_DATA = "data"
MARCO_BOLETO_FINANCIAMENTO = "apresentacao_boleto_financiamento"
MARCO_CONTRATO_PARTICULAR = "assinatura_contrato_particular"
MARCO_ESCRITURA = "assinatura_escritura"
MARCO_CONTRATO_FINANCIAMENTO = "assinatura_contrato_financiamento"

#: The closed set, in the order the deal usually happens.
MARCOS_PRAZO: tuple[str, ...] = (
    MARCO_DATA,
    MARCO_CONTRATO_PARTICULAR,
    MARCO_BOLETO_FINANCIAMENTO,
    MARCO_CONTRATO_FINANCIAMENTO,
    MARCO_ESCRITURA,
)
#: The marcos that are EVENTS (accept a prazo in dias corridos).
MARCOS_EVENTO: tuple[str, ...] = tuple(m for m in MARCOS_PRAZO if m != MARCO_DATA)
#: The marcos that only exist when the deal is financed.
MARCOS_DO_FINANCIAMENTO: frozenset[str] = frozenset(
    {MARCO_BOLETO_FINANCIAMENTO, MARCO_CONTRATO_FINANCIAMENTO}
)

#: The HTTP boundary's Literal — kept equal to `MARCOS_PRAZO` by a test.
MarcoPrazo = Literal[
    "data",
    "assinatura_contrato_particular",
    "apresentacao_boleto_financiamento",
    "assinatura_contrato_financiamento",
    "assinatura_escritura",
]

#: Option labels (pt-BR) the editor renders.
ROTULOS: dict[str, str] = {
    MARCO_DATA: "Em uma data",
    MARCO_CONTRATO_PARTICULAR: "Na assinatura do contrato particular",
    MARCO_BOLETO_FINANCIAMENTO: "Na apresentação do boleto do financiamento",
    MARCO_CONTRATO_FINANCIAMENTO: "Na assinatura do contrato de financiamento",
    MARCO_ESCRITURA: "Na assinatura da escritura",
}


def opcoes() -> list[dict[str, Any]]:
    """`[{chave, rotulo, aceita_prazo_dias}]` in vocabulary order — what the
    editor renders (served read-only in `termos_opcoes.marcos_prazo`)."""
    return [
        {"chave": m, "rotulo": ROTULOS[m], "aceita_prazo_dias": m != MARCO_DATA}
        for m in MARCOS_PRAZO
    ]


def _data_iso(valor: Any, campo: str, rotulo: str) -> Optional[str]:
    if valor is None or valor == "":
        return None
    if isinstance(valor, date):
        return valor.isoformat()
    try:
        return date.fromisoformat(str(valor)[:10]).isoformat()
    except ValueError:
        raise ValidationError_(f"data {rotulo} inválida", field=campo) from None


def validar(
    marco: Optional[str],
    prazo_dias: Any,
    data: Any,
    *,
    campo_marco: str,
    campo_prazo: str,
    campo_data: str,
    rotulo: str,
    proibido: Optional[str] = None,
) -> tuple[Optional[str], Optional[int], Optional[str]]:
    """`(marco, prazo_dias, data_iso)` as stored, or a named pt-BR 400.

    `rotulo` is a genitive phrase ("do vencimento da parcela", "do prazo do
    financiamento") the messages append to.

    Refuses what is WRONG, never what is missing (a deadline drafted later is
    fine): a marco outside the vocabulary; a marco that is its own deadline
    (`proibido`: the financing deadline cannot be "na assinatura do contrato
    de financiamento"); a negative or non-integer prazo; a prazo on the
    'data' marco or with no marco; a date on an event marco; a 'data' marco
    with no date."""
    if marco is not None and marco not in MARCOS_PRAZO:
        raise ValidationError_(
            f"marco {rotulo} inválido: {marco!r}. Permitidos: {', '.join(MARCOS_PRAZO)}",
            field=campo_marco,
        )
    if proibido is not None and marco == proibido:
        raise ValidationError_(
            f"o marco {rotulo} não pode ser ele mesmo ({ROTULOS[proibido].lower()})",
            field=campo_marco,
        )
    if prazo_dias is not None:
        if isinstance(prazo_dias, bool) or not isinstance(prazo_dias, int):
            raise ValidationError_(
                f"os dias corridos {rotulo} devem ser um número inteiro", field=campo_prazo
            )
        if prazo_dias < 0:
            raise ValidationError_(
                f"os dias corridos {rotulo} não podem ser negativos", field=campo_prazo
            )
        if marco is None or marco == MARCO_DATA:
            raise ValidationError_(
                f"os dias corridos {rotulo} só se aplicam a um marco (assinatura, boleto…), "
                "não a uma data",
                field=campo_prazo,
            )
    data_iso = _data_iso(data, campo_data, rotulo)
    if marco == MARCO_DATA and data_iso is None:
        raise ValidationError_(f"informe a data {rotulo}", field=campo_data)
    if data_iso is not None and marco != MARCO_DATA:
        raise ValidationError_(
            f"a data {rotulo} só se aplica quando o marco é uma data", field=campo_data
        )
    return marco, prazo_dias, data_iso


def marco_efetivo_parcela(row: dict) -> Optional[str]:
    """The parcela's marco as read: the stored one, else 'data' when a
    calendar `vencimento` exists (rows written by machine writers that
    predate migration 424), else None (not scheduled yet)."""
    marco = row.get("vencimento_marco")
    if marco:
        return marco
    return MARCO_DATA if row.get("vencimento") else None


__all__ = [
    "MARCOS_DO_FINANCIAMENTO",
    "MARCOS_EVENTO",
    "MARCOS_PRAZO",
    "MARCO_BOLETO_FINANCIAMENTO",
    "MARCO_CONTRATO_FINANCIAMENTO",
    "MARCO_CONTRATO_PARTICULAR",
    "MARCO_DATA",
    "MARCO_ESCRITURA",
    "MarcoPrazo",
    "ROTULOS",
    "marco_efetivo_parcela",
    "opcoes",
    "validar",
]
