"""Pydantic schemas for the Leads module — mirrors
``leads-module-PROJECT.md`` §5.3 field-for-field. The TypeScript types the
frontend engineer builds against are copied verbatim from that section;
these models are the backend side of the SAME contract. Do not rename /
retype a field here without updating that doc first (frontend is building
against it in parallel).
"""
from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal, Optional
from uuid import UUID

from noctusai_lib.api import StrictHttpModel
from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic_core import PydanticCustomError


def _blank_to_none(value: Any) -> Any:
    """``field_validator(mode="before")`` shared by every optional-date
    field on this module's write models. The FE form posts an empty
    string (``""``) for a cleared/never-filled date input — Pydantic v2
    has no built-in "" -> None coercion for ``date`` fields, so a
    perfectly reasonable "no follow-up date yet" body 422s instead of
    validating. Non-string/non-blank values pass through untouched (the
    normal ``date`` validator still runs on them)."""
    if isinstance(value, str) and not value.strip():
        return None
    return value


# ─── shared nested refs (joined) ───────────────────────────────────────

class SourceRef(BaseModel):
    id: UUID
    slug: str
    label: str
    cor: Optional[str] = None


class CorretorRef(BaseModel):
    id: UUID
    nome: str
    cor: Optional[str] = None


class AtendenteRef(BaseModel):
    id: UUID
    nome: str
    cor: Optional[str] = None


#: Venda ou locação; frio, morno ou quente. Closed vocabularies (CHECK-constrained in migration 420).
Transacao = Literal["venda", "locacao"]
Temperatura = Literal["frio", "morno", "quente"]
PlanoAnuncio = Literal["simples", "destaque", "super_destaque", "triplo_destaque"]


# ─── Lead ───────────────────────────────────────────────────────────────

class LeadOut(BaseModel):
    id: UUID
    org_id: UUID
    data_entrada: date
    ano: int
    mes: int
    codigo_raw: Optional[str] = None
    codigo_imovel: Optional[str] = None
    empreendimento: Optional[str] = None
    regiao: Optional[str] = None
    origem_id: Optional[UUID] = None
    origem_raw: Optional[str] = None
    origem: Optional[SourceRef] = None
    tipo_lead: str = "desconhecido"
    cliente_nome: Optional[str] = None
    #: The person this lead belongs to (`cliente_touches`) — set on the LIST
    #: only, so the lead row can link to `/clientes/:id`; `null` while the
    #: person layer has not claimed the lead yet.
    cliente_id: Optional[UUID] = None
    contato: Optional[str] = None
    contato_tipo: Optional[str] = None
    corretor_id: Optional[UUID] = None
    corretor_raw: Optional[str] = None
    corretor: Optional[CorretorRef] = None
    #: Who made the first contact (the "/LAIS" half of the old spreadsheet origem). A dimension like the corretor.
    atendente_id: Optional[UUID] = None
    atendente_raw: Optional[str] = None
    atendente: Optional[AtendenteRef] = None
    transacao: Optional[Transacao] = None
    temperatura: Optional[Temperatura] = None
    anuncio_tier: Optional[str] = None
    status: Optional[str] = None
    observacoes: Optional[str] = None
    follow_up_data: Optional[date] = None
    follow_up_nota: Optional[str] = None
    needs_review: bool = False
    source_sheet: Optional[str] = None
    source_row: Optional[int] = None
    #: Listing codes Julia offered this lead, in order (migration 313; mirrored from agents every turn). The public link of
    #: each code is `GET /api/julia/contatos/{connection_id}/{chat_id}` -> `imoveis_oferecidos[{codigo, link}]`.
    imoveis_oferecidos: list[str] = Field(default_factory=list)
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


#: Contract `atendimento-partes-imoveis` §3.6 — exact copy.
MSG_IMOVEL_OBRIGATORIO = "Informe o imóvel do lead."


