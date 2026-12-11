"""Import orchestration — ``POST /api/leads/import/preview`` (parses, never writes) and ``POST /api/leads/import/commit``
(parses + upserts + writes a ``lead_import_batches`` audit row).

One plan, two doors: ``preview`` and ``commit`` both build the SAME per-tab plan (``_plan_sheet``) — the dry-run is the commit
minus the writes, so what the preview reports is what the commit does.

What a spreadsheet row can become (per tab, counted separately in the report):
  * ``insert`` — a new lead.
  * ``update`` — the row was imported before (``(org, source_sheet, source_row)``): refreshed, unless a human edited it since
    (``edited_at`` -> preserved, counted ``skipped_edited``).
  * ``merge``  — the row IS a lead the automatic flows already created (Meta lead ads / portals): same normalized phone and a
    date within one day. The automatic row keeps its ``external_source``/``external_lead_id`` and gets only its EMPTY fields filled
    from the sheet (and the sheet position, so a re-import finds it). One automatic row absorbs one sheet row.
  * ``review`` — flagged ``needs_review`` (unmapped origem, or a contact we could not normalize). A subset of insert/update/merge.
  * rows with an unreadable date cannot become a lead (``data_entrada`` is NOT NULL): skipped, counted, and each one is named in
    ``warnings`` with its tab and row so a person can fix the cell.

Year-agnostic: ``anos`` (``None`` = all) keeps only rows whose date falls in those years; the owner's current run is 2025 + 2026,
a 2024-style tab simply contributes nothing (counted ``fora_do_periodo``). Nothing here knows a particular year.

The summary tabs (FECHAMENTO / RELATORIO DE VENDAS / RESUMO LEADS) are read as reference figures only (``referencia``).
"""
from __future__ import annotations

import io
import logging
import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Any, Iterable, Optional
from uuid import UUID

import openpyxl

logger = logging.getLogger(__name__)

from app.modules.leads.importer import referencia, xlsx_reader
from app.modules.leads.importer.resolvers import resolve_atendente, resolve_corretor, resolve_origem
from app.modules.leads.services import atendentes_service, dimensions_service, lead_notice, leads_service
from app.modules.leads.services.query import backfill_generated_columns, chunked, iter_leads_rows

_SCHEMA = "social_wiring"
_INSERT_CHUNK_SIZE = 500
#: Same normalized phone and a date within this many days = the same person's same enquiry.
_MERGE_WINDOW_DAYS = 1
#: The columns of an automatic lead a sheet row may FILL (only when the automatic row has them empty).
_FILL_COLUMNS = (
    "cliente_nome", "codigo_raw", "codigo_imovel", "empreendimento", "regiao", "corretor_id", "corretor_raw", "atendente_id",
    "atendente_raw", "transacao", "temperatura", "anuncio_tier", "observacoes", "follow_up_data", "follow_up_nota",
)
_MERGE_LOOKUP_COLUMNS = "id, data_entrada, contato_norm, source_sheet, external_source, tipo_lead, origem_id, " + ", ".join(_FILL_COLUMNS)


def _table(client: Any, name: str):
    # `client` is already `social_wiring`-scoped — see `app/modules/leads/deps.py::get_leads_client`'s docstring.
    return client.table(name)


def _load_workbook(file_bytes: bytes):
    return openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=True, read_only=True)


def _iter_lead_sheets(workbook: Any):
    for name in workbook.sheetnames:
        if name in xlsx_reader.SKIP_SHEETS or referencia.reference_kind(name):
            continue
        yield name, workbook[name]


def _iter_reference_sheets(workbook: Any):
    for name in workbook.sheetnames:
        if referencia.reference_kind(name):
            yield name, workbook[name]


def _jsonify(value: Any) -> Any:
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    return value


