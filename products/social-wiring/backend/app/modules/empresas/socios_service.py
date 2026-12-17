"""The EMPRESA box's people and sales (owner decisions 2026-12-16): its sócios / administradores / representantes legais, the sales it takes
part in, and -- from the person's side -- the companies of a person and the spouse they had IN EACH SALE.

Writes go through migration 434's functions, each writing the participation row AND its `empresa_eventos` row in ONE transaction
(`empresa_socio_registrar` / `empresa_socio_desvincular`): never a row change without its event. Reads filter by org (service-role client).
The sales come from `processo_envolvidos`, the sync projection of the `processo_venda` stream (434): ids and enums only.
"""
from __future__ import annotations

from datetime import date
from typing import Any, Optional, Sequence
from uuid import UUID

from noctusai_lib.primitives.exceptions import NotFoundError, ValidationError_

from app.modules.empresas import dados_service
from app.services import table_reads

PAPEIS: tuple[str, ...] = ("socio", "administrador", "representante_legal")
PARTICIPACOES = "cliente_empresa_participacoes"
EVENTOS = "empresa_eventos"
ENVOLVIDOS = "processo_envolvidos"


def _t(client: Any, table: str):
    return table_reads.table(client, table)


def _nomes(client: Any, org_id: UUID, ids: Sequence[str]) -> dict[str, Optional[str]]:
    ids = sorted({str(i) for i in ids if i})
    if not ids:
        return {}
    return {str(r["id"]): r.get("nome_oficial") or r.get("nome") for r in table_reads.in_batched_rows(client, "clientes", org_id, "id", ids)}


def _objeto(data: Any) -> dict:
    """A `RETURNS JSONB` function answers the object; a set-returning shape answers a one-row list."""
    if isinstance(data, list):
        return dict(data[0]) if data else {}
    return dict(data or {})


def _papeis(papeis: Sequence[str]) -> list[str]:
    limpos = list(dict.fromkeys(str(p) for p in papeis))
    if not limpos or any(p not in PAPEIS for p in limpos):
        raise ValidationError_(f"papeis must be one or more of {PAPEIS}")
    return limpos


def listar(client: Any, org_id: UUID, empresa_id: UUID) -> dict:
    """The company's people in force (dismissed links left out) and its event history, newest first."""
    dados_service.ensure_empresa(client, org_id, empresa_id)
    rows = (_t(client, PARTICIPACOES).select("*").eq("org_id", str(org_id)).eq("empresa_id", str(empresa_id)).is_("descartado_em", "null")
            .order("created_at").execute()).data or []
    eventos = (_t(client, EVENTOS).select("evento,cliente_id,dados,por,quando").eq("org_id", str(org_id)).eq("empresa_id", str(empresa_id))
               .order("quando", desc=True).limit(200).execute()).data or []
    nomes = _nomes(client, org_id, [r["cliente_id"] for r in rows] + [e["cliente_id"] for e in eventos if e.get("cliente_id")])
    atores = table_reads.resolve_actors({e["por"] for e in eventos if e.get("por")})
    return {
        "items": [{"cliente_id": r["cliente_id"], "nome": nomes.get(str(r["cliente_id"])), "papeis": r.get("papeis") or ["socio"],
                   "participacao_pct": r.get("participacao_pct"), "desde": r.get("desde"), "ate": r.get("ate"), "origem": r.get("origem"),
                   "confirmado": bool(r.get("confirmado_em"))} for r in rows],
        "eventos": [{"evento": e["evento"], "cliente_id": e.get("cliente_id"), "nome": nomes.get(str(e.get("cliente_id"))), "dados": e.get("dados") or {},
                     "por": table_reads.actor(atores, e.get("por")), "quando": e.get("quando")} for e in eventos],
    }


def registrar(client: Any, org_id: UUID, empresa_id: UUID, cliente_id: UUID, *, papeis: Sequence[str], participacao_pct: Optional[float] = None,
              desde: Optional[str] = None, ate: Optional[date] = None, por: Optional[UUID] = None) -> dict:
    """Link a person to the company (or change their roles / share / dates): the row and its event in one transaction."""
    if participacao_pct is not None and not 0 <= float(participacao_pct) <= 100:
        raise ValidationError_("participacao_pct must be between 0 and 100")
    dados_service.ensure_empresa(client, org_id, empresa_id)
    try:
        out = client.rpc("empresa_socio_registrar", {
            "p_org": str(org_id), "p_empresa": str(empresa_id), "p_cliente": str(cliente_id), "p_papeis": _papeis(papeis),
            "p_pct": participacao_pct, "p_desde": desde, "p_ate": ate.isoformat() if ate else None, "p_por": str(por) if por else None,
        }).execute().data
    except Exception as exc:          # the function raises by name; anything else propagates as is
        if "pessoa_nao_encontrada" in str(exc):
            raise NotFoundError("clientes", str(cliente_id)) from None
        if "empresa_nao_encontrada" in str(exc):
            raise NotFoundError("empresas", str(empresa_id)) from None
        raise
    return _objeto(out)


