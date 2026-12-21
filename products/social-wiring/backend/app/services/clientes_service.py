"""`clientes` (person layer) — CRUD + the identity-resolution backfill.

Contract: `products/social-wiring/projects/lead-card-hub-p1-PROJECT.md` §4/§7.
The matching algorithm itself (the C1-C6 predicate, name normalization,
`SourceRow` extraction) lives in `identidade_service.py`, kept I/O-free so it
is unit-testable without a database (`048_clientes_person_layer.sql`'s header
explains why). This module is the I/O layer: it fetches `leads` /
`meta_ads_leads` rows, calls into `identidade_service` to decide what to do
with them, and writes `clientes` / `cliente_touches` / `cliente_merges` /
`atendimentos.cliente_id`.

Slice B (routers, contract §5) imports this module's public functions —
`list_clientes`, `get_cliente`, `get_touches`, `update_cliente`,
`list_review_groups`, `merge_clientes`, `undo_merge` — and does not modify
it (see the PROJECT.md §6 slice table: B's file list is routers + main.py
only).

RUNNING THE BACKFILL — DRY-RUN FIRST (feeds contract §7)
----------------------------------------------------------
`run_backfill(client, org_id, dry_run=True)` only ever SELECTs from
`leads`/`meta_ads_leads` — it never touches `clientes`/`cliente_touches`/
`cliente_merges`/`atendimentos`, so it can run against the LIVE
database with NO prerequisite (this migration does not even need to be
applied yet). This is what should feed the tech-lead's "state the row
counts, get an explicit decision" conversation with the user (§7) — the
counts this repo's tests exercise are necessarily small fixtures (no dev
database exists to validate the live 13 330/1 152/399/1 413/389/... figures
against — see the Slice A delivery note); a real dry-run against
production is the only way to get the true numbers before 048 is applied.

IDEMPOTENCY + CONCURRENCY (§7)
--------------------------------
Safe to call repeatedly on a live, growing `leads` table:

1. Every source row already represented in `cliente_touches` (matched by
   the exact `(origem_tabela, origem_id)` the UNIQUE index enforces) is
   skipped outright — this alone makes "run it twice on unchanged data"
   a true no-op.
2. A genuinely NEW row under an ALREADY-SEEN `chave_canonica` is
   reconciled against whatever already exists for that key (a previous
   run's resolved survivor, or its review candidates) rather than
   reclassified from scratch:
   - Exact normalized-name match against an existing cliente -> the new
     row becomes a new touch on that cliente (its span is recomputed).
   - A lone nameless straggler where exactly one cliente already exists
     for the key -> attaches to it (mirrors C3's "nameless rides along").
   - Anything else (a name that matches none of the existing candidates)
     is parked as its OWN new review-visible cliente
     (`identidade_incerta=True`, no key claimed) rather than silently
     guessed onto an existing identity, or reclassified in a way that
     could quietly re-open an already-confirmed match. This is a
     deliberately conservative choice, not full re-classification of the
     combined old+new row set — flagged as a documented limitation (a
     follow-up could fold new evidence back into a PAST decision; this
     backfill never does that automatically).
3. `atendimentos.cliente_id` repoint only ever touches rows where
   `cliente_id IS NULL`, so re-running never re-derives an already-set
   value.

`client` MUST ALREADY BE SCHEMA-SCOPED
-----------------------------------------
Every function here takes `client` and calls `client.table(name)`
directly — it never calls `client.schema("social_wiring")` itself.
Callers must pass an already-`social_wiring`-scoped client (real
Supabase admin client with `.schema("social_wiring")` applied once, or
a test double already bound). This mirrors
`app/modules/leads/deps.py::get_leads_client`'s documented fix for a
confirmed `MockSupabaseClient` defect: `.schema(name)` returns a BRAND
NEW wrapper with an EMPTY per-table row cache on every call, so a
`client.schema(SCHEMA).table(t)` pattern re-resolved inside every method
(the shape `imoveis_service.py`/`marcas_service.py` use) silently loses
every prior write the instant two SEPARATE calls re-derive the schema
binding — exactly what `run_backfill` does across its many separate
table accesses. `leads/deps.py` fixes this once, product-wide, with a
`WeakKeyDictionary`-cached scoped client; Slice B should reuse that same
pattern (a `get_clientes_client()` deps helper) rather than re-deriving
the schema binding per call when it wires the routers' DI.
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID, uuid4

from noctusai_lib.integrations.persistence import iter_paged_rows
from noctusai_lib.primitives.exceptions import ValidationError_
from noctusai_lib.primitives.phone import normalize_phone
from noctusai_lib.primitives.postgrest_errors import is_unique_violation

from app.services import chat_cliente_link
from app.services import documento_caixas
from app.services import identidade_service as ident
from app.services import identificadores as idf
from app.services import table_reads
from app.services.estado_civil_canonico import (
    estado_civil_canonico,
    regime_bens_canonico,
)
from app.services.identidade_service import SourceRow

logger = logging.getLogger(__name__)

__all__ = [
    "ClienteNotFound",
    "MergeNotFound",
    "MergeAlreadyUndone",
    "ClienteEhSobreviventeDeMerge",
    "ClienteExcluidoNotFound",
    "list_clientes_excluidos",
    "restaurar_cliente_excluido",
    "BackfillReport",
    "run_backfill",
    "attach_lead_now",
    "list_clientes",
    "get_cliente",
    "get_touches",
    "update_cliente",
    "excluir_cliente",
    "list_review_groups",
    "merge_clientes",
    "undo_merge",
    "list_cpf_review_groups",
    "negociacoes_do_cliente",
]

_SCHEMA = "social_wiring"
#: PostgREST's default unpaginated-select row cap — see
#: `imoveis_service.ImoveisService._select_all`'s docstring for the
#: measured bug this guards against (a bare `.select().execute()` over a
#: table bigger than this silently truncates with no error).
_PAGE = 1000

_MOTIVOS = ("C1", "C2", "C3", "C4", "C5", "C6")


class ClienteNotFound(Exception):
    """A `clientes` row doesn't exist or isn't owned by the org."""


class MergeNotFound(Exception):
    """A `cliente_merges` row doesn't exist or isn't owned by the org."""


class MergeAlreadyUndone(Exception):
    """`undo_merge` called on a merge whose `desfeito_em` is already set."""


class ClienteEhSobreviventeDeMerge(Exception):
    """`excluir_cliente` blocked: `cliente_merges.cliente_id_sobrevivente`
    carries NO `ON DELETE` (migration 048's header — undo must keep
    resolving to a live row), so this cliente cannot be hard-deleted while
    it is still the surviving side of a merge. Raised BEFORE any mutation
    (a proactive read, not a caught Postgres FK-violation) so the router
    can answer with a clear pt-BR 409 instead of a raw constraint error."""


# ─── report ──────────────────────────────────────────────────────────────


@dataclass
class BackfillReport:
    org_id: str
    dry_run: bool
    leads_scanned: int = 0
    meta_leads_scanned: int = 0
    keyless_clientes: int = 0
    groups_total: int = 0
    groups_reconciled: int = 0
    stragglers_parked_for_review: int = 0
    counts_by_motivo: dict = field(
        default_factory=lambda: {m: 0 for m in _MOTIVOS}
    )
    clientes_created: int = 0
    touches_created: int = 0
    merges_created: int = 0
    atendimentos_repointed: int = 0
    atendimentos_already_pointed: int = 0
    # Leads' corretores added as the card's agent member (`_reconcile_corretor_membros`).
    membros_corretor_criados: int = 0
    atendimentos_orphaned: list = field(default_factory=list)
    # P1.4 completion (lead-card-hub roadmap §1/§5): a Meta lead fires BOTH
    # `spawn_funil_card_on_lead` and `spawn_funil_card_on_meta_lead`, so two
    # `atendimentos` rows can share one `cliente_id`. This counts rows
    # this run marked `substituida_por` on — see `_collapse_atendimentos`.
    atendimentos_collapsed: int = 0
    # D16 (roadmap lead-card-hub-2026-08) — a new touch attaching to a
    # cliente the inactivity sweep had previously marked inactive flips it
    # back on right here (`_reactivate_if_inactive`). Counted separately
    # from `clientes_created`: this is an UPDATE on an EXISTING row, not a
    # new identity.
    clientes_reactivated: int = 0
    # Contract `atendimento-partes-imoveis` §3.5/§4.2 — the imóvel reconcile
    # that runs after the collapse (`_reconcile_imoveis`): junction links and
    # cliente interesses derived from each lead's código, plus the
    # `origem="atendimento"` proprietários. `imoveis_reconcile_falhou` is True
    # when that step raised (logged) — never a silent zero.
    imoveis_vinculados: int = 0
    interesses_criados: int = 0
    proprietarios_criados: int = 0
    imoveis_reconcile_falhou: bool = False

    @property
    def touches_expected(self) -> int:
        """§4 P1.2's arithmetic check: `count(cliente_touches) ==
        count(leads) + count(meta_ads_leads)`. Only meaningful as a total
        across ALL runs (this report only counts what THIS call did) —
        callers asserting the platform invariant should compare the
        cumulative `cliente_touches` row count against
        `leads_scanned + meta_leads_scanned` from a single from-empty run,
        or against a fresh full scan."""
        return self.leads_scanned + self.meta_leads_scanned

    @property
    def auto_merge_groups(self) -> int:
        return sum(self.counts_by_motivo[m] for m in ("C1", "C2", "C3"))

    @property
    def review_groups(self) -> int:
        return sum(self.counts_by_motivo[m] for m in ("C4", "C5", "C6"))

    def as_dict(self) -> dict:
        return {
            "org_id": self.org_id,
            "dry_run": self.dry_run,
            "leads_scanned": self.leads_scanned,
            "meta_leads_scanned": self.meta_leads_scanned,
            "keyless_clientes": self.keyless_clientes,
            "groups_total": self.groups_total,
            "groups_reconciled": self.groups_reconciled,
            "stragglers_parked_for_review": self.stragglers_parked_for_review,
            "counts_by_motivo": dict(self.counts_by_motivo),
            "auto_merge_groups": self.auto_merge_groups,
            "review_groups": self.review_groups,
            "clientes_created": self.clientes_created,
            "touches_created": self.touches_created,
            "touches_expected": self.touches_expected,
            "merges_created": self.merges_created,
            "atendimentos_repointed": self.atendimentos_repointed,
            "atendimentos_already_pointed": self.atendimentos_already_pointed,
            "membros_corretor_criados": self.membros_corretor_criados,
            "atendimentos_orphaned": list(self.atendimentos_orphaned),
            "atendimentos_collapsed": self.atendimentos_collapsed,
            "clientes_reactivated": self.clientes_reactivated,
            "imoveis_vinculados": self.imoveis_vinculados,
            "interesses_criados": self.interesses_criados,
            "proprietarios_criados": self.proprietarios_criados,
            "imoveis_reconcile_falhou": self.imoveis_reconcile_falhou,
        }


# ─── low-level table helpers ─────────────────────────────────────────────


def _t(client: Any, name: str):
    # `client` is already `social_wiring`-scoped — see the module
    # docstring's "client MUST ALREADY BE SCHEMA-SCOPED" section for why
    # this deliberately does NOT call `.schema(_SCHEMA)` here.
    return client.table(name)


_IN_FILTER_BATCH = table_reads.IN_FILTER_BATCH


# Canonical definition in `app.services.table_reads` — this was the first
# copy, `card_hub` was the second, `imovel_hub` the third. Kept as an alias
# so `list_review_groups`' call site reads unchanged.
_batched = table_reads.batched


def _paginate_query(run) -> list[dict]:
    """Drain a range-parameterised query past PostgREST's 1 000-row cap.
    `run(start, end)` must apply `.range(start, end)` and execute."""
    out: list[dict] = []
    start = 0
    while True:
        rows = (run(start, start + _PAGE - 1)).data or []
        out.extend(rows)
        if len(rows) < _PAGE:
            return out
        start += _PAGE


def _select_all_where(
    client: Any, table: str, org_id: UUID, eq_filters: dict, columns: str = "*"
) -> list[dict]:
    """`_select_all` plus extra equality filters, paginated."""
    out: list[dict] = []
    start = 0
    while True:
        query = _t(client, table).select(columns).eq("org_id", str(org_id))
        for k, v in eq_filters.items():
            query = query.eq(k, v)
        rows = query.range(start, start + _PAGE - 1).execute().data or []
        out.extend(rows)
        if len(rows) < _PAGE:
            return out
        start += _PAGE


# NOC-REMEDIATE[unordered-paging]: `_select_all` pages WITHOUT an order (offset paging over an unordered set can repeat and
# skip rows across pages). Call sites (this file): ~354 (leads), ~355 (meta_ads_leads), ~600, ~606 (cliente_membros: no `id`),
# ~654, ~660, ~1230, ~1237, ~1298, ~2677, ~2794. Destination: move each to `_select_all_by_id` (add `id` to its columns)
# or order inside `_select_all` where the table has one — 2026-11-10.
def _select_all(
    client: Any, table: str, org_id: UUID, columns: str = "*"
) -> list[dict]:
    """Fetch EVERY row for `org_id`, paginating past PostgREST's row cap.
    Mirrors `imoveis_service.ImoveisService._select_all` — same bug class,
    same fix."""
    out: list[dict] = []
    start = 0
    while True:
        result = (
            _t(client, table)
            .select(columns)
            .eq("org_id", str(org_id))
            .range(start, start + _PAGE - 1)
            .execute()
        )
        rows = result.data or []
        out.extend(rows)
        if len(rows) < _PAGE:
            return out
        start += _PAGE


def _select_all_by_id(client: Any, table: str, org_id: UUID, columns: str) -> list[dict]:
    """Every row of `table` for `org_id`, paged in a STABLE order (`id`) by the seed pager: offset paging over an
    unordered result set can repeat and skip rows across pages. `columns` MUST include `id` (the pager dedupes on it).
    For tables that have an `id`; `_select_all` stays for the rest."""

    def fetch_page(start: int, end: int):
        return (
            _t(client, table).select(columns).eq("org_id", str(org_id)).order("id").range(start, end).execute().data
        )

    return list(iter_paged_rows(fetch_page, page_size=_PAGE, label=f"{table} for org_id={org_id}"))


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


# ─── backfill ────────────────────────────────────────────────────────────


def run_backfill(client: Any, org_id: UUID, *, dry_run: bool = False) -> BackfillReport:
    """Resolve identity for every `leads`/`meta_ads_leads` row for `org_id`
    not already represented in `cliente_touches`, and repoint
    `atendimentos.cliente_id` for whatever that resolution newly
    covers. See the module docstring for the idempotency/concurrency
    contract and the dry-run/prod-read note.
    """
    report = BackfillReport(org_id=str(org_id), dry_run=dry_run)

    leads_rows = _select_all(client, "leads", org_id)
    meta_rows = _select_all(client, "meta_ads_leads", org_id)
    report.leads_scanned = len(leads_rows)
    report.meta_leads_scanned = len(meta_rows)

    sources = [ident.leads_row_to_source(r) for r in leads_rows] + [
        ident.meta_lead_row_to_source(r) for r in meta_rows
    ]

    # Touched sources are done with; TOMBSTONED sources (their cliente was
    # deleted on purpose — `excluir_cliente`) must never become a person again.
    skip_keys = set() if dry_run else _skip_source_keys(client, org_id)
    new_sources = [
        s for s in sources if (s.origem_tabela, s.origem_id) not in skip_keys
    ]

    _resolve_sources(client, org_id, new_sources, report, dry_run=dry_run)

    if not dry_run:
        # 🔴 SOURCES THAT ALREADY HAVE A TOUCH ARE NOT DONE WITH.
        #
        # Everything above deliberately skips them (`new_sources`), because
        # identity resolution must not re-cluster a person on every pass. But
        # the source ROW keeps changing after its touch is written — a lead
        # created with an empty name and corrected 27 minutes later is the
        # exact case reported from production (`José Roberto`, 2026-09-02):
        # the cliente was created 2s after the lead, from a row that was still
        # blank, and NOTHING ever revisited it. The correction landed on the
        # lead and never reached the person.
        #
        # So contact data is refreshed from ALL sources, separately from
        # clustering. Fill-if-empty, so this can run every pass and can never
        # undo an operator's edit.
        _refresh_contato_from_sources(client, org_id, sources)
        _repoint_atendimentos(client, org_id, report)
        _reconcile_corretor_membros(client, org_id, leads_rows, report)
        # P1.4 completion: collapse whatever now shares a cliente_id — both
        # the sets this run just repointed AND any that already existed
        # from a prior run. Steady-state by construction: this call sits
        # inside the SAME 6-hourly sweep `clientes_backfill_job` already
        # runs per org, so a new duplicate pair never needs its own
        # one-shot migration the way `048`'s did (see
        # `clientes_backfill_job.py`'s module docstring for that lesson).
        _collapse_atendimentos(client, org_id, report)
        # Contract `atendimento-partes-imoveis` §3.5: AFTER the repoint (a
        # cliente is attached → the interesse can be written) and the collapse
        # (the survivor is known → the junction link lands on it).
        _reconcile_imoveis(client, org_id, report)

    return report


def _resolve_sources(
    client: Any, org_id: UUID, new_sources: list[SourceRow], report: BackfillReport,
    *, dry_run: bool,
) -> None:
    """Turn not-yet-resolved sources into clientes: keyless → one uncertain
    cliente each, keyed → grouped by `chave_canonica` through `_resolve_group`.
    Shared by `run_backfill` and `restaurar_cliente_excluido` (one resolution
    path, never two)."""
    keyed = [s for s in new_sources if s.chave_canonica]
    keyless = [s for s in new_sources if not s.chave_canonica]

    report.keyless_clientes += len(keyless)
    for row in keyless:
        _create_clientes_for_cluster(
            client, org_id,
            nome=ident.longest_raw_name([row]),
            chave_canonica=None, chave_tipo=None, identidade_incerta=True,
            members=[row], report=report, dry_run=dry_run,
        )

    groups: dict[str, list[SourceRow]] = {}
    for s in keyed:
        groups.setdefault(s.chave_canonica, []).append(s)
    report.groups_total += len(groups)

    for group_rows in groups.values():
        _resolve_group(client, org_id, group_rows, report, dry_run=dry_run)


def _reconcile_imoveis(client: Any, org_id: UUID, report: BackfillReport) -> None:
    """Hook only — the logic lives in `imovel_hub` (the contract's owner of the
    imóvel relationships). Converges `atendimento_imoveis`,
    `cliente_imovel_interesses` and the derived `imovel_proprietarios` with
    what the leads/partes/negociações already say, so a late cliente attach, a
    collapse, or an ingest-time `vincular_lead` that failed all heal here.

    A failure must not abort the person-layer sweep (identity resolution is
    independent of imóvel links), but it is NEVER silent: logged at error with
    the traceback and surfaced on the report as `imoveis_reconcile_falhou`.
    The one realistic cause is the sweep running before migrations 181-183 are
    applied — the same signal, same remedy (apply them).
    """
    from app.modules.imovel_hub import atendimento_imoveis_service, proprietarios_service

    try:
        r = atendimento_imoveis_service.reconcile(client, org_id)
        report.imoveis_vinculados = r["vinculos_criados"]
        report.interesses_criados = r["interesses_criados"]
        report.proprietarios_criados = proprietarios_service.reconcile_de_atendimentos(
            client, org_id
        )["criados"]
        # a seller of a sale is the imóvel's owner (owner 2026-12-18): heals a link-time registration that failed
        report.proprietarios_criados += proprietarios_service.reconcile_de_vendas(
            client, org_id
        )["criados"]
    except Exception:
        report.imoveis_reconcile_falhou = True
        logger.error(
            "clientes_service.run_backfill: imóvel reconcile failed for org %s — "
            "person layer is unaffected; links are retried on the next sweep "
            "(are migrations 181-183 applied?)",
            org_id, exc_info=True,
        )


def attach_lead_now(client: Any, org_id: UUID, lead_row: dict) -> Optional[str]:
    """Resolve + attach ONE just-created `leads` row's cliente SYNCHRONOUSLY.

    🔴 Why this exists (found 2026-09-21, verified live). `create_lead`
    already schedules `clientes_backfill_job.run_now` as a `BackgroundTask` —
    but that closes the gap to "a couple of seconds", and `contato_norm` is
    already present and fully resolvable at the moment this function is
    called: deferring it to ANY sweep, even a fast one, buys nothing. This
    runs BEFORE the 201 is returned, so a hand-created lead's card is
    workable (has a titular `stage_gate` will accept) the instant the
    operator sees it, not a background-task tick later.

    NOT a second person-resolution implementation. A keyed source reuses
    `_resolve_group` — the exact function `run_backfill` groups keyed
    sources through, called here with a group of one — so dedupe-by-key,
    the C1-C6 name classification, and `cliente_touches`/merge bookkeeping
    are the identical code path the steady-state sweep uses. A keyless
    source reuses `_create_clientes_for_cluster` with
    `identidade_incerta=True` — `run_backfill`'s own keyless branch — so a
    lead with no usable `contato_norm` still gets an uncertain-identity
    cliente attached (a titular `stage_gate` accepts) rather than being left
    unresolved; "could not resolve to a canonical key" is NOT "attachment
    failed" and must never block or fail lead creation.

    Only the FINAL step — pointing `atendimentos.cliente_id` at the result
    — is written narrowly here rather than via `_repoint_atendimentos`:
    that helper scans the ORG'S ENTIRE `atendimentos` table, which is the
    right cost for a periodic sweep and the wrong cost to add to every
    single `POST /api/leads`. This looks up and repoints only the one row
    migration 034's trigger just spawned for `lead_row["id"]`.

    Never raises. `create_lead` must not fail because identity resolution
    did — a rare race (two leads sharing one `contato_norm` created in the
    same instant, unleased, unlike the sweep) can trip a unique-constraint
    error on `clientes`; the lead itself is already saved by the time this
    runs, so a failure here is swallowed, logged, and left for the next
    `clientes_backfill` sweep (background task on this request, or the
    scheduled steady-state pass) to reconcile — which it can, because this
    function's writes are the SAME idempotent operations that sweep already
    performs. Returns the attached `cliente_id`, or `None` when nothing was
    attached (logged, not raised).
    """
    try:
        source = ident.leads_row_to_source(lead_row)
        report = BackfillReport(org_id=str(org_id), dry_run=False)
        if source.chave_canonica:
            _resolve_group(client, org_id, [source], report, dry_run=False)
        else:
            report.keyless_clientes += 1
            _create_clientes_for_cluster(
                client, org_id,
                nome=ident.longest_raw_name([source]),
                chave_canonica=None, chave_tipo=None, identidade_incerta=True,
                members=[source], report=report, dry_run=False,
            )
        cliente_id = _cliente_id_for_source(client, org_id, source)
        if cliente_id:
            _repoint_one_atendimento(client, org_id, source, cliente_id)
            ensure_corretor_membro(
                client, org_id, cliente_id, lead_row.get("corretor_id")
            )
        return cliente_id
    except Exception:
        logger.error(
            "clientes_service.attach_lead_now: failed to attach lead %s "
            "(org %s) synchronously — the card stays unworkable until the "
            "next clientes_backfill sweep picks it up.",
            lead_row.get("id"), org_id, exc_info=True,
        )
        return None


def ensure_corretor_membro(
    client: Any, org_id: UUID, cliente_id: Any, lead_corretor_id: Any
) -> bool:
    """Make a lead's corretor the card's agent member (`cliente_membros`).

    The broker chosen when a lead is created (`leads.corretor_id` ->
    `lead_corretores.id`, the SAME id space `cliente_membros.lead_corretor_id`
    points at) used to live on the lead only, so the card's Negociacao
    "Agentes" slice read "Nenhum membro no cartao" (live finding, deal 857).
    The membership mechanism is the existing one — this only writes the row.

    Idempotent: the PRIMARY KEY (cliente_id, lead_corretor_id) is checked
    first and a concurrent insert that loses the race is a unique violation we
    treat as "already a member". Returns True only when a row was written.
    Never raises (a card without its agent is recoverable by the sweep's
    `_reconcile_corretor_membros`; creating the lead must not fail on it).
    """
    if not cliente_id or not lead_corretor_id:
        return False
    try:
        existing = (
            _t(client, "cliente_membros").select("lead_corretor_id")
            .eq("cliente_id", str(cliente_id))
            .eq("lead_corretor_id", str(lead_corretor_id))
            .limit(1).execute()
        ).data or []
        if existing:
            return False
        _t(client, "cliente_membros").insert({
            "cliente_id": str(cliente_id),
            "lead_corretor_id": str(lead_corretor_id),
            "org_id": str(org_id),
        }).execute()
        return True
    except Exception as exc:
        if is_unique_violation(exc):
            return False
        logger.error(
            "clientes_service.ensure_corretor_membro: failed for cliente %s "
            "corretor %s (org %s)", cliente_id, lead_corretor_id, org_id,
            exc_info=True,
        )
        return False


def _reconcile_corretor_membros(
    client: Any, org_id: UUID, leads_rows: list[dict], report: "BackfillReport"
) -> None:
    """Sweep leg of `ensure_corretor_membro` — covers every path that does not
    go through `attach_lead_now` (workbook import, portal/campaign intake).

    Only OPEN cards whose cliente has NO member at all are staffed, so a card
    whose agents an operator curated is never touched. Residual: an operator
    who deliberately empties a card's members gets the lead's corretor back on
    the next pass — an unstaffed card has an unowned commission share, so that
    is the safer default."""
    corretor_por_lead = {
        str(r["id"]): str(r["corretor_id"]) for r in leads_rows if r.get("corretor_id")
    }
    if not corretor_por_lead:
        return
    atendimentos = _select_all(
        client, "atendimentos", org_id,
        columns="lead_id,cliente_id,arquivado,closed_at",
    )
    staffed = {
        str(m["cliente_id"])
        for m in _select_all(client, "cliente_membros", org_id, columns="cliente_id")
    }
    for a in atendimentos:
        lead_id, cliente_id = a.get("lead_id"), a.get("cliente_id")
        if not lead_id or not cliente_id or a.get("arquivado") or a.get("closed_at"):
            continue
        corretor = corretor_por_lead.get(str(lead_id))
        if not corretor or str(cliente_id) in staffed:
            continue
        if ensure_corretor_membro(client, org_id, cliente_id, corretor):
            staffed.add(str(cliente_id))
            report.membros_corretor_criados += 1


def _cliente_id_for_source(client: Any, org_id: UUID, source: SourceRow) -> Optional[str]:
    """The `cliente_id` a resolved source's touch was just written under.

    Single-row, indexed lookup — not `_existing_touch_keys`'s org-wide scan
    — since the caller already knows exactly which `(origem_tabela,
    origem_id)` it just resolved."""
    rows = (
        _t(client, "cliente_touches")
        .select("cliente_id")
        .eq("org_id", str(org_id))
        .eq("origem_tabela", source.origem_tabela)
        .eq("origem_id", source.origem_id)
        .limit(1)
        .execute()
    ).data or []
    return rows[0]["cliente_id"] if rows else None


def _repoint_one_atendimento(
    client: Any, org_id: UUID, source: SourceRow, cliente_id: str
) -> None:
    """`_repoint_atendimentos`'s update, scoped to the ONE `atendimentos` row
    migration 034's trigger spawned for this source — never a full-table
    scan (see `attach_lead_now`'s docstring for why that cost does not
    belong on the create-lead request path). The `cliente_id IS NULL`
    guard makes this idempotent against a concurrent sweep that already
    repointed the same row."""
    origem_col = "lead_id" if source.origem_tabela == "leads" else "meta_ads_lead_id"
    _t(client, "atendimentos").update({"cliente_id": cliente_id}).eq(
        "org_id", str(org_id)
    ).eq(origem_col, source.origem_id).is_("cliente_id", "null").execute()


def _existing_touch_keys(client: Any, org_id: UUID) -> set[tuple[str, str]]:
    rows = _select_all(client, "cliente_touches", org_id, columns="origem_tabela,origem_id")
    return {(r["origem_tabela"], r["origem_id"]) for r in rows}


def _excluded_source_keys(client: Any, org_id: UUID) -> set[tuple[str, str]]:
    """Source rows whose cliente was deleted on purpose (tombstones, migration 216)."""
    rows = _select_all(
        client, "cliente_origens_excluidas", org_id, columns="origem_tabela,origem_id"
    )
    return {(r["origem_tabela"], r["origem_id"]) for r in rows}


def _skip_source_keys(client: Any, org_id: UUID) -> set[tuple[str, str]]:
    """Every source the backfill must NOT turn into a new cliente: already
    touched ∪ tombstoned. The single place the two are unioned."""
    return _existing_touch_keys(client, org_id) | _excluded_source_keys(client, org_id)


def _find_existing_for_key(client: Any, org_id: UUID, chave_canonica: str) -> list[dict]:
    """Every cliente already touching this key — a resolved keyed survivor
    AND/OR unresolved review candidates — found through
    `cliente_touches.chave_canonica`, never through `clientes.chave_canonica`
    alone (a review candidate's own key is NULL by design)."""
    touch_rows = (
        _t(client, "cliente_touches")
        .select("cliente_id")
        .eq("org_id", str(org_id))
        .eq("chave_canonica", chave_canonica)
        .execute()
    ).data or []
    cliente_ids = sorted({r["cliente_id"] for r in touch_rows})
    if not cliente_ids:
        return []
    rows = _t(client, "clientes").select("*").in_("id", cliente_ids).execute().data or []
    return rows


def _resolve_group(
    client: Any, org_id: UUID, rows: list[SourceRow], report: BackfillReport, *, dry_run: bool
) -> None:
    key = rows[0].chave_canonica
    existing = [] if dry_run else _find_existing_for_key(client, org_id, key)

    if not existing:
        classification = ident.classify_group(rows)
        report.counts_by_motivo[classification.motivo] += 1
        _create_clusters(client, org_id, rows, classification, report, dry_run=dry_run)
        return

    report.groups_reconciled += 1
    _reconcile_against_existing(client, org_id, rows, existing, report, dry_run=dry_run)


def _create_clusters(
    client: Any,
    org_id: UUID,
    rows: list[SourceRow],
    classification: "ident.GroupClassification",
    report: BackfillReport,
    *,
    dry_run: bool,
) -> None:
    key = rows[0].chave_canonica
    tipo = rows[0].chave_tipo
    clusters = ident.build_clusters(rows, classification)

    if classification.auto_merge:
        members = clusters[None]
        cliente_id = _create_clientes_for_cluster(
            client, org_id,
            nome=ident.longest_raw_name(members),
            chave_canonica=key, chave_tipo=tipo, identidade_incerta=False,
            members=members, report=report, dry_run=dry_run,
        )

        named = list(classification.named_clusters.items())
        if len(named) >= 2:
            survivor_norm, _survivor_rows = max(
                named, key=lambda kv: len(ident.longest_raw_name(kv[1]) or "")
            )
            for norm, sub_members in named:
                if norm == survivor_norm:
                    continue
                _record_merge(
                    client, org_id,
                    cliente_id_sobrevivente=cliente_id,
                    nome_absorvido=ident.longest_raw_name(sub_members),
                    chave_canonica_absorvido=key,
                    chave_tipo_absorvido=tipo,
                    identidade_incerta_absorvido=False,
                    motivo=classification.motivo,
                    automatico=True,
                    members=sub_members,
                    report=report,
                    dry_run=dry_run,
                )
        return

    # Review: one cliente per cluster (including a lone nameless cluster,
    # if any — see `identidade_service.build_clusters`), none claims the key.
    for members in clusters.values():
        _create_clientes_for_cluster(
            client, org_id,
            nome=ident.longest_raw_name(members),
            chave_canonica=None, chave_tipo=None, identidade_incerta=True,
            members=members, report=report, dry_run=dry_run,
        )


def _reconcile_against_existing(
    client: Any,
    org_id: UUID,
    rows: list[SourceRow],
    existing: list[dict],
    report: BackfillReport,
    *,
    dry_run: bool,
) -> None:
    existing_by_norm = {
        ident.normalize_name(r.get("nome")): r for r in existing if r.get("nome")
    }
    by_norm: dict[str, list[SourceRow]] = {}
    for r in rows:
        by_norm.setdefault(ident.normalize_name(r.nome), []).append(r)

    for norm, members in by_norm.items():
        target = existing_by_norm.get(norm)
        if target is None and not norm and len(existing) == 1:
            # A lone nameless straggler with exactly one existing identity
            # for this key — mirrors C3's "nameless rides along" rule.
            target = existing[0]

        if target is not None:
            _attach_touches(client, org_id, target["id"], members, report, dry_run=dry_run)
            # An already-resolved person picks up contact data that only
            # arrived on this later touch — fill-if-empty, so nothing an
            # operator typed is overwritten.
            _enrich_cliente(
                client, target["id"], members, dry_run=dry_run,
                linha=target if {"nome", "celular", "email"} <= target.keys() else None,  # `*` rows already carry them
            )
            continue

        report.stragglers_parked_for_review += 1
        _create_clientes_for_cluster(
            client, org_id,
            nome=ident.longest_raw_name(members),
            chave_canonica=None, chave_tipo=None, identidade_incerta=True,
            members=members, report=report, dry_run=dry_run,
        )


def _refresh_contato_from_sources(
    client: Any, org_id: UUID, sources: list[SourceRow]
) -> None:
    """Re-read EVERY source and top up its cliente's blank contact columns.

    This is the half that makes a lead EDIT reach the person. Clustering is
    deliberately one-shot per source (a touch is written once and the row is
    skipped forever after), which is right for identity — re-clustering on
    every pass would let a person's group churn. It is wrong for CONTACT DATA,
    which the operator keeps correcting on the lead long after the touch was
    written.

    Cheap and idempotent: one read of the org's touches, then an UPDATE only
    for clientes that actually have a blank to fill. A steady-state pass finds
    nothing and writes nothing.
    """
    touches = _select_all_by_id(
        client, "cliente_touches", org_id, columns="id,cliente_id,origem_tabela,origem_id"
    )
    if not touches:
        return

    por_origem = {(s.origem_tabela, s.origem_id): s for s in sources}
    membros_por_cliente: dict[str, list[SourceRow]] = {}
    for t in touches:
        origem = por_origem.get((t.get("origem_tabela"), t.get("origem_id")))
        if origem is not None:
            membros_por_cliente.setdefault(t["cliente_id"], []).append(origem)

    # ONE paged read of the org's contact columns, not one read per cliente (the N+1 that issued ~10k reads per
    # pass, every 6 h and on every startup catch-up: KB § PATTERNS/backend/polling-request-budget.md).
    linhas = {
        str(r["id"]): r
        for r in _select_all_by_id(client, "clientes", org_id, columns="id,nome,celular,email")
    }
    for cliente_id, members in membros_por_cliente.items():
        linha = linhas.get(str(cliente_id))
        if linha is None:
            continue  # the cliente is gone: nothing to fill (what the per-row read concluded too)
        _enrich_cliente(client, cliente_id, members, dry_run=False, linha=linha)


def _contato_dos_membros(members: list[SourceRow]) -> dict[str, str]:
    """`celular` / `email` for a cluster — first member that supplies each.

    Only non-empty keys are returned, so this can be splatted into an INSERT
    without writing NULLs, and into an UPDATE without clobbering a value an
    operator typed. "First wins" rather than "last wins" because members are
    the sources that resolved to one person and the earliest is the one the
    rest were matched against.
    """
    out: dict[str, str] = {}
    for m in members:
        if "celular" not in out and m.telefone:
            out["celular"] = m.telefone
        if "email" not in out and m.email:
            out["email"] = m.email
    return out


def _enrich_cliente(
    client: Any, cliente_id: str, members: list[SourceRow], *, dry_run: bool, linha: Optional[dict] = None
) -> None:
    """Fill a cliente's blank `nome` / `celular` / `email` from new touches.

    🔴 FILL-IF-EMPTY, never overwrite. A cliente's columns can hold values an
    operator typed by hand, and a later campaign touch carrying a worse
    spelling of the same person must not silently replace them. Only a column
    that is currently NULL/blank is written.

    This is what lets an ALREADY-RESOLVED person pick up contact data that
    arrives after their cliente row was created — the case where a keyless
    cluster was made first and the phone only showed up on a later touch.
    """
    if dry_run:
        return
    candidatos = _contato_dos_membros(members)
    nome = ident.longest_raw_name(members)
    if nome:
        candidatos["nome"] = nome
    if not candidatos:
        return

    if linha is None:  # a caller that already holds the row (batch read) passes it: no read per cliente
        atual = _t(client, "clientes").select("nome, celular, email").eq("id", cliente_id).execute()
        linha = (atual.data or [None])[0]
    if not linha:
        return

    patch = {
        campo: valor
        for campo, valor in candidatos.items()
        if linha.get(campo) in (None, "")  # the SAME blank the write-time guard (`is.null,eq.`) accepts: no no-op PATCH
    }
    # Guarded AT WRITE TIME, one column per update: the row above may be seconds (a whole pass) old, and an operator can
    # type a value in between. `col IS NULL OR col = ''` makes the database re-check the blank, so a value typed
    # after our read is never overwritten (fill-if-empty held only against the read, not the write).
    for campo, valor in patch.items():
        (
            _t(client, "clientes").update({campo: valor}).eq("id", cliente_id)
            .or_(f"{campo}.is.null,{campo}.eq.").execute()
        )


def _chave_do_celular(
    client: Any, org_id: UUID, cliente_id: UUID, celular: str
) -> Optional[str]:
    """The `chave_canonica` a hand-typed `celular` should give a cliente that
    has none — `None` when nothing should be written.

    The WhatsApp chat<->card link resolves by `chave_canonica`; a phone typed
    in the checklist left it NULL, so the chat never found the card (deal 876).
    Same normalizer as every other writer (`leads_service`/`ident`:
    `normalize_phone`). Never overwrites an existing key (a keyed cliente's
    identity is the dedup space's business, not a field edit's), and never
    writes a key another cliente of the org already holds
    (`UNIQUE(org_id, chave_canonica)`): that is a duplicate person, which the
    identity review decides — logged, not forced."""
    chave = normalize_phone(celular)
    if not chave:
        return None
    proprio = (
        _t(client, "clientes")
        .select("id,chave_canonica")
        .eq("org_id", str(org_id))
        .eq("id", str(cliente_id))
        .limit(1)
        .execute()
    ).data or []
    if not proprio or proprio[0].get("chave_canonica"):
        return None
    outro = (
        _t(client, "clientes")
        .select("id")
        .eq("org_id", str(org_id))
        .eq("chave_canonica", chave)
        .limit(1)
        .execute()
    ).data or []
    if outro:
        logger.warning(
            "clientes: celular de %s já é a chave de outro cliente (%s) — chave_canonica não gravada",
            cliente_id, outro[0].get("id"),
        )
        return None
    return chave


def _vincular_chats_best_effort(
    client: Any, org_id: UUID, cliente_id: Any, chave_canonica: Optional[str]
) -> None:
    """CONTRACT §2.1: a created/merged cliente claims the WhatsApp chats of its
    phone. A failed link must never fail the create or the merge — the inbound
    webhook re-resolves it on the next message — but it is logged, not hidden."""
    try:
        chat_cliente_link.vincular_chats_do_cliente(client, org_id, cliente_id, chave_canonica)
    except Exception:
        logger.warning(
            "clientes: could not link whatsapp chats to cliente %s", cliente_id, exc_info=True
        )


def _create_clientes_for_cluster(
    client: Any,
    org_id: UUID,
    *,
    nome: Optional[str],
    chave_canonica: Optional[str],
    chave_tipo: Optional[str],
    identidade_incerta: bool,
    members: list[SourceRow],
    report: BackfillReport,
    dry_run: bool,
) -> str:
    primeiro, ultimo = ident.span([m.ocorreu_em for m in members])
    cliente_id = str(uuid4())
    row = {
        "id": cliente_id,
        "org_id": str(org_id),
        "nome": nome,
        "chave_canonica": chave_canonica,
        "chave_tipo": chave_tipo,
        "identidade_incerta": identidade_incerta,
        "ativo": True,
        "primeiro_contato_em": primeiro,
        "ultimo_contato_em": ultimo,
        "created_at": _now(),
        # The person's CONTACT DATA, not the identity key. Without these the
        # card showed "—" beside a lead whose phone was in the column, and the
        # stage gate refused the move because the checklist had nothing to
        # tick — including for KEYLESS clusters, which lose the key by
        # definition and so used to lose the phone with it.
        **_contato_dos_membros(members),
    }
    report.clientes_created += 1
    if not dry_run:
        _t(client, "clientes").insert(row).execute()
        _vincular_chats_best_effort(client, org_id, cliente_id, chave_canonica)

    # The touch carries the REAL key even when the cliente itself does not
    # claim it (review candidates) — see the migration header.
    real_key = members[0].chave_canonica
    _insert_touches(client, org_id, cliente_id, members, real_key, report, dry_run=dry_run)
    return cliente_id


def _insert_touches(
    client: Any,
    org_id: UUID,
    cliente_id: str,
    members: list[SourceRow],
    chave_canonica: Optional[str],
    report: BackfillReport,
    *,
    dry_run: bool,
) -> None:
    payload = [
        {
            "id": str(uuid4()),
            "cliente_id": cliente_id,
            "org_id": str(org_id),
            "origem_tabela": r.origem_tabela,
            "origem_id": r.origem_id,
            "ocorreu_em": r.ocorreu_em,
            "nome": r.nome,
            "chave_canonica": chave_canonica,
            "origem_label": r.origem_label,
            "created_at": _now(),
        }
        for r in members
    ]
    if dry_run or not payload:
        report.touches_created += len(payload)
        return
    payload = _drop_foreign_touches(client, org_id, cliente_id, payload)
    if not payload:
        return
    try:
        _t(client, "cliente_touches").insert(payload).execute()
    except Exception as exc:
        if not is_unique_violation(exc):
            raise
        # Lost a race on the GLOBAL (origem_tabela, origem_id) unique: settle
        # row by row, skipping exactly the rows that collide.
        for row in payload:
            try:
                _t(client, "cliente_touches").insert(row).execute()
            except Exception as row_exc:
                if not is_unique_violation(row_exc):
                    raise
                logger.warning(
                    "clientes: touch (%s, %s) already exists (race) — skipped for cliente %s org %s",
                    row["origem_tabela"], row["origem_id"], cliente_id, org_id,
                )
                continue
            report.touches_created += 1
        return
    report.touches_created += len(payload)


def _drop_foreign_touches(
    client: Any, org_id: UUID, cliente_id: str, payload: list[dict]
) -> list[dict]:
    """``cliente_touches`` is unique on (origem_tabela, origem_id) GLOBALLY.
    A touch that already exists is not ours to insert again: skip it (backfill
    is idempotent). When it belongs to ANOTHER org/cliente — a ghost-org copy
    of the same source row (2026-10-09) — warn with both ids; never raise."""
    por_tabela: dict[str, list[str]] = {}
    for r in payload:
        por_tabela.setdefault(r["origem_tabela"], []).append(str(r["origem_id"]))
    existentes: dict[tuple[str, str], dict] = {}
    for tabela, ids in por_tabela.items():
        for lote in _batched(ids, 200):
            rows = (
                _t(client, "cliente_touches")
                .select("origem_tabela,origem_id,org_id,cliente_id")
                .eq("origem_tabela", tabela)
                .in_("origem_id", lote)
                .execute()
            ).data or []
            for e in rows:
                existentes[(e["origem_tabela"], str(e["origem_id"]))] = e
    keep: list[dict] = []
    for r in payload:
        e = existentes.get((r["origem_tabela"], str(r["origem_id"])))
        if e is None:
            keep.append(r)
            continue
        if str(e.get("org_id")) != str(org_id) or str(e.get("cliente_id")) != str(cliente_id):
            logger.warning(
                "clientes: touch (%s, %s) already owned by org %s / cliente %s — "
                "not re-inserted for org %s / cliente %s",
                r["origem_tabela"], r["origem_id"], e.get("org_id"), e.get("cliente_id"),
                org_id, cliente_id,
            )
    return keep


def _attach_touches(
    client: Any,
    org_id: UUID,
    cliente_id: str,
    members: list[SourceRow],
    report: BackfillReport,
    *,
    dry_run: bool,
) -> None:
    key = members[0].chave_canonica
    _insert_touches(client, org_id, cliente_id, members, key, report, dry_run=dry_run)
    if not dry_run:
        _recompute_span(client, org_id, cliente_id)
        _reactivate_if_inactive(client, org_id, cliente_id, report)


def _reactivate_if_inactive(
    client: Any, org_id: UUID, cliente_id: str, report: BackfillReport
) -> None:
    """D16's reactivation half: a fresh touch attaching to an EXISTING
    cliente the inactivity sweep (`clientes_inactivity_service.py`) had
    put to sleep means the person is reachable again — leaving them
    hidden after a new inquiry would be the exact same silent-
    disappearance failure the sweep exists to avoid, just inverted.

    Deliberately lives HERE (touch-insert time), not in the sweep: this is
    the one place a subsequent `clientes_backfill_job` run already
    discovers a new touch landing on an already-resolved identity
    (`_reconcile_against_existing` -> `_attach_touches`), so reactivating
    right here costs nothing extra — the sweep would otherwise have to
    re-scan every inactive cliente's touch history on every tick just to
    catch this.

    Reads the row FRESH (not a snapshot a caller up the stack might be
    holding) so this cannot race a concurrent sweep tick into a stale
    write. Only reactivates a cliente the SWEEP put to sleep
    (`arquivado_em IS NULL`) — a MANUALLY archived cliente
    (`arquivado_em IS NOT NULL`) is a deliberate human decision this
    function must never override; see this module's / `clientes_
    inactivity_service.py`'s state table for the full
    ativo/inativo_em/arquivado_em matrix."""
    rows = (
        _t(client, "clientes")
        .select("ativo,arquivado_em")
        .eq("id", cliente_id)
        .eq("org_id", str(org_id))
        .execute()
    ).data or []
    if not rows:
        return
    current = rows[0]
    if current.get("ativo") or current.get("arquivado_em") is not None:
        return  # already active, or a manual archive — not this function's call
    _t(client, "clientes").update({
        "ativo": True,
        "inativo_em": None,
        "inativo_threshold_dias": None,
        "reativado_em": _now(),
        "updated_at": _now(),
    }).eq("id", cliente_id).eq("org_id", str(org_id)).execute()
    report.clientes_reactivated += 1


def _recompute_span(client: Any, org_id: UUID, cliente_id: str) -> None:
    rows = (
        _t(client, "cliente_touches")
        .select("ocorreu_em")
        .eq("cliente_id", cliente_id)
        .execute()
    ).data or []
    if not rows:
        return
    primeiro, ultimo = ident.span([r["ocorreu_em"] for r in rows])
    _t(client, "clientes").update(
        {"primeiro_contato_em": primeiro, "ultimo_contato_em": ultimo, "updated_at": _now()}
    ).eq("id", cliente_id).eq("org_id", str(org_id)).execute()


def _record_merge(
    client: Any,
    org_id: UUID,
    *,
    cliente_id_sobrevivente: str,
    nome_absorvido: Optional[str],
    chave_canonica_absorvido: Optional[str],
    chave_tipo_absorvido: Optional[str],
    identidade_incerta_absorvido: bool,
    motivo: str,
    automatico: bool,
    members: list[SourceRow],
    report: BackfillReport,
    dry_run: bool,
) -> None:
    row = {
        "id": str(uuid4()),
        "org_id": str(org_id),
        "cliente_id_sobrevivente": cliente_id_sobrevivente,
        # Synthetic — no row was ever inserted for the losing cluster
        # (would collide with uq_sw_clientes_org_chave). See the migration
        # header + identidade_service's module docstring.
        "cliente_id_absorvido": str(uuid4()),
        "motivo": motivo,
        "automatico": automatico,
        "nome_absorvido": nome_absorvido,
        "chave_canonica_absorvido": chave_canonica_absorvido,
        "chave_tipo_absorvido": chave_tipo_absorvido,
        "identidade_incerta_absorvido": identidade_incerta_absorvido,
        "touches_movidos": [
            {"origem_tabela": r.origem_tabela, "origem_id": r.origem_id} for r in members
        ],
        "created_at": _now(),
    }
    report.merges_created += 1
    if dry_run:
        return
    _t(client, "cliente_merges").insert(row).execute()


def _repoint_atendimentos(client: Any, org_id: UUID, report: BackfillReport) -> None:
    # 🔴 MUST paginate. An unpaginated PostgREST select silently caps at 1 000
    # rows and reports success — it did exactly that on the live 2026-08-13
    # backfill, repointing 1 000 of 1 365 negociações and returning
    # `atendimentos_orphaned: []`, i.e. "clean". The 365 left with a NULL
    # cliente_id were invisible in the report. Note `touches` two lines below
    # already used `_select_all`: the helper existed, in this same function,
    # and one of the two queries simply did not use it.
    rows = _select_all(
        client,
        "atendimentos",
        org_id,
        columns="id,lead_id,meta_ads_lead_id,cliente_id",
    )

    touches = _select_all(
        client, "cliente_touches", org_id, columns="origem_tabela,origem_id,cliente_id"
    )
    by_origem = {(t["origem_tabela"], t["origem_id"]): t["cliente_id"] for t in touches}

    for n in rows:
        if n.get("cliente_id"):
            report.atendimentos_already_pointed += 1
            continue

        origem: Optional[tuple[str, str]] = None
        if n.get("lead_id"):
            origem = ("leads", str(n["lead_id"]))
        elif n.get("meta_ads_lead_id"):
            origem = ("meta_ads_leads", str(n["meta_ads_lead_id"]))

        cliente_id = by_origem.get(origem) if origem else None
        if cliente_id is None:
            report.atendimentos_orphaned.append(n["id"])
            continue

        _t(client, "atendimentos").update({"cliente_id": cliente_id}).eq(
            "id", n["id"]
        ).execute()
        report.atendimentos_repointed += 1


def _collapse_atendimentos(client: Any, org_id: UUID, report: BackfillReport) -> None:
    """P1.4 completion — collapse `atendimentos` rows that share a
    `cliente_id` into one Funil board card (roadmap `project-history/
    roadmaps/lead-card-hub-2026-08.md` §1: `spawn_funil_card_on_lead` +
    `spawn_funil_card_on_meta_lead` fire for the SAME Meta-sourced human,
    so one person gets two cards — 125 pairs measured, 100% forward rate).

    Mirrors migration `054`'s SQL survivor rule EXACTLY (same three-way
    order, same interpretation call), so the one-shot migration and this
    steady-state pass never disagree about which row wins:

      1. `status == 'aberta'` (open) beats any closed status — an open
         deal is never hidden behind a closed one, so it can never
         silently vanish from `obter_funil` (which only shows `aberta`
         cards);
      2. among rows of the same openness, the FURTHEST-ADVANCED STAGE
         wins, resolved from THIS org's own `pipeline_stages.posicao`
         for the `funil` pipeline — never a hardcoded slug, since stages
         are user-editable rows;
      3. tie-break: the oldest `created_at`;
      4. final tie-break: the lower `id`, so an identical timestamp still
         resolves deterministically.

    Only rows with `cliente_id IS NOT NULL AND substituida_por IS NULL`
    are candidates. A row already collapsed by a prior run therefore
    drops out of the grouping on the very next call — that is what makes
    this idempotent across the 6-hourly sweep, exactly like every other
    step in this module (see the module docstring's IDEMPOTENCY section).
    Nothing is ever deleted: a loser is marked (`substituida_por`,
    `colapsada_em`), never removed, so it stays reversible by nulling
    those two columns alone (D3's undo bar, applied here without a
    separate `cliente_merges`-shaped table because there is nothing to
    reconstruct — the row itself never stopped existing).
    """
    rows = _select_all(
        client,
        "atendimentos",
        org_id,
        columns="id,cliente_id,etapa_id,status,created_at,substituida_por",
    )
    stage_rows = _select_all_where(
        client, "pipeline_stages", org_id, {"pipeline": "funil"},
        columns="id,posicao",
    )
    posicao_by_etapa = {s["id"]: s.get("posicao", -1) for s in stage_rows}

    groups: dict[str, list[dict]] = {}
    for n in rows:
        if not n.get("cliente_id") or n.get("substituida_por"):
            continue
        groups.setdefault(n["cliente_id"], []).append(n)

    def _sort_key(n: dict) -> tuple:
        aberta_first = 0 if n.get("status") == "aberta" else 1
        posicao_desc = -posicao_by_etapa.get(n.get("etapa_id"), -1)
        created = n.get("created_at") or ""
        return (aberta_first, posicao_desc, created, str(n["id"]))

    for cliente_id, group in groups.items():
        if len(group) < 2:
            continue
        ordered = sorted(group, key=_sort_key)
        survivor = ordered[0]
        for loser in ordered[1:]:
            _t(client, "atendimentos").update({
                "substituida_por": survivor["id"],
                "colapsada_em": _now(),
            }).eq("id", loser["id"]).execute()
            report.atendimentos_collapsed += 1


# ─── merge / undo (also used by Slice B's review router) ────────────────


def _require_cliente(client: Any, org_id: UUID, cliente_id: UUID) -> dict:
    resp = (
        _t(client, "clientes")
        .select("*")
        .eq("id", str(cliente_id))
        .eq("org_id", str(org_id))
        .execute()
    )
    rows = resp.data or []
    if not rows:
        raise ClienteNotFound(f"cliente {cliente_id} not found for org {org_id}")
    return rows[0]


#: Every OTHER table (besides `cliente_touches`, handled inline by
#: `merge_clientes` itself since before this) that FKs `clientes(id) ON
#: DELETE CASCADE` — see migrations 048/056/057/067/073/083. `merge_clientes`
#: used to delete the absorbed row with NONE of these repointed, which was
#: safe for its original, lead-identity-only callers (an `identidade_incerta`
#: cliente is a fresh, just-backfilled lead — it has never had a checklist
#: tick, a note, a tag or a deal party attached to it yet). It stopped being
#: safe the day a review group could ALSO be two card_hub deal parties
#: matched by CPF (2026-09-28): those rows routinely DO have real
#: `atendimento_partes`/`cliente_documentos`/checklist history, and a bare
#: DELETE would have let the CASCADE silently erase every one of them —
#: including the signed contract that is the entire reason two deals turned
#: out to be the same person.
#:
#: `cliente_documentos` is NEVER de-duplicated here — LGPD retention means a
#: document is repointed or it stays exactly where it is, but it is never
#: dropped as a "duplicate". Every other table below de-dupes on its OWN real
#: uniqueness constraint (never on cliente_id alone), so a genuine duplicate
#: fact (the same tag, the same checklist tick, the same deal party) collapses
#: instead of raising a constraint violation mid-merge, while distinct facts
#: (two different comments, two different reminders) both survive under the
#: survivor.
def _repoint_cliente_scoped_tables(
    client: Any,
    org_id: UUID,
    *,
    cliente_id_absorvido: UUID,
    cliente_id_sobrevivente: UUID,
) -> None:
    a, s = str(cliente_id_absorvido), str(cliente_id_sobrevivente)

    # atendimento_partes — uq_sw_atendimento_partes_pessoa is UNIQUE
    # (atendimento_id, cliente_id), migration 073/098. A collision here means
    # the survivor is ALREADY a party to that exact atendimento (under
    # either side) — the absorbed row is a pure duplicate fact and is
    # dropped, never the atendimento_partes row itself losing its cliente.
    partes = (
        _t(client, "atendimento_partes").select("id,atendimento_id")
        .eq("cliente_id", a).execute()
    ).data or []
    existing_atendimentos = {
        r["atendimento_id"]
        for r in (
            _t(client, "atendimento_partes").select("atendimento_id")
            .eq("cliente_id", s).execute()
        ).data or []
    }
    for row in partes:
        if row["atendimento_id"] in existing_atendimentos:
            _t(client, "atendimento_partes").delete().eq("id", row["id"]).execute()
        else:
            _t(client, "atendimento_partes").update({"cliente_id": s}).eq(
                "id", row["id"]
            ).execute()
            existing_atendimentos.add(row["atendimento_id"])

    # atendimentos.cliente_id — the buyer-side titular (migration 073). No
    # uniqueness constraint: one cliente can already titular several
    # atendimentos (that is the whole point of the multi-deal view), so this
    # is an unconditional repoint.
    _t(client, "atendimentos").update({"cliente_id": s}).eq("cliente_id", a).eq(
        "org_id", str(org_id)
    ).execute()

    # imovel_proprietarios (183) / proprietario_cadastro (439) — both CASCADE
    # with the absorbed cliente, so without this a merge silently lost who
    # owns the imóvel. A row the survivor already has stays the survivor's.
    donos = (
        _t(client, "imovel_proprietarios").select("id,codigo,deleted_at")
        .eq("cliente_id", a).execute()
    ).data or []
    if donos:
        ja_dono = {
            r["codigo"]
            for r in (
                _t(client, "imovel_proprietarios").select("codigo,deleted_at")
                .eq("cliente_id", s).execute()
            ).data or []
            if r.get("deleted_at") is None
        }
        for row in donos:
            if row.get("deleted_at") is None and row["codigo"] not in ja_dono:
                _t(client, "imovel_proprietarios").update({"cliente_id": s}).eq(
                    "id", row["id"]
                ).execute()
                ja_dono.add(row["codigo"])
    if not (
        _t(client, "proprietario_cadastro").select("id").eq("cliente_id", s)
        .limit(1).execute()
    ).data:
        _t(client, "proprietario_cadastro").update({"cliente_id": s}).eq(
            "cliente_id", a
        ).eq("org_id", str(org_id)).execute()

    # leads.cliente_id (migration 433) — the lead's person. The atendimento
    # repoint above already moves every lead whose person is unambiguous
    # (trigger `trg_leads_cliente_do_atendimento`); this also moves a lead
    # that points at the absorbed person but whose atendimentos are
    # ambiguous, so the absorbed row's delete never nulls a real link.
    _t(client, "leads").update({"cliente_id": s}).eq("cliente_id", a).eq(
        "org_id", str(org_id)
    ).execute()

    # cliente_notas — uq_sw_cliente_notas_one_descricao is a PARTIAL unique
    # index on (cliente_id) WHERE tipo='descricao' AND deleted_at IS NULL
    # (migration 056). Only a live 'descricao' can collide; every
    # 'comentario' always survives untouched — dropping authored comment
    # text is never an option.
    notas = (
        _t(client, "cliente_notas").select("id,tipo,deleted_at")
        .eq("cliente_id", a).execute()
    ).data or []
    survivor_tem_descricao = any(
        r.get("tipo") == "descricao" and r.get("deleted_at") is None
        for r in (
            _t(client, "cliente_notas").select("tipo,deleted_at")
            .eq("cliente_id", s).execute()
        ).data or []
    )
    for row in notas:
        colide = (
            row.get("tipo") == "descricao"
            and row.get("deleted_at") is None
            and survivor_tem_descricao
        )
        if colide:
            # Keep the survivor's own descricao; fold this one in as a
            # comentario instead of destroying the text.
            _t(client, "cliente_notas").update(
                {"cliente_id": s, "tipo": "comentario"}
            ).eq("id", row["id"]).execute()
        else:
            _t(client, "cliente_notas").update({"cliente_id": s}).eq(
                "id", row["id"]
            ).execute()

    # cliente_tag_links — PRIMARY KEY (cliente_id, tag_id), migration 056.
    # Same tag on both people is a duplicate fact, not two facts.
    links = (
        _t(client, "cliente_tag_links").select("tag_id").eq("cliente_id", a).execute()
    ).data or []
    existing_tags = {
        r["tag_id"]
        for r in (
            _t(client, "cliente_tag_links").select("tag_id").eq("cliente_id", s).execute()
        ).data or []
    }
    for row in links:
        if row["tag_id"] in existing_tags:
            _t(client, "cliente_tag_links").delete().eq("cliente_id", a).eq(
                "tag_id", row["tag_id"]
            ).execute()
        else:
            _t(client, "cliente_tag_links").update({"cliente_id": s}).eq(
                "cliente_id", a
            ).eq("tag_id", row["tag_id"]).execute()

    # cliente_membros — PRIMARY KEY (cliente_id, lead_corretor_id), migration
    # 056. Same assignment on both people is a duplicate fact.
    membros = (
        _t(client, "cliente_membros").select("lead_corretor_id")
        .eq("cliente_id", a).execute()
    ).data or []
    existing_membros = {
        r["lead_corretor_id"]
        for r in (
            _t(client, "cliente_membros").select("lead_corretor_id")
            .eq("cliente_id", s).execute()
        ).data or []
    }
    for row in membros:
        if row["lead_corretor_id"] in existing_membros:
            _t(client, "cliente_membros").delete().eq("cliente_id", a).eq(
                "lead_corretor_id", row["lead_corretor_id"]
            ).execute()
        else:
            _t(client, "cliente_membros").update({"cliente_id": s}).eq(
                "cliente_id", a
            ).eq("lead_corretor_id", row["lead_corretor_id"]).execute()

    # cliente_documento_checklist — UNIQUE (cliente_id, item_key), migration
    # 067. `concluido_manual` is a tri-state human OVERRIDE (migration 068:
    # NULL = derive from the cliente record, true/false = a person forced
    # it) — never the plain boolean the column name used to hold. Same item
    # ticked on both people collapses to one row; an existing non-NULL
    # override always wins over NULL (a decision outranks "no opinion"),
    # and the absorbed row's own override is carried onto the survivor when
    # the survivor had none.
    itens = (
        _t(client, "cliente_documento_checklist")
        .select("id,item_key,concluido_manual").eq("cliente_id", a).execute()
    ).data or []
    existing_itens = {
        r["item_key"]: r
        for r in (
            _t(client, "cliente_documento_checklist")
            .select("id,item_key,concluido_manual").eq("cliente_id", s).execute()
        ).data or []
    }
    for row in itens:
        existing = existing_itens.get(row["item_key"])
        if existing is None:
            _t(client, "cliente_documento_checklist").update({"cliente_id": s}).eq(
                "id", row["id"]
            ).execute()
        else:
            if row.get("concluido_manual") is not None and existing.get(
                "concluido_manual"
            ) is None:
                _t(client, "cliente_documento_checklist").update(
                    {"concluido_manual": row["concluido_manual"]}
                ).eq("id", existing["id"]).execute()
            _t(client, "cliente_documento_checklist").delete().eq(
                "id", row["id"]
            ).execute()

    # cliente_lembretes / cliente_checklists / cliente_checklist_extras /
    # cliente_documentos — no uniqueness constraint keyed on cliente_id, so
    # an unconditional repoint, nothing to de-dup, nothing ever dropped.
    # `cliente_documentos` in particular NEVER loses a row here — LGPD
    # retention (see the module-level comment above this function).
    for table_name in (
        "cliente_lembretes",
        "cliente_checklists",
        "cliente_documentos",
        "cliente_checklist_extras",
    ):
        _t(client, table_name).update({"cliente_id": s}).eq("cliente_id", a).execute()


