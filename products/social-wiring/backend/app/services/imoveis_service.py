"""Imóveis — read access over `social_wiring.imoveis` + the Vista full-pull sync.

Two responsibilities, deliberately in one module because they share the row
shape and nothing else consumes either half:

- `ImoveisService`  — query the local mirror (the page reads this, never Vista)
- `ImovelSyncService` — refresh the mirror from Vista

**Why a mirror at all, rather than proxying Vista per request.** Ratified as
D1: a scheduled full pull plus a manual refresh button. The catalog is 1919
imóveis; a page that proxied Vista would pay a round-trip per view, could not
filter or sort server-side across the whole catalog, and would break entirely
whenever Vista is down. The mirror also makes `leads.codigo_imovel` joinable.

**Why a FULL pull rather than incremental.** `DataAtualizacao` IS a real
per-imóvel change marker (36 distinct dates across the catalog — an earlier
reading that called it a feed timestamp was a page-1 recency-ordering
artifact). But the oldest value is only ~6 weeks back while `DataCadastro`
reaches 2012, so the tenant touches every listing inside a ~6-week window
regardless: an incremental sync keyed on it converges to a full pull anyway,
while adding a staleness-tracking failure mode. Full pull, measured at
4–6 minutes.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from typing import Any, Callable, Optional
from uuid import UUID
from zoneinfo import ZoneInfo

from noctusai_lib.domain.real_estate import Imovel, PropertyData, imovel_to_property_data, parse_corretores
from noctusai_lib.integrations.vista.client import VistaNotFound, VistaRecordUnpublished

from app.services import corretores_enriquecimento, imoveis_descoberta, imovel_ref_avisos, vista_divergencias
from app.services.vista_status import STATUS_IMPORTAVEIS, status_na_vitrine

logger = logging.getLogger(__name__)

__all__ = [
    "ImoveisService",
    "ImovelSyncService",
    "ImoveisLookupError",
    "RefreshCodigo",
    "SyncReport",
    "DETALHE_OK",
    "DETALHE_SUMIU",
    "DETALHE_OCULTO",
    "DETALHE_FALHOU",
    "build_imoveis_service",
    "build_sync_service",
    "garantir_no_catalogo",
]

# Row columns that are persistence-only (added by `_imovel_to_row`, not part
# of the `Imovel` model) — stripped before reconstituting `Imovel(**row)`.
# `codigo_norm` is a STORED generated column (migration 062) and exists only
# so the case-insensitive join is indexed — it is derived from `codigo`,
# which the model already carries, so passing it through would add a second
# spelling of the same fact to the domain object.
_ROW_ONLY_COLUMNS = frozenset({"org_id", "sincronizado_em", "codigo_norm"})


#: THE columns the sync may write on `social_wiring.imoveis` -- Vista-sourced ONLY. Everything WE own lives in other tables
#: (imovel_dados 118/149/158/202/300, imovel_captacao 226, the duplicate pairs, proprietario links, documents,
#: julia_proprietarios_contatos) and in `created_at` / `updated_at` / `codigo_norm` of this one; the upsert refuses a
#: row carrying anything outside this set (`_assert_so_vista`), so a future column can never be written by accident.
COLUNAS_VISTA = frozenset({
    "org_id", "codigo", "codigo_imobiliaria", "titulo", "categoria", "status", "finalidades", "cep", "logradouro",
    "numero", "complemento", "bairro", "cidade", "uf", "empreendimento", "latitude", "longitude", "valor_venda",
    "valor_locacao", "area_total", "area_privativa", "area_construida", "dormitorios", "suites", "vagas",
    "banheiro_social", "foto_destaque", "fotos", "corretores", "construtora", "data_cadastro", "data_atualizacao",
    "caracteristicas", "caracteristicas_raw", "vista_raw", "sincronizado_em", "descricao_web", "observacoes",
    "valor_condominio", "valor_iptu", "ano_construcao", "situacao", "ocupacao", "pavimentos", "posicao", "elevador",
    "portaria", "exclusivo", "aceita_permuta", "aceita_financiamento", "destaque_web", "super_destaque_web",
    "exibir_no_site", "chave", "zona", "regiao", "area_terreno", "closet", "frente", "fundos", "referencia",
    "matricula_vista", "inscricao_municipal", "video_destaque", "tour_360",
})


def _assert_so_vista(rows: list[dict]) -> None:
    """Refuse (loudly) a row that carries a column the sync does not own."""
    for row in rows:
        extra = set(row) - COLUNAS_VISTA
        if extra:
            raise ValueError(f"imoveis sync: refusing to write non-Vista column(s) {sorted(extra)} on social_wiring.imoveis")


class ImoveisLookupError(Exception):
    """The local `imoveis` lookup itself failed (a DB/transport problem —
    e.g. PostgREST unreachable), as distinct from a clean miss (`None`,
    meaning: not in the catalog). Callers that need to tell "couldn't ask"
    apart from "asked, not there" catch this specifically."""

_SCHEMA = "social_wiring"
_TABLE = "imoveis"
# Vista mirror ∪ manual captação (migration 226): what the LIST and the filter
# dropdowns read, so a manual imóvel appears with exact filters / count / order
# / pages from ONE PostgREST query. Single-imóvel `get` stays on the mirror.
_CATALOGO = "imoveis_catalogo"
# Our permanent imóvel identity (migration 063). `imoveis` is a disposable
# mirror of the ACTIVE Vista catalog; this survives an imóvel leaving it, and
# is what leads/vendas/campanhas actually reference.
_REGISTRY_TABLE = "imovel_registry"
#: One row per refresh run (migration 316; written by `imoveis_atualizacao_service`).
_EXECUCOES = "imoveis_sync_execucoes"

# Vista tolerated concurrency 8 with no throttling in the 2026-08-03
# measurement (24-call batches: 20.1s serial → 4.3s at 4 → 3.1s at 8, zero
# errors at every level). 6 is deliberately below the proven ceiling — the
# measurement was one tenant on one day, and a sync that finishes in 5
# minutes instead of 4 is not worth discovering their rate limit in
# production.
DEFAULT_SYNC_CONCURRENCY = 6
# Pacing: the seed adapter's per-org bucket (`vista:<org>`) is the ONLY pacer -- no product-side acquire.
#: The per-code refresh runs 4 at a time (owner/coordinator 2026-11-03): ~2k detalhes calls per tier, not a burst.
DETALHES_CONCURRENCY = 4
CATEGORIA_EMPREENDIMENTO = "Empreendimento"
#: How many held codes one flagged `listar` call asks about (Vista's page cap).
_LOTE_CODIGOS = 50
#: Circuit breaker for the per-code path (the twin of migration 064's): never mark more than this share (and at least
#: this many) of the walked codes as removed in one run -- a Vista hiccup must not delist the catalog.
REMOVIDOS_MAX_PCT = 20.0
REMOVIDOS_MIN_ABS = 50
_LOTE = 100
#: Fields only `listar` carries: a detalhes-only refresh keeps the mirror's existing value for them.
_CAMPOS_SO_LISTAR = ("foto_destaque", "banheiro_social", "codigo_imobiliaria")
#: The mirror columns a `listar` row is authoritative for (seed `CANDIDATE_IMOVEL_LIST_FIELDS`). Not here on purpose: `finalidades` and
#: `corretores` (listar carries a poorer version than detalhes) and `data_atualizacao` (see `_parcial_com_espelho`).
_CAMPOS_DO_LISTAR = (
    "titulo", "categoria", "status", "cidade", "bairro", "logradouro", "cep", "uf", "valor_venda", "valor_locacao",
    "area_total", "area_privativa", "area_construida", "dormitorios", "suites", "vagas", "latitude", "longitude",
    "data_cadastro", "exibir_no_site", *_CAMPOS_SO_LISTAR,
)
#: `DataAtualizacao` is a DATE in the agency's own day.
_FUSO_VISTA = ZoneInfo("America/Sao_Paulo")

# `Imovel` field name → the Vista wire key it was coerced from, for the two
# fields `normalize_place_name` canonicalizes (seed
# `noctusai_lib.domain.real_estate.imovel`). Used only to detect + log a
# place-name merge once per sync (roadmap `social-wiring-imoveis-vista-
# 2026-08` Q4, extended from `Caracteristicas` to `Cidade`/`Empreendimento`
# 2026-08-13) — never to re-derive the canonical value, which the seed
# normalizer already owns.
_PLACE_NAME_WIRE_KEYS = {"cidade": "Cidade", "empreendimento": "Empreendimento"}

# Contract §3: `caracteristicas_raw` mixes the four solar-orientation flags
# in with real amenities — Vista sends them as just another Sim/Nao key, but
# a compass direction is not something an imóvel HAS the way a piscina is.
# Slugged the same way `caracteristica_slug` would fold them (lowercase,
# whitespace-collapsed) since they carry no internal whitespace to begin
# with — `caracteristica_slug("Norte") == "norte"`.
_ORIENTACAO_SOLAR_SLUGS = frozenset({"norte", "sul", "leste", "oeste"})


def _split_orientacao_solar(caracteristicas: Optional[list]) -> tuple[list[str], list[str]]:
    """Split the four solar-orientation slugs out of the amenity list.

    Returns `(amenidades_sem_orientacao, orientacao_solar)`, both sorted so
    the split is stable across re-reads of the same row.
    """
    values = caracteristicas or []
    orientacao = sorted(v for v in values if v in _ORIENTACAO_SOLAR_SLUGS)
    amenidades = sorted(v for v in values if v not in _ORIENTACAO_SOLAR_SLUGS)
    return amenidades, orientacao


def _dias_desde_atualizacao(vista_raw: Any) -> Optional[int]:
    """`DataAtualizacaoDias` — already stored inside `vista_raw` on every
    row (detalhes-only on the wire), never surfaced until CONTRACT §3.

    Coerced defensively: this is a display nicety, not a value anything
    downstream keys on, so a missing/malformed source value yields `None`
    rather than raising — never an exception for a stale-but-cosmetic field.
    """
    if not isinstance(vista_raw, dict):
        return None
    raw = vista_raw.get("DataAtualizacaoDias")
    if raw is None:
        return None
    try:
        return int(raw)
    except (TypeError, ValueError):
        return None


def _augment_row_derived(row: dict) -> dict:
    """Add the presentation-only derived fields from CONTRACT §3 to a row
    as `SELECT *` returned it: split `orientacao_solar` out of
    `caracteristicas`, and expose `dias_desde_atualizacao`. Neither is a
    stored column — both are computed at read time from columns the row
    already carries (`caracteristicas`, `vista_raw`).

    Safe to run on the result of `ImoveisService.get`, whose OTHER consumer
    (`get_property_data` → `Imovel(**row)`) never reads `caracteristicas`
    (see `noctusai_lib.domain.real_estate.metadata.imovel_to_property_data`)
    and silently ignores unrecognized extra keys (pydantic's default
    `extra='ignore'`) — so augmenting unconditionally here, rather than
    forking a display-only variant of `get`, does not change that path's
    behaviour.
    """
    amenidades, orientacao = _split_orientacao_solar(row.get("caracteristicas"))
    row["caracteristicas"] = amenidades
    row["orientacao_solar"] = orientacao
    row["dias_desde_atualizacao"] = _dias_desde_atualizacao(row.get("vista_raw"))
    return row


#: Outcomes of one `/imoveis/detalhes` read (`ImovelSyncService.buscar_detalhe`).
DETALHE_OK = "ok"
DETALHE_SUMIU = "sumiu"  # Vista answered: the code does not exist
DETALHE_OCULTO = "oculto"  # Vista answered: the record exists but is unpublished
DETALHE_FALHOU = "falhou"  # transport / auth / 5xx: NOT evidence about the code


def _difere(a: Any, b: Any) -> bool:
    """Whether two mirror-column values differ, ignoring numeric representation (1250000 == 1250000.0 == '1250000.00')."""
    if a == b:
        return False
    try:
        return float(a) != float(b)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return str(a) != str(b)


def _conteudo_mudou(atual: dict, row: dict) -> bool:
    """Whether a freshly read row says anything the mirror row does not. `DataAtualizacao` has day precision, so equal dates prove
    nothing. A `vista_raw` key the read did not carry (the listar-only ones) is not a change."""
    if any(_difere(atual.get(c), row[c]) for c in COLUNAS_VISTA - _ROW_ONLY_COLUMNS - {"vista_raw"}):
        return True
    bruto = atual.get("vista_raw") or {}
    return any(bruto.get(k) != v for k, v in (row["vista_raw"] or {}).items())


def _lido_apos_o_dia(linha: dict, dia: date) -> bool:
    """Whether the mirror row was last read AFTER `dia` was over: only then can no later edit of that same day be missing."""
    try:
        lido = datetime.fromisoformat(str(linha.get("sincronizado_em")))
    except ValueError:  # never read, or unreadable stamp: read it again
        return False
    return (lido if lido.tzinfo else lido.replace(tzinfo=timezone.utc)).astimezone(_FUSO_VISTA).date() > dia


def _mudou_na_listagem(imovel: Imovel, linha: Optional[dict], pausado: bool) -> bool:
    """Whether a `listar` row says the mirror row needs its details read again.

    `DataAtualizacao` alone is not enough: it has day precision (`_lido_apos_o_dia`), and a status or publication change is compared on
    its own. A mirror row that never learned `exibir_no_site` is read once. A paused code is hidden by US: Vista saying "Sim" is no news."""
    if linha is None or imovel.data_atualizacao is None:
        return True
    if str(linha.get("data_atualizacao") or "")[:10] != imovel.data_atualizacao.isoformat() or not _lido_apos_o_dia(linha, imovel.data_atualizacao):
        return True
    if imovel.status is not None and imovel.status.strip().lower() != str(linha.get("status") or "").strip().lower():
        return True
    if linha.get("exibir_no_site") is None:
        return True
    return imovel.exibir_no_site is not None and imovel.exibir_no_site != linha["exibir_no_site"] and not pausado


@dataclass
class RefreshCodigo:
    """What `ImovelSyncService.refresh_codigo` did for one code."""

    codigo: str
    desfecho: str
    report: "SyncReport"
    imovel: Optional[Imovel] = None
    existia: bool = False
    #: brokers of an unpublished record (`DETALHE_OCULTO`): the stub body keeps the `Corretor` relation.
    corretores_oculto: list = field(default_factory=list)
    #: mirror columns Vista changed vs what we had: `{campo: {antes, depois}}` (empty for a new row).
    mudancas: dict[str, dict[str, Any]] = field(default_factory=dict)

    @property
    def divergencias(self) -> list[dict]:
        return list(self.report.divergencias_linhas)


@dataclass
class SyncReport:
    """What a sync actually did — the honest version.

    `detalhes_failed` exists so a report can never claim a clean run it did
    not have. An imóvel whose detalhes call failed is still upserted from its
    listar row, over the detail-only columns we already hold
    (`_parcial_com_espelho`); a NEW one lands WITHOUT caracteristicas, so
    silently counting it as synced would make the amenity filter quietly
    incomplete.
    """

    total_reported: int = 0
    pages_fetched: int = 0
    upserted: int = 0
    detalhes_fetched: int = 0
    detalhes_failed: list[str] = field(default_factory=list)
    page_failures: list[str] = field(default_factory=list)
    # Hidden imóveis NOT written because the pause notices were unreadable (`_aplicar_pausa`): the run is incomplete, they are retried.
    retidos_codigos: list[str] = field(default_factory=list)
    started_at: Optional[str] = None
    finished_at: Optional[str] = None
    duration_seconds: float = 0.0
    # Registry maintenance (migration 063). Kept OUT of `complete` on
    # purpose — see the property below.
    registry_ativos: int = 0
    registry_delistados: int = 0
    registry_failures: list[str] = field(default_factory=list)
    # Which path ran and how it ended (the Vista `listar` outage made the path a fact worth reporting).
    caminho: str = "listar"  # listar | detalhes
    escopo: Optional[str] = None  # detalhes path: vitrine | resto | todos
    status: str = ""  # "" = derive from `complete`; ok | incompleto | listar_vazio | removidos_excessivos
    listar_vazio_pagina: bool = False
    novos: int = 0
    atualizados: int = 0
    inalterados: int = 0
    removidos: int = 0
    removidos_codigos: list[str] = field(default_factory=list)
    removidos_exclusivos: list[str] = field(default_factory=list)
    # Codes this run PAUSED with a new `ref_sumiu_no_vista` notice / recorded as new in Vista (`imovel_ref_avisos`): the owner's
    # WhatsApp warning reads these (`imoveis_atualizacao_service._avisar_dono`).
    pausados_codigos: list[str] = field(default_factory=list)
    novos_vista_codigos: list[str] = field(default_factory=list)
    descobertos: list[str] = field(default_factory=list)
    sonda_falhas: list[str] = field(default_factory=list)
    chamadas: dict[str, int] = field(default_factory=dict)
    # Vista-vs-ours divergences opened this run (TRANSITIONAL -- `vista_divergencias`, NOC-REMEDIATE[transicao-vista-divergencias]).
    divergencias_linhas: list[dict] = field(default_factory=list)
    divergencias_erros: list[str] = field(default_factory=list)
    divergencias_comparadas: int = 0
    # What Vista changed this run (history rows written): the per-run in-app notice reports these. Owner 2026-11-04.
    vista_imoveis_atualizados: int = 0
    vista_campos_atualizados: int = 0
    vista_enviados: int = 0

    @property
    def complete(self) -> bool:
        """True only when the CATALOG PULL skipped nothing.

        `registry_failures` is deliberately excluded. `complete` gates the
        registry sweep itself — folding registry errors into it would mean a
        failed sweep marks the run incomplete, which on the next run would
        skip the sweep that was trying to repair it. The registry is
        reported separately by `as_dict` and logged loudly; it is never
        hidden, just not self-referential.
        """
        return not self.page_failures and not self.detalhes_failed and not self.retidos_codigos

    @property
    def status_final(self) -> str:
        return self.status or ("ok" if self.complete else "incompleto")

    def as_dict(self) -> dict:
        return {
            "caminho": self.caminho,
            "escopo": self.escopo,
            "status": self.status_final,
            "novos": self.novos,
            "atualizados": self.atualizados,
            "inalterados": self.inalterados,
            "removidos": self.removidos,
            "removidos_codigos": self.removidos_codigos[:100],
            "removidos_exclusivos": self.removidos_exclusivos[:100],
            "pausados_codigos": self.pausados_codigos[:100],
            "novos_vista_codigos": self.novos_vista_codigos[:100],
            "falhas": len(self.detalhes_failed) + len(self.page_failures) + len(self.retidos_codigos),
            "retidos_codigos": self.retidos_codigos[:100],
            "descobertos": self.descobertos,
            "sonda_falhas": self.sonda_falhas,
            "chamadas": dict(self.chamadas),
            "divergencias_novas": len(self.divergencias_linhas),
            "divergencias": [{"codigo": r["codigo"], "campo": r["campo"]} for r in self.divergencias_linhas[:50]],
            "divergencias_erros": self.divergencias_erros[:20],
            "divergencias_comparadas": self.divergencias_comparadas,
            "vista_imoveis_atualizados": self.vista_imoveis_atualizados,
            "vista_campos_atualizados": self.vista_campos_atualizados,
            "vista_enviados": self.vista_enviados,
            "total_reported": self.total_reported,
            "pages_fetched": self.pages_fetched,
            "upserted": self.upserted,
            "detalhes_fetched": self.detalhes_fetched,
            "detalhes_failed": self.detalhes_failed,
            "detalhes_failed_count": len(self.detalhes_failed),
            "page_failures": self.page_failures,
            "complete": self.complete,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "duration_seconds": round(self.duration_seconds, 1),
            "registry_ativos": self.registry_ativos,
            "registry_delistados": self.registry_delistados,
            "registry_failures": self.registry_failures,
            "registry_failures_count": len(self.registry_failures),
        }


def _imovel_to_row(imovel: Imovel, org_id: UUID, synced_at: str) -> dict:
    """Flatten an `Imovel` into a `social_wiring.imoveis` row.

    `finalidades` / `caracteristicas` are frozensets in the model and arrays
    in the column — sorted on the way out so a re-sync of unchanged data
    produces an identical row rather than a spurious UPDATE.
    """
    return {
        "org_id": str(org_id),
        "codigo": imovel.codigo,
        "codigo_imobiliaria": imovel.codigo_imobiliaria,
        "titulo": imovel.titulo,
        "categoria": imovel.categoria,
        "status": imovel.status,
        "finalidades": sorted(imovel.finalidades),
        "cep": imovel.cep,
        "logradouro": imovel.logradouro,
        "numero": imovel.numero,
        "complemento": imovel.complemento,
        "bairro": imovel.bairro,
        "cidade": imovel.cidade,
        "uf": imovel.uf,
        "empreendimento": imovel.empreendimento,
        "latitude": imovel.latitude,
        "longitude": imovel.longitude,
        "valor_venda": imovel.valor_venda,
        "valor_locacao": imovel.valor_locacao,
        "area_total": imovel.area_total,
        "area_privativa": imovel.area_privativa,
        "area_construida": imovel.area_construida,
        "dormitorios": imovel.dormitorios,
        "suites": imovel.suites,
        "vagas": imovel.vagas,
        "banheiro_social": imovel.banheiro_social,
        "foto_destaque": imovel.foto_destaque,
        "fotos": list(imovel.fotos),
        "corretores": [c.model_dump(mode="json") for c in imovel.corretores],
        "construtora": imovel.construtora,
        "data_cadastro": imovel.data_cadastro.isoformat() if imovel.data_cadastro else None,
        "data_atualizacao": (
            imovel.data_atualizacao.isoformat() if imovel.data_atualizacao else None
        ),
        "caracteristicas": sorted(imovel.caracteristicas),
        "caracteristicas_raw": imovel.caracteristicas_raw,
        "vista_raw": imovel.vista_raw,
        "sincronizado_em": synced_at,
        # ── the 29 fields from CONTRACT §1 (imoveis-vista-field-surface) ──
        # Direct attribute access, NOT `getattr(..., None)`. The dispatch
        # that wrote this slice used a `getattr` bridge because the seed
        # `Imovel` dataclass was still landing on a sibling branch; both are
        # merged now, so the bridge is gone. It had to go: a `None` default
        # turns a typo'd or removed field name into a silently-NULL column,
        # which reads downstream as "Vista does not populate this" — exactly
        # the silent-error shape the amenity/photo investigation had to
        # untangle by hand. Direct access fails loudly at the first row
        # instead. Column order mirrors CONTRACT §1's table.
        #
        # 🔴 CORRECTION 2026-09-04: `lavabo`/`copa`/`escritorio` are
        # DELIBERATELY absent — Vista shadows all three (returns `null` at
        # the top level) whenever `Caracteristicas` rides in the same
        # request, which our sync always does. The values are correct and
        # already present in `caracteristicas`/`caracteristicas_raw` — a
        # column here would just be permanently NULL. `elevador`/`portaria`
        # were checked against the same collision and are NOT shadowed.
        "descricao_web": imovel.descricao_web,
        "observacoes": imovel.observacoes,
        "valor_condominio": imovel.valor_condominio,
        "valor_iptu": imovel.valor_iptu,
        "ano_construcao": imovel.ano_construcao,
        "situacao": imovel.situacao,
        "ocupacao": imovel.ocupacao,
        "pavimentos": imovel.pavimentos,
        "posicao": imovel.posicao,
        "elevador": imovel.elevador,
        "portaria": imovel.portaria,
        "exclusivo": imovel.exclusivo,
        "aceita_permuta": imovel.aceita_permuta,
        "aceita_financiamento": imovel.aceita_financiamento,
        "destaque_web": imovel.destaque_web,
        "super_destaque_web": imovel.super_destaque_web,
        "exibir_no_site": imovel.exibir_no_site,
        "chave": imovel.chave,
        "zona": imovel.zona,
        "regiao": imovel.regiao,
        "area_terreno": imovel.area_terreno,
        "closet": imovel.closet,
        "frente": imovel.frente,
        "fundos": imovel.fundos,
        "referencia": imovel.referencia,
        "matricula_vista": imovel.matricula_vista,
        "inscricao_municipal": imovel.inscricao_municipal,
        "video_destaque": imovel.video_destaque,
        "tour_360": imovel.tour_360,
    }


def _record_place_name_variants(
    imovel: Imovel, variants: dict[str, dict[str, set[str]]]
) -> None:
    """Accumulate raw→canonical place-name spellings seen so far this sync.

    Doesn't log anything — `sync()` logs ONCE, after the whole catalog has
    been walked, so a 1919-imóvel sync doesn't produce a line per row for
    the same collision (Q4's "log the merge once at sync time, not once per
    row", extended from `Caracteristicas` to `Cidade`/`Empreendimento`).
    Keyed by the CANONICAL value so multiple raw spellings that fold to it
    accumulate in one bucket; a bucket with >1 raw spelling is a merge.
    """
    for field_name, wire_key in _PLACE_NAME_WIRE_KEYS.items():
        canonical = getattr(imovel, field_name)
        raw = imovel.vista_raw.get(wire_key)
        if not canonical or not isinstance(raw, str):
            continue
        raw_clean = raw.strip()
        if not raw_clean:
            continue
        variants[field_name].setdefault(canonical, set()).add(raw_clean)


def _log_place_name_merges(
    org_id: UUID, variants: dict[str, dict[str, set[str]]]
) -> None:
    """Surface any place-name spelling this sync merged — a live tenant
    data-quality issue (roadmap Q4), not silently absorbed by the
    normalizer. One line per (field, canonical value), not per row.
    """
    for field_name, by_canonical in variants.items():
        for canonical, raw_variants in by_canonical.items():
            if len(raw_variants) > 1:
                logger.warning(
                    "imoveis sync: org=%s merged %d %s spelling(s) into %r — %s",
                    org_id, len(raw_variants), field_name, canonical,
                    sorted(raw_variants),
                )


class ImoveisService:
    """Read/query `social_wiring.imoveis`. Every query filters `org_id`
    explicitly — defense in depth on top of RLS."""

    def __init__(self, client: Any):
        self._client = client

    def _table(self):
        return self._client.schema(_SCHEMA).table(_TABLE)

    def _catalogo(self):
        return self._client.schema(_SCHEMA).table(_CATALOGO)

    @staticmethod
    def _visao(query: Any, situacao: str, tipo: str) -> Any:
        """The `situacao` / `tipo` filters on a catalog query. Each is ONE `or=` clause, so a NULL status / categoria has a stated side:
        no status = not available (unless ours), no categoria = an ordinary imóvel."""
        disponiveis = ",".join(f'"{s}"' for s in STATUS_IMPORTAVEIS)
        if situacao == "disponiveis":
            query = query.or_(f"status.in.({disponiveis}),fonte.eq.manual")
        elif situacao == "indisponiveis":
            query = query.eq("fonte", "vista").or_(f"status.is.null,status.not.in.({disponiveis})")
        if tipo == "imoveis":
            query = query.or_(f"categoria.is.null,categoria.neq.{CATEGORIA_EMPREENDIMENTO}")
        elif tipo == "empreendimentos":
            query = query.eq("categoria", CATEGORIA_EMPREENDIMENTO)
        return query

    def list(
        self,
        org_id: UUID,
        *,
        page: int = 1,
        page_size: int = 24,
        status: Optional[str] = None,
        categoria: Optional[str] = None,
        cidade: Optional[str] = None,
        bairro: Optional[str] = None,
        search: Optional[str] = None,
        caracteristicas: Optional[list[str]] = None,
        possivel_duplicado: Optional[bool] = None,
        situacao: Optional[str] = None,
        tipo: Optional[str] = None,
    ) -> dict:
        """One page of the catalog. The mirror also holds sold / rented / suspended imóveis and developments, so the DEFAULT view is
        the day-to-day one: `situacao=disponiveis` (for sale or rent; every manual imóvel) and `tipo=imoveis` (no `Empreendimento`).
        Asking for something specific (`status` / `categoria` / a search) drops the matching default; `todos` drops it explicitly."""
        situacao = situacao or ("todos" if status or search else "disponiveis")
        tipo = tipo or ("todos" if categoria or search else "imoveis")
        query = self._catalogo().select("*", count="exact").eq("org_id", str(org_id))
        query = self._visao(query, situacao, tipo)
        if status:
            query = query.eq("status", status)
        if categoria:
            query = query.eq("categoria", categoria)
        if cidade:
            query = query.eq("cidade", cidade)
        if bairro:
            query = query.eq("bairro", bairro)
        if possivel_duplicado is not None:
            # View column (migration 228): a pending duplicate pair involves it.
            query = query.eq("possivel_duplicado", possivel_duplicado)
        if caracteristicas:
            # Array containment — the GIN index on `caracteristicas` serves
            # this. Semantics are AND (has ALL of them), which is what a
            # buyer filtering "piscina + churrasqueira" means.
            query = query.contains("caracteristicas", caracteristicas)
        if search:
            term = f"%{search}%"
            query = query.or_(
                f"codigo.ilike.{term},titulo.ilike.{term},bairro.ilike.{term}"
            )

        start = max(0, (page - 1) * page_size)
        result = (
            query.order("data_atualizacao", desc=True)
            .range(start, start + page_size - 1)
            .execute()
        )
        rows = [_augment_row_derived(row) for row in (result.data or [])]
        total = getattr(result, "count", None)
        total = len(rows) if total is None else total
        pages = max(1, (total + page_size - 1) // page_size)
        return {"items": rows, "total": total, "page": page, "pages": pages}

    def get(self, org_id: UUID, codigo: str) -> Optional[dict]:
        """Resolve one imóvel by código, case-insensitively.

        Matches `codigo_norm` (migration 062), NOT `codigo`. The codes
        reaching this method come from human-typed and portal-supplied
        sources — WhatsApp messages, XLSX cells, webhook payloads — and an
        exact match silently missed every one whose case differed: 2406
        leads on the live tenant. `codigo_norm` is a STORED generated
        column, so this is an indexed equality, not a scan.
        """
        result = (
            self._table()
            .select("*")
            .eq("org_id", str(org_id))
            .eq("codigo_norm", codigo.strip().upper())
            .limit(1)
            .execute()
        )
        rows = result.data or []
        return _augment_row_derived(rows[0]) if rows else None

    def get_property_data(self, org_id: UUID, codigo: str) -> Optional[PropertyData]:
        """Resolve `codigo` against the local mirror, shaped as
        `PropertyData` — the YouTube-metadata carrier WhatsApp intake and
        the youtube-dashboard upload path both consume.

        `None` means a clean miss: `codigo` is not in `social_wiring.imoveis`
        for this org (either it doesn't exist on the tenant, or the sync
        hasn't run yet) — a real, actionable fact, never silently patched
        over with a live Vista call (roadmap
        `social-wiring-imoveis-vista-2026-08`, P2.5: no fallback branch).

        Raises `ImoveisLookupError` when the lookup ITSELF fails (the query
        errored — a DB/transport problem), which is a different failure
        mode from "not there" and must not be reported to the caller as a
        plain miss.
        """
        from postgrest.exceptions import APIError as PostgrestAPIError

        try:
            row = self.get(org_id, codigo)
        except PostgrestAPIError as exc:
            raise ImoveisLookupError(
                f"local imoveis lookup failed for {codigo!r}: {exc}"
            ) from exc
        if row is None:
            return None
        imovel = Imovel(**{k: v for k, v in row.items() if k not in _ROW_ONLY_COLUMNS})
        return imovel_to_property_data(imovel)

    def _select_all(self, columns: str, org_id: UUID, *, visao: Optional[tuple[str, str]] = None) -> list[dict]:
        """Fetch EVERY matching row, paginating past PostgREST's row cap.

        **This exists because of a measured bug, not a hypothetical one.**
        PostgREST caps an unpaginated `select` at its configured maximum
        (1000 by default). A bare `.select(...).execute()` over a
        1919-imovel catalog therefore returns the first 1000 rows and reports
        no error at all — the caller cannot distinguish a complete answer
        from a truncated one.

        Verified live 2026-08-03 against the real catalog: the aggregate
        helpers below reported 19 categorias and 16 cidades where the true
        counts are 20 and 18. Two whole categories and two whole cities were
        missing from the filter dropdowns, silently, because they only occur
        in the tail of the table.

        That is exactly the shape this codebase treats as a defect — an
        incomplete answer presented as a complete one.

        NOC-REMEDIATE[query-efficiency]: `filter_options` and
        `caracteristica_counts` pull every row to aggregate in Python. At
        ~1919 rows that is fine; at 50k it is not. Replace with a
        Postgres-side aggregate (a view or RPC returning distinct values and
        slug counts) rather than raising the page size. Named destination:
        roadmap `social-wiring-imoveis-vista-2026-08`, Phase 2 follow-up. — 2026-08-04
        """
        page_size = 1000
        out: list[dict] = []
        start = 0
        while True:
            query = self._catalogo().select(columns).eq("org_id", str(org_id))
            if visao:
                query = self._visao(query, *visao)
            result = query.range(start, start + page_size - 1).execute()
            rows = result.data or []
            out.extend(rows)
            if len(rows) < page_size:
                return out
            start += page_size

    def filter_options(self, org_id: UUID) -> dict:
        """Distinct values for the filter dropdowns, derived from stored rows.

        Derived, never hardcoded — the same rule as the Vista field
        calibration. A frozen list goes stale the moment the tenant adds a
        categoria, and it would go stale silently.
        """
        rows = self._select_all("status,categoria,cidade,bairro", org_id)
        out: dict[str, list[str]] = {}
        for key in ("status", "categoria", "cidade", "bairro"):
            values = {r.get(key) for r in rows if r.get(key)}
            out[key] = sorted(values)
        return out

    def caracteristica_counts(self, org_id: UUID) -> dict[str, int]:
        """How many imóveis carry each amenity slug.

        Powers a usage-ordered filter UI. The census found 28 of the 76
        tenant keys are never `Sim` — surfacing them would be 28 filters
        that always return nothing, so the UI orders by this and drops the
        zeroes.

        Excludes the four solar-orientation slugs (CONTRACT §3) — `norte`/
        `sul`/`leste`/`oeste` are not amenities and must not appear in the
        amenity-filter counts, the same split `_augment_row_derived` applies
        to a single row's `caracteristicas`. Counts the DEFAULT view of `list` (available, no developments): a sold imóvel's
        piscina is not one a buyer can have.
        """
        counts: dict[str, int] = {}
        for row in self._select_all("caracteristicas", org_id, visao=("disponiveis", "imoveis")):
            for slug in row.get("caracteristicas") or []:
                if slug in _ORIENTACAO_SOLAR_SLUGS:
                    continue
                counts[slug] = counts.get(slug, 0) + 1
        return dict(sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])))


class ImovelSyncService:
    """Full-catalog pull from Vista into `social_wiring.imoveis`."""

    def __init__(
        self,
        client: Any,
        adapter: Any,
        *,
        concurrency: int = DEFAULT_SYNC_CONCURRENCY,
        duplicate_detector: Optional[Callable[..., Any]] = None,
        sonda_max_falhas: int = imoveis_descoberta.SONDA_MAX_FALHAS_PADRAO,
    ):
        self._client = client
        self._adapter = adapter
        self._concurrency = max(1, concurrency)
        # DI seam for the possível-duplicado step (CONTRACT §8.6); `None` =
        # `duplicatas_service.detectar`.
        self._duplicate_detector = duplicate_detector
        self._sonda_max_falhas = max(1, sonda_max_falhas)
        self._div: Optional[vista_divergencias.Execucao] = None
        # Ref-divergence notices (migration 333): codes Vista has and we did not, collected over a run, flushed once at its end.
        self._novas_run: list[str] = []
        self._pausados: set[str] = set()  # canonical codes paused when the run began (`_preparar_run`)
        #: code -> the `Corretor` relation of an UNPUBLISHED record's stub body (read by `refresh_codigo`)
        self.corretores_ocultos: dict[str, list] = {}

    def _table(self):
        return self._client.schema(_SCHEMA).table(_TABLE)

    def _preparar_run(self, org_id: UUID, report: SyncReport) -> dict[str, dict]:
        """What every run needs before its first Vista read: the mirror index, the paused codes, the divergence context."""
        self._div = vista_divergencias.iniciar(self._client.schema(_SCHEMA), org_id, self._adapter)
        espelho = self._indice_espelho(org_id)
        self._novas_run = []
        # Unreadable => empty: a hidden code then never counts as unchanged and `_aplicar_pausa` holds it back.
        self._pausados = (self._avisos(report, "pausados", imovel_ref_avisos.codigos_pausados, org_id) if espelho else None) or set()
        return espelho

    async def sync(
        self, org_id: UUID, *, with_detalhes: bool = True, page_size: int = 50
    ) -> SyncReport:
        """Walk Vista's catalog (UNPUBLISHED listings included) and bring the mirror up to date.

        1. `listar` with the unpublished flags, filtered to `STATUS_IMPORTAVEIS`: everything for sale or rent, new codes included.
        2. The codes we hold that step 1 did not return (sold, rented, suspended, pending...), asked for by `Codigo` in batches: their
           status is followed whatever it becomes. The rest of Vista's archive (~11k codes we never held) is not imported.
        3. An ACTIVE code neither step returned is asked for on its own before it is called removed (`_confirmar_ausentes`).

        A code the flagged listing returns is NOT removed: "not published" is `exibir_no_site=false`, "removed" is the registry sweep.
        `with_detalhes=True` (ratified as D2) reads `detalhes` -- the only source of `caracteristicas` and `FinalidadeStatus` -- for the
        rows the listing says changed (`_mudou_na_listagem`), not for the whole catalog. Idempotent by `(org_id, codigo)`.
        """
        report = SyncReport()
        started = datetime.now(timezone.utc)
        report.started_at = synced_at = started.isoformat()
        espelho = self._preparar_run(org_id, report)
        # {"cidade": {canonical: {raw spellings seen}}, "empreendimento": {...}}
        place_name_variants: dict[str, dict[str, set[str]]] = {
            field_name: {} for field_name in _PLACE_NAME_WIRE_KEYS
        }
        vistos: set[str] = set()

        async def processar(imoveis: list[Imovel]) -> None:
            await self._process_page(imoveis, org_id, synced_at, with_detalhes, report, place_name_variants, espelho, vistos)

        a_venda = {"Status": list(STATUS_IMPORTAVEIS)}
        first = await self._fetch_page(1, page_size, report, a_venda)
        vazio_com_espelho = (
            (first is None and report.listar_vazio_pagina) or (first is not None and not first.items)
        ) and bool(espelho)
        if first is None or vazio_com_espelho:
            report.finished_at = datetime.now(timezone.utc).isoformat()
            if vazio_com_espelho:
                # 🔴 `listar` says "nothing" while the mirror holds the catalog: that is Vista going silent (2026-10-23
                # on), not an empty agency. Refuse to go on -- the registry sweep would mark the WHOLE catalog removed.
                report.status = "listar_vazio"
                logger.error(
                    "imoveis sync: Vista `listar` returned NO rows for org=%s while the mirror has rows -- refusing to "
                    "sweep the registry (it would delist the whole catalog). status=listar_vazio", org_id,
                )
            return report

        report.total_reported = first.total
        await processar(first.items)

        sem = asyncio.Semaphore(self._concurrency)

        async def one_page(page_no: int) -> None:
            async with sem:
                page = await self._fetch_page(page_no, page_size, report, a_venda)
                if page is not None:
                    await processar(page.items)

        await asyncio.gather(*(one_page(p) for p in range(2, first.pages + 1)))

        fora_da_venda = [linha["codigo"] for norm, linha in espelho.items() if norm not in vistos]

        async def um_lote(lote: list[str]) -> None:
            async with sem:
                page = await self._fetch_page(1, _LOTE_CODIGOS, report, {"Codigo": lote})
                if page is not None:
                    await processar(page.items)

        await asyncio.gather(*(
            um_lote(fora_da_venda[i:i + _LOTE_CODIGOS]) for i in range(0, len(fora_da_venda), _LOTE_CODIGOS)
        ))
        ativos_antes = self._avisos(report, "ativos_antes", self._ativos_do_registro, org_id)
        if report.complete and espelho:
            await self._confirmar_ausentes(org_id, espelho, vistos, ativos_antes, synced_at, report, place_name_variants)

        finished = datetime.now(timezone.utc)
        report.finished_at = finished.isoformat()
        report.duration_seconds = (finished - started).total_seconds()

        _log_place_name_merges(org_id, place_name_variants)
        self._fechar_divergencias(report)

        # Registry sweep — AFTER the upserts, and only on a complete run.
        #
        # Gated on `report.complete` deliberately. The sweep infers "this
        # imóvel left Vista" from "the sync did not touch it this
        # run". On a run that dropped pages, thousands of untouched imóveis
        # are untouched because the FETCH failed, not because they were
        # deleted — sweeping then would delist the catalog wholesale and stamp
        # snapshots over live listings. A skipped sweep costs one night of
        # lag; a wrong sweep costs the truth.
        if report.complete and not vistos and espelho:
            report.status = "listar_vazio"
            logger.error(
                "imoveis sync: `listar` pages matched NOTHING for org=%s while the mirror has rows -- refusing to sweep "
                "the registry. status=listar_vazio", org_id,
            )
        elif report.complete:
            self._sweep_registry(org_id, synced_at, report)
            if ativos_antes is not None:
                ativos_depois = self._avisos(report, "ativos_depois", self._ativos_do_registro, org_id)
                sumiram = sorted(ativos_antes - ativos_depois) if ativos_depois is not None else []
                if sumiram:
                    abertos = self._avisos(report, "sumiram", imovel_ref_avisos.registrar_sumiram, org_id, sumiram, origem="listar (sweep)")
                    report.pausados_codigos.extend(abertos or [])
            self._detect_duplicates(org_id)
        else:
            logger.warning(
                "imoveis sync: skipping registry sweep for org=%s — the run "
                "was incomplete, so 'not seen' does not mean 'gone from Vista'.",
                org_id,
            )

        self._registrar_novas_do_run(org_id, report)
        if not report.complete:
            # Loud, not silent. A partially-complete sync that reports success
            # is how an amenity filter quietly stops matching.
            logger.warning(
                "imoveis sync incomplete for org=%s — %d page failure(s), "
                "%d detalhes failure(s); %d upserted, %d unchanged, %d reported",
                org_id, len(report.page_failures), len(report.detalhes_failed),
                report.upserted, report.inalterados, report.total_reported,
            )
        else:
            logger.info(
                "imoveis sync complete for org=%s — new=%d updated=%d unchanged=%d in %.1fs, calls=%s",
                org_id, report.novos, report.atualizados, report.inalterados, report.duration_seconds, report.chamadas,
            )
        return report

    async def _confirmar_ausentes(
        self, org_id: UUID, espelho: dict[str, dict], vistos: set[str], ativos: Optional[set[str]], synced_at: str,
        report: SyncReport, place_name_variants: dict[str, dict[str, set[str]]],
    ) -> None:
        """Ask Vista for each ACTIVE code no listing returned before the sweep calls it removed.

        Past the sweep's own circuit breaker (migration 064) nothing is asked: that many absences are a Vista fault, and the sweep
        refuses. A call that fails makes the run incomplete, which postpones the sweep."""
        ausentes = sorted((ativos or set()) - vistos)
        if len(ausentes) > REMOVIDOS_MIN_ABS and len(ausentes) * 100 > REMOVIDOS_MAX_PCT * len(ativos or ()):
            return
        sem = asyncio.Semaphore(min(self._concurrency, DETALHES_CONCURRENCY))

        async def um(codigo: str) -> tuple[str, Optional[Imovel], str]:
            async with sem:
                return (codigo, *await self.buscar_detalhe(codigo, report))

        lidos = await asyncio.gather(*(um(espelho[c]["codigo"]) for c in ausentes if c in espelho))
        achados = [
            self._mesclar_com_espelho(im, espelho[codigo.strip().upper()]) for codigo, im, desfecho in lidos
            if desfecho == DETALHE_OK and im is not None
        ]
        await self._gravar_lidos(org_id, achados, synced_at, report, espelho, place_name_variants)
        self._ocultar(org_id, [codigo for codigo, _, desfecho in lidos if desfecho == DETALHE_OCULTO], synced_at)

    async def _gravar_lidos(
        self, org_id: UUID, lidos: list[Imovel], synced_at: str, report: SyncReport, espelho: dict[str, dict],
        place_name_variants: dict[str, dict[str, set[str]]], *, forcar: bool = False,
    ) -> None:
        """Store the imóveis whose details were read (already merged with the mirror): new and changed rows are written, a row that says
        nothing new is only stamped as read. Shared by the listar and the per-code paths."""
        conhecidos = [im for im in lidos if im.codigo.strip().upper() in espelho]
        inteiras = {} if forcar else self._linhas_espelho(org_id, [espelho[im.codigo.strip().upper()]["codigo"] for im in conhecidos])
        escrever: list[Imovel] = []
        iguais: list[str] = []
        for im in lidos:
            norm = im.codigo.strip().upper()
            if norm not in espelho:
                report.novos += 1
                escrever.append(im)
                continue
            row = _imovel_to_row(im, org_id, synced_at)
            if norm in self._pausados:
                row["exibir_no_site"] = False
            inteira = inteiras.get(espelho[norm]["codigo"])
            if inteira is not None and not _conteudo_mudou(inteira, row):
                iguais.append(espelho[norm]["codigo"])
            else:
                report.atualizados += 1
                escrever.append(im)
        for im in escrever:
            _record_place_name_variants(im, place_name_variants)
        retidos = len(report.retidos_codigos)
        novas = [im.codigo for im in escrever if im.codigo.strip().upper() not in espelho]
        self.gravar_imoveis(org_id, escrever, synced_at, report)
        report.atualizados -= len(report.retidos_codigos) - retidos  # held back: not written, so not updated
        if espelho:  # an org's very first import never produces `ref_nova` notices
            self._novas_run.extend(novas)
        self._carimbar(org_id, iguais, synced_at, report)
        await self._divergencias(self._sem_retidos(lidos, report))
        self._avisos_dos_vistos(org_id, lidos, report)

    def _carimbar(self, org_id: UUID, codigos: list[str], synced_at: str, report: SyncReport) -> None:
        """Vista answered for these and nothing changed: only the read stamp moves."""
        report.inalterados += len(codigos)
        for i in range(0, len(codigos), _LOTE):
            self._table().update({"sincronizado_em": synced_at}).eq("org_id", str(org_id)).in_("codigo", codigos[i:i + _LOTE]).execute()

    def _ocultar(self, org_id: UUID, codigos: list[str], synced_at: str) -> None:
        """The record exists in Vista but is not published: hide it. NOT a removal -- the registry keeps it active."""
        for i in range(0, len(codigos), _LOTE):
            self._table().update({"exibir_no_site": False, "sincronizado_em": synced_at}).eq("org_id", str(org_id)).in_(
                "codigo", codigos[i:i + _LOTE]).execute()

    # ─── Per-code refresh (modo="detalhes") ─────────────────────────────
    #
    # `/imoveis/listar` is the only endpoint that enumerates the catalog; when Vista leaves it silent (2026-10-23 on) the
    # mirror is kept current one CODE at a time from `/imoveis/detalhes`, through the same `vista_to_imovel` mapping and
    # the same `_imovel_to_row` upsert as the listar path. The tiers keep the call volume sane: every 2h only the
    # "vitrine" (public, still listed) codes + discovery; once a day the rest (sold / suspended / hidden / removed).

    def _mirror_tem_linhas(self, org_id: UUID) -> bool:
        resp = (
            self._table().select("codigo").eq("org_id", str(org_id)).limit(1).execute()
        )
        return bool(resp.data)

    def _paginado(self, tabela: Callable[[], Any], colunas: str, org_id: UUID, ordem: str, filtro: Optional[Callable[[Any], Any]] = None) -> list[dict]:
        saida: list[dict] = []
        inicio = 0
        while True:
            q = tabela().select(colunas).eq("org_id", str(org_id))
            if filtro:
                q = filtro(q)
            rows = q.order(ordem).range(inicio, inicio + 999).execute().data or []
            saida.extend(rows)
            if len(rows) < 1000:
                return saida
            inicio += 1000

    def _indice_espelho(self, org_id: UUID) -> dict[str, dict]:
        """norm(codigo) -> the mirror columns the refresh needs (paged: PostgREST caps a select at 1000 rows)."""
        rows = self._paginado(
            self._table, "codigo, status, exibir_no_site, data_atualizacao, sincronizado_em, "
            + ", ".join(_CAMPOS_SO_LISTAR), org_id, "codigo",
        )
        return {r["codigo"].strip().upper(): r for r in rows if r.get("codigo")}

    def _removidos_no_registro(self, org_id: UUID) -> set[str]:
        rows = self._paginado(
            self._registry_table, "codigo_canonical", org_id, "codigo_canonical",
            filtro=lambda q: q.eq("ativo_no_vista", False).not_.is_("delistado_em", "null"),
        )
        return {r["codigo_canonical"] for r in rows}

    @staticmethod
    def _e_vitrine(linha: dict) -> bool:
        return status_na_vitrine(linha.get("status")) and linha.get("exibir_no_site") is not False

    def _inicio_do_sinal(self, org_id: UUID, escopo: str, marca: date) -> Optional[date]:
        """The date the change signal must start at so it cannot pass over a code an earlier run failed on.

        `marca` (the mirror's newest `data_atualizacao`) moves with whatever landed, so on its own it hides an older change that did
        NOT land. The last COMPLETE run that covers `escopo` (`imoveis_sync_execucoes`: a listar run, or a per-code run of that scope
        or `todos`) vouches for everything before it started: begin at the earlier of the two. Runs recorded but none complete =>
        `None` (nothing vouches: the caller walks everything). No run recorded at all => `marca`."""
        def execucoes(*status: str) -> Any:
            return (
                self._client.schema(_SCHEMA).table(_EXECUCOES).select("iniciado_em").eq("org_id", str(org_id)).in_("status", list(status))
            )

        def ultima(q: Any) -> list[dict]:
            return q.order("iniciado_em", desc=True).limit(1).execute().data or []

        completas = [
            *ultima(execucoes("ok").eq("caminho", "listar")),
            *ultima(execucoes("ok").eq("caminho", "detalhes").in_("escopo", sorted({escopo, "todos"}))),
        ]
        if completas:
            inicio = max(datetime.fromisoformat(str(r["iniciado_em"])) for r in completas)
            return min(marca, inicio.astimezone(_FUSO_VISTA).date())
        return None if ultima(execucoes("ok", "incompleto", "falhou", "removidos_excessivos")) else marca

    async def _sinal_de_mudanca(
        self, org_id: UUID, escopo: str, espelho: dict[str, dict], report: SyncReport,
    ) -> Optional[dict[str, str]]:
        """norm(codigo) -> codigo of every imóvel Vista changed (or that we do not know) since `_inicio_do_sinal`, from ONE
        `list_changed_since` read (paged only while the rows are newer than the watermark).

        Unpublished listings are included. `_mudou_na_listagem` decides what a row says; a code we do not hold counts only when it is
        for sale or rent.

        `None` = the signal is unusable and the caller walks everything: nothing to compare against, no complete run yet, listar silent
        (`total == 0` -- never read as "nothing changed"), or the call failed (recorded on `report.sonda_falhas`)."""
        marcas = [str(r["data_atualizacao"])[:10] for r in espelho.values() if r.get("data_atualizacao")]
        if not marcas:
            return None
        marca = self._inicio_do_sinal(org_id, escopo, date.fromisoformat(max(marcas)))
        if marca is None:
            logger.warning("imoveis change signal: no complete run covers %s for org=%s -- full per-code walk", escopo, org_id)
            return None
        report.chamadas["sinal"] = report.chamadas.get("sinal", 0) + 1
        try:
            pagina = await self._adapter.list_changed_since(marca, incluir_nao_publicados=True)
        except Exception as exc:
            report.sonda_falhas.append(f"sinal: {type(exc).__name__}")
            logger.warning("imoveis change signal failed (%s) -- full per-code walk", type(exc).__name__)
            return None
        report.chamadas["sinal"] = max(report.chamadas["sinal"], int(pagina.page or 1))
        if not pagina.total:
            logger.warning("imoveis change signal: listar empty -- full per-code walk")
            return None
        mudados: dict[str, str] = {}
        for imovel in pagina.items:
            norm = imovel.codigo.strip().upper()
            atual = espelho.get(norm)
            if atual is None and not status_na_vitrine(imovel.status):
                continue  # Vista's archive (sold / rented / suspended / pending codes we never held) is not imported
            if _mudou_na_listagem(imovel, atual, norm in self._pausados):
                mudados[norm] = imovel.codigo
        return mudados

    async def sync_detalhes(
        self,
        org_id: UUID,
        *,
        escopo: str = "vitrine",
        descobrir: bool = True,
        descobridores: Optional[list[imoveis_descoberta.Descobridor]] = None,
        forcar: bool = False,
    ) -> SyncReport:
        """Refresh the mirror code by code from `/imoveis/detalhes`.

        `escopo`: `vitrine` (public listings still listed), `resto` (everything else in the mirror: sold, suspended,
        hidden, removed -- so a come-back is noticed) or `todos`. Discovery of NEW codes runs with `vitrine`/`todos`
        when `descobrir` (default seams: `/imoveis/destaques` + the forward probe).

        Writes ONLY Vista columns of `imoveis` (`_assert_so_vista`) and the lifecycle columns of `imovel_registry`;
        never deletes a row. A code Vista no longer has is marked removed in the registry the way the sweep marks it
        (`ativo_no_vista=false`, `delistado_em`, snapshot) -- behind a circuit breaker -- and a transport failure is a
        reported failure, never a removal. A code whose detalhes say nothing new is only touched
        (`sincronizado_em`), unless `forcar`.
        """
        if escopo not in ("vitrine", "resto", "todos"):
            raise ValueError(f"escopo must be vitrine|resto|todos, got {escopo!r}")
        report = SyncReport(caminho="detalhes", escopo=escopo)
        started = datetime.now(timezone.utc)
        report.started_at = synced_at = started.isoformat()
        place_name_variants: dict[str, dict[str, set[str]]] = {k: {} for k in _PLACE_NAME_WIRE_KEYS}
        espelho = self._preparar_run(org_id, report)
        fora = self._removidos_no_registro(org_id)
        # The change signal (1 cheap listar call): only changed / unknown codes are read with detalhes. `None` = no signal
        # (forced, empty mirror, listar silent or failing) => the full per-code walk, exactly as before.
        mudados = None if forcar else await self._sinal_de_mudanca(org_id, escopo, espelho, report)
        alvo: list[str] = []
        for norm, linha in espelho.items():
            vitrine = self._e_vitrine(linha) and norm not in fora
            if not (escopo == "todos" or (escopo == "vitrine") == vitrine):
                continue
            # A vitrine code is re-read on a `todos` run even if unchanged: that is the removal check (a hidden or deleted
            # code is gone from listar, so the signal can never see it). Everything else only when it changed.
            if mudados is None or (vitrine and escopo == "todos") or norm in mudados:
                alvo.append(linha["codigo"])

        buscados: dict[str, Optional[Imovel]] = {c: None for c in alvo}
        if mudados is not None and escopo in ("vitrine", "todos"):
            for codigo in mudados.values():  # new in Vista (unknown to the mirror): found by the signal, no forward probe needed
                if codigo.strip().upper() not in espelho and codigo not in buscados:
                    buscados[codigo] = None
                    report.descobertos.append(codigo)
        if descobrir and escopo in ("vitrine", "todos"):
            conhecidos = set(espelho)
            padrao = [] if mudados is not None else self._descobridores_padrao()
            for descobridor in (descobridores if descobridores is not None else padrao):
                try:
                    achados = await descobridor(self._adapter, conhecidos, report)
                except Exception as exc:
                    report.sonda_falhas.append(f"{getattr(descobridor, '__name__', 'descobridor')}: {type(exc).__name__}")
                    logger.warning("imoveis discovery %s failed for org=%s: %s", getattr(descobridor, "__name__", "?"), org_id, exc)
                    continue
                for codigo, imovel in achados.items():
                    if codigo.strip().upper() not in conhecidos and codigo not in buscados:
                        buscados[codigo] = imovel
                        report.descobertos.append(codigo)

        obtidos: dict[str, Imovel] = {c: i for c, i in buscados.items() if i is not None}
        sumiram: list[str] = []
        ocultos: list[str] = []
        sem = asyncio.Semaphore(min(self._concurrency, DETALHES_CONCURRENCY))

        async def um(codigo: str) -> None:
            async with sem:
                imovel, desfecho = await self.buscar_detalhe(codigo, report)
                if desfecho == DETALHE_OK and imovel is not None:
                    obtidos[codigo] = imovel
                elif desfecho == DETALHE_SUMIU:
                    sumiram.append(codigo)
                elif desfecho == DETALHE_OCULTO:
                    ocultos.append(codigo)

        await asyncio.gather(*(um(c) for c, i in buscados.items() if i is None))
        for codigo in [c for c, im in obtidos.items() if c.strip().upper() not in espelho and not status_na_vitrine(im.status)]:
            del obtidos[codigo]  # discovery found a code we do not hold that is not for sale or rent: not imported
            if codigo in report.descobertos:
                report.descobertos.remove(codigo)
        report.total_reported = len(buscados)
        report.detalhes_fetched = len(obtidos)

        lidos = [self._mesclar_com_espelho(im, espelho.get(codigo.strip().upper())) for codigo, im in obtidos.items()]
        await self._gravar_lidos(org_id, lidos, synced_at, report, espelho, place_name_variants, forcar=forcar)
        self._ocultar(org_id, ocultos, synced_at)
        # An unpublished code is IN Vista: active like any other, only hidden.
        self._reativar_registro(org_id, [*(im.codigo for im in lidos), *ocultos], synced_at, report)
        self._fechar_divergencias(report)

        self._marcar_removidos(org_id, sumiram, synced_at, report, caminhados=len(buscados))
        self._registrar_novas_do_run(org_id, report)

        finished = datetime.now(timezone.utc)
        report.finished_at = finished.isoformat()
        report.duration_seconds = (finished - started).total_seconds()
        _log_place_name_merges(org_id, place_name_variants)
        if report.complete and (report.novos or report.atualizados):
            self._detect_duplicates(org_id)
        log = logger.info if report.status_final == "ok" else logger.warning
        log(
            "imoveis refresh (detalhes/%s) org=%s: %s — new=%d updated=%d unchanged=%d removed=%d failed=%d calls=%s",
            escopo, org_id, report.status_final, report.novos, report.atualizados, report.inalterados, report.removidos,
            len(report.detalhes_failed), report.chamadas,
        )
        return report

    async def buscar_detalhe(self, codigo: str, report: Optional[SyncReport] = None) -> tuple[Optional[Imovel], str]:
        """THE per-code Vista read (`/imoveis/detalhes`), paced by the shared `vista` bucket. Returns `(imovel, desfecho)`,
        `desfecho` one of `DETALHE_OK | DETALHE_SUMIU | DETALHE_OCULTO | DETALHE_FALHOU`. A transport/auth failure is
        `DETALHE_FALHOU` (recorded on `report.detalhes_failed` when given) -- NEVER read as the code being gone. Shared by
        `sync_detalhes` and `refresh_codigo`."""
        if report is not None:
            report.chamadas["detalhes"] = report.chamadas.get("detalhes", 0) + 1
        try:
            return await self._adapter.refresh_imovel(codigo), DETALHE_OK
        except VistaNotFound:
            return None, DETALHE_SUMIU
        except VistaRecordUnpublished as exc:
            # The stub body keeps the persistent `Corretor` relation: remember it (the ad-lead intake still records the brokers).
            self.corretores_ocultos[codigo] = parse_corretores((getattr(exc, "payload", None) or {}).get("Corretor"))
            return None, DETALHE_OCULTO
        except Exception as exc:
            if report is not None:
                report.detalhes_failed.append(codigo)
            logger.warning("imoveis refresh: detalhes failed for %s (%s)", codigo, type(exc).__name__)
            return None, DETALHE_FALHOU

    @staticmethod
    def _mesclar_com_espelho(imovel: Imovel, atual: Optional[dict]) -> Imovel:
        """A detalhes-only read has none of `_CAMPOS_SO_LISTAR`: keep what the mirror already has. Vista not saying whether the imóvel
        is published never SHOWS one: the mirror's answer stands, and a code we do not hold yet starts hidden."""
        if imovel.exibir_no_site is None:
            imovel = imovel.model_copy(update={"exibir_no_site": atual.get("exibir_no_site") if atual else False})
        for campo in _CAMPOS_SO_LISTAR:
            if atual and getattr(imovel, campo) is None and atual.get(campo) is not None:
                imovel = imovel.model_copy(update={campo: atual[campo]})
        return imovel

    def _linhas_espelho(self, org_id: UUID, codigos: list[str]) -> dict[str, dict]:
        """codigo -> the WHOLE mirror row of each of `codigos` we hold."""
        linhas: dict[str, dict] = {}
        for i in range(0, len(codigos), _LOTE):
            for r in self._table().select("*").eq("org_id", str(org_id)).in_("codigo", codigos[i:i + _LOTE]).execute().data or []:
                linhas[r["codigo"]] = r
        return linhas

    @staticmethod
    def _parcial_com_espelho(imovel: Imovel, atual: Optional[dict]) -> Imovel:
        """An imóvel known only from its `listar` row: apply what listar carries, keep every other column the mirror holds.

        `data_atualizacao` stays the mirror's (None for a new imóvel): it dates the DETAILS we hold, so the change signal still sees
        the code as pending and reads it again."""
        if atual is None:
            return imovel.model_copy(update={"data_atualizacao": None, "exibir_no_site": bool(imovel.exibir_no_site)})
        base = {c: atual[c] for c in COLUNAS_VISTA - _ROW_ONLY_COLUMNS if atual.get(c) is not None}
        base |= {c: v for c in _CAMPOS_DO_LISTAR if (v := getattr(imovel, c)) is not None}
        base["vista_raw"] = {**(atual.get("vista_raw") or {}), **{
            k: v for k, v in imovel.vista_raw.items() if v not in (None, "") and k not in ("DataAtualizacao", "Corretor")
        }}
        return Imovel.model_validate({**base, "codigo": imovel.codigo})

    @staticmethod
    def _sem_retidos(imoveis: list[Imovel], report: SyncReport) -> list[Imovel]:
        return [im for im in imoveis if im.codigo not in report.retidos_codigos]

    def gravar_imoveis(
        self, org_id: UUID, imoveis: list[Imovel], synced_at: str, report: SyncReport, *, carimbos: Optional[dict[str, str]] = None,
    ) -> None:
        """Upsert the Vista columns of `imoveis` + the registry identity, in batches (the ONE write path of every refresh). Writes
        Vista columns ONLY (`_assert_so_vista`); the registry insert is `DO NOTHING` on conflict. `carimbos`: codigo -> the
        `sincronizado_em` to keep instead of `synced_at` (a row whose details could not be read is not "read now")."""
        for i in range(0, len(imoveis), _LOTE):
            lote = imoveis[i:i + _LOTE]
            rows = self._aplicar_pausa(org_id, [_imovel_to_row(im, org_id, (carimbos or {}).get(im.codigo, synced_at)) for im in lote], report)
            lote = self._sem_retidos(lote, report)
            if not rows:
                continue
            _assert_so_vista(rows)
            self._div_antes(lote)
            self._table().upsert(rows, on_conflict="org_id,codigo").execute()
            report.upserted += len(rows)
            self._upsert_registry(lote, org_id, synced_at, report)
            self._enriquecer_corretores(org_id, lote, report)

    def _linha_espelho(self, org_id: UUID, codigo: str) -> Optional[dict]:
        """The mirror row of ONE code (the columns the refresh compares), by the normalised code -- never the whole mirror."""
        norm = codigo.strip().upper()
        rows = (
            self._table().select("*").eq("org_id", str(org_id)).eq("codigo_norm", norm).limit(1).execute().data or []
        )
        return rows[0] if rows else None

    async def refresh_codigo(self, org_id: UUID, codigo: str) -> "RefreshCodigo":
        """Refresh ONE code from Vista, ALWAYS (no `data_atualizacao` short-circuit -- the caller wants it compared NOW):
        fetch detalhes -> upsert the Vista columns of `imoveis` + the registry identity -> record the Vista-vs-ours
        divergences through `vista_divergencias` -> report which mirror columns changed. The public per-code seam the
        ad-lead intake uses; `sync_detalhes` shares `buscar_detalhe` / `gravar_imoveis` / `_divergencias` with it.

        Never raises for a Vista outcome: `desfecho` carries it (`DETALHE_FALHOU` => the caller records a retryable failure)."""
        report = SyncReport(caminho="detalhes", escopo=None)
        agora = datetime.now(timezone.utc)
        report.started_at = synced_at = agora.isoformat()
        self._div = vista_divergencias.iniciar(self._client.schema(_SCHEMA), org_id, self._adapter)
        imovel, desfecho = await self.buscar_detalhe(codigo, report)
        saida = RefreshCodigo(codigo=codigo, desfecho=desfecho, report=report, corretores_oculto=self.corretores_ocultos.pop(codigo, []))
        tinha_espelho = self._mirror_tem_linhas(org_id)
        self._novas_run = []
        if imovel is None:
            if desfecho == DETALHE_SUMIU:
                # We may hold it, Vista does not: keep every datum, pause it, open the notice (a code we never had gets none).
                self._marcar_removidos(org_id, [codigo], synced_at, report, caminhados=1)
            elif desfecho == DETALHE_OCULTO:
                self._ocultar(org_id, [codigo], synced_at)
            report.finished_at = datetime.now(timezone.utc).isoformat()
            return saida
        atual = self._linha_espelho(org_id, imovel.codigo)
        if atual is None and tinha_espelho:
            self._novas_run.append(imovel.codigo)
        imovel = self._mesclar_com_espelho(imovel, atual)
        novo_row = _imovel_to_row(imovel, org_id, synced_at)
        saida.imovel = imovel
        saida.existia = atual is not None
        saida.mudancas = {
            c: {"antes": atual.get(c), "depois": novo_row.get(c)}
            for c in sorted(COLUNAS_VISTA - _ROW_ONLY_COLUMNS)  # bookkeeping (`sincronizado_em`) is not a Vista change
            if atual is not None and c in novo_row and _difere(atual.get(c), novo_row.get(c))
        }
        self.gravar_imoveis(org_id, [imovel], synced_at, report)
        if report.retidos_codigos:
            saida.mudancas = {}  # held back (`_aplicar_pausa`): nothing was written
        self._reativar_registro(org_id, [imovel.codigo], synced_at, report)
        await self._divergencias(self._sem_retidos([imovel], report))
        self._fechar_divergencias(report)
        self._avisos_dos_vistos(org_id, [imovel], report)
        self._registrar_novas_do_run(org_id, report)
        report.finished_at = datetime.now(timezone.utc).isoformat()
        return saida

    # ─── Ref-divergence notices: the sync never erases our data, it WARNS (imovel_ref_avisos, migration 333) ────────────
    def _avisos_db(self):
        return self._client.schema(_SCHEMA)

    def _avisos(self, report: SyncReport, o_que: str, fn: Callable[..., Any], *args: Any, **kw: Any) -> Any:
        """Run one notice operation; a failure is LOUD (ERROR + `report.registry_failures`) and never fails the sync -- the catalog
        pull must not die because the notices table is unreadable (e.g. migration 333 not applied yet)."""
        try:
            return fn(self._avisos_db(), *args, **kw)
        except Exception as exc:
            report.registry_failures.append(f"avisos {o_que}: {type(exc).__name__}: {exc}")
            logger.error("imoveis sync: ref notice step %r failed (%s)", o_que, exc, exc_info=True)
            return None

    def _aplicar_pausa(self, org_id: UUID, rows: list[dict], report: SyncReport) -> list[dict]:
        """A code with an open (or confirmed-gone) `ref_sumiu_no_vista` notice stays PAUSED: the upsert must not flip `exibir_no_site`
        back from Vista. Vista's value is not applied; a human restores or confirms (`imovel_ref_avisos.resolver`).

        Returns the rows to write. When the notices are unreadable nobody can tell a paused imóvel from a hidden one, so a row that
        would un-hide an imóvel is HELD BACK whole (`report.retidos_codigos`, run incomplete) and the next run takes it again; every
        other row is written."""
        pausados = self._avisos(report, "pausados", imovel_ref_avisos.codigos_pausados, org_id)
        if pausados is None:
            mostrariam = [r["codigo"] for r in rows if r.get("exibir_no_site") is not False]
            ocultos = {c for c, r in self._linhas_espelho(org_id, mostrariam).items() if r.get("exibir_no_site") is False}
            report.retidos_codigos.extend(sorted(ocultos))
            return [r for r in rows if r["codigo"] not in ocultos]
        for row in rows:
            if str(row.get("codigo") or "").strip().upper() in pausados:
                row["exibir_no_site"] = False
        return rows

    def _ativos_do_registro(self, _db: Any, org_id: UUID) -> set[str]:
        """Canonical codes the registry currently has as active in Vista (paged: PostgREST caps a select at 1000 rows)."""
        rows = self._paginado(self._registry_table, "codigo_canonical", org_id, "codigo_canonical", filtro=lambda q: q.eq("ativo_no_vista", True))
        return {str(r["codigo_canonical"]) for r in rows}

    def _enriquecer_corretores(self, org_id: UUID, imoveis: list[Imovel], report: SyncReport) -> None:
        """The `Corretor` relation of every property read fills the EMPTY fields of the matching `lead_corretores` (never overwrites).
        Best effort: a failure is recorded and logged, never fails the catalog pull."""
        entradas = [c for i in imoveis for c in i.corretores]
        if entradas:
            self._avisos(report, "corretores", corretores_enriquecimento.enriquecer, org_id, entradas)

    def _avisos_dos_vistos(self, org_id: UUID, imoveis: list[Imovel], report: SyncReport) -> None:
        """Codes Vista answered for that carry a "sumiu do Vista" notice. PUBLISHED again => a NOTE, a human decides (never restored
        here). In Vista but not on the public site => the notice was wrong (unpublished is not gone): it is closed."""
        if not imoveis:
            return
        fora_do_site = [im.codigo for im in imoveis if im.exibir_no_site is False or (im.status and not status_na_vitrine(im.status))]
        no_site = [im.codigo for im in imoveis if im.codigo not in set(fora_do_site)]
        if no_site:
            self._avisos(report, "reaparecimentos", imovel_ref_avisos.anotar_reaparecimentos, org_id, no_site)
        if fora_do_site:
            self._avisos(report, "nao_publicados", imovel_ref_avisos.encerrar_nao_publicados, org_id, fora_do_site)

    def _registrar_novas_do_run(self, org_id: UUID, report: SyncReport) -> None:
        """New refs: ONE batch notice per run."""
        if self._novas_run:
            novas = self._avisos(report, "novas", imovel_ref_avisos.registrar_novas, org_id, self._novas_run)
            report.novos_vista_codigos.extend(novas or [])
        self._novas_run = []

    def _div_antes(self, imoveis: list[Imovel]) -> None:
        """Read the mirror rows as they are BEFORE the upsert (so the history can say what the upsert changed). No-op when off."""
        if self._div is not None and imoveis:
            vista_divergencias.capturar_antes(self._div, imoveis)

    async def _divergencias(self, imoveis: list[Imovel]) -> None:
        """THE call site of the Vista sync's history / overlay / owner-confirmation handling (no-op when the org's switch is off)."""
        if self._div is None or not imoveis:
            return
        link = None
        try:
            from app.services import julia_conhecimento_service

            link = julia_conhecimento_service.link_imovel_fn(self._client.schema(_SCHEMA), self._div.org_id)
        except Exception as exc:  # a link is a convenience; the divergence is not
            logger.warning("vista divergences: site link unavailable (%s)", type(exc).__name__)
        await vista_divergencias.verificar(self._div, imoveis, link_site=link)

    def _fechar_divergencias(self, report: SyncReport) -> None:
        if self._div is not None:
            report.divergencias_linhas = list(self._div.novas)
            report.divergencias_erros = list(self._div.erros)
            report.divergencias_comparadas = self._div.comparadas
            report.vista_imoveis_atualizados = len(self._div.imoveis_atualizados)
            report.vista_campos_atualizados = self._div.campos_atualizados
            report.vista_enviados = self._div.enviados

    def _descobridores_padrao(self) -> list[imoveis_descoberta.Descobridor]:
        return [imoveis_descoberta.por_destaques, imoveis_descoberta.criar_sonda(self._sonda_max_falhas)]

    def _reativar_registro(self, org_id: UUID, codigos: list[str], synced_at: str, report: SyncReport) -> None:
        """Seen at Vista this run => active again (the sweep's step 1, per code). Lifecycle columns ONLY."""
        canon = sorted({c.strip().upper() for c in codigos if c and c.strip()})
        for i in range(0, len(canon), _LOTE):
            try:
                (
                    self._registry_table()
                    .update({"ativo_no_vista": True, "ultimo_visto_no_vista_em": synced_at, "delistado_em": None})
                    .eq("org_id", str(org_id)).in_("codigo_canonical", canon[i:i + _LOTE]).execute()
                )
            except Exception as exc:
                report.registry_failures.append(f"reativar: {type(exc).__name__}: {exc}")
                logger.warning("imoveis refresh: registry reactivation failed for org=%s: %s", org_id, exc)

    def _marcar_removidos(
        self, org_id: UUID, sumiram: list[str], synced_at: str, report: SyncReport, *, caminhados: int,
    ) -> None:
        """Mark what Vista no longer HAS (an unpublished code is `_ocultar`, not this), the way the sweep does (registry: inactive + `delistado_em` + snapshot).
        Never deletes. Refused (status `removidos_excessivos`) past the circuit breaker."""
        todos = sorted(set(sumiram))
        if not todos:
            return
        limite = max(REMOVIDOS_MIN_ABS, caminhados * REMOVIDOS_MAX_PCT / 100.0)
        if len(todos) > limite:
            report.status = "removidos_excessivos"
            logger.error(
                "imoveis refresh: %d of %d codes look removed for org=%s (> %.0f%%/%d) -- refusing to mark them; this is "
                "a Vista fault until proven otherwise", len(todos), caminhados, org_id, REMOVIDOS_MAX_PCT, REMOVIDOS_MIN_ABS,
            )
            return
        em_espelho_sumiram: list[str] = []
        for codigo in todos:
            canon = codigo.strip().upper()
            linhas_espelho = (
                self._table().select("titulo, categoria, status, bairro, cidade, uf, valor_venda, valor_locacao, dormitorios, area_total, foto_destaque, exclusivo")
                .eq("org_id", str(org_id)).eq("codigo", codigo).limit(1).execute().data or []
            )
            linha = dict(linhas_espelho[0]) if linhas_espelho else {}
            exclusivo = bool(linha.pop("exclusivo", False))
            if linhas_espelho:
                em_espelho_sumiram.append(canon)
            snap = {f"snap_{k}": v for k, v in linha.items()}
            try:
                marcados = (
                    self._registry_table()
                    .update({"ativo_no_vista": False, "delistado_em": synced_at, "snap_em": synced_at, **snap})
                    .eq("org_id", str(org_id)).eq("codigo_canonical", canon).eq("ativo_no_vista", True).execute()
                ).data or []
            except Exception as exc:
                report.registry_failures.append(f"remover {codigo}: {type(exc).__name__}: {exc}")
                continue
            if not marcados:
                # Already marked by an earlier run (or never in the registry): not a removal of THIS run. Counting it
                # made the 2026-11-09 report say 298 when 45 had actually left Vista that day.
                continue
            report.removidos += 1
            report.removidos_codigos.append(codigo)
            if exclusivo:
                report.removidos_exclusivos.append(codigo)
        if em_espelho_sumiram:
            # We have it, Vista does not: KEEP every datum, PAUSE it, open the notice (never a delete, never silent).
            abertos = self._avisos(report, "sumiram", imovel_ref_avisos.registrar_sumiram, org_id, em_espelho_sumiram, origem="detalhes")
            report.pausados_codigos.extend(abertos or [])

    def _detect_duplicates(self, org_id: UUID) -> None:
        """Possível-duplicado detection (manual imóveis vs the fresh catalog) —
        a SEPARATE step after a COMPLETE sync (an incomplete run has a partial
        catalog to compare against). Its failure is logged loudly by
        `detectar_sem_falhar` and NEVER fails the sync."""
        from app.modules.imovel_hub import duplicatas_service

        duplicatas_service.detectar_sem_falhar(
            self._client.schema(_SCHEMA), org_id,
            detector=self._duplicate_detector, origem="vista sync",
        )

    async def _fetch_page(self, page_no: int, page_size: int, report: SyncReport, filtro: dict[str, Any]):
        report.chamadas["listar"] = report.chamadas.get("listar", 0) + 1
        try:
            page = await self._adapter.list_imoveis(
                page=page_no, page_size=page_size, with_detalhes=False, incluir_nao_publicados=True, filter_=filtro,
            )
        except Exception as exc:
            if "Codigo" in filtro and isinstance(exc, VistaNotFound):
                return None  # Vista's "no match": none of these codes exists any more (each active one is confirmed on its own)
            if page_no == 1 and isinstance(exc, VistaNotFound):
                report.listar_vazio_pagina = True
            # Recorded, never swallowed — `report.complete` goes False and
            # the caller sees which pages are missing.
            report.page_failures.append(f"page {page_no}: {type(exc).__name__}: {exc}")
            logger.warning("imoveis sync: page %d failed: %s", page_no, exc)
            return None
        report.pages_fetched += 1
        return page

    async def _process_page(
        self,
        imoveis: list[Imovel],
        org_id: UUID,
        synced_at: str,
        with_detalhes: bool,
        report: SyncReport,
        place_name_variants: dict[str, dict[str, set[str]]],
        espelho: dict[str, dict],
        vistos: set[str],
    ) -> None:
        """Bring one page of `listar` rows into the mirror: unchanged rows are stamped, the others are read with `detalhes` and stored.

        A row whose details could not be read is stored from its listing over what we already hold (`_parcial_com_espelho`)."""
        mudaram: list[Imovel] = []
        iguais: list[Imovel] = []
        for im in imoveis:
            norm = im.codigo.strip().upper()
            linha = espelho.get(norm)
            if linha is None and not status_na_vitrine(im.status):
                continue  # Vista's archive is not imported
            vistos.add(norm)
            (mudaram if _mudou_na_listagem(im, linha, norm in self._pausados) else iguais).append(im)

        if iguais:
            self._carimbar(org_id, [espelho[im.codigo.strip().upper()]["codigo"] for im in iguais], synced_at, report)
            if self._div is not None:  # our side may have changed although Vista's did not: compare the row we hold
                linhas = self._linhas_espelho(org_id, [espelho[im.codigo.strip().upper()]["codigo"] for im in iguais])
                await self._divergencias([
                    Imovel.model_validate({c: v for c, v in r.items() if c in COLUNAS_VISTA - _ROW_ONLY_COLUMNS and v is not None})
                    for r in linhas.values()
                ])
            self._avisos_dos_vistos(org_id, iguais, report)

        inteiros, parciais, nao_lidos = await self._ler_detalhes(mudaram, report) if with_detalhes else ([], mudaram, set())
        inteiros = [self._mesclar_com_espelho(im, espelho.get(im.codigo.strip().upper())) for im in inteiros]
        await self._gravar_lidos(org_id, inteiros, synced_at, report, espelho, place_name_variants)
        if parciais:
            linhas = self._linhas_espelho(org_id, [espelho[n]["codigo"] for im in parciais if (n := im.codigo.strip().upper()) in espelho])
            por_norm = {c.strip().upper(): r for c, r in linhas.items()}
            # A failed read keeps the OLD stamp: with a new one, an edit made on the day the mirror already has would look applied.
            carimbos = {
                im.codigo: str(por_norm[n]["sincronizado_em"]) for im in parciais
                if im.codigo in nao_lidos and (n := im.codigo.strip().upper()) in por_norm and por_norm[n].get("sincronizado_em")
            }
            parciais = [self._parcial_com_espelho(im, por_norm.get(im.codigo.strip().upper())) for im in parciais]
            for im in parciais:
                _record_place_name_variants(im, place_name_variants)
            novas = [im.codigo for im in parciais if im.codigo.strip().upper() not in espelho]
            report.novos += len(novas)
            self.gravar_imoveis(org_id, parciais, synced_at, report, carimbos=carimbos)
            if espelho:
                self._novas_run.extend(novas)
            await self._divergencias(self._sem_retidos(parciais, report))
            self._avisos_dos_vistos(org_id, parciais, report)

    async def _ler_detalhes(self, listados: list[Imovel], report: SyncReport) -> tuple[list[Imovel], list[Imovel], set[str]]:
        """`detalhes` of each listed imóvel, over its listing row: `(read whole, listing only, codes whose read FAILED)`.

        A failure downgrades ONE imóvel to its listing row and is recorded in `report.detalhes_failed` — it never drops the imóvel
        and never aborts the page. Vista refusing the details of a code it lists (404 / unpublished stub) is not a failure: there
        are none to read."""
        sem = asyncio.Semaphore(self._concurrency)

        async def um(im: Imovel) -> tuple[Imovel, Optional[Imovel], str]:
            async with sem:
                return (im, *await self.buscar_detalhe(im.codigo, report))

        inteiros: list[Imovel] = []
        parciais: list[Imovel] = []
        falharam: set[str] = set()
        for im, lido, desfecho in await asyncio.gather(*(um(im) for im in listados)):
            if lido is not None:
                report.detalhes_fetched += 1
                do_listar = {c: getattr(im, c) for c in (*_CAMPOS_SO_LISTAR, "exibir_no_site") if getattr(lido, c) is None}
                inteiros.append(lido.model_copy(update={**do_listar, "vista_raw": {**im.vista_raw, **lido.vista_raw}}))
                continue
            parciais.append(im.model_copy(update={"exibir_no_site": False}) if desfecho == DETALHE_OCULTO else im)
            if desfecho == DETALHE_FALHOU:
                falharam.add(im.codigo)
            else:
                logger.warning("imoveis sync: Vista gave no detalhes for %s -- keeping the ones we already hold", im.codigo)
        return inteiros, parciais, falharam

    def _registry_table(self):
        return self._client.schema(_SCHEMA).table(_REGISTRY_TABLE)

    def _upsert_registry(
        self, imoveis: list[Imovel], org_id: UUID, synced_at: str, report: SyncReport
    ) -> None:
        rows = [
            {
                "org_id": str(org_id),
                "codigo_canonical": i.codigo.strip().upper(),
                "codigo_display": i.codigo,
                "ultimo_visto_no_vista_em": synced_at,
                "ativo_no_vista": True,
                "origem_descoberta": "vista_sync",
            }
            for i in imoveis
            if i.codigo and i.codigo.strip()
        ]
        if not rows:
            return
        try:
            (
                self._registry_table()
                .upsert(
                    rows,
                    on_conflict="org_id,codigo_canonical",
                    ignore_duplicates=True,
                )
                .execute()
            )
        except Exception as exc:
            # Recorded, not swallowed, and NOT fatal: the catalog upsert above
            # already succeeded, and a registry that lags by one page is
            # repaired by the next run. Losing the whole sync over it would be
            # the worse trade.
            report.registry_failures.append(f"{type(exc).__name__}: {exc}")
            logger.warning(
                "imoveis sync: registry upsert failed for org=%s: %s", org_id, exc,
            )

    def _sweep_registry(self, org_id: UUID, synced_at: str, report: SyncReport) -> None:
        """Mark what this run saw as active; delist + snapshot what it did not.

        Delegates to `social_wiring.sweep_imovel_registry` (migration 063)
        rather than reproducing the logic here: the snapshot copy is a
        correlated UPDATE across two tables, which is one statement in SQL
        and a read-modify-write race in Python.
        """
        try:
            resp = self._client.rpc(
                "sweep_imovel_registry",
                {"p_org_id": str(org_id), "p_run_at": synced_at},
            ).execute()
        except Exception as exc:
            report.registry_failures.append(f"sweep: {type(exc).__name__}: {exc}")
            logger.error(
                "imoveis sync: registry sweep FAILED for org=%s: %s — imóveis "
                "that left the catalog keep a stale ativo_no_vista until the "
                "next successful run.", org_id, exc, exc_info=True,
            )
            return

        data = resp.data if isinstance(resp.data, list) else [resp.data or {}]
        first = data[0] if data else {}
        report.registry_ativos = int(first.get("marcados_ativos") or 0)
        report.registry_delistados = int(first.get("marcados_delistados") or 0)
        log = logger.warning if report.registry_delistados else logger.info
        log(
            "imoveis registry sweep org=%s: %d ativo(s), %d delistado(s)",
            org_id, report.registry_ativos, report.registry_delistados,
        )


def build_imoveis_service(client: Any) -> ImoveisService:
    return ImoveisService(client)


def build_sync_service(client: Any, adapter: Any, **kwargs: Any) -> ImovelSyncService:
    return ImovelSyncService(client, adapter, **kwargs)


async def garantir_no_catalogo(
    client: Any, org_id: UUID, codigo: str, *, adapter_factory: Optional[Callable[[Any], Any]] = None,
    sync_factory: Optional[Callable[..., Any]] = None,
) -> str:
    """A code missing from our catalog (`imoveis`, fed by the scheduled sync) is fetched ON
    DEMAND from `/imoveis/detalhes` -- which sees unpublished/pending listings too (`showInternal`+`showSuspended`, vista.md
    § 4.1; ONE11120, 2026-12-16) -- through THE per-code refresh (`ImovelSyncService.refresh_codigo`: same upsert of `imoveis`
    + `imovel_registry`, no second writer). Returns the outcome: `DETALHE_OK` (already there or now there), `DETALHE_SUMIU`
    (Vista does not have it, even with the flags), `DETALHE_OCULTO`, `DETALHE_FALHOU`. A Vista not configured raises
    `VistaConfigError` (the caller decides)."""
    if build_imoveis_service(client).get(org_id, codigo) is not None:
        return DETALHE_OK
    from app.services import vista_credenciais

    vista = (adapter_factory or vista_credenciais.adapter_da_org)(org_id)
    refresh = await (sync_factory or build_sync_service)(client, vista).refresh_codigo(org_id, codigo)
    logger.info("imoveis: on-demand catalog refresh org=%s codigo=%s -> %s", org_id, codigo, refresh.desfecho)
    return refresh.desfecho