class LeadCreate(StrictHttpModel):
    """POST /api/leads body — manual entry. Server assigns id/org_id/
    created_at/needs_review defaults; source_sheet/source_row/
    import_batch_id are importer-only (not settable via this endpoint —
    a manually-created lead always has source_sheet=NULL, matching the
    fact-table's idempotency-key exemption, §4).

    🔴 `codigo_imovel` is REQUIRED here and ONLY here (owner decision D2,
    2026-10-01): a hand-typed lead must name the imóvel it is about. The
    importers and the portal/Meta ingest paths use services, not this body, so
    an inbound lead with no resolvable código is still accepted (and surfaces
    as `imovel_pendente`) — never dropped."""

    data_entrada: date
    codigo_raw: Optional[str] = None
    #: `Optional` + `validate_default` rather than a bare `str`: a MISSING
    #: field, an explicit `null` and a blank string must all answer with the
    #: SAME contract copy, and pydantic's stock `missing` error would render
    #: "Campo obrigatório" instead.
    codigo_imovel: Optional[str] = Field(default=None, validate_default=True)
    empreendimento: Optional[str] = None
    regiao: Optional[str] = None
    origem_id: Optional[UUID] = None
    tipo_lead: str = "desconhecido"
    cliente_nome: Optional[str] = None
    contato: Optional[str] = None
    contato_tipo: Optional[str] = None
    corretor_id: Optional[UUID] = None
    atendente_id: Optional[UUID] = None
    transacao: Optional[Transacao] = None
    temperatura: Optional[Temperatura] = None
    anuncio_tier: Optional[PlanoAnuncio] = None
    status: Optional[str] = None
    observacoes: Optional[str] = None
    follow_up_data: Optional[date] = None
    follow_up_nota: Optional[str] = None

    _blank_follow_up_data = field_validator("follow_up_data", mode="before")(_blank_to_none)

    @field_validator("codigo_imovel", mode="before")
    @classmethod
    def _codigo_imovel_obrigatorio(cls, value: Any) -> str:
        texto = value.strip() if isinstance(value, str) else ""
        if not texto:
            raise PydanticCustomError("imovel_obrigatorio", MSG_IMOVEL_OBRIGATORIO)
        return texto


class LeadUpdate(StrictHttpModel):
    """PATCH /api/leads/{id} body — all fields optional (partial update)."""

    data_entrada: Optional[date] = None
    codigo_raw: Optional[str] = None
    codigo_imovel: Optional[str] = None
    empreendimento: Optional[str] = None
    regiao: Optional[str] = None
    origem_id: Optional[UUID] = None
    tipo_lead: Optional[str] = None
    cliente_nome: Optional[str] = None
    contato: Optional[str] = None
    contato_tipo: Optional[str] = None
    corretor_id: Optional[UUID] = None
    atendente_id: Optional[UUID] = None
    transacao: Optional[Transacao] = None
    temperatura: Optional[Temperatura] = None
    anuncio_tier: Optional[PlanoAnuncio] = None
    status: Optional[str] = None
    observacoes: Optional[str] = None
    follow_up_data: Optional[date] = None
    follow_up_nota: Optional[str] = None
    needs_review: Optional[bool] = None

    _blank_data_entrada = field_validator("data_entrada", mode="before")(_blank_to_none)
    _blank_follow_up_data = field_validator("follow_up_data", mode="before")(_blank_to_none)


# ─── analytics: summary ─────────────────────────────────────────────────

class PeriodoOut(BaseModel):
    de: Optional[str] = None
    ate: Optional[str] = None


class ComparativoOut(BaseModel):
    total_anterior: int
    variacao_pct: Optional[float] = None


class TopOrigemOut(BaseModel):
    id: UUID
    label: str
    total: int
    share_pct: float


class TopCorretorOut(BaseModel):
    id: UUID
    nome: str
    total: int


