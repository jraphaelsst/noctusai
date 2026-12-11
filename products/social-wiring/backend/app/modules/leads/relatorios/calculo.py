"""The lead report maths — PURE (no I/O, no clock): rows in, one JSON-able payload out.

Inputs are plain dicts read by ``fonte.py`` (so the same maths runs on real rows and on test rows):

* ``leads``  — one dict per lead of the period, from the view ``vw_lead_funil`` (``lead_id, data_entrada, origem_id, atendente_id,
  corretor_id, transacao, tipo_lead, temperatura, anuncio_tier, codigo_imovel, visitou, propostas, vendas, ...``).
* ``vendas`` — one dict per SALE CONCLUDED in the period (``encerrado_em, valor_centavos, imovel_codigo, origem_id, corretor_id,
  atendente_id, transacao, temperatura, data_entrada, fonte``), already attributed to the lead's canal/corretor by ``fonte.py``.
* ``campanhas`` — ``lead_campanhas`` rows overlapping the period (spend per canal; manually entered in the product).

Two different questions, kept apart on purpose:
  ``funil``  = of the leads that ENTERED in the period, how far did they go (visit / proposal / sale, whenever it happened);
  ``vendas`` = the sales CLOSED in the period (the closing), whenever their lead entered.

Money is integer centavos everywhere; a percentage is a float rounded to one decimal, ``None`` when its base is zero (never 0.0,
which would claim "measured zero").
"""
from __future__ import annotations

import statistics
from collections import defaultdict
from datetime import date, datetime
from typing import Any, Callable, Iterable, Optional

PAYLOAD_VERSAO = 1
_TOP_IMOVEIS = 10
_MAX_LISTA_VENDAS = 300
SEM_CANAL, SEM_CORRETOR, SEM_ATENDENTE = "Sem canal", "Sem corretor", "Sem atendente"
_SEM_INFO = "sem_informacao"


def pct(parte: float, base: float) -> Optional[float]:
    return round(100.0 * parte / base, 1) if base else None


def variacao_pct(atual: float, anterior: float) -> Optional[float]:
    """Growth against a previous figure; ``None`` when there is nothing to compare with."""
    return round(100.0 * (atual - anterior) / anterior, 1) if anterior else None


def _data(valor: Any) -> Optional[date]:
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    if isinstance(valor, str) and valor:
        try:
            return date.fromisoformat(valor[:10])
        except ValueError:
            return None
    return None


def _contagem(rows: Iterable[dict], chave: Callable[[dict], Any]) -> dict[Any, int]:
    out: dict[Any, int] = defaultdict(int)
    for r in rows:
        out[chave(r)] += 1
    return dict(out)


def _rotulo(dim: dict[str, Any], ident: Optional[str], vazio: str) -> str:
    if ident is None:
        return vazio
    item = dim.get(ident)
    if isinstance(item, dict):
        return str(item.get("label") or item.get("nome") or vazio)
    return str(item) if item else vazio


def _ordenar(itens: list[dict]) -> list[dict]:
    return sorted(itens, key=lambda i: (-i["total"], i["label"]))


def _comparado(
    atual: list[dict], anterior: list[dict], ano_anterior: list[dict], campo: str, dim: dict[str, Any], vazio: str
) -> list[dict]:
    ca, cp, cy = _contagem(atual, lambda r: r.get(campo)), _contagem(anterior, lambda r: r.get(campo)), _contagem(ano_anterior, lambda r: r.get(campo))
    total = len(atual)
    itens = []
    for ident in set(ca) | set(cp) | set(cy):
        n, p, y = ca.get(ident, 0), cp.get(ident, 0), cy.get(ident, 0)
        itens.append(
            {
                "id": ident, "label": _rotulo(dim, ident, vazio), "total": n, "share_pct": pct(n, total),
                "anterior": p, "ano_anterior": y, "var_anterior_pct": variacao_pct(n, p), "var_ano_pct": variacao_pct(n, y),
            }
        )
    return _ordenar(itens)


def _vocabulario(rows: list[dict], campo: str, valores: tuple[str, ...]) -> dict[str, int]:
    c = _contagem(rows, lambda r: r.get(campo) or _SEM_INFO)
    return {**{v: c.get(v, 0) for v in valores}, _SEM_INFO: c.get(_SEM_INFO, 0)}


def _top_imoveis(rows: list[dict]) -> list[dict]:
    c = _contagem([r for r in rows if r.get("codigo_imovel")], lambda r: str(r["codigo_imovel"]).strip().upper())
    return [{"codigo": k, "total": v} for k, v in sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))[:_TOP_IMOVEIS]]