def _build_payload(
    parsed: "xlsx_reader.ParsedRow",
    sheet_name: str,
    source_map: dict[str, tuple[str, bool]],
    corretor_map: dict[str, str],
    atendente_map: Optional[dict[str, str]] = None,
) -> dict:
    origem_id, needs_review = resolve_origem(parsed.origem_raw, source_map)
    corretor_id = resolve_corretor(parsed.corretor_raw, corretor_map)
    atendente_id, atendente_raw = resolve_atendente(parsed.origem_raw, atendente_map or {}, source_map)
    # a phone-looking contact we could not normalize cannot key anything: a human looks at it
    contato_ilegivel = bool(parsed.contato) and parsed.contato_norm is None and parsed.contato_tipo != "desconhecido"
    return {
        "data_entrada": _jsonify(parsed.data_entrada),
        "codigo_raw": parsed.codigo_raw,
        "codigo_imovel": parsed.codigo_imovel,
        "empreendimento": parsed.empreendimento,
        "regiao": parsed.regiao,
        "origem_id": origem_id,
        "origem_raw": parsed.origem_raw,
        "tipo_lead": parsed.tipo_lead,
        "cliente_nome": parsed.cliente_nome,
        "contato": parsed.contato,
        "contato_tipo": parsed.contato_tipo,
        "contato_norm": parsed.contato_norm,
        "corretor_id": corretor_id,
        "corretor_raw": parsed.corretor_raw,
        "atendente_id": atendente_id,
        "atendente_raw": atendente_raw,
        "transacao": parsed.transacao,
        "temperatura": parsed.temperatura,
        "anuncio_tier": parsed.anuncio_tier,
        "observacoes": parsed.observacoes,
        "follow_up_data": _jsonify(parsed.follow_up_data),
        "follow_up_nota": parsed.follow_up_nota,
        "needs_review": needs_review or contato_ilegivel,
        "source_sheet": sheet_name,
        "source_row": parsed.source_row,
    }


def _existing_rows_for_sheet(client: Any, org_id: UUID, sheet_name: str) -> dict[int, dict]:
    """``{source_row: {"id", "edited_at", "external_source"}}`` for existing leads in this ``(org, sheet)`` — ``commit`` uses
    ``id`` to decide insert-vs-update, ``edited_at`` to decide whether an update would silently overwrite a human's manual
    correction, and ``external_source`` to know the row is an automatic lead a sheet row was merged into (refresh = fill-empty
    only, never overwrite what Meta/the portal sent). Paged (a sheet dense enough to cross the 1000-row PostgREST cap used to
    make ``commit`` re-INSERT rows it should UPDATE)."""
    rows = iter_leads_rows(client, org_id, "id, source_row, edited_at, external_source", source_sheet=sheet_name)
    return {
        r["source_row"]: {"id": r["id"], "edited_at": r.get("edited_at"), "external_source": r.get("external_source")}
        for r in rows
    }


def _date_of(value: Any) -> Optional[date]:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str) and value:
        try:
            return date.fromisoformat(value[:10])
        except ValueError:
            return None
    return None


def _load_merge_index(client: Any, org_id: UUID) -> dict[str, list[dict]]:
    """``{contato_norm: [automatic lead rows not yet bound to a sheet]}`` — ONE paged read for the whole import, never a lookup
    per row. Only leads an automatic flow created (``external_source`` set) and no sheet has claimed (``source_sheet`` null) are
    merge targets: a hand-typed lead is never absorbed into a sheet row."""
    index: dict[str, list[dict]] = {}
    for row in iter_leads_rows(client, org_id, _MERGE_LOOKUP_COLUMNS):
        if row.get("source_sheet") is not None or not row.get("external_source") or not row.get("contato_norm"):
            continue
        row = {**row, "_data": _date_of(row.get("data_entrada"))}
        index.setdefault(row["contato_norm"], []).append(row)
    return index


