"""Campaign control sheet — which Meta campaigns run, which imóveis they carry.

ONE generator (:func:`montar_controle`) feeds three outputs: the
``GET /api/meta/ads/controle`` screen, the "Baixar planilha" download
(:func:`para_xlsx` / :func:`para_csv`) and the manual "Gerar relatório"
(same call, a 7/30-day period). A future routine (routines organ) calls
:func:`relatorio_periodico` — the seam is here, the schedule is not built.

STATUS IS FILTERED AT TWO LEVELS, SERVER-SIDE
---------------------------------------------
The bug this module fixes: the Campanhas tab filtered "Ativa" on the
CAMPAIGN only, so an active campaign still showed its paused ads. Here a
campaign row needs its own status in ``status_campanha`` AND, unless
``status_anuncio == "todos"``, at least one AD whose own ``effective_status``
is in ``status_anuncio``; imóvel rows are built from matching ads only.
Meta's ad ``effective_status`` already inherits a paused parent
(``CAMPAIGN_PAUSED`` / ``ADSET_PAUSED``), so "Anúncio: Ativo" means the ad is
really delivering.

WHERE THE IMÓVEL COMES FROM (never guessed)
-------------------------------------------
The operator registers Meta objects on a campanha (``campanha_veiculacoes``,
``canal='meta_ads'``, ``nivel`` + ``ref_codigo``) and lists its imóveis
(``campanha_imoveis``) on /campanhas. An ad resolves most-specific first —
ad → adset → campaign — exactly like lead intake
(``campanha_resolucao.NIVEIS_EM_ORDEM``). An ad with no registered object
has NO imóvel: it is counted in ``lacunas``, never matched by name.

Reads only, DB only (the twice-daily sync owns ``ads_objects`` /
``ads_insight_snapshots`` / ``ads_activity_events``) — no Meta call, so the
screen can never be rate-limited. Money is integer cents.
"""
from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from typing import Any, Iterable, Optional
from uuid import UUID

from app.modules.meta_ads.services.leads import leads_from_actions
from app.services.campanhas_veiculacao_service import CampanhasVeiculacaoService
from app.services.table_reads import paged_rows

_SCHEMA = "social_wiring"

# ─── Status groups (pt-BR, for a non-technical reader) ──────────────────
#: group key -> Meta ``effective_status`` values. Every value Meta documents
#: for campaign/adset/ad lands in exactly one group; anything new is "outro".
STATUS_GRUPOS: dict[str, tuple[str, ...]] = {
    "ativo": ("ACTIVE",),
    "pausado": ("PAUSED", "CAMPAIGN_PAUSED", "ADSET_PAUSED"),
    "em_analise": ("IN_PROCESS", "PENDING_REVIEW", "PREAPPROVED"),
    "com_problema": ("WITH_ISSUES", "DISAPPROVED", "PENDING_BILLING_INFO"),
    "encerrado": ("ARCHIVED", "DELETED"),
}
STATUS_ROTULO: dict[str, str] = {
    "ativo": "Ativo",
    "pausado": "Pausado",
    "em_analise": "Em análise",
    "com_problema": "Com problema",
    "encerrado": "Encerrado",
    "outro": "Outro",
}
#: Accepted filter values: a group key or "todos".
FILTROS_STATUS = tuple(STATUS_ROTULO) + ("todos",)

_EVENTO_ROTULO: tuple[tuple[str, str], ...] = (
    ("run_status", "Status"),
    ("budget", "Orçamento"),
    ("creative", "Criativo"),
    ("target", "Público"),
    ("schedule", "Agenda"),
    ("bid", "Lance"),
    ("create", "Criação"),
    ("delete", "Exclusão"),
    ("name", "Nome"),
)


def grupo_status(effective_status: Optional[str]) -> str:
    s = (effective_status or "").upper()
    for grupo, valores in STATUS_GRUPOS.items():
        if s in valores:
            return grupo
    return "outro"


def _bate(effective_status: Optional[str], filtro: str) -> bool:
    return filtro == "todos" or grupo_status(effective_status) == filtro