def _funil_grupo(rows: list[dict]) -> dict[str, Any]:
    leads = len(rows)
    visitas = sum(1 for r in rows if r.get("visitou"))
    propostas = sum(1 for r in rows if (r.get("propostas") or 0) > 0)
    vendas = sum(1 for r in rows if (r.get("vendas") or 0) > 0)
    return {
        "leads": leads, "visitas": visitas, "propostas": propostas, "vendas": vendas,
        "conv_visita_pct": pct(visitas, leads), "conv_proposta_pct": pct(propostas, visitas) if visitas else None,
        "conv_venda_pct": pct(vendas, propostas) if propostas else None, "conv_lead_venda_pct": pct(vendas, leads),
    }


def _funil_por(rows: list[dict], campo: str, dim: dict[str, Any], vazio: str) -> list[dict]:
    grupos: dict[Any, list[dict]] = defaultdict(list)
    for r in rows:
        grupos[r.get(campo)].append(r)
    itens = [{"id": k, "label": _rotulo(dim, k, vazio), "total": len(v), **_funil_grupo(v)} for k, v in grupos.items()]
    return _ordenar(itens)


def _dias(venda: dict) -> Optional[int]:
    entrada, fim = _data(venda.get("data_entrada")), _data(venda.get("encerrado_em"))
    if entrada is None or fim is None or fim < entrada:
        return None
    return (fim - entrada).days


def _resumo_dias(valores: list[int]) -> dict[str, Optional[float]]:
    if not valores:
        return {"n": 0, "media": None, "mediana": None}
    return {"n": len(valores), "media": round(sum(valores) / len(valores), 1), "mediana": float(statistics.median(valores))}


def _vendas_por(rows: list[dict], campo: str, dim: dict[str, Any], vazio: str) -> list[dict]:
    grupos: dict[Any, list[dict]] = defaultdict(list)
    for r in rows:
        grupos[r.get(campo)].append(r)
    itens = []
    for k, v in grupos.items():
        codigos = sorted({str(r["imovel_codigo"]).upper() for r in v if r.get("imovel_codigo")})
        itens.append(
            {
                "id": k, "label": _rotulo(dim, k, vazio), "total": len(v), "vendas": len(v),
                "valor_centavos": sum(int(r.get("valor_centavos") or 0) for r in v), "imoveis": codigos,
                "dias_ate_venda": _resumo_dias([d for d in map(_dias, v) if d is not None]),
            }
        )
    return _ordenar(itens)


def _total_vendas(rows: list[dict]) -> dict[str, int]:
    return {"vendas": len(rows), "valor_centavos": sum(int(r.get("valor_centavos") or 0) for r in rows)}


def _bloco_vendas(
    vendas: list[dict], anterior: list[dict], ano_anterior: list[dict], dims: dict[str, dict], classificacao: dict[str, str]
) -> dict[str, Any]:
    total, ant, ano = _total_vendas(vendas), _total_vendas(anterior), _total_vendas(ano_anterior)
    lista = []
    for r in sorted(vendas, key=lambda r: (str(r.get("encerrado_em")), str(r.get("imovel_codigo")))):
        codigo = str(r["imovel_codigo"]).upper() if r.get("imovel_codigo") else None
        lista.append(
            {
                "encerrado_em": str(_data(r.get("encerrado_em")) or ""), "imovel_codigo": codigo,
                "valor_centavos": int(r.get("valor_centavos") or 0), "canal": _rotulo(dims["canais"], r.get("origem_id"), SEM_CANAL),
                "corretor": _rotulo(dims["corretores"], r.get("corretor_id"), SEM_CORRETOR),
                "transacao": r.get("transacao") or _SEM_INFO, "temperatura": r.get("temperatura") or _SEM_INFO,
                # own vs partner property: filled by the (future) partner-agency marker on manual properties; null until it exists
                "imovel_origem": classificacao.get(codigo) if codigo else None,
                "fonte": r.get("fonte") or "processo", "dias_ate_venda": _dias(r),
            }
        )
    return {
        **total,
        "anterior": {**ant, "var_vendas_pct": variacao_pct(total["vendas"], ant["vendas"]), "var_valor_pct": variacao_pct(total["valor_centavos"], ant["valor_centavos"])},
        "ano_anterior": {**ano, "var_vendas_pct": variacao_pct(total["vendas"], ano["vendas"]), "var_valor_pct": variacao_pct(total["valor_centavos"], ano["valor_centavos"])},
        "por_canal": _vendas_por(vendas, "origem_id", dims["canais"], SEM_CANAL),
        "por_corretor": _vendas_por(vendas, "corretor_id", dims["corretores"], SEM_CORRETOR),
        "por_transacao": _vendas_por(
            [{**r, "transacao": r.get("transacao") or _SEM_INFO} for r in vendas], "transacao",
            {"venda": "Venda", "locacao": "Locação", _SEM_INFO: "Sem informação"}, "Sem informação",
        ),
        "dias_ate_venda": _resumo_dias([d for d in map(_dias, vendas) if d is not None]),
        "por_fonte": {k: v for k, v in _contagem(vendas, lambda r: r.get("fonte") or "processo").items()},
        "lista": lista[:_MAX_LISTA_VENDAS],
        "lista_truncada": len(lista) > _MAX_LISTA_VENDAS,
    }