def _take_merge_target(index: dict[str, list[dict]], contato_norm: Optional[str], data_entrada: Any) -> Optional[dict]:
    """The closest automatic lead (same phone, date within the window); it is REMOVED from the index so one automatic row
    absorbs exactly one sheet row."""
    if not contato_norm or contato_norm not in index:
        return None
    wanted = _date_of(data_entrada)
    if wanted is None:
        return None
    best: Optional[dict] = None
    best_gap: Optional[int] = None
    for candidate in index[contato_norm]:
        d = candidate.get("_data")
        if d is None:
            continue
        gap = abs((d - wanted).days)
        if gap <= _MERGE_WINDOW_DAYS and (best_gap is None or gap < best_gap):
            best, best_gap = candidate, gap
    if best is not None:
        index[contato_norm].remove(best)
    return best


def _fill_empty(existing: dict, payload: dict) -> dict:
    """What a sheet row may write onto an automatic lead: only columns the automatic row has EMPTY (and a still-unknown
    ``tipo_lead``). The sheet position is always written so a re-import finds the row again."""
    fill = {
        k: payload[k] for k in _FILL_COLUMNS
        if payload.get(k) not in (None, "") and existing.get(k) in (None, "")
    }
    if existing.get("tipo_lead") in (None, "", "desconhecido") and payload.get("tipo_lead") not in (None, "desconhecido"):
        fill["tipo_lead"] = payload["tipo_lead"]
    if not existing.get("origem_id") and payload.get("origem_id"):
        fill["origem_id"] = payload["origem_id"]
    fill["source_sheet"] = payload["source_sheet"]
    fill["source_row"] = payload["source_row"]
    return fill


class _Ctx:
    """Everything a plan needs, read ONCE per import."""

    def __init__(self, client: Any, org_id: UUID, anos: Optional[Iterable[int]]):
        self.client = client
        self.org_id = org_id
        self.anos = frozenset(anos) if anos else None
        self.source_map, self.corretor_map = dimensions_service.build_resolution_maps(client, org_id)
        self.atendente_map = atendentes_service.build_alias_map(client, org_id)
        self.merge_index = _load_merge_index(client, org_id)


def _plan_sheet(ctx: _Ctx, name: str, result: "xlsx_reader.SheetParseResult") -> dict:
    """The per-tab plan: payloads to insert, ``(id, payload)`` to refresh, ``(id, fill)`` to merge, plus the counters."""
    existing_rows = _existing_rows_for_sheet(ctx.client, ctx.org_id, name)
    plan: dict[str, Any] = {
        "sheet": name, "inserts": [], "updates": [], "merges": [], "fills": [], "preserved": [], "payloads": [],
        "counts": {
            "rows_read": result.rows_read, "skipped": result.rows_skipped, "fora_do_periodo": 0, "insert": 0, "update": 0,
            "merge": 0, "review": 0, "skipped_edited": 0,
        },
    }
    c = plan["counts"]
    for parsed in result.rows:
        if ctx.anos is not None and parsed.data_entrada.year not in ctx.anos:
            c["fora_do_periodo"] += 1
            continue
        payload = _build_payload(parsed, name, ctx.source_map, ctx.corretor_map, ctx.atendente_map)
        plan["payloads"].append(payload)
        existing = existing_rows.get(parsed.source_row)
        if existing is None:
            target = _take_merge_target(ctx.merge_index, payload.get("contato_norm"), payload["data_entrada"])
            if target is not None:
                plan["merges"].append((target["id"], _fill_empty(target, payload)))
                c["merge"] += 1
            else:
                plan["inserts"].append(payload)
                c["insert"] += 1
        elif existing.get("edited_at"):
            plan["preserved"].append((parsed.source_row, existing["edited_at"]))
            c["skipped_edited"] += 1
            continue
        elif existing.get("external_source"):
            plan["fills"].append((existing["id"], payload))
            c["update"] += 1
        else:
            plan["updates"].append((existing["id"], payload))
            c["update"] += 1
    return plan