def rotulo_evento(event_type: Optional[str]) -> str:
    t = (event_type or "").lower()
    for chave, rotulo in _EVENTO_ROTULO:
        if chave in t:
            return rotulo
    return event_type or "Alteração"


# ─── Output shape ────────────────────────────────────────────────────────
@dataclass
class Alteracao:
    quando: str  # ISO timestamp
    o_que: str  # "Status", "Orçamento", ...
    nivel: Optional[str]
    de: Optional[str]
    para: Optional[str]
    quem: Optional[str]


@dataclass
class LinhaCampanha:
    object_id: str
    nome: str
    status: str  # group key
    orcamento_diario_cents: Optional[int]
    orcamento_fonte: Optional[str]  # "campanha" | "conjuntos" | None
    orcamento_total_cents: Optional[int]
    gasto_cents: int
    leads: float
    anuncios_no_filtro: int
    anuncios_total: int
    imoveis: list[str]  # códigos
    alteracoes: list[Alteracao] = field(default_factory=list)

    @property
    def custo_por_lead_cents(self) -> Optional[int]:
        return round(self.gasto_cents / self.leads) if self.leads else None


@dataclass
class LinhaImovel:
    codigo: str
    titulo: str
    campanha_id: str  # Meta campaign object_id
    campanha_nome: str
    status_campanha: str
    status_anuncio: str  # best group among this imóvel's ads in the campaign
    anuncios_no_filtro: int
    anuncios_total: int
    primeiro_gasto: Optional[str]  # campaign's first day with spend
    gasto_campanha_cents: int
    leads_campanha: float


@dataclass
class Controle:
    since: str
    until: str
    gerado_em: str
    status_campanha: str
    status_anuncio: str
    busca: Optional[str]
    sincronizado_em: Optional[str]
    campanhas: list[LinhaCampanha]
    imoveis: list[LinhaImovel]
    lacunas: list[str]

    @property
    def total_gasto_cents(self) -> int:
        return sum(c.gasto_cents for c in self.campanhas)

    @property
    def total_leads(self) -> float:
        return sum(c.leads for c in self.campanhas)


# ─── Reads ───────────────────────────────────────────────────────────────
def _objetos(db: Any, org_id: UUID) -> list[dict]:
    return paged_rows(
        db, "ads_objects", org_id,
        select=(
            "id,object_id,level,parent_id,name,effective_status,"
            "daily_budget_cents,lifetime_budget_cents,synced_at"
        ),
    )


def _snapshots(db: Any, org_id: UUID, since: date, until: date) -> list[dict]:
    return paged_rows(
        db, "ads_insight_snapshots", org_id,
        select="id,object_id,date,spend_cents,actions",
        refine=lambda q: (
            q.eq("level", "campaign").is_("breakdown_key", "null")
            .gte("date", since.isoformat()).lte("date", until.isoformat())
        ),
    )


def _primeiro_gasto(db: Any, org_id: UUID, campaign_id: str) -> Optional[str]:
    rows = (
        db.table("ads_insight_snapshots").select("date")
        .eq("org_id", str(org_id)).eq("object_id", campaign_id)
        .eq("level", "campaign").is_("breakdown_key", "null")
        .gt("spend_cents", 0).order("date").limit(1).execute()
    ).data or []
    return rows[0]["date"] if rows else None


def _alteracoes(db: Any, org_id: UUID, since: date, until: date) -> list[dict]:
    ini = datetime(since.year, since.month, since.day, tzinfo=timezone.utc)
    fim = datetime(until.year, until.month, until.day, 23, 59, 59, tzinfo=timezone.utc)
    return paged_rows(
        db, "ads_activity_events", org_id,
        select="id,object_id,object_level,event_type,occurred_at,actor_name,old_value,new_value",
        refine=lambda q: q.gte("occurred_at", ini.isoformat()).lte("occurred_at", fim.isoformat()),
    )


def _historico_existe(db: Any, org_id: UUID) -> bool:
    rows = (
        db.table("ads_activity_events").select("id")
        .eq("org_id", str(org_id)).limit(1).execute()
    ).data or []
    return bool(rows)