def _bloco_campanhas(campanhas: list[dict], leads: list[dict], dims: dict[str, dict]) -> dict[str, Any]:
    if not campanhas:
        return {
            "disponivel": False,
            "nota": "Sem investimento lançado para o período (lead_campanhas). NOC-REMEDIATE[leads-campanhas-meta]: gasto e CPL "
            "direto da Meta Ads ainda não alimentam este relatório.",
            "por_canal": [],
        }
    gasto: dict[Any, int] = defaultdict(int)
    for c in campanhas:
        gasto[c.get("origem_id")] += int(round(float(c.get("investimento") or 0) * 100))
    por_canal_leads = _contagem(leads, lambda r: r.get("origem_id"))
    itens = []
    for ident, centavos in gasto.items():
        n = por_canal_leads.get(ident, 0)
        itens.append(
            {
                "id": ident, "label": _rotulo(dims["canais"], ident, SEM_CANAL), "investimento_centavos": centavos, "leads": n,
                "cpl_centavos": int(round(centavos / n)) if n else None,
            }
        )
    itens.sort(key=lambda i: (-i["investimento_centavos"], i["label"]))
    total = sum(gasto.values())
    return {"disponivel": True, "fonte": "lead_campanhas", "investimento_centavos": total, "por_canal": itens}


def calcular(
    *,
    kind: str,
    de: date,
    ate: date,
    rotulo: str,
    filtros: dict[str, Any],
    dims: dict[str, dict],
    leads: list[dict],
    leads_anterior: list[dict],
    leads_ano_anterior: list[dict],
    vendas: list[dict],
    vendas_anterior: list[dict],
    vendas_ano_anterior: list[dict],
    campanhas: list[dict],
    comparativos: dict[str, dict[str, str]],
    classificacao_imoveis: Optional[dict[str, str]] = None,
    referencia: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """The frozen payload of a report run (``PAYLOAD_VERSAO`` 1). ``dims`` = ``{canais, corretores, atendentes}`` id -> label."""
    total = len(leads)
    novos = sum(1 for r in leads if r.get("tipo_lead") == "novo")
    retornos = sum(1 for r in leads if r.get("tipo_lead") == "retorno")
    payload = {
        "versao": PAYLOAD_VERSAO,
        "periodo": {"kind": kind, "de": de.isoformat(), "ate": ate.isoformat(), "rotulo": rotulo},
        "filtros": filtros,
        "comparativos": comparativos,
        "leads": {
            "total": total, "novos": novos, "retornos": retornos, "sem_tipo": total - novos - retornos,
            "anterior": len(leads_anterior), "ano_anterior": len(leads_ano_anterior),
            "var_anterior_pct": variacao_pct(total, len(leads_anterior)), "var_ano_pct": variacao_pct(total, len(leads_ano_anterior)),
            "por_canal": _comparado(leads, leads_anterior, leads_ano_anterior, "origem_id", dims["canais"], SEM_CANAL),
            "por_corretor": _comparado(leads, leads_anterior, leads_ano_anterior, "corretor_id", dims["corretores"], SEM_CORRETOR),
            "por_atendente": _comparado(leads, leads_anterior, leads_ano_anterior, "atendente_id", dims["atendentes"], SEM_ATENDENTE),
            "temperatura": _vocabulario(leads, "temperatura", ("frio", "morno", "quente")),
            "transacao": _vocabulario(leads, "transacao", ("venda", "locacao")),
            "plano": _vocabulario(leads, "anuncio_tier", ("simples", "destaque", "super_destaque", "triplo_destaque")),
            "top_imoveis": _top_imoveis(leads),
        },
        "funil": {
            "total": _funil_grupo(leads),
            "por_canal": _funil_por(leads, "origem_id", dims["canais"], SEM_CANAL),
            "por_corretor": _funil_por(leads, "corretor_id", dims["corretores"], SEM_CORRETOR),
        },
        "vendas": _bloco_vendas(vendas, vendas_anterior, vendas_ano_anterior, dims, classificacao_imoveis or {}),
        "campanhas": _bloco_campanhas(campanhas, leads, dims),
        "qualidade": {
            "sem_canal": sum(1 for r in leads if not r.get("origem_id")),
            "sem_corretor": sum(1 for r in leads if not r.get("corretor_id")),
            "sem_atendente": sum(1 for r in leads if not r.get("atendente_id")),
            "vendas_sem_canal": sum(1 for r in vendas if not r.get("origem_id")),
        },
    }
    if referencia is not None:
        payload["referencia"] = referencia
    return payload


__all__ = ["PAYLOAD_VERSAO", "calcular", "pct", "variacao_pct", "SEM_CANAL", "SEM_CORRETOR", "SEM_ATENDENTE"]
