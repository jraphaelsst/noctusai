"""Per-sheet column-shape detection — locates the CONTATO column by VALUE
VOCABULARY (phone/email pattern), then classifies the columns around it
by vocabulary too (origem, venda/locação, novo/retorno, plano,
temperatura). No hardcoded per-sheet column map: the same
detector runs against every sheet and empirically resolves to 3 distinct
shapes (a NOVO/RETORNO-column shape used by the 5 most-recent 2026
sheets, and two no-NOVO/RETORNO-column shapes that differ only in
whether a TIER column is present) — fewer than the "5 shapes" impression
in the brief, because two of those turned out to be the SAME shape once
detected by value rather than by header text (several sheets' header ROW
carries a stray leaked value in the ORIGEM/CODIGO header cell — e.g.
``FEVEREIRO_2026``'s header row literally contains ``"SENSEYS"`` at
column 2 — which would corrupt a header-text-based detector; this one
never reads the header row for shape decisions, only the classified data
rows).

Row classification (header-like / blank / candidate-data) happens BEFORE
shape detection so header debris never leaks into the sample (this
matters for `` MARÇO_24``'s header row, which carries extra junk columns
--— ``ADILAINE``/a phone number/``ALE``/a note — that are not part of any
real data row).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

_MIN_LEAD_COL = 3
_MAX_SCAN_COL = 12
_TIER_VOCAB = {"SIMPLES", "DESTAQUE", "SUPER DESTAQUE", "TRIPLO DESTAQUE"}
_NOVO_RETORNO_VOCAB = {"NOVO", "RETORNO"}
_TRANSACAO_VOCAB = {"VENDA", "LOCACAO", "LOCAÇÃO", "ALUGUEL", "ALUGUÉL"}
_TEMPERATURA_VOCAB = {"FRIO", "MORNO", "QUENTE"}
_FIRST_PREFIX_COL = 2  # col 0 = DATA, col 1 = CODIGO; whatever sits between col 2 and the client is a prefix column
_POST_CORRETOR_SCAN = 4  # plano / temperatura are looked for in the 4 columns after CORRETOR


def _norm(value: Any) -> str:
    return "" if value is None else str(value).strip()


def is_header_like(row: tuple) -> bool:
    """A row is header-like when column 0 is literally ``"DATA"`` or
    column 1 is literally ``"CODIGO"``/``"CODIGOS"`` (case-insensitive) —
    a signal that never appears in a real DATA/CODIGO data cell, so it
    reliably catches BOTH the row-1 header (most sheets) and the row-2
    header (``AGOSTO_24`` / ``FEVEREIRO_25``) without needing to know in
    advance which row number the header lands on. A sheet with NO header
    row at all (the late-2026 tabs) simply has nothing to skip."""
    if len(row) < 2:
        return False
    c0 = _norm(row[0]).upper()
    c1 = _norm(row[1]).upper()
    return c0 == "DATA" or c1 in ("CODIGO", "CODIGOS")


def is_blank(row: tuple) -> bool:
    return all(v is None or (isinstance(v, str) and not v.strip()) for v in row)


def is_phone_or_email(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    if "@" in value:
        return True
    digits = "".join(ch for ch in value if ch.isdigit())
    return len(digits) >= 8


@dataclass(frozen=True)
class SheetShape:
    contato_idx: int
    cliente_idx: int
    corretor_idx: int
    novo_retorno_idx: Optional[int]
    tier_idx: Optional[int]
    #: the ORIGEM (canal) column; ``None`` for a layout that has none (the early-2026 ``DATA,CODIGOS,NOME,CONTATO,CORRETOR`` tabs)
    origem_idx: Optional[int] = _FIRST_PREFIX_COL
    transacao_idx: Optional[int] = None  # VENDA | LOCAÇÃO
    temperatura_idx: Optional[int] = None  # FRIO | MORNO | QUENTE

    @property
    def last_known_idx(self) -> int:
        """The right-most column the detector assigned a meaning to; everything after it is free-form (follow-up / notes)."""
        return max(i for i in (self.corretor_idx, self.tier_idx, self.temperatura_idx) if i is not None)


def _share(sample_rows: list[tuple], col: int, vocab: set[str]) -> float:
    values = [_norm(row[col]).upper() for row in sample_rows if len(row) > col and _norm(row[col])]
    if not values:
        return 0.0
    return sum(1 for v in values if v in vocab) / len(values)


def detect_shape(sample_rows: list[tuple]) -> SheetShape:
    """Detect the column shape from a sample of already-classified
    candidate-data rows (blank/header rows excluded by the caller).

    Algorithm (value-vocabulary, never header text — a header row may carry
    leaked values, and the newest tabs have no header row at all):
      1. ``contato_idx`` = the column (3..11) with the most phone/email-
         pattern matches by ABSOLUTE COUNT (a rare column that happens to
         be 100%-phone on a handful of rows must not outrank the real,
         high-volume contato column).
      2. ``cliente_idx = contato_idx - 1``; ``corretor_idx = contato_idx + 1``.
      3. The PREFIX columns (``2 .. cliente_idx-1``) are classified by
         vocabulary: ``NOVO``/``RETORNO`` -> novo_retorno, ``VENDA``/
         ``LOCAÇÃO`` -> transacao; the first one left over is the ORIGEM
         (canal). No prefix column at all -> the layout has no origem.
      4. After CORRETOR, the next few columns are scanned for the plano
         (tier vocabulary) and the temperatura (``FRIO``/``MORNO``/``QUENTE``).
    """
    if not sample_rows:
        raise ValueError("cannot detect shape from an empty sample")

    width = max(len(row) for row in sample_rows)
    best_idx, best_matches = _MIN_LEAD_COL, -1
    for col in range(_MIN_LEAD_COL, min(_MAX_SCAN_COL, width)):
        matches = sum(1 for row in sample_rows if col < len(row) and is_phone_or_email(row[col]))
        if matches > best_matches:
            best_matches, best_idx = matches, col
    contato_idx = best_idx
    cliente_idx = contato_idx - 1
    corretor_idx = contato_idx + 1

    novo_retorno_idx = transacao_idx = origem_idx = None
    for col in range(_FIRST_PREFIX_COL, cliente_idx):
        if novo_retorno_idx is None and _share(sample_rows, col, _NOVO_RETORNO_VOCAB) > 0.5:
            novo_retorno_idx = col
        elif transacao_idx is None and _share(sample_rows, col, _TRANSACAO_VOCAB) > 0.5:
            transacao_idx = col
        elif origem_idx is None:
            origem_idx = col

    tier_idx = temperatura_idx = None
    for col in range(corretor_idx + 1, min(corretor_idx + 1 + _POST_CORRETOR_SCAN, width)):
        if tier_idx is None and _share(sample_rows, col, _TIER_VOCAB) > 0.4:
            tier_idx = col
        elif temperatura_idx is None and _share(sample_rows, col, _TEMPERATURA_VOCAB) > 0.4:
            temperatura_idx = col

    return SheetShape(
        contato_idx=contato_idx,
        cliente_idx=cliente_idx,
        corretor_idx=corretor_idx,
        novo_retorno_idx=novo_retorno_idx,
        tier_idx=tier_idx,
        origem_idx=origem_idx,
        transacao_idx=transacao_idx,
        temperatura_idx=temperatura_idx,
    )


__all__ = [
    "is_header_like",
    "is_blank",
    "is_phone_or_email",
    "SheetShape",
    "detect_shape",
]