class LeadsSummaryOut(BaseModel):
    total: int
    novos: int
    retornos: int
    origens_ativas: int
    corretores_ativos: int
    empreendimentos: int
    needs_review: int
    periodo: PeriodoOut
    comparativo: Optional[ComparativoOut] = None
    media_diaria: float
    top_origem: Optional[TopOrigemOut] = None
    top_corretor: Optional[TopCorretorOut] = None


# ─── analytics: timeseries ──────────────────────────────────────────────

class TimeseriesPointOut(BaseModel):
    bucket: str
    label: str
    total: int
    series: Optional[dict[str, int]] = None


class SeriesMetaOut(BaseModel):
    key: str
    label: str
    cor: Optional[str] = None


class TimeseriesOut(BaseModel):
    grain: str
    split: Optional[str] = None
    series_meta: list[SeriesMetaOut] = Field(default_factory=list)
    points: list[TimeseriesPointOut] = Field(default_factory=list)


# ─── analytics: by-dimension ─────────────────────────────────────────────

class DimensionBucketOut(BaseModel):
    key: str
    label: str
    cor: Optional[str] = None
    total: int
    share_pct: float
    novos: int
    retornos: int
    variacao_pct: Optional[float] = None


class ByDimensionOut(BaseModel):
    dim: str
    total: int
    buckets: list[DimensionBucketOut] = Field(default_factory=list)


# ─── analytics: heatmap ──────────────────────────────────────────────────

class HeatmapOut(BaseModel):
    anos: list[int]
    cells: dict[str, list[Optional[int]]]
    max: int


# ─── facets ───────────────────────────────────────────────────────────────

class FacetItem(BaseModel):
    value: str
    count: int


class FacetsOut(BaseModel):
    empreendimentos: list[FacetItem] = Field(default_factory=list)
    regioes: list[FacetItem] = Field(default_factory=list)
    anos: list[int] = Field(default_factory=list)


# ─── sources ──────────────────────────────────────────────────────────────

class LeadSourceOut(BaseModel):
    id: UUID
    org_id: UUID
    slug: str
    label: str
    categoria: str
    cor: Optional[str] = None
    ativo: bool
    ordem: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class LeadSourceCreate(StrictHttpModel):
    # ``slug`` is optional — the UI never sends it; the server derives
    # one from ``label`` (see ``dimensions_service.create_source``) when
    # omitted/blank. An explicit non-empty slug from a caller that DOES
    # know what it's doing (scripts, future admin UI) is still honored
    # verbatim.
    slug: Optional[str] = None
    label: str
    categoria: str = "outro"
    cor: Optional[str] = None
    ativo: bool = True
    ordem: int = 0


class LeadSourceUpdate(StrictHttpModel):
    label: Optional[str] = None
    categoria: Optional[str] = None
    cor: Optional[str] = None
    ativo: Optional[bool] = None
    ordem: Optional[int] = None
    # Accepted (not rejected as an unknown/forbidden field — the FE reads
    # `slug` on the source object it PATCHes and round-trips it back even
    # when the user didn't touch it) but only APPLIED when truthy — see
    # ``dimensions_service.update_source``'s docstring for why an explicit
    # `null`/empty slug is silently ignored rather than treated as
    # "clear it" (`slug` is `NOT NULL UNIQUE(org_id, slug)`, migration
    # 025 — there is no valid cleared state for it).
    slug: Optional[str] = None


class LeadSourceAliasOut(BaseModel):
    id: UUID
    org_id: UUID
    alias: str
    alias_norm: str
    source_id: UUID
    origem: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class LeadSourceAliasCreate(StrictHttpModel):
    alias: str
    source_id: UUID


class UnmappedOrigemOut(BaseModel):
    alias: str
    count: int


# ─── corretores ───────────────────────────────────────────────────────────

class LeadCorretorOut(BaseModel):
    id: UUID
    org_id: UUID
    nome: str
    nome_norm: str
    cor: Optional[str] = None
    ativo: bool
    created_at: datetime
    updated_at: Optional[datetime] = None
    lead_count: int = 0

    model_config = ConfigDict(from_attributes=True)


