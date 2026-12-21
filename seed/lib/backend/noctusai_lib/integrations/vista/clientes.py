"""One Vista CLIENT as a small frozen value: who it is, how it got there, which brokers hold it, and its dated history.

`VistaCRMAdapter.ficha_cliente` returns it; the Fake and the Real parse the same raw shape here. Facts behind it (live, `oneconsu-rest`,
2026-12-21, vista.md § 4.9):

- the phone is stored masked (`99 99999.9999`), mostly in `FonePrincipal` alone, so it is searched by its last eight digits;
- `DataCadastro` is a DATE. The only clock is the `historicos` relation (`Data` + `Hora`), and a client may have no history at all;
- `Data` of that relation comes only from `/clientes/listar`; `/clientes/detalhes` drops it without saying so;
- asking for a relation the client has no row in answers `400 "O cliente solicitado não foi encontrado."`: the record is there, the
  relation is empty. `nao_encontrado` recognises that answer.

LGPD: `CAMPOS_FICHA` and `CAMPOS_HISTORICO` are what gets asked, never the history's `Texto`.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Mapping, Optional

from .client import VistaUpstreamError, extract_relation

CAMPOS_TELEFONE = ("FonePrincipal", "Celular", "FoneResidencial")
CAMPOS_EMAIL = ("EmailResidencial", "EmailComercial")
CAMPOS_FICHA = ("Codigo", "Nome", *CAMPOS_TELEFONE, *CAMPOS_EMAIL, "VeiculoCaptacao", "DataCadastro", "Status", "Interesse")
REL_CORRETORES, REL_HISTORICO = "CorretorCliente", "historicos"
CAMPOS_HISTORICO = ("Data", "Hora", "VeiculodeCaptacao", "Referenciaimovel")


@dataclass(frozen=True)
class RegistroHistorico:
    """One dated entry of the client's history. `quando` is Vista's local wall clock (no time zone on the wire)."""

    quando: Optional[datetime]
    veiculo: Optional[str]
    imovel: Optional[str]


@dataclass(frozen=True)
class ClienteVista:
    codigo: str
    nome: Optional[str]
    telefones: tuple[str, ...]
    emails: tuple[str, ...]
    veiculo: Optional[str]
    data_cadastro: Optional[str]
    status: Optional[str]
    interesse: Optional[str]
    corretores: tuple[str, ...]
    historico: tuple[RegistroHistorico, ...]


def final_do_telefone(fone: Any) -> str:
    """The last eight digits, the part every way of writing the same Brazilian number shares ("" when there are fewer)."""
    d = re.sub(r"\D", "", str(fone or ""))
    return d[-8:] if len(d) >= 8 else ""


def filtro_de_telefone(fone: Any) -> list[str]:
    """`["like", "%4417.2683"]`: the last eight digits as Vista masks them."""
    d = final_do_telefone(fone)
    if not d:
        raise ValueError("a phone search needs at least eight digits")
    return ["like", f"%{d[:4]}.{d[4:]}"]


def nao_encontrado(exc: BaseException) -> bool:
    """Vista's 400 for "no such client" -- also its answer when the client exists and the RELATION asked for is empty."""
    if not isinstance(exc, VistaUpstreamError) or exc.status != 400:
        return False
    return bool(re.search(r"cliente solicitado n(ã|\\u00e3)o foi encontrado", exc.body))


def _txt(v: Any) -> Optional[str]:
    s = str(v).strip() if v is not None else ""
    return s or None


def _quando(data: Any, hora: Any) -> Optional[datetime]:
    try:
        return datetime.fromisoformat(f"{str(data).strip()[:10]}T{(str(hora or '').strip() or '00:00:00')[:8]}")
    except ValueError:
        return None


def parse_cliente_vista(raw: Mapping[str, Any]) -> ClienteVista:
    corretores = [c for r in extract_relation(raw, REL_CORRETORES) if (c := _txt(r.get("Codigo")))]
    historico = [RegistroHistorico(_quando(r.get("Data"), r.get("Hora")), _txt(r.get("VeiculodeCaptacao")), _txt(r.get("Referenciaimovel")))
                 for r in extract_relation(raw, REL_HISTORICO)]
    return ClienteVista(
        codigo=str(raw["Codigo"]), nome=_txt(raw.get("Nome")),
        telefones=tuple(dict.fromkeys(v for c in CAMPOS_TELEFONE if (v := _txt(raw.get(c))))),
        emails=tuple(dict.fromkeys(v.lower() for c in CAMPOS_EMAIL if (v := _txt(raw.get(c))))),
        veiculo=_txt(raw.get("VeiculoCaptacao")), data_cadastro=(_txt(raw.get("DataCadastro")) or "")[:10] or None, status=_txt(raw.get("Status")),
        interesse=_txt(raw.get("Interesse")), corretores=tuple(dict.fromkeys(corretores)), historico=tuple(historico),
    )


__all__ = [
    "CAMPOS_FICHA", "CAMPOS_HISTORICO", "CAMPOS_TELEFONE", "ClienteVista", "REL_CORRETORES", "REL_HISTORICO", "RegistroHistorico",
    "filtro_de_telefone", "final_do_telefone", "nao_encontrado", "parse_cliente_vista",
]
