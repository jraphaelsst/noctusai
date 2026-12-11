"""Where a report's rows come from — ONE paged read per question over the read views of migration 420 (never a read per lead).

* leads of the period .......... ``vw_lead_funil`` (one row per lead: dims + visit / proposal / sale progress).
* sales closed in the period ... ``vw_lead_processo_venda`` (sale process -> case -> lead, folded from the event log: the platform's
  own definition of a sale), each attributed to the lead's canal / corretor / atendente by ONE batched lead lookup; ``lead_vendas``
  (the manual / historical sales table) fills in ONLY where no process covers that sale (``fonte='historico'``).
* campaign spend ............... ``lead_campanhas`` (entered per canal and period). NOC-REMEDIATE[leads-campanhas-meta]: Meta Ads
  spend / CPL straight from the Ads reporting is not wired into this report yet.
* own vs partner property ...... ``ImoveisClassificador`` seam. NOC-REMEDIATE[leads-imovel-parceira]: the partner-agency marker on
  manual properties is being added by another slice; until it lands the default classifier answers nothing and the field is null.

Filters are applied here, in Python, to the period's rows (a period is bounded: a month is hundreds of rows, a year some thousands),
because the same ``LeadFilters``-style narrowing must hold for the four comparison windows and for the sales, which are attributed
through the lead.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, timezone
from typing import Any, Iterable, Optional, Protocol
from uuid import UUID

from noctusai_lib.integrations.persistence.paging import iter_paged_rows

from app.modules.leads.relatorios.periodos import SP
from app.modules.leads.services.query import chunked

_PAGE = 1000
_MAX_PAGES = 200
_LOOKUP_CHUNK = 150
_LISTAS = ("canal_id", "atendente_id", "corretor_id")


@dataclass
class FiltrosRelatorio:
    """The custom-report filters. Every list is an OR within itself, every filter an AND across (empty = no constraint)."""

    canal_id: list[str] = field(default_factory=list)
    atendente_id: list[str] = field(default_factory=list)
    corretor_id: list[str] = field(default_factory=list)
    transacao: Optional[str] = None  # venda | locacao
    tipo_lead: Optional[str] = None  # novo | retorno
    temperatura: Optional[str] = None  # frio | morno | quente
    plano: Optional[str] = None  # simples | destaque | super_destaque | triplo_destaque
    imovel: list[str] = field(default_factory=list)  # property codes

    def to_json(self) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for k in _LISTAS + ("imovel",):
            if getattr(self, k):
                out[k] = list(getattr(self, k))
        for k in ("transacao", "tipo_lead", "temperatura", "plano"):
            if getattr(self, k):
                out[k] = getattr(self, k)
        return out

    @classmethod
    def from_json(cls, data: Optional[dict[str, Any]]) -> "FiltrosRelatorio":
        data = data or {}
        return cls(
            canal_id=[str(v) for v in data.get("canal_id", [])], atendente_id=[str(v) for v in data.get("atendente_id", [])],
            corretor_id=[str(v) for v in data.get("corretor_id", [])], transacao=data.get("transacao"),
            tipo_lead=data.get("tipo_lead"), temperatura=data.get("temperatura"), plano=data.get("plano"),
            imovel=[str(v).strip().upper() for v in data.get("imovel", []) if str(v).strip()],
        )

    def vazio(self) -> bool:
        return not self.to_json()


def aplicar(rows: Iterable[dict], f: FiltrosRelatorio, *, imovel_key: str, plano_key: str = "anuncio_tier") -> list[dict]:
    out = []
    imoveis = {str(c).strip().upper() for c in f.imovel}
    for r in rows:
        if f.canal_id and str(r.get("origem_id")) not in f.canal_id:
            continue
        if f.atendente_id and str(r.get("atendente_id")) not in f.atendente_id:
            continue
        if f.corretor_id and str(r.get("corretor_id")) not in f.corretor_id:
            continue
        if f.transacao and r.get("transacao") != f.transacao:
            continue
        if f.tipo_lead and r.get("tipo_lead") != f.tipo_lead:
            continue
        if f.temperatura and r.get("temperatura") != f.temperatura:
            continue
        if f.plano and r.get(plano_key) != f.plano:
            continue
        if imoveis and str(r.get(imovel_key) or "").strip().upper() not in imoveis:
            continue
        out.append(r)
    return out


class ImoveisClassificador(Protocol):
    def classificar(self, org_id: str, codigos: list[str]) -> dict[str, str]:
        """``{codigo: "propria" | "parceira"}`` for the codes it knows; the rest are simply absent."""


class SemClassificacao:
    """The seam's default until the partner-agency marker exists: knows nothing, so the report shows no own/partner split."""

    def classificar(self, org_id: str, codigos: list[str]) -> dict[str, str]:
        return {}


def _inicio_utc(dia: date) -> str:
    return datetime.combine(dia, time.min, tzinfo=SP).astimezone(timezone.utc).isoformat()