def merge_clientes(
    client: Any,
    org_id: UUID,
    *,
    cliente_id_sobrevivente: UUID,
    cliente_id_absorvido: UUID,
    motivo: str,
    automatico: bool = False,
) -> str:
    """Fold `cliente_id_absorvido` into `cliente_id_sobrevivente`: move
    every touch AND every other table that FKs the absorbed cliente
    (`_repoint_cliente_scoped_tables` — deal parties, the buyer-side
    titular, documents, notes, tags, checklists), snapshot the absorbed row
    into `cliente_merges` (D3), delete the absorbed row, recompute the
    survivor's span. Returns the new `cliente_merges.id`.

    This is for merging two rows that BOTH already exist as real
    `clientes` rows — the shape `POST /api/clientes/revisao/{grupo}/merge`
    (and `POST /api/clientes/revisao-cpf/{grupo}/merge`) needs, `automatico=
    False`. The backfill's own automatic C2/C3 folding does NOT call this:
    it never inserts the losing cluster as a real row in the first place
    (see `_record_merge`).
    """
    absorbed = _require_cliente(client, org_id, cliente_id_absorvido)
    _require_cliente(client, org_id, cliente_id_sobrevivente)

    touches = (
        _t(client, "cliente_touches")
        .select("origem_tabela,origem_id")
        .eq("cliente_id", str(cliente_id_absorvido))
        .execute()
    ).data or []

    _t(client, "cliente_touches").update(
        {"cliente_id": str(cliente_id_sobrevivente)}
    ).eq("cliente_id", str(cliente_id_absorvido)).execute()

    _repoint_cliente_scoped_tables(
        client,
        org_id,
        cliente_id_absorvido=cliente_id_absorvido,
        cliente_id_sobrevivente=cliente_id_sobrevivente,
    )

    try:
        chat_cliente_link.reapontar_chats(
            client, org_id, cliente_id_absorvido, cliente_id_sobrevivente
        )
    except Exception:
        logger.warning("clientes: could not repoint whatsapp chats on merge", exc_info=True)

    merge_id = str(uuid4())
    _t(client, "cliente_merges").insert(
        {
            "id": merge_id,
            "org_id": str(org_id),
            "cliente_id_sobrevivente": str(cliente_id_sobrevivente),
            "cliente_id_absorvido": str(cliente_id_absorvido),
            "motivo": motivo,
            "automatico": automatico,
            "nome_absorvido": absorbed.get("nome"),
            "chave_canonica_absorvido": absorbed.get("chave_canonica"),
            "chave_tipo_absorvido": absorbed.get("chave_tipo"),
            "identidade_incerta_absorvido": bool(absorbed.get("identidade_incerta")),
            "touches_movidos": [
                {"origem_tabela": t["origem_tabela"], "origem_id": t["origem_id"]}
                for t in touches
            ],
            "created_at": _now(),
        }
    ).execute()

    _t(client, "clientes").delete().eq("id", str(cliente_id_absorvido)).eq(
        "org_id", str(org_id)
    ).execute()

    _recompute_span(client, org_id, str(cliente_id_sobrevivente))
    return merge_id


