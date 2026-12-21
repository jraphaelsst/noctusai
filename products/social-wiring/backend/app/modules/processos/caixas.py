"""Where a checklist file LIVES: the owner box of its slot (owner 2026-12-16 / 2026-12-18: "o que for pessoal fica no arquivo da pessoa... os
documentos relativos ao imóvel também vão para o imóvel. Fica na negociação só o que for da negociação em si").

`destino` is the one rule, pure: the checklist row says the tipo (`fontes.TIPO_DO_CHECKLIST`, None = born of the deal), the tipo says the box
(`fontes.caixa_do_tipo`) and the sale's own envolvidos / imóvel say WHO. It never guesses: an owner is the ONE person (company) the row can be
about, otherwise the file has no owner yet ("sem dono definido") and stays on the sale, readable and counted as before.

The upload row stays in `processo_documentos` / `pre_venda_documentos` as the receipt (who should have collected it, its reading, its access
log); filing it puts a row in the box over the SAME storage object and leaves the pointer (`caixa`, `caixa_documento_id`). Nothing here ever
refuses or undoes an upload or a link: a filing that fails is logged and tried again at the next one (`ProcessoServico.guardar_nas_caixas`)."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Iterable, Mapping, Optional, Protocol
from uuid import NAMESPACE_URL, UUID, uuid5

from app.modules.card_hub.proveniencia import fontes
from app.services.documento_caixas import Sujeitos

DOCS_DA_VENDA, DOCS_DO_LEAD = "processo_documentos", "pre_venda_documentos"
_CONJUGE = "conjuge_"


@dataclass(frozen=True)
class Destino:
    """The box and tipo of one checklist file. `sujeitos` None = the row's owner is not known (nobody on that side yet, or more than one)."""

    tipo: str
    caixa: str
    sujeitos: Optional[Sujeitos] = None


def _so_um(ids: Iterable[str]) -> Optional[UUID]:
    unicos = {str(i) for i in ids}
    return UUID(next(iter(unicos))) if len(unicos) == 1 else None


def destino(row: Mapping[str, Any], envolvidos: Iterable[Mapping[str, Any]], imovel_codigo: Optional[str]) -> Optional[Destino]:
    """Where the file of `row` belongs, or None when it is the deal's own (or a category the checklist does not know)."""
    categoria, parte = row.get("categoria"), row.get("parte") or ""
    tipo = fontes.TIPO_DO_CHECKLIST.get(categoria) if categoria else fontes.TIPO_SEM_CATEGORIA.get((row.get("tipo") or "", parte))
    if tipo is None:
        return None
    envolvidos = list(envolvidos)
    caixa = fontes.caixa_do_tipo(tipo)
    if caixa == "imovel":
        return Destino(tipo, caixa, Sujeitos(imovel_codigo=imovel_codigo) if imovel_codigo else None)
    if caixa == "empresa":                                  # "só se uma das partes for empresa": whichever side it is on
        firma = _so_um(e["id"] for e in envolvidos if e["tipo"] == "empresa" and e["papel"] in ("comprador", "vendedor"))
        return Destino(tipo, caixa, Sujeitos(empresa_id=firma) if firma else None)
    if parte.startswith(_CONJUGE):
        pessoas = [e["id"] for e in envolvidos if e["papel"] == "conjuge" and e.get("lado") == parte.removeprefix(_CONJUGE)]
        firmas: list[str] = []
    else:
        pessoas = [e["id"] for e in envolvidos if e["papel"] == parte and e["tipo"] == "pessoa"]
        firmas = [e["id"] for e in envolvidos if e["papel"] == parte and e["tipo"] == "empresa"]
    if row.get("tipo") == "certidao" and firmas:            # a certidão may be the company's: only a side that is ONE company says so
        firma = _so_um(firmas) if not pessoas else None
        return Destino(fontes.CERTIDAO_DA_EMPRESA, "empresa", Sujeitos(empresa_id=firma)) if firma else Destino(tipo, caixa)
    pessoa = _so_um(pessoas)
    return Destino(tipo, caixa, Sujeitos(cliente_id=pessoa) if pessoa else None)


def sem_dono(row: Mapping[str, Any]) -> bool:
    """A received file that belongs to somebody's box and was not filed in one: "sem dono definido" (a mark for the team, never a block)."""
    return row.get("estado") == "confirmado" and not row.get("caixa_documento_id") and destino(row, (), None) is not None


class Caixas(Protocol):
    def guardar(self, org_id: str, tabela: str, documento_id: str, d: Destino, *, movido: bool, por: Optional[str]) -> str:
        """File one confirmed upload in the box of `d` (by reference, one transaction with its event) and return the box row's id. Idempotent."""


class SupabaseCaixas:
    """Through the one seam (`app.services.documento_caixas`)."""

    def __init__(self, client: Any) -> None:
        self.c = client

    def guardar(self, org_id, tabela, documento_id, d, *, movido, por):
        from app.services import documento_caixas

        return documento_caixas.guardar_da_venda(self.c, UUID(org_id), origem_tabela=tabela, documento_id=documento_id, tipo_documento=d.tipo,
                                                 sujeitos=d.sujeitos, movido=movido, por=por)


@dataclass
class FakeCaixas:
    """The same outcome in memory: the box row (`guardados`, and `leads` -- a `FakeLeadsSW` -- so other sales read it), the origin's pointer
    and one event. `docs` = `{table: {documento_id: row}}` of the fake repos. `falha` = raise on the next filings."""

    docs: dict[str, dict[str, dict[str, Any]]]
    leads: Any = None
    guardados: list[dict[str, Any]] = field(default_factory=list)
    eventos: list[dict[str, Any]] = field(default_factory=list)
    falha: Optional[Exception] = None

    def guardar(self, org_id, tabela, documento_id, d, *, movido, por):
        if self.falha:
            raise self.falha
        row = self.docs[tabela][documento_id]
        if row["org_id"] != org_id or row["estado"] != "confirmado":
            raise LookupError(documento_id)
        if row.get("caixa_documento_id"):
            return row["caixa_documento_id"]
        dono = str(d.sujeitos.cliente_id or d.sujeitos.empresa_id or d.sujeitos.imovel_codigo)
        igual = next((g for g in self.guardados if (g["org_id"], g["caixa"], g["dono"], g["tipo"], g["storage_key"]) ==
                      (org_id, d.caixa, dono, d.tipo, row["storage_key"])), None)
        novo = igual["id"] if igual else str(uuid5(NAMESPACE_URL, f"{tabela}:{documento_id}"))
        if igual is None:
            self.guardados.append({"id": novo, "org_id": org_id, "caixa": d.caixa, "dono": dono, "tipo": d.tipo, "storage_key": row["storage_key"]})
            if self.leads is not None:
                self.leads.receber(org_id, d.caixa, dono, novo, d.tipo, row["nome"], row["criado_em"])
        row.update(caixa=d.caixa, caixa_documento_id=novo, caixa_em=datetime.now(timezone.utc).isoformat())
        self.eventos.append({"tipo_evento": "documento_movido" if movido else "documento_guardado", "caixa": d.caixa, "documento_id": novo,
                             "origem_tabela": tabela, "origem_documento_id": documento_id, "duplicado": igual is not None, "por": por})
        return novo


__all__ = ["Caixas", "DOCS_DA_VENDA", "DOCS_DO_LEAD", "Destino", "FakeCaixas", "SupabaseCaixas", "destino", "sem_dono"]