class FonteSupabase:
    """Reads for one org through the ``social_wiring``-scoped client (``leads.deps.get_leads_client``)."""

    def __init__(self, client: Any, classificador: Optional[ImoveisClassificador] = None) -> None:
        self.client = client
        self.classificador: ImoveisClassificador = classificador or SemClassificacao()

    # ---- paging ------------------------------------------------------------------------------------------------------
    def _paginar(self, tabela: str, colunas: str, org_id: UUID, id_key: str, ajustar: Any = None) -> list[dict]:
        def pagina(inicio: int, fim: int):
            q = self.client.table(tabela).select(colunas).eq("org_id", str(org_id))
            if ajustar:
                q = ajustar(q)
            return q.order(id_key).range(inicio, fim).execute().data

        return list(iter_paged_rows(pagina, page_size=_PAGE, max_pages=_MAX_PAGES, id_key=id_key, label=tabela))

    # ---- questions ---------------------------------------------------------------------------------------------------
    def leads(self, org_id: UUID, de: date, ate: date, filtros: FiltrosRelatorio) -> list[dict]:
        rows = self._paginar(
            "vw_lead_funil", "*", org_id, "lead_id",
            lambda q: q.gte("data_entrada", de.isoformat()).lte("data_entrada", ate.isoformat()),
        )
        return aplicar(rows, filtros, imovel_key="codigo_imovel")

    def _leads_por_id(self, org_id: UUID, ids: list[str]) -> dict[str, dict]:
        """The sold leads' dimensions, batched (never one query per sale)."""
        out: dict[str, dict] = {}
        for chunk in chunked(sorted(set(ids)), _LOOKUP_CHUNK):
            data = (
                self.client.table("vw_lead_funil").select("*").eq("org_id", str(org_id)).in_("lead_id", chunk).execute().data or []
            )
            out.update({str(r["lead_id"]): r for r in data})
        return out

    def vendas(self, org_id: UUID, de: date, ate: date, filtros: FiltrosRelatorio) -> list[dict]:
        ini, fim = _inicio_utc(de), _inicio_utc(ate + timedelta(days=1))
        processos = self._paginar(
            "vw_lead_processo_venda", "*", org_id, "processo_id",
            lambda q: q.gte("encerrado_em", ini).lt("encerrado_em", fim),
        )
        leads = self._leads_por_id(org_id, [str(p["lead_id"]) for p in processos if p.get("lead_id")])
        vendas: list[dict] = []
        for p in processos:
            lead = leads.get(str(p.get("lead_id"))) or {}
            vendas.append(
                {
                    "processo_id": p["processo_id"], "lead_id": p.get("lead_id"), "encerrado_em": p["encerrado_em"],
                    "valor_centavos": int(p.get("valor_centavos") or 0), "imovel_codigo": p.get("imovel_codigo") or lead.get("codigo_imovel"),
                    "origem_id": lead.get("origem_id"), "corretor_id": lead.get("corretor_id"), "atendente_id": lead.get("atendente_id"),
                    "transacao": lead.get("transacao"), "temperatura": lead.get("temperatura"), "tipo_lead": lead.get("tipo_lead"),
                    "anuncio_tier": lead.get("anuncio_tier"), "data_entrada": lead.get("data_entrada"), "fonte": "processo",
                }
            )
        vendas.extend(self._vendas_historicas(org_id, de, ate, vendas))
        return aplicar(vendas, filtros, imovel_key="imovel_codigo")

    def _vendas_historicas(self, org_id: UUID, de: date, ate: date, ja_contadas: list[dict]) -> list[dict]:
        """``lead_vendas`` rows the process chain does not already cover: the sale has no process, or its lead is not on one."""
        com_processo_lead = {str(v["lead_id"]) for v in ja_contadas if v.get("lead_id")}
        com_processo_codigo = {str(v["imovel_codigo"]).upper() for v in ja_contadas if v.get("imovel_codigo")}
        rows = self._paginar(
            "lead_vendas", "*", org_id, "id",
            lambda q: q.gte("data_venda", de.isoformat()).lte("data_venda", ate.isoformat()),
        )
        pendentes = [
            r for r in rows
            if not (r.get("lead_id") and str(r["lead_id"]) in com_processo_lead)
            and not (r.get("codigo_imovel") and str(r["codigo_imovel"]).upper() in com_processo_codigo)
        ]
        leads = self._leads_por_id(org_id, [str(r["lead_id"]) for r in pendentes if r.get("lead_id")])
        out = []
        for r in pendentes:
            lead = leads.get(str(r.get("lead_id"))) or {}
            out.append(
                {
                    "processo_id": None, "lead_id": r.get("lead_id"), "encerrado_em": r["data_venda"],
                    "valor_centavos": int(round(float(r.get("valor") or 0) * 100)), "imovel_codigo": r.get("codigo_imovel"),
                    "origem_id": r.get("origem_id") or lead.get("origem_id"), "corretor_id": r.get("corretor_id") or lead.get("corretor_id"),
                    "atendente_id": lead.get("atendente_id"), "transacao": lead.get("transacao"), "temperatura": lead.get("temperatura"),
                    "tipo_lead": lead.get("tipo_lead"), "anuncio_tier": lead.get("anuncio_tier"),
                    "data_entrada": lead.get("data_entrada"), "fonte": "historico",
                }
            )
        return out

    def campanhas(self, org_id: UUID, de: date, ate: date) -> list[dict]:
        return self._paginar(
            "lead_campanhas", "*", org_id, "id",
            lambda q: q.lte("periodo_inicio", ate.isoformat()).gte("periodo_fim", de.isoformat()),
        )

    def dimensoes(self, org_id: UUID) -> dict[str, dict]:
        from app.modules.leads.services import atendentes_service, dimensions_service

        return {
            "canais": {r["id"]: {"label": r["label"], "slug": r.get("slug")} for r in dimensions_service.list_sources(self.client, org_id)},
            "corretores": {r["id"]: r["nome"] for r in dimensions_service.list_corretores(self.client, org_id)},
            "atendentes": {r["id"]: r["nome"] for r in atendentes_service.list_atendentes(self.client, org_id)},
        }

    def referencia(self, org_id: UUID, ano: int, mes: int) -> list[dict]:
        return list(
            self.client.table("lead_fechamento_referencia").select("*").eq("org_id", str(org_id)).eq("ano", ano).eq("mes", mes)
            .execute().data or []
        )


__all__ = ["FiltrosRelatorio", "FonteSupabase", "ImoveisClassificador", "SemClassificacao", "aplicar"]