# ─── The generator ───────────────────────────────────────────────────────
def montar_controle(
    admin: Any,
    org_id: UUID,
    *,
    since: date,
    until: date,
    status_campanha: str = "ativo",
    status_anuncio: str = "ativo",
    busca: Optional[str] = None,
    agora: Optional[datetime] = None,
) -> Controle:
    """Build the control sheet. ``admin`` is the un-scoped admin client
    (the same one the router holds); every read is ``org_id``-filtered."""
    for nome, valor in (("status_campanha", status_campanha), ("status_anuncio", status_anuncio)):
        if valor not in FILTROS_STATUS:
            raise ValueError(f"{nome} inválido: {valor!r}")
    agora = agora or datetime.now(timezone.utc)
    db = admin.schema(_SCHEMA)
    termo = (busca or "").strip().lower() or None

    objetos = _objetos(db, org_id)
    campanhas = {o["object_id"]: o for o in objetos if o.get("level") == "campaign"}
    adsets = {o["object_id"]: o for o in objetos if o.get("level") == "adset"}
    ads = [o for o in objetos if o.get("level") == "ad"]
    sincronizado_em = max((o.get("synced_at") or "" for o in objetos), default="") or None

    def campanha_do_ad(ad: dict) -> Optional[str]:
        aset = adsets.get(ad.get("parent_id") or "")
        return aset.get("parent_id") if aset else None

    # Registered Meta object -> campanha (internal) -> imóveis.
    registro = CampanhasVeiculacaoService(admin).listar(org_id)
    por_ref: dict[tuple[str, str], dict] = {}
    for c in registro:
        for v in c.get("veiculacoes") or []:
            if v.get("canal") == "meta_ads" and v.get("ref_codigo"):
                por_ref[(v.get("nivel") or "", str(v["ref_codigo"]))] = c

    def imoveis_do_ad(ad: dict, campaign_id: str) -> list[dict]:
        for nivel, ref in (
            ("ad", ad["object_id"]),
            ("adset", ad.get("parent_id") or ""),
            ("campaign", campaign_id),
        ):
            c = por_ref.get((nivel, ref))
            if c is not None and c.get("imoveis"):
                return list(c["imoveis"])
        return []

    # Period metrics per campaign (campaign-level snapshots are the only level stored).
    gasto: dict[str, int] = {}
    leads: dict[str, float] = {}
    for s in _snapshots(db, org_id, since, until):
        oid = s["object_id"]
        gasto[oid] = gasto.get(oid, 0) + int(s.get("spend_cents") or 0)
        leads[oid] = leads.get(oid, 0.0) + (leads_from_actions(s.get("actions") or {}) or 0.0)

    # Group ads by campaign, apply the ad-level filter.
    ads_por_campanha: dict[str, list[dict]] = {}
    for ad in ads:
        cid = campanha_do_ad(ad)
        if cid:
            ads_por_campanha.setdefault(cid, []).append(ad)

    linhas_c: list[LinhaCampanha] = []
    linhas_i: list[LinhaImovel] = []
    sem_imovel = 0
    for cid, camp in campanhas.items():
        if not _bate(camp.get("effective_status"), status_campanha):
            continue
        todos_ads = ads_por_campanha.get(cid, [])
        no_filtro = [a for a in todos_ads if _bate(a.get("effective_status"), status_anuncio)]
        if status_anuncio != "todos" and not no_filtro:
            continue

        imoveis_por_codigo: dict[str, dict] = {}
        ads_por_imovel: dict[str, list[dict]] = {}
        for ad in todos_ads:
            for im in imoveis_do_ad(ad, cid):
                imoveis_por_codigo[im["codigo"]] = im
                ads_por_imovel.setdefault(im["codigo"], []).append(ad)
        if not todos_ads:  # campaign with no ads yet: campaign-level link still counts
            for im in (por_ref.get(("campaign", cid)) or {}).get("imoveis") or []:
                imoveis_por_codigo[im["codigo"]] = im
                ads_por_imovel.setdefault(im["codigo"], [])

        nome = camp.get("name") or cid
        if termo and termo not in nome.lower() and not any(
            termo in cod.lower() or termo in (im.get("titulo") or "").lower()
            for cod, im in imoveis_por_codigo.items()
        ):
            continue

        orc_d, fonte = camp.get("daily_budget_cents"), "campanha"
        if not orc_d:
            rollup = sum(
                int(a.get("daily_budget_cents") or 0)
                for a in adsets.values()
                if a.get("parent_id") == cid and grupo_status(a.get("effective_status")) == "ativo"
            )
            orc_d, fonte = (rollup, "conjuntos") if rollup else (None, None)

        linha = LinhaCampanha(
            object_id=cid, nome=nome, status=grupo_status(camp.get("effective_status")),
            orcamento_diario_cents=orc_d, orcamento_fonte=fonte,
            orcamento_total_cents=camp.get("lifetime_budget_cents") or None,
            gasto_cents=gasto.get(cid, 0), leads=leads.get(cid, 0.0),
            anuncios_no_filtro=len(no_filtro), anuncios_total=len(todos_ads),
            imoveis=sorted(imoveis_por_codigo),
        )
        linhas_c.append(linha)
        if not imoveis_por_codigo:
            sem_imovel += 1

        primeiro = _primeiro_gasto(db, org_id, cid) if imoveis_por_codigo else None
        for codigo, im in sorted(imoveis_por_codigo.items()):
            seus = ads_por_imovel.get(codigo, [])
            seus_filtro = [a for a in seus if _bate(a.get("effective_status"), status_anuncio)]
            if status_anuncio != "todos" and seus and not seus_filtro:
                continue  # this imóvel's ads are all outside the ad filter
            grupos = [grupo_status(a.get("effective_status")) for a in (seus_filtro or seus)]
            melhor = min(grupos, key=list(STATUS_ROTULO).index) if grupos else "outro"
            linhas_i.append(LinhaImovel(
                codigo=codigo, titulo=im.get("titulo") or codigo,
                campanha_id=cid, campanha_nome=nome,
                status_campanha=linha.status, status_anuncio=melhor,
                anuncios_no_filtro=len(seus_filtro), anuncios_total=len(seus),
                primeiro_gasto=primeiro,
                gasto_campanha_cents=linha.gasto_cents, leads_campanha=linha.leads,
            ))

    # Change history, rolled up to the campaign.
    por_id = {o["object_id"]: o for o in objetos}

    def campanha_de(obj_id: Optional[str]) -> Optional[str]:
        o = por_id.get(obj_id or "")
        for _ in range(3):
            if o is None:
                return None
            if o.get("level") == "campaign":
                return o["object_id"]
            o = por_id.get(o.get("parent_id") or "")
        return None

    por_campanha = {c.object_id: c for c in linhas_c}
    for ev in _alteracoes(db, org_id, since, until):
        alvo = por_campanha.get(campanha_de(ev.get("object_id")) or "")
        if alvo is None:
            continue
        alvo.alteracoes.append(Alteracao(
            quando=str(ev.get("occurred_at") or ""), o_que=rotulo_evento(ev.get("event_type")),
            nivel=ev.get("object_level"), de=ev.get("old_value"), para=ev.get("new_value"),
            quem=ev.get("actor_name"),
        ))
    for c in linhas_c:
        c.alteracoes.sort(key=lambda a: a.quando, reverse=True)

    linhas_c.sort(key=lambda c: (-c.gasto_cents, c.nome.lower()))
    linhas_i.sort(key=lambda i: (i.codigo, i.campanha_nome.lower()))

    lacunas: list[str] = []
    if not objetos:
        lacunas.append("Nenhuma campanha sincronizada do Meta ainda (a sincronização roda às 06:10 e 18:10).")
    if sem_imovel:
        lacunas.append(
            f"{sem_imovel} campanha(s) no filtro sem imóvel vinculado — vincule a campanha, o conjunto "
            "ou o anúncio aos imóveis em Leads › Campanhas."
        )
    if objetos and not _historico_existe(db, org_id):
        lacunas.append("O histórico de alterações do Meta ainda não foi sincronizado para esta conta.")

    return Controle(
        since=since.isoformat(), until=until.isoformat(), gerado_em=agora.isoformat(),
        status_campanha=status_campanha, status_anuncio=status_anuncio, busca=busca or None,
        sincronizado_em=sincronizado_em, campanhas=linhas_c, imoveis=linhas_i, lacunas=lacunas,
    )


