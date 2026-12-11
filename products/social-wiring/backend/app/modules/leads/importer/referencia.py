"""The hand-made summary tabs (FECHAMENTO / RELATORIO DE VENDAS / RESUMO LEADS), read as REFERENCE FIGURES only.

The reports are computed from the database; these tabs are never a source of them. They are kept (``lead_fechamento_referencia``)
for one purpose: reconcile the computed monthly closing against what the team did by hand, month by month and canal by canal
(``relatorios.reconciliacao``).

The tabs' exact layout is not under our control, so this reader recognises a MATRIX by its vocabulary, never by coordinates:
  * a *month header* row is one whose cells name months ("JANEIRO", "JAN", "01/2025", a real date, ...). The year comes from a
    4-digit cell near it (the row itself, or the nearest title above), else from a date cell;
  * every following row is ``<label> <number per month column>``; the label is the canal as the team wrote it (``origem_raw``);
  * a row whose label is a total ("TOTAL", "SOMA"...) is dropped (it is derivable).
When a sheet yields nothing the caller gets a warning saying so — it is never silently ignored.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime
from noctusai_lib.primitives.accents import fold_accents
from typing import Any, Optional

#: sheet name (trimmed, upper) -> the figure it holds. A trailing space in the real sheet name is normal.
REFERENCE_SHEETS: dict[str, str] = {
    "FECHAMENTO": "vendas",
    "RELATORIO DE VENDAS": "vendas",
    "RESUMO LEADS": "leads",
}

_MESES = {
    "JANEIRO": 1, "JAN": 1, "FEVEREIRO": 2, "FEV": 2, "MARCO": 3, "MAR": 3, "ABRIL": 4, "ABR": 4, "MAIO": 5, "MAI": 5,
    "JUNHO": 6, "JUN": 6, "JULHO": 7, "JUL": 7, "AGOSTO": 8, "AGO": 8, "SETEMBRO": 9, "SET": 9, "OUTUBRO": 10, "OUT": 10,
    "NOVEMBRO": 11, "NOV": 11, "DEZEMBRO": 12, "DEZ": 12,
}
_TOTAL_LABELS = {"TOTAL", "TOTAIS", "SOMA", "GERAL", "TOTAL GERAL"}
_MONTH_YEAR = re.compile(r"^\s*(\d{1,2})\s*[/.\-]\s*(\d{2,4})\s*$")


@dataclass(frozen=True)
class ReferenciaRow:
    source_sheet: str
    tipo: str  # leads | vendas
    ano: int
    mes: int
    origem_raw: str
    quantidade: int


def _fold(value: str) -> str:
    return fold_accents(value).strip().upper()


def reference_kind(sheet_name: str) -> Optional[str]:
    return REFERENCE_SHEETS.get(re.sub(r"\s+", " ", sheet_name.strip()).upper())


def _month_of(cell: Any) -> Optional[tuple[Optional[int], int]]:
    """``(year|None, month)`` when the cell names a month, else ``None``."""
    if isinstance(cell, (datetime, date)):
        return cell.year, cell.month
    if not isinstance(cell, str):
        return None
    text = _fold(cell)
    m = _MONTH_YEAR.match(text)
    if m:
        month, year = int(m.group(1)), int(m.group(2))
        return ((2000 + year if year < 100 else year), month) if 1 <= month <= 12 else None
    token = re.split(r"[\s/_.\-]+", text)[0]
    if token in _MESES:
        year = re.search(r"(20\d{2})", text)
        return (int(year.group(1)) if year else None), _MESES[token]
    return None


def _year_of(cell: Any) -> Optional[int]:
    if isinstance(cell, int) and 2000 <= cell <= 2100:
        return cell
    if isinstance(cell, float) and cell.is_integer() and 2000 <= cell <= 2100:
        return int(cell)
    if isinstance(cell, str):
        m = re.fullmatch(r"\s*(20\d{2})\s*", cell)
        if m:
            return int(m.group(1))
        m = re.search(r"(20\d{2})", cell)
        if m and not _month_of(cell):
            return int(m.group(1))
    return None


def _number(cell: Any) -> Optional[int]:
    if isinstance(cell, bool):
        return None
    if isinstance(cell, (int, float)):
        return int(round(cell))
    return None


def parse_reference_sheet(worksheet: Any, sheet_name: str) -> tuple[list[ReferenciaRow], list[str]]:
    kind = reference_kind(sheet_name)
    if kind is None:
        return [], []
    rows = [tuple(r) for r in worksheet.iter_rows(values_only=True)]
    out: list[ReferenciaRow] = []
    month_cols: dict[int, tuple[int, int]] = {}
    current_year: Optional[int] = None
    for r in rows:
        cells = list(r)
        months = {i: _month_of(c) for i, c in enumerate(cells) if _month_of(c) is not None}
        if len(months) >= 2:  # a month header (one stray month name in a label is not a header)
            year_here = next((y for c in cells if (y := _year_of(c))), None) or current_year
            month_cols = {}
            for i, (y, mth) in months.items():
                resolved = y or year_here
                if resolved and mth:
                    month_cols[i] = (resolved, mth)
            continue
        year = next((y for c in cells if (y := _year_of(c))), None)
        if year and not any(_number(c) is not None and _year_of(c) is None for c in cells):
            current_year = year
            continue
        if not month_cols:
            continue
        label = next((str(c).strip() for c in cells if isinstance(c, str) and c.strip()), None)
        if not label or _fold(label) in _TOTAL_LABELS:
            continue
        for idx, (ano, mes) in month_cols.items():
            value = _number(cells[idx]) if idx < len(cells) else None
            if value is not None:
                out.append(ReferenciaRow(sheet_name.strip(), kind, ano, mes, label, value))
    warnings = [] if out else [f"{sheet_name.strip()} — nenhuma matriz mês x canal reconhecida (conferência desta aba indisponível)"]
    return out, warnings


__all__ = ["REFERENCE_SHEETS", "ReferenciaRow", "reference_kind", "parse_reference_sheet"]