def undo_merge(client: Any, org_id: UUID, merge_id: UUID) -> str:
    """Reverse a merge USING ONLY `cliente_merges` (D3) — recreates a new
    cliente from the absorbed snapshot, moves back exactly the touches
    `touches_movidos` names, marks the merge undone. Returns the new
    cliente's id (deliberately a NEW id, not the original
    `cliente_id_absorvido` — see that column's `COMMENT ON COLUMN` in the
    migration)."""
    resp = (
        _t(client, "cliente_merges")
        .select("*")
        .eq("id", str(merge_id))
        .eq("org_id", str(org_id))
        .execute()
    )
    rows = resp.data or []
    if not rows:
        raise MergeNotFound(f"cliente_merges {merge_id} not found for org {org_id}")
    merge = rows[0]
    if merge.get("desfeito_em"):
        raise MergeAlreadyUndone(f"cliente_merges {merge_id} was already undone")

    new_id = str(uuid4())
    _t(client, "clientes").insert(
        {
            "id": new_id,
            "org_id": str(org_id),
            "nome": merge.get("nome_absorvido"),
            "chave_canonica": merge.get("chave_canonica_absorvido"),
            "chave_tipo": merge.get("chave_tipo_absorvido"),
            "identidade_incerta": bool(merge.get("identidade_incerta_absorvido")),
            "ativo": True,
            "created_at": _now(),
        }
    ).execute()

    for pair in merge.get("touches_movidos") or []:
        _t(client, "cliente_touches").update({"cliente_id": new_id}).eq(
            "origem_tabela", pair["origem_tabela"]
        ).eq("origem_id", pair["origem_id"]).execute()

    _t(client, "cliente_merges").update({"desfeito_em": _now()}).eq(
        "id", str(merge_id)
    ).execute()

    _recompute_span(client, org_id, new_id)
    _recompute_span(client, org_id, merge["cliente_id_sobrevivente"])
    return new_id