def periodo_ultimos(dias: int, hoje: date) -> tuple[date, date]:
    """The last ``dias`` days ending yesterday (today's spend is incomplete)."""
    fim = hoje - timedelta(days=1)
    return fim - timedelta(days=dias - 1), fim


def relatorio_periodico(admin: Any, org_id: UUID, *, dias: int, agora: datetime) -> bytes:
    """The routine seam: the 7/30-day xlsx a future scheduled job (routines
    organ) would send. Not scheduled anywhere yet — owner decision."""
    since, until = periodo_ultimos(dias, agora.date())
    return para_xlsx(montar_controle(
        admin, org_id, since=since, until=until,
        status_campanha="todos", status_anuncio="todos", agora=agora,
    ))


# ─── Rendering ───────────────────────────────────────────────────────────
def _dmy(iso: Optional[str]) -> str:
    if not iso:
        return ""
    try:
        return date.fromisoformat(iso[:10]).strftime("%d/%m/%Y")
    except ValueError:
        return iso


def _dmy_hm(iso: Optional[str]) -> str:
    if not iso:
        return ""
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except ValueError:
        return iso
    from zoneinfo import ZoneInfo

    return dt.astimezone(ZoneInfo("America/Sao_Paulo")).strftime("%d/%m/%Y %H:%M")