def desvincular(client: Any, org_id: UUID, empresa_id: UUID, cliente_id: UUID, *, por: Optional[UUID] = None) -> dict:
    """End a person's link to the company (dismissed, kept for history) with its event; no link in force is a 404."""
    dados_service.ensure_empresa(client, org_id, empresa_id)
    out = client.rpc("empresa_socio_desvincular", {"p_org": str(org_id), "p_empresa": str(empresa_id), "p_cliente": str(cliente_id),
                                                   "p_por": str(por) if por else None}).execute().data
    out = _objeto(out)
    if not out.get("id"):
        raise NotFoundError(PARTICIPACOES, str(cliente_id))
    return out


def _vendas(client: Any, org_id: UUID, ids: Sequence[str]) -> dict[str, dict]:
    ids = sorted({str(i) for i in ids})
    if not ids:
        return {}
    out: dict[str, dict] = {}
    for i in range(0, len(ids), 200):          # bounded: at most 500 rows reach here (the callers' limits)
        out.update({str(r["processo_id"]): r for r in (_t(client, "processo_indice").select("processo_id,imovel_codigo,terminal")
                                                         .eq("org_id", str(org_id)).in_("processo_id", ids[i:i + 200]).execute()).data or []})
    return out


def negociacoes(client: Any, org_id: UUID, empresa_id: UUID) -> dict:
    """The sales the company takes part in, and as what (a party of a side, an anuente, an interveniente)."""
    dados_service.ensure_empresa(client, org_id, empresa_id)
    rows = (_t(client, ENVOLVIDOS).select("processo_id,papel,lado,desde").eq("org_id", str(org_id)).eq("tipo", "empresa")
            .eq("envolvido_id", str(empresa_id)).limit(500).execute()).data or []
    vendas = _vendas(client, org_id, [r["processo_id"] for r in rows])
    return {"items": [{"processo_id": r["processo_id"], "papel": r["papel"], "lado": r.get("lado"), "desde": r.get("desde"),
                       "imovel_codigo": (vendas.get(str(r["processo_id"])) or {}).get("imovel_codigo"),
                       "terminal": (vendas.get(str(r["processo_id"])) or {}).get("terminal")}
                      for r in sorted(rows, key=lambda r: str(r.get("desde") or ""), reverse=True)]}


def da_pessoa(client: Any, org_id: UUID, cliente_id: UUID) -> dict:
    """The person's side of the boxes: the companies they are linked to (in force) and, PER SALE, the spouse recorded there ("casada com X
    na venda Z"; a person may have spouse X in one sale and Y in another, owner 2026-12-16)."""
    cid = str(cliente_id)
    links = (_t(client, PARTICIPACOES).select("empresa_id,papeis,participacao_pct,desde,ate").eq("org_id", str(org_id)).eq("cliente_id", cid)
             .is_("descartado_em", "null").execute()).data or []
    firmas = {str(r["id"]): r for r in table_reads.in_batched_rows(client, "empresas", org_id, "id", sorted({str(r["empresa_id"]) for r in links}))}
    conj = []
    for coluna, outra in (("envolvido_id", "de_id"), ("de_id", "envolvido_id")):
        conj += [(r, str(r[outra])) for r in (_t(client, ENVOLVIDOS).select("processo_id,envolvido_id,de_id,lado,regime_de_bens,data_casamento,desde")
                                               .eq("org_id", str(org_id)).eq("papel", "conjuge").eq(coluna, cid).limit(500).execute()).data or []]
    nomes = _nomes(client, org_id, [o for _, o in conj])
    vendas = _vendas(client, org_id, [r["processo_id"] for r, _ in conj])
    return {
        "empresas": [{"empresa_id": r["empresa_id"], "razao_social": (firmas.get(str(r["empresa_id"])) or {}).get("razao_social"),
                      "papeis": r.get("papeis") or ["socio"], "participacao_pct": r.get("participacao_pct"), "desde": r.get("desde"), "ate": r.get("ate")}
                     for r in links],
        "conjuges_por_venda": [{"processo_id": r["processo_id"], "conjuge_id": o, "conjuge_nome": nomes.get(o), "lado": r.get("lado"),
                                "regime_de_bens": r.get("regime_de_bens"), "data_casamento": r.get("data_casamento"), "desde": r.get("desde"),
                                "imovel_codigo": (vendas.get(str(r["processo_id"])) or {}).get("imovel_codigo")}
                               for r, o in sorted(conj, key=lambda x: str(x[0].get("desde") or ""), reverse=True)],
    }


__all__ = ["PAPEIS", "da_pessoa", "desvincular", "listar", "negociacoes", "registrar"]