def _recount_review(plan: dict) -> None:
    """``review`` = rows (of the ones that will be written) that end up flagged; computed once from the plan, not incrementally."""
    flagged = sum(1 for p in plan["inserts"] if p["needs_review"])
    flagged += sum(1 for _id, p in plan["updates"] if p["needs_review"])
    flagged += sum(1 for _id, p in plan["fills"] if p["needs_review"])
    flagged += sum(1 for _id, fill in plan["merges"] if fill.get("needs_review"))
    plan["counts"]["review"] = flagged


def _plans(ctx: _Ctx, workbook: Any) -> tuple[list[dict], list[str]]:
    plans: list[dict] = []
    warnings: list[str] = []
    for name, worksheet in _iter_lead_sheets(workbook):
        result = xlsx_reader.parse_sheet(worksheet, name)
        warnings.extend(result.warnings)
        plan = _plan_sheet(ctx, name, result)
        _recount_review(plan)
        plans.append(plan)
    return plans, warnings


def _reference_rows(workbook: Any) -> tuple[list["referencia.ReferenciaRow"], list[str]]:
    rows: list[referencia.ReferenciaRow] = []
    warnings: list[str] = []
    for name, worksheet in _iter_reference_sheets(workbook):
        found, warn = referencia.parse_reference_sheet(worksheet, name)
        rows.extend(found)
        warnings.extend(warn)
    return rows, warnings


def _tab_report(plan: dict) -> dict:
    return {"sheet": plan["sheet"], **plan["counts"]}


def preview(
    client: Any, org_id: UUID, file_bytes: bytes, filename: str, *, anos: Optional[Iterable[int]] = None
) -> dict:
    """The dry run: parses + resolves against the org's CURRENT alias map and writes NOTHING (no ``ensure_default_dimensions``
    call here — if the org has no dimensions seeded yet, everything correctly shows unmapped). Reports counts per tab."""
    workbook = _load_workbook(file_bytes)
    ctx = _Ctx(client, org_id, anos)
    plans, warnings = _plans(ctx, workbook)
    ref_rows, ref_warnings = _reference_rows(workbook)
    warnings.extend(ref_warnings)

    totals = {k: sum(p["counts"][k] for p in plans) for k in plans[0]["counts"]} if plans else {}
    unmapped_origens: dict[str, int] = {}
    unmapped_corretores: dict[str, int] = {}
    for p in plans:
        for payload in p["payloads"]:
            if payload["origem_id"] is None and payload["origem_raw"]:
                unmapped_origens[payload["origem_raw"]] = unmapped_origens.get(payload["origem_raw"], 0) + 1
            if payload["corretor_id"] is None and payload["corretor_raw"]:
                unmapped_corretores[payload["corretor_raw"]] = unmapped_corretores.get(payload["corretor_raw"], 0) + 1

    unmapped_atendentes: dict[str, int] = {}
    for p in plans:
        for payload in p["payloads"]:
            if payload["atendente_id"] is None and payload["atendente_raw"]:
                unmapped_atendentes[payload["atendente_raw"]] = unmapped_atendentes.get(payload["atendente_raw"], 0) + 1

    refs = leads_service.build_refs(client, org_id)
    now = datetime.now(timezone.utc).isoformat()
    sample = []
    for p in plans:
        for payload in p["inserts"]:
            if len(sample) >= 20:
                break
            row = backfill_generated_columns(
                {"id": str(uuid.uuid4()), "org_id": str(org_id), "created_at": now, "updated_at": None, **payload}
            )
            sample.append(leads_service.resolve_lead_out(row, refs))

    return {
        "filename": filename,
        "anos": sorted(ctx.anos) if ctx.anos else None,
        "sheets": [p["sheet"] for p in plans],
        "tabs": [_tab_report(p) for p in plans],
        "totals": totals,
        "rows_read": totals.get("rows_read", 0),
        "rows_new": totals.get("insert", 0),
        "rows_merged": totals.get("merge", 0),
        "rows_existing": totals.get("update", 0) + totals.get("skipped_edited", 0),
        "rows_skipped": totals.get("skipped", 0) + totals.get("skipped_edited", 0),
        "rows_fora_do_periodo": totals.get("fora_do_periodo", 0),
        "rows_review": totals.get("review", 0),
        "referencia_linhas": len(ref_rows),
        "unmapped_origens": [{"alias": a, "count": n} for a, n in sorted(unmapped_origens.items(), key=lambda kv: -kv[1])],
        "unmapped_corretores": [{"alias": a, "count": n} for a, n in sorted(unmapped_corretores.items(), key=lambda kv: -kv[1])],
        "unmapped_atendentes": [{"alias": a, "count": n} for a, n in sorted(unmapped_atendentes.items(), key=lambda kv: -kv[1])],
        "sample": sample,
        "warnings": warnings,
    }