def _reais(cents: Optional[int]) -> Optional[float]:
    return None if cents is None else round(cents / 100, 2)


def _ultima(c: LinhaCampanha) -> str:
    if not c.alteracoes:
        return ""
    a = c.alteracoes[0]
    detalhe = f": {a.de or '—'} → {a.para or '—'}" if (a.de or a.para) else ""
    return f"{_dmy_hm(a.quando)} · {a.o_que}{detalhe}"


def _orcamento(c: LinhaCampanha) -> str:
    partes = []
    if c.orcamento_diario_cents:
        sufixo = " (soma dos conjuntos)" if c.orcamento_fonte == "conjuntos" else ""
        partes.append(f"R$ {c.orcamento_diario_cents / 100:,.2f}/dia{sufixo}")
    if c.orcamento_total_cents:
        partes.append(f"R$ {c.orcamento_total_cents / 100:,.2f} total")
    texto = " · ".join(partes) or "—"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def _filtro_txt(ctrl: Controle) -> str:
    t = (
        f"Campanha: {STATUS_ROTULO.get(ctrl.status_campanha, 'Todos')}"
        f" · Anúncio: {STATUS_ROTULO.get(ctrl.status_anuncio, 'Todos')}"
    )
    return t + (f" · Busca: {ctrl.busca}" if ctrl.busca else "")


CAB_CAMPANHAS = (
    "Campanha", "Status", "Orçamento", "Gasto no período (R$)", "Leads",
    "Custo por lead (R$)", "Anúncios no filtro", "Imóveis", "Alterações no período",
    "Última alteração",
)
CAB_IMOVEIS = (
    "Código", "Imóvel", "Campanha", "Status campanha", "Status anúncio",
    "Anúncios", "Primeiro gasto da campanha",
)


def _linha_campanha(c: LinhaCampanha) -> list[Any]:
    return [
        c.nome, STATUS_ROTULO[c.status], _orcamento(c), _reais(c.gasto_cents),
        round(c.leads, 2), _reais(c.custo_por_lead_cents),
        f"{c.anuncios_no_filtro} de {c.anuncios_total}", ", ".join(c.imoveis) or "sem vínculo",
        len(c.alteracoes), _ultima(c),
    ]


def _linha_imovel(i: LinhaImovel) -> list[Any]:
    return [
        i.codigo, i.titulo, i.campanha_nome, STATUS_ROTULO[i.status_campanha],
        STATUS_ROTULO[i.status_anuncio], f"{i.anuncios_no_filtro} de {i.anuncios_total}",
        _dmy(i.primeiro_gasto),
    ]