class LeadCorretorCreate(StrictHttpModel):
    nome: str
    cor: Optional[str] = None
    ativo: bool = True


class LeadCorretorUpdate(StrictHttpModel):
    nome: Optional[str] = None
    cor: Optional[str] = None
    ativo: Optional[bool] = None


class LeadCorretorAliasOut(BaseModel):
    id: UUID
    org_id: UUID
    alias: str
    alias_norm: str
    corretor_id: UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class LeadCorretorAliasCreate(StrictHttpModel):
    alias: str
    corretor_id: UUID


class LeadAtendenteOut(BaseModel):
    id: UUID
    org_id: UUID
    nome: str
    nome_norm: str
    cor: Optional[str] = None
    ativo: bool
    created_at: datetime
    updated_at: Optional[datetime] = None
    lead_count: int = 0

    model_config = ConfigDict(from_attributes=True)


class LeadAtendenteCreate(StrictHttpModel):
    nome: str
    cor: Optional[str] = None
    ativo: bool = True


class LeadAtendenteUpdate(StrictHttpModel):
    nome: Optional[str] = None
    cor: Optional[str] = None
    ativo: Optional[bool] = None


class LeadAtendenteAliasOut(BaseModel):
    id: UUID
    org_id: UUID
    alias: str
    alias_norm: str
    atendente_id: UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class LeadAtendenteAliasCreate(StrictHttpModel):
    alias: str
    atendente_id: UUID


# ─── import ────────────────────────────────────────────────────────────────

class ImportBatchOut(BaseModel):
    id: UUID
    filename: str
    sheets: int
    rows_read: int
    rows_inserted: int
    rows_updated: int
    rows_skipped: int
    # Of `rows_skipped`, how many were skipped specifically because the
    # existing lead had already been manually edited via `PATCH
    # /api/leads/{id}` (`leads.edited_at IS NOT NULL`) — re-importing the
    # same/updated workbook NEVER overwrites a human correction. See
    # `import_service.commit`'s module docstring.
    rows_skipped_edited: int = 0
    rows_flagged: int
    status: str
    erro: Optional[str] = None
    # Non-fatal, reviewable issues from this run — unparseable-date skips
    # (`f"{sheet}:{row} — data ilegível: {value!r}"`) plus anything else
    # `xlsx_reader.parse_sheet` surfaces. Empty on a clean run.
    warnings: list[str] = Field(default_factory=list)
    started_at: datetime
    finished_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class ImportPreviewOut(BaseModel):
    filename: str
    sheets: list[str] = Field(default_factory=list)
    rows_read: int
    rows_new: int
    rows_existing: int
    rows_skipped: int
    unmapped_origens: list[UnmappedOrigemOut] = Field(default_factory=list)
    unmapped_corretores: list[UnmappedOrigemOut] = Field(default_factory=list)
    sample: list[LeadOut] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


__all__ = [
    "SourceRef",
    "CorretorRef",
    "LeadOut",
    "LeadCreate",
    "LeadUpdate",
    "PeriodoOut",
    "ComparativoOut",
    "TopOrigemOut",
    "TopCorretorOut",
    "LeadsSummaryOut",
    "TimeseriesPointOut",
    "SeriesMetaOut",
    "TimeseriesOut",
    "DimensionBucketOut",
    "ByDimensionOut",
    "HeatmapOut",
    "FacetItem",
    "FacetsOut",
    "LeadSourceOut",
    "LeadSourceCreate",
    "LeadSourceUpdate",
    "LeadSourceAliasOut",
    "LeadSourceAliasCreate",
    "UnmappedOrigemOut",
    "LeadCorretorOut",
    "LeadCorretorCreate",
    "LeadCorretorUpdate",
    "LeadCorretorAliasOut",
    "LeadCorretorAliasCreate",
    "ImportBatchOut",
    "ImportPreviewOut",
]