def _store_reference(client: Any, org_id: UUID, rows: list["referencia.ReferenciaRow"], batch_id: Any, source_map: dict) -> None:
    """Idempotent: the org's previous figures for the sheets read now are replaced (the unique key is the figure's identity)."""
    if not rows:
        return
    for sheet in {r.source_sheet for r in rows}:
        _table(client, "lead_fechamento_referencia").delete().eq("org_id", str(org_id)).eq("source_sheet", sheet).execute()
    now = datetime.now(timezone.utc).isoformat()
    payloads = []
    for r in rows:
        origem_id, _ = resolve_origem(r.origem_raw, source_map)
        payloads.append(
            {
                "id": str(uuid.uuid4()), "org_id": str(org_id), "ano": r.ano, "mes": r.mes, "tipo": r.tipo, "origem_id": origem_id,
                "origem_raw": r.origem_raw, "quantidade": r.quantidade, "source_sheet": r.source_sheet,
                "import_batch_id": str(batch_id), "created_at": now,
            }
        )
    for chunk in chunked(payloads, _INSERT_CHUNK_SIZE):
        _table(client, "lead_fechamento_referencia").insert(chunk).execute()


def commit(
    client: Any, org_id: UUID, file_bytes: bytes, filename: str, *, created_by: Optional[UUID] = None,
    anos: Optional[Iterable[int]] = None,
) -> dict:
    """Parses + upserts. Ensures the org's canonical dimensions exist FIRST (this is the one write-triggering call site for
    ``ensure_default_dimensions`` — see ``migrations/025_leads.sql``'s header comment).

    Never overwrites a manually-edited lead: ``leads_service.update_lead`` stamps ``leads.edited_at`` on every real PATCH
    (migration 028); a re-imported row whose lead has it set is skipped (counted into BOTH ``rows_skipped`` and
    ``rows_skipped_edited``, and named in ``warnings``, which is persisted on the batch row)."""
    dimensions_service.ensure_default_dimensions(client, org_id)
    workbook = _load_workbook(file_bytes)
    ctx = _Ctx(client, org_id, anos)

    batch_payload = {
        "id": str(uuid.uuid4()),
        "org_id": str(org_id),
        "filename": filename,
        "sheets": 0,
        "status": "running",
        "started_at": datetime.now(timezone.utc).isoformat(),
        "created_by": str(created_by) if created_by else None,
    }
    resp = _table(client, "lead_import_batches").insert(batch_payload).execute()
    batch_row = list(resp.data or [batch_payload])[0]
    batch_id = batch_row["id"]

    warnings: list[str] = []
    try:
        plans, warnings = _plans(ctx, workbook)
        sheets_count = len(plans)
        rows_inserted = rows_updated = rows_merged = 0
        for plan in plans:
            for payload in plan["inserts"]:
                payload["org_id"] = str(org_id)
                payload["import_batch_id"] = str(batch_id)
            to_insert = [
                {"id": str(uuid.uuid4()), "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": None, **p}
                for p in plan["inserts"]
            ]
            for chunk in chunked(to_insert, _INSERT_CHUNK_SIZE):
                if chunk:
                    _table(client, "leads").insert(chunk).execute()
            rows_inserted += len(to_insert)

            # Each row carries its OWN payload (not one uniform value), so there is nothing to batch with `.in_()`. Bounded: a
            # sheet is a few hundred rows.
            for existing_id, payload in plan["updates"]:
                payload = {**payload, "import_batch_id": str(batch_id)}
                _table(client, "leads").update(payload).eq("id", existing_id).execute()
            rows_updated += len(plan["updates"])
            for existing_id, payload in plan["fills"]:
                current = list(_table(client, "leads").select("*").eq("id", existing_id).execute().data or [])
                fill = _fill_empty(current[0] if current else {}, payload)
                _table(client, "leads").update(fill).eq("id", existing_id).execute()
            rows_updated += len(plan["fills"])
            for target_id, fill in plan["merges"]:
                _table(client, "leads").update({**fill, "import_batch_id": str(batch_id)}).eq("id", target_id).execute()
            rows_merged += len(plan["merges"])
            for source_row, edited_at in plan["preserved"]:
                warnings.append(
                    f"{plan['sheet']}:{source_row} — preservado (editado manualmente em {edited_at}), não sobrescrito pela reimportação"
                )

        totals = {k: sum(p["counts"][k] for p in plans) for k in plans[0]["counts"]} if plans else {}
        ref_rows, ref_warnings = _reference_rows(workbook)
        warnings.extend(ref_warnings)
        _store_reference(client, org_id, ref_rows, batch_id, ctx.source_map)
        for plan in plans:
            c = plan["counts"]
            warnings.append(
                f"{plan['sheet']} — inserir {c['insert']}, atualizar {c['update']}, unir {c['merge']}, revisar {c['review']}, "
                f"ignoradas {c.get('skipped', 0)}, fora do período {c['fora_do_periodo']}"
            )

        _table(client, "lead_import_batches").update(
            {
                "sheets": sheets_count,
                "rows_read": totals.get("rows_read", 0),
                "rows_inserted": rows_inserted + rows_merged,
                "rows_updated": rows_updated,
                "rows_skipped": totals.get("skipped", 0) + totals.get("skipped_edited", 0),
                "rows_skipped_edited": totals.get("skipped_edited", 0),
                "rows_flagged": totals.get("review", 0),
                "warnings": warnings,
                "status": "ok",
                "finished_at": datetime.now(timezone.utc).isoformat(),
            }
        ).eq("id", batch_id).execute()
    except Exception as exc:  # pragma: no cover — defensive: surface a failed batch, never swallow
        logger.error(
            "lead import commit failed batch_id=%s org_id=%s filename=%s: %s", batch_id, org_id, filename, exc, exc_info=True
        )
        _table(client, "lead_import_batches").update(
            {"status": "erro", "erro": str(exc), "warnings": warnings, "finished_at": datetime.now(timezone.utc).isoformat()}
        ).eq("id", batch_id).execute()
        raise

    # ONE summary notice for the whole import (never per row); never raises.
    lead_notice.avisar_importacao(org_id, rows_inserted)
    return get_batch(client, org_id, batch_id)


def get_batch(client: Any, org_id: UUID, batch_id: Any) -> Optional[dict]:
    resp = (
        _table(client, "lead_import_batches").select("*").eq("org_id", str(org_id)).eq("id", str(batch_id)).execute()
    )
    rows = list(resp.data or [])
    return rows[0] if rows else None


def list_batches(client: Any, org_id: UUID, *, page: int = 1, page_size: int = 20) -> tuple[list[dict], int]:
    resp = _table(client, "lead_import_batches").select("*").eq("org_id", str(org_id)).execute()
    rows = list(resp.data or [])
    rows.sort(key=lambda r: r.get("started_at") or "", reverse=True)
    total = len(rows)
    page = max(1, page)
    page_size = max(1, min(page_size, 200))
    start = (page - 1) * page_size
    return rows[start : start + page_size], total


__all__ = ["preview", "commit", "get_batch", "list_batches"]
