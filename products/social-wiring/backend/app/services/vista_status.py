"""What a Vista `Status` means for the reader. The mirror (`social_wiring.imoveis`) keeps sold, rented, suspended and pending imóveis,
so "it is in the mirror" says nothing about being on the market: ask here."""
from __future__ import annotations

from typing import Any

#: For sale or rent now, spelled as Vista filters them. Also the ONLY statuses a code we do not hold yet is imported with (owner
#: 2026-12-21); a code we already hold is followed whatever its status becomes.
STATUS_IMPORTAVEIS = ("Venda", "Aluguel", "Venda e Aluguel")
_NA_VITRINE = frozenset(s.lower() for s in STATUS_IMPORTAVEIS)


def status_na_vitrine(status: Any) -> bool:
    """For sale or rent now. An imóvel is shown to the public only when this holds AND `exibir_no_site` is not false."""
    return str(status or "").strip().lower() in _NA_VITRINE


def status_fora_do_mercado(status: Any) -> bool:
    """Vista gave a status and it is not for sale or rent: a reader that offers imóveis must drop the row. No status is not a no."""
    return bool(str(status or "").strip()) and not status_na_vitrine(status)


__all__ = ["STATUS_IMPORTAVEIS", "status_fora_do_mercado", "status_na_vitrine"]