def para_csv(ctrl: Controle) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")  # pt-BR Excel opens ';' as columns
    w.writerow(["Controle de campanhas — Meta Ads"])
    w.writerow([f"Período: {_dmy(ctrl.since)} a {_dmy(ctrl.until)}"])
    w.writerow([f"Gerado em: {_dmy_hm(ctrl.gerado_em)}"])
    w.writerow([_filtro_txt(ctrl)])
    w.writerow([])
    w.writerow(CAB_CAMPANHAS)
    for c in ctrl.campanhas:
        w.writerow(["" if v is None else v for v in _linha_campanha(c)])
    w.writerow([])
    w.writerow(["Imóveis em campanha"])
    w.writerow(CAB_IMOVEIS)
    for i in ctrl.imoveis:
        w.writerow(_linha_imovel(i))
    for lac in ctrl.lacunas:
        w.writerow([f"Atenção: {lac}"])
    return "﻿" + buf.getvalue()  # BOM: Excel reads accents as UTF-8


def para_xlsx(ctrl: Controle) -> bytes:
    """One sheet, screenshot-clean: title, period, generated-at, filters,
    the campaign table, then the imóvel table."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    ws = wb.active
    ws.title = "Controle"
    ws.sheet_view.showGridLines = False
    titulo = Font(bold=True, size=14)
    sub = Font(size=10, color="555555")
    cab_font = Font(bold=True, color="FFFFFF")
    cab_fill = PatternFill("solid", fgColor="1F2937")
    zebra = PatternFill("solid", fgColor="F3F4F6")
    borda = Border(bottom=Side(style="thin", color="E5E7EB"))
    moeda = '"R$" #,##0.00'

    ws.append(["Controle de campanhas — Meta Ads"])
    ws["A1"].font = titulo
    ws.append([f"Período: {_dmy(ctrl.since)} a {_dmy(ctrl.until)}"])
    ws.append([f"Gerado em: {_dmy_hm(ctrl.gerado_em)}"])
    ws.append([_filtro_txt(ctrl)])
    for r in (2, 3, 4):
        ws.cell(row=r, column=1).font = sub
    ws.append([])

    def tabela(cab: Iterable[str], linhas: list[list[Any]], moeda_cols: set[int]) -> None:
        ws.append(list(cab))
        r0 = ws.max_row
        for col in range(1, len(list(cab)) + 1):
            cel = ws.cell(row=r0, column=col)
            cel.font, cel.fill = cab_font, cab_fill
            cel.alignment = Alignment(vertical="center", wrap_text=True)
        for n, valores in enumerate(linhas):
            ws.append(valores)
            for col in range(1, len(valores) + 1):
                cel = ws.cell(row=ws.max_row, column=col)
                cel.border = borda
                cel.alignment = Alignment(vertical="top", wrap_text=True)
                if n % 2:
                    cel.fill = zebra
                if col in moeda_cols:
                    cel.number_format = moeda

    tabela(CAB_CAMPANHAS, [_linha_campanha(c) for c in ctrl.campanhas], {4, 6})
    total = ws.max_row + 1
    ws.append(["TOTAL", "", "", _reais(ctrl.total_gasto_cents), round(ctrl.total_leads, 2)])
    for col in range(1, 6):
        ws.cell(row=total, column=col).font = Font(bold=True)
    ws.cell(row=total, column=4).number_format = moeda
    ws.append([])
    ws.append(["Imóveis em campanha"])
    ws.cell(row=ws.max_row, column=1).font = Font(bold=True, size=12)
    tabela(CAB_IMOVEIS, [_linha_imovel(i) for i in ctrl.imoveis], set())
    if ctrl.lacunas:
        ws.append([])
        for lac in ctrl.lacunas:
            ws.append([f"Atenção: {lac}"])
            ws.cell(row=ws.max_row, column=1).font = Font(italic=True, color="B45309")

    larguras = (34, 14, 26, 16, 10, 16, 14, 24, 12, 40)
    for i, w in enumerate(larguras, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


__all__ = [
    "Controle", "LinhaCampanha", "LinhaImovel", "Alteracao", "STATUS_GRUPOS", "STATUS_ROTULO",
    "FILTROS_STATUS", "grupo_status", "montar_controle", "periodo_ultimos",
    "relatorio_periodico", "para_csv", "para_xlsx",
]