# ─── read surface (Slice B builds routers on top of these) ──────────────

#: `GET /api/clientes?q=` columns — nome, celular, email (+ the document-number
#: key `documentos_chave`, `_ids_matching_termo`) (leads-novo-lead
#: 2026-09-24). Used to be `nome` alone: the board search and the
#: Base-de-Leads "Novo lead" cliente picker both need to find "Fernando" by
#: typing his phone or his e-mail just as much as his name — a lead/atendimento
#: operator routinely has a phone number typed into WhatsApp and nothing else.
_CLIENTES_SEARCH_COLS = ("nome", "celular", "email")


def _ids_matching_termo(client: Any, org_id: UUID, termo: str) -> set[str]:
    """Every `clientes.id` whose `nome`, `celular` or `email` ILIKE-matches
    `termo` — one query per column, unioned in Python.

    🔴 NOT a single `.or_(...)` expression across the three columns.
    `imovel_hub.busca_service`'s module header documents why (same mock,
    same trap): `MockRequestBuilder.or_()` (`noctusai_lib/testing/mocks.py`)
    records a synthetic MATCH-ALL predicate rather than actually filtering,
    so an `.or_()`-based search would pass every test (it "finds" everything)
    and silently return the wrong, unfiltered set in production — the first
    honest signal would be an operator reporting the picker offers the whole
    client base. Per-column `ilike` evaluates identically in both worlds,
    exactly like `busca_service._ilike_rows`.

    NOC-REMEDIATE[clientes-busca-accent-fold]: case-insensitive (Postgres
    ILIKE) but not accent-insensitive — typing "fernicio" will not match a
    stored "Fernício". `imovel_hub.busca_service` carries the identical gap
    (`NOC-REMEDIATE[imovel-busca-accent-fold]`); this is N=2 for the same
    class (a DB-side `unaccent()`-derived generated column), triaged per the
    DRY N=2 rule rather than formalized here — batch both when a third
    surface needs it. — 2026-09-24
    """
    ids: set[str] = set()
    for coluna in _CLIENTES_SEARCH_COLS:
        rows = (
            _t(client, "clientes")
            .select("id")
            .eq("org_id", str(org_id))
            .ilike(coluna, f"%{termo}%")
            .limit(_PAGE)
            .execute()
        ).data or []
        ids.update(str(r["id"]) for r in rows if r.get("id"))
    # Document numbers (owner rule 2026-10-01, `canonical-identifiers`): the
    # number a card RENDERS (`412.954.238-98`), a bare one and a fragment
    # (`412954`) all find the cliente. The needle is keyed the way the
    # database keys the haystack (`clientes.documentos_chave`, maintained by
    # trigger — migration 187) and the match is STRICTLY ADDITIVE to the
    # passes above. Floored at `CHAVE_BUSCA_MIN` and digit-bearing, so a name
    # fragment never scans the key column.
    for chave in idf.chaves_do_needle(termo):
        rows = (
            _t(client, "clientes")
            .select("id")
            .eq("org_id", str(org_id))
            .ilike("documentos_chave", f"%{chave}%")
            .limit(_PAGE)
            .execute()
        ).data or []
        ids.update(str(r["id"]) for r in rows if r.get("id"))
    return ids


def list_clientes(
    client: Any,
    org_id: UUID,
    *,
    ativo: Optional[bool] = True,
    q: Optional[str] = None,
    page: int = 1,
    page_size: int = 24,
) -> dict:
    """Board list (§5 `GET /api/clientes`). Default active-only (D4).
    `corretor_id` filtering is NOT implemented here — a cliente has no
    direct corretor column (it is decoupled from a single lead's
    corretor by design); resolving it needs a join through
    `cliente_touches` -> `leads.corretor_id` that is a routing/query
    decision, not a resolution-engine one. Flagged for Slice B, not
    built here (see the Slice A delivery note).

    `q` matches `nome` OR `celular` OR `email` (`_ids_matching_termo`) — a
    live typeahead (the "Novo lead" cliente picker) is typed a phone number
    at least as often as a name."""
    query = _t(client, "clientes").select("*", count="exact").eq("org_id", str(org_id))
    if ativo is not None:
        query = query.eq("ativo", ativo)
    if q:
        termo = q.strip()
        matching_ids = _ids_matching_termo(client, org_id, termo) if termo else set()
        if not matching_ids:
            return {"items": [], "total": 0, "page": page, "pages": 1}
        query = query.in_("id", sorted(matching_ids))

    start = max(0, (page - 1) * page_size)
    result = (
        query.order("ultimo_contato_em", desc=True)
        .range(start, start + page_size - 1)
        .execute()
    )
    rows = result.data or []
    total = getattr(result, "count", None)
    total = len(rows) if total is None else total
    pages = max(1, (total + page_size - 1) // page_size)
    return {"items": rows, "total": total, "page": page, "pages": pages}


def get_cliente(client: Any, org_id: UUID, cliente_id: UUID) -> Optional[dict]:
    try:
        return _require_cliente(client, org_id, cliente_id)
    except ClienteNotFound:
        return None


def get_touches(
    client: Any, org_id: UUID, cliente_id: UUID, *, page: int = 1, page_size: int = 50
) -> dict:
    """The timeline feed (§5 `GET /api/clientes/{id}/touches`), chronological."""
    query = (
        _t(client, "cliente_touches")
        .select("*", count="exact")
        .eq("org_id", str(org_id))
        .eq("cliente_id", str(cliente_id))
    )
    start = max(0, (page - 1) * page_size)
    result = query.order("ocorreu_em", desc=True).range(start, start + page_size - 1).execute()
    rows = result.data or []
    total = getattr(result, "count", None)
    total = len(rows) if total is None else total
    pages = max(1, (total + page_size - 1) // page_size)
    return {"items": rows, "total": total, "page": page, "pages": pages}


# ─── A human edit of a DOCUMENT-sourced value (the reverse of migration 138) ─
#
# 138 built the admin-adjudication queue for the OTHER direction: an
# extraction disagreeing with a value already on `clientes`. The owner's
# provenance directive (2026-09-19), quoted verbatim in this dispatch's
# brief, closes the gap on THIS side too: "humans input data, extracted from
# official files are the truth. if a robot input a data, then a human edits
# an extracted-data, human overwrites with admin confirmation and logs for
# history and rollback."
#
# So: a human PATCH touching a field whose CURRENT value came from a
# document (`<campo>_origem` neither NULL nor `'manual'`) never silently
# overwrites it. An org admin/owner's edit applies immediately — they ARE
# the confirmation — but still gets logged to `cliente_campo_conflitos` with
# `status='aceito'`, pre-decided, so `valor_anterior` survives as the way
# back exactly like an accepted extraction conflict does. Anyone else's edit
# is held back (removed from the write payload — the document value keeps
# prevailing) and opens a `status='pendente'` row for an admin to decide via
# the EXISTING `PUT /conflitos/{id}/decidir` route
# (`identidade_extracao_service.resolver_conflito`, unchanged: it is already
# generic over which `campo` and which `origem_proposto` it is deciding).
#
# 🔴 Deliberately NOT importing `identidade_extracao_service` to reuse its
# `_registrar_conflito` — that module imports `app.modules.card_hub.services`,
# which imports THIS module (`clientes_service`), so the reverse import here
# would be circular. The insert shape below is intentionally the same few
# columns, kept in sync by hand (both write the same `cliente_campo_
# conflitos` table `resolver_conflito` reads generically).
CONFLITOS_TABLE = "cliente_campo_conflitos"

#: Every identity/qualificação field a document extractor can also write —
#: `identidade_extracao_service.CAMPOS`' item_keys, plus `nome_oficial`
#: (071, now also human-editable — see migration 148's note on why it was
#: "never written by hand" before this dispatch). Migration 153 added
#: `rg_orgao_expedidor` (its own provenance now, no longer riding with `rg`)
#: and `profissao` (whose quintet 137 already had but which was missing
#: here, so a hand edit never stamped `'manual'`).
_CAMPOS_COM_ORIGEM: tuple[str, ...] = (
    "nome_oficial", "cpf", "rg", "rg_orgao_expedidor", "data_nascimento", "genero",
    "estado_civil", "regime_bens", "data_casamento", "nacionalidade", "profissao",
    # Migration 193 — the pacto antenupcial citation (each with its quintet).
    "pacto_antenupcial_data", "pacto_antenupcial_tabelionato",
    "pacto_antenupcial_livro", "pacto_antenupcial_folha",
    # Migration 238 — the ficha cadastral's e-mail (quintet).
    "email",
    # Migrations 167 / 296 — filiação and naturalidade (quintets), read off
    # identity documents / certidões and hand-editable.
    "nome_mae", "nome_pai", "naturalidade",
)

#: Migration 153 — fields whose provenance quintet covers a GROUP of columns.
#: `campo` is the `cliente_campo_conflitos.campo` the group uses (the same
#: constants `identidade_extracao_service` writes); `prefixo` names the
#: `<prefixo>_origem/_documento_id/_em` columns; `colunas` are the members.
#: A human edit of any member is gated and stamped as the whole group.
_GRUPOS_COM_ORIGEM: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    (
        "endereco",
        "endereco",
        (
            "endereco_cep", "endereco_logradouro", "endereco_numero",
            "endereco_complemento", "endereco_bairro", "endereco_cidade",
            "endereco_uf",
        ),
    ),
    ("conjuge_cliente_id", "conjuge", ("conjuge_cliente_id",)),
)


def _valor_grupo(row: dict, colunas: tuple[str, ...]) -> Optional[str]:
    """A group's value as the TEXT a conflict row holds: the bare value for a
    one-column group, JSON of the parts otherwise (what
    `identidade_extracao_service.resolver_conflito` parses back). None when
    every member is empty."""
    if all(not row.get(c) for c in colunas):
        return None
    if len(colunas) == 1:
        return str(row.get(colunas[0]))
    return json.dumps(
        {c.removeprefix("endereco_"): row.get(c) for c in colunas}, ensure_ascii=False
    )


def _conflito_pendente_existente(
    client: Any, org_id: UUID, cliente_id: UUID, campo: str
) -> bool:
    rows = (
        _t(client, CONFLITOS_TABLE)
        .select("id")
        .eq("org_id", str(org_id))
        .eq("cliente_id", str(cliente_id))
        .eq("campo", campo)
        .eq("status", "pendente")
        .limit(1)
        .execute()
    ).data or []
    return bool(rows)


def _abrir_conflito_edicao_manual(
    client: Any,
    org_id: UUID,
    cliente_id: UUID,
    campo: str,
    *,
    valor_anterior: Any,
    origem_anterior: Optional[str],
    valor_proposto: Any,
) -> None:
    """A non-admin's edit of a document-sourced field — held back from
    `clientes`, opened as a `pendente` conflict instead. Mirrors
    `identidade_extracao_service._registrar_conflito`'s own dedupe: skip the
    insert (and the doomed second row the partial UNIQUE index would refuse
    anyway) when a pending conflict for this (cliente, campo) already
    exists — a second PATCH attempt while the first is still awaiting a
    decision is not a second conflict."""
    if _conflito_pendente_existente(client, org_id, cliente_id, campo):
        return
    _t(client, CONFLITOS_TABLE).insert(
        {
            "id": str(uuid4()),
            "org_id": str(org_id),
            "cliente_id": str(cliente_id),
            "campo": campo,
            "valor_anterior": valor_anterior,
            "origem_anterior": origem_anterior,
            "valor_proposto": valor_proposto,
            "origem_proposto": "manual",
            "confianca_proposta": None,
            "fonte_tabela": None,
            "fonte_id": None,
            "status": "pendente",
            "notificado_em": None,
            "decidido_por": None,
            "decidido_em": None,
            "created_at": _now(),
        }
    ).execute()


def _superseder_conflitos_pendentes(
    client: Any,
    org_id: UUID,
    cliente_id: UUID,
    campo: str,
    *,
    decidido_por: Optional[Any],
) -> None:
    """An admin's DIRECT edit of `campo` makes any pre-existing `pendente`
    conflict on that SAME (cliente, campo) stale — it proposed overwriting
    a document value that no longer exists (the admin just overwrote it a
    different way). Left alone, that row would keep sitting in the admin
    queue offering a decision about a value the record has already moved
    past. Closed as `rejeitado` (the admin's own edit is what happened
    instead, captured in its OWN fresh `aceito` row by the caller) rather
    than silently deleted — the record that a conflict was once open here
    stays auditable, same posture every other decided row gets."""
    now = _now()
    pendentes = (
        _t(client, CONFLITOS_TABLE)
        .select("id")
        .eq("org_id", str(org_id))
        .eq("cliente_id", str(cliente_id))
        .eq("campo", campo)
        .eq("status", "pendente")
        .execute()
    ).data or []
    for row in pendentes:
        _t(client, CONFLITOS_TABLE).update(
            {
                "status": "rejeitado",
                "decidido_por": str(decidido_por) if decidido_por else None,
                "decidido_em": now,
            }
        ).eq("id", row["id"]).execute()


def _registrar_edicao_manual_confirmada(
    client: Any,
    org_id: UUID,
    cliente_id: UUID,
    campo: str,
    *,
    valor_anterior: Any,
    origem_anterior: Optional[str],
    valor_proposto: Any,
    decidido_por: Optional[Any],
) -> None:
    """An admin/owner's edit of a document-sourced field — applied
    immediately (the caller has already written `valor_proposto` to
    `clientes` in the SAME PATCH), logged here PRE-DECIDED (`status=
    'aceito'`, `decidido_por` the admin themselves) so `valor_anterior`
    survives as the history/rollback record the owner's directive asks
    for. ALSO closes out (`_superseder_conflitos_pendentes`) any stale
    `pendente` row this same edit makes moot — see that function's
    docstring."""
    _superseder_conflitos_pendentes(
        client, org_id, cliente_id, campo, decidido_por=decidido_por
    )
    now = _now()
    _t(client, CONFLITOS_TABLE).insert(
        {
            "id": str(uuid4()),
            "org_id": str(org_id),
            "cliente_id": str(cliente_id),
            "campo": campo,
            "valor_anterior": valor_anterior,
            "origem_anterior": origem_anterior,
            "valor_proposto": valor_proposto,
            "origem_proposto": "manual",
            "confianca_proposta": None,
            "fonte_tabela": None,
            "fonte_id": None,
            "status": "aceito",
            "notificado_em": None,
            "decidido_por": str(decidido_por) if decidido_por else None,
            "decidido_em": now,
            "created_at": now,
        }
    ).execute()


def clientes_por_cpf(client: Any, org_id: UUID, cpfs: Any) -> list[dict]:
    """Every cliente of this org holding one of `cpfs`, oldest first.

    Exact on the canonical key `chave_busca_documento('cpf', cpf)` via the
    `clientes_por_cpf` SQL function (migrations 185 + 187) — any punctuation
    on either side. The ONE CPF lookup: `partes_service` and
    `qualificacao_service` both call it instead of each approximating the
    match PostgREST cannot express.
    """
    chaves = sorted({k for k in (idf.chave("cpf", c) for c in cpfs if c) if k})
    if not chaves:
        return []
    resp = client.rpc("clientes_por_cpf", {"p_org_id": str(org_id), "p_cpfs": chaves}).execute()
    return list(resp.data or [])


def registrar_cpf_divergente(
    client: Any, org_id: UUID, cliente_id: UUID, cpf_proposto: str
) -> bool:
    """A typed CPF that disagrees with the one on file is never written over
    it — it opens a `pendente` conflict for admin adjudication (the manual-edit
    mechanism). Returns whether a conflict was opened (False: nothing on file,
    or the same CPF)."""
    atual = _require_cliente(client, org_id, cliente_id)
    registrado = atual.get("cpf")
    if not registrado or idf.iguais("cpf", registrado, cpf_proposto):
        return False
    _abrir_conflito_edicao_manual(
        client, org_id, cliente_id, "cpf",
        valor_anterior=registrado,
        origem_anterior=atual.get("cpf_origem"),
        valor_proposto=idf.canonico_ou_bruto("cpf", cpf_proposto),
    )
    return True


def _canonizar_identificadores(payload: dict, atual: Optional[dict]) -> dict:
    """The identifier columns of a manual PATCH in canonical form — only the
    ones the PATCH carries, only when they CHANGE (a value that does not fit
    its type is left exactly as typed). A value that is a valid identifier of
    ANOTHER type (a CPF typed into the RG box, bar the CIN case where it is
    the holder's own CPF) is refused with a message naming the field."""
    atual = atual or {}
    cpf_proprio = next(
        (
            c for c in (payload.get("cpf"), atual.get("cpf"))
            if c and ident.normalizar_cpf(c)
        ),
        None,
    )
    uf = idf.uf_do_orgao(
        payload["rg_orgao_expedidor"] if "rg_orgao_expedidor" in payload
        else atual.get("rg_orgao_expedidor")
    )
    saida: dict = {}
    for campo, tipo in (("cpf", "cpf"), ("rg", "rg"), ("endereco_cep", "cep")):
        bruto = payload.get(campo)
        if bruto is None or not str(bruto).strip():
            continue
        g = idf.para_gravar(
            tipo, bruto, uf=uf if tipo == "rg" else None, cpf_proprio=cpf_proprio
        )
        if g.rejeitado_por_tipo:
            raise ValidationError_(
                f"O valor informado é um {str(g.tipo_detectado).upper()} válido, "
                f"não um {tipo.upper()}.",
                field=campo,
            )
        if g.valor is not None and g.valor != bruto:
            saida[campo] = g.valor
    return saida


#: Identifier columns compared by their characters alone when deciding
#: "unchanged" — `W-573.678-Z` re-sent as `W573678Z` is the same value
#: re-typed, never an edit. (Not `idf.iguais`: that proves the same
#: IDENTIFIER, and an RG re-sent WITH its check digit is a real edit.)
_COLUNAS_IDENTIFICADOR = frozenset({"cpf", "rg", "endereco_cep"})


def _valor_inalterado(coluna: str, novo: Any, anterior: Any) -> bool:
    """Does a PATCH value merely RE-SEND what the record already holds?

    🔴 DEAL 876, 2026-10-12 02:39 (prod audit rows): saving the party form
    with nothing changed re-sent all seven identity fields, and every one —
    a CNH-read name/CPF/birthdate, a ficha-read RNE/órgão/profissão/e-mail —
    was restamped `_origem='manual'` (and logged as an admin "edit" whose
    `valor_anterior` equals `valor_proposto`). The values stayed right; their
    SOURCE was erased, so the contract scorecard counted six document reads
    as hand-typed and no later read could ever take the field over (a
    `manual` value is never touched). An unchanged value is not an edit: it
    keeps its provenance. Empty == empty; identifiers by their characters;
    everything else by its exact text (a case or accent change IS an edit)."""
    def vazio(v: Any) -> bool:
        return v is None or (isinstance(v, str) and not v.strip())

    if vazio(novo) or vazio(anterior):
        return vazio(novo) and vazio(anterior)
    if coluna in _COLUNAS_IDENTIFICADOR:
        def chars(v: Any) -> str:
            return "".join(ch for ch in str(v).upper() if ch.isalnum())

        return chars(novo) == chars(anterior)
    def texto(v: Any) -> str:
        return (v.isoformat() if hasattr(v, "isoformat") else str(v)).strip()

    return texto(novo) == texto(anterior)


def update_cliente(
    client: Any,
    org_id: UUID,
    cliente_id: UUID,
    *,
    acting_user_id: Optional[Any] = None,
    is_admin: bool = False,
    **updates: Any,
) -> dict:
    """PATCH (§5 `PATCH /api/clientes/{id}`) — nome, ativo/arquivado (D4).

    `reativado_em` / `inativo_threshold_dias` are server-derived-only (see
    `clientes_router.py::update_cliente_route`, which is the only caller
    that ever passes them) — never accepted from the request body itself;
    `ClientePatchBody` doesn't even declare them as fields.

    The identity fields (migrations 068 + 073) are editable here because
    editing them is how most of the document-checklist items get satisfied — the
    checklist derives from these columns, so a PATCH that fills one ticks it on
    the next read with nothing to notify.

    `data_nascimento_origem` is stamped `'manual'` alongside any hand-edited
    birthdate rather than being accepted from the body: origin describes HOW a
    value arrived, so letting a caller assert it would let a client claim a
    machine read was typed by a person, or the reverse. A manual value also
    outranks every later automatic extraction, which is only safe if the
    server is the one that decided it was manual.

    🔴 `acting_user_id` / `is_admin` (owner directive, 2026-09-19) — see the
    module comment above `_abrir_conflito_edicao_manual`. Every field in
    `_CAMPOS_COM_ORIGEM` whose CURRENT value came from a document is gated:
    an admin's edit applies immediately (still logged for history/rollback);
    anyone else's is held back and queued for admin adjudication through the
    existing `cliente_campo_conflitos` machinery. The RETURN dict always
    carries `pendente_confirmacao` — the list of item_keys THIS call deferred
    (empty when nothing was) — so a caller (the PATCH route, the frontend
    form) never has to guess whether a field it just sent actually landed.
    """
    allowed = {
        "nome", "ativo", "arquivado_em", "inativo_em",
        "reativado_em", "inativo_threshold_dias",
        # Identity substrate (068) — what the document checklist derives from.
        "nome_completo", "email", "data_nascimento", "genero",
        # 073 — the two the checklist grew, same rule.
        "celular", "profissao",
        # 097 — qualificação civil. `cpf`/`rg` are checklist items like the
        # above; the rest are not, and are editable for a different reason:
        # a contract cannot qualify a party without them, and nothing else
        # in this product collects them.
        "cpf", "rg", "rg_orgao_expedidor",
        "estado_civil", "regime_bens", "conjuge_cliente_id", "nacionalidade",
        "endereco_cep", "endereco_logradouro", "endereco_numero",
        "endereco_complemento", "endereco_bairro", "endereco_cidade",
        "endereco_uf",
        # 117 (contract F6) — the marriage celebration date. A checklist item
        # like data_nascimento/genero/cpf/rg above, on the same terms.
        "data_casamento",
        # 071, now human-editable (owner directive, 2026-09-19 — see
        # `_CAMPOS_COM_ORIGEM`'s comment). Gated exactly like every field
        # above: a document-sourced `nome_oficial` needs admin confirmation
        # to be hand-corrected.
        "nome_oficial",
        # 148 — the manual half of contract F6's [Q11] freshness check.
        # Never gated (see that migration's header): no extractor ever
        # writes this column, so there is no document value to protect.
        "certidao_estado_civil_emitida_em",
        # 193 — contract qualification. 🔴 `ClientePatchBody` accepted these
        # since 193 but they were missing HERE, so every save of the
        # "Qualificação para o contrato" form silently dropped them (found
        # 2026-10-04 adding 198 beside them).
        "identidade_tipo",
        "pacto_antenupcial_data", "pacto_antenupcial_tabelionato",
        "pacto_antenupcial_livro", "pacto_antenupcial_folha",
        # 198 — união estável beside the legal estado civil.
        "convive_uniao_estavel",
        # 167 / 296 — filiação and naturalidade (gated like every field above).
        "nome_mae", "nome_pai", "naturalidade",
    }
    payload = {k: v for k, v in updates.items() if k in allowed}
    # Canonical TOKENS only (never a display label) — the choke point every
    # caller shares, whatever its transport. Mirrors `updates` like the
    # identifier canonisation below, so a queued conflict proposes the token.
    for _campo_civil, _canon in (
        ("estado_civil", estado_civil_canonico),
        ("regime_bens", regime_bens_canonico),
    ):
        if _campo_civil in payload:
            try:
                payload[_campo_civil] = updates[_campo_civil] = _canon(payload[_campo_civil])
            except ValueError as exc:
                raise ValidationError_(str(exc), field=_campo_civil) from exc
    if not payload:
        return {**_require_cliente(client, org_id, cliente_id), "pendente_confirmacao": []}

    # Fetched once, up front, whenever the PATCH touches ANY field this
    # function must compare against its EXISTING value — the gate below, and
    # (since `rg`/`cpf` are both in `_CAMPOS_COM_ORIGEM`) the rg==cpf
    # collision guard that used to fetch this separately.
    atual: Optional[dict] = None
    colunas_de_grupo = {c for _campo, _pref, cols in _GRUPOS_COM_ORIGEM for c in cols}
    if payload.keys() & (set(_CAMPOS_COM_ORIGEM) | colunas_de_grupo):
        atual = _require_cliente(client, org_id, cliente_id)

    # CANONICAL ON WRITE (owner rule 2026-10-01, `canonical-identifiers`): a
    # typed CPF / RG / CEP that fits its type is stored punctuated. The
    # canonical value also becomes the PROPOSED value of any conflict this
    # edit queues (`_proposto` reads `updates`), so a human adjudicates the
    # same spelling the record will hold.
    canonizados = _canonizar_identificadores(payload, atual)
    for _campo_id, _valor_id in canonizados.items():
        payload[_campo_id] = _valor_id
        updates[_campo_id] = _valor_id

    # 🔴 A RE-SENT, UNCHANGED value is not an edit (`_valor_inalterado`):
    # dropped before the provenance gate/stamp below, so a form saved as-is
    # never turns a document's value into a `manual` one. A group is dropped
    # only when EVERY member it carries is unchanged — one real change still
    # stamps the whole group, as before.
    if atual is not None:
        for campo in _CAMPOS_COM_ORIGEM:
            if campo in payload and _valor_inalterado(campo, payload[campo], atual.get(campo)):
                del payload[campo]
        for _campo, _prefixo, colunas in _GRUPOS_COM_ORIGEM:
            tocadas = [c for c in colunas if c in payload]
            if tocadas and all(
                _valor_inalterado(c, payload[c], atual.get(c)) for c in tocadas
            ):
                for c in tocadas:
                    del payload[c]
        if not payload:
            return {**atual, "pendente_confirmacao": []}

    pendentes: list[str] = []
    aprovados_admin: list[tuple[str, Any, Optional[str]]] = []
    #: The proposed value of a deferred GROUP, as conflict TEXT.
    valores_grupo_propostos: dict[str, Optional[str]] = {}
    grupos = {campo: (prefixo, colunas) for campo, prefixo, colunas in _GRUPOS_COM_ORIGEM}

    def _anterior(campo: str) -> Any:
        assert atual is not None
        if campo in grupos:
            return _valor_grupo(atual, grupos[campo][1])
        return atual.get(campo)

    def _origem_anterior(campo: str) -> Optional[str]:
        assert atual is not None
        prefixo = grupos[campo][0] if campo in grupos else campo
        return atual.get(f"{prefixo}_origem")

    def _proposto(campo: str) -> Any:
        if campo in grupos:
            return valores_grupo_propostos.get(campo)
        return updates.get(campo)

    if atual is not None:
        for campo in _CAMPOS_COM_ORIGEM:
            if campo not in payload:
                continue
            valor_atual = atual.get(campo)
            origem_atual = atual.get(f"{campo}_origem")
            # a value brought from Vista is another system's typing, not a document: a person may correct it directly
            eh_documento = bool(valor_atual) and origem_atual not in (None, "manual", "vista")
            if not eh_documento:
                continue
            if is_admin:
                aprovados_admin.append((campo, valor_atual, origem_atual))
                continue
            # Não-admin: NUNCA sobrescreve silenciosamente — vira pendência,
            # e o valor do documento continua prevalecendo até uma decisão.
            pendentes.append(campo)
            del payload[campo]
            if campo == "rg" and "rg_orgao_expedidor" in payload:
                # The issuer belongs to the NUMBER: an issuer edit cannot land
                # while the RG it qualifies is held back (true whether or not
                # the issuer's own provenance — 153 — says it came from a
                # document).
                del payload["rg_orgao_expedidor"]

        # Groups (153): the same gate, over the group as a unit.
        for campo, prefixo, colunas in _GRUPOS_COM_ORIGEM:
            tocadas = [c for c in colunas if c in payload]
            if not tocadas:
                continue
            valor_atual = _valor_grupo(atual, colunas)
            origem_atual = atual.get(f"{prefixo}_origem")
            if valor_atual is None or origem_atual in (None, "manual", "vista"):
                continue
            if is_admin:
                aprovados_admin.append((campo, valor_atual, origem_atual))
                continue
            pendentes.append(campo)
            proposto = {**atual, **{c: payload[c] for c in tocadas}}
            valores_grupo_propostos[campo] = _valor_grupo(proposto, colunas)
            for c in tocadas:
                del payload[c]

    if not payload:
        # Every touched field was deferred to admin confirmation — nothing
        # left to write. `atual` is guaranteed non-None here (the loop above
        # only runs, and only defers, when it is).
        assert atual is not None
        for campo in pendentes:
            _abrir_conflito_edicao_manual(
                client, org_id, cliente_id, campo,
                valor_anterior=_anterior(campo),
                origem_anterior=_origem_anterior(campo),
                valor_proposto=_proposto(campo),
            )
        return {**atual, "pendente_confirmacao": pendentes}

    # 🔴 RG == CPF is NOT refused here (nor anywhere else in this codebase,
    # 2026-09-22). It used to be — a hard `ValidationError_` on a PATCH
    # leaving the pair holding the same eleven digits, the copy-paste bug
    # `rg.is_same_as_cpf` exists to catch. But the new Carteira de
    # Identidade Nacional (CIN) uses the CPF number AS the identity number
    # by design: contract 08 (a human-typed reference) qualifies "TAUANE
    # GONÇALVES DIAS ... RG 448.864.938-66-IIGDR-SP e inscrita no CPF/MF
    # 448.864.938-66" — the same eleven digits in both boxes, correctly. A
    # refusal here would make this product unable to save a real CIN
    # holder's identity. The contract-generation gate still surfaces the
    # collision — as an `av.avisa("RG_IGUAL_CPF", ...)` warning for the
    # operator to confirm against the document, never a `bloqueia` — see
    # `contrato_gerador.derivacao._partes`.
    #
    # Every field in `_CAMPOS_COM_ORIGEM` still present in `payload` (i.e.
    # NOT deferred above) is a value the server is about to write — stamp its
    # provenance quintet the SAME way for all nine: `_origem='manual'`
    # (or `None` when the caller is clearing the field back to empty —
    # clearing must clear the origin too, an origin pointing at a value that
    # no longer exists is a lie the extractor would then honour),
    # `_documento_id=None` (a human always types, never points at a
    # document) and `_em` the moment of the write. `confirmado_por`/
    # `confirmado_em` are untouched — those belong to `confirmar_sugestao`'s
    # "a human vouched for a machine read" flow, a different action from
    # "a human typed a value".
    for campo in _CAMPOS_COM_ORIGEM:
        if campo not in payload:
            continue
        valor = payload[campo]
        payload[f"{campo}_origem"] = "manual" if valor else None
        payload[f"{campo}_documento_id"] = None
        payload[f"{campo}_em"] = _now() if valor else None

    # Groups (153): stamped as a unit — `'manual'` when the group ends up
    # holding anything, NULL provenance when the edit cleared it entirely.
    for _campo, prefixo, colunas in _GRUPOS_COM_ORIGEM:
        if not any(c in payload for c in colunas):
            continue
        base = atual if atual is not None else {}
        final = {**base, **{c: payload[c] for c in colunas if c in payload}}
        preenchido = _valor_grupo(final, colunas) is not None
        payload[f"{prefixo}_origem"] = "manual" if preenchido else None
        payload[f"{prefixo}_documento_id"] = None
        payload[f"{prefixo}_em"] = _now() if preenchido else None
        if prefixo == "endereco" and "endereco_bairro" in payload:
            # Migration 194 — a hand-typed bairro is the group's own
            # ('manual'); a stale 'cep' bairro origin must not outlive it.
            payload["endereco_bairro_origem"] = None

    # 148 — the manual certidão-emission date. Same stamping shape as above,
    # minus `_documento_id`/`_confirmado_*`: that migration's column pair
    # has no such columns (no extractor ever writes it — see its header).
    if "certidao_estado_civil_emitida_em" in payload:
        valor = payload["certidao_estado_civil_emitida_em"]
        payload["certidao_estado_civil_emitida_em_origem"] = "manual" if valor else None
        payload["certidao_estado_civil_emitida_em_em"] = _now() if valor else None

    chave_nova = (
        _chave_do_celular(client, org_id, cliente_id, payload["celular"])
        if payload.get("celular")
        else None
    )
    if chave_nova:
        payload["chave_canonica"] = chave_nova
        payload["chave_tipo"] = "telefone"

    payload["updated_at"] = _now()
    resp = (
        _t(client, "clientes")
        .update(payload)
        .eq("id", str(cliente_id))
        .eq("org_id", str(org_id))
        .execute()
    )
    rows = resp.data or []
    if not rows:
        raise ClienteNotFound(f"cliente {cliente_id} not found for org {org_id}")
    resultado = rows[0]
    # Model-routing learning loop (migration 254): a value a human typed
    # settles every still-open machine reading of that field.
    from app.modules.card_hub import leitura_resultados

    for campo in _CAMPOS_COM_ORIGEM:
        if payload.get(campo) and campo in leitura_resultados.CAMPOS_DA_COLUNA:
            leitura_resultados.registrar_resolucao(
                client, org_id, cliente_id, campo,
                resolucao="edicao_manual", valor_final=payload[campo],
            )
    if chave_nova:
        _vincular_chats_best_effort(client, org_id, cliente_id, chave_nova)

    if payload.get("conjuge_cliente_id"):
        # The cônjuge link is written by this PATCH too — same consequence as
        # every other writer (`services.conjuge_vinculo`).
        from app.services.conjuge_vinculo import apos_vincular_conjuge

        apos_vincular_conjuge(client, org_id, cliente_id, payload["conjuge_cliente_id"])

    for campo in pendentes:
        assert atual is not None
        _abrir_conflito_edicao_manual(
            client, org_id, cliente_id, campo,
            valor_anterior=_anterior(campo),
            origem_anterior=_origem_anterior(campo),
            valor_proposto=_proposto(campo),
        )
    for campo, valor_anterior, origem_anterior in aprovados_admin:
        _registrar_edicao_manual_confirmada(
            client, org_id, cliente_id, campo,
            valor_anterior=valor_anterior,
            origem_anterior=origem_anterior,
            valor_proposto=(
                _valor_grupo(resultado, grupos[campo][1])
                if campo in grupos
                else resultado.get(campo)
            ),
            decidido_por=acting_user_id,
        )

    if payload.get("cpf"):
        # The CPF just became known by hand: a bank form of this person's
        # card(s) that named it while unattributable is applied now, from
        # its stored reading — not left for a sweep (2026-10-03, P4 loop).
        # Local import: the card_hub identity module imports this one.
        from app.modules.card_hub import identidade_extracao_service as identidade_svc

        identidade_svc.cpf_conhecido(client, org_id, cliente_id, payload["cpf"])

    return {**resultado, "pendente_confirmacao": pendentes}


def excluir_cliente(
    client: Any, org_id: UUID, cliente_id: UUID, *, excluido_por: Optional[UUID] = None
) -> dict:
    """Hard delete (`DELETE /api/clientes/{id}`, owner directive
    2026-09-24) — admin/owner-only, enforced by the ROUTE (this function
    trusts its caller and does not re-check the role).

    Storage is deliberately NOT touched here: this module is the DB I/O
    layer only (see the module docstring), and a storage delete that ran
    before the DB delete could leave a file gone but its row still
    pointing at it if the DB call then failed. The caller (the route,
    which already holds `Depends(get_storage_backend)`) deletes each
    `cliente_documentos` row's `storage_path` from the bucket AFTER this
    call returns, using the `documentos` list below — collected BEFORE the
    cliente row is deleted, because `cliente_documentos` CASCADEs
    (migration 057) and its rows would otherwise be gone by the time the
    caller tried to read their paths.

    Tombstones (migration 216, owner decision 2026-10-09 "mark as deleted,
    keep leads"): the leads are EVENTS and stay; the cliente is a PERSON and
    goes. `cliente_touches` CASCADEs with the cliente, which made `run_backfill`
    see every lead as NEW and recreate the person (prod, deal 876). So, after
    the merge-survivor check and BEFORE any delete, one
    `cliente_origens_excluidas` row is written per touched source
    (idempotent). Tombstone first: a tombstone beside a still-living cliente
    is harmless (the backfill skips touched sources anyway); the reverse order
    is the bug. Merges never write tombstones — only this function does.

    Ordering, and why:
      1. `cliente_merges.cliente_id_sobrevivente` has NO `ON DELETE`
         (migration 048) — checked FIRST, as a plain read, before any
         mutation runs. Raises `ClienteEhSobreviventeDeMerge` rather than
         letting a real delete attempt hit Postgres' bare FK-violation.
      2. `atendimentos.cliente_id` is `ON DELETE SET NULL` (048) — SET
         NULL alone would leave a person-less ghost card sitting on the
         funil board, so this deletes the cliente's atendimentos
         explicitly, BEFORE the cliente row (never after: after the
         cliente row is gone there is no `cliente_id` left to filter by).
      3. The `clientes` row itself. Every other child either CASCADEs
         (`cliente_documentos` 057, `cliente_notas`/`cliente_tag_links`/
         `cliente_membros`/`cliente_lembretes`/`cliente_checklists` 056,
         `documento_checklist_itens` 067, `atendimento_partes` 073,
         `cliente_checklist_extras` 083, `cliente_campo_conflitos` 138) or
         SETs NULL on its own (`negociacoes_venda` 048,
         `cliente_vinculo` 074, the qualificação-civil FKs 097, the
         certidões FKs 107, the matrícula-qualificações FKs 137) — no
         further app-level cleanup needed for any of those.
    """
    cliente = _require_cliente(client, org_id, cliente_id)

    sobrevivente = (
        _t(client, "cliente_merges")
        .select("id")
        .eq("org_id", str(org_id))
        .eq("cliente_id_sobrevivente", str(cliente_id))
        .limit(1)
        .execute()
    ).data or []
    if sobrevivente:
        raise ClienteEhSobreviventeDeMerge(
            f"cliente {cliente_id} is the surviving side of a merge and cannot be deleted"
        )

    touches = _select_all_where(
        client, "cliente_touches", org_id, {"cliente_id": str(cliente_id)},
        columns="origem_tabela,origem_id",
    )
    tombstones = [
        {
            "org_id": str(org_id),
            "origem_tabela": t["origem_tabela"],
            "origem_id": t["origem_id"],
            "cliente_id": str(cliente_id),
            "cliente_nome": (cliente or {}).get("nome"),
            "excluido_por": str(excluido_por) if excluido_por else None,
        }
        for t in touches
    ]
    if tombstones:
        _t(client, "cliente_origens_excluidas").upsert(
            tombstones, on_conflict="origem_tabela,origem_id", ignore_duplicates=True
        ).execute()

    documentos = _select_all_where(
        client, "cliente_documentos", org_id, {"cliente_id": str(cliente_id)},
        columns="id,storage_path",
    )
    # A file a sale / lead still shows stays in the bucket (only the person's row goes).
    documentos = documento_caixas.arquivos_so_da_caixa(client, org_id, documentos)

    atendimentos_removidos = (
        _t(client, "atendimentos")
        .delete()
        .eq("org_id", str(org_id))
        .eq("cliente_id", str(cliente_id))
        .execute()
    ).data or []

    (
        _t(client, "clientes")
        .delete()
        .eq("id", str(cliente_id))
        .eq("org_id", str(org_id))
        .execute()
    )

    return {
        "atendimentos_removidos": len(atendimentos_removidos),
        "documentos": documentos,
        "origens_bloqueadas": len(tombstones),
    }


def list_review_groups(client: Any, org_id: UUID) -> list[dict]:
    """The review queue (§5 `GET /api/clientes/revisao`) — every set of
    `identidade_incerta` clientes that shares a real key, discovered
    through `cliente_touches.chave_canonica` (never through
    `clientes.chave_canonica`, which is NULL for all of them by design).
    The 399 keyless clientes never surface here: they carry no
    `cliente_touches.chave_canonica` at all, so they can never form a
    group of size > 1. `motivo` is recomputed live from the candidates'
    `nome` values via `identidade_service.classify_names` rather than
    stored — it is a pure function of names that are already sitting on
    the rows, so persisting it would be a second source of truth that
    could drift the moment a candidate's `nome` is edited.
    """
    # 🔴 Paginated: an unpaginated select caps at 1 000 rows and reports
    # success. There are 1 177 identidade_incerta clientes live, so a bare
    # read silently dropped 177 of them from the queue.
    incerta_rows = _select_all_where(
        client, "clientes", org_id, {"identidade_incerta": True}
    )
    if not incerta_rows:
        return []

    # 🔴 Batched: PostgREST puts `in_` values in the URL QUERY STRING. ~1 000
    # UUIDs is a ~40 KB request line, which the server rejects with a bare
    # 400 ("JSON could not be generated") — that is what took /clientes/revisao
    # down in production on 2026-08-14. The batch size keeps the longest
    # request line comfortably under the usual 8 KB limit
    # (200 x 38 chars ~= 7.6 KB, and each batch is still paginated).
    ids = [r["id"] for r in incerta_rows]
    touch_rows: list[dict] = []
    for batch in _batched(ids, _IN_FILTER_BATCH):
        touch_rows.extend(
            _paginate_query(
                lambda start, end, b=batch: _t(client, "cliente_touches")
                .select("cliente_id,chave_canonica")
                .eq("org_id", str(org_id))
                .in_("cliente_id", b)
                .range(start, end)
                .execute()
            )
        )
    key_by_cliente: dict[str, str] = {}
    for t in touch_rows:
        if t.get("chave_canonica"):
            key_by_cliente.setdefault(t["cliente_id"], t["chave_canonica"])

    grouped: dict[str, list[dict]] = {}
    for r in incerta_rows:
        key = key_by_cliente.get(r["id"])
        if key:
            grouped.setdefault(key, []).append(r)

    groups: list[dict] = []
    for key, candidatos in grouped.items():
        if len(candidatos) < 2:
            continue  # a single incerta cliente under this key isn't a conflict
        motivo, _auto_merge = ident.classify_names([c.get("nome") for c in candidatos])
        groups.append({"chave_canonica": key, "motivo": motivo, "candidatos": candidatos})
    return groups


# ─── CPF review queue (2026-09-28, same-person-across-deals) ─────────────
#
# A second, INDEPENDENT review axis over the same `clientes` table.
# `list_review_groups` above only ever looks at `identidade_incerta`
# clientes clustered through `cliente_touches.chave_canonica` — the
# marketing-lead axis. A card_hub deal party (migration 073/098) is created
# directly, is never `identidade_incerta`, and has no `cliente_touches`
# row, so it can never surface there. `motivo='CPF'` is the third value
# `cliente_revisao_rejeitadas.motivo` accepts (see the migration widening
# its CHECK), reusing the SAME table and the SAME router pagination/reject
# shape as the phone/email queue — the `chave_canonica` column simply holds
# the normalized CPF for this axis, which is exactly what its own comment
# says it is for: "the REAL shared key the candidates only ever hold".
#
# Computed LIVE from `clientes.cpf` on every call — no backfill, no cached
# candidate table. A CPF written by `identidade_extracao_service` the
# instant before is visible on the very next `GET /revisao-cpf`; there is
# no batch job and therefore no staleness window for it to be behind.


def list_cpf_review_groups(client: Any, org_id: UUID) -> list[dict]:
    """Every set of 2+ `clientes` rows in `org_id` sharing a normalized,
    check-digit-valid CPF (contract: `products/social-wiring/projects/
    pessoa-mesma-cpf-multideal-CONTRACT.md` §1). `ativo` and
    `identidade_incerta` are irrelevant here — an archived cliente's CPF
    still identifies the same real person. Like `list_review_groups`, this
    has no "don't resurface" concept of its own; the router filters
    `cliente_revisao_rejeitadas` before pagination, same as the phone/email
    queue."""
    rows = _select_all(client, "clientes", org_id, columns="id,nome,cpf,ativo")

    grouped: dict[str, list[dict]] = {}
    for r in rows:
        cpf_norm = ident.normalizar_cpf(r.get("cpf"))
        if cpf_norm:
            grouped.setdefault(cpf_norm, []).append(r)

    groups: list[dict] = []
    for cpf_norm, candidatos in grouped.items():
        if len(candidatos) < 2:
            continue  # a single cliente holding this CPF isn't a conflict
        groups.append(
            {"chave_canonica": cpf_norm, "motivo": "CPF", "candidatos": candidatos}
        )
    return groups


# ─── likely-duplicate people (read-only, 2026-12-16) ─────────────────────


def _mascarar_contato(chave: str) -> str:
    """`a***@dominio` / `+55***1234` — enough for staff to recognise, never the full value in a list."""
    if "@" in chave:
        local, _, dominio = chave.partition("@")
        return f"{local[:1]}***@{dominio}"
    return f"{chave[:3]}***{chave[-4:]}" if len(chave) > 7 else "***"


def _contatos(row: dict) -> set[str]:
    out = set()
    if row.get("chave_canonica"):
        out.add(str(row["chave_canonica"]).strip().lower())
    tel = normalize_phone(row.get("celular")) if row.get("celular") else None
    if tel:
        out.add(tel)
    if row.get("email") and "@" in str(row["email"]):
        out.add(str(row["email"]).strip().lower())
    return out


def list_duplicate_candidates(client: Any, org_id: UUID) -> list[dict]:
    """People in `org_id` that are LIKELY the same person, for a human to review — read-only, nothing is merged here (a merge is
    still `merge_clientes`, one explicit decision). Two signals: the same check-digit-valid CPF (`list_cpf_review_groups`), or
    the same folded name (`identidade_service.normalize_name`) AND a shared phone or e-mail. Every contact value in the answer
    is masked; the CPF is never returned. Each group: `{motivo: CPF|NOME_E_CONTATO, candidatos: [{id, nome, ativo}],
    contato_mascarado?}`."""
    grupos: list[dict] = []
    vistos: set[frozenset[str]] = set()
    for g in list_cpf_review_groups(client, org_id):
        ids = frozenset(str(c["id"]) for c in g["candidatos"])
        vistos.add(ids)
        grupos.append({"motivo": "CPF", "candidatos": [{"id": c["id"], "nome": c.get("nome"), "ativo": c.get("ativo")}
                                                      for c in g["candidatos"]]})
    rows = _select_all(client, "clientes", org_id, columns="id,nome,ativo,chave_canonica,celular,email")
    por_chave: dict[tuple[str, str], list[dict]] = {}
    for r in rows:
        nome = ident.normalize_name(r.get("nome"))
        if not nome:
            continue
        for contato in _contatos(r):
            por_chave.setdefault((nome, contato), []).append(r)
    for (_nome, contato), candidatos in sorted(por_chave.items()):
        ids = frozenset(str(c["id"]) for c in candidatos)
        if len(ids) < 2 or ids in vistos:
            continue
        vistos.add(ids)
        grupos.append({"motivo": "NOME_E_CONTATO", "contato_mascarado": _mascarar_contato(contato),
                       "candidatos": [{"id": c["id"], "nome": c.get("nome"), "ativo": c.get("ativo")} for c in candidatos]})
    return grupos


# ─── multi-deal read (contract §2/§3) ────────────────────────────────────


def negociacoes_do_cliente(client: Any, org_id: UUID, cliente_id: UUID) -> list[dict]:
    """Every atendimento `cliente_id` is attached to — as the buyer-side
    TITULAR (`atendimentos.cliente_id`, migration 073) OR as ANY party
    (`atendimento_partes.cliente_id`: co-buyer, spouse, seller side —
    migrations 073/098). `get_cliente_route`'s pre-existing `atendimentos`
    field only ever covered the first of these (it predates card_hub's
    multi-party model); this is additive, not a change to that shape.

    Each entry: `atendimento_id`, `titulo`, `status`, `etapa_id`,
    `etapa_label`, `pipeline`, `imovel_codigo`, `lado`, `papel`. The
    titular's own row carries the synthetic `lado='comprador'`,
    `papel='titular'` — there is no `atendimento_partes` row for the
    titular (migration 073's header explains why a second one would be a
    second truth)."""
    cid = str(cliente_id)

    titular_rows = (
        _t(client, "atendimentos").select("id").eq("org_id", str(org_id)).eq(
            "cliente_id", cid
        ).execute()
    ).data or []
    parte_rows = (
        _t(client, "atendimento_partes")
        .select("atendimento_id,lado,papel")
        .eq("org_id", str(org_id)).eq("cliente_id", cid).execute()
    ).data or []

    entries: list[tuple[str, str, str]] = [
        (r["id"], "comprador", "titular") for r in titular_rows
    ]
    entries += [
        (r["atendimento_id"], r.get("lado") or "comprador", r.get("papel") or "comprador")
        for r in parte_rows
    ]
    if not entries:
        return []

    atendimento_ids = sorted({e[0] for e in entries})
    atendimentos_by_id = {
        r["id"]: r
        for r in table_reads.in_batched_rows(
            client, "atendimentos", org_id, "id", atendimento_ids,
            select="id,titulo,status,etapa_id",
        )
    }
    negociacao_by_atendimento = {
        r["atendimento_id"]: r
        for r in table_reads.in_batched_rows(
            client, "atendimento_negociacao", org_id, "atendimento_id", atendimento_ids,
            select="atendimento_id,imovel_codigo", order_col="atendimento_id",
        )
    }
    etapa_ids = sorted(
        {a["etapa_id"] for a in atendimentos_by_id.values() if a.get("etapa_id")}
    )
    etapas_by_id = (
        {
            r["id"]: r
            for r in table_reads.in_batched_rows(
                client, "pipeline_stages", org_id, "id", etapa_ids,
                select="id,label,pipeline",
            )
        }
        if etapa_ids
        else {}
    )

    out: list[dict] = []
    for atendimento_id, lado, papel in entries:
        a = atendimentos_by_id.get(atendimento_id, {})
        etapa = etapas_by_id.get(a.get("etapa_id") or "", {})
        neg = negociacao_by_atendimento.get(atendimento_id, {})
        out.append(
            {
                "atendimento_id": atendimento_id,
                "titulo": a.get("titulo"),
                "status": a.get("status"),
                "etapa_id": a.get("etapa_id"),
                "etapa_label": etapa.get("label"),
                "pipeline": etapa.get("pipeline"),
                "imovel_codigo": neg.get("imovel_codigo"),
                "lado": lado,
                "papel": papel,
            }
        )
    return out


class ClienteExcluidoNotFound(Exception):
    """No tombstones exist for this deleted cliente id in this org."""


def list_clientes_excluidos(client: Any, org_id: UUID) -> list[dict]:
    """Deleted clientes (tombstones grouped by the deleted `cliente_id`),
    newest first. Paged past PostgREST's 1 000-row cap. `origens` = how many
    source rows were blocked."""
    rows = _select_all(client, "cliente_origens_excluidas", org_id)
    grupos: dict[str, dict] = {}
    for r in rows:
        g = grupos.setdefault(
            r["cliente_id"],
            {
                "cliente_id": r["cliente_id"],
                "cliente_nome": r.get("cliente_nome"),
                "excluido_por": r.get("excluido_por"),
                "excluido_em": r.get("excluido_em"),
                "origens": 0,
            },
        )
        g["origens"] += 1
    return sorted(grupos.values(), key=lambda g: str(g["excluido_em"] or ""), reverse=True)


def restaurar_cliente_excluido(client: Any, org_id: UUID, cliente_id: UUID) -> dict:
    """Undo `excluir_cliente`'s block: drop the deleted cliente's tombstones and
    re-resolve THOSE sources now, through the same path the backfill uses.

    The restored person is REBUILT from the leads. CPF, documents, notes,
    tags, atendimento data etc. removed by the hard delete are NOT recovered.
    Sources whose lead/meta lead no longer exists are skipped (logged). If
    resolution yields no cliente, `cliente_id` is None and the 6-hourly sweep
    is the fallback (logged, never silent). Raises `ClienteExcluidoNotFound`
    when no tombstones exist (so a second restore is a 404)."""
    tombs = _select_all_where(
        client, "cliente_origens_excluidas", org_id, {"cliente_id": str(cliente_id)}
    )
    if not tombs:
        raise ClienteExcluidoNotFound(f"no tombstones for cliente {cliente_id}")

    _t(client, "cliente_origens_excluidas").delete().eq("org_id", str(org_id)).eq(
        "cliente_id", str(cliente_id)
    ).execute()

    sources: list[SourceRow] = []
    for t in tombs:
        tabela = t["origem_tabela"]
        rows = (
            _t(client, tabela).select("*").eq("org_id", str(org_id))
            .eq("id", t["origem_id"]).limit(1).execute()
        ).data or []
        if not rows:
            logger.warning(
                "restaurar_cliente_excluido: source %s/%s no longer exists "
                "(org %s) — nothing to rebuild from", tabela, t["origem_id"], org_id,
            )
            continue
        sources.append(
            ident.leads_row_to_source(rows[0]) if tabela == "leads"
            else ident.meta_lead_row_to_source(rows[0])
        )

    novo: Optional[str] = None
    if sources:
        report = BackfillReport(org_id=str(org_id), dry_run=False)
        _resolve_sources(client, org_id, sources, report, dry_run=False)
        for src in sources:
            cid = _cliente_id_for_source(client, org_id, src)
            if cid:
                _repoint_one_atendimento(client, org_id, src, cid)
                novo = novo or cid
    if novo is None:
        logger.warning(
            "restaurar_cliente_excluido: no cliente resolved for deleted %s "
            "(org %s) — the next clientes_backfill sweep is the fallback",
            cliente_id, org_id,
        )
    return {"origens_restauradas": len(tombs), "cliente_id": novo}
