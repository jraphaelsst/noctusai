"""noctus.dev.verify_db_guards — executable proof that a declared database
guard actually REFUSES what it claims to refuse.

THE RECURRING FAILURE THIS CLOSES (owner directive, 2026-09-18):
structure-green is not behaviour-green. "RLS enabled, 17 policies" passed
identically whether or not the policy did anything, because
`erp-certidoes` was ALSO `public = true` and a public bucket serves
objects via `/object/public/{bucket}/{path}` — a route that bypasses
`storage.objects` RLS entirely. A check that confirms a trigger/CHECK/
constraint EXISTS is structural; this tool instead RUNS the exact
operation the guard claims to refuse and observes whether it actually
raises. The refusal IS the pass. "The operation succeeded" is the
finding, at whatever severity that guard's rationale names.

THIS RUNS AGAINST PRODUCTION — the same Supabase Management-API
`SqlExecutor` DI seam `noctus.dev.migrate_product` / `noctus.dev.
schema_drift` already use (`make_sql_executor`, PAT resolved DB-first).
There is no dev/staging fleet to point this at instead (`KB § PATTERNS/
devops/dev-fleet-dormant.md`) — which is exactly why every probe below is
ROLLBACK-ONLY BY CONSTRUCTION, not by convention. See `wrap_rollback_only`
for the mechanism and its docstring for the three independent reasons a
probe run through it can never commit.

FAIL-CLOSED POSTURE (mirrors `check_storage_no_public_buckets` /
`schema_drift`'s precedent — "we couldn't check" must never read as "it's
fine"): a probe with no fixture row to test against, an executor error
that doesn't carry a recognised outcome, or a wrapped statement that
somehow returns `ok=True` (meaning the probe's own classification logic
never ran) are ALL a FAILURE, never a skip and never a silent pass. A
guard you could not verify is not a guard you verified.

REGISTRY SHAPE
---------------
Probes are DATA (`GuardProbe`), the runner is generic (`run_probe`). Each
probe declares: the product/schema it lives in, the exact DB object
(`guard_name`) it proves, the migration(s) that introduced/extended it
(provenance — NOT the enforcement key; see `check_migration_guard_has_
probe` in `compliance.py` for how `guard_name` membership is what a
future migration is checked against), a human rationale, its `kind`
(`"write_refusal"` — attempt the forbidden write, expect an exception —
`"write_allowed"` — attempt a SANCTIONED write, expect it to succeed, an
unexpected refusal is the finding (migration 165's boilerplate-line
exception) — or `"state_assertion"` — read live state, expect it to be
clean), and
`sql` — the probe BODY, always exactly one `DO $noc_probe$ ... $noc_probe$;`
statement (see `_do_block`).

SELF-PROVISIONING — the default, not the exception (2026-09-19). Every
`write_refusal` probe in `DEFAULT_REGISTRY` provisions its OWN specimen
row(s) via `INSERT`, inside the SAME rolled-back transaction, rather than
depending on production already holding data in the state under test.
This closed a real defect: the first version of the
`matricula_extracoes.codigo` / `.imovel_documento_id` probes searched for
an EXISTING row matching a predicate, and a live prod run showed both
predicates matching ZERO rows — not transiently, but because no
extraction had ever been linked to an imóvel, a state that was never
going to change on its own. That made those two probes permanently
`no_fixture`, which `predeploy_check`'s `db_guards` leg (correctly, by
the fail-closed rule above) treats as blocking — a gate red FOREVER for a
reason unrelated to whether the guard works, "a red gate everyone learns
to ignore" arriving through ambient data state rather than a structural
blind spot. See `_self_provisioned_frozen_column_probe` for the pattern
(borrow one real `org_id` — the one ambient dependency every probe of
this shape still has, and correctly still `no_fixture` on a genuinely
org-less database — then INSERT whatever FK-satisfying row(s) THIS
column's guard needs, cascading up to three tables deep for
`imovel_documento_id`). `_frozen_column_probe` (dynamic-fixture,
pre-2026-09-19) remains as the documented fallback for a future guard
whose fixture genuinely cannot be safely fabricated — not the default.

CLASSIFICATION CHANNEL — one mechanism for every probe, both kinds.
Every probe body, regardless of outcome, ends by RAISE'ing a sentinel
exception of the shape ``NOC_PROBE:<outcome>: <detail>`` — computed and
classified ENTIRELY INSIDE Postgres via a nested
``BEGIN ... EXCEPTION WHEN OTHERS ... END`` block that inspects `SQLERRM`
against the specific text/constraint-name THIS guard is expected to
raise (never "any exception = pass" — a value that happens to trip an
UNRELATED constraint is classified `ambiguous`, not `refused`). Because
every path raises, `SqlExecutor.execute()` always returns ``ok=False``
for a probe; the Python runner never inspects `rows` (unreliable across a
multi-statement round trip) — it `re.search`s the propagated error text
for the sentinel and classifies from THAT, tolerant of whatever prefix/
wrapping the Management API's HTTP error body adds.

Outcome -> status:
  refused / clean / allowed -> "pass"      (the guard did what it claims)
  permitted / violation / blocked -> "finding"   (the guard did NOT fire — the bug)
  no_fixture / ambiguous -> "failure"   (could not verify at all)
  a raw Postgres error, no sentinel (the probe's own SETUP failed) -> "failure"
      with outcome "setup_failed" + sqlstate + constraint; never a verdict on the guard
  (executor ok=True, or no sentinel found in the error text) -> "failure"

`allowed` / `blocked` are the INVERSE-POLARITY pair for a `"write_allowed"`
probe (migration 165 — see `_self_provisioned_write_allowed_probe`): the
write under test is SANCTIONED, so success is the pass (`allowed`) and an
unexpected refusal is the finding (`blocked`) — the opposite mapping from
`permitted`/`refused`, which is why they are separate sentinel words rather
than a reused pair.

KB § PATTERNS/common/methodology-execution-discipline.md § 8 (structure-
green is not behaviour-green) · KB § PATTERNS/backend/database-rls.md.
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Any

from . import migrate_product as _mp

logger = logging.getLogger(__name__)

DEFAULT_PROJECT_REF = "nyplttplcoyiiqjrvtiw"

# The ONE dollar-quote tag every probe body must use. Fixed (not per-probe)
# so `wrap_rollback_only` can assert on it by literal prefix/suffix rather
# than a keyword scan — see that function's docstring.
_PROBE_TAG = "$noc_probe$"


def _do_block(body: str) -> str:
    """The ONLY constructor of a probe's `DO` statement. Every probe in
    `DEFAULT_REGISTRY` is built through this (directly or via the small
    per-shape helpers below) — never hand-assembled — so every probe body
    is, by construction, exactly one statement wrapped in the fixed
    `$noc_probe$` tag `wrap_rollback_only` checks for.
    """
    return f"DO {_PROBE_TAG}\n{body.strip()}\n{_PROBE_TAG};"


# ---------------------------------------------------------------------------
# The rollback-only wrapper — THE structural seam.
# ---------------------------------------------------------------------------


def wrap_rollback_only(probe_sql: str) -> str:
    """Sandwich a probe body between `BEGIN;` and `ROLLBACK;`. This is the
    ONLY function in this module (or anywhere else) that emits those two
    literal transaction-control statements — no `GuardProbe.sql` may
    contain its own, and this function REFUSES (raises `ValueError`,
    never silently strips) anything that isn't exactly one `DO $noc_probe$
    ... $noc_probe$;` statement, so a probe cannot smuggle a THIRD
    top-level statement in alongside it.

    THREE INDEPENDENT reasons a probe run through this can never commit —
    not by convention, by construction:

    1. This wrapper is the only emitter of `BEGIN;`/`ROLLBACK;` in this
       module, and this module is the only caller of
       `SqlExecutor.execute()` for a probe. There is no code path,
       anywhere in this tool, that emits `COMMIT`.
    2. Every probe body ends by RAISE'ing a sentinel exception on EVERY
       branch (see the module docstring) — the "guard refused" branch
       included. An uncaught exception aborts the enclosing transaction;
       PostgreSQL will not allow an aborted transaction to be committed
       (the *database engine's* ACID guarantee, not this code's
       discipline) — so even if the trailing literal `ROLLBACK;` below is
       never reached because the error already ended the multi-statement
       message, nothing can be applied.
    3. For the one branch where the probe body does NOT raise (the
       "operation unexpectedly succeeded" / `permitted` finding — the
       actual bug this tool exists to catch), the probe SQL immediately
       raises its own `NOC_PROBE:permitted:` sentinel right after the
       write, so branch (2) still applies. And even hypothetically, if a
       probe author's SQL had NO raise on that branch at all, the literal
       `ROLLBACK;` this wrapper appends would run and undo it — belt
       *and* suspenders, not either/or.

    A probe body that tried to issue its OWN `BEGIN`/`COMMIT`/`ROLLBACK`
    would not even need policing here: PostgreSQL raises `ERROR: invalid
    transaction termination` for a transaction-control statement inside a
    `DO` block that is itself nested in an already-open explicit
    transaction (exactly what this wrapper opens) — the database refuses
    it outright. This function's own check (probe body must be exactly
    one `DO $noc_probe$ ... $noc_probe$;` statement, built exclusively via
    `_do_block`) exists as a STATIC, pre-flight version of that same
    refusal, so a malformed probe never even reaches the database to find
    out.
    """
    body = (probe_sql or "").strip()
    if not body:
        raise ValueError("wrap_rollback_only: empty probe SQL")
    if not (body.startswith(f"DO {_PROBE_TAG}") and body.endswith(f"{_PROBE_TAG};")):
        raise ValueError(
            "wrap_rollback_only: probe SQL must be exactly one "
            f"`DO {_PROBE_TAG} ... {_PROBE_TAG};` statement built via "
            "_do_block — refusing to wrap anything else (a probe may not "
            "declare its own transaction boundary, and this is the only "
            "shape this wrapper trusts enough to sandwich)."
        )
    return f"BEGIN;\n{body}\nROLLBACK;"


# `re.search` (not `.match`) — tolerant of whatever prefix the Management
# API's HTTP error body wraps our message in ("ERROR: ", a JSON `detail`
# field, etc.). `re.DOTALL` so a `detail` spanning "lines" (RAISE's `%`
# substitutions can carry newlines from a caught SQLERRM) is captured whole.
_SENTINEL_RE = re.compile(
    r"NOC_PROBE:(?P<outcome>refused|permitted|clean|violation|allowed|blocked|"
    r"no_fixture|ambiguous|pending):"
    r"\s*(?P<detail>.*)",
    re.DOTALL,
)

_OUTCOME_STATUS: dict[str, str] = {
    "refused": "pass",
    "clean": "pass",
    "allowed": "pass",
    "permitted": "finding",
    "violation": "finding",
    "blocked": "finding",
    "no_fixture": "failure",
    "ambiguous": "failure",
    # The probed table does not exist in the target DB yet (its migration is not applied): neither a pass nor a
    # failure -- named and listed under `pending`, never counted as checked.
    "pending": "pending_migration",
}
_OUTCOME_SEVERITY: dict[str, str] = {
    "permitted": "high",
    "violation": "critical",
    "blocked": "high",
    "no_fixture": "high",
    "ambiguous": "high",
    "pending": "info",
}


@dataclass(frozen=True)
class GuardProbe:
    """One registry entry — DATA, not code. See module docstring."""

    id: str
    product: str
    schema: str
    guard_name: str
    kind: str  # "write_refusal" | "write_allowed" | "state_assertion"
    sql: str  # exactly one `DO $noc_probe$ ... $noc_probe$;` statement
    rationale: str
    migrations: tuple[str, ...] = field(default_factory=tuple)


_SQLSTATE_RE = re.compile(r"SQLSTATE[\s=:]*(?P<a>[0-9A-Z]{5})|\"code\"\s*:\s*\"(?P<b>[0-9A-Z]{5})\"")
_CONSTRAINT_RE = re.compile(r"constraint \"(?P<name>[^\"]+)\"")
_DUPLICATE_KEY_RE = re.compile(r"duplicate key value violates unique constraint")


def _classify_setup_failure(error: str) -> dict[str, Any] | None:
    """A raw Postgres error with NO sentinel means the probe's own SETUP failed before the
    guard under test was reached (every attempt at the guard is wrapped and sentinel-tagged).
    Report it as `setup_failed` with the SQLSTATE and constraint name so the failure names
    the real cause; it is never folded into the guard's verdict (a finding/pass). None when
    the text does not look like a Postgres error at all (stays the generic unclassifiable)."""
    constraint = _CONSTRAINT_RE.search(error)
    sqlstate_m = _SQLSTATE_RE.search(error)
    sqlstate = (sqlstate_m.group("a") or sqlstate_m.group("b")) if sqlstate_m else None
    if sqlstate is None and _DUPLICATE_KEY_RE.search(error):
        sqlstate = "23505"
    if sqlstate is None and constraint is None:
        return None
    cname = constraint.group("name") if constraint else None
    return {
        "status": "failure",
        "outcome": "setup_failed",
        "severity": "high",
        "sqlstate": sqlstate,
        "constraint": cname,
        "detail": (
            f"probe SETUP failed before the guard under test was reached (SQLSTATE {sqlstate or 'unknown'}, "
            f"constraint {cname or 'unknown'}) - the guard was NOT exercised; fix the probe fixture, "
            f"this says nothing about the guard: {error[:300]}"
        ),
    }


def run_probe(probe: GuardProbe, executor: "_mp.SqlExecutor") -> dict[str, Any]:
    """Run one probe through the rollback-only wrapper and classify the
    outcome. Never raises — every failure mode (including a malformed
    probe) comes back as a typed result with `status="failure"`.
    """
    base: dict[str, Any] = {
        # Both `id` and `probe_id` on purpose: `id` is the plain/expected
        # field name for a caller reading this result generically (2026-
        # 09-18 — an external runner printed `?` for every probe reading
        # a bare `id`); `probe_id` stays for this module's own consumers
        # (predeploy_check.py's db_guards leg, this file's own tests) —
        # same value, never allowed to drift apart.
        "id": probe.id,
        "probe_id": probe.id,
        "product": probe.product,
        "schema": probe.schema,
        "guard_name": probe.guard_name,
        "kind": probe.kind,
    }
    try:
        wrapped = wrap_rollback_only(probe.sql)
    except ValueError as exc:
        return {
            **base,
            "status": "failure",
            "outcome": None,
            "severity": "high",
            "detail": f"malformed probe SQL, refused before execution: {exc}",
        }

    result = executor.execute(wrapped)
    if result.get("ok"):
        # Every probe body raises a sentinel on EVERY branch (see module
        # docstring) — `ok=True` means our own classification logic never
        # ran at all. Silence is not a pass: fail closed.
        return {
            **base,
            "status": "failure",
            "outcome": None,
            "severity": "high",
            "detail": (
                "probe SQL returned ok=True with no sentinel outcome raised "
                "— classification impossible. Treated as unverified "
                "(fail-closed), never as a silent pass."
            ),
        }

    error = result.get("error") or ""
    m = _SENTINEL_RE.search(error)
    if not m and result.get("transient"):
        # Transport failure that survived the executor's paced retries: no verdict was produced. Distinct from
        # a real failure; re-run just these via `probe_ids` (the retry button).
        return {
            **base,
            "status": "unverified_transient",
            "outcome": None,
            "severity": "info",
            "detail": f"transient transport failure after automatic retries: {error[:300]}",
        }
    if not m:
        setup = _classify_setup_failure(error)
        if setup is not None:
            return {**base, **setup}
        return {
            **base,
            "status": "failure",
            "outcome": None,
            "severity": "high",
            "detail": (
                "could not classify the probe outcome — the executor's "
                f"error text carried no recognised NOC_PROBE sentinel: {error!r}"
            ),
        }

    outcome = m.group("outcome")
    detail = (m.group("detail") or "").strip()
    status = _OUTCOME_STATUS.get(outcome, "failure")
    severity = _OUTCOME_SEVERITY.get(outcome) if status != "pass" else None
    return {**base, "status": status, "outcome": outcome, "severity": severity, "detail": detail}


# ---------------------------------------------------------------------------
# Probe-shape builders — every registry entry below goes through one of
# these (never hand-assembled), so the sentinel/classification contract is
# uniform and centrally testable.
# ---------------------------------------------------------------------------


def _sql_lit(text: str) -> str:
    """Escape `text` for safe interpolation INSIDE a single-quoted SQL
    string literal — doubles every `'` (the standard SQL escape; the same
    thing `quote_literal()` does server-side, done client-side here since
    these strings are message TEXT, not values bound by the driver).

    THE BUG THIS CLOSES (caught live against prod, 2026-09-18): every
    `no_fixture` message below interpolates a Python string (a fixture
    predicate like `status = 'concluida'`, or a free-text description)
    DIRECTLY into a single-quoted `RAISE EXCEPTION '...'` literal. Any
    unescaped `'` in that string terminates the literal early — for
    `status = 'concluida'` the message became
    `'...matching [status = '` + bare `concluida] to probe ...'` as loose
    SQL tokens, a syntax error the executor reported as a generic
    `42601`, which the runner could not distinguish from "cannot
    classify" and reported as `failure` — while the guard underneath was
    completely healthy. A probe that appears to run and verifies
    nothing is exactly the class of bug this whole module exists to
    eliminate; see `KB § PATTERNS/common/methodology-execution-
    discipline.md § 8`. Applied to EVERY interpolated value that lands
    inside a message literal below — including ones that do not
    currently contain a quote — because "currently safe" is not a
    property a future registry entry can be trusted to preserve.
    """
    return (text or "").replace("'", "''")


# ---------------------------------------------------------------------------
# The ONE org fixture every probe uses (build triad, 2026-11-16).
#
# A probe never borrows an existing `public.organizations` row: prod orgs carry
# prod data, and any one-per-org uniqueness (`uq_marcas_one_per_org`, SW 339)
# made the probe's own SETUP fail with an unrelated constraint, so the guard
# under test was never reached and the gate went red for a reason that says
# nothing about the guard (N=2: cs_extraction_post_runs, then sw241). The
# probe's org (and its one marca, when it needs one) is created INSIDE the
# probe's rolled-back transaction. Two brands in one org is impossible by
# design: a probe needing two marcas calls this twice, once per org.
# `TestProbeOrgFixture` walks the module AST and every registered probe's SQL
# and fails on any probe that skips this helper.
# ---------------------------------------------------------------------------

_PROBE_ORG_MARKER = "-- noc-probe:own-org"


def _table_fixture_check(qualified: str) -> str:
    return (
        f"  IF to_regclass('{qualified}') IS NULL THEN\n"
        f"    RAISE EXCEPTION 'NOC_PROBE:no_fixture: {_sql_lit(qualified)} does not exist (migrations not applied)';\n"
        "  END IF;\n"
    )


def _probe_own_org_sql(org_var: str, *, marca_var: str | None = None, marca_slug: str = "noc-probe") -> str:
    """SQL statements (inside a probe's DO body) creating a probe-owned org into
    `org_var` and, when `marca_var` is given, that org's single marca into
    `marca_var`. The ONLY place in this module that inserts the probe org."""
    sql = (
        f"  {_PROBE_ORG_MARKER} {org_var}: probe-owned org, never borrowed (SW 339: one marca per org)\n"
        + _table_fixture_check("public.organizations")
        + "  INSERT INTO public.organizations (nome, slug)\n"
        "  VALUES ('NOC probe org (guard)', 'noc-probe-' || gen_random_uuid()::text)\n"
        f"  RETURNING id INTO {org_var};\n"
    )
    if marca_var:
        sql += (
            f"  INSERT INTO {_SW_SCHEMA}.marcas (org_id, slug, name)\n"
            f"  VALUES ({org_var}, '{marca_slug}', '{marca_slug}')\n"
            f"  RETURNING id INTO {marca_var};\n"
        )
    return sql


#: the common single-org fixture (`v_org`): what the probes written before the helper took a parameter use.
_PROBE_ORG_SETUP = _probe_own_org_sql("v_org")


def _frozen_column_probe(
    *,
    schema: str,
    table: str,
    column: str,
    fixture_predicate: str,
    bad_value_sql: str,
    guard_fragment: str,
) -> str:
    """UPDATE an EXISTING row's `column` to `bad_value_sql`, expecting the
    row-level guard to raise. Dynamic fixture (`fixture_predicate`) —
    depends on ambient production data already being in the state under
    test, rather than provisioning it fresh.

    🔴 THE FALLBACK SHAPE, NOT THE DEFAULT (2026-09-19). This was the
    ORIGINAL design for every `matricula_extracoes` frozen-column probe;
    it was replaced in the registry by
    `_self_provisioned_frozen_column_probe` after a live prod run showed
    `codigo`/`imovel_documento_id` reporting a PERMANENT `no_fixture`
    (zero matching rows in prod, and no reason to expect that will ever
    change) — which would have made `predeploy_check`'s `db_guards` leg
    permanently red for a reason unrelated to correctness, "a gate
    everyone learns to ignore" arriving through data state instead of a
    structural blind spot. Self-provisioning removes the ambient
    dependency entirely by inserting its own specimen row(s) inside the
    same rolled-back transaction. Kept here — still exported, still
    tested — as the documented exception path for a FUTURE guard whose
    fixture genuinely cannot be safely fabricated (e.g. an FK chain into
    a table this module has no business writing to, or one gated by a
    trigger with an un-auditable side effect); reach for
    `_self_provisioned_frozen_column_probe` first.

    The guard fires inside a `BEFORE UPDATE` trigger, which runs BEFORE
    Postgres validates any FK/CHECK on the new row value, so
    `bad_value_sql` need not itself be a valid value — but classification
    still checks `guard_fragment` against the caught `SQLERRM`, so a
    value that (surprisingly) trips a DIFFERENT constraint first is
    reported `ambiguous`, never a false `refused`.

    `fixture_predicate` is used TWICE, for two different purposes: raw
    (unescaped) in the `WHERE` clause, where it must stay executable SQL
    code — and `_sql_lit`-escaped in the `no_fixture` MESSAGE, where it is
    inert text inside a string literal. Conflating the two is exactly the
    quote-escaping bug this shape now guards against.
    """
    predicate_lit = _sql_lit(fixture_predicate)
    guard_fragment_lit = _sql_lit(guard_fragment)
    return _do_block(f"""
DECLARE
  v_id uuid;
BEGIN
  SELECT id INTO v_id FROM {schema}.{table} WHERE {fixture_predicate} LIMIT 1;
  IF v_id IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: no row in {schema}.{table} matching [{predicate_lit}] to probe {column} against';
  END IF;
  BEGIN
    UPDATE {schema}.{table} SET {column} = {bad_value_sql} WHERE id = v_id;
    RAISE EXCEPTION 'NOC_PROBE:permitted: UPDATE {schema}.{table}.{column} for id=% succeeded — the write-once guard did not fire', v_id;
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{guard_fragment_lit}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
""")


def _insert_check_probe(
    *,
    schema: str,
    table: str,
    columns_sql: str,
    values_sql: str,
    fixture_from: str,
    fixture_description: str,
    guard_fragment: str,
) -> str:
    """INSERT a synthetic, throwaway row via `SELECT ... FROM {fixture_from}
    LIMIT 1` (borrowing an existing row's FK-satisfying columns —
    `org_id`/`extracao_id`/etc. — without mutating that row at all), with
    a `values_sql` deliberately shaped to trip one specific CHECK/UNIQUE
    constraint. `fixture_from` returning zero rows is `no_fixture` (the
    `SELECT ... LIMIT 1` would otherwise silently insert nothing and the
    probe would misreport `permitted` for having tested nothing at all —
    the exact "ambiguous result treated as a pass" shape this tool exists
    to refuse). `fixture_description` and `guard_fragment` are `_sql_lit`
    -escaped before landing inside a message literal — see `_sql_lit`.
    """
    desc_lit = _sql_lit(fixture_description)
    guard_fragment_lit = _sql_lit(guard_fragment)
    return _do_block(f"""
BEGIN
  IF NOT EXISTS (SELECT 1 FROM {fixture_from}) THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: {desc_lit}';
  END IF;
  BEGIN
    INSERT INTO {schema}.{table} ({columns_sql})
    SELECT {values_sql} FROM {fixture_from} LIMIT 1;
    RAISE EXCEPTION 'NOC_PROBE:permitted: INSERT into {schema}.{table} succeeded — the constraint under test did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{guard_fragment_lit}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
""")


def _state_assertion_probe(
    *,
    select_count_sql: str,
    clean_message: str,
    violation_message_prefix: str,
) -> str:
    """Read-only state check: `select_count_sql` must return 0. No write,
    no fixture — every rollback here is a structural no-op (nothing was
    ever mutated), included anyway for uniformity (every probe, of both
    kinds, goes through the exact same `wrap_rollback_only` seam).
    `clean_message` / `violation_message_prefix` are `_sql_lit`-escaped —
    see `_sql_lit`.
    """
    clean_lit = _sql_lit(clean_message)
    violation_lit = _sql_lit(violation_message_prefix)
    return _do_block(f"""
DECLARE
  v_count bigint;
BEGIN
  {select_count_sql}
  IF v_count > 0 THEN
    RAISE EXCEPTION 'NOC_PROBE:violation: {violation_lit} % row(s)', v_count;
  END IF;
  RAISE EXCEPTION 'NOC_PROBE:clean: {clean_lit}';
END;
""")


# ---------------------------------------------------------------------------
# Registry — social_wiring.matricula_extracoes write-once guard
# (migrations 111/135/136; function `matricula_extracoes_protege_concluida`).
# ---------------------------------------------------------------------------

_SW_SCHEMA = "social_wiring"
_MATRICULA_TABLE = "matricula_extracoes"
_MATRICULA_GUARD_FN = "matricula_extracoes_protege_concluida"
_MATRICULA_GUARD_FRAGMENT = "não pode ser alterado"
_MATRICULA_MIGRATIONS = (
    "111_matricula_lgpd_followups.sql",
    "135_matricula_retencao_fonte.sql",
    "136_matricula_ruido_e_abertura.sql",
    # 154 redefines the function with ONE exception (a legacy **/<u> markup
    # strip, verified in the trigger); every probe below is a rewrite that is
    # NOT a markup strip, so each must still be refused.
    "154_imovel_extracao_proveniencia.sql",
    # 165 adds a SECOND exception (whole-line boilerplate deletion, verified
    # via matricula_texto_e_remocao_boilerplate) — see the write_allowed
    # probe below (the sanctioned edit) and the accompanying write_refusal
    # probe (a non-boilerplate line deletion, the shape a naive "is it
    # shorter and a subsequence" check alone would wrongly let through).
    "165_matricula_boilerplate_guard.sql",
)


def _self_provisioned_frozen_column_probe(
    *,
    probe_id: str,
    column: str,
    declare_extra: str,
    setup_sql: str,
    bad_value_sql: str,
    rationale_extra: str,
) -> GuardProbe:
    """SELF-PROVISIONING variant of the frozen-column write-once probe
    (2026-09-19 — see module docstring "SELF-PROVISIONING" section for
    why this replaced the earlier dynamic-fixture design). `setup_sql`
    INSERTs whatever synthetic row(s) this specific column needs (built
    fresh, inside the SAME rolled-back transaction) and MUST end with
    `v_id` set to the row under test. The only remaining external
    dependency, shared by every probe of this shape, is an existing
    `org_id` to borrow (see the SELECT immediately below) — see the
    module docstring for why that is a fundamentally different, much
    weaker dependency than "this SPECIFIC column has a non-null value
    somewhere", and correctly still `no_fixture` (never a skip) on a
    genuinely org-less database.
    """
    guard_fragment_lit = _sql_lit(_MATRICULA_GUARD_FRAGMENT)
    sql = _do_block(f"""
DECLARE
  v_org_id uuid;
  v_id uuid;
{declare_extra}
BEGIN
  SELECT org_id INTO v_org_id FROM {_SW_SCHEMA}.{_MATRICULA_TABLE} LIMIT 1;
  IF v_org_id IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: no existing {_SW_SCHEMA}.{_MATRICULA_TABLE} row to borrow an org_id from (a genuinely org-less database)';
  END IF;
{setup_sql}
  BEGIN
    UPDATE {_SW_SCHEMA}.{_MATRICULA_TABLE} SET {column} = {bad_value_sql} WHERE id = v_id;
    RAISE EXCEPTION 'NOC_PROBE:permitted: UPDATE {_SW_SCHEMA}.{_MATRICULA_TABLE}.{column} for id=% succeeded — the write-once guard did not fire', v_id;
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{guard_fragment_lit}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
""")
    return GuardProbe(
        id=probe_id,
        product="social-wiring",
        schema=_SW_SCHEMA,
        guard_name=_MATRICULA_GUARD_FN,
        kind="write_refusal",
        migrations=_MATRICULA_MIGRATIONS,
        rationale=(
            f"`{_MATRICULA_GUARD_FN}` (BEFORE UPDATE trigger) freezes "
            f"`{_MATRICULA_TABLE}.{column}` once the extraction has reached "
            "the state that makes it write-once — a generated deed already "
            "quotes what this row held at that point, so letting it move "
            "after the fact would silently change what an already-signed "
            "instrument is understood to have quoted. Same function, "
            "extended by 135/136 without weakening what 111 established for "
            "the earlier columns. " + rationale_extra
        ),
        sql=sql,
    )


def _self_provisioned_write_allowed_probe(
    *,
    probe_id: str,
    column: str,
    declare_extra: str,
    setup_sql: str,
    good_value_sql: str,
    rationale_extra: str,
) -> GuardProbe:
    """INVERSE-POLARITY sibling of `_self_provisioned_frozen_column_probe`
    (migration 165): the write under test is SANCTIONED — success is the
    pass (`allowed`), an unexpected refusal is the finding (`blocked`).
    Same self-provisioning discipline (own specimen row(s), inside the same
    rolled-back transaction, borrowing only an existing `org_id`) and the
    same `no_fixture` escape hatch on a genuinely org-less database.
    """
    guard_fragment_lit = _sql_lit(_MATRICULA_GUARD_FRAGMENT)
    sql = _do_block(f"""
DECLARE
  v_org_id uuid;
  v_id uuid;
{declare_extra}
BEGIN
  SELECT org_id INTO v_org_id FROM {_SW_SCHEMA}.{_MATRICULA_TABLE} LIMIT 1;
  IF v_org_id IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: no existing {_SW_SCHEMA}.{_MATRICULA_TABLE} row to borrow an org_id from (a genuinely org-less database)';
  END IF;
{setup_sql}
  BEGIN
    UPDATE {_SW_SCHEMA}.{_MATRICULA_TABLE} SET {column} = {good_value_sql} WHERE id = v_id;
    RAISE EXCEPTION 'NOC_PROBE:allowed: UPDATE {_SW_SCHEMA}.{_MATRICULA_TABLE}.{column} for id=% succeeded — the sanctioned boilerplate-only edit was let through, as it should be', v_id;
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:allowed:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{guard_fragment_lit}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:blocked: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
""")
    return GuardProbe(
        id=probe_id,
        product="social-wiring",
        schema=_SW_SCHEMA,
        guard_name=_MATRICULA_GUARD_FN,
        kind="write_allowed",
        migrations=_MATRICULA_MIGRATIONS,
        rationale=(
            f"`{_MATRICULA_GUARD_FN}` (BEFORE UPDATE trigger) must let a "
            "boilerplate-only line deletion through — `backfill_service."
            "normalizar_extracao`'s second pass (`remover_boilerplate`) "
            "writes exactly this shape for 7 of 8 real prod rows, including "
            "EUROVILLE-535's matrícula. A guard that (correctly) refuses "
            "every OTHER rewrite must not ALSO refuse this one. " + rationale_extra
        ),
        sql=sql,
    )


def _self_provisioned_insert_check_probe(
    *,
    probe_id: str,
    product: str,
    schema: str,
    table: str,
    guard_name: str,
    declare_extra: str,
    setup_sql: str,
    insert_sql: str,
    guard_fragment: str,
    rationale: str,
    migrations: tuple[str, ...],
) -> GuardProbe:
    """Self-provisioning sibling of `_insert_check_probe`: for a CHECK whose
    fixture needs MORE than one borrowed row (an FK chain this probe must
    build itself — see `imovel_dados`'s `(org_id, codigo)` FK to `imoveis`,
    which itself FKs `imovel_registry`), `setup_sql` INSERTs whatever the
    chain needs, inside the same rolled-back transaction, before the ONE
    INSERT under test (`insert_sql`) runs against `table`. The only
    remaining external dependency is an existing `org_id` to borrow — same
    `no_fixture` shape `_self_provisioned_frozen_column_probe` uses, for
    the identical reason (a genuinely org-less database is the only case
    this cannot self-provision past).
    """
    guard_fragment_lit = _sql_lit(guard_fragment)
    sql = _do_block(f"""
DECLARE
  v_org_id uuid;
{declare_extra}
BEGIN
  SELECT org_id INTO v_org_id FROM {schema}.{table} LIMIT 1;
  IF v_org_id IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: no existing {schema}.{table} row to borrow an org_id from (a genuinely org-less database)';
  END IF;
{setup_sql}
  BEGIN
    {insert_sql}
    RAISE EXCEPTION 'NOC_PROBE:permitted: INSERT into {schema}.{table} succeeded — the constraint under test did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{guard_fragment_lit}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
""")
    return GuardProbe(
        id=probe_id,
        product=product,
        schema=schema,
        guard_name=guard_name,
        kind="write_refusal",
        migrations=migrations,
        rationale=rationale,
        sql=sql,
    )


# A fresh, collision-proof "código" value for the two probes that need one
# (`codigo` itself, and `imovel_documento_id`'s FK chain, which also needs
# a `codigo` — see the module docstring). Hyphens stripped only for
# readability in error messages; uniqueness comes from gen_random_uuid().
_FRESH_CODIGO_DECL = "v_codigo text := 'NOC-PROBE-' || replace(gen_random_uuid()::text, '-', '');"

_MATRICULA_PROBES: tuple[GuardProbe, ...] = (
    _self_provisioned_frozen_column_probe(
        probe_id="matricula_extracoes.texto_extraido.frozen_after_concluida",
        column="texto_extraido",
        declare_extra="",
        setup_sql=f"""
  INSERT INTO {_SW_SCHEMA}.{_MATRICULA_TABLE} (org_id, user_id, nome_arquivo, status, texto_extraido)
  VALUES (v_org_id, gen_random_uuid(), 'noc-probe.pdf', 'concluida', 'texto de prova do probe')
  RETURNING id INTO v_id;
""",
        bad_value_sql="'NOC-PROBE-' || gen_random_uuid()::text",
        rationale_extra="Self-provisions a throwaway `concluida` row — no ambient fixture required.",
    ),
    _self_provisioned_frozen_column_probe(
        probe_id="matricula_extracoes.codigo.frozen_after_set",
        column="codigo",
        declare_extra=f"  {_FRESH_CODIGO_DECL}",
        setup_sql=f"""
  INSERT INTO {_SW_SCHEMA}.imovel_registry (org_id, codigo_canonical) VALUES (v_org_id, v_codigo);
  INSERT INTO {_SW_SCHEMA}.{_MATRICULA_TABLE} (org_id, user_id, nome_arquivo, status, codigo)
  VALUES (v_org_id, gen_random_uuid(), 'noc-probe.pdf', 'pendente', v_codigo)
  RETURNING id INTO v_id;
""",
        bad_value_sql="COALESCE(codigo, '') || '-noc-probe'",
        rationale_extra=(
            "Self-provisions a throwaway `imovel_registry` row so `codigo`'s "
            "own composite FK (org_id, codigo) -> imovel_registry(org_id, "
            "codigo_canonical) is satisfied without depending on prod already "
            "having a linked extraction (which, as of 2026-09-18, it does not "
            "— this is the exact ambient-data dependency that turned "
            "`no_fixture` into a false, permanent predeploy block)."
        ),
    ),
    _self_provisioned_frozen_column_probe(
        probe_id="matricula_extracoes.imovel_documento_id.frozen_after_set",
        column="imovel_documento_id",
        declare_extra=f"  {_FRESH_CODIGO_DECL}\n  v_doc_id uuid;",
        setup_sql=f"""
  INSERT INTO {_SW_SCHEMA}.imovel_registry (org_id, codigo_canonical) VALUES (v_org_id, v_codigo);
  INSERT INTO {_SW_SCHEMA}.imoveis (org_id, codigo) VALUES (v_org_id, v_codigo);
  INSERT INTO {_SW_SCHEMA}.imovel_documentos
    (org_id, codigo, storage_path, nome_original, mime_type, tamanho_bytes, tipo_documento)
  VALUES (v_org_id, v_codigo, 'noc-probe/path.pdf', 'noc-probe.pdf', 'application/pdf', 0, 'matricula')
  RETURNING id INTO v_doc_id;
  INSERT INTO {_SW_SCHEMA}.{_MATRICULA_TABLE} (org_id, user_id, nome_arquivo, status, codigo, imovel_documento_id)
  VALUES (v_org_id, gen_random_uuid(), 'noc-probe.pdf', 'pendente', v_codigo, v_doc_id)
  RETURNING id INTO v_id;
""",
        bad_value_sql="gen_random_uuid()",
        rationale_extra=(
            "The deepest FK chain in this registry: `imovel_documento_id` -> "
            "imovel_documentos(id), whose OWN composite FK (org_id, codigo) -> "
            "imoveis(org_id, codigo) needs a real imóvel row, AND the sibling "
            "CHECK `imovel_documento_id IS NULL OR codigo IS NOT NULL` needs "
            "`codigo` set too (its own FK to imovel_registry, same as the "
            "`codigo` probe above). All three (imovel_registry, imoveis, "
            "imovel_documentos) are self-provisioned fresh — verified to carry "
            "no INSERT trigger (only a BEFORE UPDATE updated_at-touch on the "
            "first two) and no NOT-NULL column beyond what is set here, so "
            "this INSERT chain has no unaccounted side effect."
        ),
    ),
    _self_provisioned_frozen_column_probe(
        probe_id="matricula_extracoes.arquivo_origem_id.frozen_after_set",
        column="arquivo_origem_id",
        declare_extra="  v_arquivo_id uuid;",
        setup_sql=f"""
  INSERT INTO {_SW_SCHEMA}.matricula_extracao_arquivos (org_id, storage_path, nome_original, mime_type, tamanho_bytes)
  VALUES (v_org_id, 'noc-probe/path.pdf', 'noc-probe.pdf', 'application/pdf', 0)
  RETURNING id INTO v_arquivo_id;
  INSERT INTO {_SW_SCHEMA}.{_MATRICULA_TABLE} (org_id, user_id, nome_arquivo, status, arquivo_origem_id)
  VALUES (v_org_id, gen_random_uuid(), 'noc-probe.pdf', 'pendente', v_arquivo_id)
  RETURNING id INTO v_id;
""",
        bad_value_sql="gen_random_uuid()",
        rationale_extra="Self-provisions a throwaway `matricula_extracao_arquivos` row (no triggers, no further FKs).",
    ),
    _self_provisioned_frozen_column_probe(
        probe_id="matricula_extracoes.substituida_por.frozen_after_set",
        column="substituida_por",
        declare_extra="  v_superseded_id uuid;",
        setup_sql=f"""
  INSERT INTO {_SW_SCHEMA}.{_MATRICULA_TABLE} (org_id, user_id, nome_arquivo, status)
  VALUES (v_org_id, gen_random_uuid(), 'noc-probe-superseded.pdf', 'concluida')
  RETURNING id INTO v_superseded_id;
  INSERT INTO {_SW_SCHEMA}.{_MATRICULA_TABLE} (org_id, user_id, nome_arquivo, status, substituida_por)
  VALUES (v_org_id, gen_random_uuid(), 'noc-probe.pdf', 'concluida', v_superseded_id)
  RETURNING id INTO v_id;
""",
        bad_value_sql="gen_random_uuid()",
        rationale_extra=(
            "Self-referential — provisions its OWN two rows (the "
            "'superseded' row `substituida_por` points at, plus the row "
            "under test) entirely within `matricula_extracoes` itself, no "
            "other table involved."
        ),
    ),
    _self_provisioned_frozen_column_probe(
        probe_id="matricula_extracoes.ruido.frozen_after_concluida",
        column="ruido",
        declare_extra="",
        setup_sql=f"""
  INSERT INTO {_SW_SCHEMA}.{_MATRICULA_TABLE} (org_id, user_id, nome_arquivo, status)
  VALUES (v_org_id, gen_random_uuid(), 'noc-probe.pdf', 'concluida')
  RETURNING id INTO v_id;
""",
        bad_value_sql="'[{\"start\":0,\"end\":1,\"kind\":\"noc_probe\"}]'::jsonb",
        rationale_extra="Self-provisions a throwaway `concluida` row (`ruido` defaults to `[]`) — no ambient fixture required.",
    ),
    # ------------------------------------------------------------------
    # Migration 165 — the boilerplate-line exception, both directions.
    # ------------------------------------------------------------------
    _self_provisioned_write_allowed_probe(
        probe_id="matricula_extracoes.texto_extraido.boilerplate_only_deletion_allowed",
        column="texto_extraido",
        declare_extra="",
        setup_sql=f"""
  INSERT INTO {_SW_SCHEMA}.{_MATRICULA_TABLE} (org_id, user_id, nome_arquivo, status, texto_extraido)
  VALUES (
    v_org_id, gen_random_uuid(), 'noc-probe.pdf', 'concluida',
    E'Valide aqui\\neste documento\\n\\nMat. 3917 - conteudo real do probe'
  )
  RETURNING id INTO v_id;
""",
        good_value_sql="'Mat. 3917 - conteudo real do probe'",
        rationale_extra=(
            "The EUROVILLE-535 shape: two boilerplate lines "
            "('Valide aqui' / 'este documento') and a blank line ahead of "
            "the real content, all deleted in one UPDATE, the real content "
            "line kept byte-identical — exactly what "
            "matricula_texto_e_remocao_boilerplate must return true for."
        ),
    ),
    _self_provisioned_frozen_column_probe(
        probe_id="matricula_extracoes.texto_extraido.non_boilerplate_line_deletion_still_refused",
        column="texto_extraido",
        declare_extra="",
        setup_sql=f"""
  INSERT INTO {_SW_SCHEMA}.{_MATRICULA_TABLE} (org_id, user_id, nome_arquivo, status, texto_extraido)
  VALUES (
    v_org_id, gen_random_uuid(), 'noc-probe.pdf', 'concluida',
    E'Valide aqui\\nLinha real numero um\\nLinha real numero dois'
  )
  RETURNING id INTO v_id;
""",
        bad_value_sql="E'Valide aqui\\nLinha real numero um'",
        rationale_extra=(
            "THE shape that could fool a naive 'is NEW shorter and a "
            "subsequence of OLD' check alone: this rewrite deletes the "
            "boilerplate line's sibling — a genuine, real content line "
            "('Linha real numero dois') — while still being strictly "
            "shorter and a valid in-order subsequence of OLD's lines. "
            "Deletability is per-LINE (matricula_linha_e_boilerplate), not "
            "'the edit looks boilerplate-shaped overall', so this must "
            "still be refused."
        ),
    ),
)


# ---------------------------------------------------------------------------
# Registry — matricula_extracoes_ruido_shape CHECK (migration 136).
# ---------------------------------------------------------------------------

_RUIDO_SHAPE_PROBE = GuardProbe(
    id="matricula_extracoes.ruido.shape_check",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="matricula_extracoes_ruido_shape",
    kind="write_refusal",
    migrations=("136_matricula_ruido_e_abertura.sql",),
    rationale=(
        "A malformed `ruido` element (bad `kind`, `end < start`, negative "
        "`start`, non-array) would silently shift what a generated deed's "
        "quote subtracts, so it is refused at write time rather than "
        "discovered inside a signed instrument. Enforced by the CHECK "
        "constraint `matricula_extracoes_ruido_shape` via the IMMUTABLE "
        "helper `matricula_ruido_valido`."
    ),
    sql=_insert_check_probe(
        schema=_SW_SCHEMA,
        table=_MATRICULA_TABLE,
        columns_sql="org_id, user_id, nome_arquivo, ruido",
        values_sql=(
            "org_id, gen_random_uuid(), 'noc-probe.pdf', "
            "'[{\"start\":5,\"end\":1,\"kind\":\"bogus\"}]'::jsonb"
        ),
        fixture_from=f"{_SW_SCHEMA}.{_MATRICULA_TABLE}",
        fixture_description=f"no row in {_SW_SCHEMA}.{_MATRICULA_TABLE} to borrow an org_id from",
        guard_fragment='constraint "matricula_extracoes_ruido_shape"',
    ),
)


# ---------------------------------------------------------------------------
# Registry — imovel_dados título/ônus "pareado" CHECKs (migration 166,
# replacing 115's confirmado_em-paired ones — see that migration's header
# for why: 154's D1 machine-pending write for these two fields was
# refused by the OLD CHECK, a live prod bug (E2E-IMV-LIVRE), fixed by
# re-keying onto `_origem`). Each probe proves the RE-KEYED constraint
# still refuses a genuinely malformed row (value present, `_origem` NULL)
# — the fix must not have accidentally dropped enforcement entirely.
# ---------------------------------------------------------------------------

_IMOVEL_DADOS_TABLE_166 = "imovel_dados"
_IMOVEL_DADOS_MIGRATIONS = (
    "075_imovel_dados_cartorio.sql",
    "115_matricula_ato_detalhes.sql",
    "166_titulo_onus_confirmado_check_rekey.sql",
)
#: The self-provisioning chain `imovel_dados(org_id, codigo)` needs — its
#: own FK to `imoveis(org_id, codigo)`, which FKs `imovel_registry(org_id,
#: codigo_canonical)` — identical to the `imovel_documento_id` matricula
#: probe's first two steps (verified there to carry no INSERT trigger and
#: no unaccounted NOT-NULL column). Runs INSIDE the generic helper's outer
#: `BEGIN` block (after the org_id borrow it already performs), exactly
#: like every `_self_provisioned_frozen_column_probe.setup_sql` — a plain
#: statement sequence, no nested DECLARE/BEGIN (`v_codigo` must stay in
#: the OUTER scope so `insert_sql`, which runs after this, can still see it).
_IMOVEL_DADOS_DECLARE_EXTRA = (
    "  v_codigo text := 'NOC-PROBE-' || replace(gen_random_uuid()::text, '-', '');"
)
_IMOVEL_DADOS_SETUP_SQL = f"""
  INSERT INTO {_SW_SCHEMA}.imovel_registry (org_id, codigo_canonical) VALUES (v_org_id, v_codigo);
  INSERT INTO {_SW_SCHEMA}.imoveis (org_id, codigo) VALUES (v_org_id, v_codigo);
"""

_TITULO_PAREADO_PROBE = _self_provisioned_insert_check_probe(
    probe_id="imovel_dados.titulo_aquisitivo_texto_pareado.shape_check",
    product="social-wiring",
    schema=_SW_SCHEMA,
    table=_IMOVEL_DADOS_TABLE_166,
    guard_name="imovel_dados_titulo_aquisitivo_texto_pareado",
    declare_extra=_IMOVEL_DADOS_DECLARE_EXTRA,
    setup_sql=_IMOVEL_DADOS_SETUP_SQL,
    insert_sql=(
        f"INSERT INTO {_SW_SCHEMA}.{_IMOVEL_DADOS_TABLE_166} "
        "(org_id, codigo, titulo_aquisitivo_texto, titulo_aquisitivo_texto_origem) "
        "VALUES (v_org_id, v_codigo, 'NOC-PROBE-titulo-sem-origem', NULL);"
    ),
    guard_fragment='constraint "imovel_dados_titulo_aquisitivo_texto_pareado"',
    rationale=(
        "Migration 166 re-keyed this CHECK off `titulo_aquisitivo_texto_origem` "
        "(replacing 115's `_confirmado_em`-paired one, which refused 154's D1 "
        "machine-pending write — the live prod bug E2E-IMV-LIVRE hit) — this "
        "proves the re-keyed constraint still refuses a genuinely malformed "
        "row (a value with no `_origem` at all, machine-pending or "
        "otherwise), so relaxing the constraint for the pending case did not "
        "accidentally drop enforcement entirely."
    ),
    migrations=_IMOVEL_DADOS_MIGRATIONS,
)

_ONUS_CREDOR_PAREADO_PROBE = _self_provisioned_insert_check_probe(
    probe_id="imovel_dados.onus_credor_pareado.shape_check",
    product="social-wiring",
    schema=_SW_SCHEMA,
    table=_IMOVEL_DADOS_TABLE_166,
    guard_name="imovel_dados_onus_credor_pareado",
    declare_extra=_IMOVEL_DADOS_DECLARE_EXTRA,
    setup_sql=_IMOVEL_DADOS_SETUP_SQL,
    insert_sql=(
        f"INSERT INTO {_SW_SCHEMA}.{_IMOVEL_DADOS_TABLE_166} "
        "(org_id, codigo, onus_credor, onus_credor_origem) "
        "VALUES (v_org_id, v_codigo, 'NOC-PROBE-credor-sem-origem', NULL);"
    ),
    guard_fragment='constraint "imovel_dados_onus_credor_pareado"',
    rationale=(
        "Same reasoning and shape as `imovel_dados.titulo_aquisitivo_texto_"
        "pareado.shape_check`, for `onus_credor`."
    ),
    migrations=_IMOVEL_DADOS_MIGRATIONS,
)


# ---------------------------------------------------------------------------
# Registry — imovel_documento_acessos.acao CHECK (109, widened 111/115/150).
# ---------------------------------------------------------------------------

_ACAO_CHECK_PROBE = GuardProbe(
    id="imovel_documento_acessos.acao.shape_check",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="imovel_documento_acessos_acao_check",
    kind="write_refusal",
    migrations=(
        "109_matricula_estruturada.sql",
        "111_matricula_lgpd_followups.sql",
        "115_matricula_ato_detalhes.sql",
        "150_matricula_extracao_vincular_imovel.sql",
    ),
    rationale=(
        "`acao` is a closed vocabulary — every access-log reader (LGPD "
        "exports, the checklist/geração panels) matches on it by exact "
        "string, so a typo'd or free-text value would silently vanish from "
        "every one of them instead of erroring where it was written. "
        "Enforced by the CHECK constraint `imovel_documento_acessos_acao_"
        "check`, widened once per new logged action (109 'view'/'download'/"
        "'delete' -> 111 adds 'text_view' -> 115 adds 'detalhes_view' -> 150 "
        "adds 'imovel_vinculado') without ever loosening it to accept "
        "anything outside the named set."
    ),
    sql=_insert_check_probe(
        schema=_SW_SCHEMA,
        table="imovel_documento_acessos",
        columns_sql="org_id, extracao_id, acao",
        values_sql="org_id, id, 'noc-probe-not-a-real-acao'",
        fixture_from=f"{_SW_SCHEMA}.{_MATRICULA_TABLE}",
        fixture_description=(
            f"no row in {_SW_SCHEMA}.{_MATRICULA_TABLE} to attach a probe "
            "access-log row to (via extracao_id)"
        ),
        guard_fragment='constraint "imovel_documento_acessos_acao_check"',
    ),
)


# ---------------------------------------------------------------------------
# Registry — processo_permissoes.permissao CHECK (401, widened 403/405).
# ---------------------------------------------------------------------------

_PROCESSO_PERMISSAO_CHECK_PROBE = GuardProbe(
    id="processo_permissoes.permissao.shape_check",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="processo_permissoes_permissao_check",
    kind="write_refusal",
    migrations=(
        "401_processo_seguranca.sql",
        "403_processo_rev6_dono_e_contrato.sql",
        "405_processo_rev8_responsavel_padrao.sql",
    ),
    rationale=(
        "`permissao` is a closed vocabulary: every authorization read in the processos module (`minuta.aprovar`, `processos.dono`, the two "
        "org-level responsible capabilities) matches it by exact string, so a typo'd capability row would silently grant nothing instead of "
        "erroring where it was written. Enforced by the CHECK constraint `processo_permissoes_permissao_check`, widened once per new "
        "capability (401 -> 403 -> 405) without ever accepting anything outside the named set."
    ),
    sql=_insert_check_probe(
        schema=_SW_SCHEMA,
        table="processo_permissoes",
        columns_sql="org_id, user_id, permissao",
        values_sql="org_id, user_id, 'noc-probe-not-a-permission'",
        fixture_from=f"{_SW_SCHEMA}.processo_permissoes",
        fixture_description=f"no row in {_SW_SCHEMA}.processo_permissoes to borrow the org and user of",
        guard_fragment='constraint "processo_permissoes_permissao_check"',
    ),
)


_CERTIDAO_ACAO_CHECK_PROBE = GuardProbe(
    id="certidao_resultado_acessos.acao.shape_check",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="certidao_resultado_acessos_acao_check",
    kind="write_refusal",
    migrations=(
        "107_certidoes_estruturadas.sql",
        "196_certidao_releitura.sql",
    ),
    rationale=(
        "`acao` is the certidão LGPD content-read log's closed vocabulary — "
        "readers match it by exact string, so a free-text value would vanish "
        "from every one of them instead of erroring where it was written. "
        "Enforced by the CHECK constraint `certidao_resultado_acessos_acao_"
        "check` (107 'view'/'download'/'delete' -> 196 adds 'releitura'), "
        "never loosened to accept anything outside the named set."
    ),
    sql=_insert_check_probe(
        schema=_SW_SCHEMA,
        table="certidao_resultado_acessos",
        columns_sql="org_id, documento_id, acao",
        values_sql="org_id, id, 'noc-probe-not-a-real-acao'",
        fixture_from=f"{_SW_SCHEMA}.certidao_resultados",
        fixture_description=(
            f"no row in {_SW_SCHEMA}.certidao_resultados to attach a probe "
            "access-log row to (via documento_id)"
        ),
        guard_fragment='constraint "certidao_resultado_acessos_acao_check"',
    ),
)


# ---------------------------------------------------------------------------
# Registry — social_wiring.matricula_abertura_blocos constraints (136).
# ---------------------------------------------------------------------------

_ABERTURA_TABLE = "matricula_abertura_blocos"
_ABERTURA_FIXTURE_FROM = f"{_SW_SCHEMA}.{_MATRICULA_TABLE}"
_ABERTURA_FIXTURE_DESC = f"no row in {_SW_SCHEMA}.{_MATRICULA_TABLE} to attach a probe {_ABERTURA_TABLE} row to"


def _abertura_check_probe(probe_id: str, guard_name: str, campo: str, spans: str, rationale: str) -> GuardProbe:
    return GuardProbe(
        id=probe_id,
        product="social-wiring",
        schema=_SW_SCHEMA,
        guard_name=guard_name,
        kind="write_refusal",
        migrations=("136_matricula_ruido_e_abertura.sql",),
        rationale=rationale,
        sql=_insert_check_probe(
            schema=_SW_SCHEMA,
            table=_ABERTURA_TABLE,
            columns_sql="org_id, extracao_id, campo, char_inicio, char_fim, rotulo_inicio, rotulo_fim",
            values_sql=f"org_id, id, {campo}, {spans}",
            fixture_from=_ABERTURA_FIXTURE_FROM,
            fixture_description=_ABERTURA_FIXTURE_DESC,
            guard_fragment=f'constraint "{guard_name}"',
        ),
    )


_ABERTURA_PROBES: tuple[GuardProbe, ...] = (
    _abertura_check_probe(
        "matricula_abertura_blocos.campo.allowed_values",
        # Unnamed column-level CHECK — Postgres's own auto-naming
        # convention for an unnamed CHECK is `<table>_<column>_check`.
        # NOT verified against a live database in this sandbox (no
        # credentials resolved here) — confirm this literal name via
        # `SELECT conname FROM pg_constraint WHERE conrelid =
        # 'social_wiring.matricula_abertura_blocos'::regclass` before
        # relying on this probe; if it disagrees, only `guard_name` below
        # and the matching `check_migration_guard_has_probe` allowlist (if
        # any) need updating — the probe's own INSERT still exercises the
        # real constraint regardless of what we call it.
        "matricula_abertura_blocos_campo_check",
        campo="'bogus_campo'",
        spans="0, 10, 0, 0",
        rationale=(
            "`campo` is restricted to the four typed abertura sub-spans "
            "(`descricao_imovel`, `cadastro_municipal`, `proprietarios`, "
            "`registro_anterior`) — a fifth value would make the contract's "
            "`objeto` clause resolve against an undefined slot."
        ),
    ),
    _abertura_check_probe(
        "matricula_abertura_blocos.char_span.non_negative_and_ordered",
        "matricula_abertura_blocos_span_valido",
        campo="'descricao_imovel'",
        spans="10, 5, 0, 0",  # char_fim (5) < char_inicio (10)
        rationale=(
            "`char_fim >= char_inicio` — an inverted span would quote the "
            "wrong slice (or none) at contract-render time."
        ),
    ),
    _abertura_check_probe(
        "matricula_abertura_blocos.rotulo_span.within_char_inicio",
        "matricula_abertura_blocos_rotulo_valido",
        campo="'cadastro_municipal'",
        spans="10, 20, 0, 15",  # rotulo_fim (15) > char_inicio (10)
        rationale=(
            "`rotulo_fim <= char_inicio` — the recognised label token "
            "must end before the block's own content starts, or the "
            "docx template's own \"IMÓVEL:\" label would be doubled."
        ),
    ),
)

_ABERTURA_UNIQUE_PROBE = GuardProbe(
    id="matricula_abertura_blocos.extracao_campo.unique",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="idx_sw_matricula_abertura_blocos_campo",
    kind="write_refusal",
    migrations=("136_matricula_ruido_e_abertura.sql",),
    rationale=(
        "One block per field per extraction — a second `IMÓVEL:` would "
        "make \"the property description\" ambiguous, and an ambiguous "
        "legal quote is a defect, not a choice to resolve at read time."
    ),
    sql=_do_block(f"""
DECLARE
  v_extracao_id uuid;
  v_org_id uuid;
BEGIN
  SELECT id, org_id INTO v_extracao_id, v_org_id FROM {_SW_SCHEMA}.{_MATRICULA_TABLE} LIMIT 1;
  IF v_extracao_id IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: {_sql_lit(_ABERTURA_FIXTURE_DESC)}';
  END IF;
  BEGIN
    INSERT INTO {_SW_SCHEMA}.{_ABERTURA_TABLE}
      (org_id, extracao_id, campo, char_inicio, char_fim, rotulo_inicio, rotulo_fim)
    VALUES (v_org_id, v_extracao_id, 'proprietarios', 0, 10, 0, 0);
    INSERT INTO {_SW_SCHEMA}.{_ABERTURA_TABLE}
      (org_id, extracao_id, campo, char_inicio, char_fim, rotulo_inicio, rotulo_fim)
    VALUES (v_org_id, v_extracao_id, 'proprietarios', 20, 30, 20, 20);
    RAISE EXCEPTION 'NOC_PROBE:permitted: duplicate (extracao_id, campo) insert succeeded — the unique guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%idx_sw_matricula_abertura_blocos_campo%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
)


_IMOBILIARIA_CNPJ_UNIQUE_PROBE = GuardProbe(
    id="org_imobiliarias.org_cnpj_ativa.unique",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="uq_sw_org_imobiliarias_org_cnpj_ativa",
    kind="write_refusal",
    migrations=("215_org_imobiliarias.sql",),
    rationale=(
        "Two ACTIVE signing companies of one org with the same CNPJ (digits "
        "compared, so formatting cannot dodge it) would make the contract's "
        "company choice ambiguous; the API pre-checks, this index is the "
        "backstop under a race."
    ),
    sql=_do_block(f"""
DECLARE
  v_org_id uuid;
BEGIN
{_probe_own_org_sql('v_org_id')}  BEGIN
    INSERT INTO {_SW_SCHEMA}.org_imobiliarias (org_id, razao_social, cnpj)
    VALUES (v_org_id, 'noc-probe-a', '11222333000181');
    INSERT INTO {_SW_SCHEMA}.org_imobiliarias (org_id, razao_social, cnpj)
    VALUES (v_org_id, 'noc-probe-b', '11.222.333/0001-81');
    RAISE EXCEPTION 'NOC_PROBE:permitted: duplicate active CNPJ insert succeeded — the unique guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%uq_sw_org_imobiliarias_org_cnpj_ativa%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
)


_PROCESSO_IMOVEL_OCUPADO_UNIQUE_PROBE = GuardProbe(
    id="processo_indice.imovel_ocupado.unique",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="uq_processo_indice_imovel_ocupado",
    kind="write_refusal",
    migrations=("408_processo_imovel_ocupado.sql",),
    rationale=(
        "Two sales of one property that both hold it (accepted, not cancelled/refused) are the double sale; the service pre-checks with a read, "
        "this index inside es_append's transaction is what makes exactly one of two concurrent accepts commit."
    ),
    sql=_do_block(f"""
DECLARE
  v_org_id uuid;
BEGIN
{_probe_own_org_sql('v_org_id')}  BEGIN
    INSERT INTO {_SW_SCHEMA}.processo_indice (org_id, processo_id, imovel_codigo, ocupa_imovel, criado_em, atualizado_em)
    VALUES (v_org_id, gen_random_uuid(), 'NOC-PROBE-IMOVEL', true, now(), now());
    INSERT INTO {_SW_SCHEMA}.processo_indice (org_id, processo_id, imovel_codigo, ocupa_imovel, criado_em, atualizado_em)
    VALUES (v_org_id, gen_random_uuid(), 'NOC-PROBE-IMOVEL', true, now(), now());
    RAISE EXCEPTION 'NOC_PROBE:permitted: two sales holding one property both inserted — the unique guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%uq_processo_indice_imovel_ocupado%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
)


_CLIENTE_ORIGEM_EXCLUIDA_UNIQUE_PROBE = GuardProbe(
    id="cliente_origens_excluidas.origem.unique",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="uq_sw_cliente_origens_excluidas_origem",
    kind="write_refusal",
    migrations=("216_cliente_origens_excluidas.sql",),
    rationale=(
        "One tombstone per source row (origem_tabela, origem_id), globally — "
        "the same identity as cliente_touches; the service upserts, this "
        "index is the backstop under a race."
    ),
    sql=_do_block(f"""
DECLARE
  v_org_id uuid;
BEGIN
{_probe_own_org_sql('v_org_id')}  BEGIN
    INSERT INTO {_SW_SCHEMA}.cliente_origens_excluidas (org_id, origem_tabela, origem_id, cliente_id)
    VALUES (v_org_id, 'leads', 'noc-probe-origem', gen_random_uuid());
    INSERT INTO {_SW_SCHEMA}.cliente_origens_excluidas (org_id, origem_tabela, origem_id, cliente_id)
    VALUES (v_org_id, 'leads', 'noc-probe-origem', gen_random_uuid());
    RAISE EXCEPTION 'NOC_PROBE:permitted: duplicate (origem_tabela, origem_id) insert succeeded — the unique guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%uq_sw_cliente_origens_excluidas_origem%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
)




_JULIA_RELATORIO_DESTINO_USUARIO_PROBE = GuardProbe(
    id="julia_relatorio_destino.usuario_obrigatorio.check",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="julia_relatorio_destino_usuario",
    kind="write_refusal",
    migrations=("313_julia_relatorios.sql",),
    rationale=(
        "The report destination is a USER of the org (its phone is read from noc at send time): `modo = 'usuario'` with no "
        "`usuario_id` would be a destination nobody can resolve, so every report would silently skip its send."
    ),
    sql=_do_block(f"""
DECLARE
  v_org uuid;
BEGIN
{_PROBE_ORG_SETUP}  BEGIN
    INSERT INTO {_SW_SCHEMA}.julia_relatorio_destino (org_id, modo, usuario_id) VALUES (v_org, 'usuario', NULL);
    RAISE EXCEPTION 'NOC_PROBE:permitted: a usuario destination with no usuario_id was accepted — the check did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%julia_relatorio_destino_usuario%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
)


_JULIA_RELATORIO_CHAVE_UNIQUE_PROBE = GuardProbe(
    id="julia_relatorios.org_chave.unique",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="julia_relatorios_org_chave_uk",
    kind="write_refusal",
    migrations=("313_julia_relatorios.sql",),
    rationale=(
        "`chave` is the idempotency key of the action that produced a report/alert: a replayed turn must not store (and send) it "
        "twice; the service pre-checks, this index is the backstop under a race."
    ),
    sql=_do_block(f"""
DECLARE
  v_org_id uuid;
  v_contato_id uuid;
BEGIN
  -- Self-provisioned owner: the walker rolls the whole block back, so the probe contact never
  -- persists. Borrowing an existing julia_contatos row made the probe unverifiable on a DB
  -- where Julia had no contacts yet (prod before go-live, 2026-11-05).
{_probe_own_org_sql('v_org_id')}  INSERT INTO {_SW_SCHEMA}.julia_contatos (org_id, connection_id, chat_id)
  VALUES (v_org_id, gen_random_uuid(), 'noc-probe@c.us')
  RETURNING id INTO v_contato_id;
  BEGIN
    INSERT INTO {_SW_SCHEMA}.julia_relatorios (org_id, contato_id, tipo, texto, chave)
    VALUES (v_org_id, v_contato_id, 'alerta', 'noc-probe-a', 'noc-probe-chave');
    INSERT INTO {_SW_SCHEMA}.julia_relatorios (org_id, contato_id, tipo, texto, chave)
    VALUES (v_org_id, v_contato_id, 'alerta', 'noc-probe-b', 'noc-probe-chave');
    RAISE EXCEPTION 'NOC_PROBE:permitted: duplicate (org, chave) insert succeeded — the unique guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%julia_relatorios_org_chave_uk%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
)


def _vista_saida_probe(id_: str, *, guard_name: str, rationale: str, operacao: str, permitido: str, migration: str = "429_vista_saida.sql") -> GuardProbe:
    """One refused write on the outbound-to-Vista tables (migrations 429 and 440), inside a throwaway org."""
    return GuardProbe(
        id=id_, product="social-wiring", schema=_SW_SCHEMA, guard_name=guard_name, kind="write_refusal",
        migrations=(migration,), rationale=rationale,
        sql=_do_block(f"""
DECLARE
  v_org uuid;
BEGIN
{_PROBE_ORG_SETUP}  BEGIN
    {operacao}
    RAISE EXCEPTION 'NOC_PROBE:permitted: {permitido}';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{guard_name}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
    )


_VISTA_SAIDA_PROBES = (
    _vista_saida_probe(
        "vista_saida_config.modo.check", guard_name="vista_saida_config_modo",
        rationale="The switch that decides whether social-wiring writes to the agency's live CRM has three states; a fourth would be read by nobody "
        "and leave the worker and the screen disagreeing about whether data is leaving.",
        operacao=f"INSERT INTO {_SW_SCHEMA}.vista_saida_config (org_id, modo) VALUES (v_org, 'noc-probe');",
        permitido="an unknown sending state was accepted",
    ),
    _vista_saida_probe(
        "vista_saida_mudancas.alvo.check", guard_name="vista_saida_mudancas_alvo",
        rationale="A captured change names the record it is about: without it the worker could only drop the change silently.",
        operacao=f"INSERT INTO {_SW_SCHEMA}.vista_saida_mudancas (org_id, tipo, modo) VALUES (v_org, 'lead', 'simulacao');",
        permitido="a capture naming no record was accepted",
    ),
    _vista_saida_probe(
        "vista_saida_mudancas.fechada.check", guard_name="vista_saida_mudancas_fechada",
        rationale="A processed capture keeps names and an outcome, never the old personal values (LGPD): the check refuses closing one with them in it.",
        operacao=f"INSERT INTO {_SW_SCHEMA}.vista_saida_mudancas (org_id, tipo, lead_id, modo, antes, processada_em, resultado) "
        "VALUES (v_org, 'lead', gen_random_uuid(), 'simulacao', '{\"noc\": \"probe\"}'::jsonb, now(), 'simulada');",
        permitido="a closed capture kept the old values",
    ),
    _vista_saida_probe(
        "vista_saida_mudancas.org_lead.unique", guard_name="uq_vista_saida_mudancas_lead",
        rationale="A hand-typed lead is sent to Vista at most once: a retried request captures it again, and this index is what stops the second one.",
        operacao=f"INSERT INTO {_SW_SCHEMA}.vista_saida_mudancas (org_id, tipo, lead_id, modo) "
        "SELECT v_org, 'lead', l.id, 'simulacao' FROM (SELECT gen_random_uuid() AS id) l, generate_series(1, 2);",
        permitido="the same lead was captured twice",
    ),
    _vista_saida_probe(
        "vista_saida_config.corretor_existente.check", guard_name="vista_saida_config_corretor_existente", migration="440_vista_saida_validacao.sql",
        rationale="Changing the brokers of a client the agency already had is a decision the owner has not made: only `manter` is accepted until then.",
        operacao=f"INSERT INTO {_SW_SCHEMA}.vista_saida_config (org_id, corretor_existente) VALUES (v_org, 'noc-probe');",
        permitido="an unknown policy for existing clients was accepted",
    ),
    _vista_saida_probe(
        "vista_saida_mudancas.porta.check", guard_name="vista_saida_mudancas_porta", migration="440_vista_saida_validacao.sql",
        rationale="A portal lead reaches Vista by itself: the doors that may capture a lead are a closed list, so a portal can never be one of them.",
        operacao=f"INSERT INTO {_SW_SCHEMA}.vista_saida_mudancas (org_id, tipo, lead_id, modo, porta) "
        "VALUES (v_org, 'lead', gen_random_uuid(), 'simulacao', 'noc-probe');",
        permitido="an unknown door was accepted",
    ),
    _vista_saida_probe(
        "vista_saida_mudancas.resultado.check", guard_name="vista_saida_mudancas_resultado_check", migration="440_vista_saida_validacao.sql",
        rationale="Why a captured lead was not sent is a closed list the screen translates; an unknown reason would be shown to nobody.",
        operacao=f"INSERT INTO {_SW_SCHEMA}.vista_saida_mudancas (org_id, tipo, lead_id, modo, processada_em, resultado) "
        "VALUES (v_org, 'lead', gen_random_uuid(), 'simulacao', now(), 'noc-probe');",
        permitido="an unknown outcome was accepted",
    ),
    _vista_saida_probe(
        "vista_saida_verificacoes.alvo.check", guard_name="vista_saida_verificacoes_alvo", migration="440_vista_saida_validacao.sql",
        rationale="A comparison with Vista is about one lead: without it the count of leads found there would include rows about nobody.",
        operacao=f"INSERT INTO {_SW_SCHEMA}.vista_saida_verificacoes (org_id, momento, resultado) VALUES (v_org, 'comparacao', 'encontrado');",
        permitido="a comparison naming no lead was accepted",
    ),
    _vista_saida_probe(
        "vista_saida_verificacoes.motivo.check", guard_name="vista_saida_verificacoes_motivo", migration="440_vista_saida_validacao.sql",
        rationale="The log is append-only and Vista's error text can quote a person's phone (LGPD): a reason is a code of ours, never free text.",
        operacao=f"INSERT INTO {_SW_SCHEMA}.vista_saida_verificacoes (org_id, momento, resultado, motivo) VALUES (v_org, 'entrega', 'falhou', 'NOC probe 11 9');",
        permitido="free text was accepted as a reason",
    ),
)


_ASSISTANT_VALOR_FORMA_PROBE = GuardProbe(
    id="assistant_valor_eventos.forma.check",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="assistant_valor_eventos_forma",
    kind="write_refusal",
    migrations=("427_assistant_valor_eventos.sql",),
    rationale=(
        "Each value-metric event kind carries the fields its metric is computed from: a `primeira_resposta` without its raw start "
        "(`inicio_em`) or `por` could not be timed, a `visita_confirmada` without a visit id could not be de-duplicated. The check "
        "refuses the half-formed fact where it is written."
    ),
    sql=_do_block(f"""
DECLARE
  v_org uuid;
BEGIN
{_PROBE_ORG_SETUP}  BEGIN
    INSERT INTO {_SW_SCHEMA}.assistant_valor_eventos (org_id, tipo, contato_id, por, atribuicao, ocorrido_em, chave)
    VALUES (v_org, 'primeira_resposta', gen_random_uuid(), 'agente', 'lead', now(), 'noc-probe-forma');
    RAISE EXCEPTION 'NOC_PROBE:permitted: a primeira_resposta with no inicio_em / segundos_corridos was accepted — the check did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%assistant_valor_eventos_forma%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
)


_ASSISTANT_VALOR_CHAVE_UNIQUE_PROBE = GuardProbe(
    id="assistant_valor_eventos.org_chave.unique",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="uq_assistant_valor_eventos_chave",
    kind="write_refusal",
    migrations=("427_assistant_valor_eventos.sql",),
    rationale=(
        "`chave` makes every value-metric write idempotent (one qualified lead per contato, one confirmed visit per visit, one first "
        "reply per contato and kind): a replayed turn must not count twice; the service pre-checks, this index is the backstop under a race."
    ),
    sql=_do_block(f"""
DECLARE
  v_org uuid;
BEGIN
{_PROBE_ORG_SETUP}  BEGIN
    INSERT INTO {_SW_SCHEMA}.assistant_valor_eventos (org_id, tipo, contato_id, gatilho, atribuicao, ocorrido_em, chave)
    VALUES (v_org, 'lead_qualificado', gen_random_uuid(), 'lead_pronto', 'lead', now(), 'noc-probe-chave');
    INSERT INTO {_SW_SCHEMA}.assistant_valor_eventos (org_id, tipo, contato_id, gatilho, atribuicao, ocorrido_em, chave)
    VALUES (v_org, 'lead_qualificado', gen_random_uuid(), 'lead_pronto', 'lead', now(), 'noc-probe-chave');
    RAISE EXCEPTION 'NOC_PROBE:permitted: duplicate (org, chave) insert succeeded — the unique guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%uq_assistant_valor_eventos_chave%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
)


# The append-only guard, TRUNCATE guard and LGPD erasure of assistant_valor_eventos are rendered by the seed fact log
# (`noctusai_lib.domain.fact_log`): `derive_fact_log_probes` derives their probes from the render's marker.


def _ads_insight_windows_check_probe(*, probe_id: str, guard_name: str, level: str, window_kind: str,
                                     rationale: str) -> GuardProbe:
    """SW 382 `ads_insight_windows` CHECK enums: a throwaway row in a probe-owned org (no FK on the table)."""
    return GuardProbe(
        id=probe_id,
        product="social-wiring",
        schema=_SW_SCHEMA,
        guard_name=guard_name,
        kind="write_refusal",
        migrations=("382_meta_ads_ad_insights.sql",),
        rationale=rationale,
        sql=_do_block(f"""
DECLARE
  v_org uuid;
BEGIN
{_table_fixture_check(f"{_SW_SCHEMA}.ads_insight_windows")}{_PROBE_ORG_SETUP}  BEGIN
    INSERT INTO {_SW_SCHEMA}.ads_insight_windows (org_id, object_id, level, window_kind, raw)
    VALUES (v_org, 'noc-probe-ad', '{level}', '{window_kind}', '{{}}'::jsonb);
    RAISE EXCEPTION 'NOC_PROBE:permitted: an out-of-vocabulary row was accepted — {guard_name} did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{guard_name}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
    )


_ADS_INSIGHT_WINDOWS_PROBES = (
    _ads_insight_windows_check_probe(
        probe_id="ads_insight_windows.level.allowed_values",
        guard_name="ads_insight_windows_level_valido",
        level="noc-probe-not-a-level", window_kind="lifetime",
        rationale=(
            "`level` names which Meta object the aggregate measures; the per-property report joins it to ads_objects by "
            "(object_id, level), so a value outside campaign/adset/ad is a row no reader ever finds."
        ),
    ),
    _ads_insight_windows_check_probe(
        probe_id="ads_insight_windows.window_kind.allowed_values",
        guard_name="ads_insight_windows_kind_valido",
        level="ad", window_kind="noc-probe-not-a-kind",
        rationale=(
            "`window_kind` is part of the row's identity (UNIQUE org, object, window_kind) and the report reads "
            "window_kind='lifetime' only; a free-text kind would be a second aggregate per ad that nothing refreshes."
        ),
    ),
)


_M_384 = "384_meta_ads_report_runs.sql"

#: Valid rows of the three 384 tables (each a format string over ``{org}`` = the probe-owned org variable).
_HL_OK = ("org_id, level, date_since, date_until, object_ids, rows_loaded, source",
          "{org}, 'ad', DATE '2026-11-01', DATE '2026-11-05', NULL, 0, 'backfill'")
_BW_OK = ("org_id, scope_key, dims, date_since, date_until, object_ids, rows",
          "{org}, 'ONE1234', 'region', DATE '2026-11-01', DATE '2026-11-05', ARRAY['noc-probe-ad']::text[], "
          "'[]'::jsonb")
_RR_OK = ("org_id, scope_kind, scope_key, window_since, window_until, schema_version, source, coverage_status, "
          "report, created_by_kind",
          "{org}, 'property', 'ONE1234', DATE '2026-11-01', DATE '2026-11-05', 'noctus.meta-ads-kpis/v1', 'app', "
          "'complete', '{{}}'::jsonb, 'system'")


def _r384_insert(table: str, cols_vals: tuple[str, str], **override: str) -> str:
    """An INSERT of a valid row of ``table`` with ``override`` columns replaced by (bad) SQL literals."""
    cols = [c.strip() for c in cols_vals[0].split(",")]
    vals: list[str] = []
    depth, cur = 0, ""
    for ch in cols_vals[1].format(org="v_org"):
        if ch == "," and depth == 0:
            vals.append(cur.strip())
            cur = ""
            continue
        depth += ch in "([" and 1 or 0
        depth -= ch in ")]" and 1 or 0
        cur += ch
    vals.append(cur.strip())
    row = dict(zip(cols, vals))
    row.update(override)
    return f"INSERT INTO {_SW_SCHEMA}.{table} ({', '.join(row)}) VALUES ({', '.join(row.values())})"


def _r384_probe(probe_id: str, *, table: str, guard_name: str, rationale: str, setup_sql: str, op_sql: str,
                match: str, what: str) -> GuardProbe:
    """SW 384 guard: ``setup_sql`` (may be empty) lands valid rows in a probe-owned org, ``op_sql`` is the operation
    the guard must refuse, ``match`` the fragment of the guard's own error."""
    return GuardProbe(
        id=probe_id,
        product="social-wiring",
        schema=_SW_SCHEMA,
        guard_name=guard_name,
        kind="write_refusal",
        migrations=(_M_384,),
        rationale=rationale,
        sql=_do_block(f"""
DECLARE
  v_org uuid;
BEGIN
{_table_fixture_check(f"{_SW_SCHEMA}.{table}")}{_PROBE_ORG_SETUP}{setup_sql}
  BEGIN
    {op_sql};
    RAISE EXCEPTION 'NOC_PROBE:permitted: {what} was accepted - {guard_name} did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{match}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
    )


def _r384_check(probe_id: str, table: str, cols_vals: tuple[str, str], *, guard_name: str, rationale: str,
                **override: str) -> GuardProbe:
    return _r384_probe(probe_id, table=table, guard_name=guard_name, rationale=rationale, setup_sql="",
                       op_sql=_r384_insert(table, cols_vals, **override), match=guard_name,
                       what="an out-of-contract row")


#: Migration 384 (meta-ads-p2r): the ad-level history ledger, the window-breakdown cache and the report runs. The
#: run events + RPCs are the seed transition log, whose rendered guards the seed proves.
_SW_384_PROBES: tuple[GuardProbe, ...] = (
    _r384_check("ads_history_loads.level.allowed_values", "ads_history_loads", _HL_OK,
                guard_name="ads_history_loads_level_valido", level="'campaign'",
                rationale="Coverage is derived per level; only ad-level loads exist, a stray level would be counted as "
                          "ad history by nothing and confuse the derivation."),
    _r384_check("ads_history_loads.source.allowed_values", "ads_history_loads", _HL_OK,
                guard_name="ads_history_loads_source_valido", source="'noc-probe'",
                rationale="`source` says which path loaded the days (daily_sync|backfill|report_window); free text "
                          "breaks the per-path load metrics."),
    _r384_check("ads_history_loads.interval.valid", "ads_history_loads", _HL_OK,
                guard_name="ads_history_loads_intervalo_valido", date_until="DATE '2026-10-01'",
                rationale="An inverted range would be merged into coverage as if days were loaded."),
    _r384_check("ads_history_loads.rows.non_negative", "ads_history_loads", _HL_OK,
                guard_name="ads_history_loads_rows_nao_negativo", rows_loaded="-1",
                rationale="rows_loaded is a count; a negative one corrupts the load-volume metric."),
    _r384_probe("ads_history_loads.append_only", table="ads_history_loads",
                guard_name="ads_history_loads_append_only",
                rationale="The ledger IS the coverage truth: an edited or deleted row silently changes how far back "
                          "history is claimed to be guaranteed.",
                setup_sql=f"  {_r384_insert('ads_history_loads', _HL_OK)};\n",
                op_sql=f"UPDATE {_SW_SCHEMA}.ads_history_loads SET rows_loaded = 1 WHERE org_id = v_org",
                match="ads_history_loads is append-only", what="an UPDATE on ads_history_loads"),
    _r384_check("ads_breakdown_windows.dims.allowed_values", "ads_breakdown_windows", _BW_OK,
                guard_name="ads_breakdown_windows_dims_valido", dims="'country'",
                rationale="The report reads exactly the five breakdowns the live tool pulls; another dims value is a "
                          "cache row no report reads."),
    _r384_check("ads_breakdown_windows.scope.format", "ads_breakdown_windows", _BW_OK,
                guard_name="ads_breakdown_windows_scope_valido", scope_key="'one 1234'",
                rationale="The scope is a property code (ONE + digits, upper-case); a malformed one is never found "
                          "by the report's exact-match read."),
    _r384_check("ads_breakdown_windows.rows.is_array", "ads_breakdown_windows", _BW_OK,
                guard_name="ads_breakdown_windows_rows_array", rows="'{}'::jsonb",
                rationale="`rows` is fed to the KPI engine as a list of Graph rows; an object would crash it."),
    _r384_check("ads_breakdown_windows.interval.valid", "ads_breakdown_windows", _BW_OK,
                guard_name="ads_breakdown_windows_intervalo_valido", date_until="DATE '2026-10-01'",
                rationale="An inverted window is a breakdown of no day."),
    _r384_probe("ads_breakdown_windows.unique_window", table="ads_breakdown_windows",
                guard_name="ads_breakdown_windows_unico",
                rationale="One cached row per (org, property, dims, window): the upsert target; a duplicate makes the "
                          "report pick an arbitrary (possibly stale) breakdown.",
                setup_sql=f"  {_r384_insert('ads_breakdown_windows', _BW_OK)};\n",
                op_sql=_r384_insert("ads_breakdown_windows", _BW_OK),
                match="ads_breakdown_windows_unico", what="a duplicate (org, scope, dims, window) row"),
    _r384_check("ads_report_runs.scope_kind.allowed_values", "ads_report_runs", _RR_OK,
                guard_name="ads_report_runs_scope_kind_valido", scope_kind="'noc-probe-kind'",
                rationale="Runs are listed per (scope_kind, scope_key); an unknown kind is a run no list returns."),
    _r384_check("ads_report_runs.coverage.allowed_values", "ads_report_runs", _RR_OK,
                guard_name="ads_report_runs_coverage_valido", coverage_status="'ok'",
                rationale="coverage_status is the run's state in its transition log and a metric enum "
                          "(complete|partial|no_history)."),
    _r384_check("ads_report_runs.report.is_object", "ads_report_runs", _RR_OK,
                guard_name="ads_report_runs_report_objeto", report="'[]'::jsonb",
                rationale="`report` is the report endpoint's body (an object); the diff and the UI read its keys."),
    _r384_check("ads_report_runs.window.valid", "ads_report_runs", _RR_OK,
                guard_name="ads_report_runs_janela_valida", window_until="DATE '2026-10-01'",
                rationale="An inverted window is a report of no day."),
    _r384_check("ads_report_runs.scope_key.length", "ads_report_runs", _RR_OK,
                guard_name="ads_report_runs_scope_key_tamanho", scope_key="''",
                rationale="An empty scope key is a run no list (scope_key = ...) ever returns."),
    _r384_check("ads_report_runs.schema_version.length", "ads_report_runs", _RR_OK,
                guard_name="ads_report_runs_schema_tamanho", schema_version="''",
                rationale="schema_version tells the diff which engine contract the stored report follows; empty = "
                          "an uncomparable run."),
    _r384_check("ads_report_runs.source.allowed_values", "ads_report_runs", _RR_OK,
                guard_name="ads_report_runs_source_valido", source="'mcp'",
                rationale="Only the app computes stored runs today; another source would be a run whose numbers no "
                          "code path in the app produced."),
    _r384_check("ads_report_runs.created_by_kind.allowed_values", "ads_report_runs", _RR_OK,
                guard_name="ads_report_runs_created_by_kind_valido", created_by_kind="'anon'",
                rationale="Who asked for a run is an enum (user|integration|system), matching the run event's "
                          "actor_kind; free text breaks the per-actor run metric."),
    _r384_probe("ads_report_runs.immutable", table="ads_report_runs", guard_name="ads_report_runs_immutable",
                rationale="A run is history as it was computed; an edited run makes every later run-over-run diff "
                          "lie about what changed.",
                setup_sql=f"  {_r384_insert('ads_report_runs', _RR_OK)};\n",
                op_sql=f"UPDATE {_SW_SCHEMA}.ads_report_runs SET scope_key = scope_key WHERE org_id = v_org",
                match="ads_report_runs is immutable", what="an UPDATE on ads_report_runs"),
)

_JULIA_POST_INSTAGRAM_SHORTCODE_PROBE = GuardProbe(
    id="julia_post_instagram_imovel.shortcode.check",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="julia_post_instagram_imovel_shortcode_check",
    kind="write_refusal",
    migrations=("356_julia_post_instagram_imovel.sql",),
    rationale=(
        "The shortcode is what a lead's Instagram link is matched against: a malformed one (spaces, a URL, too short) is a row "
        "no link can ever resolve, so Julia would silently never find the listing it was mapped to."
    ),
    sql=_do_block(f"""
DECLARE
  v_org uuid;
BEGIN
{_PROBE_ORG_SETUP}  BEGIN
    INSERT INTO {_SW_SCHEMA}.julia_post_instagram_imovel (org_id, shortcode, codigo_imovel) VALUES (v_org, 'bad code!', 'AP1');
    RAISE EXCEPTION 'NOC_PROBE:permitted: a malformed shortcode was accepted — the check did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%julia_post_instagram_imovel_shortcode_check%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
)


_VISITA_MOTIVO_CHECK_PROBE = GuardProbe(
    id="visitas.nao_realizada_motivo.allowed_values",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="visitas_nao_realizada_motivo_valido",
    kind="write_refusal",
    migrations=("219_visita_feedback.sql",),
    rationale=(
        "`nao_realizada_motivo` is a closed vocabulary — the funnel metric "
        "(GET /api/metricas/atendimentos) groups missed visits by it, so a "
        "free-text value would split one reason across spellings instead of "
        "erroring where it was written."
    ),
    sql=_insert_check_probe(
        schema=_SW_SCHEMA,
        table="visitas",
        columns_sql="org_id, roteiro_id, codigo, ordem, nao_realizada_motivo",
        values_sql="org_id, roteiro_id, codigo, 9999, 'noc-probe-not-a-motivo'",
        fixture_from=f"{_SW_SCHEMA}.visitas",
        fixture_description=(
            f"no row in {_SW_SCHEMA}.visitas to borrow an FK-valid "
            "(roteiro_id, codigo) from"
        ),
        guard_fragment='constraint "visitas_nao_realizada_motivo_valido"',
    ),
)


# NOTE: the 258 `whatsapp_connections_agente_exige_autorizados` CHECK (and its probe) were retired by SW migration 318 -- the
# One Chat operator bot is gone, so Julia needs no authorized number (CONTRACT julia-line B3). A probe for a dropped guard
# would report `permitted` forever, so it is deleted, not kept.

_CS_POST_EVENTO_TIPO_PROBE = GuardProbe(
    id="cs_post_eventos.tipo.valores",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="cs_post_eventos_tipo_check",
    kind="write_refusal",
    migrations=("353_cs_post_insumos_apagados.sql",),
    rationale=(
        "`tipo` is the closed vocabulary of the CoreStudio post event ledger (EOA): the lifecycle metrics (publish, raw-input "
        "deletion `insumos_apagados`) group by it, so a free-text value must error where it is written. The ledger has no FK "
        "(an event outlives its row), so a throwaway row borrows only an org id and a fresh post id."
    ),
    sql=_insert_check_probe(
        schema=_SW_SCHEMA,
        table="cs_post_eventos",
        columns_sql="org_id, post_id, tipo",
        values_sql="id, gen_random_uuid(), 'noc-probe-not-a-tipo'",
        fixture_from="public.organizations",
        fixture_description="no row in public.organizations to borrow an org id from",
        guard_fragment='constraint "cs_post_eventos_tipo_check"',
    ),
)


_JULIA_MENSAGEM_ORIGEM_PROBE = GuardProbe(
    id="conversation_messages.origem.valores",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="conversation_messages_origem_check",
    kind="write_refusal",
    migrations=("318_julia_linha_roteamento.sql",),
    rationale=(
        "`origem` (lead | julia | humano | interno) is what the human-takeover rule reads to tell SW's own echo "
        "(Julia's bubble, a system staff notice) from a person typing: an unknown value would be read as 'not mine' and "
        "pause a lead's chat, or the reverse. CHECK fires before any FK/unique, so a throwaway row borrowing an existing "
        "org_id is safe."
    ),
    sql=_insert_check_probe(
        schema=_SW_SCHEMA,
        table="conversation_messages",
        columns_sql="org_id, session_id, direction, body, origem",
        values_sql="org_id, 'noc-probe', 'inbound', 'noc-probe', 'bogus'",
        fixture_from=f"{_SW_SCHEMA}.whatsapp_connections",
        fixture_description=f"no row in {_SW_SCHEMA}.whatsapp_connections to borrow an org_id from",
        guard_fragment='constraint "conversation_messages_origem_check"',
    ),
)


_JULIA_CHAT_CATEGORIA_PROBE = GuardProbe(
    id="whatsapp_chats.categoria.valores",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="whatsapp_chats_categoria_check",
    kind="write_refusal",
    migrations=("318_julia_linha_roteamento.sql",),
    rationale=(
        "`categoria` (lead | equipe) is the privacy gate that keeps a colleague's chat away from Julia "
        "(`avaliar_elegibilidade` refuses `equipe`): an unknown value would be read as neither and fall through to the lead "
        "path. CHECK fires before the (connection_id, chat_id) key, so a throwaway row borrowing an existing connection is safe."
    ),
    sql=_insert_check_probe(
        schema=_SW_SCHEMA,
        table="whatsapp_chats",
        columns_sql="connection_id, org_id, chat_id, categoria",
        values_sql="id, org_id, 'noc-probe', 'bogus'",
        fixture_from=f"{_SW_SCHEMA}.whatsapp_connections",
        fixture_description=f"no row in {_SW_SCHEMA}.whatsapp_connections to borrow an (id, org_id) from",
        guard_fragment='constraint "whatsapp_chats_categoria_check"',
    ),
)


_JULIA_AGENTE_EXIGE_ATIVADO_EM_PROBE = GuardProbe(
    id="whatsapp_connections.agente_leads_ativo.exige_ativado_em",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="whatsapp_connections_agente_exige_ativado_em",
    kind="write_refusal",
    migrations=("258_lais_agente_roteamento.sql",),
    rationale=(
        "A chat reaches Julia only if it did not exist before `agente_leads_ativado_em` "
        "(contract 11.1): a connection with Julia on and no such timestamp (or no agent key) "
        "would make the eligibility rule undecidable. The routing code fails closed on it; "
        "this CHECK makes the state unrepresentable."
    ),
    sql=_insert_check_probe(
        schema=_SW_SCHEMA,
        table="whatsapp_connections",
        columns_sql=(
            "org_id, user_id, label, base_url, encrypted_api_key, webhook_token, "
            "authorized_numbers, agente_leads_ativo, agente_leads_ativado_em, agente_leads_key"
        ),
        values_sql=(
            "org_id, user_id, 'noc-probe', 'https://noc-probe.invalid', 'x', 'noc-probe-token', "
            "'[\"+5511999990000\"]'::jsonb, true, NULL, 'lead-imob'"
        ),
        fixture_from=f"{_SW_SCHEMA}.whatsapp_connections",
        fixture_description=(
            f"no row in {_SW_SCHEMA}.whatsapp_connections to borrow an (org_id, user_id) from"
        ),
        guard_fragment='constraint "whatsapp_connections_agente_exige_ativado_em"',
    ),
)


_JULIA_CONEXAO_TRANSPORTE_PROBE = GuardProbe(
    id="whatsapp_connections.transporte.valido",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="whatsapp_connections_transporte_valido",
    kind="write_refusal",
    migrations=("275_lais_cloud.sql",),
    rationale=(
        "The transport of a line is `waha` or `cloud`; it decides whether a template / mass send may leave "
        "at all (contract A6). An unknown value would be read as neither and could fall through to the "
        "wrong sender. CHECK fires before the unique indexes, so a throwaway row borrowing an existing "
        "(org_id, user_id) is safe."
    ),
    sql=_insert_check_probe(
        schema=_SW_SCHEMA,
        table="whatsapp_connections",
        columns_sql="org_id, user_id, label, base_url, encrypted_api_key, webhook_token, transporte",
        values_sql="org_id, user_id, 'noc-probe', 'https://noc-probe.invalid', 'x', 'noc-probe-token', 'bogus'",
        fixture_from=f"{_SW_SCHEMA}.whatsapp_connections",
        fixture_description=(
            f"no row in {_SW_SCHEMA}.whatsapp_connections to borrow an (org_id, user_id) from"
        ),
        guard_fragment='constraint "whatsapp_connections_transporte_valido"',
    ),
)


_JULIA_CONEXAO_SESSAO_UNICA_PROBE = GuardProbe(
    id="whatsapp_connections.waha_session.unique",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="uq_sw_whatsapp_connections_waha_session",
    kind="write_refusal",
    migrations=("321_whatsapp_connections_session_unique_hide_secrets.sql",),
    rationale=(
        "One WAHA session = one line across ALL orgs: two lines on the same (base_url, session_name) read each other's chats and send "
        "as each other's number. The create route pre-checks (409 `sessao_ja_vinculada`); this partial UNIQUE index is the backstop "
        "under a race. Two throwaway WAHA rows (distinct label + webhook_token, so no OTHER unique fires first) borrow an "
        "existing (org_id, user_id)."
    ),
    sql=_do_block(f"""
DECLARE
  v_org_id uuid;
  v_user_id uuid;
BEGIN
  SELECT org_id, user_id INTO v_org_id, v_user_id FROM {_SW_SCHEMA}.whatsapp_connections LIMIT 1;
  IF v_org_id IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: no row in {_SW_SCHEMA}.whatsapp_connections to borrow an (org_id, user_id) from';
  END IF;
  BEGIN
    INSERT INTO {_SW_SCHEMA}.whatsapp_connections (org_id, user_id, label, base_url, session_name, encrypted_api_key, webhook_token, transporte)
    VALUES (v_org_id, v_user_id, 'noc-probe-a', 'https://noc-probe.invalid', 'noc-probe-session', 'x', 'noc-probe-token-a', 'waha');
    INSERT INTO {_SW_SCHEMA}.whatsapp_connections (org_id, user_id, label, base_url, session_name, encrypted_api_key, webhook_token, transporte)
    VALUES (v_org_id, v_user_id, 'noc-probe-b', 'https://noc-probe.invalid', 'noc-probe-session', 'x', 'noc-probe-token-b', 'waha');
    RAISE EXCEPTION 'NOC_PROBE:permitted: two WAHA lines on one session succeeded — the unique guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%uq_sw_whatsapp_connections_waha_session%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
)


_ORG_MEMBERSHIP_ENDED_IFF_REMOVED_PROBE = GuardProbe(
    id="org_memberships.ended_at.iff_removed",
    product="core",
    schema="public",
    guard_name="org_memberships_ended_iff_removed",
    kind="write_refusal",
    migrations=("079_org_memberships.sql",),
    rationale=(
        "A membership is ended exactly when it is `removed`. A `removed` row with "
        "no `ended_at` (or an active one with it) would let the org picker and the "
        "RLS re-check disagree about whether someone still belongs to an org — the "
        "revocation the multi-org model relies on. CHECK fires before the "
        "(user_id, org_id) unique index, so borrowing an existing profile's pair is safe."
    ),
    sql=_insert_check_probe(
        schema="public",
        table="org_memberships",
        columns_sql="user_id, org_id, org_role, status, ended_at",
        values_sql="id, org_id, 'member', 'removed', NULL",
        fixture_from="public.noctus_users",
        fixture_description="no row in public.noctus_users to borrow a (user_id, org_id) from",
        guard_fragment='constraint "org_memberships_ended_iff_removed"',
    ),
)


_NOCTUS_USERS_TELEFONE_E164_PROBE = GuardProbe(
    id="noctus_users.telefone.e164",
    product="core",
    schema="public",
    guard_name="noctus_users_telefone_e164",
    kind="write_refusal",
    migrations=("096_noctus_users_telefone.sql",),
    rationale=(
        "The platform user's WhatsApp number (public.noctus_users.telefone) is the single source "
        "of truth every product resolves a user id against. The backend normalizes to E.164 "
        "before writing; the CHECK is the backstop so no other writer can store a spelling that "
        "never matches or dials. Proven by UPDATE-ing an existing profile to a non-E.164 value."
    ),
    sql=_do_block("""
BEGIN
  IF NOT EXISTS (SELECT 1 FROM public.noctus_users) THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: no row in public.noctus_users to probe telefone on';
  END IF;
  BEGIN
    UPDATE public.noctus_users SET telefone = '(11) 99457-3387'
     WHERE id = (SELECT id FROM public.noctus_users LIMIT 1);
    RAISE EXCEPTION 'NOC_PROBE:permitted: UPDATE of noctus_users.telefone succeeded — the CHECK did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%constraint "noctus_users_telefone_e164"%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
)


_DESTAQUE_MIGRATION = "105_products_exibir_no_site.sql"


def _destaque_refusal_probe(
    *, probe_id: str, guard_name: str, rationale: str, update_sql: str, min_rows: int = 1
) -> GuardProbe:
    """One `products.destaque_no_site` guard probe: `update_sql` must be refused by `guard_name`.

    UPDATE (not INSERT) on existing catalog rows, like the telefone probe: a refused statement
    never fires the statement-level scope-sync trigger, and the wrapper rolls everything back.
    """
    return GuardProbe(
        id=probe_id,
        product="core",
        schema="public",
        guard_name=guard_name,
        kind="write_refusal",
        migrations=(_DESTAQUE_MIGRATION,),
        rationale=rationale,
        sql=_do_block(f"""
BEGIN
  IF (SELECT count(*) FROM public.products WHERE exibir_no_site) < {min_rows} THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: needs at least {min_rows} visible row(s) in public.products';
  END IF;
  BEGIN
    {update_sql}
    RAISE EXCEPTION 'NOC_PROBE:permitted: the UPDATE succeeded — {guard_name} did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%"{guard_name}"%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
    )


_PRODUCTS_DESTAQUE_PROBES = (
    _destaque_refusal_probe(
        probe_id="products.destaque_no_site.range",
        guard_name="products_destaque_no_site_range",
        rationale=(
            "The landing features at most six products; the position IS the display order, so it "
            "must be 1..6. The admin write path refuses a 7th in pt-BR first; this CHECK is the "
            "backstop for every other writer. Proven by UPDATE-ing a catalog row to position 7."
        ),
        update_sql=(
            "UPDATE public.products SET destaque_no_site = 7 "
            "WHERE id = (SELECT id FROM public.products WHERE exibir_no_site LIMIT 1);"
        ),
    ),
    _destaque_refusal_probe(
        probe_id="products.destaque_no_site.requires_exibir",
        guard_name="products_destaque_requires_exibir",
        rationale=(
            "A product hidden from the site (exibir_no_site=false) must never be featured on it. "
            "Proven by UPDATE-ing a visible row to hidden AND featured in one statement."
        ),
        update_sql=(
            "UPDATE public.products SET exibir_no_site = false, destaque_no_site = 1 "
            "WHERE id = (SELECT id FROM public.products WHERE exibir_no_site LIMIT 1);"
        ),
    ),
    _destaque_refusal_probe(
        probe_id="products.destaque_no_site.unique_position",
        guard_name="products_destaque_no_site_uniq",
        rationale=(
            "Two products can never share a featured position (it is the display order); the "
            "admin path refuses a duplicate in pt-BR and never swaps silently. Proven by "
            "UPDATE-ing two visible rows to the same position in ONE statement."
        ),
        min_rows=2,
        update_sql=(
            "UPDATE public.products SET destaque_no_site = 2 WHERE id IN "
            "(SELECT id FROM public.products WHERE exibir_no_site ORDER BY id LIMIT 2);"
        ),
    ),
)


_ROTEIRO_FEEDBACK_STATUS_CHECK_PROBE = GuardProbe(
    id="roteiros.feedback_status.allowed_values",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="roteiros_feedback_status_valido",
    kind="write_refusal",
    migrations=("219_visita_feedback.sql",),
    rationale=(
        "`feedback_status` is the two-state 'visita aconteceu?' flag the "
        "daily prompt and the pending list filter on by exact string; a "
        "third spelling would make a roteiro invisible to both."
    ),
    sql=_insert_check_probe(
        schema=_SW_SCHEMA,
        table="roteiros",
        columns_sql="org_id, atendimento_id, feedback_status",
        values_sql="org_id, atendimento_id, 'noc-probe-not-a-status'",
        fixture_from=f"{_SW_SCHEMA}.roteiros",
        fixture_description=(
            f"no row in {_SW_SCHEMA}.roteiros to borrow an FK-valid "
            "atendimento_id from"
        ),
        guard_fragment='constraint "roteiros_feedback_status_valido"',
    ),
)


_CS_RESEARCH_ITEM_UNIQUE_PROBE = GuardProbe(
    id="cs_research_items.marca_variable_content.unique",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="cs_research_items_dedupe_uq",
    kind="write_refusal",
    migrations=("217_cs_research.sql",),
    rationale=(
        "Minha Pesquisa dedupe: one item per (marca, variable, lower(content)) "
        "so a case-variant re-add is a no-op, never a second row; the service "
        "pre-checks and reports it as skipped, this index is the backstop "
        "under a race."
    ),
    sql=_do_block(f"""
DECLARE
  v_org_id uuid;
  v_marca_id uuid;
BEGIN
{_probe_own_org_sql('v_org_id', marca_var='v_marca_id', marca_slug='noc-probe-pesquisa')}
  BEGIN
    INSERT INTO {_SW_SCHEMA}.cs_research_items (org_id, marca_id, variable_slug, content, status, origin)
    VALUES (v_org_id, v_marca_id, 'GPT', 'noc probe item', 'approved', 'manual');
    INSERT INTO {_SW_SCHEMA}.cs_research_items (org_id, marca_id, variable_slug, content, status, origin)
    VALUES (v_org_id, v_marca_id, 'GPT', 'NOC PROBE ITEM', 'pending', 'ai_classified');
    RAISE EXCEPTION 'NOC_PROBE:permitted: case-variant duplicate item insert succeeded — the unique guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%cs_research_items_dedupe_uq%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
)


_CS_WAVE2_MIGRATION = "221_cs_research_extraction.sql"


def _cs_wave2_unique_probe(*, probe_id: str, guard_name: str, setup: str, first: str, second: str, rationale: str) -> GuardProbe:
    """Duplicate-insert probe for a migration-221 unique index (rolled back)."""
    return GuardProbe(
        id=probe_id,
        product="social-wiring",
        schema=_SW_SCHEMA,
        guard_name=guard_name,
        kind="write_refusal",
        migrations=("217_cs_research.sql", _CS_WAVE2_MIGRATION),
        rationale=rationale,
        sql=_do_block(f"""
DECLARE
  v_org_id uuid;
  v_marca_id uuid;
  v_job_id uuid;
  v_topic_id uuid;
BEGIN
{_probe_own_org_sql('v_org_id', marca_var='v_marca_id', marca_slug='noc-probe-pesquisa-w2')}
{setup}
  BEGIN
{first}
{second}
    RAISE EXCEPTION 'NOC_PROBE:permitted: duplicate insert succeeded — the unique guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{guard_name}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
    )


_CS_JOB_INS = (
    f"    INSERT INTO {_SW_SCHEMA}.cs_extraction_jobs (org_id, marca_id, created_by, tipos, status, posts) "
    "VALUES (v_org_id, v_marca_id, '00000000-0000-0000-0000-00000000f0a1', ARRAY['pesquisa'], '{st}', '[]'::jsonb);"
)
_CS_JOB_SETUP = (
    f"  INSERT INTO {_SW_SCHEMA}.cs_extraction_jobs (org_id, marca_id, created_by, tipos, status, posts) "
    "VALUES (v_org_id, v_marca_id, '00000000-0000-0000-0000-00000000f0a2', ARRAY['pesquisa'], 'completed', '[]'::jsonb) "
    "RETURNING id INTO v_job_id;"
)
_CS_TOPIC_INS = (
    f"  INSERT INTO {_SW_SCHEMA}.cs_viral_topics (org_id, marca_id, topic, status, origin) "
    "VALUES (v_org_id, v_marca_id, '{t}', 'approved', 'manual')"
)

_CS_WAVE2_PROBES: tuple[GuardProbe, ...] = (
    _cs_wave2_unique_probe(
        probe_id="cs_viral_topics.marca_topic.unique",
        guard_name="cs_viral_topics_marca_topic_uq",
        setup="",
        first=_CS_TOPIC_INS.format(t="noc probe topic") + ";",
        second=_CS_TOPIC_INS.format(t="NOC PROBE TOPIC") + ";",
        rationale="One viral topic per (marca, lower(topic)); a case-variant re-add is a no-op, never a second row.",
    ),
    _cs_wave2_unique_probe(
        probe_id="cs_extraction_jobs.one_active_per_user.unique",
        guard_name="cs_extraction_jobs_one_active_per_user_uq",
        setup="",
        first=_CS_JOB_INS.format(st="queued"),
        second=_CS_JOB_INS.format(st="running"),
        rationale=(
            "At most one queued/running extraction per user, enforced in the database so two "
            "concurrent submits cannot both pass (the service maps the refusal to 409)."
        ),
    ),
    _cs_wave2_unique_probe(
        probe_id="cs_viral_topic_sources.post.unique",
        guard_name="cs_viral_topic_sources_post_uq",
        setup=_CS_TOPIC_INS.format(t="noc probe src topic") + "\n  RETURNING id INTO v_topic_id;",
        first=(
            f"    INSERT INTO {_SW_SCHEMA}.cs_viral_topic_sources (org_id, topic_id, source_kind, source_id) "
            "VALUES (v_org_id, v_topic_id, 'mc_post', 'noc-probe-post');"
        ),
        second=(
            f"    INSERT INTO {_SW_SCHEMA}.cs_viral_topic_sources (org_id, topic_id, source_kind, source_id) "
            "VALUES (v_org_id, v_topic_id, 'mc_post', 'noc-probe-post');"
        ),
        rationale="A post backs a topic at most once (NULL account_id coalesced), so re-extraction cannot duplicate sources.",
    ),
    _cs_wave2_unique_probe(
        probe_id="cs_extraction_post_runs.post.unique",
        guard_name="cs_extraction_post_runs_post_uq",
        setup=_CS_JOB_SETUP,
        first=(
            f"    INSERT INTO {_SW_SCHEMA}.cs_extraction_post_runs (org_id, marca_id, extracao_id, tipo, source_kind, source_id, status) "
            "VALUES (v_org_id, v_marca_id, v_job_id, 'pesquisa', 'mc_post', 'noc-probe-post', 'done');"
        ),
        second=(
            f"    INSERT INTO {_SW_SCHEMA}.cs_extraction_post_runs (org_id, marca_id, extracao_id, tipo, source_kind, source_id, status) "
            "VALUES (v_org_id, v_marca_id, v_job_id, 'pesquisa', 'mc_post', 'noc-probe-post', 'done');"
        ),
        rationale="One run row per (job, tipo, post): a retried handler resumes instead of paying the LLM twice.",
    ),
)


# ---------------------------------------------------------------------------
# Registry — social_wiring CoreStudio Geracao guards (migration 229).
# ---------------------------------------------------------------------------

_CS_GERACAO_MIGRATION = "229_cs_geracao.sql"
_CS_G_PERFIL_INS = (
    f"INSERT INTO {_SW_SCHEMA}.cs_perfis_monitorados (org_id, handle) "
    "VALUES (v_org_id, '{h}')"
)
_CS_G_VIRAL_INS = (
    f"INSERT INTO {_SW_SCHEMA}.cs_virais (org_id, perfil_id, ig_media_id) "
    "VALUES (v_org_id, v_perfil_id, '{m}')"
)
_CS_G_REF_INS = (
    f"INSERT INTO {_SW_SCHEMA}.cs_biblioteca_referencias (org_id, marca_id, modo, perfil_id, viral_id) "
    "VALUES (v_org_id, v_marca_id, {vals})"
)
_CS_G_LOTE_INS = (
    f"INSERT INTO {_SW_SCHEMA}.cs_headline_lotes (org_id, marca_id, created_by, origem, status) "
    "VALUES (v_org_id, v_marca_id, '00000000-0000-0000-0000-00000000f0b1', '{o}', '{st}')"
)


def _twice(stmt: str) -> str:
    """The same write twice, indented for the probe's inner block."""
    return f"    {stmt};\n    {stmt};"


def _cs_geracao_probe(
    *, probe_id: str, guard_name: str, setup: str, statements: str, permitted_msg: str, rationale: str,
    migration: str = _CS_GERACAO_MIGRATION,
) -> GuardProbe:
    """Refusal probe for a migration-229 guard (rolled back). `statements`
    run inside the inner block; the LAST one must be the refused write."""
    return GuardProbe(
        id=probe_id,
        product="social-wiring",
        schema=_SW_SCHEMA,
        guard_name=guard_name,
        kind="write_refusal",
        migrations=(migration,),
        rationale=rationale,
        sql=_do_block(f"""
DECLARE
  v_org_id uuid;
  v_marca_id uuid;
  v_perfil_id uuid;
  v_viral_id uuid;
BEGIN
{_probe_own_org_sql('v_org_id', marca_var='v_marca_id', marca_slug='noc-probe-geracao')}
{setup}
  BEGIN
{statements}
    RAISE EXCEPTION 'NOC_PROBE:permitted: {permitted_msg} - the guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{guard_name}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
    )


_CS_G_SETUP_PERFIL = "  " + _CS_G_PERFIL_INS.format(h="noc.probe.geracao") + "\n  RETURNING id INTO v_perfil_id;"
_CS_G_SETUP_VIRAL = (
    _CS_G_SETUP_PERFIL + "\n  " + _CS_G_VIRAL_INS.format(m="noc-probe-media") + "\n  RETURNING id INTO v_viral_id;"
)

_CS_BIBLIOTECA_OPTOUTS_MIGRATION = "233_cs_biblioteca_optouts.sql"

_CS_GERACAO_PROBES: tuple[GuardProbe, ...] = (
    _cs_geracao_probe(
        probe_id="cs_biblioteca_optouts.handle.unique",
        guard_name="cs_biblioteca_optouts_handle_uq",
        setup="",
        statements=_twice(
            f"INSERT INTO {_SW_SCHEMA}.cs_biblioteca_optouts (handle, origem) VALUES ('noc.probe.optout', 'admin')"
        ),
        permitted_msg="duplicate platform-wide opt-out handle insert succeeded",
        rationale="One opt-out per handle platform-wide: a creator's opt-out binds every org and a re-add is a no-op.",
        migration=_CS_BIBLIOTECA_OPTOUTS_MIGRATION,
    ),
    _cs_geracao_probe(
        probe_id="cs_perfis_monitorados.org_rede_handle.unique",
        guard_name="cs_perfis_monitorados_org_handle_uq",
        setup="",
        statements=_twice(_CS_G_PERFIL_INS.format(h="noc.probe.dup")),
        permitted_msg="duplicate (org, rede, handle) profile insert succeeded",
        rationale="One monitored profile per (org, rede, handle): a re-add is a no-op, never a second sync target.",
    ),
    _cs_geracao_probe(
        probe_id="cs_virais.perfil_media.unique",
        guard_name="cs_virais_perfil_media_uq",
        setup=_CS_G_SETUP_PERFIL,
        statements=_twice(_CS_G_VIRAL_INS.format(m="noc-probe-dup")),
        permitted_msg="duplicate (perfil, ig_media_id) viral insert succeeded",
        rationale="One viral row per (perfil, ig_media_id): a re-sync upserts instead of duplicating a post.",
    ),
    _cs_geracao_probe(
        probe_id="cs_biblioteca_referencias.modo_alvo.check",
        guard_name="cs_biblioteca_referencias_modo_alvo",
        setup=_CS_G_SETUP_PERFIL,
        statements="    " + _CS_G_REF_INS.format(vals="'perfil', NULL, NULL") + ";",
        permitted_msg="modo=perfil reference with no perfil_id succeeded",
        rationale="modo=perfil XOR modo=video: a reference must name exactly the target its mode implies.",
    ),
    _cs_geracao_probe(
        probe_id="cs_biblioteca_referencias.marca_perfil.unique",
        guard_name="cs_biblioteca_referencias_perfil_uq",
        setup=_CS_G_SETUP_PERFIL,
        statements=_twice(_CS_G_REF_INS.format(vals="'perfil', v_perfil_id, NULL")),
        permitted_msg="duplicate (marca, perfil) reference insert succeeded",
        rationale="One perfil reference per (marca, perfil) in the per-marca allow-list.",
    ),
    _cs_geracao_probe(
        probe_id="cs_biblioteca_referencias.marca_video.unique",
        guard_name="cs_biblioteca_referencias_video_uq",
        setup=_CS_G_SETUP_VIRAL,
        statements=_twice(_CS_G_REF_INS.format(vals="'video', NULL, v_viral_id")),
        permitted_msg="duplicate (marca, viral) reference insert succeeded",
        rationale="One video reference per (marca, viral) in the per-marca allow-list.",
    ),
    _cs_geracao_probe(
        probe_id="cs_headline_lotes.one_active_per_user.unique",
        guard_name="cs_headline_lotes_um_ativo_por_usuario_uq",
        setup="",
        statements=(
            "    " + _CS_G_LOTE_INS.format(o="form_me", st="criando") + ";\n"
            "    " + _CS_G_LOTE_INS.format(o="form_me", st="processando") + ";"
        ),
        permitted_msg="second active manual headline batch for one user succeeded",
        rationale=(
            "At most one criando/processando manual headline batch per user, enforced in the database "
            "so two concurrent submits cannot both pass (sugestao_auto batches are exempt)."
        ),
    ),
)


# ---------------------------------------------------------------------------
# Registry — social_wiring.imovel_dados_endereco_registro_confirmado CHECK
# (migration 139).
# ---------------------------------------------------------------------------
#
# Borrows `(org_id, codigo)` from an `imoveis` (Vista mirror) row that has NO
# `imovel_dados` row yet, rather than from `imovel_dados` itself — the mirror
# is populated by the sync regardless of whether anyone has authored cartório
# data, so it is far more likely to have a usable fixture; borrowing from
# `imovel_dados` directly would risk a PRIMARY KEY collision with an existing
# row (a duplicate-key error, not the CHECK under test) instead of a clean
# `no_fixture` when every imóvel already has one.

_IMOVEL_DADOS_TABLE = "imovel_dados"
_ENDERECO_REGISTRO_FIXTURE_FROM = (
    f"(SELECT i.org_id AS org_id, i.codigo AS codigo FROM {_SW_SCHEMA}.imoveis i "
    f"WHERE NOT EXISTS (SELECT 1 FROM {_SW_SCHEMA}.{_IMOVEL_DADOS_TABLE} d "
    f"WHERE d.org_id = i.org_id AND d.codigo = i.codigo) LIMIT 1) AS fx"
)
_ENDERECO_REGISTRO_FIXTURE_DESC = (
    f"no {_SW_SCHEMA}.imoveis row without an existing {_SW_SCHEMA}."
    f"{_IMOVEL_DADOS_TABLE} row to probe a fresh insert against"
)

_ENDERECO_REGISTRO_PROBE = GuardProbe(
    id="imovel_dados.endereco_registro.confirmed_pair",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="imovel_dados_endereco_registro_confirmado",
    kind="write_refusal",
    migrations=("139_imovel_endereco_registro.sql",),
    rationale=(
        "endereco_registro_texto (the posse clause's operator-confirmed "
        "address override — endereco-portaria-vs-imovel) and its "
        "confirmation timestamp must be set/cleared together: an address "
        "with no confirmation stamp is indistinguishable from an "
        "unreviewed suggestion, and printing an unreviewed address into a "
        "signed deed is exactly the risk this feature exists to close."
    ),
    sql=_insert_check_probe(
        schema=_SW_SCHEMA,
        table=_IMOVEL_DADOS_TABLE,
        columns_sql="org_id, codigo, endereco_registro_texto, endereco_registro_confirmado_em",
        values_sql="fx.org_id, fx.codigo, 'Rua Teste, nº 1', NULL",
        fixture_from=_ENDERECO_REGISTRO_FIXTURE_FROM,
        fixture_description=_ENDERECO_REGISTRO_FIXTURE_DESC,
        guard_fragment='constraint "imovel_dados_endereco_registro_confirmado"',
    ),
)


# ---------------------------------------------------------------------------
# Registry — social_wiring.imovel_dados_ultima_transferencia_manual_confirmado
# CHECK (migration 152).
# ---------------------------------------------------------------------------
#
# Same fixture shape as `_ENDERECO_REGISTRO_PROBE` above (same table,
# borrowing an `imoveis` código with no `imovel_dados` row yet) — the probe
# below trips the SAME family of bug the endereço one guards against: a
# manual override recorded WITHOUT its confirmation stamp is indistinguishable
# from an unreviewed suggestion, and `titulo_service.antigos_proprietarios`
# treats an unconfirmed override as "no override at all" (`_manual_ultima_
# transferencia` gates on `confirmado_em`) — so this is the guard that keeps
# a half-written override from silently vanishing rather than surfacing.

_ULTIMA_TRANSFERENCIA_MANUAL_PROBE = GuardProbe(
    id="imovel_dados.ultima_transferencia_manual.confirmed_pair",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="imovel_dados_ultima_transferencia_manual_confirmado",
    kind="write_refusal",
    # 306 widened it (a non-empty transmitentes list also counts as an answer).
    migrations=("152_ultima_transferencia_manual.sql", "306_imovel_campos_manuais.sql"),
    rationale=(
        "ultima_transferencia_manual_data (the [Q9] previous-owner rule's "
        "manual fallback, migration 152) and its confirmation timestamp "
        "must be set/cleared together — an unconfirmed value reads as no "
        "override at all (`titulo_service._manual_ultima_transferencia`), "
        "so a half-written row would silently vanish rather than answering "
        "the gate."
    ),
    sql=_insert_check_probe(
        schema=_SW_SCHEMA,
        table=_IMOVEL_DADOS_TABLE,
        columns_sql="org_id, codigo, ultima_transferencia_manual_data, ultima_transferencia_manual_confirmado_em",
        values_sql="fx.org_id, fx.codigo, DATE '2020-01-10', NULL",
        fixture_from=_ENDERECO_REGISTRO_FIXTURE_FROM,
        fixture_description=_ENDERECO_REGISTRO_FIXTURE_DESC,
        guard_fragment='constraint "imovel_dados_ultima_transferencia_manual_confirmado"',
    ),
)

_ULTIMA_TRANSFERENCIA_MANUAL_NATUREZA_PROBE = GuardProbe(
    id="imovel_dados.ultima_transferencia_manual.natureza_vocabulary",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="imovel_dados_ultima_transferencia_manual_natureza_check",
    kind="write_refusal",
    migrations=("152_ultima_transferencia_manual.sql",),
    rationale=(
        "ultima_transferencia_manual_natureza is restricted to the 4 natures "
        "`titulo_service.NATUREZAS_ULTIMA_TRANSFERENCIA` recognises for this "
        "rule (compra_e_venda/permuta/dacao/arrematacao) — NOT the seed's "
        "full 14-value NaturezaAto vocabulary. A value outside that (e.g. "
        "`hipoteca`, or `doacao` which the office deliberately excludes here) "
        "must never be silently accepted into the manual override."
    ),
    sql=_insert_check_probe(
        schema=_SW_SCHEMA,
        table=_IMOVEL_DADOS_TABLE,
        columns_sql=(
            "org_id, codigo, ultima_transferencia_manual_data, "
            "ultima_transferencia_manual_natureza, ultima_transferencia_manual_confirmado_em"
        ),
        values_sql="fx.org_id, fx.codigo, DATE '2020-01-10', 'hipoteca', NOW()",
        fixture_from=_ENDERECO_REGISTRO_FIXTURE_FROM,
        fixture_description=_ENDERECO_REGISTRO_FIXTURE_DESC,
        guard_fragment='constraint "imovel_dados_ultima_transferencia_manual_natureza_check"',
    ),
)

_ULTIMA_TRANSFERENCIA_MANUAL_NATUREZA_REQUER_DATA_PROBE = GuardProbe(
    id="imovel_dados.ultima_transferencia_manual.natureza_requer_data",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="imovel_dados_ultima_transferencia_manual_natureza_requer_data",
    kind="write_refusal",
    migrations=("152_ultima_transferencia_manual.sql",),
    rationale=(
        "A nature only means something alongside a date — it must never "
        "survive on its own (e.g. after `_data` is cleared but `_natureza` "
        "is left behind), which would print a nature for a transfer the "
        "gate no longer has a date for."
    ),
    sql=_insert_check_probe(
        schema=_SW_SCHEMA,
        table=_IMOVEL_DADOS_TABLE,
        columns_sql="org_id, codigo, ultima_transferencia_manual_natureza",
        values_sql="fx.org_id, fx.codigo, 'permuta'",
        fixture_from=_ENDERECO_REGISTRO_FIXTURE_FROM,
        fixture_description=_ENDERECO_REGISTRO_FIXTURE_DESC,
        guard_fragment='constraint "imovel_dados_ultima_transferencia_manual_natureza_requer_data"',
    ),
)

_ULTIMA_TRANSFERENCIA_MANUAL_EXCLUSIVA_PROBE = GuardProbe(
    id="imovel_dados.ultima_transferencia_manual.exclusiva",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="imovel_dados_ultima_transferencia_manual_exclusiva",
    kind="write_refusal",
    migrations=("152_ultima_transferencia_manual.sql",),
    rationale=(
        "A date AND 'não consta transferência registrada' set together is a "
        "contradiction, not a richer answer — `titulo_service.confirmar_"
        "ultima_transferencia_manual` refuses it too; this is the backstop "
        "against a caller that bypasses the service (or a future bug in it)."
    ),
    sql=_insert_check_probe(
        schema=_SW_SCHEMA,
        table=_IMOVEL_DADOS_TABLE,
        columns_sql=(
            "org_id, codigo, ultima_transferencia_manual_data, "
            "ultima_transferencia_manual_sem_registro, ultima_transferencia_manual_confirmado_em"
        ),
        values_sql="fx.org_id, fx.codigo, DATE '2020-01-10', TRUE, NOW()",
        fixture_from=_ENDERECO_REGISTRO_FIXTURE_FROM,
        fixture_description=_ENDERECO_REGISTRO_FIXTURE_DESC,
        guard_fragment='constraint "imovel_dados_ultima_transferencia_manual_exclusiva"',
    ),
)


# ---------------------------------------------------------------------------
# Registry — migration 306 (imóvel fields typed by hand, never upload-only).
# ---------------------------------------------------------------------------
#
# The `imovel_dados` probes borrow a REGISTRY código with no `imovel_dados`
# row (imovel_dados' FK is `imovel_registry`, migration 076) — a fresh insert,
# so no PRIMARY KEY collision can stand in for the CHECK under test. The
# `imovel_certidoes_manuais` probes borrow any registry código: every probe
# value violates a CHECK, and Postgres evaluates CHECKs before the UNIQUE
# index, so an existing typed row can never answer in the CHECK's place.

_CERTIDOES_MANUAIS_TABLE = "imovel_certidoes_manuais"
_REGISTRY_SEM_DADOS_FROM = (
    f"(SELECT r.org_id AS org_id, r.codigo_canonical AS codigo FROM {_SW_SCHEMA}.imovel_registry r "
    f"WHERE NOT EXISTS (SELECT 1 FROM {_SW_SCHEMA}.{_IMOVEL_DADOS_TABLE} d "
    f"WHERE d.org_id = r.org_id AND d.codigo = r.codigo_canonical) LIMIT 1) AS fx"
)
_REGISTRY_SEM_DADOS_DESC = (
    f"no {_SW_SCHEMA}.imovel_registry row without an existing {_SW_SCHEMA}."
    f"{_IMOVEL_DADOS_TABLE} row to probe a fresh insert against"
)
_REGISTRY_FROM = (
    f"(SELECT r.org_id AS org_id, r.codigo_canonical AS codigo "
    f"FROM {_SW_SCHEMA}.imovel_registry r LIMIT 1) AS fx"
)
_REGISTRY_DESC = f"no {_SW_SCHEMA}.imovel_registry row to borrow (org_id, codigo) from"


def _certidao_manual_probe(guard: str, values_sql: str, rationale: str, sufixo: str) -> GuardProbe:
    return GuardProbe(
        id=f"imovel_certidoes_manuais.{sufixo}",
        product="social-wiring",
        schema=_SW_SCHEMA,
        guard_name=guard,
        kind="write_refusal",
        migrations=("306_imovel_campos_manuais.sql",),
        rationale=rationale,
        sql=_insert_check_probe(
            schema=_SW_SCHEMA,
            table=_CERTIDOES_MANUAIS_TABLE,
            columns_sql="org_id, codigo, tipo, numero, resultado",
            values_sql=values_sql,
            fixture_from=_REGISTRY_FROM,
            fixture_description=_REGISTRY_DESC,
            guard_fragment=f'constraint "{guard}"',
        ),
    )


_SW_CAMPOS_MANUAIS_PROBES: tuple[GuardProbe, ...] = (
    GuardProbe(
        id="imovel_dados.descricao_imovel.confirmed_pair",
        product="social-wiring",
        schema=_SW_SCHEMA,
        guard_name="imovel_dados_descricao_imovel_confirmado",
        kind="write_refusal",
        migrations=("306_imovel_campos_manuais.sql",),
        rationale=(
            "The typed IMÓVEL: description wins over the matrícula's own block "
            "in the contract; a text with no confirmation stamp would print an "
            "unattributed description into a signed deed."
        ),
        sql=_insert_check_probe(
            schema=_SW_SCHEMA,
            table=_IMOVEL_DADOS_TABLE,
            columns_sql="org_id, codigo, descricao_imovel_texto, descricao_imovel_confirmado_em",
            values_sql="fx.org_id, fx.codigo, 'Apartamento teste', NULL",
            fixture_from=_REGISTRY_SEM_DADOS_FROM,
            fixture_description=_REGISTRY_SEM_DADOS_DESC,
            guard_fragment='constraint "imovel_dados_descricao_imovel_confirmado"',
        ),
    ),
    GuardProbe(
        id="imovel_dados.ultima_transferencia_manual.transmitentes_sem_registro",
        product="social-wiring",
        schema=_SW_SCHEMA,
        guard_name="imovel_dados_ult_transf_transmitentes_sem_registro",
        kind="write_refusal",
        migrations=("306_imovel_campos_manuais.sql",),
        rationale=(
            "Names of who sold contradict 'não consta transferência registrada'; "
            "titulo_service refuses the pair, this is the backstop."
        ),
        sql=_insert_check_probe(
            schema=_SW_SCHEMA,
            table=_IMOVEL_DADOS_TABLE,
            columns_sql=(
                "org_id, codigo, ultima_transferencia_manual_sem_registro, "
                "ultima_transferencia_manual_transmitentes, ultima_transferencia_manual_confirmado_em"
            ),
            values_sql="fx.org_id, fx.codigo, TRUE, ARRAY['Vendedor Teste']::text[], NOW()",
            fixture_from=_REGISTRY_SEM_DADOS_FROM,
            fixture_description=_REGISTRY_SEM_DADOS_DESC,
            guard_fragment='constraint "imovel_dados_ult_transf_transmitentes_sem_registro"',
        ),
    ),
    _certidao_manual_probe(
        "imovel_certidoes_manuais_tipo_valido",
        "fx.org_id, fx.codigo, 'guia_iptu', NULL, NULL",
        "Only the contract's imóvel certidão tipos (cnd_iptu, cnd_condominio, "
        "matricula) may be typed; any other tipo is a row no reader consumes.",
        "tipo_valido",
    ),
    _certidao_manual_probe(
        "imovel_certidoes_manuais_resultado_valido",
        "fx.org_id, fx.codigo, 'cnd_iptu', NULL, 'nao_emitida'",
        "A certidão in hand was emitted — resultado is restricted to the "
        "imóvel CND vocabulary (documentos_service.RESULTADO_VALUES).",
        "resultado_valido",
    ),
    _certidao_manual_probe(
        "imovel_certidoes_manuais_campos_por_tipo",
        "fx.org_id, fx.codigo, 'cnd_condominio', 'X-1', NULL",
        "Each tipo carries only its own fields (CAMPOS_ESTRUTURA_POR_TIPO): a "
        "número on a condomínio declaration is a field the contract never reads.",
        "campos_por_tipo",
    ),
)


# ---------------------------------------------------------------------------
# Registry — social_wiring.imovel_dados_empreendimento_manual_confirmado
# CHECK (migration 158).
# ---------------------------------------------------------------------------
#
# Same fixture shape as `_ENDERECO_REGISTRO_PROBE`/`_ULTIMA_TRANSFERENCIA_
# MANUAL_PROBE` above (same table, borrowing an `imoveis` código with no
# `imovel_dados` row yet) — the same family of bug: an authored
# empreendimento name recorded WITHOUT its confirmation stamp is
# indistinguishable from a half-written row, and `carregador._empreendimento`
# would happily read it anyway (it does not check the stamp), so this is the
# guard that keeps a half-written override from silently landing.

_EMPREENDIMENTO_MANUAL_PROBE = GuardProbe(
    id="imovel_dados.empreendimento_manual.confirmed_pair",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="imovel_dados_empreendimento_manual_confirmado",
    kind="write_refusal",
    migrations=("158_imovel_empreendimento_manual.sql",),
    rationale=(
        "empreendimento_manual (the authored development/condomínio name "
        "for a manually registered imóvel with no Vista mirror row, "
        "migration 158) and its confirmation timestamp must be set/cleared "
        "together — the same half-written-row risk 139's endereco_registro "
        "and 152's ultima_transferencia_manual already guard against."
    ),
    sql=_insert_check_probe(
        schema=_SW_SCHEMA,
        table=_IMOVEL_DADOS_TABLE,
        columns_sql="org_id, codigo, empreendimento_manual, empreendimento_manual_confirmado_em",
        values_sql="fx.org_id, fx.codigo, 'Residencial Teste', NULL",
        fixture_from=_ENDERECO_REGISTRO_FIXTURE_FROM,
        fixture_description=_ENDERECO_REGISTRO_FIXTURE_DESC,
        guard_fragment='constraint "imovel_dados_empreendimento_manual_confirmado"',
    ),
)


# ---------------------------------------------------------------------------
# Registry — social_wiring.imovel_dados condomínio FK / casa de rua
# (migration 300): CHECK `imovel_dados_condominio_ou_casa_de_rua` + trigger
# `imovel_dados_condominio_mesma_org`.
# ---------------------------------------------------------------------------
#
# Same fresh-insert fixture as the 139/152/158 probes above, plus a
# SELF-PROVISIONED condomínio inside the same rolled-back transaction
# (`condominios` is empty in prod today — an ambient-data fixture would read
# `no_fixture` forever). The same-org trigger is BEFORE INSERT, so it fires
# BEFORE the CHECK: the CHECK probe provisions a condomínio of the fixture's
# OWN org (trigger passes, CHECK trips); the trigger probe provisions one of a
# random OTHER org.

_IMOVEL_CONDOMINIO_MESMA_ORG_FRAGMENT = "deve ser um condomínio da mesma organização"


def _imovel_condominio_probe(
    *, cond_org_sql: str, casa_de_rua_sql: str, guard_fragment: str, permitted_msg: str
) -> str:
    """INSERT a fresh `imovel_dados` row attached to a condomínio this probe
    provisions itself (org `cond_org_sql`), with `casa_de_rua_sql`."""
    fx = _ENDERECO_REGISTRO_FIXTURE_FROM
    return _do_block(f"""
DECLARE
  v_cond uuid := gen_random_uuid();
  v_org uuid;
  v_codigo text;
BEGIN
  SELECT fx.org_id, fx.codigo INTO v_org, v_codigo FROM {fx} LIMIT 1;
  IF v_org IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: {_sql_lit(_ENDERECO_REGISTRO_FIXTURE_DESC)}';
  END IF;
  INSERT INTO {_SW_SCHEMA}.condominios (id, org_id, nome, nome_normalizado)
  VALUES (v_cond, {cond_org_sql}, 'NOC PROBE', 'NOC PROBE ' || v_cond::text);
  BEGIN
    INSERT INTO {_SW_SCHEMA}.{_IMOVEL_DADOS_TABLE} (org_id, codigo, condominio_id, casa_de_rua)
    VALUES (v_org, v_codigo, v_cond, {casa_de_rua_sql});
    RAISE EXCEPTION 'NOC_PROBE:permitted: {_sql_lit(permitted_msg)}';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{_sql_lit(guard_fragment)}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
""")


_IMOVEL_CONDOMINIO_OU_CASA_DE_RUA_PROBE = GuardProbe(
    id="imovel_dados.condominio_ou_casa_de_rua",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="imovel_dados_condominio_ou_casa_de_rua",
    kind="write_refusal",
    migrations=("300_imovel_condominio_fk.sql",),
    rationale=(
        "An imóvel attached to a condomínio AND marked 'casa de rua' is a "
        "contradiction the contract would print either way — the API refuses "
        "it (422); this is the backstop against a writer that bypasses it."
    ),
    sql=_imovel_condominio_probe(
        cond_org_sql="v_org",
        casa_de_rua_sql="TRUE",
        guard_fragment='constraint "imovel_dados_condominio_ou_casa_de_rua"',
        permitted_msg="imovel_dados with condominio_id AND casa_de_rua was accepted",
    ),
)

_IMOVEL_CONDOMINIO_MESMA_ORG_PROBE = GuardProbe(
    id="imovel_dados.condominio_id.mesma_org",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="imovel_dados_condominio_mesma_org",
    kind="write_refusal",
    migrations=("300_imovel_condominio_fk.sql",),
    rationale=(
        "The FK alone accepts ANY org's condomínio; attaching an imóvel to "
        "another tenant's condomínio would leak that row into this org's "
        "contracts and /condominios stats. The trigger refuses it."
    ),
    sql=_imovel_condominio_probe(
        cond_org_sql="gen_random_uuid()",
        casa_de_rua_sql="FALSE",
        guard_fragment=_IMOVEL_CONDOMINIO_MESMA_ORG_FRAGMENT,
        permitted_msg="imovel_dados attached to another org's condominio was accepted",
    ),
)


# ---------------------------------------------------------------------------
# Registry — zero public storage.buckets (platform-wide; the LGPD guard).
# ---------------------------------------------------------------------------
#
# NOT a write_refusal probe: no DB-level trigger/constraint currently
# refuses `INSERT/UPDATE storage.buckets SET public = true` — the fix for
# the 2026-09-17 incident was flipping the two live rows back to
# `public = false` plus the LIVE-read gate `check_storage_no_public_
# buckets` (already wired into `predeploy_check`); there is no trigger to
# prove a refusal AGAINST. Honestly modelled as a `state_assertion`
# instead of fabricating a write-refusal probe against a guard that does
# not exist — see this module's return-note for the follow-up this opens.
#
# Platform-wide by design (matches `check_storage_no_public_buckets`'s own
# posture) — a bucket belongs to the whole Supabase project, not to one
# product's schema, so this ONE probe already covers erp-imobiliario's
# equivalent (migration 048) with no per-product duplication needed.

_STORAGE_BUCKETS_PROBE = GuardProbe(
    id="storage.buckets.zero_public",
    product="<platform>",
    schema="storage",
    guard_name="storage.buckets.public",
    kind="state_assertion",
    migrations=(),
    rationale=(
        "A public Supabase Storage bucket serves objects via "
        "`/object/public/{bucket}/{path}` — a route that bypasses "
        "storage.objects RLS entirely. THE incident (2026-09-17): "
        "erp-certidoes (102 CPF-bearing objects) and erp-geral were "
        "`public = true` live while 17 RLS policies on storage.objects "
        "gave zero protection. The rule is absolute, no exception "
        "(owner directive): platform-wide, forever, zero public buckets."
    ),
    sql=_state_assertion_probe(
        select_count_sql="SELECT count(*) INTO v_count FROM storage.buckets WHERE public = true;",
        clean_message="0 public buckets in storage.buckets",
        violation_message_prefix="public bucket(s) found LIVE in storage.buckets —",
    ),
)


# ---------------------------------------------------------------------------
# Registry — zero caller-executable SECURITY DEFINER functions outside the
# RLS-helper set, in every ACTIVE product schema (2026-10-06 hotfix; migrations
# core 061, social-wiring 209, community 016, academia 014, store 010,
# agents 019, igig 037). PostgREST exposes each function as /rpc/<name>; a
# SECURITY DEFINER function reachable by anon/authenticated is a privilege
# escalation (public.enforce_session_cap deleted ANY user's auth.sessions).
# Allowed to stay executable: a function an RLS policy / column default
# depends on (derived LIVE from pg_depend, same rule the migrations apply).
# Inactive schemas (erp, therapy, orbity, pilates, ...) ARE checked since 2026-10-06 (owner-authorized lockdown).
# ---------------------------------------------------------------------------

_SECDEF_ACTIVE_SCHEMAS = (
    "public", "core", "social_wiring", "community",
    "academia_de_reciclagem", "store", "agents", "igig",
    # Inactive-product schemas locked down 2026-10-06 (owner-authorized); kept enforced.
    "erp", "imobi_scheduling", "media_scheduling", "therapy", "orbity", "pilates",
)

_SECDEF_EXECUTE_PROBE = GuardProbe(
    id="secdef.execute.no_caller_executable_outside_rls_helpers",
    product="<platform>",
    schema="public",
    guard_name="secdef_execute_lockdown",
    kind="state_assertion",
    migrations=(),
    rationale=(
        "A SECURITY DEFINER function executable by anon/authenticated is "
        "directly callable as a PostgREST RPC, bypassing RLS and every app "
        "check. Only functions an RLS policy or column default depends on "
        "may stay caller-executable (they run inside the caller's query)."
    ),
    sql=_state_assertion_probe(
        select_count_sql=(
            "SELECT count(*) INTO v_count FROM pg_proc p "
            "JOIN pg_namespace n ON n.oid = p.pronamespace "
            "WHERE n.nspname = ANY (ARRAY["
            + ",".join("'" + sc + "'" for sc in _SECDEF_ACTIVE_SCHEMAS)
            + "]) AND p.prosecdef AND p.prokind = 'f' "
            "AND (has_function_privilege('anon', p.oid, 'EXECUTE') "
            "OR has_function_privilege('authenticated', p.oid, 'EXECUTE')) "
            "AND NOT EXISTS (SELECT 1 FROM pg_depend d WHERE d.objid = p.oid AND d.deptype = 'e') "
            "AND NOT EXISTS (SELECT 1 FROM pg_depend d "
            "WHERE d.refclassid = 'pg_proc'::regclass AND d.refobjid = p.oid "
            "AND d.classid IN ('pg_policy'::regclass, 'pg_attrdef'::regclass));"
        ),
        clean_message="no non-RLS-helper SECURITY DEFINER function is anon/authenticated-executable in active schemas",
        violation_message_prefix="SECURITY DEFINER function(s) callable by anon/authenticated outside the RLS-helper set:",
    ),
)


# ---------------------------------------------------------------------------
# Registry — academia_de_reciclagem.interessados unique lower(email)
# (migration 011).
# ---------------------------------------------------------------------------
#
# Self-provisioning: the table has no FK, so the probe inserts its own two
# rows (same address, different case) — no fixture row needed. Both inserts
# sit inside the sub-block that always ends in RAISE, so nothing persists.

_ACADEMIA_SCHEMA = "academia_de_reciclagem"

_INTERESSADOS_EMAIL_UNIQUE_PROBE = GuardProbe(
    id="interessados.email.unique_case_insensitive",
    product="academia-de-reciclagem",
    schema=_ACADEMIA_SCHEMA,
    guard_name="interessados_email_lower_key",
    kind="write_refusal",
    migrations=("011_interessados.sql",),
    rationale=(
        "One signup per address regardless of case — the public route "
        "upserts on lower(email) and promises the visitor an identical "
        "response either way; a second row for 'Maria@x' vs 'maria@x' "
        "would double every future communication and make the LGPD "
        "erasure (DELETE by id) leave a copy behind."
    ),
    sql=_do_block(f"""
BEGIN
  IF to_regclass('{_ACADEMIA_SCHEMA}.interessados') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: {_ACADEMIA_SCHEMA}.interessados does not exist (migration 011 not applied)';
  END IF;
  BEGIN
    INSERT INTO {_ACADEMIA_SCHEMA}.interessados (nome, whatsapp, email, consentimento_versao)
    VALUES ('NOC probe', '+5511900000000', 'noc-probe@exemplo.invalid', 'probe');
    INSERT INTO {_ACADEMIA_SCHEMA}.interessados (nome, whatsapp, email, consentimento_versao)
    VALUES ('NOC probe', '+5511900000000', 'NOC-Probe@Exemplo.invalid', 'probe');
    RAISE EXCEPTION 'NOC_PROBE:permitted: case-variant duplicate email insert succeeded — the unique guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%interessados_email_lower_key%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
)


# ---------------------------------------------------------------------------
# Registry — public.licenses: the platform org holds every product license
# (core migration 068; owner decision 2026-10-07). Three probes: the guard
# refuses revoking a platform license, live state has no unlicensed product,
# and a product inserted now is licensed to the platform org by the trigger.
# All three read the REAL platform org (`organizations.is_platform`, slug
# 'noctusai' marked by 068); for the state assertions its absence IS the
# violation, for the refusal probe it is `no_fixture` (still a failure).
# ---------------------------------------------------------------------------

_PLATFORM_ORG_MIGRATIONS = ("068_platform_org_all_licenses.sql",)

def _platform_org_fixture(outcome: str) -> str:
    """Resolve the platform org into `v_platform`. `outcome` is what a missing
    prerequisite means: `no_fixture` for the write_refusal probe (nothing to
    attempt the refusal against), `violation` for the state assertions (after
    068, "no platform org" IS the broken state)."""
    return f"""
  IF to_regprocedure('public.grant_platform_org_licenses()') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:{outcome}: public.grant_platform_org_licenses() missing — core 068 not applied';
  END IF;
  SELECT id INTO v_platform FROM public.organizations WHERE is_platform LIMIT 1;
  IF v_platform IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:{outcome}: no organizations row has is_platform = true — the platform org holds no guaranteed licenses';
  END IF;
"""


_PLATFORM_ORG_REVOKE_REFUSED_PROBE = GuardProbe(
    id="licenses.platform_org.revoke_refused",
    product="core",
    schema="public",
    guard_name="licenses_platform_org_guard",
    kind="write_refusal",
    migrations=_PLATFORM_ORG_MIGRATIONS,
    rationale=(
        "The platform org's licenses are what lets NoctusAI reach every "
        "product without any role/org-id bypass in the license gate; a "
        "revoked/expired platform license silently locks the operator out of "
        "a product (403 org_sem_licenca)."
    ),
    sql=_do_block("""
DECLARE
  v_platform uuid;
  v_lic uuid;
BEGIN
""" + _platform_org_fixture("no_fixture") + """
  SELECT id INTO v_lic FROM public.licenses
   WHERE org_id = v_platform AND status = 'active' LIMIT 1;
  IF v_lic IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: the platform org holds no active license to attempt revoking';
  END IF;
  BEGIN
    UPDATE public.licenses SET status = 'revoked' WHERE id = v_lic;
    RAISE EXCEPTION 'NOC_PROBE:permitted: revoking a platform-org license succeeded — the guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE 'licenses_platform_org_guard:%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
)

_PLATFORM_ORG_HOLDS_EVERY_PRODUCT_PROBE = GuardProbe(
    id="licenses.platform_org.holds_every_product",
    product="core",
    schema="public",
    guard_name="grant_platform_org_licenses",
    kind="state_assertion",
    migrations=_PLATFORM_ORG_MIGRATIONS,
    rationale=(
        "Live state: every products row has an ACTIVE, permanent (fim NULL) "
        "license for the platform org. A product missing one means the "
        "insert trigger was bypassed or dropped."
    ),
    sql=_do_block("""
DECLARE
  v_platform uuid;
  v_missing bigint;
BEGIN
""" + _platform_org_fixture("violation") + """
  SELECT count(*) INTO v_missing FROM public.products p
   WHERE NOT EXISTS (
     SELECT 1 FROM public.licenses l
      WHERE l.org_id = v_platform AND l.product_id = p.id
        AND l.status = 'active' AND l.fim IS NULL);
  IF v_missing > 0 THEN
    RAISE EXCEPTION 'NOC_PROBE:violation: % product(s) without an active permanent platform-org license', v_missing;
  END IF;
  RAISE EXCEPTION 'NOC_PROBE:clean: the platform org holds an active permanent license for every product';
END;
"""),
)

_PLATFORM_ORG_NEW_PRODUCT_PROBE = GuardProbe(
    id="licenses.platform_org.new_product_licensed",
    product="core",
    schema="public",
    guard_name="products_grant_platform_org_license",
    kind="state_assertion",
    migrations=_PLATFORM_ORG_MIGRATIONS,
    rationale=(
        "The 'including future products' half: a product inserted now must "
        "come out licensed to the platform org with no further step. "
        "Self-provisions a throwaway product inside the rolled-back probe."
    ),
    sql=_do_block("""
DECLARE
  v_platform uuid;
  v_prod uuid;
BEGIN
""" + _platform_org_fixture("violation") + """
  BEGIN
    INSERT INTO public.products (nome, slug, url_base)
    VALUES ('NOC probe product', 'noc-probe-' || gen_random_uuid()::text, 'https://noc-probe.invalid')
    RETURNING id INTO v_prod;
  EXCEPTION WHEN OTHERS THEN
    RAISE EXCEPTION 'NOC_PROBE:ambiguous: could not self-provision the probe product: %', SQLERRM;
  END;
  IF NOT EXISTS (
    SELECT 1 FROM public.licenses
     WHERE org_id = v_platform AND product_id = v_prod
       AND status = 'active' AND fim IS NULL) THEN
    RAISE EXCEPTION 'NOC_PROBE:violation: a newly inserted product got no platform-org license — the products insert trigger did not fire';
  END IF;
  RAISE EXCEPTION 'NOC_PROBE:clean: a new product is licensed to the platform org by construction';
END;
"""),
)


# ---------------------------------------------------------------------------
# Platform org picker (core 070) -- the selection store, its RPCs, the revocation
# trigger and the RLS helper current_org_id_for(). Every probe builds its own
# fixture INSIDE the rolled-back transaction (flips one product ready, forges the
# caller via request.jwt.claims / request.headers) so nothing persists.
# ---------------------------------------------------------------------------

_ORG_PICKER_MIGRATIONS = ("070_platform_org_selections.sql",)
#: Probes whose expectation is core 078's "every entry is a choice" (staff with no valid
#: selection on a ready product -> NULL): parked as pending_migration until 078 is applied.
_ORG_PICKER_ENTRY_MIGRATIONS = _ORG_PICKER_MIGRATIONS + ("078_org_picker_postgrest_entry.sql",)

_ORG_PICKER_DECLARE = """
DECLARE
  v_staff uuid; v_home uuid; v_plain uuid; v_plain_home uuid;
  v_pid uuid; v_slug text; v_schema text; v_target uuid; v_unlic uuid;
  v_sid uuid := gen_random_uuid();
  v_other_sid uuid := gen_random_uuid();
  v_got uuid; v_sel uuid; v_mtarget uuid;
"""

_ORG_PICKER_FIXTURE = """
  IF to_regprocedure('public.current_org_id_for(text)') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: public.current_org_id_for(text) missing — core 070 not applied';
  END IF;
  SELECT u.id, u.org_id INTO v_staff, v_home
    FROM public.noctus_users u JOIN public.organizations o ON o.id = u.org_id
   WHERE u.role = 'admin' AND o.is_platform AND u.org_role IN ('owner', 'admin') LIMIT 1;
  IF v_staff IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: no platform staff user (role=admin, org_role owner/admin, in the is_platform org)';
  END IF;
  SELECT u.id, u.org_id INTO v_plain, v_plain_home
    FROM public.noctus_users u JOIN public.organizations o ON o.id = u.org_id
   WHERE COALESCE(u.role, '') <> 'admin' AND NOT o.is_platform
     AND COALESCE(u.org_role, '') <> ALL (ARRAY['membro']) LIMIT 1;
  IF v_plain IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: no ordinary (non-staff, non-platform-org) user';
  END IF;
  SELECT p.id, p.slug, p.db_schema, l.org_id INTO v_pid, v_slug, v_schema, v_target
    FROM public.licenses l JOIN public.products p ON p.id = l.product_id
   WHERE p.db_schema IS NOT NULL AND l.status = 'active' AND (l.fim IS NULL OR l.fim > now())
     AND l.org_id <> v_home LIMIT 1;
  IF v_pid IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: no product with a db_schema licensed to a non-platform org';
  END IF;
  SELECT o.id INTO v_unlic FROM public.organizations o
   WHERE o.id <> v_home AND NOT EXISTS (
     SELECT 1 FROM public.licenses l
      WHERE l.org_id = o.id AND l.product_id = v_pid AND l.status = 'active') LIMIT 1;
  UPDATE public.products SET org_picker_ready = true WHERE id = v_pid;
  -- The fixture users are REAL people who may hold a live selection right now (the owner
  -- using the product): end it inside this always-rolled-back probe, or a forged row
  -- collides with platform_org_selections_one_live and the probe reads as a failure.
  UPDATE public.platform_org_selections SET ended_at = now(), ended_by = 'exit'
   WHERE user_id IN (v_staff, v_plain) AND product_id = v_pid AND ended_at IS NULL;
  -- the helper requires the login to still exist in auth.sessions
  INSERT INTO auth.sessions (id, user_id) VALUES (v_sid, v_staff);
  INSERT INTO auth.sessions (id, user_id) VALUES (v_other_sid, v_staff);
"""


def _caller_sql(uid: str, sid: str = "v_sid", aal: str = "aal2", header: str | None = None) -> str:
    out = (
        f"  PERFORM set_config('request.jwt.claims', json_build_object('sub', {uid}, "
        f"'session_id', {sid}, 'aal', '{aal}')::text, true);\n"
    )
    if header is not None:
        out += (
            "  PERFORM set_config('request.headers', json_build_object("
            f"'x-noctus-acting-org', {header})::text, true);\n"
        )
    return out


def _org_picker_probe(
    *, probe_id: str, guard_name: str, kind: str, rationale: str, steps: str,
    migrations: tuple[str, ...] = _ORG_PICKER_MIGRATIONS,
) -> GuardProbe:
    return GuardProbe(
        id=probe_id,
        product="core",
        schema="public",
        guard_name=guard_name,
        kind=kind,
        migrations=migrations,
        rationale=rationale,
        sql=_do_block(_ORG_PICKER_DECLARE + "BEGIN\n" + _ORG_PICKER_FIXTURE + steps + "\nEND;\n"),
    )


def _picker_rpc_refusal_probe(
    *, probe_id: str, code: str, setup: str, call: str, rationale: str,
    migrations: tuple[str, ...] = _ORG_PICKER_MIGRATIONS,
) -> GuardProbe:
    return _org_picker_probe(
        probe_id=probe_id, guard_name="platform_org_selection_set", kind="write_refusal",
        rationale=rationale, migrations=migrations,
        steps=setup + f"""
  BEGIN
    {call}
    RAISE EXCEPTION 'NOC_PROBE:permitted: platform_org_selection_set succeeded — the {code} refusal did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE 'platform_org_selection:{code}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;""",
    )


def _picker_helper_probe(
    *, probe_id: str, rationale: str, steps: str, expect: str, what: str,
    migrations: tuple[str, ...] = _ORG_PICKER_MIGRATIONS,
) -> GuardProbe:
    """State assertion on ``current_org_id_for(v_schema)``: after ``steps`` forge a caller,
    `v_got` is compared with `expect` (a SQL uuid expression)."""
    return _org_picker_probe(
        probe_id=probe_id, guard_name="current_org_id_for", kind="state_assertion", rationale=rationale,
        migrations=migrations,
        steps=steps + f"""
  v_got := public.current_org_id_for(v_schema);
  IF v_got IS NOT DISTINCT FROM ({expect}) THEN
    RAISE EXCEPTION 'NOC_PROBE:clean: {what}';
  END IF;
  RAISE EXCEPTION 'NOC_PROBE:violation: {what} — helper returned %, expected %', v_got, ({expect});""",
    )


_ORG_PICKER_ONE_LIVE_PROBE = _org_picker_probe(
    probe_id="platform_org_selections.one_live_per_product.unique",
    guard_name="platform_org_selections_one_live",
    kind="write_refusal",
    rationale=(
        "At most ONE live selection per (user, product): the helper and the Python store both "
        "read 'the' live row, so two would make 'which org am I in' ambiguous."
    ),
    steps="""
  BEGIN
    INSERT INTO public.platform_org_selections (user_id, product_id, target_org_id, home_org_id, auth_session_id)
    VALUES (v_staff, v_pid, v_target, v_home, v_sid);
    INSERT INTO public.platform_org_selections (user_id, product_id, target_org_id, home_org_id, auth_session_id)
    VALUES (v_staff, v_pid, v_target, v_home, v_sid);
    RAISE EXCEPTION 'NOC_PROBE:permitted: a second LIVE selection for the same (user, product) succeeded — the unique guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%platform_org_selections_one_live%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;""",
)

_ORG_PICKER_SET_UNLICENSED_PROBE = _picker_rpc_refusal_probe(
    probe_id="platform_org_selection_set.refuses_unlicensed_target",
    code="target_not_licensed",
    setup="""
  IF v_unlic IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: every organization is licensed for the product — no unlicensed target to attempt';
  END IF;""",
    call="PERFORM public.platform_org_selection_set(v_staff, v_slug, v_unlic, v_sid);",
    rationale="Staff may only enter an org holding an ACTIVE license for the product (owner decision 2026-10-08).",
)

_ORG_PICKER_SET_NOT_READY_PROBE = _picker_rpc_refusal_probe(
    probe_id="platform_org_selection_set.refuses_not_ready_product",
    code="product_not_ready",
    setup="  UPDATE public.products SET org_picker_ready = false WHERE id = v_pid;",
    call="PERFORM public.platform_org_selection_set(v_staff, v_slug, v_target, v_sid);",
    rationale=(
        "A product whose policies are not all converted to current_org_id_for() must refuse the "
        "picker: staff would otherwise see the HOME org's rows while believing they act elsewhere."
    ),
)

_ORG_PICKER_HELPER_POSITIVE_PROBE = _picker_helper_probe(
    probe_id="current_org_id_for.returns_target_for_valid_selection",
    rationale=(
        "Positive control: a valid selection (staff, this login's session_id, aal2, licensed "
        "target) resolves to the target -- without it every 'returns home' probe below would "
        "pass vacuously on a helper that never honours a selection."
    ),
    steps="""
  PERFORM public.platform_org_selection_set(v_staff, v_slug, v_target, v_sid);
""" + _caller_sql("v_staff::text"),
    expect="v_target",
    what="a valid selection resolves to the target org",
)

_ORG_PICKER_HELPER_NON_STAFF_PROBE = _picker_helper_probe(
    probe_id="current_org_id_for.home_for_non_staff",
    rationale=(
        "A non-staff caller who is NOT a member of the named org never acts there: even with a "
        "(forged, table-level) selection row naming another org, the helper answers their HOME org."
    ),
    steps="""
  DELETE FROM public.org_memberships WHERE user_id = v_plain AND org_id = v_target;
  INSERT INTO public.org_memberships (user_id, org_id, org_role, status)
  VALUES (v_plain, v_plain_home, COALESCE((SELECT u.org_role FROM public.noctus_users u WHERE u.id = v_plain), 'member'), 'active')
  ON CONFLICT (user_id, org_id) DO UPDATE SET status = 'active', ended_at = NULL;
  INSERT INTO public.platform_org_selections (user_id, product_id, target_org_id, home_org_id, auth_session_id)
  VALUES (v_plain, v_pid, v_target, v_plain_home, v_sid);
""" + _caller_sql("v_plain::text"),
    expect="v_plain_home",
    what="a non-staff caller resolves to their home org",
    migrations=_ORG_PICKER_MIGRATIONS + ("079_org_memberships.sql",),
)

_ORG_PICKER_HELPER_SESSION_PROBE = _picker_helper_probe(
    probe_id="current_org_id_for.null_on_session_mismatch",
    rationale=(
        "A selection is bound to ONE login: another session_id (a new login) holds no valid "
        "selection, so -- every entry is a choice (core 078) -- it resolves NULL, never home."
    ),
    steps="""
  PERFORM public.platform_org_selection_set(v_staff, v_slug, v_target, v_sid);
""" + _caller_sql("v_staff::text", sid="v_other_sid"),
    expect="NULL::uuid",
    what="another login session_id resolves NULL (no valid selection)",
    migrations=_ORG_PICKER_ENTRY_MIGRATIONS,
)

# Core 073 put the aal2 rule behind products.org_picker_requires_mfa (owner switched it off
# 2026-10-09). Each probe pins the flag itself inside the rolled-back transaction, so both
# branches stay proven whatever the live value is.
_PIN_MFA_SQL = """
  IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema = 'public'
              AND table_name = 'products' AND column_name = 'org_picker_requires_mfa') THEN
    EXECUTE 'UPDATE public.products SET org_picker_requires_mfa = {val} WHERE id = $1' USING v_pid;
  ELSIF NOT {val} THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: products.org_picker_requires_mfa missing — core 073 not applied';
  END IF;
"""

_ORG_PICKER_HELPER_AAL1_PROBE = _picker_helper_probe(
    probe_id="current_org_id_for.home_for_aal1",
    rationale=(
        "When the product requires 2FA (org_picker_requires_mfa, the 2026-10-08 rule): an aal1 "
        "token resolves home even with a live selection."
    ),
    steps=_PIN_MFA_SQL.format(val="true") + """
  PERFORM public.platform_org_selection_set(v_staff, v_slug, v_target, v_sid);
""" + _caller_sql("v_staff::text", aal="aal1"),
    expect="v_home",
    what="an aal1 token resolves to the home org when the product requires 2FA",
)

_ORG_PICKER_HELPER_AAL1_OPTIONAL_PROBE = _picker_helper_probe(
    probe_id="current_org_id_for.target_for_aal1_when_mfa_optional",
    rationale=(
        "Core 073: with org_picker_requires_mfa = false (owner, 2026-10-09) an aal1 staff token "
        "with a valid selection resolves the target -- the switch really switches."
    ),
    steps=_PIN_MFA_SQL.format(val="false") + """
  PERFORM public.platform_org_selection_set(v_staff, v_slug, v_target, v_sid);
""" + _caller_sql("v_staff::text", aal="aal1"),
    expect="v_target",
    what="an aal1 token resolves to the target when the product does not require 2FA",
)

_ORG_PICKER_HELPER_LICENSE_PROBE = _picker_helper_probe(
    probe_id="current_org_id_for.null_when_target_unlicensed",
    rationale=(
        "The helper re-checks the license itself: a selection whose target holds no active "
        "license (inserted at table level, bypassing the RPC and the revocation trigger) is "
        "not a valid selection -- NULL (core 078), never the target and never home."
    ),
    steps="""
  IF v_unlic IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: every organization is licensed for the product — no unlicensed target to forge';
  END IF;
  INSERT INTO public.platform_org_selections (user_id, product_id, target_org_id, home_org_id, auth_session_id)
  VALUES (v_staff, v_pid, v_unlic, v_home, v_sid);
""" + _caller_sql("v_staff::text"),
    expect="NULL::uuid",
    what="an unlicensed target resolves NULL",
    migrations=_ORG_PICKER_ENTRY_MIGRATIONS,
)

_ORG_PICKER_HELPER_HEADER_PROBE = _picker_helper_probe(
    probe_id="current_org_id_for.home_on_narrowing_header_mismatch",
    rationale=(
        "A present x-noctus-acting-org that differs from the resolved org DENIES (NULL): a stale "
        "tab never reads or writes the wrong org."
    ),
    steps="""
  PERFORM public.platform_org_selection_set(v_staff, v_slug, v_target, v_sid);
""" + _caller_sql("v_staff::text", header="v_home::text"),
    expect="NULL::uuid",
    what="a mismatching x-noctus-acting-org is denied (NULL)",
)

_ORG_PICKER_HELPER_HEADER_MATCH_PROBE = _picker_helper_probe(
    probe_id="current_org_id_for.target_on_matching_header",
    rationale="Control for the narrowing header: a header equal to the target keeps the target.",
    steps="""
  PERFORM public.platform_org_selection_set(v_staff, v_slug, v_target, v_sid);
""" + _caller_sql("v_staff::text", header="upper(v_target::text)"),
    expect="v_target",
    what="a matching x-noctus-acting-org keeps the target org",
)


_ORG_PICKER_HELPER_STALE_HEADER_PROBE = _picker_helper_probe(
    probe_id="current_org_id_for.null_on_stale_header_without_selection",
    rationale=(
        "Staff whose selection ended elsewhere but whose tab still pins the old target: the "
        "home fall-through must DENY (NULL), not silently serve the home org."
    ),
    steps="""
""" + _caller_sql("v_staff::text", header="v_target::text"),
    expect="NULL::uuid",
    what="a pin header with no live selection is denied (NULL)",
)

_ORG_PICKER_HELPER_SESSION_GONE_PROBE = _picker_helper_probe(
    probe_id="current_org_id_for.null_when_auth_session_gone",
    rationale=(
        "A selection dies with its login: once the auth.sessions row is gone the selection is "
        "not valid and the helper resolves NULL (core 078), not home."
    ),
    steps="""
  PERFORM public.platform_org_selection_set(v_staff, v_slug, v_target, v_sid);
  DELETE FROM auth.sessions WHERE id = v_sid;
""" + _caller_sql("v_staff::text"),
    expect="NULL::uuid",
    what="a selection whose auth session is gone resolves NULL",
    migrations=_ORG_PICKER_ENTRY_MIGRATIONS,
)

_ORG_PICKER_HELPER_NOT_READY_PROBE = _picker_helper_probe(
    probe_id="current_org_id_for.home_when_product_not_ready",
    rationale="A product that is not org_picker_ready never honours a selection (table-level forged row).",
    steps="""
  INSERT INTO public.platform_org_selections (user_id, product_id, target_org_id, home_org_id, auth_session_id)
  VALUES (v_staff, v_pid, v_target, v_home, v_sid);
  ALTER TABLE public.products DISABLE TRIGGER products_revoke_org_selection;
  UPDATE public.products SET org_picker_ready = false WHERE id = v_pid;
""" + _caller_sql("v_staff::text"),
    expect="v_home",
    what="a not-ready product resolves to the home org",
)

_ORG_PICKER_HELPER_STAFF_ROLE_PROBE = _picker_helper_probe(
    probe_id="current_org_id_for.home_for_platform_admin_without_owner_or_admin_org_role",
    rationale="Staff additionally needs home org_role owner/admin: a platform-org admin-flag with a lesser org role never acts.",
    steps="""
  UPDATE public.noctus_users SET org_role = 'viewer' WHERE id = v_staff;
  INSERT INTO public.platform_org_selections (user_id, product_id, target_org_id, home_org_id, auth_session_id)
  VALUES (v_staff, v_pid, v_target, v_home, v_sid);
""" + _caller_sql("v_staff::text"),
    expect="v_home",
    what="role=admin without an owner/admin org_role resolves to the home org",
)

# Core 078 -- every entry is a choice: staff on a READY product with NO valid live selection
# whose token satisfies the MFA rule resolve NULL (the SQL half of resolve_effective_org's 409
# org_selection_required); an aal1 token on a product that requires 2FA keeps home (the
# resolver's mfa_required path).
_ORG_PICKER_HELPER_NO_SELECTION_PROBE = _picker_helper_probe(
    probe_id="current_org_id_for.null_for_staff_without_selection_on_ready_product",
    rationale=(
        "Core 078 (owner, 2026-10-12): platform staff on an org_picker_ready product with no live "
        "selection must NOT silently read their home org through PostgREST -- NULL until they pick."
    ),
    steps="\n" + _caller_sql("v_staff::text"),
    expect="NULL::uuid",
    what="staff without a selection on a ready product resolve NULL",
    migrations=_ORG_PICKER_ENTRY_MIGRATIONS,
)

_ORG_PICKER_HELPER_NO_SELECTION_AAL1_OPTIONAL_PROBE = _picker_helper_probe(
    probe_id="current_org_id_for.null_for_aal1_staff_without_selection_when_mfa_optional",
    rationale=(
        "Core 078 with org_picker_requires_mfa = false (the fleet setting since 2026-10-09): an aal1 "
        "staff token passes the MFA rule, so no selection still means NULL, not home."
    ),
    steps=_PIN_MFA_SQL.format(val="false") + _caller_sql("v_staff::text", aal="aal1"),
    expect="NULL::uuid",
    what="aal1 staff without a selection resolve NULL when the product does not require 2FA",
    migrations=_ORG_PICKER_ENTRY_MIGRATIONS,
)

_ORG_PICKER_HELPER_NO_SELECTION_AAL1_REQUIRED_PROBE = _picker_helper_probe(
    probe_id="current_org_id_for.home_for_aal1_staff_without_selection_when_mfa_required",
    rationale=(
        "Control for core 078: when the product requires 2FA an aal1 staff token is on the MFA "
        "path (resolver: home + mfa_required), so it keeps the home org even without a selection."
    ),
    steps=_PIN_MFA_SQL.format(val="true") + _caller_sql("v_staff::text", aal="aal1"),
    expect="v_home",
    what="aal1 staff without a selection keep the home org when the product requires 2FA",
    migrations=_ORG_PICKER_ENTRY_MIGRATIONS,
)

_ORG_PICKER_PRODUCT_REVOKE_PROBE = _org_picker_probe(
    probe_id="platform_org_selections.product_trigger.ends_selection",
    guard_name="products_revoke_org_selection",
    kind="state_assertion",
    rationale="Un-readying a product (or changing its schema) ends every live selection for it, by trigger.",
    steps="""
  v_sel := public.platform_org_selection_set(v_staff, v_slug, v_target, v_sid);
  UPDATE public.products SET org_picker_ready = false WHERE id = v_pid;
  IF EXISTS (SELECT 1 FROM public.platform_org_selections WHERE id = v_sel AND ended_by = 'revoked' AND ended_at IS NOT NULL) THEN
    RAISE EXCEPTION 'NOC_PROBE:clean: un-readying the product ended the live selection (revoked)';
  END IF;
  RAISE EXCEPTION 'NOC_PROBE:violation: the product lost org_picker_ready but the live selection was not revoked';""",
)

_ORG_PICKER_REVOKE_PROBE = _org_picker_probe(
    probe_id="platform_org_selections.revocation_trigger.ends_selection",
    guard_name="organizations_revoke_org_selection",
    kind="state_assertion",
    rationale=(
        "A live selection dies the moment its premise does: when the home org stops being "
        "is_platform the staff's selection is ended 'revoked' by trigger, not by app code."
    ),
    steps="""
  v_sel := public.platform_org_selection_set(v_staff, v_slug, v_target, v_sid);
  UPDATE public.organizations SET is_platform = false WHERE id = v_home;
  IF EXISTS (SELECT 1 FROM public.platform_org_selections WHERE id = v_sel AND ended_by = 'revoked' AND ended_at IS NOT NULL) THEN
    RAISE EXCEPTION 'NOC_PROBE:clean: losing is_platform ended the live selection (revoked)';
  END IF;
  RAISE EXCEPTION 'NOC_PROBE:violation: the home org lost is_platform but the live selection was not revoked';""",
)



# ---- Multi-org S2+S3 (core 081): a MEMBER selects through the same picker -------------------------
# Fixture: v_plain (a non-staff user with an active HOME membership) is made a member of v_mtarget --
# a licensed org that is neither their home nor the platform org -- with the role 'viewer', so
# "owner at home / viewer in the target" is the standing shape every probe checks against.
_ORG_MEMBER_MIGRATIONS = _ORG_PICKER_ENTRY_MIGRATIONS + (
    "079_org_memberships.sql", "081_org_member_selection.sql",
)

_ORG_MEMBER_FIXTURE = """
  IF to_regclass('public.org_memberships') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: public.org_memberships missing — core 079 not applied';
  END IF;
  SELECT l.org_id INTO v_mtarget
    FROM public.licenses l
   WHERE l.product_id = v_pid AND l.status = 'active' AND (l.fim IS NULL OR l.fim > now())
     AND l.org_id <> v_plain_home AND l.org_id <> v_home LIMIT 1;
  IF v_mtarget IS NULL THEN
    SELECT o.id INTO v_mtarget FROM public.organizations o
     WHERE o.id <> v_plain_home AND o.id <> v_home AND NOT o.is_platform LIMIT 1;
    IF v_mtarget IS NULL THEN
      RAISE EXCEPTION 'NOC_PROBE:no_fixture: no third organization to make the plain user a member of';
    END IF;
    INSERT INTO public.licenses (org_id, product_id, status) VALUES (v_mtarget, v_pid, 'active');
  END IF;
  INSERT INTO public.org_memberships (user_id, org_id, org_role, status)
  VALUES (v_plain, v_plain_home,
          COALESCE((SELECT u.org_role FROM public.noctus_users u WHERE u.id = v_plain), 'member'), 'active')
  ON CONFLICT (user_id, org_id) DO UPDATE SET status = 'active', ended_at = NULL;
  INSERT INTO public.org_memberships (user_id, org_id, org_role, status)
  VALUES (v_plain, v_mtarget, 'viewer', 'active')
  ON CONFLICT (user_id, org_id) DO UPDATE SET org_role = 'viewer', status = 'active', ended_at = NULL;
  -- D1 counts ELIGIBLE orgs: the borrowed user's OTHER real memberships and D5 blocks would make
  -- the expectation data-dependent, so they are set aside inside this rolled-back probe.
  UPDATE public.org_memberships SET status = 'removed', ended_at = now()
   WHERE user_id = v_plain AND org_id NOT IN (v_plain_home, v_mtarget) AND status = 'active';
  IF to_regclass('public.org_member_product_access') IS NOT NULL THEN
    EXECUTE 'UPDATE public.org_member_product_access SET unblocked_at = now()
              WHERE user_id = $1 AND unblocked_at IS NULL' USING v_plain;
  END IF;
"""

#: Core 083 (owner D1/D5, 2026-10-14): the member branch counts ELIGIBLE orgs and honours blocks.
_ACCESS_RULES_MIGRATIONS = _ORG_MEMBER_MIGRATIONS + ("083_member_access_rules.sql",)

_PLAIN_HOME_LICENSED_SQL = """
  INSERT INTO public.licenses (org_id, product_id, status)
  SELECT v_plain_home, v_pid, 'active'
   WHERE NOT EXISTS (SELECT 1 FROM public.licenses l
                      WHERE l.org_id = v_plain_home AND l.product_id = v_pid
                        AND l.status = 'active' AND (l.fim IS NULL OR l.fim > now()));
"""

# EXPIRE, never delete: since core 132 every license carries license_events history (NO ACTION FK, append-only),
# so a DELETE is refused (23503) and only `license_events_erase_subject` may remove history. An expired license
# (`fim` in the past) is exactly as ineligible to `current_org_id_for` as an absent one.
_PLAIN_HOME_UNLICENSED_SQL = """
  UPDATE public.licenses SET fim = now() - interval '1 day'
   WHERE org_id = v_plain_home AND product_id = v_pid
     AND status = 'active' AND (fim IS NULL OR fim > now());
"""

_BLOCK_SQL = """
  IF to_regclass('public.org_member_product_access') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: public.org_member_product_access missing — core 083 not applied';
  END IF;
  EXECUTE 'INSERT INTO public.org_member_product_access (user_id, org_id, product_id) VALUES ($1, $2, $3)'
    USING v_plain, {org}, v_pid;
"""

_ORG_MEMBER_REMOVE = """
  UPDATE public.org_memberships SET status = 'removed', ended_at = now()
   WHERE user_id = v_plain AND org_id = v_mtarget;
"""


def _member_refusal_probe(*, probe_id: str, rationale: str, setup: str) -> GuardProbe:
    return _picker_rpc_refusal_probe(
        probe_id=probe_id, code="not_a_member", rationale=rationale,
        setup=_ORG_MEMBER_FIXTURE + setup,
        call="PERFORM public.platform_org_selection_set(v_plain, v_slug, v_mtarget, v_sid);",
        migrations=_ORG_MEMBER_MIGRATIONS,
    )


def _member_helper_probe(
    *, probe_id: str, rationale: str, steps: str, expect: str, what: str,
    migrations: tuple[str, ...] = _ORG_MEMBER_MIGRATIONS,
) -> GuardProbe:
    return _picker_helper_probe(
        probe_id=probe_id, rationale=rationale, steps=_ORG_MEMBER_FIXTURE + steps,
        expect=expect, what=what, migrations=migrations,
    )


_ORG_MEMBER_NOT_A_MEMBER_PROBE = _member_refusal_probe(
    probe_id="platform_org_selection_set.refuses_non_member",
    rationale=(
        "Who may select org X: platform staff OR an ACTIVE member of X. A user with no membership in "
        "the target is refused by the RPC itself -- a compromised or buggy API caller cannot grant it."
    ),
    setup="  DELETE FROM public.org_memberships WHERE user_id = v_plain AND org_id = v_mtarget;",
)

_ORG_MEMBER_REMOVED_PROBE = _member_refusal_probe(
    probe_id="platform_org_selection_set.refuses_removed_member",
    rationale="A REMOVED membership is not a membership: the RPC refuses it exactly like a stranger.",
    setup=_ORG_MEMBER_REMOVE,
)

_ORG_MEMBER_POSITIVE_PROBE = _member_helper_probe(
    probe_id="current_org_id_for.member_selection_resolves_target",
    rationale=(
        "Positive control for members: an ACTIVE member's valid selection (this login, aal1 -- members "
        "never need 2FA, owner Q1 -- licensed target) resolves to the target even though the product "
        "requires 2FA for staff. Without it every 'stops resolving' probe passes vacuously."
    ),
    steps=_PIN_MFA_SQL.format(val="true") + """
  PERFORM public.platform_org_selection_set(v_plain, v_slug, v_mtarget, v_sid);
""" + _caller_sql("v_plain::text", aal="aal1"),
    expect="v_mtarget",
    what="a valid member selection resolves to the target org without aal2",
)

_ORG_MEMBER_REMOVED_FALLBACK_PROBE = _member_helper_probe(
    probe_id="current_org_id_for.removed_member_selection_falls_back_to_home",
    rationale=(
        "Revocation by recheck: ending the membership makes a live selection stop resolving on the "
        "very next query (nothing is cached in the JWT) -- the helper falls back to the HOME rule."
    ),
    steps="""
  INSERT INTO public.platform_org_selections (user_id, product_id, target_org_id, home_org_id, auth_session_id)
  VALUES (v_plain, v_pid, v_mtarget, v_plain_home, v_sid);
""" + _ORG_MEMBER_REMOVE + _caller_sql("v_plain::text", aal="aal1"),
    expect="v_plain_home",
    what="the selection of a removed member falls back to their home org",
)

_ORG_MEMBER_NEVER_REMOVED_ORG_PROBE = _member_helper_probe(
    probe_id="current_org_id_for.removed_member_never_resolves_the_removed_org",
    rationale=(
        "The profile follows a member's pick (owner Q3), so after a RPC selection the 'home' IS the "
        "target. Removing that membership must NOT fall back to it: the home rule itself needs an "
        "ACTIVE membership. With D1 (core 083) the one remaining eligible org (the old home, when "
        "licensed) is landed in silently; otherwise NULL -- never the org they were removed from."
    ),
    steps="""
  PERFORM public.platform_org_selection_set(v_plain, v_slug, v_mtarget, v_sid);
""" + _ORG_MEMBER_REMOVE + _caller_sql("v_plain::text", aal="aal1"),
    expect=(
        "CASE WHEN EXISTS (SELECT 1 FROM public.licenses l WHERE l.org_id = v_plain_home "
        "AND l.product_id = v_pid AND l.status = 'active' AND (l.fim IS NULL OR l.fim > now())) "
        "THEN v_plain_home ELSE NULL::uuid END"
    ),
    what="a removed member never resolves the removed org (the remaining eligible org, else NULL)",
    migrations=_ACCESS_RULES_MIGRATIONS,
)

_ORG_MEMBER_PIN_PROBE = _member_helper_probe(
    probe_id="current_org_id_for.member_pin_mismatch_denied",
    rationale="The pin header only NARROWS for members too: a header naming another org DENIES (NULL), never widens.",
    steps="""
  PERFORM public.platform_org_selection_set(v_plain, v_slug, v_mtarget, v_sid);
""" + _caller_sql("v_plain::text", aal="aal1", header="v_plain_home::text"),
    expect="NULL::uuid",
    what="a mismatching x-noctus-acting-org denies a member selection",
)

_ORG_MEMBER_CUSTOMER_PROBE = _member_helper_probe(
    probe_id="current_org_id_for.customer_role_membership_is_never_served",
    rationale=(
        "An end customer (customer-role membership) never acts through the picker: a selection of "
        "it is not honoured and it is never an ELIGIBLE org (D1, core 083) -- the membership grants "
        "a seat, not staff access. The user lands in their one eligible org (home), never the target."
    ),
    migrations=_ACCESS_RULES_MIGRATIONS,
    steps="""
  UPDATE public.org_memberships SET org_role = 'membro' WHERE user_id = v_plain AND org_id = v_mtarget;
  INSERT INTO public.platform_org_selections (user_id, product_id, target_org_id, home_org_id, auth_session_id)
  VALUES (v_plain, v_pid, v_mtarget, v_plain_home, v_sid);
""" + _caller_sql("v_plain::text", aal="aal1"),
    expect="v_plain_home",
    what="a customer-role membership is never served (the home org is)",
)

_ORG_MEMBER_HOME_REMOVED_PROBE = _member_helper_probe(
    probe_id="current_org_id_for.removed_home_is_never_served",
    rationale=(
        "Even with no selection at all, a user whose profile still names an org they were REMOVED "
        "from never resolves it: the home rule requires an ACTIVE membership. With D1 (core 083) "
        "their only remaining eligible org (the licensed target) is landed in instead."
    ),
    steps="""
  UPDATE public.org_memberships SET status = 'removed', ended_at = now()
   WHERE user_id = v_plain AND org_id = v_plain_home;
""" + _caller_sql("v_plain::text", aal="aal1"),
    expect="v_mtarget",
    what="a user removed from their home org never resolves it (the one eligible org instead)",
    migrations=_ACCESS_RULES_MIGRATIONS,
)

# ---- Multi-org S4b (core 083, owner decisions D1/D5 2026-10-14) ---------------------------------
_D1_TWO_ELIGIBLE_PROBE = _member_helper_probe(
    probe_id="current_org_id_for.member_with_two_eligible_orgs_and_no_selection_is_null",
    rationale=(
        "D1: a member with >=2 eligible orgs (active, non-customer, licensed, not blocked) chooses "
        "on EVERY entry -- without a valid selection PostgREST must not silently serve the "
        "last-active org (the SQL half of the resolver's 409 org_selection_required)."
    ),
    steps=_PLAIN_HOME_LICENSED_SQL + _caller_sql("v_plain::text", aal="aal1"),
    expect="NULL::uuid",
    what="two eligible orgs and no selection resolve NULL",
    migrations=_ACCESS_RULES_MIGRATIONS,
)

_D1_ONE_ELIGIBLE_PROBE = _member_helper_probe(
    probe_id="current_org_id_for.member_with_one_eligible_org_lands_there",
    rationale=(
        "D1: exactly ONE eligible org is landed in silently, even when it is not the last-active "
        "(profile) org -- here the home is unlicensed, so the licensed target is the only choice."
    ),
    steps=_PLAIN_HOME_UNLICENSED_SQL + _caller_sql("v_plain::text", aal="aal1"),
    expect="v_mtarget",
    what="the only eligible org is resolved without a selection",
    migrations=_ACCESS_RULES_MIGRATIONS,
)

_D5_BLOCKED_SELECTION_PROBE = _member_helper_probe(
    probe_id="current_org_id_for.blocked_org_is_never_resolved",
    rationale=(
        "D5: blocking a member from the product in an org makes a live selection of it stop "
        "resolving on the next query (re-checked every call); the remaining eligible org is served."
    ),
    steps=_PLAIN_HOME_LICENSED_SQL + """
  PERFORM public.platform_org_selection_set(v_plain, v_slug, v_mtarget, v_sid);
""" + _BLOCK_SQL.format(org="v_mtarget") + _caller_sql("v_plain::text", aal="aal1"),
    expect="v_plain_home",
    what="a blocked selected org is never resolved",
    migrations=_ACCESS_RULES_MIGRATIONS,
)

_D5_BLOCKED_PICK_PROBE = _picker_rpc_refusal_probe(
    probe_id="platform_org_selection_set.refuses_blocked_member",
    code="product_blocked",
    rationale="D5: the selection RPC itself refuses an org the member is blocked from for the product.",
    setup=_ORG_MEMBER_FIXTURE + _BLOCK_SQL.format(org="v_mtarget"),
    call="PERFORM public.platform_org_selection_set(v_plain, v_slug, v_mtarget, v_sid);",
    migrations=_ACCESS_RULES_MIGRATIONS,
)


def _block_table_probe(*, probe_id: str, guard_name: str, rationale: str, steps: str, what: str) -> GuardProbe:
    return _org_picker_probe(
        probe_id=probe_id, guard_name=guard_name, kind="write_refusal", rationale=rationale,
        migrations=_ACCESS_RULES_MIGRATIONS,
        steps=_ORG_MEMBER_FIXTURE + f"""
  BEGIN
{steps}
    RAISE EXCEPTION 'NOC_PROBE:permitted: {what} succeeded — the {guard_name} guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{guard_name}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;""",
    )


_D5_ONE_LIVE_BLOCK_PROBE = _block_table_probe(
    probe_id="org_member_product_access.one_live_block",
    guard_name="org_member_product_access_one_live",
    rationale="At most ONE live block per (user, org, product): unblocking closes THE row.",
    steps=_BLOCK_SQL.format(org="v_mtarget") + _BLOCK_SQL.format(org="v_mtarget"),
    what="a second live block for the same (user, org, product)",
)

_D5_APPEND_ONLY_PROBE = _block_table_probe(
    probe_id="org_member_product_access.append_only",
    guard_name="org_member_product_access_append_only",
    rationale=(
        "A block row is audit history: identity and blocked_at never change and a closed block is "
        "never re-opened or re-dated -- only closing a live block is allowed."
    ),
    steps=_BLOCK_SQL.format(org="v_mtarget") + """
    EXECUTE 'UPDATE public.org_member_product_access SET blocked_at = blocked_at - interval ''1 day''
              WHERE user_id = $1 AND org_id = $2' USING v_plain, v_mtarget;""",
    what="rewriting blocked_at of a block row",
)

_D5_UNBLOCK_PAIR_PROBE = _block_table_probe(
    probe_id="org_member_product_access.unblocked_by_needs_at",
    guard_name="org_member_product_access_unblocked_by_needs_at",
    rationale="An unblocker without an unblock time is a half-closed block; the CHECK refuses it.",
    steps="""
    EXECUTE 'INSERT INTO public.org_member_product_access (user_id, org_id, product_id, unblocked_by)
             VALUES ($1, $2, $3, $1)' USING v_plain, v_mtarget, v_pid;""",
    what="an unblocked_by without unblocked_at",
)

_D3_MOVE_FORBIDDEN_PROBE = _org_picker_probe(
    probe_id="team_member_move.refuses_an_actor_who_does_not_manage_both_orgs",
    guard_name="team_member_move",
    kind="write_refusal",
    migrations=_ACCESS_RULES_MIGRATIONS,
    rationale=(
        "D3: an org owner/admin may move a user only between orgs where they are owner/admin in "
        "BOTH (platform staff anywhere). A viewer in the source moving themselves out is refused in "
        "SQL -- no caller can skip it."
    ),
    steps=_ORG_MEMBER_FIXTURE + """
  BEGIN
    PERFORM public.team_member_move(v_plain, v_plain, v_mtarget, v_plain_home, 'member', 'add');
    RAISE EXCEPTION 'NOC_PROBE:permitted: a non-manager moved a user — the authority check did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE 'team_membership:forbidden%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;""",
)

_D4_SOLE_MEMBER_KEEPS_PROFILE_PROBE = _org_picker_probe(
    probe_id="team_member_remove.sole_member_keeps_the_profile_in_a_personal_org",
    guard_name="team_member_remove",
    kind="state_assertion",
    migrations=_ACCESS_RULES_MIGRATIONS,
    rationale=(
        "D4: removing a user whose ONLY active membership is this org never deletes the profile "
        "(audit history is append-only); in the same transaction it moves to a personal org of "
        "their own as its owner. Fires the deferred invariant IMMEDIATE (what COMMIT judges)."
    ),
    steps=_ORG_MEMBER_FIXTURE + """
  -- v_plain: a plain member of their home only (mtarget set aside), not an owner there
  UPDATE public.org_memberships SET status = 'removed', ended_at = now()
   WHERE user_id = v_plain AND org_id = v_mtarget;
  UPDATE public.org_memberships SET org_role = 'member' WHERE user_id = v_plain AND org_id = v_plain_home;
  INSERT INTO public.organizations (nome, slug, owner_id, is_personal)
  VALUES ('Pessoal — probe', 'noc-probe-' || gen_random_uuid()::text, v_plain, true)
  RETURNING id INTO v_target;
  BEGIN
    PERFORM public.team_member_remove(v_plain_home, v_plain, NULL::uuid, v_target);
    SET CONSTRAINTS public.org_memberships_profile_org_active IMMEDIATE;
  EXCEPTION WHEN OTHERS THEN
    RAISE EXCEPTION 'NOC_PROBE:violation: removing the sole-org member raised: %', SQLERRM;
  END;
  IF EXISTS (SELECT 1 FROM public.noctus_users n WHERE n.id = v_plain AND n.org_id = v_target AND n.org_role = 'owner')
     AND EXISTS (SELECT 1 FROM public.org_memberships m
                  WHERE m.user_id = v_plain AND m.org_id = v_target AND m.status = 'active' AND m.org_role = 'owner') THEN
    RAISE EXCEPTION 'NOC_PROBE:clean: the profile is kept, owner of its personal org';
  END IF;
  RAISE EXCEPTION 'NOC_PROBE:violation: the profile was not moved to the personal org as its owner';""",
)

_ACCESS_RULES_PROBES: tuple[GuardProbe, ...] = (
    _D1_TWO_ELIGIBLE_PROBE,
    _D1_ONE_ELIGIBLE_PROBE,
    _D5_BLOCKED_SELECTION_PROBE,
    _D5_BLOCKED_PICK_PROBE,
    _D5_ONE_LIVE_BLOCK_PROBE,
    _D5_APPEND_ONLY_PROBE,
    _D5_UNBLOCK_PAIR_PROBE,
    _D3_MOVE_FORBIDDEN_PROBE,
    _D4_SOLE_MEMBER_KEEPS_PROFILE_PROBE,
)

# ---- Multi-org S5b (core 084, owner decisions P1/P3/P5 2026-10-14) -------------------------------
#: Core 084: owner grants are staff-only (P1), staff are never blocked (P3), blocks are owner-only (P5).
_OWNER_GRANT_MIGRATIONS = _ACCESS_RULES_MIGRATIONS + ("084_owner_grant_and_block_rules.sql",)


def _team_rpc_refusal_probe(
    *, probe_id: str, guard_name: str, code: str, rationale: str, setup: str, call: str,
) -> GuardProbe:
    """``call`` (a team RPC) must raise ``team_membership:<code>`` after ``setup``."""
    return _org_picker_probe(
        probe_id=probe_id, guard_name=guard_name, kind="write_refusal", rationale=rationale,
        migrations=_OWNER_GRANT_MIGRATIONS,
        steps=_ORG_MEMBER_FIXTURE + setup + f"""
  BEGIN
    {call}
    RAISE EXCEPTION 'NOC_PROBE:permitted: {guard_name} succeeded — the {code} refusal did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE 'team_membership:{code}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;""",
    )


_P1_SET_ROLE_OWNER_GRANT_PROBE = _team_rpc_refusal_probe(
    probe_id="team_member_set_role.refuses_owner_grant_by_non_staff",
    guard_name="team_member_set_role",
    code="owner_grant_forbidden",
    rationale=(
        "P1: granting `owner` in an org is for NoctusAI staff only. An org OWNER (not staff) promoting "
        "a member to owner is refused in SQL, decided from the actor -- no caller can skip it."
    ),
    setup="""
  UPDATE public.org_memberships SET org_role = 'owner' WHERE user_id = v_plain AND org_id = v_mtarget;
  INSERT INTO public.org_memberships (user_id, org_id, org_role, status)
  VALUES (v_staff, v_mtarget, 'member', 'active')
  ON CONFLICT (user_id, org_id) DO UPDATE SET org_role = 'member', status = 'active', ended_at = NULL;
""",
    call="PERFORM public.team_member_set_role(v_mtarget, v_staff, 'owner', v_plain);",
)

_P1_MOVE_OWNER_GRANT_PROBE = _team_rpc_refusal_probe(
    probe_id="team_member_move.refuses_owner_grant_by_non_staff",
    guard_name="team_member_move",
    code="owner_grant_forbidden",
    rationale=(
        "P1: the move target role follows the same rule -- an org owner of BOTH orgs (not staff) "
        "may move a user but never make them `owner` in the target."
    ),
    setup="""
  UPDATE public.org_memberships SET org_role = 'owner'
   WHERE user_id = v_plain AND org_id IN (v_plain_home, v_mtarget);
  INSERT INTO public.org_memberships (user_id, org_id, org_role, status)
  VALUES (v_staff, v_plain_home, 'member', 'active')
  ON CONFLICT (user_id, org_id) DO UPDATE SET org_role = 'member', status = 'active', ended_at = NULL;
  DELETE FROM public.org_memberships WHERE user_id = v_staff AND org_id = v_mtarget;
""",
    call="PERFORM public.team_member_move(v_plain, v_staff, v_plain_home, v_mtarget, 'owner', 'add');",
)

_P5_ADMIN_CANNOT_BLOCK_PROBE = _team_rpc_refusal_probe(
    probe_id="org_member_product_access_set.refuses_org_admin",
    guard_name="org_member_product_access_set",
    code="forbidden",
    rationale=(
        "P5: blocking/unblocking a member's product access is for the org's OWNER and NoctusAI staff "
        "only; an org ADMIN is refused in SQL."
    ),
    setup="""
  UPDATE public.org_memberships SET org_role = 'admin' WHERE user_id = v_plain AND org_id = v_mtarget;
""",
    call="PERFORM public.org_member_product_access_set(v_plain, v_mtarget, v_plain, v_slug, true);",
)

_P3_STAFF_NEVER_BLOCKED_PROBE = _team_rpc_refusal_probe(
    probe_id="org_member_product_access_set.refuses_blocking_staff",
    guard_name="org_member_product_access_set",
    code="cannot_block_staff",
    rationale="P3: NoctusAI staff can never be blocked from a product, not even by staff.",
    setup="""
  INSERT INTO public.org_memberships (user_id, org_id, org_role, status)
  VALUES (v_staff, v_mtarget, 'member', 'active')
  ON CONFLICT (user_id, org_id) DO UPDATE SET status = 'active', ended_at = NULL;
""",
    call="PERFORM public.org_member_product_access_set(v_staff, v_mtarget, v_staff, v_slug, true);",
)

_OWNER_GRANT_RULES_PROBES: tuple[GuardProbe, ...] = (
    _P1_SET_ROLE_OWNER_GRANT_PROBE,
    _P1_MOVE_OWNER_GRANT_PROBE,
    _P5_ADMIN_CANNOT_BLOCK_PROBE,
    _P3_STAFF_NEVER_BLOCKED_PROBE,
)

_ORG_MEMBER_ROLE_PROBE = _org_picker_probe(
    probe_id="platform_org_selection_set.member_role_is_the_target_membership_role",
    guard_name="platform_org_selection_set",
    kind="state_assertion",
    rationale=(
        "The #1 risk of multi-org (privilege leak): a member's pick moves their profile to the target "
        "with the role of THAT membership ('viewer'), never the role they hold elsewhere, and the "
        "memberships themselves are neither ended nor downgraded."
    ),
    migrations=_ORG_MEMBER_MIGRATIONS,
    steps=_ORG_MEMBER_FIXTURE + """
  PERFORM public.platform_org_selection_set(v_plain, v_slug, v_mtarget, v_sid);
  IF NOT EXISTS (SELECT 1 FROM public.noctus_users u
                  WHERE u.id = v_plain AND u.org_id = v_mtarget AND u.org_role = 'viewer') THEN
    RAISE EXCEPTION 'NOC_PROBE:violation: the profile did not follow the pick with the target membership role';
  END IF;
  IF NOT EXISTS (SELECT 1 FROM public.org_memberships m
                  WHERE m.user_id = v_plain AND m.org_id = v_mtarget AND m.status = 'active' AND m.org_role = 'viewer')
     OR NOT EXISTS (SELECT 1 FROM public.org_memberships m
                     WHERE m.user_id = v_plain AND m.org_id = v_plain_home AND m.status = 'active') THEN
    RAISE EXCEPTION 'NOC_PROBE:violation: following the pick ended or downgraded a membership';
  END IF;
  RAISE EXCEPTION 'NOC_PROBE:clean: the member is a viewer in the target and both memberships are intact';""",
)

_ORG_MEMBER_PROFILE_ORG_ACTIVE_PROBE = GuardProbe(
    id="org_memberships.profile_org_stays_active",
    product="core",
    schema="public",
    guard_name="org_memberships_profile_org_active",
    kind="write_refusal",
    migrations=_ORG_MEMBER_MIGRATIONS,
    rationale=(
        "Every reader that trusts noctus_users.org_id (the Python resolver's common path, products "
        "without the picker) is revocation-safe only because ending the membership a profile points "
        "at is refused unless the profile moves in the same transaction. Without it a removed member "
        "keeps FastAPI access while RLS denies them."
    ),
    sql=_do_block("""
DECLARE
  v_user uuid;
  v_org uuid;
BEGIN
  SELECT n.id, n.org_id INTO v_user, v_org
    FROM public.noctus_users n
    JOIN public.org_memberships m ON m.user_id = n.id AND m.org_id = n.org_id AND m.status = 'active'
   LIMIT 1;
  IF v_user IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: no profile with an active home membership to borrow';
  END IF;
  BEGIN
    UPDATE public.org_memberships SET status = 'removed', ended_at = now()
     WHERE user_id = v_user AND org_id = v_org;
    -- the guard is a DEFERRED constraint trigger and this probe always rolls back: fire it now
    SET CONSTRAINTS public.org_memberships_profile_org_active IMMEDIATE;
    RAISE EXCEPTION 'NOC_PROBE:permitted: ending the membership a profile points at succeeded — the guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE 'org_memberships_profile_org_active:%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
)

_ORG_MEMBER_PROBES: tuple[GuardProbe, ...] = (
    _ORG_MEMBER_PROFILE_ORG_ACTIVE_PROBE,
    _ORG_MEMBER_NOT_A_MEMBER_PROBE,
    _ORG_MEMBER_REMOVED_PROBE,
    _ORG_MEMBER_POSITIVE_PROBE,
    _ORG_MEMBER_REMOVED_FALLBACK_PROBE,
    _ORG_MEMBER_NEVER_REMOVED_ORG_PROBE,
    _ORG_MEMBER_PIN_PROBE,
    _ORG_MEMBER_CUSTOMER_PROBE,
    _ORG_MEMBER_HOME_REMOVED_PROBE,
    _ORG_MEMBER_ROLE_PROBE,
)


# ---- Multi-org S4 (core 082): remove / change-role / accept as MEMBERSHIP operations ---------------
# Each function is one transaction that must keep the 081 invariant (a profile's org is an ACTIVE
# membership) true at COMMIT. The refusals are write_refusals; the profile move is a state assertion
# that fires the DEFERRED invariant trigger IMMEDIATE so the probe judges the same thing COMMIT would.
_TEAM_OPS_MIGRATIONS = ("079_org_memberships.sql", "081_org_member_selection.sql", "082_team_membership_ops.sql")

_TEAM_LAST_OWNER_FIXTURE = """
DECLARE
  v_user uuid;
  v_org  uuid;
BEGIN
  IF to_regprocedure('public.team_member_remove(uuid,uuid)') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: public.team_member_remove missing — core 082 not applied';
  END IF;
  SELECT m.user_id, m.org_id INTO v_user, v_org
    FROM public.org_memberships m
   WHERE m.status = 'active' AND m.org_role = 'owner'
     AND NOT EXISTS (SELECT 1 FROM public.org_memberships o
                      WHERE o.org_id = m.org_id AND o.status = 'active' AND o.org_role = 'owner'
                        AND o.user_id <> m.user_id)
   LIMIT 1;
  IF v_user IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: no organization with exactly one active owner';
  END IF;
  BEGIN
    {call}
    RAISE EXCEPTION 'NOC_PROBE:permitted: {what} succeeded — the last-owner refusal did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE 'team_membership:last_owner%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""

_TEAM_REMOVE_LAST_OWNER_PROBE = GuardProbe(
    id="team_member_remove.refuses_last_owner",
    product="core",
    schema="public",
    guard_name="team_member_remove",
    kind="write_refusal",
    migrations=_TEAM_OPS_MIGRATIONS,
    rationale=(
        "Ending the only ACTIVE owner of an org would leave it unadministrable; the refusal lives in "
        "the function (serialised on the organizations row) so no caller can skip it."
    ),
    sql=_do_block(_TEAM_LAST_OWNER_FIXTURE.format(
        call="PERFORM public.team_member_remove(v_org, v_user);", what="removing the last owner")),
)

_TEAM_SET_ROLE_LAST_OWNER_PROBE = GuardProbe(
    id="team_member_set_role.refuses_demoting_last_owner",
    product="core",
    schema="public",
    guard_name="team_member_set_role",
    kind="write_refusal",
    migrations=_TEAM_OPS_MIGRATIONS,
    rationale="Demoting the only ACTIVE owner is the same hole as removing them.",
    sql=_do_block(_TEAM_LAST_OWNER_FIXTURE.format(
        call="PERFORM public.team_member_set_role(v_org, v_user, 'member');", what="demoting the last owner")),
)

_TEAM_REMOVE_MOVES_PROFILE_PROBE = GuardProbe(
    id="team_member_remove.moves_profile_in_the_same_transaction",
    product="core",
    schema="public",
    guard_name="team_member_remove",
    kind="state_assertion",
    migrations=_TEAM_OPS_MIGRATIONS,
    rationale=(
        "Removing a member from their PROFILE org must move the profile to their most recently "
        "updated other ACTIVE membership in the SAME transaction (org_id + that membership's role): "
        "the deferred org_memberships_profile_org_active trigger refuses COMMIT otherwise. The probe "
        "fires that trigger IMMEDIATE, so it judges what COMMIT would."
    ),
    sql=_do_block("""
DECLARE
  v_user  uuid;
  v_home  uuid;
  v_other uuid;
  v_after uuid;
  v_arole text;
BEGIN
  IF to_regprocedure('public.team_member_remove(uuid,uuid)') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: public.team_member_remove missing — core 082 not applied';
  END IF;
  SELECT n.id, n.org_id INTO v_user, v_home
    FROM public.noctus_users n
    JOIN public.org_memberships m ON m.user_id = n.id AND m.org_id = n.org_id AND m.status = 'active'
   LIMIT 1;
  IF v_user IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: no profile with an active home membership to borrow';
  END IF;
  SELECT o.id INTO v_other FROM public.organizations o WHERE o.id <> v_home LIMIT 1;
  IF v_other IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: no second organization';
  END IF;
  -- a plain member at home (the last-owner refusal is not what this probe judges), a viewer elsewhere
  UPDATE public.org_memberships SET org_role = 'member' WHERE user_id = v_user AND org_id = v_home;
  INSERT INTO public.org_memberships (user_id, org_id, org_role, status)
  VALUES (v_user, v_other, 'viewer', 'active')
  ON CONFLICT (user_id, org_id) DO UPDATE SET org_role = 'viewer', status = 'active', ended_at = NULL;
  BEGIN
    PERFORM public.team_member_remove(v_home, v_user);
    SET CONSTRAINTS public.org_memberships_profile_org_active IMMEDIATE;
  EXCEPTION WHEN OTHERS THEN
    RAISE EXCEPTION 'NOC_PROBE:violation: removing the member raised: %', SQLERRM;
  END;
  SELECT n.org_id, n.org_role INTO v_after, v_arole FROM public.noctus_users n WHERE n.id = v_user;
  IF v_after IS NOT DISTINCT FROM v_other AND v_arole = 'viewer'
     AND EXISTS (SELECT 1 FROM public.org_memberships m
                  WHERE m.user_id = v_user AND m.org_id = v_home AND m.status = 'removed' AND m.ended_at IS NOT NULL) THEN
    RAISE EXCEPTION 'NOC_PROBE:clean: the profile moved to the other membership with its role and the home membership ended';
  END IF;
  RAISE EXCEPTION 'NOC_PROBE:violation: profile org=% role=% (expected % / viewer) after removal from the profile org', v_after, v_arole, v_other;
END;
"""),
)

_TEAM_ACCEPT_ACTIVE_MEMBER_PROBE = GuardProbe(
    id="team_invitation_accept.refuses_an_active_member",
    product="core",
    schema="public",
    guard_name="team_invitation_accept",
    kind="write_refusal",
    migrations=_TEAM_OPS_MIGRATIONS,
    rationale=(
        "Accepting an invitation must not re-link or re-role a membership that is already ACTIVE "
        "(replays stay refused); the activation is conditional on removed/invited rows only."
    ),
    sql=_do_block("""
DECLARE
  v_user  uuid;
  v_home  uuid;
  v_email text;
  v_inv   uuid;
BEGIN
  IF to_regprocedure('public.team_invitation_accept(uuid,uuid)') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: public.team_invitation_accept missing — core 082 not applied';
  END IF;
  SELECT n.id, n.org_id, au.email INTO v_user, v_home, v_email
    FROM public.noctus_users n
    JOIN auth.users au ON au.id = n.id
    JOIN public.org_memberships m ON m.user_id = n.id AND m.org_id = n.org_id AND m.status = 'active'
   WHERE au.email IS NOT NULL
   LIMIT 1;
  IF v_user IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: no profile with an auth email and an active home membership';
  END IF;
  INSERT INTO public.invitations (org_id, email, role, invited_by, token)
  VALUES (v_home, v_email, 'member', v_user, 'noc-probe-' || gen_random_uuid()::text)
  RETURNING id INTO v_inv;
  BEGIN
    PERFORM public.team_invitation_accept(v_inv, v_user);
    RAISE EXCEPTION 'NOC_PROBE:permitted: accepting an invitation into an org the user is already an active member of succeeded — the refusal did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE 'team_membership:already_member%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
)

_TEAM_OPS_PROBES: tuple[GuardProbe, ...] = (
    _TEAM_REMOVE_LAST_OWNER_PROBE,
    _TEAM_SET_ROLE_LAST_OWNER_PROBE,
    _TEAM_REMOVE_MOVES_PROFILE_PROBE,
    _TEAM_ACCEPT_ACTIVE_MEMBER_PROBE,
)



def _picker_constraint_probe(*, probe_id: str, guard_name: str, rationale: str, declare: str, steps: str, what: str) -> GuardProbe:
    return GuardProbe(
        id=probe_id, product="core", schema="public", guard_name=guard_name, kind="write_refusal",
        migrations=_ORG_PICKER_MIGRATIONS, rationale=rationale,
        sql=_do_block(f"""
DECLARE
{declare}
BEGIN
  BEGIN
{steps}
    RAISE EXCEPTION 'NOC_PROBE:permitted: {what} succeeded — the {guard_name} guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{guard_name}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
    )


_ORG_PICKER_DB_SCHEMA_UNIQUE_PROBE = _picker_constraint_probe(
    probe_id="products.db_schema.unique",
    guard_name="products_db_schema_key",
    rationale=(
        "current_org_id_for(p_schema) resolves the product FROM db_schema; two products sharing "
        "one schema would make a staff selection for one silently apply to the other."
    ),
    declare="  v_a uuid; v_b uuid; v_schema text;",
    steps="""    SELECT id, db_schema INTO v_a, v_schema FROM public.products WHERE db_schema IS NOT NULL LIMIT 1;
    SELECT id INTO v_b FROM public.products WHERE id <> v_a LIMIT 1;
    IF v_a IS NULL OR v_b IS NULL THEN
      RAISE EXCEPTION 'NOC_PROBE:no_fixture: needs two products rows, one with a db_schema';
    END IF;
    UPDATE public.products SET db_schema = v_schema WHERE id = v_b;""",
    what="giving two products the same db_schema",
)

_ORG_PICKER_READY_NEEDS_SCHEMA_PROBE = _picker_constraint_probe(
    probe_id="products.org_picker_ready.needs_db_schema",
    guard_name="products_org_picker_ready_needs_schema",
    rationale="A product flagged picker-ready must name its schema, else the RPC/helper cannot resolve it.",
    declare="  v_a uuid;",
    steps="""    SELECT id INTO v_a FROM public.products LIMIT 1;
    IF v_a IS NULL THEN
      RAISE EXCEPTION 'NOC_PROBE:no_fixture: needs one products row';
    END IF;
    UPDATE public.products SET db_schema = NULL, org_picker_ready = true WHERE id = v_a;""",
    what="marking a product org_picker_ready with no db_schema",
)

_ORG_PICKER_ENDED_PAIR_PROBE = _picker_constraint_probe(
    probe_id="platform_org_selections.ended_pair.check",
    guard_name="platform_org_selections_ended_pair",
    rationale="A selection is live (no ended_at, no ended_by) or ended (both): half-ended rows would be neither.",
    declare="  v_staff uuid; v_home uuid; v_pid uuid; v_org uuid;",
    steps=_probe_own_org_sql("v_org") + """    SELECT u.id, u.org_id INTO v_staff, v_home FROM public.noctus_users u LIMIT 1;
    SELECT id INTO v_pid FROM public.products LIMIT 1;
    IF v_staff IS NULL OR v_pid IS NULL THEN
      RAISE EXCEPTION 'NOC_PROBE:no_fixture: needs one noctus_users and products row';
    END IF;
    INSERT INTO public.platform_org_selections
      (user_id, product_id, target_org_id, home_org_id, auth_session_id, ended_at, ended_by)
    VALUES (v_staff, v_pid, v_org, v_home, gen_random_uuid(), now(), NULL);""",
    what="inserting a selection with ended_at set but no ended_by",
)

# core 072 -- public.audit_acting_write(): a write the BROWSER sends to PostgREST while acting
# must leave exactly one audit row in the TARGET org; nobody else's write leaves any. The probe
# table lives in the fixture product's own schema (so current_org_id_for(v_schema) resolves) and
# is created + written as `authenticated` inside the rolled-back transaction.
_ACTING_AUDIT_DECLARE = _ORG_PICKER_DECLARE + "  v_n int; v_rid uuid; v_acting uuid; v_role text; v_tag uuid;\n"

_ACTING_AUDIT_SETUP = """
  IF to_regprocedure('public.audit_acting_write()') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: public.audit_acting_write() missing — core 072 not applied';
  END IF;
  EXECUTE format('CREATE TABLE %I.noc_probe_acting_audit (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), org_id uuid)', v_schema);
  EXECUTE format('GRANT INSERT ON %I.noc_probe_acting_audit TO authenticated', v_schema);
  EXECUTE format('GRANT USAGE ON SCHEMA %I TO authenticated', v_schema);
  EXECUTE format('CREATE TRIGGER audit_acting_write AFTER INSERT OR UPDATE OR DELETE ON %I.noc_probe_acting_audit '
                 'FOR EACH ROW EXECUTE FUNCTION public.audit_acting_write(%L)', v_schema, v_schema);
"""


def _acting_audit_probe(*, probe_id: str, rationale: str, caller: str, org: str, verdict: str) -> GuardProbe:
    """INSERT one probe row as ``authenticated`` with the caller forged by ``caller`` (after a live
    selection for v_staff exists), then hand the audit rows written for it to ``verdict``."""
    steps = _ACTING_AUDIT_SETUP + """
  PERFORM public.platform_org_selection_set(v_staff, v_slug, v_target, v_sid);
  SELECT s.id INTO v_sel FROM public.platform_org_selections s
   WHERE s.user_id = v_staff AND s.product_id = v_pid AND s.ended_at IS NULL;
""" + caller + f"""
  v_rid := gen_random_uuid();
  SET LOCAL ROLE authenticated;
  EXECUTE format('INSERT INTO %I.noc_probe_acting_audit (id, org_id) VALUES ($1, $2)', v_schema) USING v_rid, {org};
  RESET ROLE;
  SELECT count(*), max(a.org_id::text)::uuid, max(a.acting_org_id::text)::uuid, max(a.role), max(a.act_as_session_id::text)::uuid
    INTO v_n, v_got, v_acting, v_role, v_tag
    FROM public.audit_logs a
   WHERE a.resource_type = v_schema || '.noc_probe_acting_audit' AND a.resource_id = v_rid::text;
""" + verdict
    return GuardProbe(
        id=probe_id,
        product="core",
        schema="public",
        guard_name="audit_acting_write",
        kind="state_assertion",
        migrations=_ORG_PICKER_MIGRATIONS + ("072_audit_acting_write.sql",),
        rationale=rationale,
        sql=_do_block(_ACTING_AUDIT_DECLARE + "BEGIN\n" + _ORG_PICKER_FIXTURE + steps + "\nEND;\n"),
    )


_ACTING_AUDIT_ACTING_WRITE_PROBE = _acting_audit_probe(
    probe_id="audit_acting_write.acting_postgrest_write_is_audited_in_target",
    rationale=(
        "A staff member acting in another org who writes straight through PostgREST must leave "
        "exactly ONE audit row, client-visible in the TARGET org and tagged platform_support with "
        "the home org + the live selection -- otherwise the client cannot see who changed their data."
    ),
    caller=_caller_sql("v_staff::text"),
    org="v_target",
    verdict="""
  IF v_n = 1 AND v_got = v_target AND v_acting = v_home AND v_role = 'platform_support' AND v_tag = v_sel THEN
    RAISE EXCEPTION 'NOC_PROBE:clean: one acting audit row (org=target, acting=home, platform_support, selection id)';
  END IF;
  RAISE EXCEPTION 'NOC_PROBE:violation: acting write audit rows=% org=% acting=% role=% selection=% (expected 1 / % / % / platform_support / %)',
    v_n, v_got, v_acting, v_role, v_tag, v_target, v_home, v_sel;""",
)

_ACTING_AUDIT_PLAIN_WRITE_PROBE = _acting_audit_probe(
    probe_id="audit_acting_write.non_acting_write_writes_nothing",
    rationale=(
        "Control: an ordinary user writing in their own org is not acting -- the trigger must stay "
        "silent (no audit noise, and the positive probe above is not vacuous)."
    ),
    caller=_caller_sql("v_plain::text"),
    org="v_plain_home",
    verdict="""
  IF v_n = 0 THEN
    RAISE EXCEPTION 'NOC_PROBE:clean: a non-acting write wrote no acting audit row';
  END IF;
  RAISE EXCEPTION 'NOC_PROBE:violation: a non-acting write wrote % acting audit row(s)', v_n;""",
)


_ORG_PICKER_PROBES: tuple[GuardProbe, ...] = (
    _ORG_PICKER_DB_SCHEMA_UNIQUE_PROBE,
    _ORG_PICKER_READY_NEEDS_SCHEMA_PROBE,
    _ORG_PICKER_ENDED_PAIR_PROBE,
    _ORG_PICKER_ONE_LIVE_PROBE,
    _ORG_PICKER_SET_UNLICENSED_PROBE,
    _ORG_PICKER_SET_NOT_READY_PROBE,
    _ORG_PICKER_HELPER_POSITIVE_PROBE,
    _ORG_PICKER_HELPER_NON_STAFF_PROBE,
    _ORG_PICKER_HELPER_SESSION_PROBE,
    _ORG_PICKER_HELPER_AAL1_PROBE,
    _ORG_PICKER_HELPER_AAL1_OPTIONAL_PROBE,
    _ORG_PICKER_HELPER_LICENSE_PROBE,
    _ORG_PICKER_HELPER_HEADER_PROBE,
    _ORG_PICKER_HELPER_HEADER_MATCH_PROBE,
    _ORG_PICKER_REVOKE_PROBE,
    _ORG_PICKER_HELPER_STALE_HEADER_PROBE,
    _ORG_PICKER_HELPER_SESSION_GONE_PROBE,
    _ORG_PICKER_HELPER_NOT_READY_PROBE,
    _ORG_PICKER_HELPER_STAFF_ROLE_PROBE,
    _ORG_PICKER_HELPER_NO_SELECTION_PROBE,
    _ORG_PICKER_HELPER_NO_SELECTION_AAL1_OPTIONAL_PROBE,
    _ORG_PICKER_HELPER_NO_SELECTION_AAL1_REQUIRED_PROBE,
    _ORG_PICKER_PRODUCT_REVOKE_PROBE,
    *_ORG_MEMBER_PROBES,
    *_TEAM_OPS_PROBES,
    *_ACCESS_RULES_PROBES,
    *_OWNER_GRANT_RULES_PROBES,
    _ACTING_AUDIT_ACTING_WRITE_PROBE,
    _ACTING_AUDIT_PLAIN_WRITE_PROBE,
)


_CERTIDAO_CONSULTA_ORIGEM_PROBE = GuardProbe(
    id="certidao_consultas.origem.closed_vocabulary",
    product="social-wiring",
    schema="social_wiring",
    guard_name="certidao_consultas_origem_check",
    kind="write_refusal",
    migrations=("147_certidoes_origem_manual.sql",),
    rationale=(
        "`origem` decides whether a consulta is billable InfoSimples work "
        "or a manual registration that must never be billed or re-fetched; "
        "a value outside the two the code branches on would be treated as "
        "neither, silently."
    ),
    sql=_do_block("""
DECLARE
  alvo uuid;
BEGIN
  SELECT id INTO alvo FROM social_wiring.certidao_consultas LIMIT 1;
  IF alvo IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: social_wiring.certidao_consultas has no row to probe';
  END IF;
  BEGIN
    UPDATE social_wiring.certidao_consultas SET origem = 'noc_probe_invalida' WHERE id = alvo;
    RAISE EXCEPTION 'NOC_PROBE:permitted: origem accepted a value outside automatica|manual';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%certidao_consultas_origem_check%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
)



_CERTIDAO_CONSULTA_DOCUMENTO_PROBE = GuardProbe(
    id="certidao_consultas.documento.required_for_automatica",
    product="social-wiring",
    schema="social_wiring",
    guard_name="certidao_consultas_documento_automatica_check",
    kind="write_refusal",
    migrations=("307_certidao_consulta_manual_sem_documento.sql",),
    rationale=(
        "Migration 307 relaxed `documento` NOT NULL so a MANUAL cell holder "
        "can exist for a party known only by name (F86); an AUTOMATIC "
        "consulta is billed InfoSimples work whose CPF/CNPJ is the API "
        "parameter — one without it would be dispatched with nothing to look up."
    ),
    sql=_do_block("""
DECLARE
  alvo uuid;
BEGIN
  SELECT id INTO alvo FROM social_wiring.certidao_consultas WHERE origem = 'automatica' LIMIT 1;
  IF alvo IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: social_wiring.certidao_consultas has no automatica row to probe';
  END IF;
  BEGIN
    UPDATE social_wiring.certidao_consultas SET documento = NULL WHERE id = alvo;
    RAISE EXCEPTION 'NOC_PROBE:permitted: an automatica consulta accepted a NULL documento';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%certidao_consultas_documento_automatica_check%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
)

# ---------------------------------------------------------------------------
# Registry — agents Agent Studio (migrations 012 + 013).
# ---------------------------------------------------------------------------
#
# Fully self-provisioning: `agents.agents.org_id` has no FK, so every probe
# fabricates its own org id, agent, version(s) and children inside the
# rolled-back transaction — no production row is borrowed or touched. The
# only `no_fixture` path is "the migration is not applied" (to_regclass).
# Setup statements live INSIDE the classified sub-block on purpose: a setup
# failure surfaces as `ambiguous` (its SQLERRM never carries the guard's
# fragment), never as a false `refused`.

_AGENTS_SCHEMA = "agents"
_AGENTS_STUDIO_MIGRATIONS = ("012_agent_studio_definitions.sql",)
_AGENTS_KE_MIGRATIONS = ("013_agent_studio_knowledge_evals.sql",)
_AGENTS_PROBE_AGENT_SQL = (
    f"INSERT INTO {_AGENTS_SCHEMA}.agents (org_id, key, nome, runtime, definition_mode) "
    "VALUES (v_org, 'noc-probe', 'NOC probe', 'claude_sdk', 'studio') RETURNING id INTO v_agent;"
)


def _agents_version_sql(status: str, versao: int, into: str) -> str:
    return (
        f"INSERT INTO {_AGENTS_SCHEMA}.agent_versions "
        "(org_id, agent_id, versao, status, model, effort, created_by) "
        f"VALUES (v_org, v_agent, {versao}, '{status}', 'claude-opus-5', 'high', v_org) "
        f"RETURNING id INTO {into};"
    )


def _agents_studio_probe(
    *, probe_id: str, guard_name: str, attack_sql: str, guard_fragment: str, what: str, rationale: str,
    migrations: tuple[str, ...] = _AGENTS_STUDIO_MIGRATIONS, requires_table: str | None = None,
) -> GuardProbe:
    fragment_lit = _sql_lit(guard_fragment)
    what_lit = _sql_lit(what)
    extra_fixture = (
        f"""
  IF to_regclass('{_AGENTS_SCHEMA}.{requires_table}') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: {_AGENTS_SCHEMA}.{requires_table} does not exist ({migrations[0]} not applied)';
  END IF;"""
        if requires_table
        else ""
    )
    sql = _do_block(f"""
DECLARE
  v_org uuid := gen_random_uuid();
  v_agent uuid;
  v_version uuid;
  v_version2 uuid;
  v_skill uuid;
  v_file uuid;
  v_client uuid;
  v_case uuid;
  v_run uuid;
BEGIN
  IF to_regclass('{_AGENTS_SCHEMA}.agent_versions') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: {_AGENTS_SCHEMA}.agent_versions does not exist (migration 012 not applied)';
  END IF;{extra_fixture}
  BEGIN
    {_AGENTS_PROBE_AGENT_SQL}
{attack_sql}
    RAISE EXCEPTION 'NOC_PROBE:permitted: {what_lit} succeeded — the guard under test did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{fragment_lit}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
""")
    return GuardProbe(
        id=probe_id,
        product="agents",
        schema=_AGENTS_SCHEMA,
        guard_name=guard_name,
        kind="write_refusal",
        migrations=migrations,
        sql=sql,
        rationale=rationale,
    )


_AGENTS_STUDIO_PROBES: tuple[GuardProbe, ...] = (
    _agents_studio_probe(
        probe_id="agent_versions.one_ativa_per_agent",
        guard_name="agent_versions_one_ativa_idx",
        attack_sql=(
            f"    {_agents_version_sql('ativa', 1, 'v_version')}\n"
            f"    {_agents_version_sql('ativa', 2, 'v_version2')}"
        ),
        guard_fragment="agent_versions_one_ativa_idx",
        what="a second ativa version for the same agent",
        rationale=(
            "At most one published (ativa) version per agent (Agent Studio §A3): "
            "two would make 'the version a new conversation runs' ambiguous."
        ),
    ),
    _agents_studio_probe(
        probe_id="agent_versions.one_rascunho_per_agent",
        guard_name="agent_versions_one_rascunho_idx",
        attack_sql=(
            f"    {_agents_version_sql('rascunho', 1, 'v_version')}\n"
            f"    {_agents_version_sql('rascunho', 2, 'v_version2')}"
        ),
        guard_fragment="agent_versions_one_rascunho_idx",
        what="a second rascunho version for the same agent",
        rationale=(
            "Exactly one draft per agent (§A3) — two drafts would split edits "
            "and let the eval gate judge one while another is published."
        ),
    ),
    _agents_studio_probe(
        probe_id="agent_versions.published_is_immutable",
        guard_name="guard_agent_version_immutable",
        attack_sql=(
            f"    {_agents_version_sql('ativa', 1, 'v_version')}\n"
            f"    UPDATE {_AGENTS_SCHEMA}.agent_versions SET model = 'claude-sonnet-5' WHERE id = v_version;"
        ),
        guard_fragment="version_immutable",
        what="UPDATE of a published version's model",
        rationale=(
            "A published version is immutable (§A3/§H3): conversations and "
            "compiled_prompts point at it as proof of what ran."
        ),
    ),
    _agents_studio_probe(
        probe_id="agent_prompt_sections.published_parent_is_immutable",
        guard_name="guard_version_child_immutable",
        attack_sql=(
            f"    {_agents_version_sql('ativa', 1, 'v_version')}\n"
            f"    INSERT INTO {_AGENTS_SCHEMA}.agent_prompt_sections (org_id, version_id, chave, titulo, ordem, conteudo) "
            "VALUES (v_org, v_version, 'noc-probe', 'NOC probe', 1, 'x');"
        ),
        guard_fragment="version_immutable",
        what="INSERT of a prompt section into a published version",
        rationale=(
            "Sections/skills of a published version are frozen with it (§B1) — "
            "otherwise the published prompt text silently changes."
        ),
    ),
    _agents_studio_probe(
        probe_id="agent_skill_files.published_parent_is_immutable",
        guard_name="guard_skill_file_immutable",
        attack_sql=(
            f"    {_agents_version_sql('rascunho', 1, 'v_version')}\n"
            f"    INSERT INTO {_AGENTS_SCHEMA}.agent_skills (org_id, version_id, nome, descricao, corpo) "
            "VALUES (v_org, v_version, 'noc-probe', 'NOC probe', 'x') RETURNING id INTO v_skill;\n"
            f"    INSERT INTO {_AGENTS_SCHEMA}.agent_skill_files (org_id, skill_id, caminho, conteudo) "
            "VALUES (v_org, v_skill, 'noc-probe.md', 'x') RETURNING id INTO v_file;\n"
            f"    UPDATE {_AGENTS_SCHEMA}.agent_versions SET status = 'ativa' WHERE id = v_version;\n"
            f"    UPDATE {_AGENTS_SCHEMA}.agent_skill_files SET conteudo = 'changed' WHERE id = v_file;"
        ),
        guard_fragment="version_immutable",
        what="UPDATE of a skill file whose version was published",
        rationale=(
            "Skill reference files are part of the published version (§B1); "
            "they are reached through agent_skills, so they carry their own guard."
        ),
    ),
    _agents_studio_probe(
        probe_id="compiled_prompts.write_once",
        guard_name="guard_compiled_prompt_immutable",
        attack_sql=(
            f"    {_agents_version_sql('ativa', 1, 'v_version')}\n"
            f"    INSERT INTO {_AGENTS_SCHEMA}.compiled_prompts (org_id, hash, version_id, texto, manifest) "
            "VALUES (v_org, 'sha256:' || repeat('0', 64), v_version, 'x', '[]'::jsonb);\n"
            f"    UPDATE {_AGENTS_SCHEMA}.compiled_prompts SET texto = 'changed' WHERE org_id = v_org;"
        ),
        guard_fragment="compiled_prompt_immutable",
        what="UPDATE of a stored compiled prompt",
        rationale=(
            "compiled_prompts is the proof-of-use record (§A7): the exact text a "
            "turn ran with must never be rewritten after the fact."
        ),
    ),
    _agents_studio_probe(
        probe_id="agent_versions.published_delete_refused",
        guard_name="guard_agent_version_immutable",
        attack_sql=(
            f"    {_agents_version_sql('ativa', 1, 'v_version')}\n"
            f"    DELETE FROM {_AGENTS_SCHEMA}.agent_versions WHERE id = v_version;"
        ),
        guard_fragment="version_immutable",
        what="DELETE of a published version",
        rationale=(
            "Only a draft may be deleted (discard) — a published version is the "
            "proof of what conversations ran; deleting it erases history."
        ),
    ),
    _agents_studio_probe(
        probe_id="agent_versions.substituida_to_ativa_refused",
        guard_name="guard_agent_version_immutable",
        attack_sql=(
            f"    {_agents_version_sql('substituida', 1, 'v_version')}\n"
            f"    UPDATE {_AGENTS_SCHEMA}.agent_versions SET status = 'ativa' WHERE id = v_version;"
        ),
        guard_fragment="version_immutable",
        what="UPDATE of a superseded version back to ativa",
        rationale=(
            "Re-activation must go through a new draft + publish (eval gate, audit); "
            "flipping substituida -> ativa would bypass both."
        ),
    ),
    _agents_studio_probe(
        probe_id="agent_prompt_sections.child_delete_under_published_parent",
        guard_name="guard_version_child_immutable",
        attack_sql=(
            f"    {_agents_version_sql('rascunho', 1, 'v_version')}\n"
            f"    INSERT INTO {_AGENTS_SCHEMA}.agent_prompt_sections (org_id, version_id, chave, titulo, ordem, conteudo) "
            "VALUES (v_org, v_version, 'noc-probe', 'NOC probe', 1, 'x');\n"
            f"    UPDATE {_AGENTS_SCHEMA}.agent_versions SET status = 'ativa' WHERE id = v_version;\n"
            f"    DELETE FROM {_AGENTS_SCHEMA}.agent_prompt_sections WHERE version_id = v_version;"
        ),
        guard_fragment="version_immutable",
        what="DELETE of a section of a published version",
        rationale=(
            "Removing a section silently changes the published prompt exactly like "
            "an edit would — the child guard must refuse DELETE too."
        ),
    ),
    _agents_studio_probe(
        probe_id="compiled_prompts.delete_refused",
        guard_name="guard_compiled_prompt_immutable",
        attack_sql=(
            f"    {_agents_version_sql('ativa', 1, 'v_version')}\n"
            f"    INSERT INTO {_AGENTS_SCHEMA}.compiled_prompts (org_id, hash, version_id, texto, manifest) "
            "VALUES (v_org, 'sha256:' || repeat('0', 64), v_version, 'x', '[]'::jsonb);\n"
            f"    DELETE FROM {_AGENTS_SCHEMA}.compiled_prompts WHERE org_id = v_org;"
        ),
        guard_fragment="compiled_prompt_immutable",
        what="DELETE of a stored compiled prompt outside erase_compiled_prompts",
        rationale=(
            "Proof-of-use rows are write-once (§A7); the ONLY deletion path is the "
            "service_role LGPD erasure function `agents.erase_compiled_prompts`."
        ),
    ),
    _agents_studio_probe(
        probe_id="agents.publicacao_limiar_floor",
        guard_name="agents_publicacao_limiar_floor",
        attack_sql=f"    UPDATE {_AGENTS_SCHEMA}.agents SET publicacao_limiar = 0.1 WHERE id = v_agent;",
        guard_fragment="agents_publicacao_limiar_floor",
        what="UPDATE of publicacao_limiar below the 0.5 floor",
        rationale=(
            "A threshold of 0.1 makes the publish eval gate decorative (wave-1 "
            "security review H2) — the floor holds whatever the write path."
        ),
    ),
    _agents_studio_probe(
        probe_id="agent_versions.override_reason_len",
        guard_name="agent_versions_override_reason_len",
        attack_sql=(
            f"    INSERT INTO {_AGENTS_SCHEMA}.agent_versions "
            "(org_id, agent_id, versao, status, model, effort, created_by, publish_override_reason) "
            "VALUES (v_org, v_agent, 1, 'ativa', 'claude-opus-5', 'high', v_org, '   curto      ');"
        ),
        guard_fragment="agent_versions_override_reason_len",
        what="a publish override reason under 20 chars once trimmed",
        rationale=(
            "Bypassing the eval gate must carry a real, reviewable reason (L1) — "
            "whitespace padding must not satisfy it."
        ),
    ),
    _agents_studio_probe(
        probe_id="agent_audit_log.append_only",
        guard_name="guard_audit_log_append_only",
        attack_sql=(
            f"    INSERT INTO {_AGENTS_SCHEMA}.agent_audit_log (org_id, agent_id, acao) "
            "VALUES (v_org, v_agent, 'publicado');\n"
            f"    UPDATE {_AGENTS_SCHEMA}.agent_audit_log SET acao = 'publicado_override' WHERE agent_id = v_agent;"
        ),
        guard_fragment="audit_log_append_only",
        what="UPDATE of an audit log row",
        rationale=(
            "The governance audit trail (threshold changes, publishes, overrides, "
            "discards) is append-only — a rewritable log proves nothing."
        ),
    ),
    _agents_studio_probe(
        probe_id="agent_audit_log.agent_id_null_needs_the_delete_rpc",
        guard_name="guard_audit_log_append_only",
        migrations=("012_agent_studio_definitions.sql", "048_agent_lifecycle_delete.sql"),
        attack_sql=(
            f"    INSERT INTO {_AGENTS_SCHEMA}.agent_audit_log (org_id, agent_id, acao) "
            "VALUES (v_org, v_agent, 'publicado');\n"
            f"    UPDATE {_AGENTS_SCHEMA}.agent_audit_log SET agent_id = NULL WHERE agent_id = v_agent;"
        ),
        guard_fragment="audit_log_append_only",
        what="UPDATE of an audit row's agent_id to NULL outside agents.excluir_agente",
        rationale=(
            "048 lets the audit log lose exactly one thing -- agent_id -> NULL -- and only while the transaction-local "
            "flag agents.agent_delete is on (set by the deletion RPC around its DELETE). Without the flag the "
            "carve-out must not open: a caller that can reach the table cannot unlink the trail from its agent."
        ),
    ),
    _agents_studio_probe(
        probe_id="agent_audit_log.identifica_agente",
        guard_name="agent_audit_log_identifica_agente",
        migrations=("012_agent_studio_definitions.sql", "048_agent_lifecycle_delete.sql"),
        attack_sql=(
            f"    INSERT INTO {_AGENTS_SCHEMA}.agent_audit_log (org_id, agent_id, acao) "
            "VALUES (v_org, NULL, 'agente_criado');"
        ),
        guard_fragment="agent_audit_log_identifica_agente",
        what="an audit row naming no agent (agent_id NULL and agent_key NULL)",
        rationale=(
            "048 makes agent_id nullable so the trail outlives a deleted agent; the CHECK keeps that from becoming "
            "an anonymous row: a row without an agent_id must carry the agent_key snapshot."
        ),
    ),
    _agents_studio_probe(
        probe_id="agent_audit_log.delete_refused",
        guard_name="guard_audit_log_append_only",
        migrations=("012_agent_studio_definitions.sql", "048_agent_lifecycle_delete.sql"),
        attack_sql=(
            f"    INSERT INTO {_AGENTS_SCHEMA}.agent_audit_log (org_id, agent_id, acao) "
            "VALUES (v_org, v_agent, 'publicado');\n"
            f"    DELETE FROM {_AGENTS_SCHEMA}.agent_audit_log WHERE agent_id = v_agent;"
        ),
        guard_fragment="audit_log_append_only",
        what="DELETE of an audit log row",
        rationale=(
            "The carve-out of 048 is an UPDATE of agent_id only; a DELETE stays refused under every flag state "
            "(deleting an agent unlinks its audit rows, it never removes them)."
        ),
    ),
    _agents_studio_probe(
        probe_id="agent_client_entries.active_cap",
        guard_name="guard_client_entry_cap",
        attack_sql=(
            f"    INSERT INTO {_AGENTS_SCHEMA}.agent_clients (org_id, agent_id, slug, nome) "
            "VALUES (v_org, v_agent, 'noc-probe', 'NOC probe') RETURNING id INTO v_client;\n"
            f"    INSERT INTO {_AGENTS_SCHEMA}.agent_client_entries (org_id, client_id, tipo, titulo) "
            "SELECT v_org, v_client, 'nota', 'n' || g FROM generate_series(1, 200) AS g;\n"
            f"    INSERT INTO {_AGENTS_SCHEMA}.agent_client_entries (org_id, client_id, tipo, titulo) "
            "VALUES (v_org, v_client, 'nota', 'overflow');"
        ),
        guard_fragment="client_entries_cap",
        what="a 201st active entry on one client",
        rationale=(
            "The client brain is compiled into every bound turn (a live, ungated "
            "prompt input) — capped at 200 active entries (M3)."
        ),
    ),
    _agents_studio_probe(
        probe_id="eval_results.status_check",
        guard_name="eval_results_status_check",
        migrations=(*_AGENTS_KE_MIGRATIONS, "014_agent_studio_cost.sql"),
        requires_table="eval_results",
        attack_sql=(
            f"    {_agents_version_sql('ativa', 1, 'v_version')}\n"
            f"    INSERT INTO {_AGENTS_SCHEMA}.eval_cases (org_id, agent_id, slug, titulo, entrada, criterios) "
            "VALUES (v_org, v_agent, 'noc-probe', 'NOC probe', 'entrada', '{\"deve\": [\"x\"]}'::jsonb) "
            "RETURNING id INTO v_case;\n"
            f"    INSERT INTO {_AGENTS_SCHEMA}.eval_runs (org_id, agent_id, version_id, compiled_hash, status, limiar, started_by) "
            "VALUES (v_org, v_agent, v_version, 'sha256:noc-probe', 'pendente', 0.8, v_org) "
            "RETURNING id INTO v_run;\n"
            f"    INSERT INTO {_AGENTS_SCHEMA}.eval_results (org_id, run_id, case_id, status) "
            "VALUES (v_org, v_run, v_case, 'lixo');"
        ),
        guard_fragment="eval_results_status_check",
        what="an eval_results row with a status outside the CHECK's allowlist",
        rationale=(
            "Contract §L: `'pulado'` (the cost-cap skip status) joins "
            "pendente/aprovado/reprovado/erro — the CHECK must still reject "
            "anything outside that fixed set, including a typo that would "
            "otherwise silently corrupt the run's aprovados/score math."
        ),
    ),
    _agents_studio_probe(
        probe_id="eval_runs.modelo_geracao_allowlist",
        guard_name="eval_runs_modelo_geracao_check",
        migrations=(*_AGENTS_KE_MIGRATIONS, "014_agent_studio_cost.sql"),
        requires_table="eval_runs",
        attack_sql=(
            f"    {_agents_version_sql('ativa', 1, 'v_version')}\n"
            f"    INSERT INTO {_AGENTS_SCHEMA}.eval_runs "
            "(org_id, agent_id, version_id, compiled_hash, status, limiar, started_by, modelo_geracao) "
            "VALUES (v_org, v_agent, v_version, 'sha256:noc-probe', 'pendente', 0.8, v_org, 'claude-opus-5');"
        ),
        guard_fragment="eval_runs_modelo_geracao_check",
        what="an eval run whose modelo_geracao is outside the cheaper-iteration allowlist",
        rationale=(
            "Contract §L: the cheaper-iteration override exists to let a run "
            "cost LESS than the version's own model, never more — the "
            "allowlist (claude-sonnet-5/claude-haiku-4-5) is deliberately "
            "narrower than `agent_versions.model`'s, and this CHECK is the "
            "only thing stopping a request from naming `claude-opus-5` here "
            "and defeating that intent."
        ),
    ),
    _agents_studio_probe(
        probe_id="eval_runs.limite_usd_cap",
        guard_name="eval_runs_limite_usd_check",
        migrations=(*_AGENTS_KE_MIGRATIONS, "014_agent_studio_cost.sql"),
        requires_table="eval_runs",
        attack_sql=(
            f"    {_agents_version_sql('ativa', 1, 'v_version')}\n"
            f"    INSERT INTO {_AGENTS_SCHEMA}.eval_runs "
            "(org_id, agent_id, version_id, compiled_hash, status, limiar, started_by, limite_usd) "
            "VALUES (v_org, v_agent, v_version, 'sha256:noc-probe', 'pendente', 0.8, v_org, 50.01);"
        ),
        guard_fragment="eval_runs_limite_usd_check",
        what="a run limite_usd above the $50 cap",
        rationale=(
            "Contract §L: the per-run cost cap only protects the org's "
            "wallet if it is itself bounded — an unbounded `limite_usd` "
            "would let one run authorize an unlimited Anthropic bill, the "
            "exact failure mode this feature exists to prevent."
        ),
    ),
    _agents_studio_probe(
        probe_id="agent_personas.model_allowlist",
        guard_name="agent_personas_model_check",
        migrations=("006_agents.sql", "015_haiku_model.sql"),
        attack_sql=(
            f"    INSERT INTO {_AGENTS_SCHEMA}.agent_personas "
            "(org_id, agent_id, versao, nome, papel, model, effort, created_by) "
            "VALUES (v_org, v_agent, 1, 'NOC probe', 'papel', 'claude-invalid-model', 'high', v_org);"
        ),
        guard_fragment="agent_personas_model_check",
        what="a Bia persona whose model is outside the allowlist",
        rationale=(
            "Contract §E.1: `agent_personas.model` is a closed vocabulary — "
            "widened by migration 015 to add `claude-haiku-4-5` alongside "
            "claude-opus-5/claude-sonnet-5 — and this CHECK is the only "
            "thing stopping a request from writing a value the runtime has "
            "no dispatch for."
        ),
    ),
    _agents_studio_probe(
        probe_id="agent_versions.model_allowlist",
        guard_name="agent_versions_model_check",
        migrations=("012_agent_studio_definitions.sql", "015_haiku_model.sql"),
        attack_sql=(
            f"    {_agents_version_sql('rascunho', 1, 'v_version')}\n"
            f"    UPDATE {_AGENTS_SCHEMA}.agent_versions SET model = 'claude-invalid-model' WHERE id = v_version;"
        ),
        guard_fragment="agent_versions_model_check",
        what="an agent_versions row whose model is outside the allowlist",
        rationale=(
            "Contract §A10/§B1: `agent_versions.model` is a closed "
            "vocabulary — widened by migration 015 to add "
            "`claude-haiku-4-5` alongside claude-opus-5/claude-sonnet-5 — "
            "and this CHECK is the only thing stopping a published version "
            "from carrying a model id the Claude Agent SDK runtime cannot "
            "launch."
        ),
    ),
    _agents_studio_probe(
        probe_id="agent_versions.provider_allowlist",
        guard_name="agent_versions_provider_check",
        migrations=("012_agent_studio_definitions.sql", "024_llm_provider_runtime.sql"),
        # A provider outside the allowlist ALSO fails agent_versions_model_check (the
        # model list is per provider), and Postgres reports that one first -- so the
        # probe drops model_check inside its always-rolled-back transaction to prove
        # provider_check on its own.
        attack_sql=(
            f"    {_agents_version_sql('rascunho', 1, 'v_version')}\n"
            f"    ALTER TABLE {_AGENTS_SCHEMA}.agent_versions DROP CONSTRAINT agent_versions_model_check;\n"
            f"    UPDATE {_AGENTS_SCHEMA}.agent_versions SET provider = 'noc-probe-vendor' WHERE id = v_version;"
        ),
        guard_fragment="agent_versions_provider_check",
        what="an agent_versions row whose provider is outside the allowlist",
        rationale=(
            "Lais A1 (migration 024): `provider` selects which key an `llm` turn "
            "resolves and which vendor it is billed to; this CHECK is the only "
            "thing stopping a version from naming a provider the runtime has no "
            "dispatch (or per-org key) for."
        ),
    ),
    _agents_studio_probe(
        probe_id="agent_versions.model_provider_pairing",
        guard_name="agent_versions_model_check",
        migrations=("012_agent_studio_definitions.sql", "024_llm_provider_runtime.sql"),
        attack_sql=(
            f"    {_agents_version_sql('rascunho', 1, 'v_version')}\n"
            f"    UPDATE {_AGENTS_SCHEMA}.agent_versions SET provider = 'openai' WHERE id = v_version;"
        ),
        guard_fragment="agent_versions_model_check",
        what="an openai version that still names an anthropic model",
        rationale=(
            "Lais A1 (migration 024): the model allowlist is PROVIDER-KEYED — a "
            "claude model under provider 'openai' (or the reverse) would be sent "
            "to the wrong vendor with the org's other vendor's key; the CHECK is "
            "what refuses the mismatched pair at the row."
        ),
    ),
    _agents_studio_probe(
        probe_id="agents.runtime_allowlist",
        guard_name="agents_runtime_check",
        migrations=("012_agent_studio_definitions.sql", "024_llm_provider_runtime.sql"),
        attack_sql=(
            f"    UPDATE {_AGENTS_SCHEMA}.agents SET runtime = 'noc-probe-runtime' WHERE id = v_agent;"
        ),
        guard_fragment="agents_runtime_check",
        what="an agents row whose runtime is outside claude_sdk/external/llm",
        rationale=(
            "Lais A1 (migration 024): `agents.runtime` selects which runtime runs "
            "the agent (`claude_sdk`, `external`, and now `llm`); this CHECK is "
            "the only thing stopping a typo from producing an agent no runtime "
            "dispatches."
        ),
    ),
    _agents_studio_probe(
        probe_id="conversations.channel_owner_identity",
        guard_name="conversations_channel_owner_check",
        migrations=("012_agent_studio_definitions.sql", "025_channel_conversations.sql"),
        requires_table="channel_inbound",
        attack_sql=(
            f"    INSERT INTO {_AGENTS_SCHEMA}.conversations (org_id, agent_id, owner_user_id) "
            "VALUES (v_org, v_agent, NULL);"
        ),
        guard_fragment="conversations_channel_owner_check",
        what="a user conversation (no channel) with no owner",
        rationale=(
            "Lais A2 (migration 025): `owner_user_id` became nullable ONLY for channel "
            "conversations; this CHECK is what keeps every user conversation owned — "
            "without it an ownerless row would be invisible to the owner-scoped routes "
            "and readable by no one, or (worse) matched by a null-owner lookup."
        ),
    ),
    # `conversations.channel_identity_unique` (uq_agents_conversations_channel_ref, migration 025) is retired:
    # migration 035 (Julia v2 M4) DROPS that per-agent index and replaces it with the per-thread identity
    # `uq_agents_threads_channel` (org, channel, channel_ref) WHERE tipo = 'thread_lead' (narrowed to active threads by 098 as `uq_agents_threads_channel_ativa`), probed below as
    # `conversations.one_thread_per_channel_ref`. Probing a guard a later migration removes on purpose fails
    # every DB that is past 035 (prod, 2026-10-21) while proving nothing.
    _agents_studio_probe(
        probe_id="channel_inbound.message_idempotency_unique",
        guard_name="uq_agents_channel_inbound_msg",
        migrations=("012_agent_studio_definitions.sql", "025_channel_conversations.sql"),
        requires_table="channel_inbound",
        attack_sql=(
            f"    INSERT INTO {_AGENTS_SCHEMA}.conversations (org_id, agent_id, channel, channel_ref) "
            "VALUES (v_org, v_agent, 'whatsapp', '{\"connection_id\": \"c\", \"chat_id\": \"x\"}'::jsonb) "
            "RETURNING id INTO v_version;\n"
            f"    INSERT INTO {_AGENTS_SCHEMA}.channel_inbound "
            "(org_id, connection_id, provider_message_id, conversation_id, texto_sha256) "
            "VALUES (v_org, v_org, 'wamid.noc-probe', v_version, repeat('a', 64));\n"
            f"    INSERT INTO {_AGENTS_SCHEMA}.channel_inbound "
            "(org_id, connection_id, provider_message_id, conversation_id, texto_sha256) "
            "VALUES (v_org, v_org, 'wamid.noc-probe', v_version, repeat('b', 64));"
        ),
        guard_fragment="uq_agents_channel_inbound_msg",
        what="the same (org, connection, provider_message_id) recorded twice",
        rationale=(
            "Lais A2 (migration 025, contract §10.1 M2): this UNIQUE is the idempotency "
            "key — without it a re-sent webhook batch would run a second model turn "
            "(and bill it) instead of replaying the stored reply."
        ),
    ),
    _agents_studio_probe(
        probe_id="agent_version_specs.tipo_is_a_typed_format",
        guard_name="agent_version_specs_tipo_check",
        attack_sql=(
            f"    {_agents_version_sql('rascunho', 1, 'v_version')}\n"
            f"    INSERT INTO {_AGENTS_SCHEMA}.agent_version_specs (org_id, version_id, chave, rotulo, tipo) "
            "VALUES (v_org, v_version, 'noc_probe', 'NOC probe', 'instrucao');"
        ),
        guard_fragment="agent_version_specs_tipo_check",
        what="an org-spec declaration with a tipo outside the typed formats",
        migrations=("012_agent_studio_definitions.sql", "031_julia_v2_conteudo.sql", "059_spec_tipos_tipados.sql"),
        requires_table="agent_version_specs",
        rationale=(
            "Julia-line E1 (migration 059): an org's spec value is validated by its declared tipo; a tipo the validator "
            "(app/studio/spec_formatos.py) does not know would be stored unchecked and compiled as free text."
        ),
    ),
)


# ---------------------------------------------------------------------------
# Registry — agents Julia v2 migrations 031–040 (A-CONT / A-QUAL / A-THREAD /
# A-EVAL / A-SKILLS / A-RT2). Every probe SELF-PROVISIONS its specimen (agent,
# version, standard, lead, thread, library skill) inside the rolled-back
# transaction -- no dependency on production holding any Julia row. A probe
# whose migration is not in agents' `schema_migrations` ledger yet is parked
# as `pending_migration` (never run, never a failure) until it is applied.
# Replaced the `_GUARD_PROBE_ALLOWLIST` entries that said "unapplied" (Julia
# v2 A-polish #12); proven on the real chain in
# `tests/test_agents_julia_v2_probes_on_replay.py`.
# ---------------------------------------------------------------------------

def _m(nn: str) -> str:
    return {
        "031": "031_julia_v2_conteudo.sql", "032": "032_julia_v2_qualificacao.sql",
        "037": "037_julia_v2_conformidade.sql", "044": "044_julia_v2_guardrails.sql",
        "033": "033_julia_v2_threads.sql", "034": "034_julia_v2_controles.sql",
        "035": "035_julia_v2_threads_constraints.sql", "038": "038_julia_v2_evals_roteiro.sql",
        "039": "039_julia_v2_skills_compartilhadas.sql", "040": "040_julia_v2_pin_catalogo.sql",
        "042": "042_julia_v2_lead_opt_out_eventos.sql", "043": "043_julia_v2_lead_reativacao.sql",
        "046": "046_julia_v2_proveniencia_canario.sql", "053": "053_renata_cutover.sql",
        "072": "072_eval_consolidacao.sql", "098": "098_thread_arquivada_reinicio_teste.sql",
    }[nn]


_JV2 = _AGENTS_SCHEMA
#: Self-provisioning snippets (variables declared by `_julia_v2_probe`).
_JV2_AGENT = _AGENTS_PROBE_AGENT_SQL
_JV2_AGENT2 = (
    f"INSERT INTO {_JV2}.agents (org_id, key, nome, runtime, definition_mode) "
    "VALUES (v_org, 'noc-probe-2', 'NOC probe 2', 'claude_sdk', 'studio') RETURNING id INTO v_agent2;"
)
_JV2_VERSION = _agents_version_sql("rascunho", 1, "v_version")
#: The platform org is BORROWED, never inserted: creating an organizations row fires every product's org triggers
#: (licenses, ERP site config, ...), side effects a probe must not depend on. Runs BEFORE the classified block, so a
#: missing platform org is `no_fixture` (a failure to see), never `ambiguous`.
_JV2_PLAT_ORG_FIXTURE = """
  SELECT id INTO v_plat FROM public.organizations WHERE is_platform LIMIT 1;
  IF v_plat IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: no organizations row has is_platform = true (core 068)';
  END IF;"""
_JV2_PADRAO = (
    f"INSERT INTO {_JV2}.qualificacao_padroes (chave, nome) VALUES ('noc-probe-' || v_sufixo, 'NOC probe') "
    "RETURNING id INTO v_padrao;\n"
    f"    INSERT INTO {_JV2}.qualificacao_versoes (padrao_id, versao) VALUES (v_padrao, 1) RETURNING id INTO v_pv;"
)
_JV2_PADRAO_PUBLICADO = _JV2_PADRAO + (
    f"\n    UPDATE {_JV2}.qualificacao_versoes SET status = 'publicada', publicada_em = now(), publicada_por = v_org "
    "WHERE id = v_pv;"
)
_JV2_LEAD = (
    f"INSERT INTO {_JV2}.lead_refs (org_id, produto, ref_externa) "
    "VALUES (v_org, 'social-wiring', 'noc-probe-' || v_sufixo) RETURNING id INTO v_lead;"
)


def _jv2_thread(into: str = "v_thread", chat: str = "'noc-probe-' || v_sufixo") -> str:
    return (
        f"INSERT INTO {_JV2}.conversations (org_id, agent_id, owner_user_id, tipo, channel, channel_ref, lead_ref_id) "
        f"VALUES (v_org, v_agent, v_org, 'thread_lead', 'whatsapp', jsonb_build_object('chat_id', {chat}), v_lead) "
        f"RETURNING id INTO {into};"
    )


_JV2_SKILL = (
    f"INSERT INTO {_JV2}.skills_biblioteca (chave, nome) VALUES ('noc-probe-' || v_sufixo, 'NOC probe') "
    "RETURNING id INTO v_skill;\n"
    f"    INSERT INTO {_JV2}.skill_versoes (skill_id, versao, descricao_modelo, corpo) "
    "VALUES (v_skill, 1, 'quando abrir', 'corpo') RETURNING id INTO v_sv;"
)
_JV2_SKILL_PUBLICADA = _JV2_SKILL + (
    f"\n    UPDATE {_JV2}.skill_versoes SET status = 'publicada', publicada_em = now(), publicada_por = v_org "
    "WHERE id = v_sv;"
)


def _julia_v2_probe(
    *, probe_id: str, guard_name: str, migrations: tuple[str, ...], setup: str, attack: str,
    fragments: tuple[str, ...], what: str, rationale: str, fixture: str = "",
) -> GuardProbe:
    """One write-refusal probe: setup + attack inside the classified sub-block (a setup failure is `ambiguous`,
    never a false `refused`); `refused` iff the error carries one of `fragments` (the guard's own name / code)."""
    what_lit = _sql_lit(what)
    cond = " OR ".join(f"SQLERRM LIKE '%{_sql_lit(f)}%'" for f in fragments)
    # every table the probe touches must exist: a missing one is `no_fixture` (named), never `ambiguous`
    tabelas = sorted(set(re.findall(rf"\b{_JV2}\.([a-z_]+)\b", setup + attack)))
    existe = "".join(
        f"\n  IF to_regclass('{_JV2}.{t}') IS NULL THEN\n"
        f"    RAISE EXCEPTION 'NOC_PROBE:no_fixture: {_JV2}.{t} does not exist (its migration is not applied)';\n"
        "  END IF;"
        for t in tabelas
    )
    sql = _do_block(f"""
DECLARE
  v_org uuid := gen_random_uuid();
  v_sufixo text := substr(replace(gen_random_uuid()::text, '-', ''), 1, 12);
  v_agent uuid; v_agent2 uuid; v_version uuid; v_plat uuid;
  v_padrao uuid; v_pv uuid; v_pv2 uuid; v_lead uuid; v_thread uuid; v_thread2 uuid;
  v_skill uuid; v_sv uuid; v_sv2 uuid; v_registro uuid; v_acesso uuid;
BEGIN{existe}{fixture}
  BEGIN
    {setup}
    {attack}
    RAISE EXCEPTION 'NOC_PROBE:permitted: {what_lit} succeeded — the guard under test did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF {cond} THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
""")
    return GuardProbe(
        id=probe_id, product="agents", schema=_JV2, guard_name=guard_name, kind="write_refusal",
        migrations=migrations, sql=sql, rationale=rationale,
    )


def _jv2_agent_insert(cols: str, vals: str) -> str:
    return (f"INSERT INTO {_JV2}.agents (org_id, key, nome, runtime, definition_mode, {cols}) "
            f"VALUES (v_org, 'noc-probe-' || v_sufixo, 'NOC probe', 'claude_sdk', 'studio', {vals});")


# Migration 070 (Agent Packages A11/A12): DB-source dev agents. Self-provisioning like every agents probe.
_AGENTS_DB_SOURCE_MIGRATIONS = ("070_agent_db_source.sql",)
_AGENTS_DB_SOURCE_PROBES: tuple[GuardProbe, ...] = (
    _agents_studio_probe(
        probe_id="agents.fonte_check",
        guard_name="agents_fonte_check",
        # An INSERT, never an UPDATE: 070's BEFORE UPDATE trigger guard_agent_fonte_immutable raises
        # 'fonte_immutable' before any CHECK is evaluated, so an UPDATE attack never reaches this guard
        # (predeploy read `ambiguous` and BLOCKED agents W2, 2026-11-10).
        attack_sql=(
            f"    INSERT INTO {_AGENTS_SCHEMA}.agents (org_id, key, nome, runtime, definition_mode, fonte) "
            "VALUES (v_org, 'noc-probe-fonte', 'NOC probe', 'claude_sdk', 'studio', 'svn');"
        ),
        guard_fragment="agents_fonte_check",
        what="an agent source other than git|db",
        rationale="A11: the mirror rules key on fonte; an unknown source would match neither the git build nor the DB export.",
        migrations=_AGENTS_DB_SOURCE_MIGRATIONS,
    ),
    _agents_studio_probe(
        probe_id="agents.fonte_immutable",
        guard_name="guard_agent_fonte_immutable",
        attack_sql=f"    UPDATE {_AGENTS_SCHEMA}.agents SET fonte = 'db' WHERE id = v_agent;",
        guard_fragment="fonte_immutable",
        what="flipping an existing agent's source (git -> db)",
        rationale="A11: flipping the source orphans one of the two authoring copies (the git package or the DB rows).",
        migrations=_AGENTS_DB_SOURCE_MIGRATIONS,
    ),
    _agents_studio_probe(
        probe_id="agents.kind_check_070",
        guard_name="agents_kind_check",
        attack_sql=(
            f"    INSERT INTO {_AGENTS_SCHEMA}.agents (org_id, key, nome, runtime, definition_mode, kind) "
            "VALUES (v_org, 'noc-probe-kind', 'NOC probe', 'claude_sdk', 'studio', 'dev-editor');"
        ),
        guard_fragment="agents_kind_check",
        what="an agent kind outside runtime|dev-advisor|dev-executor",
        rationale="A9/A12: the token and tool rules (A10 read-only advisors) key on kind; an unknown kind escapes both.",
        migrations=_AGENTS_DB_SOURCE_MIGRATIONS,
    ),
    _agents_studio_probe(
        probe_id="agents.superficie_claude_object",
        guard_name="agents_superficie_claude_check",
        attack_sql=f"    UPDATE {_AGENTS_SCHEMA}.agents SET superficie_claude = '[1]'::jsonb WHERE id = v_agent;",
        guard_fragment="agents_superficie_claude_check",
        what="a Claude Code surface that is not a JSON object",
        rationale="§M1: the mirror renderer reads tools/model/owns_kb keys; a non-object would crash the render at publish.",
        migrations=_AGENTS_DB_SOURCE_MIGRATIONS,
    ),
)

# S3a (migration 049): AI draft generation + data-driven platform definitions. Proven on the real chain in
# test_agents_geracao_probes_on_replay.py.
_AGENTS_GERACAO_PROBES: tuple[GuardProbe, ...] = (
    _agents_studio_probe(
        probe_id="geracoes.limite_usd_cap",
        guard_name="geracoes_limite_check",
        migrations=("049_agent_geracao.sql",),
        requires_table="geracoes",
        attack_sql=(
            f"    INSERT INTO {_AGENTS_SCHEMA}.geracoes (org_id, agent_id, status, briefing, areas_solicitadas, modelo, "
            "provider, limite_usd, criado_por) "
            "VALUES (v_org, v_agent, 'pendente', '{}'::jsonb, ARRAY['secoes']::text[], 'claude-opus-5', 'anthropic', 5.01, v_org);"
        ),
        guard_fragment="geracoes_limite_check",
        what="a generation run with a spend cap above US$ 5.00",
        rationale=(
            "The owner's cap on one AI draft generation (US$ 5.00) is enforced by the database as well as by the "
            "pipeline: no caller that reaches the table can book a run that may spend more."
        ),
    ),
    _agents_studio_probe(
        probe_id="geracoes.one_active_per_agent",
        guard_name="geracoes_one_active_idx",
        migrations=("049_agent_geracao.sql",),
        requires_table="geracoes",
        attack_sql=(
            f"    INSERT INTO {_AGENTS_SCHEMA}.geracoes (org_id, agent_id, status, briefing, areas_solicitadas, modelo, "
            "provider, limite_usd, criado_por) "
            "VALUES (v_org, v_agent, 'pendente', '{}'::jsonb, ARRAY['secoes']::text[], 'claude-opus-5', 'anthropic', 1, v_org);\n"
            f"    INSERT INTO {_AGENTS_SCHEMA}.geracoes (org_id, agent_id, status, briefing, areas_solicitadas, modelo, "
            "provider, limite_usd, criado_por) "
            "VALUES (v_org, v_agent, 'executando', '{}'::jsonb, ARRAY['textos']::text[], 'claude-opus-5', 'anthropic', 1, v_org);"
        ),
        guard_fragment="geracoes_one_active_idx",
        what="a second pendente|executando generation run for the same agent",
        rationale=(
            "At most one AI generation in flight per agent: two would write the same draft rows concurrently and "
            "double the spend."
        ),
    ),
    _agents_studio_probe(
        probe_id="agents.definicao_attributes_only_on_platform_definitions",
        guard_name="agents_definicao_atributos_check",
        migrations=("049_agent_geracao.sql",),
        requires_table="geracoes",
        attack_sql=(
            f"    UPDATE {_AGENTS_SCHEMA}.agents SET padrao_qualificacao = 'noc-probe' WHERE id = v_agent;"
        ),
        guard_fragment="agents_definicao_atributos_check",
        what="a qualification standard on an org-scope agent",
        rationale=(
            "What a platform definition carries as data (qualification scope/standard, first-draft settings, role) "
            "exists only on definition_scope='plataforma' rows: an org agent or an instance carrying them would be "
            "read by a mechanism that must find them on the definition."
        ),
    ),
    # 058: the exemplar flag is a platform-definition attribute too.
    _agents_studio_probe(
        probe_id="agents.exemplar_only_on_platform_definitions",
        guard_name="agents_definicao_atributos_check",
        migrations=("049_agent_geracao.sql", "058_agent_exemplar_referencia.sql"),
        requires_table="geracoes",
        attack_sql=(
            f"    UPDATE {_AGENTS_SCHEMA}.agents SET exemplar = true WHERE id = v_agent;"
        ),
        guard_fragment="agents_definicao_atributos_check",
        what="the exemplar flag on an org-scope agent",
        rationale=(
            "Only a platform definition can be an exemplar the AI generator imitates (and only a platform admin flips "
            "it): an org agent or an instance carrying the flag would feed its text to the generator."
        ),
    ),
    _agents_studio_probe(
        probe_id="geracoes.referencia_is_a_definition_key",
        guard_name="geracoes_referencia_check",
        migrations=("049_agent_geracao.sql", "058_agent_exemplar_referencia.sql"),
        requires_table="geracoes",
        attack_sql=(
            f"    INSERT INTO {_AGENTS_SCHEMA}.geracoes (org_id, agent_id, status, briefing, areas_solicitadas, modelo, "
            "provider, limite_usd, criado_por, referencia) "
            "VALUES (v_org, v_agent, 'pendente', '{}'::jsonb, ARRAY['secoes']::text[], 'claude-opus-5', 'anthropic', 1, v_org, "
            "'Nome Inválido; DROP');"
        ),
        guard_fragment="geracoes_referencia_check",
        what="a generation run whose reference is not a definition key",
        rationale=(
            "The reference of a generation run (the exemplar it imitates) is a platform-definition key; the database "
            "refuses any other shape so a free-text value can never reach the exemplar lookup."
        ),
    ),
    _agents_studio_probe(
        probe_id="geracao_areas.area_is_a_known_area",
        guard_name="geracao_areas_area_check",
        migrations=("049_agent_geracao.sql", "058_agent_exemplar_referencia.sql"),
        requires_table="geracoes",
        attack_sql=(
            f"    INSERT INTO {_AGENTS_SCHEMA}.geracoes (org_id, agent_id, status, briefing, areas_solicitadas, modelo, "
            "provider, limite_usd, criado_por) "
            "VALUES (v_org, v_agent, 'pendente', '{}'::jsonb, ARRAY['secoes']::text[], 'claude-opus-5', 'anthropic', 1, v_org) "
            "RETURNING id INTO v_run;\n"
            f"    INSERT INTO {_AGENTS_SCHEMA}.geracao_areas (org_id, geracao_id, area, status) "
            "VALUES (v_org, v_run, 'area_inexistente', 'pendente');"
        ),
        guard_fragment="geracao_areas_area_check",
        what="a generation area outside the generator's closed list",
        rationale=(
            "A generation area is one of the generator's closed list (the content areas and the behaviour eval cases): "
            "the database refuses any other name, so a run can never book an area no writer knows."
        ),
    ),
)


_ISOLATION_MIGS = (_m("031"), "049_agent_geracao.sql", "050_definition_org_grants.sql")
_PLAT_DEF_COLS = "org_id, key, nome, runtime, definition_mode, definition_scope, conteudo_modo"
_PLAT_DEF_VALS = "v_plat, 'noc-probe-' || v_sufixo, 'NOC probe', 'llm', 'studio', 'plataforma', 'linhas'"

# 050: org/app configuration reaches an org only through an explicit grant (KB § PATTERNS/compliance/org-config-isolation.md).
_AGENTS_ISOLATION_PROBES: tuple[GuardProbe, ...] = (
    _julia_v2_probe(
        probe_id="agents.product_owned_definition_never_instanciavel",
        guard_name="agents_product_owned_not_instanciavel", migrations=_ISOLATION_MIGS, setup="",
        fixture=_JV2_PLAT_ORG_FIXTURE,
        attack=(f"INSERT INTO {_JV2}.agents ({_PLAT_DEF_COLS}, owner_product, instanciavel) "
                f"VALUES ({_PLAT_DEF_VALS}, 'noc-probe', true);"),
        fragments=("agents_product_owned_not_instanciavel",),
        what="a product-owned platform definition opened to every org (instanciavel=true)",
        rationale="A definition owned by one product/app is never instantiated in every org: another org's or app's "
                  "configuration reaches an org only through an explicit definition_org_grants row.",
    ),
    _julia_v2_probe(
        probe_id="agents.instance_requires_grant", guard_name="guard_agent_definition_scope",
        migrations=_ISOLATION_MIGS,
        setup=(f"INSERT INTO {_JV2}.agents ({_PLAT_DEF_COLS}, instanciavel) VALUES ({_PLAT_DEF_VALS}, false) "
               "RETURNING id INTO v_agent2;"),
        fixture=_JV2_PLAT_ORG_FIXTURE,
        attack=(f"INSERT INTO {_JV2}.agents (org_id, key, nome, runtime, definition_mode, definition_scope, "
                "definition_agent_id, conteudo_modo) VALUES "
                "(v_org, 'noc-probe-' || v_sufixo, 'NOC probe', 'llm', 'studio', 'instancia', v_agent2, 'linhas');"),
        fragments=("definition_not_granted",),
        what="an instance of a closed definition for an org that was never granted it",
        rationale="A closed (non-instanciavel) definition is held only by granted orgs: an ungranted instance is the "
                  "cross-org configuration leak (julia/social-wiring reaching every org), refused by the database.",
    ),
)


# 073: agent layers (BASE -> SDR -> agent). Self-provisioning, side-effect-free like every agents probe.
_CAMADAS_MIGS = (_m("031"), "073_agent_camadas.sql")
_AGENTS_CAMADAS_PROBES: tuple[GuardProbe, ...] = (
    _julia_v2_probe(
        probe_id="agents.template_is_a_platform_definition", guard_name="agents_camada_check",
        migrations=_CAMADAS_MIGS, setup="", attack=_jv2_agent_insert("modelo", "true"),
        fragments=("agents_camada_check",), what="an org-scoped agent flagged as a template (modelo)",
        rationale="A template is platform IP inherited by platform definitions: a tenant-org template would make "
                  "a tenant's prompt the base of other agents.",
    ),
    _julia_v2_probe(
        probe_id="agents.parent_must_be_a_template", guard_name="guard_agent_camada",
        migrations=_CAMADAS_MIGS, setup=_JV2_AGENT, attack=_jv2_agent_insert("pai_agent_id", "v_agent"),
        fragments=("pai_invalido",), what="an agent inheriting from an agent that is not a template",
        rationale="Only a template (modelo) is inherited: inheriting from a live agent would push its every edit "
                  "into another agent's draft and make the chain unauditable.",
    ),
    _julia_v2_probe(
        probe_id="agent_versions.parent_pin_only_at_publish", guard_name="guard_version_pai_pin",
        migrations=_CAMADAS_MIGS, setup="\n    ".join((_JV2_AGENT, _JV2_VERSION)),
        attack=f"UPDATE {_JV2}.agent_versions SET pai_versao_id = v_version WHERE id = v_version;",
        fragments=("pai_invalido",), what="writing a version's parent pin outside the publish transition",
        rationale="The pin is the published parent a child was proven against at publish; any other write could "
                  "point a live child at content it was never evaluated on.",
    ),
)


# 074: the hand-off fallback number (one platform runtime setting for every org, for now).
_FALLBACK_MIGS = ("010_credentials_and_runtime_settings.sql", "074_numero_fallback_atendimento.sql")
_UPSERT_AJUSTE = (f"INSERT INTO {_JV2}.runtime_settings (key, value) VALUES ({{k}}, {{v}}) "
                  "ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value;")
_AGENTS_FALLBACK_PROBES: tuple[GuardProbe, ...] = (
    _julia_v2_probe(
        probe_id="runtime_settings.key_is_a_closed_set", guard_name="runtime_settings_key_check",
        migrations=_FALLBACK_MIGS, setup="",
        attack=_UPSERT_AJUSTE.format(k="'chave_inventada_' || v_sufixo", v="'1'::jsonb"),
        fragments=("runtime_settings_key_check",), what="a runtime setting under a key the app does not know",
        rationale="Every runtime setting is read by a typed accessor that validates it; an unknown key is a value "
                  "nothing validates and nobody can see on the admin page.",
    ),
    _julia_v2_probe(
        probe_id="runtime_settings.fallback_number_is_e164", guard_name="runtime_settings_numero_fallback_e164",
        migrations=_FALLBACK_MIGS, setup="",
        attack=_UPSERT_AJUSTE.format(k="'numero_fallback_atendimento'", v="'\"11 9999\"'::jsonb"),
        fragments=("runtime_settings_numero_fallback_e164",), what="a hand-off fallback number that is not E.164",
        rationale="Hand-off notices go to this number for every org: a malformed value would silently notify "
                  "nobody when an agent passes a customer to a person.",
    ),
)


# 081: the offer catalogue (a key on the standard's parameters, a tag on each lead event).
_CATALOGO_MIGS = (_m("031"), _m("032"), "081_catalogo_opcoes.sql")
_AGENTS_CATALOGO_PROBES: tuple[GuardProbe, ...] = (
    _julia_v2_probe(
        probe_id="qualificacao_parametros.catalogo_shape", guard_name="qualificacao_parametros_catalogo_check",
        migrations=_CATALOGO_MIGS, setup=_JV2_PADRAO,
        attack=(f"INSERT INTO {_JV2}.qualificacao_parametros (versao_id, minimo_para_ofertar, catalogo) "
                "VALUES (v_pv, '{\"todos\": []}'::jsonb, '  ');"),
        fragments=("qualificacao_parametros_catalogo_check",), what="a standard naming a blank catalogue key",
        rationale="The key picks the adapter that serves the agent's offers; a blank one is not 'none' (NULL is), "
                  "it is a typo the factory would refuse at the lead's first offer.",
    ),
    _julia_v2_probe(
        probe_id="lead_imovel_eventos.catalogo_shape", guard_name="lead_imovel_eventos_catalogo_check",
        migrations=_CATALOGO_MIGS, setup="\n    ".join((_JV2_AGENT, _JV2_LEAD)),
        attack=(f"INSERT INTO {_JV2}.lead_imovel_eventos (org_id, lead_ref_id, agent_id, codigo_imovel, evento, origem, catalogo) "
                "VALUES (v_org, v_lead, v_agent, 'noc-probe', 'oferecido', 'similar', '');"),
        fragments=("lead_imovel_eventos_catalogo_check",), what="an offer event tagged with an empty catalogue",
        rationale="The tag scopes the duplicate-offer rule: an empty one would make the same option offered twice "
                  "look like two different options.",
    ),
)


# 076: the eval-loop gate (G1-G7). Self-provisioning like every agents probe: a probe agent, then the loop rows.
_LOOPS_MIGS = (_m("031"), "076_eval_loops.sql")


def _loop_insert(status: str, motivo: str, stopped: str) -> str:
    return (f"INSERT INTO {_JV2}.eval_loops (org_id, agent_id, agente_chave, suite, rodadas_planejadas, piso, "
            "orcamento_usd, status, motivo_parada, stopped_at, started_by) "
            f"VALUES (v_org, v_agent, 'noc-probe', 'comportamento', 5, 0.8, 20, '{status}', {motivo}, {stopped}, v_org);")


# 079: an emergency stays open and closes by inactivity (window column + the emergency alert tipo).
_EMERGENCIA_MIGS = (_m("033"), _m("035"), "057_julia_v3_alertas_documentos.sql", "079_emergencia_inatividade.sql")
_JV2_PARTICIPANTE = (
    f"INSERT INTO {_JV2}.thread_participantes (thread_id, agent_id, org_id, estado) "
    "VALUES (v_thread, v_agent, v_org, 'ativo');"
)
_AGENTS_EMERGENCIA_PROBES: tuple[GuardProbe, ...] = (
    _julia_v2_probe(
        probe_id="thread_alertas.tipo_is_a_closed_set", guard_name="thread_alertas_tipo_check",
        migrations=_EMERGENCIA_MIGS, setup="\n    ".join((_JV2_AGENT, _JV2_LEAD, _jv2_thread())),
        attack=(f"INSERT INTO {_JV2}.thread_alertas (org_id, thread_id, agent_id, tipo, descricao) "
                "VALUES (v_org, v_thread, v_agent, 'tipo_inventado', 'x');"),
        fragments=("thread_alertas_tipo_check",), what="an alert of a tipo the app does not know",
        rationale="SW turns each alert tipo into a notice to the owner; an unknown tipo would be stored and "
                  "never routed.",
    ),
    _julia_v2_probe(
        probe_id="thread_participantes.inactivity_window_is_positive_and_bounded",
        guard_name="ck_thread_participantes_fecha_inativo_min",
        migrations=_EMERGENCIA_MIGS,
        setup="\n    ".join((_JV2_AGENT, _JV2_LEAD, _jv2_thread(), _JV2_PARTICIPANTE)),
        attack=f"UPDATE {_JV2}.thread_participantes SET fecha_inativo_min = 0 WHERE thread_id = v_thread;",
        fragments=("ck_thread_participantes_fecha_inativo_min",), what="an inactivity window of zero minutes",
        rationale="A zero window would close the participant on the next minute tick regardless of activity.",
    ),
)


_AGENTS_EVAL_LOOP_PROBES: tuple[GuardProbe, ...] = (
    _julia_v2_probe(
        probe_id="eval_loops.stopped_loop_says_why_and_when", guard_name="eval_loops_parada_consistente",
        migrations=_LOOPS_MIGS, setup=_JV2_AGENT, attack=_loop_insert("parado", "NULL", "NULL"),
        fragments=("eval_loops_parada_consistente",), what="a stopped eval loop with no stop reason or time",
        rationale="G4's mid-flight notice and the owner's review read motivo_parada: a loop stopped without a reason "
                  "is a stop nobody can explain.",
    ),
    _julia_v2_probe(
        probe_id="eval_loops.one_active_loop_per_suite", guard_name="uq_agents_eval_loops_ativo_por_suite",
        migrations=_LOOPS_MIGS, setup="\n    ".join((_JV2_AGENT, _loop_insert("ativo", "NULL", "NULL"))),
        # A DIFFERENT user opens the second loop: on the real chain 087's one-per-user trigger would otherwise refuse
        # first (same started_by), and the probe would prove 087 instead of this per-suite index.
        attack=_loop_insert("ativo", "NULL", "NULL").replace("v_org);", "gen_random_uuid());"),
        fragments=("uq_agents_eval_loops_ativo_por_suite",), what="a second ACTIVE loop on the same agent and suite",
        rationale="Two loops racing one suite would each read the other's rounds as score noise, so G4 would stop "
                  "(or not) on someone else's run.",
    ),
)

# 086: the loop config (target / budget cap / max rounds) in runtime_settings, and its append-only change events.
# Own group (like 076's): `migrations[-1]` is 086 for both, so the replay test runs them on the 086 chain.
_AGENTS_EVAL_LOOP_CONFIG_PROBES: tuple[GuardProbe, ...] = (
    _julia_v2_probe(
        probe_id="eval_loop_config.value_bounds", guard_name="runtime_settings_eval_loop_valores",
        migrations=("010_credentials_and_runtime_settings.sql", "086_eval_loop_config.sql"), setup="",
        attack=f"INSERT INTO {_JV2}.runtime_settings (key, value) VALUES ('eval_loop_alvo', '2'::jsonb);",
        fragments=("runtime_settings_eval_loop_valores",), what="a loop target above 1.0 (above one hundred percent)",
        rationale="The loop gate stops at score >= alvo: a target above 1 can never be reached, so the loop would only "
                  "ever stop on the budget or the rounds (and the cap/rounds bounds guard the same way).",
    ),
    _julia_v2_probe(
        probe_id="eval_loop_config_eventos.append_only", guard_name="guard_eval_loop_config_eventos_append_only",
        migrations=("086_eval_loop_config.sql",),
        setup=(f"INSERT INTO {_JV2}.eval_loop_config_eventos (evento, antes, depois) "
               "VALUES ('loop_config_alterada', '{}'::jsonb, '{}'::jsonb);"),
        attack=f"UPDATE {_JV2}.eval_loop_config_eventos SET evento = 'loop_config_alterada' WHERE antes = '{{}}'::jsonb;",
        fragments=("eval_loop_config_eventos is append-only",), what="an UPDATE of a loop-config change event",
        rationale="The events are the record of who changed the loop target/cap/rounds and when: an editable row is a "
                  "history anyone could rewrite.",
    ),
)

# 087: one eval run / loop per user at a time -- the DB trigger is the race-safe backstop (per-user advisory lock).
# Own group (like 086's): `migrations[-1]` is 087 for all three, so the replay test runs them on the 087 chain.
_AGENTS_EVAL_UM_POR_USUARIO_PROBES: tuple[GuardProbe, ...] = (
    _julia_v2_probe(
        probe_id="eval_um_por_usuario.run_in_flight_blocks_a_new_loop", guard_name="guard_eval_um_por_usuario",
        migrations=(*_LOOPS_MIGS, "087_eval_um_por_usuario.sql"),
        setup="\n    ".join((
            _JV2_AGENT, _JV2_VERSION,
            f"INSERT INTO {_JV2}.eval_runs (org_id, agent_id, version_id, compiled_hash, status, limiar, started_by) "
            "VALUES (v_org, v_agent, v_version, 'sha256:noc-probe', 'pendente', 0.8, v_org);")),
        attack=_loop_insert("ativo", "NULL", "NULL"),
        fragments=("execucao_em_andamento",), what="opening an eval loop while the same user has a run in flight",
        rationale="One run or loop per user at a time (owner 2026-11-12): the trigger reads BOTH run tables under a per-user "
                  "advisory lock, so two simultaneous starts cannot both book.",
    ),
    _julia_v2_probe(
        probe_id="eval_um_por_usuario.active_loop_blocks_a_second_loop", guard_name="guard_eval_um_por_usuario",
        migrations=(*_LOOPS_MIGS, "087_eval_um_por_usuario.sql"),
        setup="\n    ".join((_JV2_AGENT, _loop_insert("ativo", "NULL", "NULL"))),
        attack=_loop_insert("ativo", "NULL", "NULL").replace("'comportamento'", "'mecanismo'"),
        fragments=("loop_ativo_do_usuario",), what="a second ACTIVE loop (other suite) for the same user",
        rationale="One loop per user at a time: a user refining two suites at once is the double booking the rule exists to stop.",
    ),
    _julia_v2_probe(
        probe_id="eval_recusas_eventos.append_only", guard_name="guard_eval_recusas_eventos_append_only",
        migrations=("087_eval_um_por_usuario.sql",),
        setup=(f"INSERT INTO {_JV2}.eval_recusas_eventos (org_id, started_by, codigo) "
               "VALUES (v_org, v_org, 'execucao_em_andamento');"),
        attack=f"UPDATE {_JV2}.eval_recusas_eventos SET codigo = 'loop_ativo_do_usuario' WHERE started_by = v_org;",
        fragments=("eval_recusas_eventos is append-only",), what="an UPDATE of a refusal event",
        rationale="The refusals are the measurement of how often the one-per-user rule fires and for whom: an editable row "
                  "is a history anyone could rewrite.",
    ),
)


# 080: the follow-up cap. The event log is append-only (the count of consecutive follow-ups is derived from it), its outcome is
# a closed enum, and the limit parameter is bounded.
_RETOMADA_MIGS = (_m("033"), "080_retomada_limite.sql")
_RETOMADA_SETUP = "\n    ".join((_JV2_AGENT, _JV2_LEAD, _jv2_thread()))
_AGENTS_RETOMADA_PROBES: tuple[GuardProbe, ...] = (
    _julia_v2_probe(
        probe_id="thread_retomada_eventos.append_only", guard_name="thread_retomada_eventos_append_only",
        migrations=_RETOMADA_MIGS,
        setup="\n    ".join((_RETOMADA_SETUP, (
            f"INSERT INTO {_JV2}.thread_retomada_eventos (org_id, thread_id, agent_id, resultado) "
            "VALUES (v_org, v_thread, v_agent, 'enviada');"))),
        attack=f"UPDATE {_JV2}.thread_retomada_eventos SET resultado = 'ignorada' WHERE org_id = v_org;",
        fragments=("thread_retomada_eventos is append-only",), what="an UPDATE of a follow-up event",
        rationale="The follow-up cap counts `enviada` rows since the lead's last reply: an edited row would hand the lead "
                  "an extra follow-up (or take one away) with no trace.",
    ),
    _julia_v2_probe(
        probe_id="thread_retomada_eventos.resultado_vocab", guard_name="thread_retomada_eventos_resultado_check",
        migrations=_RETOMADA_MIGS, setup=_RETOMADA_SETUP,
        attack=(f"INSERT INTO {_JV2}.thread_retomada_eventos (org_id, thread_id, agent_id, resultado) "
                "VALUES (v_org, v_thread, v_agent, 'talvez');"),
        fragments=("thread_retomada_eventos_resultado_check",), what="a follow-up event with an unknown outcome",
        rationale="The cap reads only `enviada`; an off-vocabulary outcome would be counted as nothing, silently.",
    ),
    _julia_v2_probe(
        probe_id="qualificacao_parametros.max_retomadas_bounded", guard_name="qualificacao_parametros_max_retomadas_check",
        migrations=(_m("032"), "080_retomada_limite.sql"), setup=_JV2_PADRAO,
        attack=(f"INSERT INTO {_JV2}.qualificacao_parametros (versao_id, minimo_para_ofertar, max_retomadas_seguidas) "
                "VALUES (v_pv, '{\"todos\": []}'::jsonb, 11);"),
        fragments=("qualificacao_parametros_max_retomadas_check",), what="a follow-up cap above 10",
        rationale="The owner's rule is a small cap (default 2); an absurd value would turn the cap into no cap.",
    ),
)


_AGENTS_JULIA_V2_PROBES: tuple[GuardProbe, ...] = (
    # ── 031 · platform definition / instance / content mode ──
    _julia_v2_probe(
        probe_id="agents.definition_scope_vocab", guard_name="agents_definition_scope_check",
        migrations=(_m("031"),), setup="", attack=_jv2_agent_insert("definition_scope", "'noc_probe'"),
        fragments=("agents_definition_scope_check",), what="an agent with an unknown definition_scope",
        rationale="definition_scope is org | plataforma | instancia: an unknown scope would bypass the "
                  "platform-definition and instance rules every Julia resolution relies on (CONTRACT 2.6).",
    ),
    _julia_v2_probe(
        probe_id="agents.conteudo_modo_vocab", guard_name="agents_conteudo_modo_check",
        migrations=(_m("031"),), setup="", attack=_jv2_agent_insert("conteudo_modo", "'noc_probe'"),
        fragments=("agents_conteudo_modo_check",), what="an agent with an unknown conteudo_modo",
        rationale="conteudo_modo selects the compiler (legado strings vs DB rows): an unknown value would compile "
                  "under neither contract.",
    ),
    _julia_v2_probe(
        probe_id="agents.only_an_instance_names_a_definition", guard_name="agents_definition_agent_scope",
        migrations=(_m("031"),), setup=_JV2_AGENT, attack=_jv2_agent_insert("definition_agent_id", "v_agent"),
        fragments=("agents_definition_agent_scope",), what="an org-scoped agent pointing at a definition",
        rationale="Only an instancia row names its definition; any other row doing so would make resolution "
                  "follow a hop that should not exist.",
    ),
    _julia_v2_probe(
        probe_id="agents.platform_definition_is_never_legacy", guard_name="agents_scope_conteudo",
        migrations=(_m("031"),), setup="", fixture=_JV2_PLAT_ORG_FIXTURE,
        attack=(f"INSERT INTO {_JV2}.agents (org_id, key, nome, runtime, definition_mode, definition_scope, conteudo_modo) "
                "VALUES (v_plat, 'noc-probe-' || v_sufixo, 'NOC probe', 'llm', 'studio', 'plataforma', 'legado');"),
        fragments=("agents_scope_conteudo",), what="a platform definition in legacy content mode",
        rationale="A platform-defined agent's every model-visible string is a DB row; legacy mode would bring the "
                  "code-held prompt strings back for it (owner rule: content only in the DB).",
    ),
    # agents_one_plataforma_per_key stays in compliance._GUARD_PROBE_ALLOWLIST (it only bites for a SECOND
    # platform org, which a side-effect-free probe cannot fabricate -- the rationale is there).
    _julia_v2_probe(
        probe_id="agents.platform_definition_lives_in_the_platform_org", guard_name="guard_agent_definition_scope",
        migrations=(_m("031"),), setup="",
        attack=(f"INSERT INTO {_JV2}.agents (org_id, key, nome, runtime, definition_mode, definition_scope, conteudo_modo) "
                "VALUES (v_org, 'noc-probe-' || v_sufixo, 'NOC probe', 'llm', 'studio', 'plataforma', 'linhas');"),
        fragments=("definition_not_platform",), what="a platform definition owned by a non-platform org",
        rationale="IP (CONTRACT 0.4): the platform's prompts live only in the platform org; a definition in a "
                  "tenant org would be readable/editable as that tenant's own content.",
    ),
    _julia_v2_probe(
        probe_id="agent_audit_log.acao_vocab", guard_name="agent_audit_log_acao_check",
        migrations=(_m("031"), _m("034")), setup=_JV2_AGENT,
        attack=f"INSERT INTO {_JV2}.agent_audit_log (org_id, agent_id, acao) VALUES (v_org, v_agent, 'noc_probe_inventada');",
        fragments=("agent_audit_log_acao_check",), what="an audit row with an unknown acao",
        rationale="The audit log is the accountability record of definition reads/MCP writes/control changes: "
                  "free-text actions would make it unqueryable by what happened.",
    ),
    _julia_v2_probe(
        probe_id="agents.definition_mode_vocab", guard_name="agents_definition_mode_check",
        migrations=(_m("053"),), setup="",
        attack=(f"INSERT INTO {_JV2}.agents (org_id, key, nome, runtime, definition_mode) "
                "VALUES (v_org, 'noc-probe-' || v_sufixo, 'NOC probe', 'claude_sdk', 'noc_probe_inventado');"),
        fragments=("agents_definition_mode_check",), what="an agent with an unknown definition_mode",
        rationale="definition_mode decides which runtime path serves an agent (legacy code spec / Studio rows / "
                  "arquivado = served by nothing, Renata cutover 053): an unknown value would be silently served "
                  "by whichever branch a reader's default picks.",
    ),
    # ── 032 · the qualification standard + per-lead records ──
    _julia_v2_probe(
        probe_id="lead_qualificacao_registros.lead_words_required", guard_name="lead_qualificacao_registros_trecho_lead_check",
        migrations=(_m("032"),), setup="\n    ".join((_JV2_AGENT, _JV2_PADRAO, _JV2_LEAD)),
        attack=(f"INSERT INTO {_JV2}.lead_qualificacao_registros "
                "(org_id, lead_ref_id, agent_id, versao_id, criterio_chave, valor, fonte) "
                "VALUES (v_org, v_lead, v_agent, v_pv, 'operacao', '\"compra\"'::jsonb, 'lead_informou');"),
        fragments=("lead_qualificacao_registros_trecho_lead_check",), what="a lead_informou record with no trecho",
        rationale="The model may only record what the lead said, in the lead's own words (CONTRACT 3.5 E2).",
    ),
    _julia_v2_probe(
        probe_id="qualificacao_versoes.published_needs_who_and_when", guard_name="qualificacao_versoes_publicada_completa",
        migrations=(_m("032"),),
        setup=(f"INSERT INTO {_JV2}.qualificacao_padroes (chave, nome) VALUES ('noc-probe-' || v_sufixo, 'NOC probe') "
               "RETURNING id INTO v_padrao;"),
        attack=f"INSERT INTO {_JV2}.qualificacao_versoes (padrao_id, versao, status) VALUES (v_padrao, 1, 'publicada');",
        fragments=("qualificacao_versoes_publicada_completa",), what="a published standard version with no publisher",
        rationale="A published standard is what every lead is scored by: who published it and when is mandatory.",
    ),
    _julia_v2_probe(
        probe_id="agent_versions.qualificacao_pin_never_a_draft", guard_name="guard_agent_version_qualificacao_pin",
        migrations=(_m("032"), _m("040")), setup="\n    ".join((_JV2_AGENT, _JV2_VERSION, _JV2_PADRAO)),
        attack=f"UPDATE {_JV2}.agent_versions SET qualificacao_versao_id = v_pv WHERE id = v_version;",
        fragments=("invalid_payload",), what="an agent version pinned to a DRAFT standard version",
        rationale="A pinned standard must be immutable (published or archived, 040): a draft pin would let the "
                  "rubric change under a version that was judged with another one.",
    ),
    _julia_v2_probe(
        probe_id="lead_qualificacao_registros.append_only", guard_name="guard_lead_qualificacao_append_only",
        migrations=(_m("032"),), setup="\n    ".join((
            _JV2_AGENT, _JV2_PADRAO, _JV2_LEAD,
            f"INSERT INTO {_JV2}.lead_qualificacao_registros (org_id, lead_ref_id, agent_id, versao_id, criterio_chave, "
            "valor, fonte) VALUES (v_org, v_lead, v_agent, v_pv, 'operacao', '\"compra\"'::jsonb, 'migracao') "
            "RETURNING id INTO v_registro;")),
        attack=f"UPDATE {_JV2}.lead_qualificacao_registros SET valor = '\"aluguel\"'::jsonb WHERE id = v_registro;",
        fragments=("append_only",), what="UPDATE of a recorded qualification answer",
        rationale="Records are history: nobody (model, API, admin) edits what a lead said; only the two erasure "
                  "functions delete (LGPD).",
    ),
    _julia_v2_probe(
        probe_id="qualificacao_criterios.published_parent_is_immutable", guard_name="guard_qualificacao_filho_immutable",
        migrations=(_m("032"),), setup=_JV2_PADRAO_PUBLICADO,
        attack=(f"INSERT INTO {_JV2}.qualificacao_criterios (versao_id, chave, grupo, rotulo, tipo) "
                "VALUES (v_pv, 'noc_probe', 'contato', 'NOC', 'texto');"),
        fragments=("version_immutable",), what="INSERT of a criterion into a published standard version",
        rationale="A published standard's criteria/stages/parameters are frozen with it; otherwise scores already "
                  "computed would no longer be reproducible.",
    ),
    _julia_v2_probe(
        probe_id="qualificacao_versoes.published_is_immutable", guard_name="guard_qualificacao_versao_immutable",
        migrations=(_m("032"),), setup=_JV2_PADRAO_PUBLICADO,
        attack=f"UPDATE {_JV2}.qualificacao_versoes SET notas = 'changed' WHERE id = v_pv;",
        fragments=("version_immutable",), what="UPDATE of a published standard version",
        rationale="Only publicada -> arquivada moves a published standard version; its content is frozen.",
    ),
    _julia_v2_probe(
        probe_id="qualificacao_versoes.one_draft_per_standard", guard_name="uq_qualificacao_versoes_um_rascunho",
        migrations=(_m("032"),), setup=_JV2_PADRAO,
        attack=f"INSERT INTO {_JV2}.qualificacao_versoes (padrao_id, versao) VALUES (v_padrao, 2);",
        fragments=("uq_qualificacao_versoes_um_rascunho",), what="a second draft of the same standard",
        rationale="One draft per standard: two would split edits and let a publish ship the wrong one.",
    ),
    _julia_v2_probe(
        probe_id="lead_identificacao_acessos.append_only", guard_name="guard_lead_identificacao_acessos_append_only",
        migrations=(_m("032"),), setup="\n    ".join((_JV2_LEAD, (
            f"INSERT INTO {_JV2}.lead_identificacao_acessos (org_id, lead_ref_id, ator_user_id) "
            "VALUES (v_org, v_lead, v_org) RETURNING id INTO v_acesso;"))),
        attack=f"DELETE FROM {_JV2}.lead_identificacao_acessos WHERE id = v_acesso;",
        fragments=("append_only",), what="DELETE of an identity-access audit row",
        rationale="Who decrypted a lead's CPF/RG, and when, is accountability (owner 0.4, LGPD): it is never "
                  "erased, not even by the lead-erasure path.",
    ),
    # ── 033 / 035 · the shared lead thread ──
    _julia_v2_probe(
        probe_id="thread_handoffs.exactly_one_destination", guard_name="thread_handoffs_para_check",
        migrations=(_m("033"),), setup="\n    ".join((_JV2_AGENT, _JV2_LEAD, _jv2_thread())),
        attack=(f"INSERT INTO {_JV2}.thread_handoffs (org_id, thread_id, lead_ref_id, de_agent_id, para_tipo, "
                "motivo_codigo, resumo) VALUES (v_org, v_thread, v_lead, v_agent, 'humano', 'noc_probe', 'x');"),
        fragments=("thread_handoffs_para_check",), what="a hand-off to a human with no user",
        rationale="A hand-off names exactly one destination (agent, user or role); a destination-less hand-off "
                  "loses the lead between agents (CONTRACT 0.4: the org owner is the default).",
    ),
    _julia_v2_probe(
        probe_id="conversations.tipo_vocab", guard_name="conversations_tipo_check",
        migrations=(_m("033"),), setup=_JV2_AGENT,
        attack=(f"INSERT INTO {_JV2}.conversations (org_id, agent_id, owner_user_id, tipo) "
                "VALUES (v_org, v_agent, v_org, 'noc_probe');"),
        fragments=("conversations_tipo_check",), what="a conversation with an unknown tipo",
        rationale="tipo separates studio chats from lead threads; an unknown one would escape both code paths.",
    ),
    _julia_v2_probe(
        probe_id="conversations.thread_is_a_channel_row", guard_name="conversations_thread_channel_check",
        migrations=(_m("033"),), setup=_JV2_AGENT,
        attack=(f"INSERT INTO {_JV2}.conversations (org_id, agent_id, owner_user_id, tipo) "
                "VALUES (v_org, v_agent, v_org, 'thread_lead');"),
        # 035 replaces this CHECK with the stronger conversations_thread_lead_check (channel AND lead): the
        # behaviour (no channel-less thread) is what is probed, whichever of the two holds it.
        fragments=("conversations_thread_channel_check", "conversations_thread_lead_check"),
        what="a lead thread with no channel",
        rationale="A lead thread is a channel row; a channel-less thread could never be found by the turn route.",
    ),
    _julia_v2_probe(
        probe_id="thread_participantes.one_active", guard_name="uq_agents_thread_participantes_one_active",
        migrations=(_m("033"),), setup="\n    ".join((_JV2_AGENT, _JV2_AGENT2, _JV2_LEAD, _jv2_thread())),
        attack=(f"INSERT INTO {_JV2}.thread_participantes (thread_id, agent_id, org_id, estado) VALUES "
                "(v_thread, v_agent, v_org, 'ativo'), (v_thread, v_agent2, v_org, 'ativo');"),
        fragments=("uq_agents_thread_participantes_one_active",), what="two active agents on one thread",
        rationale="Risk 11: at most ONE agent answers a lead at a time, enforced by the database.",
    ),
    _julia_v2_probe(
        probe_id="messages.role_vocab", guard_name="messages_role_check",
        migrations=(_m("033"),), setup="\n    ".join((_JV2_AGENT, _JV2_LEAD, _jv2_thread())),
        attack=(f"INSERT INTO {_JV2}.messages (org_id, conversation_id, role, texto) "
                "VALUES (v_org, v_thread, 'noc_probe', 'x');"),
        fragments=("messages_role_check",), what="a message with an unknown role",
        rationale="Message roles drive history labelling and the model context; an unknown role would be "
                  "rendered as nobody's turn.",
    ),
    _julia_v2_probe(
        probe_id="conversations.one_thread_per_channel_ref", guard_name="uq_agents_threads_channel_ativa",
        migrations=(_m("035"), _m("098")), setup="\n    ".join((_JV2_AGENT, _JV2_LEAD, _jv2_thread())),
        attack=_jv2_thread("v_thread2"),
        fragments=("uq_agents_threads_channel_ativa",), what="a second ACTIVE thread for the same (org, channel, chat)",
        rationale="One shared ACTIVE thread per lead chat (CONTRACT 6.1): two would split the history agents read. Migration 098 "
                  "narrowed the index to status='ativa' so a restarted test thread (arquivada) frees its chat; "
                  "`uq_agents_threads_channel` (035) is dropped there.",
    ),
    _julia_v2_probe(
        probe_id="conversations.thread_has_a_lead", guard_name="conversations_thread_lead_check",
        migrations=(_m("035"),), setup=_JV2_AGENT,
        attack=(f"INSERT INTO {_JV2}.conversations (org_id, agent_id, owner_user_id, tipo, channel, channel_ref) "
                "VALUES (v_org, v_agent, v_org, 'thread_lead', 'whatsapp', jsonb_build_object('chat_id', v_sufixo));"),
        fragments=("conversations_thread_lead_check",), what="a lead thread with no lead_ref",
        rationale="Every thread belongs to a lead (opt-out, retention, qualification all hang on lead_ref_id).",
    ),
    # ── 034 · controls ──
    _julia_v2_probe(
        probe_id="agents.modo_operacao_vocab", guard_name="agents_modo_operacao_check",
        migrations=(_m("034"),), setup="", attack=_jv2_agent_insert("modo_operacao", "'noc_probe'"),
        fragments=("agents_modo_operacao_check",), what="an agent with an unknown modo_operacao",
        rationale="modo_operacao (ligado | drenando | desligado) decides whether the agent may answer at all; an "
                  "unknown value must not exist (the controls fail closed on it).",
    ),
    _julia_v2_probe(
        probe_id="agents.dreno_inatividade_dias_range", guard_name="agents_dreno_inatividade_dias_check",
        migrations=(_m("034"),), setup="", attack=_jv2_agent_insert("dreno_inatividade_dias", "0"),
        fragments=("agents_dreno_inatividade_dias_check",), what="a drain idle window of 0 days",
        rationale="The drain closes threads idle N days (owner Q3: 7, editable 1..365); 0 would close every thread "
                  "at once.",
    ),
    # ── 038 · mechanism evals ──
    _julia_v2_probe(
        probe_id="eval_cases.suite_vocab", guard_name="eval_cases_suite_check",
        migrations=(_m("038"),), setup=_JV2_AGENT,
        attack=(f"INSERT INTO {_JV2}.eval_cases (org_id, agent_id, slug, titulo, entrada, criterios, suite) "
                "VALUES (v_org, v_agent, 'noc-probe', 't', 'e', '{\"deve\": [\"x\"]}'::jsonb, 'noc_probe');"),
        fragments=("eval_cases_suite_check",), what="an eval case with an unknown suite",
        rationale="The suite decides which runner judges a case (judge vs deterministic asserts); an unknown suite "
                  "would be judged by neither and silently skipped by the publish gate.",
    ),
    _julia_v2_probe(
        probe_id="eval_cases.k_range", guard_name="eval_cases_k_check",
        migrations=(_m("038"),), setup=_JV2_AGENT,
        attack=(f"INSERT INTO {_JV2}.eval_cases (org_id, agent_id, slug, titulo, entrada, criterios, k) "
                "VALUES (v_org, v_agent, 'noc-probe', 't', 'e', '{\"deve\": [\"x\"]}'::jsonb, 0);"),
        fragments=("eval_cases_k_check",), what="an eval case with k = 0",
        rationale="pass^k with k = 0 is vacuously green: a case that never ran would open the publish gate.",
    ),
    _julia_v2_probe(
        probe_id="eval_cases.judge_case_needs_criteria", guard_name="eval_cases_criterios_ou_mecanismo",
        migrations=(_m("038"),), setup=_JV2_AGENT,
        attack=(f"INSERT INTO {_JV2}.eval_cases (org_id, agent_id, slug, titulo, entrada, criterios) "
                "VALUES (v_org, v_agent, 'noc-probe', 't', 'e', '{}'::jsonb);"),
        fragments=("eval_cases_criterios_ou_mecanismo",), what="a comportamento case with no criteria",
        rationale="A judge case with nothing to judge always passes; the CHECK keeps the judge suite meaningful.",
    ),
    _julia_v2_probe(
        probe_id="eval_cases.mechanism_case_needs_script_and_asserts", guard_name="eval_cases_mecanismo_conteudo",
        migrations=(_m("038"),), setup=_JV2_AGENT,
        attack=(f"INSERT INTO {_JV2}.eval_cases (org_id, agent_id, slug, titulo, entrada, criterios, suite) "
                "VALUES (v_org, v_agent, 'noc-probe', 't', 'e', '{}'::jsonb, 'mecanismo');"),
        fragments=("eval_cases_mecanismo_conteudo",), what="a mecanismo case with no roteiro/asserts",
        rationale="A mechanism case IS its script + deterministic asserts; without them it would pass every run.",
    ),
    *(
        _julia_v2_probe(
            probe_id=f"eval_cases.consolidacao_{probe}", guard_name=guard,
            migrations=(_m("072"),), setup=_JV2_AGENT,
            attack=(f"INSERT INTO {_JV2}.eval_cases (org_id, agent_id, slug, titulo, entrada, criterios, {col}) "
                    f"VALUES (v_org, v_agent, 'noc-probe', 't', 'e', '{{\"deve\": [\"x\"]}}'::jsonb, {val});"),
            fragments=(guard,), what=what, rationale=why,
        )
        for probe, guard, col, val, what, why in (
            ("criticidade", "eval_cases_criticidade_check", "criticidade", "'urgente'",
             "an eval case with an unknown criticality",
             "The consolidation thresholds are keyed by criticality; an unknown value would have no threshold and be skipped."),
            ("criticidade_origem", "eval_cases_criticidade_origem_check", "criticidade_origem", "'palpite'",
             "an eval case with an unknown criticality origin",
             "The origin says whether a human decided the criticality; an invented origin would pass as reviewed."),
            ("depende_de_array", "eval_cases_depende_de_check", "depende_de", "'{\"a\": 1}'::jsonb",
             "a case dependency declaration that is not a JSON array",
             "A non-array depende_de cannot be matched against part hashes: the case would never be seen as affected."),
            ("depende_de_origem", "eval_cases_depende_de_origem_check", "depende_de_origem", "'adivinhada'",
             "an eval case with an unknown dependency origin",
             "Dependencies drive which cases are NOT re-run; the origin keeps inferred ones reviewable."),
        )
    ),
    _julia_v2_probe(
        probe_id="eval_case_transicoes.append_only", guard_name="eval_case_transicoes_sem_update",
        migrations=(_m("072"),),
        setup=(f"INSERT INTO {_JV2}.eval_case_transicoes (org_id, agent_id, case_id, suite, de_estado, para_estado, motivo, "
               "criticidade, sequencia_antes, sequencia_depois, limite) VALUES (v_org, gen_random_uuid(), gen_random_uuid(), "
               "'comportamento', 'em_validacao', 'em_validacao', 'acerto', 'normal', 0, 1, 5);"),
        attack=f"UPDATE {_JV2}.eval_case_transicoes SET motivo = 'falha' WHERE org_id = v_org;",
        fragments=("eval_case_transicoes is append-only",), what="an UPDATE of a consolidation transition",
        rationale="The history is what the owner queries to refine the rule; an edited row would rewrite why a case was skipped.",
    ),
    _julia_v2_probe(
        probe_id="eval_mecanismo_runs.approved_only_when_all_green", guard_name="eval_mecanismo_runs_aprovado_consistente",
        migrations=(_m("038"),), setup="\n    ".join((_JV2_AGENT, _JV2_VERSION)),
        attack=(f"INSERT INTO {_JV2}.eval_mecanismo_runs (org_id, agent_id, version_id, compiled_hash, driver, status, "
                "aprovado, started_by) VALUES (v_org, v_agent, v_version, 'sha256:noc', 'live', 'executando', true, v_org);"),
        fragments=("eval_mecanismo_runs_aprovado_consistente",), what="an approved mechanism run that never finished",
        rationale="Only a finished, complete, under-budget, all-green live run may be 'aprovado' -- the publish "
                  "gate trusts this flag (also enforced in publish_agent_version).",
    ),
    # ── 039 · the shared skill library ──
    _julia_v2_probe(
        probe_id="skill_versoes.published_is_immutable", guard_name="guard_skill_versao_immutable",
        migrations=(_m("039"),), setup=_JV2_SKILL_PUBLICADA,
        attack=f"UPDATE {_JV2}.skill_versoes SET corpo = 'changed' WHERE id = v_sv;",
        fragments=("version_immutable",), what="UPDATE of a published library skill version's body",
        rationale="A pinned skill version is what a published agent version was judged with; its body is frozen.",
    ),
    _julia_v2_probe(
        probe_id="skill_versao_arquivos.published_parent_is_immutable", guard_name="guard_skill_arquivo_immutable",
        migrations=(_m("039"),), setup=_JV2_SKILL_PUBLICADA,
        attack=(f"INSERT INTO {_JV2}.skill_versao_arquivos (skill_versao_id, caminho, conteudo) "
                "VALUES (v_sv, 'noc-probe.md', 'x');"),
        fragments=("version_immutable",), what="INSERT of a reference file into a published skill version",
        rationale="Reference files are part of the published skill version: frozen with it.",
    ),
    _julia_v2_probe(
        probe_id="agent_version_skill_refs.never_pin_a_draft", guard_name="guard_agent_version_skill_ref",
        migrations=(_m("039"),), setup="\n    ".join((_JV2_AGENT, _JV2_VERSION, _JV2_SKILL)),
        attack=(f"INSERT INTO {_JV2}.agent_version_skill_refs (org_id, version_id, skill_id, skill_versao_id) "
                "VALUES (v_org, v_version, v_skill, v_sv);"),
        fragments=("invalid_payload",), what="a pin to a DRAFT library skill version",
        rationale="A draft is mutable: pinning it would let a skill body change under a judged agent version (D7).",
    ),
    _julia_v2_probe(
        probe_id="skill_versoes.one_draft_per_skill", guard_name="uq_skill_versoes_um_rascunho",
        migrations=(_m("039"),), setup=_JV2_SKILL,
        attack=(f"INSERT INTO {_JV2}.skill_versoes (skill_id, versao, descricao_modelo, corpo) "
                "VALUES (v_skill, 2, 'quando', 'corpo');"),
        fragments=("uq_skill_versoes_um_rascunho",), what="a second draft of the same library skill",
        rationale="One draft per skill: two would split edits and let a publish ship the wrong body.",
    ),
    # ── 044 · Julia guardrails: the rule parameters are well formed ──
    _julia_v2_probe(
        probe_id="conformidade_regras.parametros_objeto", guard_name="conformidade_regras_parametros_objeto_check",
        migrations=(_m("037"), _m("044")), setup=_JV2_AGENT,
        attack=(f"INSERT INTO {_JV2}.conformidade_regras (org_id, agent_id, regra, parametros) "
                "VALUES (v_org, v_agent, 'padroes_proibidos', '[\"x\"]'::jsonb);"),
        fragments=("conformidade_regras_parametros_objeto_check",), what="a conformance rule whose parameters are not a JSON object",
        rationale="Every reader does `parametros.get(...)`: a list or scalar would crash the turn that reads the rule, on a public line.",
    ),
    _julia_v2_probe(
        probe_id="conformidade_regras.escala_limiares_ordem", guard_name="conformidade_regras_escala_limiares_check",
        migrations=(_m("037"), _m("044")), setup=_JV2_AGENT,
        attack=(f"INSERT INTO {_JV2}.conformidade_regras (org_id, agent_id, regra, parametros) "
                "VALUES (v_org, v_agent, 'escala_seguranca', '{\"limiar_suspeito\": 3, \"limiar_handoff\": 3}'::jsonb);"),
        fragments=("conformidade_regras_escala_limiares_check",), what="an escalation whose hand-off threshold is not above the restricted-mode threshold",
        rationale="limiar_handoff must be strictly above limiar_suspeito or the restricted-mode step is skipped: the lead goes from normal straight to hand-off.",
    ),
    _julia_v2_probe(
        probe_id="conformidade_regras.escala_limiares_faixa", guard_name="conformidade_regras_escala_limiares_check",
        migrations=(_m("037"), _m("044")), setup=_JV2_AGENT,
        attack=(f"INSERT INTO {_JV2}.conformidade_regras (org_id, agent_id, regra, parametros) "
                "VALUES (v_org, v_agent, 'escala_seguranca', '{\"limiar_suspeito\": 0}'::jsonb);"),
        fragments=("conformidade_regras_escala_limiares_check",), what="an escalation threshold of zero",
        rationale="A zero threshold would put every lead in restricted mode from the first message; thresholds are integers 1..20.",
    ),
    # ── 042 · a lead that asks to stop is never dropped silently ──
    _julia_v2_probe(
        probe_id="lead_opt_out_eventos.origem_vocab", guard_name="lead_opt_out_eventos_origem_check",
        migrations=(_m("042"),), setup=_JV2_LEAD,
        attack=(f"INSERT INTO {_JV2}.lead_opt_out_eventos (org_id, lead_ref_id, origem, motivo) "
                "VALUES (v_org, v_lead, 'noc_probe', 'x');"),
        fragments=("lead_opt_out_eventos_origem_check",), what="an opt-out event with an unknown origin",
        rationale="origem (agente | operador | integracao) tells the owner WHO stopped the lead; an unknown value would be an event nobody can attribute.",
    ),
    _julia_v2_probe(
        probe_id="lead_opt_out_eventos.motivo_not_blank", guard_name="lead_opt_out_eventos_motivo_check",
        migrations=(_m("042"),), setup=_JV2_LEAD,
        attack=(f"INSERT INTO {_JV2}.lead_opt_out_eventos (org_id, lead_ref_id, origem, motivo) "
                "VALUES (v_org, v_lead, 'agente', '   ');"),
        fragments=("lead_opt_out_eventos_motivo_check",), what="an opt-out event with a blank reason",
        rationale="The owner's record says WHY the lead was dropped (owner decision 2026-10-21): a blank reason is the silent disengage this table exists to prevent.",
    ),
    _julia_v2_probe(
        probe_id="lead_opt_out_eventos.notificacao_status_vocab", guard_name="lead_opt_out_eventos_notificacao_check",
        migrations=(_m("042"),), setup=_JV2_LEAD,
        attack=(f"INSERT INTO {_JV2}.lead_opt_out_eventos (org_id, lead_ref_id, origem, motivo, notificacao_status) "
                "VALUES (v_org, v_lead, 'agente', 'x', 'talvez');"),
        fragments=("lead_opt_out_eventos_notificacao_check",), what="an opt-out event with an unknown notification status",
        rationale="pendente | enviada | falhou is how a failed notice stays visible; an unknown status would hide whether the owner was told.",
    ),
    _julia_v2_probe(
        probe_id="lead_opt_out_eventos.mensagem_lead_cap", guard_name="lead_opt_out_eventos_mensagem_check",
        migrations=(_m("042"),), setup=_JV2_LEAD,
        attack=(f"INSERT INTO {_JV2}.lead_opt_out_eventos (org_id, lead_ref_id, origem, motivo, mensagem_lead) "
                "VALUES (v_org, v_lead, 'agente', 'x', repeat('x', 1001));"),
        fragments=("lead_opt_out_eventos_mensagem_check",), what="an opt-out event quoting more than 1000 characters of the lead",
        rationale="The lead's own words are personal data: the quote is capped so the table cannot become a message archive.",
    ),
    # ── 043 · an operator can lift an opt-out, on the record ──
    _julia_v2_probe(
        probe_id="lead_opt_out_eventos.tipo_vocab", guard_name="lead_opt_out_eventos_tipo_check",
        migrations=(_m("043"),), setup=_JV2_LEAD,
        attack=(f"INSERT INTO {_JV2}.lead_opt_out_eventos (org_id, lead_ref_id, tipo, origem, motivo) "
                "VALUES (v_org, v_lead, 'noc_probe', 'operador', 'x');"),
        fragments=("lead_opt_out_eventos_tipo_check",), what="a consent-history event of an unknown type",
        rationale="tipo (opt_out | reativacao) is how the owner's history tells a lead stopping from an operator putting it back; an unknown value would be an event nobody can read.",
    ),
    _julia_v2_probe(
        probe_id="lead_refs.opt_in_origem_vocab", guard_name="lead_refs_opt_in_origem_check",
        migrations=(_m("043"),), setup=_JV2_LEAD,
        attack=f"UPDATE {_JV2}.lead_refs SET opt_in_origem = 'noc_probe' WHERE id = v_lead;",
        fragments=("lead_refs_opt_in_origem_check",), what="a lead consent with an unknown origin",
        rationale="opt_in_origem says HOW the lead came back (lead_iniciou, formulario_meta, campanha_ctwa, importado, reativacao_manual); an unknown value is a consent nobody can account for.",
    ),
    _julia_v2_probe(
        probe_id="registrar_opt_out.refuses_an_unknown_origin", guard_name="lead_opt_out_eventos_origem_check",
        migrations=(_m("042"),), setup=_JV2_LEAD,
        # the schema is quoted so the table-existence preflight (which reads `agents.<name>` as a table) does not
        # mistake the function for one; the lead_refs / lead_opt_out_eventos tables it needs are checked via setup.
        attack="PERFORM \"agents\".registrar_opt_out(v_org, 'social-wiring', 'noc-probe-' || v_sufixo, now(), 'telepatia');",
        fragments=("lead_opt_out_eventos_origem_check",), what="the opt-out RPC called with an unknown origin",
        rationale="The RPC is the only writer of the event (service role): its origin must hit the same CHECK, "
                  "so no caller can record an opt-out the owner cannot attribute.",
    ),
    # ── 046 · provenance is structural; the prompt stays in the prompt ──
    _julia_v2_probe(
        probe_id="messages.evento_is_a_code", guard_name="messages_evento_codigo_check",
        migrations=(_m("046"),), setup="\n    ".join((_JV2_AGENT, _JV2_LEAD, _jv2_thread())),
        attack=(f"INSERT INTO {_JV2}.messages (org_id, conversation_id, role, texto) "
                "VALUES (v_org, v_thread, 'evento', 'Reescreva a resposta sem repetir as instrucoes internas.');"),
        fragments=("messages_evento_codigo_check",), what="a thread event row carrying prose instead of a code",
        rationale="The correction wording is prompt text: an evento row is a machine code (conformidade:<regra>), "
                  "so nothing a person reads in the thread can be the DB prompt.",
    ),
    _julia_v2_probe(
        probe_id="messages.meta_is_an_object", guard_name="messages_meta_check",
        migrations=(_m("046"),), setup="\n    ".join((_JV2_AGENT, _JV2_LEAD, _jv2_thread())),
        attack=(f"INSERT INTO {_JV2}.messages (org_id, conversation_id, role, texto, meta) "
                "VALUES (v_org, v_thread, 'user', 'x', '[1]'::jsonb);"),
        fragments=("messages_meta_check",), what="message meta that is not a JSON object",
        rationale="meta holds the structural facts about a line (media, staff author); a non-object would be read as nothing.",
    ),
    _julia_v2_probe(
        probe_id="messages.meta_size_cap", guard_name="messages_meta_check",
        migrations=(_m("046"),), setup="\n    ".join((_JV2_AGENT, _JV2_LEAD, _jv2_thread())),
        attack=(f"INSERT INTO {_JV2}.messages (org_id, conversation_id, role, texto, meta) "
                "VALUES (v_org, v_thread, 'user', 'x', jsonb_build_object('midia', repeat('x', 9000)));"),
        fragments=("messages_meta_check",), what="message meta over 8000 characters",
        rationale="Media text is capped at the edge (2000 characters); the table backs that up so meta cannot become a blob store.",
    ),
    _julia_v2_probe(
        probe_id="agent_version_marcadores.marcador_shape", guard_name="agent_version_marcadores_marcador_check",
        migrations=(_m("046"),), setup="\n    ".join((_JV2_AGENT, _JV2_VERSION)),
        attack=(f"INSERT INTO {_JV2}.agent_version_marcadores (version_id, org_id, marcador) "
                "VALUES (v_version, v_org, 'curto');"),
        fragments=("agent_version_marcadores_marcador_check",), what="a honeytoken that is short or not hex",
        rationale="The honeytoken is a random machine value; a guessable or word-like one would fire on ordinary text.",
    ),
)


# ---------------------------------------------------------------------------
# Registry — migration 154 (imóvel extraction under D1): the structured-read
# lifecycle CHECK and the one-open-conflict-per-field UNIQUE.
# ---------------------------------------------------------------------------
#
# Both borrow `(org_id, codigo_canonical)` from `imovel_registry` — the FK
# target of both tables — and INSERT a throwaway specimen inside the
# rolled-back transaction, the self-provisioning shape (no dependency on
# production already holding a document or a conflict).

_REGISTRY_FIXTURE_FROM = f"{_SW_SCHEMA}.imovel_registry"
_REGISTRY_FIXTURE_DESC = f"no row in {_SW_SCHEMA}.imovel_registry to borrow (org_id, codigo) from"

_ESTRUTURA_STATUS_PROBE = GuardProbe(
    id="imovel_documentos.estrutura_status.allowed_values",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="imovel_documentos_estrutura_status_check",
    kind="write_refusal",
    migrations=("154_imovel_extracao_proveniencia.sql",),
    rationale=(
        "`estrutura_status` drives the D3 retry sweep (`documentos_service."
        "varrer_estrutura_pendentes` selects `pendente`/`processando`/`erro` "
        "by exact value) — a value outside the vocabulary would make a "
        "document invisible to recovery AND to its terminal states at once."
    ),
    sql=_insert_check_probe(
        schema=_SW_SCHEMA,
        table="imovel_documentos",
        columns_sql=(
            "org_id, codigo, storage_path, nome_original, mime_type, "
            "tamanho_bytes, tipo_documento, estrutura_status"
        ),
        values_sql=(
            "org_id, codigo_canonical, 'noc-probe', 'noc-probe.pdf', "
            "'application/pdf', 0, 'matricula', 'noc_probe_bogus'"
        ),
        fixture_from=_REGISTRY_FIXTURE_FROM,
        fixture_description=_REGISTRY_FIXTURE_DESC,
        guard_fragment='constraint "imovel_documentos_estrutura_status_check"',
    ),
)

_IMOVEL_CONFLITO_ABERTO_PROBE = GuardProbe(
    id="imovel_campo_conflitos.one_open_per_field",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="uq_sw_imovel_campo_conflitos_aberto",
    kind="write_refusal",
    migrations=("154_imovel_extracao_proveniencia.sql",),
    rationale=(
        "One PENDING conflict per (imóvel, field): a re-extraction must not "
        "pile up a second question (and a second notification) while the "
        "first is unanswered — D1's 'a human is notified and decides' "
        "degrades into noise otherwise. The app checks first "
        "(`campos_extraidos_service.aplicar`); this index is the backstop."
    ),
    sql=_do_block(f"""
DECLARE
  v_org_id uuid;
  v_codigo text;
BEGIN
  SELECT org_id, codigo_canonical INTO v_org_id, v_codigo FROM {_REGISTRY_FIXTURE_FROM} LIMIT 1;
  IF v_org_id IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: {_sql_lit(_REGISTRY_FIXTURE_DESC)}';
  END IF;
  BEGIN
    INSERT INTO {_SW_SCHEMA}.imovel_campo_conflitos
      (org_id, codigo, campo, valor_proposto, origem_proposto, status)
    VALUES (v_org_id, v_codigo, 'noc_probe_campo', '"a"'::jsonb, 'matricula', 'pendente');
    INSERT INTO {_SW_SCHEMA}.imovel_campo_conflitos
      (org_id, codigo, campo, valor_proposto, origem_proposto, status)
    VALUES (v_org_id, v_codigo, 'noc_probe_campo', '"b"'::jsonb, 'matricula', 'pendente');
    RAISE EXCEPTION 'NOC_PROBE:permitted: a second pending conflict for the same field was accepted — the unique guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%uq_sw_imovel_campo_conflitos_aberto%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
)


# ---------------------------------------------------------------------------
# Registry — migration 175 (automatic divergence resolution): the widened
# `status` CHECK on `cliente_campo_conflitos`/`empresa_campo_conflitos`
# (`'resolvido_automatico'` joins `pendente`/`aceito`/`rejeitado`).
# `imovel_campo_conflitos` shares the same CHECK shape but already had no
# probe registered for IT specifically either — 138/154/167 raised it
# unprobed originally; these two close the cliente/empresa half of that gap
# the same `check_migration_guard_has_probe` gate now enforces on ANY
# migration that re-declares the constraint (this one does, to add the new
# value) rather than leaving it silently un-verified going forward.
# ---------------------------------------------------------------------------

_CLIENTE_CONFLITO_STATUS_PROBE = GuardProbe(
    id="cliente_campo_conflitos.status.allowed_values",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="cliente_campo_conflitos_status_check",
    kind="write_refusal",
    migrations=("175_campo_conflitos_resolucao_automatica.sql",),
    rationale=(
        "`status` drives who ever SEES a conflict: `conflitos_pendentes` "
        "(the admin queue) and `contrato_gerador.validacao_extracao."
        "listar_conflitos` (the contract gate) both filter on the exact "
        "vocabulary (`pendente`/`aceito`/`rejeitado`/`resolvido_"
        "automatico`) — a value outside it would silently vanish from both "
        "without ever surfacing as an error."
    ),
    sql=_insert_check_probe(
        schema=_SW_SCHEMA,
        table="cliente_campo_conflitos",
        columns_sql="org_id, cliente_id, campo, valor_proposto, origem_proposto, status",
        values_sql=(
            "org_id, id, 'noc_probe_campo', 'noc_probe_valor', "
            "'noc_probe_origem', 'noc_probe_bogus'"
        ),
        fixture_from=f"{_SW_SCHEMA}.clientes",
        fixture_description=f"no row in {_SW_SCHEMA}.clientes to borrow (org_id, id) from",
        guard_fragment='constraint "cliente_campo_conflitos_status_check"',
    ),
)

_EMPRESA_CONFLITO_STATUS_PROBE = GuardProbe(
    id="empresa_campo_conflitos.status.allowed_values",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="empresa_campo_conflitos_status_check",
    kind="write_refusal",
    migrations=("175_campo_conflitos_resolucao_automatica.sql",),
    rationale=(
        "Same vocabulary contract as `cliente_campo_conflitos` above, for "
        "the empresa-scoped conflicts `app.modules.empresas` opens."
    ),
    sql=_insert_check_probe(
        schema=_SW_SCHEMA,
        table="empresa_campo_conflitos",
        columns_sql="org_id, empresa_id, campo, valor_proposto, origem_proposto, status",
        values_sql=(
            "org_id, id, 'noc_probe_campo', '\"noc_probe_valor\"'::jsonb, "
            "'noc_probe_origem', 'noc_probe_bogus'"
        ),
        fixture_from=f"{_SW_SCHEMA}.empresas",
        fixture_description=f"no row in {_SW_SCHEMA}.empresas to borrow (org_id, id) from",
        guard_fragment='constraint "empresa_campo_conflitos_status_check"',
    ),
)

_ATENDIMENTO_CONFLITO_STATUS_PROBE = GuardProbe(
    id="atendimento_campo_conflitos.status.allowed_values",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="atendimento_campo_conflitos_status_check",
    kind="write_refusal",
    migrations=("200_atendimento_campo_conflitos_resolucao_automatica.sql",),
    rationale=(
        "Same vocabulary contract as `cliente_campo_conflitos` above, for the "
        "deal-side conflicts `card_hub.negociacao_extracao_service` opens — "
        "`listar_conflitos` and the contract gate filter on it; a value "
        "outside it would silently vanish from both. Holds before AND after "
        "200 (171's inline CHECK carries the same name), so the probe is "
        "valid whether or not 200 has been applied."
    ),
    sql=_insert_check_probe(
        schema=_SW_SCHEMA,
        table="atendimento_campo_conflitos",
        columns_sql="org_id, atendimento_id, campo, valor_proposto, origem_proposto, status",
        values_sql=(
            "org_id, id, 'noc_probe_campo', '\"noc_probe_valor\"'::jsonb, "
            "'noc_probe_origem', 'noc_probe_bogus'"
        ),
        fixture_from=f"{_SW_SCHEMA}.atendimentos",
        fixture_description=f"no row in {_SW_SCHEMA}.atendimentos to borrow (org_id, id) from",
        guard_fragment='constraint "atendimento_campo_conflitos_status_check"',
    ),
)


# ---------------------------------------------------------------------------
# Registry — igig CRM foundation (migrations 017 pipelines, 018 CRM, 019 card
# hub; plus the 006/010 guards whose SQLite mirrors that change touched).
# ---------------------------------------------------------------------------
#
# Fully self-provisioning, same shape as the agents probes: every igig table's
# `org_id` has no FK, so each probe fabricates its own org, stage, lead,
# negócio, cliente… inside the rolled-back transaction — no production row is
# borrowed or touched. The only `no_fixture` path is "migration 018 is not
# applied" (checked on the newest table every fixture here depends on). Setup
# statements live INSIDE the classified sub-block, so a setup failure surfaces
# as `ambiguous`, never a false `refused`.

_IGIG_SCHEMA = "igig"
_IGIG_PIPELINE_MIGRATIONS = ("017_igig_pipeline.sql",)
_IGIG_CRM_MIGRATIONS = ("018_igig_crm.sql",)
_IGIG_CARD_HUB_MIGRATIONS = ("019_card_hub.sql",)
_IGIG_ORCAMENTOS_MIGRATIONS = ("020_igig_orcamentos.sql",)
_IGIG_AUTOMACOES_MIGRATIONS = ("018_igig_crm.sql", "023_igig_automacoes.sql")

#: Fixture snippets (PL/pgSQL statements), composed per probe.
_IGIG_STAGE = (
    f"INSERT INTO {_IGIG_SCHEMA}.pipeline_stages (org_id, pipeline, slug, label) "
    "VALUES (v_org, 'comercial', 'noc_probe', 'NOC probe') RETURNING id INTO v_stage;"
)
_IGIG_ESTEIRA_STAGE = (
    f"INSERT INTO {_IGIG_SCHEMA}.pipeline_stages (org_id, pipeline, slug, label) "
    "VALUES (v_org, 'esteira', 'noc_probe', 'NOC probe') RETURNING id INTO v_stage;"
)
_IGIG_LEAD = (
    f"INSERT INTO {_IGIG_SCHEMA}.lead (org_id, nome) VALUES (v_org, 'NOC probe') "
    "RETURNING id INTO v_lead;"
)
_IGIG_NEGOCIO = (
    f"INSERT INTO {_IGIG_SCHEMA}.negocio (org_id, lead_id, titulo, etapa_id) "
    "VALUES (v_org, v_lead, 'NOC probe', v_stage) RETURNING id INTO v_negocio;"
)
_IGIG_CLIENTE = (
    f"INSERT INTO {_IGIG_SCHEMA}.cliente (org_id, nome) VALUES (v_org, 'NOC probe') "
    "RETURNING id INTO v_cliente;"
)

_IGIG_AUTOMACAO = (
    f"INSERT INTO {_IGIG_SCHEMA}.automacao (org_id, pipeline, etapa_id, gatilho) "
    "VALUES (v_org, 'comercial', v_stage, 'entrada_etapa');"
)
#: One execution keyed on the probe's single automação + single entry row.
_IGIG_EXECUCAO_DA_ENTRADA = (
    f"INSERT INTO {_IGIG_SCHEMA}.automacao_execucao "
    "(org_id, automacao_id, entidade_id, movimento_id, status) "
    "SELECT v_org, a.id, v_org, m.id, 'sucesso' "
    f"FROM {_IGIG_SCHEMA}.automacao a, {_IGIG_SCHEMA}.pipeline_movimentos m "
    "WHERE a.org_id = v_org AND m.org_id = v_org;"
)

def _fresh_org_write_refusal_probe(
    *, product: str, schema: str, exists_table: str, exists_migration: str,
    declare_vars: tuple[str, ...], probe_id: str, guard_name: str,
    setup_sql: tuple[str, ...], attack_sql: str, what: str, rationale: str,
    migrations: tuple[str, ...],
) -> GuardProbe:
    """One self-provisioned write-refusal probe on a FRESH org id.

    For products whose `org_id` columns carry no FK (igig, community), the
    probe mints `v_org := gen_random_uuid()` and builds whatever rows it
    needs itself — no borrowed fixture, so it runs on an empty database too.
    The expected refusal is classified on `guard_name` itself appearing in
    SQLERRM: Postgres names the violated constraint/index in both the CHECK
    and the UNIQUE message. `declare_vars` are extra `name type` locals the
    setup needs.
    """
    name_lit = _sql_lit(guard_name)
    what_lit = _sql_lit(what)
    setup = "\n".join(f"    {stmt}" for stmt in setup_sql)
    declares = "".join(f"\n  {v};" for v in declare_vars)
    sql = _do_block(f"""
DECLARE
  v_org uuid := gen_random_uuid();{declares}
BEGIN
  IF to_regclass('{schema}.{exists_table}') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: {schema}.{exists_table} does not exist (migration {exists_migration} not applied)';
  END IF;
  BEGIN
{setup}
    {attack_sql}
    RAISE EXCEPTION 'NOC_PROBE:permitted: {what_lit} succeeded — the guard under test did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{name_lit}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
""")
    return GuardProbe(
        id=probe_id,
        product=product,
        schema=schema,
        guard_name=guard_name,
        kind="write_refusal",
        migrations=migrations,
        sql=sql,
        rationale=rationale,
    )


_IGIG_PROBE_VARS = (
    "v_stage uuid", "v_lead uuid", "v_negocio uuid", "v_cliente uuid",
    "v_pauta uuid", "v_tarefa uuid", "v_orcamento uuid",
)


def _igig_probe(
    *, probe_id: str, guard_name: str, setup_sql: tuple[str, ...], attack_sql: str, what: str,
    rationale: str, migrations: tuple[str, ...],
) -> GuardProbe:
    """One self-provisioned igig write-refusal probe (see
    `_fresh_org_write_refusal_probe`)."""
    return _fresh_org_write_refusal_probe(
        product="igig", schema=_IGIG_SCHEMA, exists_table="negocio", exists_migration="018",
        declare_vars=_IGIG_PROBE_VARS, probe_id=probe_id, guard_name=guard_name,
        setup_sql=setup_sql, attack_sql=attack_sql, what=what, rationale=rationale,
        migrations=migrations,
    )


def _igig_card_hub_probes(prefix: str, entity_setup: tuple[str, ...], entity_var: str) -> tuple[GuardProbe, ...]:
    t = _IGIG_SCHEMA
    return (
        _igig_probe(
            probe_id=f"{prefix}_notas.one_descricao",
            guard_name=f"uq_{prefix}_notas_one_descricao",
            setup_sql=entity_setup + (
                f"INSERT INTO {t}.{prefix}_notas (org_id, {prefix}_id, tipo, corpo) "
                f"VALUES (v_org, {entity_var}, 'descricao', 'a');",
            ),
            attack_sql=(
                f"INSERT INTO {t}.{prefix}_notas (org_id, {prefix}_id, tipo, corpo) "
                f"VALUES (v_org, {entity_var}, 'descricao', 'b');"
            ),
            what=f"a second live descricao on one {prefix} card",
            rationale=(
                "The card has ONE description (the seed card hub answers a typed "
                "409 on a second); two would make the card render whichever the "
                "read happened to return first."
            ),
            migrations=_IGIG_CARD_HUB_MIGRATIONS,
        ),
        _igig_probe(
            probe_id=f"{prefix}_tags.unique_name_case_insensitive",
            guard_name=f"uq_{prefix}_tags_org_nome",
            setup_sql=(
                f"INSERT INTO {t}.{prefix}_tags (org_id, nome, cor) VALUES (v_org, 'NOC Probe', '#000000');",
            ),
            attack_sql=(
                f"INSERT INTO {t}.{prefix}_tags (org_id, nome, cor) VALUES (v_org, 'noc probe', '#000000');"
            ),
            what=f"a case-variant duplicate {prefix} tag name",
            rationale=(
                "One org tag catalogue: 'VIP' and 'vip' as two tags would split "
                "every filter and count by an invisible difference."
            ),
            migrations=_IGIG_CARD_HUB_MIGRATIONS,
        ),
    )


_IGIG_PROBES: tuple[GuardProbe, ...] = (
    _igig_probe(
        probe_id="igig.produto_servico.nome.unique_per_secao",
        guard_name="idx_igig_produto_servico_nome",
        setup_sql=(
            f"INSERT INTO {_IGIG_SCHEMA}.produto_servico (org_id, secao, nome) "
            "VALUES (v_org, 'criacao_conteudo', 'NOC probe');",
        ),
        attack_sql=(
            f"INSERT INTO {_IGIG_SCHEMA}.produto_servico (org_id, secao, nome) "
            "VALUES (v_org, 'criacao_conteudo', 'NOC probe');"
        ),
        what="the same catalogue name twice in one section",
        rationale=(
            "The lazy first-read catalogue seed upserts on (org_id, secao, nome) "
            "with ignore_duplicates — without the index two concurrent first "
            "reads would each seed the whole catalogue."
        ),
        migrations=_IGIG_ORCAMENTOS_MIGRATIONS,
    ),
    _igig_probe(
        probe_id="igig.produto_servico.formato.closed_vocabulary",
        guard_name="produto_servico_formato_check",
        setup_sql=(),
        attack_sql=(
            f"INSERT INTO {_IGIG_SCHEMA}.produto_servico (org_id, secao, nome, formato) "
            "VALUES (v_org, 'criacao_conteudo', 'NOC probe', 'noc_probe_invalido');"
        ),
        what="a catalogue product with a formato outside the pauta formats",
        rationale=(
            "An accepted orçamento copies the product's formato onto every "
            "generated pauta, whose own CHECK would then reject the whole "
            "aceite — the catalogue must refuse it at write time."
        ),
        migrations=_IGIG_ORCAMENTOS_MIGRATIONS,
    ),
    _igig_probe(
        probe_id="igig.pipeline_stages.one_stage_per_role",
        guard_name="idx_igig_pipeline_stages_papel",
        setup_sql=(
            f"INSERT INTO {_IGIG_SCHEMA}.pipeline_stages (org_id, pipeline, slug, label, papel) "
            "VALUES (v_org, 'comercial', 'noc_a', 'A', 'fechado');",
        ),
        attack_sql=(
            f"INSERT INTO {_IGIG_SCHEMA}.pipeline_stages (org_id, pipeline, slug, label, papel) "
            "VALUES (v_org, 'comercial', 'noc_b', 'B', 'fechado');"
        ),
        what="a second 'fechado' stage on one board",
        rationale=(
            "Closing a deal keys on THE stage with role `fechado` (orçamento "
            "required); two such stages make the rule pick one arbitrarily."
        ),
        migrations=_IGIG_PIPELINE_MIGRATIONS,
    ),
    _igig_probe(
        probe_id="igig.lead.origem.closed_vocabulary",
        guard_name="lead_origem_check",
        setup_sql=(),
        attack_sql=(
            f"INSERT INTO {_IGIG_SCHEMA}.lead (org_id, nome, origem) "
            "VALUES (v_org, 'NOC probe', 'noc_probe_invalida');"
        ),
        what="a lead with an origem outside formulario|manual|whatsapp|meta_ads",
        rationale="Source statistics and the dedupe paths branch on the channel set.",
        migrations=_IGIG_CRM_MIGRATIONS,
    ),
    _igig_probe(
        probe_id="igig.lead.meta_lead_id.unique_per_org",
        guard_name="idx_igig_lead_meta",
        setup_sql=(
            f"INSERT INTO {_IGIG_SCHEMA}.lead (org_id, nome, meta_lead_id) VALUES (v_org, 'A', 'noc-meta');",
        ),
        attack_sql=(
            f"INSERT INTO {_IGIG_SCHEMA}.lead (org_id, nome, meta_lead_id) VALUES (v_org, 'B', 'noc-meta');"
        ),
        what="the same Meta lead id twice in one org",
        rationale="A re-delivered Meta Lead Ads webhook must not create a second lead + card.",
        migrations=_IGIG_CRM_MIGRATIONS,
    ),
    _igig_probe(
        probe_id="igig.lead.waha_chat_id.unique_per_org",
        guard_name="idx_igig_lead_waha",
        setup_sql=(
            f"INSERT INTO {_IGIG_SCHEMA}.lead (org_id, nome, waha_chat_id) VALUES (v_org, 'A', 'noc@c.us');",
        ),
        attack_sql=(
            f"INSERT INTO {_IGIG_SCHEMA}.lead (org_id, nome, waha_chat_id) VALUES (v_org, 'B', 'noc@c.us');"
        ),
        what="the same WhatsApp chat twice in one org",
        rationale="One WhatsApp conversation is one lead; a second row would split its history.",
        migrations=_IGIG_CRM_MIGRATIONS,
    ),
    _igig_probe(
        probe_id="igig.negocio.perdido_requires_reason",
        guard_name="negocio_perdido_com_motivo",
        setup_sql=(_IGIG_STAGE, _IGIG_LEAD),
        attack_sql=(
            f"INSERT INTO {_IGIG_SCHEMA}.negocio (org_id, lead_id, titulo, etapa_id, status) "
            "VALUES (v_org, v_lead, 'NOC probe', v_stage, 'perdido');"
        ),
        what="a lost negócio without motivo_perda/perdido_em",
        rationale="Loss statistics by reason are the point of archiving a lost deal (owner, 2026-09-22).",
        migrations=_IGIG_CRM_MIGRATIONS,
    ),
    _igig_probe(
        probe_id="igig.orcamento.status.closed_vocabulary",
        guard_name="orcamento_status_check",
        setup_sql=(),
        attack_sql=(
            f"INSERT INTO {_IGIG_SCHEMA}.orcamento (org_id, titulo, status) "
            "VALUES (v_org, 'NOC probe', 'noc_probe_invalida');"
        ),
        what="an orçamento status outside the six the funnel branches on",
        rationale="Closing a deal refuses recusado/expirado/substituido by status; an unknown one would slip through.",
        migrations=_IGIG_CRM_MIGRATIONS,
    ),
    _igig_probe(
        probe_id="igig.orcamento.one_aceito_per_negocio",
        guard_name="idx_igig_orcamento_um_aceito",
        setup_sql=(
            _IGIG_STAGE, _IGIG_LEAD, _IGIG_NEGOCIO,
            f"INSERT INTO {_IGIG_SCHEMA}.orcamento (org_id, negocio_id, titulo, versao, status) "
            "VALUES (v_org, v_negocio, 'v1', 1, 'aceito');",
        ),
        attack_sql=(
            f"INSERT INTO {_IGIG_SCHEMA}.orcamento (org_id, negocio_id, titulo, versao, status) "
            "VALUES (v_org, v_negocio, 'v2', 2, 'aceito');"
        ),
        what="a second accepted orçamento on one negócio",
        rationale="Only one version is acceptable (owner, 2026-09-22) — two would bill two scopes.",
        migrations=_IGIG_CRM_MIGRATIONS,
    ),
    _igig_probe(
        probe_id="igig.orcamento.versao.unique_per_negocio",
        guard_name="idx_igig_orcamento_versao",
        setup_sql=(
            _IGIG_STAGE, _IGIG_LEAD, _IGIG_NEGOCIO,
            f"INSERT INTO {_IGIG_SCHEMA}.orcamento (org_id, negocio_id, titulo, versao) "
            "VALUES (v_org, v_negocio, 'a', 1);",
        ),
        attack_sql=(
            f"INSERT INTO {_IGIG_SCHEMA}.orcamento (org_id, negocio_id, titulo, versao) "
            "VALUES (v_org, v_negocio, 'b', 1);"
        ),
        what="two orçamentos with the same versao on one negócio",
        rationale="'v2' must name exactly one proposal when the lead replies to it.",
        migrations=_IGIG_CRM_MIGRATIONS,
    ),
    _igig_probe(
        probe_id="igig.orcamento_item.recurring_needs_days_and_qty",
        guard_name="orcamento_item_recorrencia",
        setup_sql=(
            f"INSERT INTO {_IGIG_SCHEMA}.orcamento (org_id, titulo) VALUES (v_org, 'NOC probe') "
            "RETURNING id INTO v_orcamento;",
        ),
        attack_sql=(
            f"INSERT INTO {_IGIG_SCHEMA}.orcamento_item "
            "(org_id, orcamento_id, secao, descricao, recorrente, dias_semana, qtd_por_dia) "
            "VALUES (v_org, v_orcamento, 'criacao_conteudo', 'Reels', true, 0, 0);"
        ),
        what="a recurring item with no weekday",
        rationale="A recurring item that never occurs would price and schedule nothing, silently.",
        migrations=_IGIG_CRM_MIGRATIONS,
    ),
    _igig_probe(
        probe_id="igig.cliente.one_per_lead",
        guard_name="idx_igig_cliente_lead",
        setup_sql=(
            _IGIG_LEAD,
            f"INSERT INTO {_IGIG_SCHEMA}.cliente (org_id, nome, lead_id) VALUES (v_org, 'A', v_lead);",
        ),
        attack_sql=(
            f"INSERT INTO {_IGIG_SCHEMA}.cliente (org_id, nome, lead_id) VALUES (v_org, 'B', v_lead);"
        ),
        what="a second cliente for one lead",
        rationale="Closing a deal creates the Cliente idempotently; this index is the database half of that.",
        migrations=_IGIG_CRM_MIGRATIONS,
    ),
    _igig_probe(
        probe_id="igig.contrato.modalidade_assinatura.closed_vocabulary",
        guard_name="contrato_modalidade_assinatura_check",
        setup_sql=(_IGIG_CLIENTE,),
        attack_sql=(
            f"INSERT INTO {_IGIG_SCHEMA}.contrato (org_id, cliente_id, modalidade_assinatura) "
            "VALUES (v_org, v_cliente, 'noc_probe');"
        ),
        what="a contract signing modality outside digital|fisica",
        rationale="The modality gates the e-signature flow vs manual signature lines (R12).",
        migrations=_IGIG_CRM_MIGRATIONS,
    ),
    _igig_probe(
        probe_id="igig.integracao.canal.closed_vocabulary",
        guard_name="integracao_canal_check",
        setup_sql=(),
        attack_sql=(
            f"INSERT INTO {_IGIG_SCHEMA}.integracao (org_id, canal) VALUES (v_org, 'noc_probe');"
        ),
        what="an integration channel outside the supported set",
        rationale="Each channel decrypts and uses its credential differently; an unknown one has no reader.",
        migrations=_IGIG_CRM_MIGRATIONS,
    ),
    _igig_probe(
        probe_id="igig.integracao.one_per_canal",
        guard_name="idx_igig_integracao_canal",
        setup_sql=(
            f"INSERT INTO {_IGIG_SCHEMA}.integracao (org_id, canal) VALUES (v_org, 'smtp');",
        ),
        attack_sql=(
            f"INSERT INTO {_IGIG_SCHEMA}.integracao (org_id, canal) VALUES (v_org, 'smtp');"
        ),
        what="a second credential row for one channel in one org",
        rationale="`por_canal` reads ONE row per channel; a second would make which token is used arbitrary.",
        migrations=("010_igig_integracoes.sql",),
    ),
    _igig_probe(
        probe_id="igig.automacao.sla_requires_hours",
        guard_name="automacao_sla_com_horas",
        setup_sql=(_IGIG_STAGE,),
        attack_sql=(
            f"INSERT INTO {_IGIG_SCHEMA}.automacao (org_id, pipeline, etapa_id, gatilho) "
            "VALUES (v_org, 'comercial', v_stage, 'sla');"
        ),
        what="an SLA automation with no sla_horas",
        rationale="An SLA with no duration can never fire — a configured alert that silently never alerts.",
        migrations=_IGIG_CRM_MIGRATIONS,
    ),
    _igig_probe(
        probe_id="igig.apontamento.one_open_segment_per_user",
        guard_name="idx_igig_apontamento_aberto",
        setup_sql=(
            _IGIG_ESTEIRA_STAGE, _IGIG_CLIENTE,
            f"INSERT INTO {_IGIG_SCHEMA}.pauta (org_id, cliente_id, titulo) "
            "VALUES (v_org, v_cliente, 'NOC probe') RETURNING id INTO v_pauta;",
            f"INSERT INTO {_IGIG_SCHEMA}.tarefa (org_id, pauta_id, titulo, etapa_id) "
            "VALUES (v_org, v_pauta, 'NOC probe', v_stage) RETURNING id INTO v_tarefa;",
            f"INSERT INTO {_IGIG_SCHEMA}.apontamento (org_id, tarefa_id, usuario_id) "
            "VALUES (v_org, v_tarefa, v_org);",
        ),
        attack_sql=(
            f"INSERT INTO {_IGIG_SCHEMA}.apontamento (org_id, tarefa_id, usuario_id) "
            "VALUES (v_org, v_tarefa, v_org);"
        ),
        what="a second running timer for one user",
        rationale="Play pauses whatever else was running; two open segments double-count the hours billed as cost.",
        migrations=("006_igig_dominio.sql",),
    ),
    # 023 — Automações v1: the execution log's closed status set (incl. the
    # `executando` claim state) and one execution per (rule, card, entry).
    _igig_probe(
        probe_id="igig.automacao_execucao.status_closed_set",
        guard_name="automacao_execucao_status_check",
        setup_sql=(_IGIG_STAGE, _IGIG_AUTOMACAO),
        attack_sql=(
            f"INSERT INTO {_IGIG_SCHEMA}.automacao_execucao (org_id, automacao_id, entidade_id, status) "
            f"SELECT v_org, a.id, v_org, 'pendente' FROM {_IGIG_SCHEMA}.automacao a WHERE a.org_id = v_org;"
        ),
        what="an automation execution with a status outside the closed set",
        rationale="The Automações log and the engine's claim both key on the status set; an unknown "
                  "status is a row neither the log nor a retry can interpret.",
        migrations=_IGIG_AUTOMACOES_MIGRATIONS,
    ),
    _igig_probe(
        probe_id="igig.automacao_execucao.one_per_entry",
        guard_name="idx_igig_automacao_execucao_entrada",
        setup_sql=(
            _IGIG_STAGE, _IGIG_AUTOMACAO,
            f"INSERT INTO {_IGIG_SCHEMA}.pipeline_movimentos (org_id, pipeline, entidade_id, para_etapa_id) "
            "VALUES (v_org, 'comercial', v_org, v_stage);",
            _IGIG_EXECUCAO_DA_ENTRADA,
        ),
        attack_sql=_IGIG_EXECUCAO_DA_ENTRADA,
        what="a second execution of one automation for the same stage entry",
        rationale="The engine claims (rule, card, entry) before acting; without the unique index a move "
                  "racing the SLA sweep (or a retried request) runs the action — an e-mail, a WhatsApp — twice.",
        migrations=_IGIG_AUTOMACOES_MIGRATIONS,
    ),
    *_igig_card_hub_probes("cliente", (_IGIG_CLIENTE,), "v_cliente"),
    *_igig_card_hub_probes("negocio", (_IGIG_STAGE, _IGIG_LEAD, _IGIG_NEGOCIO), "v_negocio"),
)


# ---------------------------------------------------------------------------
# Registry — core.audit_logs append-only guard (migration 053).
# ---------------------------------------------------------------------------
#
# Fully self-provisioning: `audit_logs.user_id`/`.org_id` are nullable (no
# FK dependency to satisfy), so each probe inserts its own throwaway row —
# no production row is borrowed or touched. The `no_fixture` branch below
# only guards against `public.audit_logs` itself not existing (core's base
# migrations not applied) — a pre-053 database with the table already
# present correctly reports `permitted` (the trigger genuinely doesn't
# exist yet), the real finding, not a skip.

_CORE_AUDIT_LOGS_GUARD = "guard_audit_logs_append_only"
_CORE_AUDIT_LOGS_MIGRATIONS = ("053_audit_trail_expansion.sql",)


def _core_audit_log_probe(*, probe_id: str, op_sql: str, what: str) -> GuardProbe:
    fragment_lit = _sql_lit("audit_logs_append_only")
    what_lit = _sql_lit(what)
    sql = _do_block(f"""
DECLARE
  v_id uuid;
BEGIN
  IF to_regclass('public.audit_logs') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: public.audit_logs does not exist (core base migrations not applied)';
  END IF;
  BEGIN
    INSERT INTO public.audit_logs (action, resource_type, resource_id)
    VALUES ('noc_probe', 'noc_probe', 'noc-probe')
    RETURNING id INTO v_id;
{op_sql}
    RAISE EXCEPTION 'NOC_PROBE:permitted: {what_lit} succeeded — the append-only guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{fragment_lit}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
""")
    return GuardProbe(
        id=probe_id,
        product="core",
        schema="public",
        guard_name=_CORE_AUDIT_LOGS_GUARD,
        kind="write_refusal",
        migrations=_CORE_AUDIT_LOGS_MIGRATIONS,
        sql=sql,
        rationale=(
            "audit_logs is the platform action-history trail (migration 053, "
            "owner directive 2026-09-23) — a rewritable or deletable row "
            "proves nothing happened the way the trail says it did. UPDATE is "
            "refused unconditionally; DELETE is refused outside "
            "`public.purge_expired_audit_logs()`, the only sanctioned "
            "(400-day) retention door."
        ),
    )


_CORE_AUDIT_LOGS_PROBES: tuple[GuardProbe, ...] = (
    _core_audit_log_probe(
        probe_id="audit_logs.update_refused",
        op_sql="    UPDATE public.audit_logs SET action = 'tampered' WHERE id = v_id;",
        what="UPDATE of an audit_logs row",
    ),
    _core_audit_log_probe(
        probe_id="audit_logs.delete_refused_outside_purge",
        op_sql="    DELETE FROM public.audit_logs WHERE id = v_id;",
        what="DELETE of an audit_logs row outside purge_expired_audit_logs",
    ),
)


# ---------------------------------------------------------------------------
# Registry — core owner-notice recipient events append-only guard (migration 118).
# ---------------------------------------------------------------------------
#
# Self-provisioning: `recipient_id` has no FK (a removed recipient keeps its
# history), so each probe inserts its own throwaway event inside the
# rollback-only wrapper.

_OWNER_RECIPIENT_EVENTS_GUARD = "notification_owner_recipient_events_append_only"


def _owner_recipient_events_probe(*, probe_id: str, op_sql: str, what: str) -> GuardProbe:
    fragment_lit = _sql_lit("notification_owner_recipient_events is append-only")
    what_lit = _sql_lit(what)
    sql = _do_block(f"""
DECLARE
  v_id bigint;
BEGIN
  IF to_regclass('public.notification_owner_recipient_events') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: public.notification_owner_recipient_events does not exist (core 118 not applied)';
  END IF;
  BEGIN
    INSERT INTO public.notification_owner_recipient_events (recipient_id, evento, ator)
    VALUES (gen_random_uuid(), 'adicionado', gen_random_uuid())
    RETURNING id INTO v_id;
{op_sql}
    RAISE EXCEPTION 'NOC_PROBE:permitted: {what_lit} succeeded — the append-only guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{fragment_lit}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
""")
    return GuardProbe(
        id=probe_id,
        product="core",
        schema="public",
        guard_name=_OWNER_RECIPIENT_EVENTS_GUARD,
        kind="write_refusal",
        migrations=("118_notification_owner_recipients.sql",),
        sql=sql,
        rationale=(
            "The recipient events are the who/when history of the numbers that receive the owner's WhatsApp "
            "notices; a rewritable or deletable event would let a change to that list leave no trace."
        ),
    )


def _owner_recipient_probe(*, probe_id: str, guard_name: str, setup_sql: str, op_sql: str, fragment: str,
                           what: str, rationale: str,
                           migrations: tuple[str, ...] = ("118_notification_owner_recipients.sql",)) -> GuardProbe:
    """Probe on the recipients/events pair: `setup_sql` runs as the probe owner, `op_sql` is the refused operation."""
    fragment_lit = _sql_lit(fragment)
    what_lit = _sql_lit(what)
    sql = _do_block(f"""
DECLARE
  v_id uuid;
  v_ev bigint;
BEGIN
  IF to_regclass('public.notification_owner_recipient_events') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: public.notification_owner_recipient_events does not exist (core 118 not applied)';
  END IF;
  BEGIN
{setup_sql}
{op_sql}
    RAISE EXCEPTION 'NOC_PROBE:permitted: {what_lit} succeeded — the guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{fragment_lit}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
""")
    return GuardProbe(
        id=probe_id, product="core", schema="public", guard_name=guard_name, kind="write_refusal",
        migrations=migrations, sql=sql, rationale=rationale,
    )


_OWNER_RECIPIENT_FIXTURE = """    INSERT INTO public.notification_owner_recipients (numero, alterado_por, alterado_em)
    VALUES ('+5500000000001', gen_random_uuid(), now())
    RETURNING id INTO v_id;"""

# ---------------------------------------------------------------------------
# Registry — agents.eval_loop_eventos append-only guard (agents migration 088).
# ---------------------------------------------------------------------------
#
# The loop's lifecycle events (who/when/what of every round and every driver decision). Self-provisioning like every agents
# probe: a fresh org, a probe agent, a probe loop and one event are created inside the rolled-back transaction -- nothing real
# is borrowed. Own group (like 086's/087's): proven on the real chain in test_agents_camadas_probes_on_replay.py.

_AGENTS_EVAL_LOOP_EVENTOS_GUARD = "eval_loop_eventos_append_only"
_EVAL_EVENTOS_MIGS = (_m("031"), "076_eval_loops.sql", "088_eval_erro_e_loop_driver.sql")
_EVAL_EVENTOS_SETUP = "\n    ".join((
    _JV2_AGENT,
    _loop_insert("ativo", "NULL", "NULL")[:-1] + " RETURNING id INTO v_pv;",
    f"INSERT INTO {_JV2}.eval_loop_eventos (org_id, loop_id, evento) VALUES (v_org, v_pv, 'loop_iniciado');",
))
_EVAL_EVENTOS_RATIONALE = (
    "The loop events are the measurement trail of the eval pipeline (what each round and each driver decision did, and "
    "when); a rewritable or deletable event would let a loop's history say something that did not happen."
)

_AGENTS_EVAL_LOOP_EVENTOS_PROBES: tuple[GuardProbe, ...] = (
    _julia_v2_probe(
        probe_id="agents.eval_loop_eventos.update_refused", guard_name=_AGENTS_EVAL_LOOP_EVENTOS_GUARD,
        migrations=_EVAL_EVENTOS_MIGS, setup=_EVAL_EVENTOS_SETUP,
        attack=f"UPDATE {_JV2}.eval_loop_eventos SET evento = 'loop_parado' WHERE loop_id = v_pv;",
        fragments=("eval_loop_eventos is append-only",), what="UPDATE of an eval_loop_eventos row",
        rationale=_EVAL_EVENTOS_RATIONALE,
    ),
    _julia_v2_probe(
        probe_id="agents.eval_loop_eventos.delete_refused", guard_name=_AGENTS_EVAL_LOOP_EVENTOS_GUARD,
        migrations=_EVAL_EVENTOS_MIGS, setup=_EVAL_EVENTOS_SETUP,
        attack=f"DELETE FROM {_JV2}.eval_loop_eventos WHERE loop_id = v_pv;",
        fragments=("eval_loop_eventos is append-only",), what="DELETE of an eval_loop_eventos row",
        rationale=_EVAL_EVENTOS_RATIONALE,
    ),
)


# ---------------------------------------------------------------------------
# Registry — agents.eval_loop_eventos refine events (agents migration 092).
# ---------------------------------------------------------------------------
#
# The eval-loop refine step: the events CHECK was widened with the three refine events (a vocabulary the code writes, so an
# unknown event must still be refused) and a partial UNIQUE index allows ONE refine decision per (loop, base round) -- the
# race backstop that rolls back a second driver's whole transaction (draft write included). Same self-provisioning as the 088
# probes; own group, proven on the real chain in test_agents_camadas_probes_on_replay.py.

_AGENTS_EVAL_LOOP_REFINO_CHECK_GUARD = "eval_loop_eventos_evento_check"
_AGENTS_EVAL_LOOP_REFINO_UNIQUE_GUARD = "uq_agents_eval_loop_eventos_refino_por_rodada"
_EVAL_REFINO_MIGS = (*_EVAL_EVENTOS_MIGS, "092_eval_loop_refino.sql")
_EVAL_REFINO_SETUP = (
    _EVAL_EVENTOS_SETUP
    + f"\n    INSERT INTO {_JV2}.eval_loop_eventos (org_id, loop_id, rodada_seq, evento) "
    "VALUES (v_org, v_pv, 1, 'refinamento_proposto');"
)

_AGENTS_EVAL_LOOP_REFINO_PROBES: tuple[GuardProbe, ...] = (
    _julia_v2_probe(
        probe_id="agents.eval_loop_eventos.evento_desconhecido_refused", guard_name=_AGENTS_EVAL_LOOP_REFINO_CHECK_GUARD,
        migrations=_EVAL_REFINO_MIGS, setup=_EVAL_EVENTOS_SETUP,
        attack=f"INSERT INTO {_JV2}.eval_loop_eventos (org_id, loop_id, evento) VALUES (v_org, v_pv, 'evento_que_nao_existe');",
        fragments=("eval_loop_eventos_evento_check",), what="INSERT of an eval_loop_eventos row with an unknown event",
        rationale=(
            "The loop events are a closed vocabulary the driver, the service and the refine step write; an event outside it "
            "would be a measurement the dashboards and the loop state cannot interpret."
        ),
    ),
    _julia_v2_probe(
        probe_id="agents.eval_loop_eventos.refino_duplicado_refused", guard_name=_AGENTS_EVAL_LOOP_REFINO_UNIQUE_GUARD,
        migrations=_EVAL_REFINO_MIGS, setup=_EVAL_REFINO_SETUP,
        attack=(
            f"INSERT INTO {_JV2}.eval_loop_eventos (org_id, loop_id, rodada_seq, evento) "
            "VALUES (v_org, v_pv, 1, 'refinamento_recusado');"
        ),
        fragments=("uq_agents_eval_loop_eventos_refino_por_rodada",),
        what="a second refine decision for the same loop and base round",
        rationale=(
            "One refine decision per base round: two drivers racing for the same round must not both write a draft edit and "
            "spend the budget; the loser's whole transaction (draft write included) rolls back on this index."
        ),
    ),
)


# ---------------------------------------------------------------------------
# Registry — agents eval-loop refine hardening (agents migration 093, red-team 2026-11-19).
# ---------------------------------------------------------------------------
#
# 093 re-creates `agents.aplicar_refinamento_loop` with the checks the DATABASE makes by itself (whatever the app sends): the version is
# the loop agent's own, the row is not protective, the agent is not a base layer, at most 3 edits per loop / 1 per row; and adds the
# `refinamento_sem_edicao` / `refinamento_revisado` events (one decision per base round incl. "no edit"; one review per round).
# Same self-provisioning as the 088 / 092 probes; own group, proven on the real chain in test_agents_camadas_probes_on_replay.py.
# The RPC is called through `"agents".fn(...)` -- quoted on purpose: `_julia_v2_probe` pre-checks every `agents.<name>` it finds in the
# SQL as a TABLE (`to_regclass`), and a function name there would read as a missing fixture.
#
# NOC-REMEDIATE[eval-refino-camada-base-probe]: the `camada_base` refusal (the parent of another agent) has no
# probe yet -- it needs the borrowed platform org + a template chain (073 triggers) inside the rolled-back transaction; the app-level
# pins (tests/studio/ev/test_eval_loop_refino_endurecimento.py) and the Fake store mirror it meanwhile -- 2026-11-19

_EVAL_REFINO_HARD_MIGS = (*_EVAL_REFINO_MIGS, "093_eval_loop_refino_endurecimento.sql")
_EVAL_REFINO_LOOP_SETUP = "\n    ".join((
    _JV2_AGENT,
    _loop_insert("ativo", "NULL", "NULL")[:-1] + " RETURNING id INTO v_pv;",
    _JV2_VERSION,
))
_EVAL_REFINO_RPC = (
    "PERFORM \"agents\".aplicar_refinamento_loop(v_org, v_pv, 1, 'refinamento_proposto', '{}'::jsonb, 0, v_version, "
    "'%s', '%s', 'antes', 'depois', 'H');"
)
_EVAL_REFINO_REVISADO_SETUP = (
    _EVAL_EVENTOS_SETUP
    + f"\n    INSERT INTO {_JV2}.eval_loop_eventos (org_id, loop_id, rodada_seq, evento) "
    "VALUES (v_org, v_pv, 1, 'refinamento_proposto');"
    + f"\n    INSERT INTO {_JV2}.eval_loop_eventos (org_id, loop_id, rodada_seq, evento) "
    "VALUES (v_org, v_pv, 1, 'refinamento_revisado');"
)

_AGENTS_EVAL_LOOP_REFINO_ENDURECIMENTO_PROBES: tuple[GuardProbe, ...] = (
    _julia_v2_probe(
        probe_id="agents.eval_loop_refino.linha_protegida_refused", guard_name="aplicar_refinamento_loop_linha_protegida",
        migrations=_EVAL_REFINO_HARD_MIGS, setup=_EVAL_REFINO_LOOP_SETUP, attack=_EVAL_REFINO_RPC % ("secao", "seguranca"),
        fragments=("linha_protegida",), what="a refine edit of a protective section (seguranca)",
        rationale=(
            "The refine step writes a prompt the leads' answers come from; the opt-out / security / hand-off / privacy / honesty rows "
            "are the platform's obligations toward the lead and are never edited automatically. The RPC refuses them by itself, "
            "whatever the app sends."
        ),
    ),
    _julia_v2_probe(
        probe_id="agents.eval_loop_refino.ferramenta_protegida_refused", guard_name="aplicar_refinamento_loop_ferramenta_protegida",
        migrations=_EVAL_REFINO_HARD_MIGS, setup=_EVAL_REFINO_LOOP_SETUP, attack=_EVAL_REFINO_RPC % ("ferramenta", "handoff"),
        fragments=("linha_protegida",), what="a refine edit of the hand-off tool description",
        rationale=(
            "The hand-off / stop / consent tools carry what the agent promises the lead it will do; rewriting their description "
            "changes when the agent hands a conversation to a person."
        ),
    ),
    _julia_v2_probe(
        probe_id="agents.eval_loop_refino.versao_de_outro_agente_refused", guard_name="aplicar_refinamento_loop_versao_do_agente",
        migrations=_EVAL_REFINO_HARD_MIGS,
        setup="\n    ".join((
            _JV2_AGENT, _JV2_AGENT2,
            _loop_insert("ativo", "NULL", "NULL")[:-1] + " RETURNING id INTO v_pv;",
            f"INSERT INTO {_JV2}.agent_versions (org_id, agent_id, versao, status, model, effort, created_by) "
            "VALUES (v_org, v_agent2, 1, 'rascunho', 'claude-opus-5', 'high', v_org) RETURNING id INTO v_version;",
        )),
        attack=_EVAL_REFINO_RPC % ("secao", "tom"),
        fragments=("versao_de_outro_agente",), what="a refine edit into the draft of ANOTHER agent",
        rationale=(
            "A loop refines its own agent; a version of another agent must never receive its edit, however the ids reached the call."
        ),
    ),
    _julia_v2_probe(
        probe_id="agents.eval_loop_eventos.revisao_duplicada_refused", guard_name="uq_agents_eval_loop_eventos_revisao_por_rodada",
        migrations=_EVAL_REFINO_HARD_MIGS, setup=_EVAL_REFINO_REVISADO_SETUP,
        attack=(
            f"INSERT INTO {_JV2}.eval_loop_eventos (org_id, loop_id, rodada_seq, evento) "
            "VALUES (v_org, v_pv, 1, 'refinamento_revisado');"
        ),
        fragments=("uq_agents_eval_loop_eventos_revisao_por_rodada",), what="a second human review of the same refine edit",
        rationale=(
            "One review per edit: the review is the gate to publish, and two racing reviews (accept / revert) must not both write; "
            "the loser's whole transaction (the row restore included) rolls back on this index."
        ),
    ),
    _julia_v2_probe(
        probe_id="agents.eval_loop_eventos.sem_edicao_duplicado_refused", guard_name="uq_agents_eval_loop_eventos_refino_por_rodada",
        migrations=_EVAL_REFINO_HARD_MIGS, setup=_EVAL_REFINO_SETUP,
        attack=(
            f"INSERT INTO {_JV2}.eval_loop_eventos (org_id, loop_id, rodada_seq, evento) "
            "VALUES (v_org, v_pv, 1, 'refinamento_sem_edicao');"
        ),
        fragments=("uq_agents_eval_loop_eventos_refino_por_rodada",),
        what="a 'no edit' decision for a round that already has a refine decision",
        rationale=(
            "One refine decision per base round, 'no edit' included: a racing second driver must not record a different outcome "
            "for the same round."
        ),
    ),
)


# ---------------------------------------------------------------------------
# Registry — agents.sw_canal_eventos append-only guard (agents migration 090).
# ---------------------------------------------------------------------------
#
# The onboarding channel's measurement trail (provisioning, rotation, connection tests, apply calls). Self-contained: the
# table has no foreign key, so one event row is inserted inside the rolled-back transaction. Own group, proven on the real
# chain in test_agents_camadas_probes_on_replay.py.

_AGENTS_SW_CANAL_EVENTOS_GUARD = "sw_canal_eventos_append_only"
_SW_CANAL_EVENTOS_MIGS = ("090_sw_canal_eventos.sql",)
_SW_CANAL_EVENTOS_SETUP = f"INSERT INTO {_JV2}.sw_canal_eventos (evento, ok) VALUES ('sw_canal_conexao_testada', true);"
_SW_CANAL_EVENTOS_RATIONALE = (
    "The channel events are the measurement trail of the credential agents uses to write into social-wiring (when it was "
    "provisioned, rotated, tested, and why a call failed); a rewritable or deletable event would let the owner's "
    "'Conexão com o Social Wiring' card say something that did not happen."
)

_AGENTS_SW_CANAL_EVENTOS_PROBES: tuple[GuardProbe, ...] = (
    _julia_v2_probe(
        probe_id="agents.sw_canal_eventos.update_refused", guard_name=_AGENTS_SW_CANAL_EVENTOS_GUARD,
        migrations=_SW_CANAL_EVENTOS_MIGS, setup=_SW_CANAL_EVENTOS_SETUP,
        attack=f"UPDATE {_JV2}.sw_canal_eventos SET ok = false WHERE evento = 'sw_canal_conexao_testada';",
        fragments=("sw_canal_eventos is append-only",), what="UPDATE of an sw_canal_eventos row",
        rationale=_SW_CANAL_EVENTOS_RATIONALE,
    ),
    _julia_v2_probe(
        probe_id="agents.sw_canal_eventos.delete_refused", guard_name=_AGENTS_SW_CANAL_EVENTOS_GUARD,
        migrations=_SW_CANAL_EVENTOS_MIGS, setup=_SW_CANAL_EVENTOS_SETUP,
        attack=f"DELETE FROM {_JV2}.sw_canal_eventos WHERE evento = 'sw_canal_conexao_testada';",
        fragments=("sw_canal_eventos is append-only",), what="DELETE of an sw_canal_eventos row",
        rationale=_SW_CANAL_EVENTOS_RATIONALE,
    ),
)


# Core migration 125 (2026-11-30): audiences on the catalog + per-audience channels on the shared recipient list.
_M125 = ("117_notification_catalog.sql", "118_notification_owner_recipients.sql",
         "125_notification_audiences_channels.sql")
_INS_RECIPIENT = ("    INSERT INTO public.notification_owner_recipients (numero, email, canais_cliente, canais_interno, "
                  "alterado_por, alterado_em)\n    VALUES ({numero}, {email}, {cliente}, {interno}, gen_random_uuid(), now())"
                  " RETURNING id INTO v_id;")


def _m125_insert(*, numero: str = "'+5500000000001'", email: str = "NULL", cliente: str = "ARRAY[]::TEXT[]",
                 interno: str = "ARRAY[]::TEXT[]") -> str:
    return _INS_RECIPIENT.format(numero=numero, email=email, cliente=cliente, interno=interno)


def _m125_probe(*, probe_id: str, guard_name: str, op_sql: str, what: str, rationale: str,
                setup_sql: str = "    NULL;") -> GuardProbe:
    return _owner_recipient_probe(probe_id=probe_id, guard_name=guard_name, setup_sql=setup_sql, op_sql=op_sql,
                                  fragment=guard_name, what=what, rationale=rationale, migrations=_M125)


_NOTIF_AUDIENCE_PROBES: tuple[GuardProbe, ...] = (
    _m125_probe(
        probe_id="notification_kinds.audiencia_unknown_refused", guard_name="notification_kinds_audiencia_check",
        op_sql=("    INSERT INTO public.notification_kinds (product, kind, titulo, descricao, gatilho, audiencia)\n"
                "    VALUES ('noc_probe', 'noc_probe', 't', 'd', 'g', 'todos');"),
        what="a kind declared for an audience that does not exist",
        rationale="The audience decides whether a notice may ever go by WhatsApp; an unknown one would route nowhere.",
    ),
    _m125_probe(
        probe_id="notification_owner_recipients.email_malformed_refused",
        guard_name="notification_owner_recipients_email_check",
        op_sql=_m125_insert(email="'Not An Email'"),
        what="a recipient e-mail that is not a lower-case address",
        rationale="The no-reply sender would fail on it, silently losing the internal notices for that person.",
    ),
    _m125_probe(
        probe_id="notification_owner_recipients.no_contact_refused",
        guard_name="notification_owner_recipients_contato_check",
        op_sql=_m125_insert(numero="NULL"),
        what="a recipient with neither WhatsApp nor e-mail",
        rationale="A person with no address receives nothing while the page shows them as a recipient.",
    ),
    _m125_probe(
        probe_id="notification_owner_recipients.unknown_client_channel_refused",
        guard_name="notification_owner_recipients_canais_cliente_check",
        op_sql=_m125_insert(cliente="ARRAY['sms']::TEXT[]"),
        what="a client-notice channel outside whatsapp/email",
        rationale="An unknown channel would be stored as chosen and never delivered.",
    ),
    _m125_probe(
        probe_id="notification_owner_recipients.internal_whatsapp_refused",
        guard_name="notification_owner_recipients_canais_interno_check",
        op_sql=_m125_insert(interno="ARRAY['whatsapp']::TEXT[]"),
        what="internal (NoctusAI) notices by WhatsApp",
        rationale="Owner rule 2026-11-30: internal notices never go by WhatsApp, not even to the owner.",
    ),
    _m125_probe(
        probe_id="notification_owner_recipients.duplicate_email_refused",
        guard_name="notification_owner_recipients_email_key",
        setup_sql=_m125_insert(email="'noc-probe@example.test'"),
        op_sql=_m125_insert(numero="'+5500000000002'", email="'noc-probe@example.test'"),
        what="the same e-mail on two recipients",
        rationale="Two rows for one mailbox would double every e-mail and split its channel choices.",
    ),
    _m125_probe(
        probe_id="notification_owner_recipient_events.unknown_event_refused",
        guard_name="notification_owner_recipient_events_evento_check",
        setup_sql=_m125_insert(),
        op_sql=("    INSERT INTO public.notification_owner_recipient_events (recipient_id, evento, ator)\n"
                "    VALUES (v_id, 'noc_bogus', gen_random_uuid());"),
        what="an owner-recipient event of an unknown kind",
        rationale="The event enum is what the history can say; an unknown event is unreadable history.",
    ),
    _m125_probe(
        probe_id="notification_owner_recipient_events.channels_event_without_audience_refused",
        guard_name="notification_owner_recipient_events_audiencia_check",
        setup_sql=_m125_insert(),
        op_sql=("    INSERT INTO public.notification_owner_recipient_events (recipient_id, evento, ator)\n"
                "    VALUES (v_id, 'canais_alterados', gen_random_uuid());"),
        what="a channel-change event that does not say which audience changed to what",
        rationale="A channel change without the audience and the new channels cannot answer who received what, when.",
    ),
    _m125_probe(
        probe_id="notification_owner_recipient_events.kind_event_without_kind_refused",
        guard_name="notification_owner_recipient_events_tipo_check",
        setup_sql=_m125_insert(),
        op_sql=("    INSERT INTO public.notification_owner_recipient_events (recipient_id, evento, ator, canais)\n"
                "    VALUES (v_id, 'canais_tipo_alterados', gen_random_uuid(), ARRAY['email']::TEXT[]);"),
        what="a per-kind channel event that does not name the product and kind",
        rationale="A per-kind change that does not say which kind cannot answer who received what, when.",
    ),
    _m125_probe(
        probe_id="notification_recipient_kind_canais.internal_kind_whatsapp_refused",
        guard_name="notification_recipient_kind_canais_guard",
        setup_sql=(_m125_insert() + "\n"
                   "    INSERT INTO public.notification_kinds (product, kind, titulo, descricao, gatilho, canais, audiencia)\n"
                   "    VALUES ('noc_probe', 'noc_probe_interno', 't', 'd', 'g', ARRAY['email']::TEXT[], 'interno');"),
        op_sql=("    INSERT INTO public.notification_recipient_kind_canais (recipient_id, product, kind, canais, alterado_por)\n"
                "    VALUES (v_id, 'noc_probe', 'noc_probe_interno', ARRAY['whatsapp']::TEXT[], gen_random_uuid());"),
        what="an internal (NoctusAI) kind chosen for WhatsApp on one recipient",
        rationale="Owner rule 2026-11-30: internal notices never go by WhatsApp, not even per kind, not even to the owner.",
    ),
    _m125_probe(
        probe_id="notification_recipient_kind_canais.unknown_channel_refused",
        guard_name="notification_recipient_kind_canais_canais_check",
        setup_sql=(_m125_insert() + "\n"
                   "    INSERT INTO public.notification_kinds (product, kind, titulo, descricao, gatilho, canais, audiencia)\n"
                   "    VALUES ('noc_probe', 'noc_probe_x', 't', 'd', 'g', ARRAY['whatsapp']::TEXT[], 'cliente');"),
        op_sql=("    INSERT INTO public.notification_recipient_kind_canais (recipient_id, product, kind, canais, alterado_por)\n"
                "    VALUES (v_id, 'noc_probe', 'noc_probe_x', ARRAY['sms']::TEXT[], gen_random_uuid());"),
        what="a per-kind choice of a channel outside whatsapp/email",
        rationale="An unknown channel would be stored as chosen and never delivered.",
    ),
    _m125_probe(
        probe_id="notification_recipient_kind_canais.duplicate_choice_refused",
        guard_name="notification_recipient_kind_canais_key",
        setup_sql=(_m125_insert() + "\n"
                   "    INSERT INTO public.notification_kinds (product, kind, titulo, descricao, gatilho, canais, audiencia)\n"
                   "    VALUES ('noc_probe', 'noc_probe_dup', 't', 'd', 'g', ARRAY['whatsapp']::TEXT[], 'cliente');\n"
                   "    INSERT INTO public.notification_recipient_kind_canais (recipient_id, product, kind, canais, alterado_por)\n"
                   "    VALUES (v_id, 'noc_probe', 'noc_probe_dup', ARRAY['whatsapp']::TEXT[], gen_random_uuid());"),
        op_sql=("    INSERT INTO public.notification_recipient_kind_canais (recipient_id, product, kind, canais, alterado_por)\n"
                "    VALUES (v_id, 'noc_probe', 'noc_probe_dup', ARRAY['email']::TEXT[], gen_random_uuid());"),
        what="two per-kind choices for the same person and kind",
        rationale="Two rows for one person x kind would make what they receive depend on read order.",
    ),
    _m125_probe(
        probe_id="notification_recipient_kind_canais.unknown_kind_refused",
        guard_name="notification_recipient_kind_canais_guard",
        setup_sql=_m125_insert(),
        op_sql=("    INSERT INTO public.notification_recipient_kind_canais (recipient_id, product, kind, canais, alterado_por)\n"
                "    VALUES (v_id, 'noc_probe', 'noc_probe_inexistente', ARRAY['email']::TEXT[], gen_random_uuid());"),
        what="a per-kind choice for a kind no product declared",
        rationale="A choice for a kind that does not exist can never apply and hides a typo in the kind key.",
    ),
    _m125_probe(
        probe_id="notification_recipient_kind_canais.plain_delete_refused",
        guard_name="notification_recipient_kind_canais_record_event",
        setup_sql=(_m125_insert() + "\n"
                   "    INSERT INTO public.notification_kinds (product, kind, titulo, descricao, gatilho, canais, audiencia)\n"
                   "    VALUES ('noc_probe', 'noc_probe_cliente', 't', 'd', 'g', ARRAY['whatsapp']::TEXT[], 'cliente');\n"
                   "    INSERT INTO public.notification_recipient_kind_canais (recipient_id, product, kind, canais, alterado_por)\n"
                   "    VALUES (v_id, 'noc_probe', 'noc_probe_cliente', ARRAY['whatsapp']::TEXT[], gen_random_uuid());\n"
                   "    PERFORM set_config('noc.ator', '', true);"),
        op_sql="    DELETE FROM public.notification_recipient_kind_canais WHERE recipient_id = v_id;",
        what="clearing a per-kind choice without naming the admin",
        rationale="Going back to the default changes who receives what; without the actor it is an unattributed change.",
    ),
)


_OWNER_RECIPIENT_EVENTS_PROBES: tuple[GuardProbe, ...] = (
    _owner_recipient_events_probe(
        probe_id="notification_owner_recipient_events.update_refused",
        op_sql="    UPDATE public.notification_owner_recipient_events SET evento = 'removido' WHERE id = v_id;",
        what="UPDATE of an owner-recipient event",
    ),
    _owner_recipient_events_probe(
        probe_id="notification_owner_recipient_events.delete_refused",
        op_sql="    DELETE FROM public.notification_owner_recipient_events WHERE id = v_id;",
        what="DELETE of an owner-recipient event",
    ),
    _owner_recipient_probe(
        probe_id="notification_owner_recipients.numero_update_refused",
        guard_name="notification_owner_recipients_touch",
        setup_sql=_OWNER_RECIPIENT_FIXTURE,
        op_sql="    UPDATE public.notification_owner_recipients SET numero = '+5500000000002' WHERE id = v_id;",
        fragment="numero is immutable",
        what="changing a recipient's number in place",
        rationale=(
            "The number is who receives the owner's notices; swapping it in place would redirect them with no "
            "event (the trigger only sees ativo/nome). Remove and re-add leaves an adicionado/removido trail."
        ),
    ),
    _owner_recipient_probe(
        probe_id="notification_owner_recipients.plain_delete_refused",
        guard_name="notification_owner_recipients_record_event",
        setup_sql=_OWNER_RECIPIENT_FIXTURE,
        op_sql="    DELETE FROM public.notification_owner_recipients WHERE id = v_id;",
        fragment="only allowed through remover_destinatario_dono",
        what="a plain DELETE of a recipient (outside the removal RPC)",
        rationale="A delete without the RPC has no attributable actor and would blame the last editor.",
    ),
    _owner_recipient_probe(
        probe_id="notification_owner_recipients.unstamped_update_refused",
        guard_name="notification_owner_recipients_touch",
        setup_sql=_OWNER_RECIPIENT_FIXTURE,
        op_sql="    UPDATE public.notification_owner_recipients SET ativo = false WHERE id = v_id;",
        fragment="must restamp alterado_em",
        what="an UPDATE that does not restamp the actor",
        rationale="An update that keeps the old alterado_por/alterado_em would record the previous admin as its author.",
    ),
    _owner_recipient_probe(
        probe_id="notification_owner_recipients.truncate_refused",
        guard_name="notification_owner_recipients_touch",
        setup_sql="    NULL;",
        # CASCADE: since core 125 a per-kind table references the recipients, so a bare TRUNCATE dies on the FK
        # before the guard (an ambiguous refusal). CASCADE reaches the statement trigger, which is what this proves.
        op_sql="    TRUNCATE public.notification_owner_recipients CASCADE;",
        fragment="is append-only",
        what="TRUNCATE of the owner-notice recipients",
        rationale="TRUNCATE skips row triggers: wiping the recipients would leave no removido events at all.",
    ),
    _owner_recipient_probe(
        probe_id="notification_owner_recipient_events.truncate_refused",
        guard_name=_OWNER_RECIPIENT_EVENTS_GUARD,
        setup_sql="    NULL;",
        op_sql="    TRUNCATE public.notification_owner_recipient_events;",
        fragment="is append-only",
        what="TRUNCATE of the owner-recipient events",
        rationale="TRUNCATE skips row-level triggers, so the append-only history needs its own statement trigger.",
    ),
    _owner_recipient_probe(
        probe_id="notification_owner_recipient_events.direct_insert_refused",
        guard_name="notification_owner_recipient_events_definer_only",
        setup_sql="    SET LOCAL ROLE service_role;",
        op_sql=("    INSERT INTO public.notification_owner_recipient_events (recipient_id, evento, ator)\n"
                "    VALUES (gen_random_uuid(), 'adicionado', gen_random_uuid());"),
        fragment="permission denied",
        what="service_role inserting a forged owner-recipient event",
        rationale=(
            "service_role holds SELECT only on the events; only the SECURITY DEFINER trigger function writes, "
            "so every event comes from a real change and cannot be forged by any product container."
        ),
    ),
)


# ---------------------------------------------------------------------------
# Registry — public.ai_usage append-only guard (core migration 091, D25).
# ---------------------------------------------------------------------------
#
# Self-provisioning: org_id/user_id are nullable, so each probe inserts its
# own throwaway row inside the rollback-only wrapper. The ONE allowed write
# (charged_credits NULL -> value, the wallet's debit stamp) is exercised as
# setup in the re-stamp probe; the refusal under test is the SECOND stamp.

_CORE_AI_USAGE_GUARD = "guard_ai_usage_append_only"
_CORE_AI_USAGE_MIGRATIONS = ("091_ai_usage.sql",)


def _core_ai_usage_probe(*, probe_id: str, op_sql: str, what: str) -> GuardProbe:
    fragment_lit = _sql_lit("ai_usage_append_only")
    what_lit = _sql_lit(what)
    sql = _do_block(f"""
DECLARE
  v_id bigint;
BEGIN
  IF to_regclass('public.ai_usage') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: public.ai_usage does not exist (core migration 091 not applied)';
  END IF;
  BEGIN
    INSERT INTO public.ai_usage (product, provider, model, operation, fx_rate, price_version)
    VALUES ('noc-probe', 'noc-probe', 'noc-probe', 'chat', 5, 'noc-probe')
    RETURNING id INTO v_id;
{op_sql}
    RAISE EXCEPTION 'NOC_PROBE:permitted: {what_lit} succeeded — the append-only guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{fragment_lit}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
""")
    return GuardProbe(
        id=probe_id,
        product="core",
        schema="public",
        guard_name=_CORE_AI_USAGE_GUARD,
        kind="write_refusal",
        migrations=_CORE_AI_USAGE_MIGRATIONS,
        sql=sql,
        rationale=(
            "ai_usage is the central LLM billing ledger (D25) — every per-org / "
            "per-product charge is derived from it. A rewritable or deletable "
            "row is a rewritable bill. UPDATE / DELETE are refused for every "
            "role except the wallet's single charged_credits NULL -> value stamp."
        ),
    )


_CORE_AI_USAGE_PROBES: tuple[GuardProbe, ...] = (
    _core_ai_usage_probe(
        probe_id="ai_usage.update_refused",
        op_sql="    UPDATE public.ai_usage SET model = 'tampered' WHERE id = v_id;",
        what="UPDATE of an ai_usage row",
    ),
    _core_ai_usage_probe(
        probe_id="ai_usage.delete_refused",
        op_sql="    DELETE FROM public.ai_usage WHERE id = v_id;",
        what="DELETE of an ai_usage row",
    ),
    _core_ai_usage_probe(
        probe_id="ai_usage.charged_credits_restamp_refused",
        op_sql=(
            "    UPDATE public.ai_usage SET charged_credits = 1 WHERE id = v_id;\n"
            "    UPDATE public.ai_usage SET charged_credits = 2 WHERE id = v_id;"
        ),
        what="a second charged_credits stamp on an ai_usage row",
    ),
)


# ---------------------------------------------------------------------------
# Registry -- NoctusAI's own funnel (core migration 107): the seed pipeline organ's two guards on
# `public.pipeline_stages` / `public.pipeline_movimentos`. Self-provisioning: a fresh org id, throwaway rows
# inside the rollback-only wrapper (no FK on `org_id`, `entidade_id` is deliberately not an FK).
# ---------------------------------------------------------------------------

_CORE_FUNNEL_MIGRATIONS = ("107_noc_funnel.sql",)


def _core_funnel_stage_role_probe() -> GuardProbe:
    return _fresh_org_write_refusal_probe(
        product="core", schema="public", exists_table="pipeline_stages", exists_migration="107",
        declare_vars=(), probe_id="core.pipeline_stages.one_stage_per_role", guard_name="uq_pipeline_stages_papel",
        setup_sql=(
            "INSERT INTO public.pipeline_stages (org_id, pipeline, slug, label, papel) "
            "VALUES (v_org, 'noc_probe', 'noc_a', 'A', 'qualificado');",
        ),
        attack_sql=(
            "INSERT INTO public.pipeline_stages (org_id, pipeline, slug, label, papel) "
            "VALUES (v_org, 'noc_probe', 'noc_b', 'B', 'qualificado');"
        ),
        what="a second stage with the same role on one funnel",
        rationale=(
            "Stage gates key on `papel`; two stages with one role make the gate pick one arbitrarily, "
            "and a rename-proof rule would depend on read order."
        ),
        migrations=_CORE_FUNNEL_MIGRATIONS,
    )


def _core_funnel_history_probe(*, probe_id: str, op_sql: str, what: str) -> GuardProbe:
    fragment_lit = _sql_lit("pipeline_movimentos is append-only")
    what_lit = _sql_lit(what)
    sql = _do_block(f"""
DECLARE
  v_id uuid;
BEGIN
  IF to_regclass('public.pipeline_movimentos') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: public.pipeline_movimentos does not exist (core migration 107 not applied)';
  END IF;
  BEGIN
    INSERT INTO public.pipeline_movimentos (org_id, pipeline, entidade_id)
    VALUES (gen_random_uuid(), 'noc_probe', gen_random_uuid())
    RETURNING id INTO v_id;
{op_sql}
    RAISE EXCEPTION 'NOC_PROBE:permitted: {what_lit} succeeded — the append-only guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{fragment_lit}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
""")
    return GuardProbe(
        id=probe_id,
        product="core",
        schema="public",
        guard_name="pipeline_movimentos_append_only",
        kind="write_refusal",
        migrations=_CORE_FUNNEL_MIGRATIONS,
        sql=sql,
        rationale=(
            "pipeline_movimentos is the funnel's stage history ('how long did it sit in Qualificado?'); "
            "a row that can be edited or deleted is not a trail."
        ),
    )


_CORE_FUNNEL_PROBES: tuple[GuardProbe, ...] = (
    _core_funnel_stage_role_probe(),
    _core_funnel_history_probe(
        probe_id="core.pipeline_movimentos.update_refused",
        op_sql="    UPDATE public.pipeline_movimentos SET motivo = 'tampered' WHERE id = v_id;",
        what="UPDATE of a funnel history row",
    ),
    _core_funnel_history_probe(
        probe_id="core.pipeline_movimentos.delete_refused",
        op_sql="    DELETE FROM public.pipeline_movimentos WHERE id = v_id;",
        what="DELETE of a funnel history row",
    ),
)



# ---------------------------------------------------------------------------
# Registry -- public.platform_templates (migration 092, admin > Templates).
# Self-provisioning: every probe inserts its own throwaway rows inside the rollback-only wrapper
# (a probe-only template key; nothing real is touched). (1) one version number per scope,
# (2) at most one ACTIVE version per scope, (3) the append-only trigger: a non-draft version is
# content-frozen and no row is ever deleted.
# ---------------------------------------------------------------------------

_PLATFORM_TEMPLATES_MIGRATIONS = ("092_platform_templates.sql",)


def _platform_templates_probe(*, probe_id: str, guard_name: str, setup_sql: str, what: str, fragment: str, rationale: str) -> GuardProbe:
    what_lit = _sql_lit(what)
    fragment_lit = _sql_lit(fragment)
    return GuardProbe(
        id=probe_id,
        product="core",
        schema="public",
        guard_name=guard_name,
        kind="write_refusal",
        migrations=_PLATFORM_TEMPLATES_MIGRATIONS,
        sql=_do_block(f"""
BEGIN
  IF to_regclass('public.platform_templates') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: public.platform_templates does not exist (migration 092 not applied)';
  END IF;
  BEGIN
{setup_sql}
    RAISE EXCEPTION 'NOC_PROBE:permitted: {what_lit} succeeded -- the guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{fragment_lit}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
        rationale=rationale,
    )


def _pt_insert(version: int, status: str) -> str:
    return (
        "    INSERT INTO public.platform_templates (kind, key, title, format, body, version, status)\n"
        f"    VALUES ('message', 'noc-probe', 'probe', 'text', 'x', {version}, '{status}');"
    )


_PLATFORM_TEMPLATES_PROBES: tuple[GuardProbe, ...] = (
    _platform_templates_probe(
        probe_id="platform_templates.duplicate_version_refused",
        guard_name="ux_platform_templates_version",
        setup_sql=_pt_insert(1, "draft") + "\n" + _pt_insert(1, "draft"),
        what="a second row with the same (product, kind, key, version)",
        fragment="ux_platform_templates_version",
        rationale="Version numbers are the audit trail of a template: two rows with the same number would make 'version N' ambiguous.",
    ),
    _platform_templates_probe(
        probe_id="platform_templates.two_active_refused",
        guard_name="ux_platform_templates_active",
        setup_sql=_pt_insert(1, "active") + "\n" + _pt_insert(2, "active"),
        what="two ACTIVE versions of the same template",
        fragment="ux_platform_templates_active",
        rationale="Consumers read THE active version; two would make the answer depend on row order.",
    ),
    _platform_templates_probe(
        probe_id="platform_templates.frozen_body_refused",
        guard_name="platform_templates_guard",
        setup_sql=_pt_insert(1, "active") + "\n    UPDATE public.platform_templates SET body = 'tampered' WHERE key = 'noc-probe';",
        what="editing the body of a non-draft version",
        fragment="is frozen",
        rationale="History is append-only: an edit is a NEW version, never a rewrite of one that was (or could have been) in use.",
    ),
    _platform_templates_probe(
        probe_id="platform_templates.delete_refused",
        guard_name="platform_templates_guard",
        setup_sql=_pt_insert(1, "draft") + "\n    DELETE FROM public.platform_templates WHERE key = 'noc-probe';",
        what="deleting a template version",
        fragment="append-only",
        rationale="Versions are archived, never deleted: the history must stay complete.",
    ),
)

# ---------------------------------------------------------------------------
# Registry — the prepaid AI credit wallet (core migration 093).
# ---------------------------------------------------------------------------
#
# Self-provisioning inside the rollback-only wrapper: the fixture org is the
# first `public.organizations` row (borrowed read-only — everything written
# against it is rolled back), a throwaway `ai_usage` row is inserted where a
# debit needs one. Probes that test a CHECK / UNIQUE behind the entries
# trigger open the GUC carve-out first (`noctus.credit_wallet_write`) so the
# constraint — not the trigger — is the guard under test.

_CORE_CREDIT_MIGRATIONS = ("093_credit_wallets.sql",)
_CREDIT_GUC_ON = "    PERFORM set_config('noctus.credit_wallet_write', 'on', true);"
_CREDIT_USAGE_ROW = (
    "    INSERT INTO public.ai_usage (org_id, product, provider, model, operation, fx_rate, price_version)\n"
    "    VALUES (v_org, 'noc-probe', 'noc-probe', 'noc-probe', 'chat', 5, 'noc-probe') RETURNING id INTO v_usage;"
)


def _core_credit_probe(*, probe_id: str, guard_name: str, fragment: str, op_sql: str, what: str,
                       rationale: str) -> GuardProbe:
    fragment_lit = _sql_lit(fragment)
    what_lit = _sql_lit(what)
    sql = _do_block(f"""
DECLARE
  v_org uuid;
  v_usage bigint;
  v_res jsonb;
BEGIN
  IF to_regclass('public.credit_entries') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: public.credit_entries does not exist (core migration 093 not applied)';
  END IF;
{_probe_own_org_sql('v_org')}  BEGIN
{op_sql}
    RAISE EXCEPTION 'NOC_PROBE:permitted: {what_lit} succeeded — the guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{fragment_lit}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
""")
    return GuardProbe(
        id=probe_id,
        product="core",
        schema="public",
        guard_name=guard_name,
        kind="write_refusal",
        migrations=_CORE_CREDIT_MIGRATIONS,
        sql=sql,
        rationale=rationale,
    )


_CREDIT_LEDGER_WHY = (
    "credit_entries is the per-org AI money ledger (prepaid purchases, admin grants, usage debits). "
    "A rewritable, deletable or side-door-inserted row is a rewritable bill and a balance that no "
    "longer equals the sum of its entries."
)

_CORE_CREDIT_PROBES: tuple[GuardProbe, ...] = (
    _core_credit_probe(
        probe_id="credit_entries.update_refused",
        guard_name="guard_credit_entries_append_only",
        fragment="credit_entries_append_only",
        op_sql=(
            "    v_res := public.credit_apply_entry(v_org, 'grant', 1, 'noc-probe');\n"
            "    UPDATE public.credit_entries SET credits = 1000000 WHERE id = (v_res->>'entry_id')::bigint;"
        ),
        what="UPDATE of a credit_entries row",
        rationale=_CREDIT_LEDGER_WHY,
    ),
    _core_credit_probe(
        probe_id="credit_entries.delete_refused",
        guard_name="guard_credit_entries_append_only",
        fragment="credit_entries_append_only",
        op_sql=(
            "    v_res := public.credit_apply_entry(v_org, 'grant', 1, 'noc-probe');\n"
            "    DELETE FROM public.credit_entries WHERE id = (v_res->>'entry_id')::bigint;"
        ),
        what="DELETE of a credit_entries row",
        rationale=_CREDIT_LEDGER_WHY,
    ),
    _core_credit_probe(
        probe_id="credit_entries.direct_insert_refused",
        guard_name="guard_credit_entries_append_only",
        fragment="credit_entries_write_via_credit_apply_entry",
        op_sql=(
            "    INSERT INTO public.credit_entries (org_id, kind, source, credits, balance_after, payment_ref)\n"
            "    VALUES (v_org, 'purchase', 'noc-probe', 1, 1, 'noc-probe-direct');"
        ),
        what="a direct INSERT into credit_entries (bypassing credit_apply_entry)",
        rationale=_CREDIT_LEDGER_WHY + " Only credit_apply_entry may append (it moves the balance in the same txn).",
    ),
    _core_credit_probe(
        probe_id="credit_entries.double_debit_refused",
        guard_name="ux_credit_entries_ai_usage",
        fragment="ux_credit_entries_ai_usage",
        op_sql="\n".join((
            _CREDIT_USAGE_ROW,
            "    v_res := public.credit_apply_entry(v_org, 'usage_debit', -1, 'noc-probe', p_ai_usage_id => v_usage);",
            _CREDIT_GUC_ON,
            "    INSERT INTO public.credit_entries (org_id, kind, source, credits, balance_after, ai_usage_id)",
            "    VALUES (v_org, 'usage_debit', 'noc-probe', -1, 0, v_usage);",
        )),
        what="a second usage_debit for the same ai_usage row",
        rationale="One AI call is charged exactly once: a retried debit job or a race must never bill it twice.",
    ),
    _core_credit_probe(
        probe_id="credit_entries.double_purchase_refused",
        guard_name="ux_credit_entries_payment",
        fragment="ux_credit_entries_payment",
        op_sql="\n".join((
            _CREDIT_GUC_ON,
            "    INSERT INTO public.credit_entries (org_id, kind, source, credits, balance_after, payment_ref)",
            "    VALUES (v_org, 'purchase', 'noc-probe', 1, 1, 'noc-probe-pay');",
            "    INSERT INTO public.credit_entries (org_id, kind, source, credits, balance_after, payment_ref)",
            "    VALUES (v_org, 'purchase', 'noc-probe', 1, 2, 'noc-probe-pay');",
        )),
        what="a second purchase entry for the same payment reference",
        rationale="A replayed paid webhook must credit the wallet once, never twice.",
    ),
    _core_credit_probe(
        probe_id="credit_entries.sign_refused",
        guard_name="credit_entries_sign",
        fragment="credit_entries_sign",
        op_sql="    v_res := public.credit_apply_entry(v_org, 'grant', -1, 'noc-probe');",
        what="a negative grant",
        rationale="A grant/purchase that removes credits (or a debit that adds them) inverts the ledger's meaning.",
    ),
    _core_credit_probe(
        probe_id="credit_entries.debit_without_usage_refused",
        guard_name="credit_entries_debit_has_usage",
        fragment="credit_entries_debit_has_usage",
        op_sql="\n".join((
            _CREDIT_GUC_ON,
            "    INSERT INTO public.credit_entries (org_id, kind, source, credits, balance_after)",
            "    VALUES (v_org, 'usage_debit', 'noc-probe', -1, 0);",
        )),
        what="a usage_debit with no ai_usage row",
        rationale="Every debit must point at the ledger row it charges — otherwise it is unauditable and un-deduplicable.",
    ),
    _core_credit_probe(
        probe_id="credit_entries.purchase_without_ref_refused",
        guard_name="credit_entries_purchase_has_ref",
        fragment="credit_entries_purchase_has_ref",
        op_sql="\n".join((
            _CREDIT_GUC_ON,
            "    INSERT INTO public.credit_entries (org_id, kind, source, credits, balance_after)",
            "    VALUES (v_org, 'purchase', 'noc-probe', 1, 1);",
        )),
        what="a purchase with no payment reference",
        rationale="A purchase without its gateway payment ref cannot be reconciled nor deduplicated.",
    ),
    _core_credit_probe(
        probe_id="credit_wallets.balance_direct_write_refused",
        guard_name="guard_credit_wallet_balance",
        fragment="credit_wallet_balance_via_credit_apply_entry",
        op_sql=(
            "    INSERT INTO public.credit_wallets (org_id) VALUES (v_org) ON CONFLICT (org_id) DO NOTHING;\n"
            "    UPDATE public.credit_wallets SET balance_credits = balance_credits + 1000000 WHERE org_id = v_org;"
        ),
        what="a direct UPDATE of credit_wallets.balance_credits",
        rationale="The balance must equal the sum of the entries; only credit_apply_entry moves it, with an entry.",
    ),
    _core_credit_probe(
        probe_id="credit_pricing.update_refused",
        guard_name="guard_credit_pricing_insert_only",
        fragment="credit_pricing_insert_only",
        op_sql="    UPDATE public.credit_pricing SET margin = margin WHERE version = (SELECT min(version) FROM public.credit_pricing);",
        what="UPDATE of a credit_pricing version",
        rationale="Every debit records the pricing version it used; rewriting a version rewrites past bills.",
    ),
    _core_credit_probe(
        probe_id="credit_pricing.divisor_refused",
        guard_name="credit_pricing_divisor_positive",
        fragment="credit_pricing_divisor_positive",
        op_sql=(
            "    INSERT INTO public.credit_pricing (version, credit_unit_brl, margin, iof_rate, simples_rate, gateway_fee_rate)\n"
            "    VALUES (2147483000, 0.01, 1, 0.035, 0.5, 0.5);"
        ),
        what="a pricing version whose Simples + gateway fee leave no revenue",
        rationale="price ÷ (1 − simples − gateway) explodes (or goes negative) as the divisor nears 0.",
    ),
)


# ---------------------------------------------------------------------------
# Registry — public.mfa_policy (migration 060, platform-admin-mfa).
# (1) mode CHECK refuses an unknown mode; (2) the table is SERVICE-ROLE-ONLY:
# `authenticated` (and `anon`) must not be able to write it — an admin who
# could would switch MFA off for themselves. Self-provisioning: each probe
# writes a throwaway scope inside the rollback-only wrapper.
# ---------------------------------------------------------------------------

_MFA_POLICY_MIGRATIONS = ("060_mfa_policy.sql",)


def _mfa_policy_probe(*, probe_id: str, guard_name: str, setup_sql: str, what: str, refused_test: str) -> GuardProbe:
    what_lit = _sql_lit(what)
    return GuardProbe(
        id=probe_id,
        product="core",
        schema="public",
        guard_name=guard_name,
        kind="write_refusal",
        migrations=_MFA_POLICY_MIGRATIONS,
        sql=_do_block(f"""
BEGIN
  IF to_regclass('public.mfa_policy') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: public.mfa_policy does not exist (migration 060 not applied)';
  END IF;
  BEGIN
{setup_sql}
    RAISE EXCEPTION 'NOC_PROBE:permitted: {what_lit} succeeded — the guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF {refused_test} THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
        rationale=(
            "mfa_policy is the admin-MFA off-switch/enforce switch. The mode "
            "CHECK keeps a typo from reading as a mode; service-role-only "
            "access keeps an admin from lowering their own assurance bar."
        ),
    )


_MFA_POLICY_PROBES: tuple[GuardProbe, ...] = (
    _mfa_policy_probe(
        probe_id="mfa_policy.mode_check_refuses_unknown",
        guard_name="mfa_policy_mode_check",
        setup_sql="    INSERT INTO public.mfa_policy (scope, mode) VALUES ('noc-probe', 'bogus');",
        what="INSERT of mfa_policy.mode='bogus'",
        refused_test=f"SQLERRM LIKE '%{_sql_lit('mfa_policy_mode_check')}%'",
    ),
    _mfa_policy_probe(
        probe_id="mfa_policy.authenticated_cannot_write",
        guard_name="mfa_policy_service_role_only",
        setup_sql=(
            "    SET LOCAL ROLE authenticated;\n"
            "    INSERT INTO public.mfa_policy (scope, mode) VALUES ('noc-probe', 'off');"
        ),
        what="INSERT into mfa_policy as role authenticated",
        refused_test="SQLSTATE = '42501'",
    ),
    _mfa_policy_probe(
        probe_id="mfa_policy.anon_cannot_write",
        guard_name="mfa_policy_service_role_only",
        setup_sql=(
            "    SET LOCAL ROLE anon;\n"
            "    INSERT INTO public.mfa_policy (scope, mode) VALUES ('noc-probe', 'off');"
        ),
        what="INSERT into mfa_policy as role anon",
        refused_test="SQLSTATE = '42501'",
    ),
)


# ---------------------------------------------------------------------------
# Registry — the 2026-10-10 ledger-checksum audit gaps: seed's anon table
# grants (seed 010) and erp.current_org_id()'s customer-role exclusion (SW 234).
# Both intents had been edited INTO already-applied files, so prod never got
# them; these probes pin that prod now holds them.
# ---------------------------------------------------------------------------

_SEED_ANON_LOCKDOWN_MIGRATIONS = ("010_anon_grant_lockdown.sql",)

_SEED_ANON_LOCKDOWN_PROBES: tuple[GuardProbe, ...] = (
    GuardProbe(
        id="seed.anon_insert_refused_by_privilege",
        product="seed",
        schema="seed",
        guard_name="seed_anon_grant_lockdown",
        kind="write_refusal",
        migrations=_SEED_ANON_LOCKDOWN_MIGRATIONS,
        sql=_do_block("""
BEGIN
  IF to_regclass('seed.examples') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: seed.examples does not exist';
  END IF;
  BEGIN
    SET LOCAL ROLE anon;
    INSERT INTO seed.examples DEFAULT VALUES;
    RAISE EXCEPTION 'NOC_PROBE:permitted: INSERT into seed.examples as role anon succeeded — the guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLSTATE = '42501' AND SQLERRM LIKE 'permission denied%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      -- an RLS refusal ("new row violates row-level security policy") is ALSO
      -- 42501, but it means the GRANT is still there: not this guard.
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: refused by something other than the missing grant: %', SQLERRM;
    END IF;
  END;
END;
"""),
        rationale=(
            "anon must hold no write privilege in the seed schema: RLS alone stood "
            "between the public anon key and seed's tables until 010 (2026-10-10)."
        ),
    ),
    GuardProbe(
        id="seed.anon_only_reads_status_pagina",
        product="seed",
        schema="seed",
        guard_name="seed_anon_grant_lockdown",
        kind="state_assertion",
        migrations=_SEED_ANON_LOCKDOWN_MIGRATIONS,
        sql=_state_assertion_probe(
            select_count_sql=(
                "SELECT (SELECT count(*) FROM information_schema.role_table_grants"
                " WHERE grantee = 'anon' AND table_schema = 'seed'"
                " AND NOT (table_name = 'status_pagina' AND privilege_type = 'SELECT'))"
                " + (SELECT count(*) FROM pg_default_acl d JOIN pg_namespace n ON n.oid = d.defaclnamespace"
                " WHERE n.nspname = 'seed' AND d.defaclacl::text LIKE '%anon=%')"
                " INTO v_count;"
            ),
            clean_message="anon holds only SELECT on seed.status_pagina; no anon default privileges in seed",
            violation_message_prefix="anon table privilege(s) / default ACL entries LIVE in seed —",
        ),
        rationale=(
            "The public route map is the only seed table anon may read; any other "
            "grant (or a default ACL re-granting future tables) reopens the gap."
        ),
    ),
)

def _anon_sequence_probe(product: str, schema: str, migration: str) -> GuardProbe:
    """anon holds no privilege on any sequence in ``schema``, now or by default
    (the template 001's sequence grant to anon, cleared fleet-wide 2026-10-10)."""
    return GuardProbe(
        id=f"{schema}.anon_holds_no_sequence_privilege",
        product=product,
        schema=schema,
        guard_name=f"{schema}_anon_sequence_lockdown",
        kind="state_assertion",
        migrations=(migration,),
        sql=_state_assertion_probe(
            select_count_sql=(
                "SELECT (SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace"
                f" WHERE n.nspname = '{schema}' AND c.relkind = 'S' AND c.relacl::text LIKE '%anon=%')"
                " + (SELECT count(*) FROM pg_default_acl d JOIN pg_namespace n ON n.oid = d.defaclnamespace"
                f" WHERE n.nspname = '{schema}' AND d.defaclobjtype = 'S' AND d.defaclacl::text LIKE '%anon=%')"
                " INTO v_count;"
            ),
            clean_message=f"anon holds no sequence privilege in {schema} (existing or default)",
            violation_message_prefix=f"anon sequence privilege(s) / default ACL entries LIVE in {schema} —",
        ),
        rationale=(
            "anon writes no product table, so it never needs nextval(); a sequence grant "
            "only lets the public anon key burn values and read last_value."
        ),
    )


_ANON_SEQUENCE_PROBES: tuple[GuardProbe, ...] = (
    _anon_sequence_probe("seed", "seed", "011_anon_sequence_lockdown.sql"),
    _anon_sequence_probe("social-wiring", "social_wiring", "235_anon_sequence_lockdown.sql"),
    _anon_sequence_probe("agents", "agents", "023_anon_sequence_lockdown.sql"),
    _anon_sequence_probe("igig", "igig", "041_anon_sequence_lockdown.sql"),
    _anon_sequence_probe("academia-de-reciclagem", "academia_de_reciclagem", "018_anon_sequence_lockdown.sql"),
)

def _ai_tables_probe(product: str, schema: str, migration: str, guard: str, table: str,
                     insert_sql: str, sqlstate: str, rationale: str | None = None) -> GuardProbe:
    """Self-provisioning write-refusal probe: ``insert_sql`` (which may use the
    throwaway ``v_org`` / ``v_user`` uuids) must be refused by ``guard`` with
    ``sqlstate``. Born for the canonical seed AI tables
    (``sql_templates.ai_outputs_table_sql`` / ``ai_feedback_table_sql``); any
    single-row CHECK / UNIQUE guard reuses it."""
    return GuardProbe(
        id=f"{schema}.{guard}",
        product=product,
        schema=schema,
        guard_name=guard,
        kind="write_refusal",
        migrations=(migration,),
        sql=_do_block(f"""
DECLARE
  v_org uuid := gen_random_uuid();
  v_user uuid := gen_random_uuid();
BEGIN
  IF to_regclass('{schema}.{table}') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: {schema}.{table} does not exist';
  END IF;
  BEGIN
    {insert_sql};
    RAISE EXCEPTION 'NOC_PROBE:permitted: {guard} did not refuse the write';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLSTATE = '{sqlstate}' AND SQLERRM LIKE '%{guard}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
        rationale=rationale or f"{schema}.{table}: {guard} keeps an out-of-contract AI output / feedback row out.",
    )


def _ai_tables_probes(product: str, schema: str, migration: str) -> tuple[GuardProbe, ...]:
    o, f = f"{schema}.ai_outputs", f"{schema}.ai_feedback"
    return (
        _ai_tables_probe(product, schema, migration, "ai_outputs_kind_check", "ai_outputs",
            f"INSERT INTO {o} (org_id, ref_type, ref_id, kind, label) VALUES (v_org, 'noc-probe', gen_random_uuid(), 'bogus', 'x')", "23514"),
        _ai_tables_probe(product, schema, migration, "ai_outputs_confidence_range", "ai_outputs",
            f"INSERT INTO {o} (org_id, ref_type, ref_id, kind, label, confidence) VALUES (v_org, 'noc-probe', gen_random_uuid(), 'score', 'x', 2)", "23514"),
        _ai_tables_probe(product, schema, migration, "ai_feedback_rating_check", "ai_feedback",
            f"INSERT INTO {f} (org_id, user_id, output_ref, rating) VALUES (v_org, v_user, 'noc-probe', 5)", "23514"),
        _ai_tables_probe(product, schema, migration, "ai_feedback_user_ref_unique", "ai_feedback",
            f"INSERT INTO {f} (org_id, user_id, output_ref, rating) VALUES (v_org, v_user, 'noc-probe', 1), (v_org, v_user, 'noc-probe', -1)", "23505"),
    )


_SW_AI_TABLES_PROBES = _ai_tables_probes("social-wiring", "social_wiring", "239_ai_outputs_ai_feedback.sql")

# Migration 244 (email-marketing P1b(d), double opt-in): an out-of-contract
# opt-in state would bypass the send gate (only 'not_required' / 'confirmed'
# receive marketing email). Same self-provisioning write-refusal shape.
_SW_CONTACTS_EMAIL_OPTIN_PROBE = _ai_tables_probe(
    "social-wiring", "social_wiring", "244_contacts_email_optin.sql",
    "contacts_email_optin_check", "contacts",
    "INSERT INTO social_wiring.contacts (org_id, email, email_optin) "
    "VALUES (v_org, 'noc-probe@example.invalid', 'bogus')",
    "23514",
    rationale="social_wiring.contacts: an email_optin outside not_required|pending|confirmed would slip past the double opt-in send gate.",
)

# Migration 249 (P6): resultado_origem gains 'texto' (verdict read from the
# issuer's printed sentence). The widened CHECK must still refuse anything
# outside api|texto|ia|manual — an unknown origin would hide who decided a
# certidão's verdict.
_SW_CERTIDAO_RESULTADO_ORIGEM_PROBE = _ai_tables_probe(
    "social-wiring", "social_wiring", "249_certidao_resultado_origem_texto.sql",
    "certidao_resultados_resultado_origem_check", "certidao_resultados",
    "INSERT INTO social_wiring.certidao_resultados (consulta_id, org_id, tipo, nome_display, resultado_origem) "
    "VALUES (gen_random_uuid(), v_org, 'trf3', 'noc-probe', 'bogus')",
    "23514",
    rationale="social_wiring.certidao_resultados: a resultado_origem outside api|texto|ia|manual would hide who decided the verdict.",
)

# Migration 250 (Roteiro Avançado, owner decision 2026-10-11): a roteiro's
# beat order is cta_inicio | cta_final (values renamed by 253). An unknown structure would make the
# worker pick no prompt (the row fails) and the UI show a structure that does
# not exist. The CHECK fires before the (fabricated) org/marca FKs, which are
# deferred to the end of the statement.
_SW_250_ESTRUTURA_PROBE = _ai_tables_probe(
    "social-wiring", "social_wiring", "250_cs_roteiros_estrutura.sql",
    "cs_roteiros_estrutura_check", "cs_roteiros",
    "INSERT INTO social_wiring.cs_roteiros (org_id, marca_id, nome, headline_texto, estrutura) "
    "VALUES (v_org, gen_random_uuid(), 'noc-probe', 'noc-probe', 'bogus')",
    "23514",
    rationale="social_wiring.cs_roteiros: an estrutura outside cta_inicio|cta_final has no prompt and no UI label.",
)

# Migration 251 (org-level favorecidos registry): one ACTIVE payee per document
# per org (alphanumeric-normalized). Two rows differing only in punctuation must
# collide — a duplicate payee splits one person's bank account across entries.
_SW_251_FAVORECIDOS_UNIQUE_PROBE = _ai_tables_probe(
    "social-wiring", "social_wiring", "251_favorecidos_registry.sql",
    "uq_sw_favorecidos_org_documento", "favorecidos",
    "INSERT INTO social_wiring.favorecidos (org_id, nome, tipo_pessoa, cpf_cnpj, pix) "
    "VALUES (v_org, 'noc-probe-a', 'PF', '529.982.247-25', 'x'), "
    "(v_org, 'noc-probe-b', 'PF', '52998224725', 'y')",
    "23505",
    rationale="social_wiring.favorecidos: two active entries for the same CPF/CNPJ in one org must be refused.",
)

_ERP_CURRENT_ORG_ID_PROBE = GuardProbe(
    id="erp.current_org_id_excludes_customer",
    product="social-wiring",
    schema="erp",
    guard_name="erp_current_org_id_customer_exclusion",
    kind="state_assertion",
    migrations=("234_erp_current_org_id_customer_roles.sql",),
    sql=_state_assertion_probe(
        select_count_sql=(
            "SELECT count(*) INTO v_count FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace"
            " WHERE n.nspname = 'erp' AND p.proname = 'current_org_id'"
            " AND pg_get_functiondef(p.oid) NOT LIKE '%membro%';"
        ),
        clean_message="erp.current_org_id() excludes customer roles (or erp is absent)",
        violation_message_prefix="erp.current_org_id() still returns a customer's org —",
    ),
    rationale=(
        "183 erp policies call erp.current_org_id(); without the 'membro' exclusion "
        "a customer user reads their org's erp rows through PostgREST."
    ),
)


# ---------------------------------------------------------------------------
# Registry — public.erase_test_org_audit_logs's own org-category guard
# (migration 054). Companion to _CORE_AUDIT_LOGS_PROBES above: that pair
# proves the append-only TRIGGER still refuses a plain UPDATE/DELETE
# (unchanged by 054); this probe proves the new erasure FUNCTION refuses to
# even attempt the delete for anything that isn't a
# `category = 'test' AND slug LIKE 'test-realdb-%'` organization — a
# real ('normal'-category) org, in this case. Self-provisioning: the probe
# INSERTs its own throwaway `organizations` row (inside the same
# rollback-only wrapper every probe runs under — never a real org, never
# committed) rather than borrowing one from `tests/realdb`.

_ERASE_TEST_ORG_AUDIT_LOGS_GUARD = "erase_test_org_audit_logs"
_ERASE_TEST_ORG_AUDIT_LOGS_MIGRATIONS = ("054_erase_test_org_audit_logs.sql",)

_ERASE_TEST_ORG_AUDIT_LOGS_PROBE = GuardProbe(
    id="erase_test_org_audit_logs.refuses_non_test_org",
    product="core",
    schema="public",
    guard_name=_ERASE_TEST_ORG_AUDIT_LOGS_GUARD,
    kind="write_refusal",
    migrations=_ERASE_TEST_ORG_AUDIT_LOGS_MIGRATIONS,
    sql=_do_block(f"""
DECLARE
  v_org uuid;
BEGIN
  IF to_regprocedure('public.erase_test_org_audit_logs(uuid)') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: public.erase_test_org_audit_logs does not exist (migration 054 not applied)';
  END IF;
  BEGIN
    INSERT INTO public.organizations (nome, slug, category)
    VALUES ('NOC probe org (not a test-realdb fixture)', 'noc-probe-' || gen_random_uuid()::text, 'normal')
    RETURNING id INTO v_org;
    PERFORM public.erase_test_org_audit_logs(v_org);
    RAISE EXCEPTION 'NOC_PROBE:permitted: erase_test_org_audit_logs erased a normal-category org — the org-category guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{_sql_lit("org_not_erasable_test_org")}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
    rationale=(
        "erase_test_org_audit_logs (migration 054) is the second sanctioned "
        "audit_logs deletion door, opened specifically so the realdb test "
        "suite can tear down its own throwaway orgs (053 made audit_logs "
        "append-only, and the org<->audit_logs FK is NO ACTION, so a "
        "category='test' org that had ever logged an action could never be "
        "deleted). It must refuse anything that isn't a "
        "`category = 'test' AND slug LIKE 'test-realdb-%'` org — a real org "
        "reaching this function would otherwise have its entire audit trail "
        "erased through what is nominally a test-fixture cleanup path."
    ),
)


# ---------------------------------------------------------------------------
# Registry — SEC-2 customer-role isolation (2026-09-28): the shared
# `public.current_org_id()` family + the fleet-wide invitations.token lockdown
# (core 055 + every product's *_customer_role_isolation.sql).
# ---------------------------------------------------------------------------
#
# Not a trigger/CHECK — the "guard" is a FUNCTION every org-scoped RLS policy
# in every schema calls, so its behaviour IS the fleet's customer isolation.
# Self-provisioning: the probe inserts a throwaway org + one staff + one
# customer `noctus_users` row inside the rollback-only wrapper, impersonates
# each through the same JWT settings auth.uid() reads, and asserts the answers.
# Structure-green (the function exists) is not behaviour-green (it returns NULL
# for a customer) — a stale re-declaration from ANY chain would still "exist".

_CUSTOMER_ISOLATION_MIGRATIONS = ("055_customer_role_isolation.sql",)

_CUSTOMER_GETS_NO_ORG_PROBE = GuardProbe(
    id="org_identity.customer_gets_no_org",
    product="core",
    schema="public",
    guard_name="current_org_id",
    kind="state_assertion",
    migrations=_CUSTOMER_ISOLATION_MIGRATIONS,
    sql=_do_block("""
DECLARE
  v_org uuid;
  v_staff uuid := gen_random_uuid();
  v_cust uuid := gen_random_uuid();
  v_staff_org uuid;
  v_cust_org uuid;
  v_cust_is boolean;
  v_cust_customer_org uuid;
BEGIN
  IF to_regprocedure('public.is_customer()') IS NULL
     OR to_regprocedure('public.current_customer_org_id()') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:violation: public.is_customer()/current_customer_org_id() missing — customer-role isolation (core 055) not applied';
  END IF;
  BEGIN
    INSERT INTO public.organizations (nome, slug)
    VALUES ('NOC probe org (customer isolation)', 'noc-probe-' || gen_random_uuid()::text)
    RETURNING id INTO v_org;
    -- Real profiles always follow their auth user; core 079's membership mirror
    -- (org_memberships.user_id → auth.users) refuses a profile without one.
    INSERT INTO auth.users (id, email) VALUES
      (v_staff, 'noc-probe-staff@invalid'),
      (v_cust,  'noc-probe-cust@invalid');
    INSERT INTO public.noctus_users (id, email, nome, org_id, role, org_role) VALUES
      (v_staff, 'noc-probe-staff@invalid', 'noc probe staff', v_org, 'user', 'member'),
      (v_cust,  'noc-probe-cust@invalid',  'noc probe customer', v_org, 'user', 'membro');
  EXCEPTION WHEN OTHERS THEN
    RAISE EXCEPTION 'NOC_PROBE:ambiguous: could not self-provision the probe org/users: %', SQLERRM;
  END;

  PERFORM set_config('request.jwt.claim.sub', v_staff::text, true);
  PERFORM set_config('request.jwt.claims', json_build_object('sub', v_staff, 'role', 'authenticated')::text, true);
  v_staff_org := public.current_org_id();

  PERFORM set_config('request.jwt.claim.sub', v_cust::text, true);
  PERFORM set_config('request.jwt.claims', json_build_object('sub', v_cust, 'role', 'authenticated')::text, true);
  v_cust_org := public.current_org_id();
  v_cust_is := public.is_customer();
  v_cust_customer_org := public.current_customer_org_id();

  IF v_staff_org IS DISTINCT FROM v_org THEN
    RAISE EXCEPTION 'NOC_PROBE:ambiguous: staff current_org_id() = % (expected %) — the probe cannot impersonate through auth.uid()', v_staff_org, v_org;
  END IF;
  IF v_cust_org IS NOT NULL OR NOT v_cust_is OR v_cust_customer_org IS DISTINCT FROM v_org THEN
    RAISE EXCEPTION 'NOC_PROBE:violation: customer current_org_id()=% is_customer()=% current_customer_org_id()=% — a customer inherits org-member RLS fleet-wide', v_cust_org, v_cust_is, v_cust_customer_org;
  END IF;
  RAISE EXCEPTION 'NOC_PROBE:clean: customer gets NULL from current_org_id(), staff gets their org';
END;
"""),
    rationale=(
        "End customers (org_role in CUSTOMER_ORG_ROLES) self-register into the "
        "platform's own org, which is licensed to most products. Every org-scoped "
        "RLS policy fleet-wide keys on public.current_org_id(); if it answers a "
        "customer's org, the customer reads/writes every licensed product's back "
        "office. The function is re-declared by many migration chains — a stale "
        "copy applied last re-opens it while still 'existing', so only a behaviour "
        "probe proves the exclusion holds (SEC-2, 2026-09-28)."
    ),
)

# ---------------------------------------------------------------------------
# Registry — pre-existing guards in chains SEC-2 re-rendered in place
# (core 001, social-wiring 001). Touching those files put these long-standing,
# never-probed guards in the diff-scoped `migration-guard-has-probe` gate;
# fix-on-contact: prove they refuse. Self-provisioning (a throwaway org per
# probe, inside the rollback-only wrapper) and classified by SQLSTATE +
# constraint name via GET STACKED DIAGNOSTICS, not by message text.
# ---------------------------------------------------------------------------


def _constraint_refusal_probe(
    *,
    setup_sql: str,
    op_sql: str,
    sqlstate_condition: str,
    constraint_names: tuple[str, ...],
    what: str,
) -> str:
    what_lit = _sql_lit(what)
    names = ", ".join("'" + _sql_lit(n) + "'" for n in constraint_names)
    return _do_block(f"""
DECLARE
  v_org uuid;
  v_prod uuid;
  v_constraint text;
BEGIN
{setup_sql}
  BEGIN
{op_sql}
    RAISE EXCEPTION 'NOC_PROBE:permitted: {what_lit} succeeded — the guard did not fire';
  EXCEPTION
    WHEN {sqlstate_condition} THEN
      GET STACKED DIAGNOSTICS v_constraint = CONSTRAINT_NAME;
      IF v_constraint = ANY (ARRAY[{names}]) THEN
        RAISE EXCEPTION 'NOC_PROBE:refused: % refused by %', '{what_lit}', v_constraint;
      END IF;
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: refused by an unexpected constraint %', v_constraint;
    WHEN OTHERS THEN
      IF SQLERRM LIKE 'NOC_PROBE:%' THEN
        RAISE;
      END IF;
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
  END;
END;
""")


_LICENSES_ONE_ACTIVE_PROBE = GuardProbe(
    id="licenses.one_active_per_org_product",
    product="core",
    schema="public",
    guard_name="idx_licenses_one_active_per_org_product",
    kind="write_refusal",
    migrations=("001_noctusai_core.sql",),
    sql=_constraint_refusal_probe(
        setup_sql="""
  SELECT id INTO v_prod FROM public.products LIMIT 1;
  IF v_prod IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: no public.products row to license';
  END IF;
""" + _PROBE_ORG_SETUP,
        op_sql="""
    INSERT INTO public.licenses (org_id, product_id, status) VALUES (v_org, v_prod, 'active');
    INSERT INTO public.licenses (org_id, product_id, status) VALUES (v_org, v_prod, 'active');
""",
        sqlstate_condition="unique_violation",
        constraint_names=("idx_licenses_one_active_per_org_product",),
        what="a second ACTIVE license for the same org+product",
    ),
    rationale=(
        "Licensing is the gate core's SSO bridge checks before minting a "
        "product token; two active rows for one org+product make expiry and "
        "revocation ambiguous (which row wins?). Historical revoked/expired "
        "rows stay unrestricted by design (partial index)."
    ),
)

_SW_API_TOKEN_HASH_PROBE = GuardProbe(
    id="social_wiring.api_tokens.active_hash_unique",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="idx_sw_api_tokens_hash_active",
    kind="write_refusal",
    migrations=("001_social-wiring.sql",),
    sql=_constraint_refusal_probe(
        setup_sql=_table_fixture_check("social_wiring.api_tokens") + _PROBE_ORG_SETUP,
        op_sql="""
    INSERT INTO social_wiring.api_tokens (org_id, label, token_hash, token_prefix)
    VALUES (v_org, 'noc probe a', 'noc-probe-hash', 'noc_'),
           (v_org, 'noc probe b', 'noc-probe-hash', 'noc_');
""",
        sqlstate_condition="unique_violation",
        # The column-level UNIQUE(token_hash) from the same CREATE TABLE is
        # strictly stronger and is checked first — either index refusing
        # proves the claim "two live tokens never share a hash".
        constraint_names=("idx_sw_api_tokens_hash_active", "api_tokens_token_hash_key"),
        what="two live api_tokens with the same token_hash",
    ),
    rationale=(
        "api_tokens authenticate machine callers by token_hash; a duplicate "
        "live hash would make one token resolve to two orgs' principals."
    ),
)

_SW_ONE_PRIMARY_MARCA_PROBE = GuardProbe(
    id="social_wiring.marcas.one_primary_per_org",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="uq_marcas_one_primary_per_org",
    kind="write_refusal",
    migrations=("210_marca_primary_per_org.sql",),
    sql=_constraint_refusal_probe(
        setup_sql=_table_fixture_check("social_wiring.marcas") + _PROBE_ORG_SETUP,
        op_sql="""
    INSERT INTO social_wiring.marcas (org_id, slug, name, is_primary)
    VALUES (v_org, 'noc-probe-a', 'NOC probe a', true),
           (v_org, 'noc-probe-b', 'NOC probe b', true);
""",
        sqlstate_condition="unique_violation",
        # Since 339 a second marca of ANY kind in the org is refused by uq_marcas_one_per_org; which of the two
        # indexes reports first is an index-order detail, and both refusals keep "one primary per org" true.
        constraint_names=("uq_marcas_one_primary_per_org", "uq_marcas_one_per_org"),
        what="a second primary marca in the same org",
    ),
    rationale=(
        "An org owns ONE brand identity that its products inherit (owner "
        "2026-10-07); two primaries make which identity a product renders "
        "ambiguous."
    ),
)

_SW_ONE_MARCA_PER_ORG_PROBE = GuardProbe(
    id="social_wiring.marcas.one_per_org",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="uq_marcas_one_per_org",
    kind="write_refusal",
    migrations=("339_marca_one_per_org.sql",),
    sql=_constraint_refusal_probe(
        setup_sql=_table_fixture_check("social_wiring.marcas") + _PROBE_ORG_SETUP,
        op_sql="""
    INSERT INTO social_wiring.marcas (org_id, slug, name)
    VALUES (v_org, 'noc-probe-a', 'NOC probe a'),
           (v_org, 'noc-probe-b', 'NOC probe b');
""",
        sqlstate_condition="unique_violation",
        constraint_names=("uq_marcas_one_per_org",),
        what="a second (non-primary) marca in the same org",
    ),
    rationale=(
        "ONE brand per org (owner 2026-11-05: org = brand = customer). The API refuses a second create with "
        "409 org_ja_tem_marca; this unique index is the backstop for two concurrent creates."
    ),
)

_SW_ONE_PRIMARY_KIT_PROBE = GuardProbe(
    id="social_wiring.mc_brand_kits.one_primary_per_marca",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="uq_mc_brand_kits_one_primary_per_marca",
    kind="write_refusal",
    migrations=("210_marca_primary_per_org.sql",),
    sql=_constraint_refusal_probe(
        # `v_prod` is the helper's spare uuid slot — here it holds the probe marca.
        setup_sql=_table_fixture_check("social_wiring.mc_brand_kits") + _PROBE_ORG_SETUP + """
  INSERT INTO social_wiring.marcas (org_id, slug, name)
  VALUES (v_org, 'noc-probe-marca', 'NOC probe marca')
  RETURNING id INTO v_prod;
""",
        op_sql="""
    INSERT INTO social_wiring.mc_brand_kits (org_id, marca_id, name, is_primary)
    VALUES (v_org, v_prod, 'NOC probe kit a', true),
           (v_org, v_prod, 'NOC probe kit b', true);
""",
        sqlstate_condition="unique_violation",
        constraint_names=("uq_mc_brand_kits_one_primary_per_marca",),
        what="a second primary brand kit for the same marca",
    ),
    rationale=(
        "The marca's primary kit is the identity its products render; two "
        "primaries make the rendered identity ambiguous."
    ),
)

_SW_RECIPIENT_CHANNEL_PROBE = GuardProbe(
    id="social_wiring.notification_recipients.has_channel",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="recipient_has_at_least_one_channel",
    kind="write_refusal",
    migrations=("001_social-wiring.sql",),
    sql=_constraint_refusal_probe(
        setup_sql=_table_fixture_check("social_wiring.notification_recipients") + _PROBE_ORG_SETUP,
        op_sql="""
    INSERT INTO social_wiring.notification_recipients (org_id, name, email, whatsapp_number)
    VALUES (v_org, 'noc probe', NULL, NULL);
""",
        sqlstate_condition="check_violation",
        constraint_names=("recipient_has_at_least_one_channel",),
        what="a notification recipient with neither email nor whatsapp",
    ),
    rationale=(
        "A recipient with no channel silently swallows every notification "
        "routed to it — the dispatcher has nowhere to send and reports nothing."
    ),
)



_SW_TRANSCRICAO_FORMATO_PROBE = GuardProbe(
    id="social_wiring.transcricoes.formato_shape",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="transcricoes_formato_shape",
    kind="write_refusal",
    migrations=("340_transcricoes_formato_shape.sql",),
    sql=_constraint_refusal_probe(
        setup_sql=_table_fixture_check("social_wiring.transcricoes") + _PROBE_ORG_SETUP,
        op_sql="""
    INSERT INTO social_wiring.transcricoes
        (org_id, user_id, contexto_tipo, contexto_ref, storage_path, bytes, duracao_s, formato)
    VALUES (v_org, gen_random_uuid(), 'noc_probe', 'noc-probe', 'noc/probe.bin', 1, 1, 'audio/../x');
""",
        sqlstate_condition="check_violation",
        constraint_names=("transcricoes_formato_shape",),
        what="a transcription whose formato is not a canonical container name",
    ),
    rationale=(
        "`formato` becomes the storage key extension and the Content-Type lookup; "
        "340 replaced the hand-copied value list with a shape check, so this proves "
        "a path-like / garbage value is still refused."
    ),
)

_SW_ROTEIRO_ESTRUTURA_IDS_MAX_PROBE = GuardProbe(
    id="social_wiring.cs_roteiros.estrutura_ids_max",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="cs_roteiros_estrutura_ids_max",
    kind="write_refusal",
    migrations=("360_cs_fluxo_saga.sql",),
    sql=_constraint_refusal_probe(
        setup_sql=_table_fixture_check("social_wiring.cs_roteiros")
        + _probe_own_org_sql("v_org", marca_var="v_prod", marca_slug="noc-probe-roteiro-estruturas"),
        op_sql="""
    INSERT INTO social_wiring.cs_roteiros (org_id, marca_id, nome, headline_texto, estrutura_ids)
    VALUES (v_org, v_prod, 'noc probe', 'noc probe',
            ARRAY[gen_random_uuid(), gen_random_uuid(), gen_random_uuid(), gen_random_uuid()]::uuid[]);
""",
        sqlstate_condition="check_violation",
        constraint_names=("cs_roteiros_estrutura_ids_max",),
        what="a roteiro citing four Estruturas",
    ),
    rationale=(
        "A roteiro mixes at most 3 Estruturas (estruturas-contract 6.7); the generation prompt, the usos "
        "attribution and the chat saga all assume that bound, so a 4th would be silently dropped downstream."
    ),
)

_INVITATION_TOKEN_PROBE = GuardProbe(
    id="invitations.token_not_api_readable",
    product="<platform>",
    schema="*",
    guard_name="invitations.token",
    kind="state_assertion",
    # 055 + every product's *_customer_role_isolation.sql cover the awake
    # chains; core 056 sweeps every remaining schema (asleep/legacy included).
    migrations=(*_CUSTOMER_ISOLATION_MIGRATIONS, "056_invitation_token_lockdown_all_schemas.sql"),
    rationale=(
        "An invitations.token read through the API roles lets any org member "
        "(and, before SEC-2, a self-registered customer) accept a pending invite "
        "meant for someone else — at the invited role. The invite flow reads and "
        "validates tokens with the service role only. A later `GRANT ... ON ALL "
        "TABLES IN SCHEMA` silently re-opens the column, so this is asserted on "
        "live privileges, platform-wide (every schema's invitations table)."
    ),
    sql=_state_assertion_probe(
        select_count_sql=(
            "SELECT count(*) INTO v_count FROM pg_class c "
            "JOIN pg_namespace n ON n.oid = c.relnamespace "
            "WHERE c.relname = 'invitations' AND c.relkind = 'r' "
            "AND EXISTS (SELECT 1 FROM pg_attribute a WHERE a.attrelid = c.oid AND a.attname = 'token' AND NOT a.attisdropped) "
            "AND (has_column_privilege('authenticated', c.oid, 'token', 'SELECT') "
            "OR has_column_privilege('anon', c.oid, 'token', 'SELECT'));"
        ),
        clean_message="0 invitations tables expose token to anon/authenticated",
        violation_message_prefix="invitations table(s) expose token to anon/authenticated —",
    ),
)


# ---------------------------------------------------------------------------
# Registry — community, migration 013 (Ninho Vazio). Fresh-org probes: every
# community `org_id` is FK-less, so each probe builds its own chain.
# ---------------------------------------------------------------------------

_COMMUNITY_SCHEMA = "community"
_COMMUNITY_013 = ("013_ninho_vazio.sql",)
_C = _COMMUNITY_SCHEMA
_COMMUNITY_PLANO = (
    f"INSERT INTO {_C}.planos (org_id, nome, preco_centavos, ciclo) "
    "VALUES (v_org, 'NOC probe', 700, 'mensal') RETURNING id INTO v_plano;"
)
_COMMUNITY_MEMBRO = (
    f"INSERT INTO {_C}.membros (org_id, nome, email, status, origem) "
    "VALUES (v_org, 'NOC probe', 'noc-probe@example.invalid', 'ativo', 'cadastro') RETURNING id INTO v_membro;"
)
_COMMUNITY_PAGAMENTO_CHAIN = (
    _COMMUNITY_PLANO,
    _COMMUNITY_MEMBRO,
    f"INSERT INTO {_C}.assinaturas (org_id, membro_id, plano_id, gateway, estado, metodo, ciclo) "
    "VALUES (v_org, v_membro, v_plano, 'asaas', 'ativa', 'pix', 'mensal') RETURNING id INTO v_assinatura;",
    f"INSERT INTO {_C}.pagamentos (org_id, assinatura_id, membro_id, gateway, cobranca_externa_id, valor_centavos, metodo, estado) "
    "VALUES (v_org, v_assinatura, v_membro, 'asaas', 'noc-probe-' || gen_random_uuid()::text, 700, 'pix', 'pago') RETURNING id INTO v_pagamento;",
)
_COMMUNITY_VARS = ("v_plano uuid", "v_membro uuid", "v_assinatura uuid", "v_pagamento uuid")


def _community_probe(**kw: Any) -> GuardProbe:
    return _fresh_org_write_refusal_probe(
        product="community", schema=_C, exists_table="grupoterapia_reservas",
        exists_migration="013", declare_vars=_COMMUNITY_VARS, migrations=_COMMUNITY_013, **kw,
    )


_COMMUNITY_PROBES: tuple[GuardProbe, ...] = (
    _community_probe(
        probe_id="community.membros.origem_check",
        guard_name="membros_origem_check",
        setup_sql=(),
        attack_sql=(
            f"INSERT INTO {_C}.membros (org_id, nome, email, status, origem) "
            "VALUES (v_org, 'NOC probe', 'noc-probe@example.invalid', 'ativo', 'inventada');"
        ),
        what="a membro with an unknown origem",
        rationale=(
            "origem drives the dashboard's members-by-origin series; an "
            "unlisted value would silently fall out of every breakdown."
        ),
    ),
    _community_probe(
        probe_id="community.membros.one_login_per_membro",
        guard_name="membros_org_user_unique",
        setup_sql=(
            f"INSERT INTO {_C}.membros (org_id, nome, email, status, origem, user_id) "
            "VALUES (v_org, 'A', 'a@example.invalid', 'ativo', 'cadastro', v_org);",
        ),
        attack_sql=(
            f"INSERT INTO {_C}.membros (org_id, nome, email, status, origem, user_id) "
            "VALUES (v_org, 'B', 'b@example.invalid', 'ativo', 'cadastro', v_org);"
        ),
        what="two membros linked to the same login in one org",
        rationale=(
            "get_membro_context resolves the caller's membro by user_id; two "
            "rows would make which plan, payments and grupoterapia seat a "
            "member sees depend on read order."
        ),
    ),
    _community_probe(
        probe_id="community.assinaturas.estado_check",
        guard_name="assinaturas_estado_check",
        setup_sql=(_COMMUNITY_PLANO, _COMMUNITY_MEMBRO),
        attack_sql=(
            f"INSERT INTO {_C}.assinaturas (org_id, membro_id, plano_id, gateway, estado, metodo, ciclo) "
            "VALUES (v_org, v_membro, v_plano, 'asaas', 'suspensa', 'pix', 'mensal');"
        ),
        what="an assinatura in an unknown estado",
        rationale=(
            "Every lifecycle move is validated against the seed "
            "SubscriptionState machine through a fixed pt-BR mapping; a state "
            "outside it could never be moved again, nor be counted in MRR or churn."
        ),
    ),
    _community_probe(
        probe_id="community.lancamentos.one_entrada_per_pagamento",
        guard_name="lancamentos_pagamento_unique",
        setup_sql=(
            *_COMMUNITY_PAGAMENTO_CHAIN,
            f"INSERT INTO {_C}.lancamentos (org_id, tipo, categoria, valor_centavos, data, origem, pagamento_id) "
            "VALUES (v_org, 'entrada', 'assinatura', 700, current_date, 'pagamento', v_pagamento);",
        ),
        attack_sql=(
            f"INSERT INTO {_C}.lancamentos (org_id, tipo, categoria, valor_centavos, data, origem, pagamento_id) "
            "VALUES (v_org, 'entrada', 'assinatura', 700, current_date, 'pagamento', v_pagamento);"
        ),
        what="a second cashflow entrada for one paid charge",
        rationale=(
            "Gateways redeliver webhooks; the unique index is what makes a "
            "replayed charge_paid book revenue once instead of twice."
        ),
    ),
    _community_probe(
        probe_id="community.lancamentos.one_estorno_per_pagamento",
        guard_name="lancamentos_estorno_unique",
        setup_sql=(
            *_COMMUNITY_PAGAMENTO_CHAIN,
            f"INSERT INTO {_C}.lancamentos (org_id, tipo, categoria, valor_centavos, data, origem, estorno_de) "
            "VALUES (v_org, 'saida', 'estorno', 700, current_date, 'estorno', v_pagamento);",
        ),
        attack_sql=(
            f"INSERT INTO {_C}.lancamentos (org_id, tipo, categoria, valor_centavos, data, origem, estorno_de) "
            "VALUES (v_org, 'saida', 'estorno', 700, current_date, 'estorno', v_pagamento);"
        ),
        what="a second cashflow saida for one refund",
        rationale=(
            "Same replay protection on the refund side: one estorno per "
            "refunded charge, however many times the webhook arrives."
        ),
    ),
)


# ---------------------------------------------------------------------------
# Registry — migrations 179-183 (social-wiring, project atendimento-partes-
# imoveis): the CHECK / partial-UNIQUE guards of the atendimento-parties and
# imóvel-junction tables. Each probe borrows deterministic existing rows
# (fail-closed `no_fixture` when absent), runs the forbidden write, and
# classifies by the violated CONSTRAINT_NAME (a CHECK raises
# `check_violation`, a unique index `unique_violation`; both carry the
# constraint/index name). FK columns are filled from real rows because the
# FKs are checked at statement end — after the CHECK / unique guards fire.
# ---------------------------------------------------------------------------

_SW_FIXTURES: dict[str, tuple[str, str]] = {
    "registry": (
        "SELECT org_id, codigo_canonical FROM social_wiring.imovel_registry LIMIT 1",
        "v_org, v_codigo",
    ),
    # `atendimento` supplies the id only (org comes from `registry`, which the
    # (org_id, codigo) FK needs); `atendimento_org` also supplies the org, for
    # the probes that carry no registry fixture.
    "atendimento": (
        "SELECT id FROM social_wiring.atendimentos LIMIT 1",
        "v_atendimento",
    ),
    "atendimento_org": (
        "SELECT org_id, id FROM social_wiring.atendimentos LIMIT 1",
        "v_org, v_atendimento",
    ),
    "cliente": (
        "SELECT id FROM social_wiring.clientes LIMIT 1",
        "v_cliente",
    ),
    # a WhatsApp line (org + id): the FK target of a per-org line config (372)
    "conexao": (
        "SELECT org_id, id FROM social_wiring.whatsapp_connections LIMIT 1",
        "v_org, v_conexao",
    ),
    "empresa": (
        "SELECT id FROM social_wiring.empresas LIMIT 1",
        "v_empresa",
    ),
}


def _sw_junction_probe(
    *,
    probe_id: str,
    guard_name: str,
    migration: str,
    rationale: str,
    fixtures: tuple[str, ...],
    ops_sql: str,
    sqlstate_condition: str,
    what: str,
    tabelas: tuple[str, ...] = (),
) -> GuardProbe:
    """Build a probe over the 179-183 (and 190) guards. `tabelas` names
    schema-qualified tables the probe writes to that a not-yet-applied
    migration creates — each is `no_fixture` when absent, never an
    `ambiguous` "relation does not exist". `fixtures` names entries of
    `_SW_FIXTURES` (every one is `no_fixture` if its source has no row —
    never a silent pass). `ops_sql` is the forbidden write(s); the guard is
    proven only when the violated constraint's NAME is exactly `guard_name`."""
    # Each probe uses at most one org source (`registry` or `atendimento_org`).
    declares = (
        "  v_org uuid;\n  v_codigo text;\n  v_atendimento uuid;\n"
        "  v_cliente uuid;\n  v_empresa uuid;\n  v_conexao uuid;\n  v_constraint text;\n"
    )
    setup = "".join(_table_fixture_check(t) for t in tabelas)
    for name in fixtures:
        select_sql, into_vars = _SW_FIXTURES[name]
        last_var = into_vars.split(",")[-1].strip()
        setup += (
            f"  {select_sql.replace(' FROM ', ' INTO ' + into_vars + ' FROM ', 1)};\n"
            f"  IF {last_var} IS NULL THEN\n"
            f"    RAISE EXCEPTION 'NOC_PROBE:no_fixture: no row for the {name} fixture ({_sql_lit(select_sql)})';\n"
            f"  END IF;\n"
        )
    what_lit = _sql_lit(what)
    guard_lit = _sql_lit(guard_name)
    return GuardProbe(
        id=probe_id,
        product="social-wiring",
        schema=_SW_SCHEMA,
        guard_name=guard_name,
        kind="write_refusal",
        migrations=(migration,),
        rationale=rationale,
        sql=_do_block(f"""
DECLARE
{declares}BEGIN
{setup}  BEGIN
{ops_sql}
    RAISE EXCEPTION 'NOC_PROBE:permitted: {what_lit} succeeded — the guard did not fire';
  EXCEPTION
    WHEN {sqlstate_condition} THEN
      GET STACKED DIAGNOSTICS v_constraint = CONSTRAINT_NAME;
      IF v_constraint = '{guard_lit}' THEN
        RAISE EXCEPTION 'NOC_PROBE:refused: % refused by %', '{what_lit}', v_constraint;
      END IF;
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: refused by an unexpected constraint %', v_constraint;
    WHEN OTHERS THEN
      IF SQLERRM LIKE 'NOC_PROBE:%' THEN
        RAISE;
      END IF;
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
  END;
END;
"""),
    )


_M179 = "179_atendimento_partes_pj_e_certidoes_por_parte.sql"
_M181 = "181_atendimento_imoveis.sql"
_M182 = "182_cliente_imovel_interesses.sql"
_M183 = "183_imovel_proprietarios.sql"
_M436 = "436_proprietario_da_venda.sql"
_M439 = "439_vendedores_do_imovel.sql"
_S = _SW_SCHEMA
_CHECK = "check_violation"
_UNIQ = "unique_violation"

_ATD_IMOVEL_INS = (
    f"    INSERT INTO {_S}.atendimento_imoveis (org_id, atendimento_id, codigo{{extra_cols}})\n"
    "    VALUES (v_org, v_atendimento, v_codigo{extra_vals});"
)
_CLI_INT_INS = (
    f"    INSERT INTO {_S}.cliente_imovel_interesses (org_id, cliente_id, codigo{{extra_cols}})\n"
    "    VALUES (v_org, v_cliente, v_codigo{extra_vals});"
)


def _ins(template: str, extra_cols: str = "", extra_vals: str = "") -> str:
    return template.format(extra_cols=extra_cols, extra_vals=extra_vals)


_ATD_IMOVEL_FX = ("registry", "atendimento")
_CLI_INT_FX = ("registry", "cliente")

_SW_179_183_PROBES: tuple[GuardProbe, ...] = (
    _sw_junction_probe(
        probe_id="atendimento_partes.pessoa_xor_empresa",
        guard_name="atendimento_partes_pessoa_xor_empresa",
        migration=_M179,
        rationale="A party is exactly one of cliente_id / empresa_id; a row with both (or neither) has no defined identity.",
        fixtures=("atendimento_org", "cliente", "empresa"),
        ops_sql=(
            f"    INSERT INTO {_S}.atendimento_partes (org_id, atendimento_id, cliente_id, empresa_id)\n"
            "    VALUES (v_org, v_atendimento, v_cliente, v_empresa);"
        ),
        sqlstate_condition=_CHECK,
        what="an atendimento_partes row with BOTH cliente_id and empresa_id",
    ),
    _sw_junction_probe(
        probe_id="atendimento_partes.one_empresa_per_atendimento",
        guard_name="uq_sw_atendimento_partes_empresa",
        migration=_M179,
        rationale="The same empresa must not be added twice as a party of one atendimento (a double-click, not an intent).",
        fixtures=("atendimento_org", "empresa"),
        ops_sql=(
            f"    INSERT INTO {_S}.atendimento_partes (org_id, atendimento_id, empresa_id)\n"
            "    VALUES (v_org, v_atendimento, v_empresa);\n"
            f"    INSERT INTO {_S}.atendimento_partes (org_id, atendimento_id, empresa_id)\n"
            "    VALUES (v_org, v_atendimento, v_empresa);"
        ),
        sqlstate_condition=_UNIQ,
        what="a second atendimento_partes row for the same (atendimento, empresa)",
    ),
    _sw_junction_probe(
        probe_id="atendimento_imoveis.origem_valida",
        guard_name="atendimento_imoveis_origem_valida",
        migration=_M181,
        rationale="origem drives how the junction row is explained to the user; an unknown value would render as nothing.",
        fixtures=_ATD_IMOVEL_FX,
        ops_sql=_ins(_ATD_IMOVEL_INS, ", origem", ", 'noc_probe_bogus'"),
        sqlstate_condition=_CHECK,
        what="an atendimento_imoveis row with an out-of-vocabulary origem",
    ),
    _sw_junction_probe(
        probe_id="atendimento_imoveis.one_live_per_codigo",
        guard_name="uq_sw_atendimento_imoveis_vivo",
        migration=_M181,
        rationale="One live junction row per (atendimento, código); a duplicate would double-count the imóvel.",
        fixtures=_ATD_IMOVEL_FX,
        ops_sql=_ins(_ATD_IMOVEL_INS) + "\n" + _ins(_ATD_IMOVEL_INS),
        sqlstate_condition=_UNIQ,
        what="two live atendimento_imoveis rows for the same (atendimento, codigo)",
    ),
    _sw_junction_probe(
        probe_id="atendimento_imoveis.one_live_principal",
        guard_name="uq_sw_atendimento_imoveis_principal",
        migration=_M181,
        rationale="At most one live principal imóvel per atendimento; two would make 'the' imóvel ambiguous.",
        fixtures=_ATD_IMOVEL_FX,
        ops_sql=(
            f"    INSERT INTO {_S}.atendimento_imoveis (org_id, atendimento_id, codigo, principal)\n"
            "    VALUES (v_org, v_atendimento, v_codigo, true);\n"
            f"    INSERT INTO {_S}.atendimento_imoveis (org_id, atendimento_id, codigo, principal)\n"
            "    VALUES (v_org, v_atendimento, v_codigo || '-noc-probe', true);"
        ),
        sqlstate_condition=_UNIQ,
        what="two live principal atendimento_imoveis rows for one atendimento",
    ),
    _sw_junction_probe(
        probe_id="cliente_imovel_interesses.origem_valida",
        guard_name="cliente_imovel_interesses_origem_valida",
        migration=_M182,
        rationale="origem drives how the interest is explained; an unknown value would render as nothing.",
        fixtures=_CLI_INT_FX,
        ops_sql=_ins(_CLI_INT_INS, ", origem", ", 'noc_probe_bogus'"),
        sqlstate_condition=_CHECK,
        what="a cliente_imovel_interesses row with an out-of-vocabulary origem",
    ),
    # NOTE: the 182 `cliente_imovel_interesses_lead_unico` CHECK (and its probe) were retired by SW migration 331 --
    # an interesse may carry lead_id AND meta_ads_lead_id (the leads row is the Meta lead's mapped twin). With no
    # CHECK left the probe's insert ran on into the lead_id FK and blocked the 2026-12-06 SW cut, so it is deleted.
    # Guarded registry-wide by tests/test_db_guard_probe_not_retired.py.
    _sw_junction_probe(
        probe_id="cliente_imovel_interesses.one_live_per_codigo",
        guard_name="uq_sw_cliente_imovel_interesses_vivo",
        migration=_M182,
        rationale="One live interest per (cliente, código); a duplicate would double-count the lead.",
        fixtures=_CLI_INT_FX,
        ops_sql=_ins(_CLI_INT_INS) + "\n" + _ins(_CLI_INT_INS),
        sqlstate_condition=_UNIQ,
        what="two live cliente_imovel_interesses rows for the same (cliente, codigo)",
    ),
    _sw_junction_probe(
        probe_id="imovel_proprietarios.origem_valida",
        guard_name="imovel_proprietarios_origem_valida",
        migration=_M183,
        rationale="origem records where the ownership claim came from; an unknown value breaks provenance display.",
        fixtures=("registry", "cliente"),
        ops_sql=(
            f"    INSERT INTO {_S}.imovel_proprietarios (org_id, codigo, cliente_id, origem)\n"
            "    VALUES (v_org, v_codigo, v_cliente, 'noc_probe_bogus');"
        ),
        sqlstate_condition=_CHECK,
        what="an imovel_proprietarios row with an out-of-vocabulary origem",
    ),
    _sw_junction_probe(
        probe_id="imovel_proprietarios.pessoa_xor_empresa",
        guard_name="imovel_proprietarios_pessoa_xor_empresa",
        migration=_M183,
        rationale="An owner is exactly one of cliente / empresa; both-or-neither has no defined identity.",
        fixtures=("registry", "cliente", "empresa"),
        ops_sql=(
            f"    INSERT INTO {_S}.imovel_proprietarios (org_id, codigo, cliente_id, empresa_id)\n"
            "    VALUES (v_org, v_codigo, v_cliente, v_empresa);"
        ),
        sqlstate_condition=_CHECK,
        what="an imovel_proprietarios row with BOTH cliente_id and empresa_id",
    ),
    _sw_junction_probe(
        probe_id="imovel_proprietarios.one_live_cliente_per_codigo",
        guard_name="uq_sw_imovel_proprietarios_cliente_vivo",
        migration=_M183,
        rationale="One live ownership row per (imóvel, cliente) within an org.",
        fixtures=("registry", "cliente"),
        ops_sql=(
            f"    INSERT INTO {_S}.imovel_proprietarios (org_id, codigo, cliente_id)\n"
            "    VALUES (v_org, v_codigo, v_cliente);\n"
            f"    INSERT INTO {_S}.imovel_proprietarios (org_id, codigo, cliente_id)\n"
            "    VALUES (v_org, v_codigo, v_cliente);"
        ),
        sqlstate_condition=_UNIQ,
        what="two live imovel_proprietarios rows for the same (codigo, cliente)",
    ),
    _sw_junction_probe(
        probe_id="imovel_proprietarios.one_live_empresa_per_codigo",
        guard_name="uq_sw_imovel_proprietarios_empresa_vivo",
        migration=_M183,
        rationale="One live ownership row per (imóvel, empresa) within an org.",
        fixtures=("registry", "empresa"),
        ops_sql=(
            f"    INSERT INTO {_S}.imovel_proprietarios (org_id, codigo, empresa_id)\n"
            "    VALUES (v_org, v_codigo, v_empresa);\n"
            f"    INSERT INTO {_S}.imovel_proprietarios (org_id, codigo, empresa_id)\n"
            "    VALUES (v_org, v_codigo, v_empresa);"
        ),
        sqlstate_condition=_UNIQ,
        what="two live imovel_proprietarios rows for the same (codigo, empresa)",
    ),
    _sw_junction_probe(
        probe_id="imovel_proprietarios.venda_com_processo",
        guard_name="imovel_proprietarios_venda_com_processo",
        migration=_M436,
        rationale="An owner registered from a sale (origem venda) names the sale that established it, and no other origem names one: "
                  "the seller<->owner link stays traceable both ways (owner 2026-12-18).",
        fixtures=("registry", "cliente"),
        ops_sql=(
            f"    INSERT INTO {_S}.imovel_proprietarios (org_id, codigo, cliente_id, origem)\n"
            "    VALUES (v_org, v_codigo, v_cliente, 'venda');"
        ),
        sqlstate_condition=_CHECK,
        what="an imovel_proprietarios row of origem venda without the sale (processo_id) that established it",
    ),
    _sw_junction_probe(
        probe_id="proprietario_cadastro.pessoa_xor_empresa",
        guard_name="proprietario_cadastro_pessoa_xor_empresa",
        migration=_M439,
        rationale="An owner record describes exactly one person or one company.",
        fixtures=("registry", "cliente", "empresa"),
        tabelas=("social_wiring.proprietario_cadastro",),
        ops_sql=(
            f"    INSERT INTO {_S}.proprietario_cadastro (org_id, cliente_id, empresa_id)\n"
            "    VALUES (v_org, v_cliente, v_empresa);"
        ),
        sqlstate_condition=_CHECK,
        what="a proprietario_cadastro row with BOTH cliente_id and empresa_id",
    ),
    _sw_junction_probe(
        probe_id="proprietario_cadastro.um_por_cliente",
        guard_name="uq_sw_proprietario_cadastro_cliente",
        migration=_M439,
        rationale="One owner record per person: a second one would split what we know of the same owner.",
        fixtures=("registry", "cliente"),
        tabelas=("social_wiring.proprietario_cadastro",),
        ops_sql=(
            f"    INSERT INTO {_S}.proprietario_cadastro (org_id, cliente_id)\n"
            "    VALUES (v_org, v_cliente);\n"
            f"    INSERT INTO {_S}.proprietario_cadastro (org_id, cliente_id)\n"
            "    VALUES (v_org, v_cliente);"
        ),
        sqlstate_condition=_UNIQ,
        what="two proprietario_cadastro rows for the same person",
    ),
    _sw_junction_probe(
        probe_id="proprietario_cadastro.um_por_empresa",
        guard_name="uq_sw_proprietario_cadastro_empresa",
        migration=_M439,
        rationale="One owner record per company: a second one would split what we know of the same owner.",
        fixtures=("registry", "empresa"),
        tabelas=("social_wiring.proprietario_cadastro",),
        ops_sql=(
            f"    INSERT INTO {_S}.proprietario_cadastro (org_id, empresa_id)\n"
            "    VALUES (v_org, v_empresa);\n"
            f"    INSERT INTO {_S}.proprietario_cadastro (org_id, empresa_id)\n"
            "    VALUES (v_org, v_empresa);"
        ),
        sqlstate_condition=_UNIQ,
        what="two proprietario_cadastro rows for the same company",
    ),
    _sw_junction_probe(
        probe_id="proprietario_cadastro.um_por_codigo_do_vista",
        guard_name="uq_sw_proprietario_cadastro_vista",
        migration=_M439,
        rationale="One Vista owner is one of our records: the import reads this link to never create the same person twice.",
        fixtures=("registry", "cliente", "empresa"),
        tabelas=("social_wiring.proprietario_cadastro",),
        ops_sql=(
            f"    INSERT INTO {_S}.proprietario_cadastro (org_id, cliente_id, vista_codigo)\n"
            "    VALUES (v_org, v_cliente, 'noc_probe');\n"
            f"    INSERT INTO {_S}.proprietario_cadastro (org_id, empresa_id, vista_codigo)\n"
            "    VALUES (v_org, v_empresa, 'noc_probe');"
        ),
        sqlstate_condition=_UNIQ,
        what="two proprietario_cadastro rows for the same Vista owner code",
    ),
    _sw_junction_probe(
        probe_id="imovel_vendedores_vista.status_valido",
        guard_name="imovel_vendedores_vista_status_valido",
        migration=_M439,
        rationale="The status decides whether the job reads Vista again; an unknown value would stop or repeat the reads silently.",
        fixtures=("registry",),
        tabelas=("social_wiring.imovel_vendedores_vista",),
        ops_sql=(
            f"    INSERT INTO {_S}.imovel_vendedores_vista (org_id, codigo, status)\n"
            "    VALUES (v_org, 'NOC-PROBE', 'noc_probe_bogus');"
        ),
        sqlstate_condition=_CHECK,
        what="an imovel_vendedores_vista row with an out-of-vocabulary status",
    ),
)


# ---------------------------------------------------------------------------
# Migration 190 — aditivos (amendments to a signed contract). Every probe
# self-provisions its own contract → aditivo chain inside the rolled-back
# transaction through data-modifying CTEs (one statement each), borrowing
# only an existing atendimento (and its org).
# ---------------------------------------------------------------------------

_M190 = "190_contrato_aditivos.sql"
_M190_TABELAS = (
    f"{_S}.atendimento_contrato_aditivos",
    f"{_S}.atendimento_contrato_aditivo_parcelas",
    f"{_S}.atendimento_contrato_aditivo_versoes",
)
_M190_CONTRATO_CTE = (
    f"    WITH c AS (INSERT INTO {_S}.atendimento_contratos (org_id, atendimento_id, titulo)\n"
    "               VALUES (v_org, v_atendimento, 'noc probe aditivo') RETURNING id)"
)
_M190_ADITIVO_CTE = (
    _M190_CONTRATO_CTE + ",\n"
    f"    a AS (INSERT INTO {_S}.atendimento_contrato_aditivos (org_id, atendimento_id, contrato_id, ordinal)\n"
    "          SELECT v_org, v_atendimento, c.id, 1 FROM c RETURNING id)"
)
_M190_VERSAO_COLS = (
    f"    INSERT INTO {_S}.atendimento_contrato_aditivo_versoes\n"
    "      (org_id, aditivo_id, storage_path, nome_original, mime_type, tamanho_bytes, tipo_documento,\n"
    "       numero, origem, contexto_sha256, docx_storage_path, docx_tamanho_bytes, revisado_por, revisado_em)\n"
)

_SW_190_PROBES: tuple[GuardProbe, ...] = (
    _sw_junction_probe(
        probe_id="contrato_aditivos.ordinal_never_reused",
        guard_name="uq_sw_contrato_aditivos_ordinal",
        migration=_M190,
        rationale="'o Segundo Termo Aditivo' must keep naming one instrument: an ordinal is never reused within a contract, deleted rows included.",
        fixtures=("atendimento_org",),
        tabelas=_M190_TABELAS,
        ops_sql=(
            _M190_CONTRATO_CTE + "\n"
            f"    INSERT INTO {_S}.atendimento_contrato_aditivos (org_id, atendimento_id, contrato_id, ordinal)\n"
            "    SELECT v_org, v_atendimento, c.id, 1 FROM c UNION ALL SELECT v_org, v_atendimento, c.id, 1 FROM c;"
        ),
        sqlstate_condition=_UNIQ,
        what="two aditivos of one contract with the same ordinal",
    ),
    _sw_junction_probe(
        probe_id="contrato_aditivo_parcelas.ordem_unique",
        guard_name="uq_sw_contrato_aditivo_parcelas_ordem",
        migration=_M190,
        rationale="The printed 'Parcela NN' numbering rests on a distinct ordem per parcela of the restated schedule.",
        fixtures=("atendimento_org",),
        tabelas=_M190_TABELAS,
        ops_sql=(
            _M190_ADITIVO_CTE + "\n"
            f"    INSERT INTO {_S}.atendimento_contrato_aditivo_parcelas (org_id, aditivo_id, tipo, valor, ordem)\n"
            "    SELECT v_org, a.id, 'sinal', 1, 0 FROM a UNION ALL SELECT v_org, a.id, 'direta', 1, 0 FROM a;"
        ),
        sqlstate_condition=_UNIQ,
        what="two parcelas of one aditivo with the same ordem",
    ),
    _sw_junction_probe(
        probe_id="contrato_aditivo_versoes.numero_never_reused",
        guard_name="uq_sw_contrato_aditivo_versoes_numero",
        migration=_M190,
        rationale="'versão 2' of an aditivo must keep naming the same bytes; numero is never reused.",
        fixtures=("atendimento_org",),
        tabelas=_M190_TABELAS,
        ops_sql=(
            _M190_ADITIVO_CTE + "\n" + _M190_VERSAO_COLS
            + "    SELECT v_org, a.id, 'noc/probe', 'p.pdf', 'application/pdf', 1, 'aditivo', 1, 'upload', NULL::text, NULL::text, NULL::bigint, NULL::uuid, NULL::timestamptz FROM a\n"
            "    UNION ALL SELECT v_org, a.id, 'noc/probe2', 'p.pdf', 'application/pdf', 1, 'aditivo', 1, 'upload', NULL::text, NULL::text, NULL::bigint, NULL::uuid, NULL::timestamptz FROM a;"
        ),
        sqlstate_condition=_UNIQ,
        what="two versions of one aditivo with the same numero",
    ),
    _sw_junction_probe(
        probe_id="contrato_aditivo_versoes.gerado_born_complete",
        guard_name="atendimento_contrato_aditivo_versoes_gerado_completo",
        migration=_M190,
        rationale="A generated aditivo version is born with its PDF, its .docx sibling and the snapshot hash in ONE insert — never completed later.",
        fixtures=("atendimento_org",),
        tabelas=_M190_TABELAS,
        ops_sql=(
            _M190_ADITIVO_CTE + "\n" + _M190_VERSAO_COLS
            + "    SELECT v_org, a.id, 'noc/probe', 'p.pdf', 'application/pdf', 1, 'aditivo', 1, 'gerado', NULL::text, NULL::text, NULL::bigint, NULL::uuid, NULL::timestamptz FROM a;"
        ),
        sqlstate_condition=_CHECK,
        what="a gerado aditivo version without its snapshot hash and .docx",
    ),
    _sw_junction_probe(
        probe_id="contrato_aditivo_versoes.revisado_par",
        guard_name="atendimento_contrato_aditivo_versoes_revisado_par",
        migration=_M190,
        rationale="A legal-review approval names WHO and WHEN together; a reviewer without a timestamp is not an approval.",
        fixtures=("atendimento_org",),
        tabelas=_M190_TABELAS,
        ops_sql=(
            _M190_ADITIVO_CTE + "\n" + _M190_VERSAO_COLS
            + "    SELECT v_org, a.id, 'noc/probe', 'p.pdf', 'application/pdf', 1, 'aditivo', 1, 'upload', NULL::text, NULL::text, NULL::bigint, gen_random_uuid(), NULL::timestamptz FROM a;"
        ),
        sqlstate_condition=_CHECK,
        what="an aditivo version with revisado_por but no revisado_em",
    ),
)


_M192 = "192_parcela_divisao_fgts_quitacao_boleto.sql"

#: Migration 192 — the contract payment shapes (social-wiring). Each probe
#: writes the forbidden row inside the rolled-back transaction, against a
#: borrowed atendimento (`atendimento_org` fixture).
_SW_192_PROBES: tuple[GuardProbe, ...] = (
    _sw_junction_probe(
        probe_id="atendimento_parcela_favorecidos.valor_ou_percentual",
        guard_name="atendimento_parcela_favorecidos_valor_ou_percentual",
        migration=_M192,
        rationale=(
            "A share of a divided parcela is a valor OR a percentual of it; with both, "
            "the contract would print two possibly-contradictory amounts for one payee."
        ),
        fixtures=("atendimento_org",),
        tabelas=(f"{_S}.atendimento_parcela_favorecidos",),
        ops_sql=(
            f"    WITH p AS (\n"
            f"      INSERT INTO {_S}.atendimento_negociacao_parcelas (org_id, atendimento_id, tipo, valor)\n"
            "      VALUES (v_org, v_atendimento, 'sinal', 1) RETURNING id\n"
            "    )\n"
            f"    INSERT INTO {_S}.atendimento_parcela_favorecidos (org_id, parcela_id, valor, percentual)\n"
            "    SELECT v_org, p.id, 1, 50 FROM p;"
        ),
        sqlstate_condition=_CHECK,
        what="a parcela share carrying both valor and percentual",
    ),
    _sw_junction_probe(
        probe_id="atendimento_negociacao_parcelas.valor_fgts_so_no_financiamento",
        guard_name="atendimento_negociacao_parcelas_valor_fgts_check",
        migration=_M192,
        rationale=(
            "valor_fgts is the FGTS portion of the FINANCING parcela; on any other tipo the "
            "generator would have no line to print it in."
        ),
        fixtures=("atendimento_org",),
        ops_sql=(
            f"    INSERT INTO {_S}.atendimento_negociacao_parcelas (org_id, atendimento_id, tipo, valor, valor_fgts)\n"
            "    VALUES (v_org, v_atendimento, 'sinal', 100, 10);"
        ),
        sqlstate_condition=_CHECK,
        what="a non-financiamento parcela with valor_fgts",
    ),
    _sw_junction_probe(
        probe_id="atendimento_negociacao_termos.onus_quitacao_vocabulario",
        guard_name="atendimento_negociacao_termos_onus_quitacao_check",
        migration=_M192,
        rationale=(
            "onus_quitacao picks the ÔNUS clause wording; an unknown value has no wording "
            "and the generator would refuse every contract of the deal."
        ),
        fixtures=("atendimento_org",),
        ops_sql=(
            f"    INSERT INTO {_S}.atendimento_negociacao_termos (atendimento_id, org_id, onus_quitacao)\n"
            "    VALUES (v_atendimento, v_org, 'noc_probe_bogus');"
        ),
        sqlstate_condition=_CHECK,
        what="an out-of-vocabulary onus_quitacao",
    ),
)



_M201 = "201_termos_posse_data_fixa.sql"

#: Migration 201 — the imóvel's posse on a fixed calendar date.
_SW_201_PROBES: tuple[GuardProbe, ...] = (
    _sw_junction_probe(
        probe_id="atendimento_negociacao_termos.posse_marco_vocabulario",
        guard_name="atendimento_negociacao_termos_posse_marco_check",
        migration=_M201,
        rationale=(
            "posse_marco picks the posse clause wording; an unknown value has no wording "
            "and the generator would refuse every contract of the deal."
        ),
        fixtures=("atendimento_org",),
        ops_sql=(
            f"    INSERT INTO {_S}.atendimento_negociacao_termos (atendimento_id, org_id, posse_marco)\n"
            "    VALUES (v_atendimento, v_org, 'noc_probe_bogus');"
        ),
        sqlstate_condition=_CHECK,
        what="an out-of-vocabulary posse_marco",
    ),
    _sw_junction_probe(
        probe_id="atendimento_negociacao_termos.posse_marco_data_pareados",
        guard_name="atendimento_negociacao_termos_posse_marco_data",
        migration=_M201,
        rationale=(
            "A fixed-date posse prints its date; a data_fixa marco without posse_data (or a "
            "posse_data under another marco) would print a clause the operator never wrote."
        ),
        fixtures=("atendimento_org",),
        ops_sql=(
            f"    INSERT INTO {_S}.atendimento_negociacao_termos (atendimento_id, org_id, posse_marco)\n"
            "    VALUES (v_atendimento, v_org, 'data_fixa');"
        ),
        sqlstate_condition=_CHECK,
        what="a data_fixa posse_marco without posse_data",
    ),
)


_M207 = "207_termos_clausulas_extras.sql"

#: Migration 207 — per-clause special conditions + per-deal posse multa override.
_SW_207_PROBES: tuple[GuardProbe, ...] = (
    _sw_junction_probe(
        probe_id="atendimento_negociacao_termos.clausulas_extras_objeto_json",
        guard_name="atendimento_negociacao_termos_clausulas_extras_objeto",
        migration=_M207,
        rationale=(
            "clausulas_extras is a map clause-key -> {texto, modo}; a JSON array or scalar has "
            "no clause keys and the generator would read garbage as bespoke contract text."
        ),
        fixtures=("atendimento_org",),
        ops_sql=(
            f"    INSERT INTO {_S}.atendimento_negociacao_termos (atendimento_id, org_id, clausulas_extras)\n"
            "    VALUES (v_atendimento, v_org, '[]'::jsonb);"
        ),
        sqlstate_condition=_CHECK,
        what="a clausulas_extras that is a JSON array instead of an object",
    ),
    _sw_junction_probe(
        probe_id="atendimento_negociacao_termos.posse_multa_diaria_positiva",
        guard_name="atendimento_negociacao_termos_posse_multa_diaria_positiva",
        migration=_M207,
        rationale=(
            "A per-deal daily posse fine is NULL (office default) or a positive amount; "
            "zero or negative would print a contractual penalty of nothing."
        ),
        fixtures=("atendimento_org",),
        ops_sql=(
            f"    INSERT INTO {_S}.atendimento_negociacao_termos (atendimento_id, org_id, posse_multa_diaria)\n"
            "    VALUES (v_atendimento, v_org, 0);"
        ),
        sqlstate_condition=_CHECK,
        what="a zero per-deal posse_multa_diaria",
    ),
)


_M_PROPOSTAS = "222_atendimento_propostas.sql"  # rename with the migration file at integrate


def _proposta_ins(extra_cols: str = "", extra_vals: str = "") -> str:
    return (
        f"    INSERT INTO {_S}.atendimento_propostas "
        f"(org_id, atendimento_id, cliente_id, imovel_codigo{extra_cols})\n"
        f"    VALUES (v_org, v_atendimento, gen_random_uuid(), 'NOC_PROBE'{extra_vals});"
    )


#: atendimento_propostas (sw-lead-to-contract CONTRACT §4.1).
_SW_PROPOSTAS_PROBES: tuple[GuardProbe, ...] = (
    _sw_junction_probe(
        probe_id="atendimento_propostas.status_valido",
        guard_name="atendimento_propostas_status_valido",
        migration=_M_PROPOSTAS,
        rationale="status drives which edits/transitions a proposta allows; an unknown value would be neither open nor closed.",
        fixtures=("atendimento_org",),
        ops_sql=_proposta_ins(", status", ", 'noc_probe_bogus'"),
        sqlstate_condition=_CHECK,
        what="an atendimento_propostas row with an out-of-vocabulary status",
        tabelas=(f"{_S}.atendimento_propostas",),
    ),
    _sw_junction_probe(
        probe_id="atendimento_propostas.valor_positivo",
        guard_name="atendimento_propostas_valor_positivo",
        migration=_M_PROPOSTAS,
        rationale="An offer of zero or less is not an offer; the contract's price would print as nothing.",
        fixtures=("atendimento_org",),
        ops_sql=_proposta_ins(", valor_proposto", ", 0"),
        sqlstate_condition=_CHECK,
        what="a zero valor_proposto",
        tabelas=(f"{_S}.atendimento_propostas",),
    ),
    _sw_junction_probe(
        probe_id="atendimento_propostas.one_aceita_per_atendimento",
        guard_name="uq_sw_atendimento_propostas_uma_aceita",
        migration=_M_PROPOSTAS,
        rationale="The live negotiation set holds one imóvel and one set of terms; two accepted propostas would be two answers to what is being sold.",
        fixtures=("atendimento_org",),
        ops_sql=_proposta_ins(", status", ", 'aceita'") + "\n" + _proposta_ins(", status", ", 'aceita'"),
        sqlstate_condition=_UNIQ,
        what="two accepted atendimento_propostas for one atendimento",
        tabelas=(f"{_S}.atendimento_propostas",),
    ),
)


# ---------------------------------------------------------------------------
# Registry — sw-lead-to-contract S6 (CONTRACT §8 / §8.6 / §8.7): manual
# captação (226) and possível duplicado + the manual<->Vista link (228).
# Each probe borrows one existing `imovel_registry` row for (org, código) and
# lists a table its OWN migration creates in `tabelas`, so a not-yet-applied
# migration is `no_fixture` (never `ambiguous`) — including the two registry
# probes, whose `vinculado_a` column ships in 228 alongside
# `imovel_vinculo_eventos`. CHECKs fire before the statement-end FK checks;
# the two UNIQUE probes self-provision registry rows so their FKs hold.
# ---------------------------------------------------------------------------

_M_CAPTACAO = "226_imovel_captacao_manual.sql"
_M_DUPLICATAS = "228_imovel_duplicatas.sql"
_T_CAPTACAO = f"{_S}.imovel_captacao"
_T_DUPLICATAS = f"{_S}.imovel_duplicata_candidatos"
_T_VINCULO_EVENTOS = f"{_S}.imovel_vinculo_eventos"


def _captacao_ins(col: str, val: str) -> str:
    return (
        f"    INSERT INTO {_S}.imovel_captacao (org_id, codigo_canonical, {col})\n"
        f"    VALUES (v_org, v_codigo, {val});"
    )


def _duplicata_ins(cols: str, vals: str) -> str:
    return (
        f"    INSERT INTO {_S}.imovel_duplicata_candidatos (org_id, codigo_manual, {cols})\n"
        f"    VALUES (v_org, v_codigo, {vals});"
    )


def _registry_ins(codigo: str, vinculado_a_sql: str = "NULL") -> str:
    return (
        f"    INSERT INTO {_S}.imovel_registry (org_id, codigo_canonical, vinculado_a)\n"
        f"    VALUES (v_org, '{codigo}', {vinculado_a_sql});"
    )


_REG_PROBE_TARGET = (
    f"(SELECT id FROM {_S}.imovel_registry "
    "WHERE org_id = v_org AND codigo_canonical = 'NOC_PROBE_T')"
)

_M231 = "231_intermediario_documento_canonico.sql"


def _intermediario_ins(cols: str, vals: str) -> str:
    return (
        f"    INSERT INTO {_S}.atendimento_intermediarios (org_id, atendimento_id, nome, tipo, {cols})\n"
        f"    VALUES (v_org, v_atendimento, 'NOC_PROBE', 'percentual', {vals});"
    )


#: Migration 231 — the intermediary document CHECKs on the CANONICAL
#: (punctuated) form. Before 231 they demanded bare digits while the service
#: wrote punctuated ones (canonical identifiers, 2026-10-01), so every save
#: of an intermediary with a document was refused in production. Each probe
#: writes the OLD bare shape and must now be refused.
_SW_231_PROBES: tuple[GuardProbe, ...] = (
    _sw_junction_probe(
        probe_id="atendimento_intermediarios.documento_formato",
        guard_name="atendimento_intermediarios_documento_formato",
        migration=_M231,
        rationale=(
            "The intermediary's CPF/CNPJ is printed into the contract; only the canonical "
            "punctuated form the service writes may be stored, never a bare digit string."
        ),
        fixtures=("atendimento_org",),
        tabelas=(f"{_S}.atendimento_intermediarios",),
        ops_sql=_intermediario_ins("pessoa_tipo, documento", "'pf', '11144477735'"),
        sqlstate_condition=_CHECK,
        what="a pf intermediary whose documento is bare digits",
    ),
    _sw_junction_probe(
        probe_id="atendimento_intermediarios.representante_cpf_formato",
        guard_name="atendimento_intermediarios_representante_cpf_formato",
        migration=_M231,
        rationale=(
            "The PJ representative's CPF is printed into the contract; only the canonical "
            "punctuated form may be stored."
        ),
        fixtures=("atendimento_org",),
        tabelas=(f"{_S}.atendimento_intermediarios",),
        ops_sql=_intermediario_ins("representante_cpf", "'11144477735'"),
        sqlstate_condition=_CHECK,
        what="an intermediary whose representante_cpf is bare digits",
    ),
)


_M_TRANSACOES = "266_imovel_transacoes.sql"
_T_TRANSACOES = f"{_S}.imovel_transacoes"


def _transacao_ins(**over: str) -> str:
    """A valid imovel_transacoes row with the named columns overridden by SQL literals."""
    cols = {"valor_transacao": "1", "fonte": "'manual'", "fonte_ref": "'NOC_PROBE'", **over}
    return (
        f"    INSERT INTO {_S}.imovel_transacoes (org_id, {', '.join(cols)})\n"
        f"    VALUES (v_org, {', '.join(cols.values())});"
    )


def _transacao_probe(probe_id: str, guard: str, rationale: str, ops_sql: str, what: str,
                     sqlstate: str = _CHECK) -> GuardProbe:
    return _sw_junction_probe(
        probe_id=f"imovel_transacoes.{probe_id}", guard_name=guard, migration=_M_TRANSACOES,
        rationale=rationale, fixtures=("registry",), ops_sql=ops_sql, sqlstate_condition=sqlstate,
        what=what, tabelas=(_T_TRANSACOES,),
    )


#: Migration 266 -- the closing-price ledger the price evaluator trains/validates on. A bad row here
#: would silently poison every comparable, so each guard is proven by writing the forbidden row.
_SW_TRANSACOES_PROBES: tuple[GuardProbe, ...] = (
    _transacao_probe("tipo_valido", "imovel_transacoes_tipo_valido",
                     "Only venda is modelled; another tipo would mix rentals into sale comparables.",
                     _transacao_ins(tipo="'noc_probe_bogus'"), "a transacao with an unknown tipo"),
    _transacao_probe("fonte_valida", "imovel_transacoes_fonte_valida",
                     "The source decides how far a price is trusted; an unknown one has no trust level.",
                     _transacao_ins(fonte="'noc_probe_bogus'"), "a transacao with an unknown fonte"),
    _transacao_probe("vinculo_valido", "imovel_transacoes_vinculo_valido",
                     "Only pendente/confirmado/rejeitado exist; another value is neither reviewed nor used.",
                     _transacao_ins(vinculo_status="'noc_probe_bogus'"), "a transacao with an unknown vinculo_status"),
    _transacao_probe("valor_positivo", "imovel_transacoes_valor_positivo",
                     "A zero or negative closing price would drag every comparable median.",
                     _transacao_ins(valor_transacao="0"), "a transacao with valor_transacao = 0"),
    _transacao_probe("anunciado_positivo", "imovel_transacoes_anunciado_positivo",
                     "A non-positive asking price would make every sale look like a discount of infinity.",
                     _transacao_ins(valor_anunciado_ultimo="0"), "a transacao with valor_anunciado_ultimo = 0"),
    _transacao_probe("parcelas_validas", "imovel_transacoes_parcelas_validas",
                     "A negative instalment count is a parsing error that must not reach the evaluator.",
                     _transacao_ins(n_parcelas="-1"), "a transacao with n_parcelas = -1"),
    _transacao_probe("confirmado_exige_codigo", "imovel_transacoes_confirmado_exige_codigo",
                     "A confirmed link without an imóvel would be counted as ground truth for nothing.",
                     _transacao_ins(vinculo_status="'confirmado'"), "a confirmed transacao with no codigo_canonical"),
    _transacao_probe("fonte_ref_unica", "uq_imovel_transacoes_org_fonte_ref",
                     "One row per (org, fonte, fonte_ref) is what makes the importer's re-run idempotent.",
                     _transacao_ins() + "\n" + _transacao_ins(), "two transacoes for the same (fonte, fonte_ref)",
                     sqlstate=_UNIQ),
)


_M_JULIA = "267_lais_fundacao.sql"
_T_JULIA = (f"{_S}.julia_contatos", f"{_S}.julia_interacoes", f"{_S}.julia_acoes_aplicadas", f"{_S}.julia_eventos")
_JULIA_CONEXAO = "'00000000-0000-4000-8000-000000000267'"


def _julia_contato_ins(extra_cols: str = "", extra_vals: str = "") -> str:
    cols = f", {extra_cols}" if extra_cols else ""
    vals = f", {extra_vals}" if extra_vals else ""
    return (
        f"    INSERT INTO {_S}.julia_contatos (org_id, connection_id, chat_id{cols})\n"
        f"    VALUES (v_org, {_JULIA_CONEXAO}, 'noc_probe'{vals});"
    )


def _julia_child_ins(table: str, cols: str, vals: str) -> str:
    """Insert a probe contato, then a child row pointing at it (all rolled back)."""
    return (
        f"    INSERT INTO {_S}.{table} (org_id, contato_id, {cols})\n"
        f"    SELECT v_org, id, {vals} FROM {_S}.julia_contatos\n"
        f"    WHERE org_id = v_org AND connection_id = {_JULIA_CONEXAO} AND chat_id = 'noc_probe';"
    )


def _julia_probe(probe_id: str, guard: str, rationale: str, ops_sql: str, cond: str, what: str) -> GuardProbe:
    return _sw_junction_probe(
        probe_id=f"julia.{probe_id}", guard_name=guard, migration=_M_JULIA, rationale=rationale,
        fixtures=("registry",), ops_sql=ops_sql, sqlstate_condition=cond, what=what, tabelas=_T_JULIA,
    )


#: Migration 267 -- the Julia foundation (contatos / interacoes / acoes aplicadas / eventos). Unapplied
#: guards read `no_fixture` (the tables do not exist yet) and must read `refused` once applied.
_SW_JULIA_PROBES: tuple[GuardProbe, ...] = (
    _julia_probe(
        "contatos.status_envio_valido", "julia_contatos_status_envio_valido",
        "status_envio drives the 'Enviado ao SW' column and the retry button; a free-text value would be "
        "neither shown nor retried.",
        _julia_contato_ins("status_envio", "'noc_probe_bogus'"), _CHECK, "a julia_contato with an unknown status_envio",
    ),
    _julia_probe(
        "contatos.um_por_chat", "julia_contatos_org_conexao_chat_uq",
        "One contato per (org, connection, chat): a second row would fork the person's slots, gen and "
        "episodes, and the stale guard would read the wrong gen.",
        _julia_contato_ins() + "\n" + _julia_contato_ins(), _UNIQ, "two julia_contatos for the same chat",
    ),
    _julia_probe(
        "interacoes.uma_aberta", "julia_interacoes_uma_aberta_uq",
        "At most one OPEN episode per contato: two concurrent inbound turns must not open two, or the "
        "summary would be written to an arbitrary one.",
        _julia_contato_ins() + "\n" + _julia_child_ins("julia_interacoes", "iniciada_at", "now()") + "\n"
        + _julia_child_ins("julia_interacoes", "iniciada_at", "now()"),
        _UNIQ, "two open julia_interacoes for one contato",
    ),
    _julia_probe(
        "acoes.lote_seq_unico", "julia_acoes_aplicadas_lote_seq_uq",
        "The idempotency ledger: (org, lote_hash, seq) unique is what makes a replayed batch apply "
        "nothing twice (a duplicated qualificar_lead would create two leads).",
        _julia_contato_ins() + "\n" + _julia_child_ins("julia_acoes_aplicadas", "lote_hash, seq, tipo", "'noc_probe', 1, 'salvar_slots'")
        + "\n" + _julia_child_ins("julia_acoes_aplicadas", "lote_hash, seq, tipo", "'noc_probe', 1, 'salvar_slots'"),
        _UNIQ, "the same action applied twice for one (lote_hash, seq)",
    ),
    _julia_probe(
        "eventos.tipo_valido", "julia_eventos_tipo_valido",
        "The event type becomes a notification kind ('julia_' || tipo); a malformed token would mint an "
        "unroutable category.",
        f"    INSERT INTO {_S}.julia_eventos (org_id, tipo)\n    VALUES (v_org, 'NOC PROBE BOGUS');",
        _CHECK, "a julia_evento with a malformed tipo",
    ),
    # Migration 268 -- wave 1 Conhecimento: the closed set of knowledge sections.
    _sw_junction_probe(
        probe_id="julia.conhecimento.secao_valida", guard_name="julia_conhecimento_secao_valida",
        migration="268_lais_conhecimento.sql",
        rationale="`secao` selects the pydantic model that validates `dados` and the render block; an unknown "
        "one would be stored unvalidated and never rendered.",
        fixtures=("registry",),
        ops_sql=f"    INSERT INTO {_S}.julia_conhecimento_secoes (org_id, secao)\n    VALUES (v_org, 'noc_probe_bogus');",
        sqlstate_condition=_CHECK, what="a julia_conhecimento_secoes row with an unknown secao",
        tabelas=(f"{_S}.julia_conhecimento_secoes",),
    ),
)


_M_PERGUNTAS = "269_lais_perguntas.sql"
_T_PERGUNTAS = (f"{_S}.julia_perguntas_org", f"{_S}.julia_perguntas_catalogo")
_PERGUNTAS_ORG = "'00000000-0000-4000-8000-000000000269'"


def _perguntas_ins(limit: int, offset: int, qualificatoria: bool) -> str:
    """Insert `limit` catalogue questions for the synthetic probe org, starting at catalogue position
    `offset` (all rolled back). `objetivo` sorts first, so it rides in the first batch."""
    return (
        f"    INSERT INTO {_S}.julia_perguntas_org (org_id, chave, qualificatoria)\n"
        f"    SELECT {_PERGUNTAS_ORG}, chave, {'true' if qualificatoria else 'false'}\n"
        f"    FROM {_S}.julia_perguntas_catalogo ORDER BY ordem LIMIT {limit} OFFSET {offset};"
    )


def _perguntas_probe(probe_id: str, guard: str, rationale: str, ops_sql: str, what: str) -> GuardProbe:
    return _sw_junction_probe(
        probe_id=f"julia.perguntas.{probe_id}", guard_name=guard, migration=_M_PERGUNTAS, rationale=rationale,
        fixtures=(), ops_sql=ops_sql, sqlstate_condition=_CHECK, what=what, tabelas=_T_PERGUNTAS,
    )


#: Migration 269 -- the limits trigger on julia_perguntas_org (<= 8 active, <= 5 qualifying, `objetivo`
#: locked). The probe org is synthetic (no FK on org_id), so nothing depends on a real tenant row.
_SW_PERGUNTAS_PROBES: tuple[GuardProbe, ...] = (
    _perguntas_probe(
        "limite_ativas", "julia_perguntas_org_limites",
        "More than 8 active questions bloat every turn's prompt and break the 'max 8' contract the "
        "Perguntas page promises.",
        _perguntas_ins(8, 0, False) + "\n" + _perguntas_ins(1, 8, False), "a 9th active pergunta for one org",
    ),
    _perguntas_probe(
        "limite_qualificatorias", "julia_perguntas_org_limites",
        "A 6th qualifying question would make 'ready to send' unreachable for most leads.",
        _perguntas_ins(5, 0, True) + "\n" + _perguntas_ins(1, 5, True), "a 6th qualifying pergunta for one org",
    ),
    _perguntas_probe(
        "objetivo_obrigatorio", "julia_perguntas_org_objetivo_obrigatorio",
        "`objetivo` decides compra vs aluguel; without it Julia cannot route the conversation.",
        _perguntas_ins(1, 0, False) + "\n"
        + f"    DELETE FROM {_S}.julia_perguntas_org WHERE org_id = {_PERGUNTAS_ORG} AND chave = 'objetivo';",
        "removing the objetivo pergunta from an org",
    ),
    _perguntas_probe(
        "qualificatoria_exige_ativa", "julia_perguntas_org_qualificatoria_ativa",
        "A qualifying question that is switched off would still gate 'ready to send' on a slot Julia never asks.",
        f"    INSERT INTO {_S}.julia_perguntas_org (org_id, chave, ativa, qualificatoria)\n"
        f"    VALUES ({_PERGUNTAS_ORG}, 'nome', false, true);",
        "a qualifying pergunta that is not active",
    ),
    *(
        _perguntas_probe(
            f"catalogo.{pid}", guard,
            f"The catalogue drives the Perguntas page and the contexto sent to the model; {why}",
            f"    INSERT INTO {_S}.julia_perguntas_catalogo (chave, label, categoria, ordem{extra_cols})\n"
            f"    VALUES ('{chave}', 'x', '{cat}', 9999{extra_vals});",
            what,
        )
        for pid, guard, why, chave, cat, extra_cols, extra_vals, what in (
            ("chave_valida", "julia_perguntas_catalogo_chave_valida", "a key that is not snake_case cannot be a slot key.",
             "Noc Probe", "lead", "", "", "a catalogue question with a malformed chave"),
            ("categoria_valida", "julia_perguntas_catalogo_categoria_valida", "an unknown category has no filter tab.",
             "noc_probe", "bogus", "", "", "a catalogue question in an unknown categoria"),
            ("operacao_valida", "julia_perguntas_catalogo_operacao_valida", "an unknown operation never matches a contato.",
             "noc_probe", "lead", ", operacao", ", 'bogus'", "a catalogue question scoped to an unknown operacao"),
            ("sensivel_valido", "julia_perguntas_catalogo_sensivel_valido", "an unknown protection mode would store the value raw.",
             "noc_probe", "lead", ", sensivel", ", 'bogus'", "a catalogue question with an unknown sensivel mode"),
        )
    ),
)


_M_JULIA_NOTIF = "273_lais_notificacoes.sql"

#: Migration 273 -- Julia wave 6 (notificacoes prefs). Unapplied guard reads `no_fixture`, `refused` once applied.
_SW_JULIA_NOTIF_PROBES: tuple[GuardProbe, ...] = (
    _sw_junction_probe(
        probe_id="julia_notif.prefs.tipo_valido", guard_name="julia_notificacao_prefs_tipo_valido",
        migration=_M_JULIA_NOTIF,
        rationale="The type is a token the service maps to a notification kind; a free-text value would be a preference no event can ever match.",
        fixtures=("registry",),
        ops_sql=f"    INSERT INTO {_S}.julia_notificacao_prefs (org_id, user_id, tipo)\n    VALUES (v_org, gen_random_uuid(), 'Noc Probe Bogus');",
        sqlstate_condition=_CHECK, what="a notification preference with a malformed type token",
        tabelas=(f"{_S}.julia_notificacao_prefs",),
    ),
)


_M_JULIA_VIS = "272_lais_visitas.sql"
_T_JULIA_VIS = (f"{_S}.julia_contatos", f"{_S}.julia_visitas", f"{_S}.julia_visitas_config")


def _julia_vis_probe(probe_id: str, guard: str, rationale: str, ops_sql: str, cond: str, what: str) -> GuardProbe:
    return _sw_junction_probe(
        probe_id=f"julia.{probe_id}", guard_name=guard, migration=_M_JULIA_VIS, rationale=rationale,
        fixtures=("registry",), ops_sql=ops_sql, sqlstate_condition=cond, what=what, tabelas=_T_JULIA_VIS,
    )


def _julia_visita_ins(cols: str = "", vals: str = "") -> str:
    extra_c = f", {cols}" if cols else ""
    extra_v = f", {vals}" if vals else ""
    return _julia_child_ins(
        "julia_visitas", f"inicio, fim{extra_c}", f"'2099-01-01T12:00:00Z'::timestamptz, '2099-01-01T12:30:00Z'::timestamptz{extra_v}"
    )


#: Migration 272 -- Julia wave 5 (visitas). Unapplied guards read `no_fixture`, `refused` once applied.
_SW_JULIA_VISITAS_PROBES: tuple[GuardProbe, ...] = (
    _julia_vis_probe(
        "visitas.status_valido", "julia_visitas_status_valido",
        "The visit status drives which transitions are legal; a free-text value would escape the state machine.",
        _julia_contato_ins() + "\n" + _julia_visita_ins("status", "'noc_probe_bogus'"), _CHECK,
        "a julia_visita with an unknown status",
    ),
    _julia_vis_probe(
        "visitas.fim_apos_inicio", "julia_visitas_fim_apos_inicio",
        "A visit that ends before it starts would corrupt the calendar and the slot-conflict check.",
        _julia_contato_ins() + "\n" + _julia_child_ins(
            "julia_visitas", "inicio, fim",
            "'2099-01-01T12:30:00Z'::timestamptz, '2099-01-01T12:00:00Z'::timestamptz"),
        _CHECK, "a julia_visita whose fim is not after inicio",
    ),
    _julia_vis_probe(
        "visitas.cpf_formato", "julia_visitas_cpf_formato",
        "LGPD (contract 17): only a sha256 hash + last 3 digits may be stored; a clear CPF in cpf_hash "
        "would defeat the whole point.",
        _julia_contato_ins() + "\n" + _julia_visita_ins("cpf_hash, cpf_final", "'noc_probe_clear', '123'"), _CHECK,
        "a julia_visita whose cpf_hash is not a sha256 hex",
    ),
    _julia_vis_probe(
        "visitas.slot_vivo_unico", "julia_visitas_slot_vivo_uq",
        "One live visit per (org, inicio): two concurrent requests must not book the same slot.",
        _julia_contato_ins() + "\n" + _julia_visita_ins() + "\n" + _julia_visita_ins(), _UNIQ,
        "two live julia_visitas at the same inicio",
    ),
    _julia_vis_probe(
        "visitas_config.objeto", "julia_visitas_config_objeto",
        "The drawer config is read as a mapping profile->rules; an array/scalar would crash every slot computation.",
        f"    INSERT INTO {_S}.julia_visitas_config (org_id, config)\n    VALUES (v_org, '[]'::jsonb);",
        _CHECK, "a julia_visitas_config whose config is not a JSON object",
    ),
)


def _julia_contato_etiqueta_ins() -> str:
    return (
        f"    INSERT INTO {_S}.julia_contato_etiquetas (org_id, contato_id, etiqueta_id)\n"
        f"    SELECT v_org, c.id, e.id FROM {_S}.julia_contatos c, {_S}.julia_etiquetas e\n"
        f"    WHERE c.org_id = v_org AND c.connection_id = {_JULIA_CONEXAO} AND c.chat_id = 'noc_probe'\n"
        f"      AND e.org_id = v_org AND lower(e.nome) = 'noc_probe';"
    )


_M_JULIA_CONV = "274_lais_conversas_v2.sql"
_T_JULIA_CONV = (
    f"{_S}.julia_contatos", f"{_S}.julia_etiquetas", f"{_S}.julia_contato_etiquetas",
    f"{_S}.julia_notas", f"{_S}.julia_feedback",
)


def _julia_conv_probe(probe_id: str, guard: str, rationale: str, ops_sql: str, cond: str, what: str) -> GuardProbe:
    return _sw_junction_probe(
        probe_id=f"julia_conv.{probe_id}", guard_name=guard, migration=_M_JULIA_CONV, rationale=rationale,
        fixtures=("registry",), ops_sql=ops_sql, sqlstate_condition=cond, what=what, tabelas=_T_JULIA_CONV,
    )


def _julia_etiqueta_ins(nome: str = "noc_probe", cor: str = "#112233") -> str:
    return f"    INSERT INTO {_S}.julia_etiquetas (org_id, nome, cor) VALUES (v_org, '{nome}', '{cor}');"


#: Migration 274 -- Julia wave 7 (Conversas v2). Unapplied guards read `no_fixture`, `refused` once applied.
_SW_JULIA_CONV_PROBES: tuple[GuardProbe, ...] = (
    _julia_conv_probe(
        "etiquetas.nome_valido", "julia_etiquetas_nome_valido",
        "A blank tag name is an unselectable kanban column.",
        _julia_etiqueta_ins(nome="   "), _CHECK, "a julia_etiqueta with a blank name",
    ),
    _julia_conv_probe(
        "etiquetas.cor_valida", "julia_etiquetas_cor_valida",
        "The tag colour is rendered straight into CSS; only #rrggbb is accepted.",
        _julia_etiqueta_ins(cor="red"), _CHECK, "a julia_etiqueta whose cor is not #rrggbb",
    ),
    _julia_conv_probe(
        "etiquetas.nome_unico", "julia_etiquetas_org_nome_uq",
        "Two tags with the same name in an org would be two indistinguishable kanban columns.",
        _julia_etiqueta_ins() + "\n" + _julia_etiqueta_ins(nome="NOC_PROBE"), _UNIQ,
        "two julia_etiquetas with the same name (case-insensitive) in one org",
    ),
    _julia_conv_probe(
        "contato_etiquetas.pk", "julia_contato_etiquetas_pk",
        "A contato carries a given tag at most once; a duplicate would render the lead twice in the column.",
        _julia_contato_ins() + "\n" + _julia_etiqueta_ins() + "\n"
        + _julia_contato_etiqueta_ins() + "\n" + _julia_contato_etiqueta_ins(), _UNIQ,
        "the same etiqueta attached twice to one julia_contato",
    ),
    _julia_conv_probe(
        "notas.texto_valido", "julia_notas_texto_valido",
        "A note is 1..4000 chars; an empty or unbounded note breaks the Notas internas card.",
        _julia_contato_ins() + "\n" + _julia_child_ins("julia_notas", "texto", "'   '"), _CHECK,
        "a julia_nota with a blank text",
    ),
    _julia_conv_probe(
        "feedback.nota_valida", "julia_feedback_nota_valida",
        "Feedback feeds the evals; only like|dislike is a defined signal.",
        _julia_contato_ins() + "\n" + _julia_child_ins("julia_feedback", "nota", "'noc_probe_bogus'"), _CHECK,
        "a julia_feedback with an unknown nota",
    ),
    _julia_conv_probe(
        "feedback.comentario_tamanho", "julia_feedback_comentario_tamanho",
        "The feedback comment is capped at 1000 chars so one row cannot bloat the eval export.",
        _julia_contato_ins() + "\n" + _julia_child_ins("julia_feedback", "nota, comentario", "'like', repeat('x', 1001)"),
        _CHECK, "a julia_feedback with a 1001-char comment",
    ),
)


_M_JULIA_REENG = "271_lais_reengajamento.sql"
_T_JULIA_REENG = (f"{_S}.julia_reengajamento_config", f"{_S}.julia_reguas", f"{_S}.julia_regua_tentativas")


def _reeng_regua_ins(extra_cols: str = "", extra_vals: str = "") -> str:
    cols = f", {extra_cols}" if extra_cols else ""
    vals = f", {extra_vals}" if extra_vals else ""
    return f"    INSERT INTO {_S}.julia_reguas (org_id, nome{cols})\n    VALUES (v_org, 'noc_probe'{vals});"


def _reeng_tent_ins(cols: str, vals: str) -> str:
    """A tentativa under the probe regua (the regua is inserted first in the same rolled-back block)."""
    return (
        f"    INSERT INTO {_S}.julia_regua_tentativas (org_id, regua_id, {cols})\n"
        f"    SELECT v_org, id, {vals} FROM {_S}.julia_reguas WHERE org_id = v_org AND nome = 'noc_probe';"
    )


def _reeng_probe(probe_id: str, guard: str, rationale: str, ops_sql: str, cond: str, what: str) -> GuardProbe:
    return _sw_junction_probe(
        probe_id=f"julia_reeng.{probe_id}", guard_name=guard, migration=_M_JULIA_REENG, rationale=rationale,
        fixtures=("registry",), ops_sql=ops_sql, sqlstate_condition=cond, what=what, tabelas=_T_JULIA_REENG,
    )


_REENG_TENT_OK = "1, 1, 'dias', 'noc probe', true"
_REENG_TENT_COLS = "ordem, espera_valor, espera_unidade, texto, ativa"

#: Migration 271 -- Julia wave 4 (reengajamento). Unapplied guards read `no_fixture` (tables absent) and
#: must read `refused` once applied.
_SW_JULIA_REENG_PROBES: tuple[GuardProbe, ...] = (
    _reeng_probe(
        "config.minutos_intervalo", "julia_reeng_minutos_intervalo_valido",
        "The minutes tier is 5..60 in steps of 5; a 7-minute value would fire the default re-engagement off-grid.",
        f"    INSERT INTO {_S}.julia_reengajamento_config (org_id, minutos_intervalo) VALUES (v_org, 7);",
        _CHECK, "a re-engagement config with a 7-minute interval",
    ),
    _reeng_probe(
        "config.horas_intervalo", "julia_reeng_horas_intervalo_valido",
        "The hours tier is 1..11; 12 h or more would collide with the next business window.",
        f"    INSERT INTO {_S}.julia_reengajamento_config (org_id, horas_intervalo) VALUES (v_org, 12);",
        _CHECK, "a re-engagement config with a 12-hour interval",
    ),
    _reeng_probe(
        "reguas.nome_valido", "julia_reguas_nome_valido",
        "A regua with a blank name is unselectable in the UI.",
        _reeng_regua_ins().replace("'noc_probe'", "'   '"), _CHECK, "a regua with a blank name",
    ),
    _reeng_probe(
        "tentativas.ordem_1_a_3", "julia_regua_tentativas_ordem_1_a_3",
        "At most 3 attempts per regua is structural: ordem is 1..3 (and unique), so a 4th cannot exist.",
        _reeng_regua_ins() + "\n" + _reeng_tent_ins(_REENG_TENT_COLS, "4, 1, 'dias', 'noc probe', true"),
        _CHECK, "a 4th regua tentativa (ordem 4)",
    ),
    _reeng_probe(
        "tentativas.ordem_unica", "julia_regua_tentativas_ordem_uq",
        "Two attempts with the same ordem would both fire at the same step of the regua.",
        _reeng_regua_ins() + "\n" + _reeng_tent_ins(_REENG_TENT_COLS, _REENG_TENT_OK) + "\n"
        + _reeng_tent_ins(_REENG_TENT_COLS, _REENG_TENT_OK),
        _UNIQ, "two tentativas with the same ordem in one regua",
    ),
    _reeng_probe(
        "tentativas.espera_valida", "julia_regua_tentativas_espera_valida",
        "A zero or negative wait would fire the attempt immediately, ignoring the lead's silence window.",
        _reeng_regua_ins() + "\n" + _reeng_tent_ins(_REENG_TENT_COLS, "1, 0, 'dias', 'noc probe', true"),
        _CHECK, "a tentativa with a zero wait",
    ),
    _reeng_probe(
        "tentativas.unidade_valida", "julia_regua_tentativas_unidade_valida",
        "The wait unit is minutos|horas|dias; anything else cannot be turned into a schedule.",
        _reeng_regua_ins() + "\n" + _reeng_tent_ins(_REENG_TENT_COLS, "1, 1, 'semanas', 'noc probe', true"),
        _CHECK, "a tentativa with an unknown wait unit",
    ),
    _reeng_probe(
        "tentativas.texto_ou_template", "julia_regua_tentativas_texto_ou_template",
        "An attempt carries free text XOR a Cloud template: neither has nothing to send, both is ambiguous "
        "(a template needs the Cloud transport, free text must not go out as a mass send).",
        _reeng_regua_ins() + "\n"
        + _reeng_tent_ins("ordem, espera_valor, espera_unidade, ativa", "1, 1, 'dias', true"),
        _CHECK, "a tentativa with neither texto nor template_id",
    ),
    _reeng_probe(
        "reguas.ativa_exige_tentativa", "julia_regua_ativa_exige_tentativa_fn",
        "An active regua with no active attempt would be 'on' and do nothing; the live UI refuses to turn it on.",
        _reeng_regua_ins("ativa", "true"), _CHECK, "an active regua with no active tentativa",
    ),
    _reeng_probe(
        "tentativas.ultima_ativa", "julia_regua_ultima_tentativa_ativa_fn",
        "Removing the last active attempt of an active regua would silently turn it into a no-op.",
        _reeng_regua_ins() + "\n" + _reeng_tent_ins(_REENG_TENT_COLS, _REENG_TENT_OK) + "\n"
        f"    UPDATE {_S}.julia_reguas SET ativa = true WHERE org_id = v_org AND nome = 'noc_probe';\n"
        f"    DELETE FROM {_S}.julia_regua_tentativas WHERE org_id = v_org "
        f"AND regua_id IN (SELECT id FROM {_S}.julia_reguas WHERE org_id = v_org AND nome = 'noc_probe');",
        _CHECK, "deleting the last active tentativa of an active regua",
    ),
)


_M_JULIA_REGUA_ANCORA = "417_julia_regua_ancora.sql"

#: Migration 415 -- regua attempts get an anchor and a "next business day at HH:MM" wait.
_SW_JULIA_REGUA_ANCORA_PROBES: tuple[GuardProbe, ...] = (
    _sw_junction_probe(
        probe_id="julia_reeng.tentativas.ancora_valida", guard_name="julia_regua_tentativas_ancora_valida",
        migration=_M_JULIA_REGUA_ANCORA,
        rationale="The anchor is primeiro_envio|tentativa_anterior; anything else cannot be turned into a schedule.",
        fixtures=("registry",),
        ops_sql=_reeng_regua_ins() + "\n" + _reeng_tent_ins(f"{_REENG_TENT_COLS}, ancora", "1, 1, 'dias', 'noc probe', true, 'nunca'"),
        sqlstate_condition=_CHECK, what="a tentativa with an unknown anchor", tabelas=_T_JULIA_REENG,
    ),
    _sw_junction_probe(
        probe_id="julia_reeng.tentativas.horario_valido", guard_name="julia_regua_tentativas_horario_valido",
        migration=_M_JULIA_REGUA_ANCORA,
        rationale="A 'dia util seguinte' wait without a time of day has nothing to schedule; a time on another unit is ignored data.",
        fixtures=("registry",),
        ops_sql=_reeng_regua_ins() + "\n" + _reeng_tent_ins(_REENG_TENT_COLS, "1, 1, 'dia_util_seguinte', 'noc probe', true"),
        sqlstate_condition=_CHECK, what="a dia_util_seguinte tentativa with no horario", tabelas=_T_JULIA_REENG,
    ),
)

_M_JULIA_HORARIO = "359_julia_horario_atendimento.sql"


def _horario_probe(probe_id: str, guard: str, rationale: str, cols: str, vals: str, what: str) -> GuardProbe:
    return _sw_junction_probe(
        probe_id=f"julia_horario.{probe_id}", guard_name=guard, migration=_M_JULIA_HORARIO, rationale=rationale,
        fixtures=("registry",),
        ops_sql=f"    INSERT INTO {_S}.julia_reengajamento_config (org_id, {cols}) VALUES (v_org, {vals});",
        sqlstate_condition=_CHECK, what=what, tabelas=_T_JULIA_REENG,
    )


#: Migration 359 -- per-org business hours + the portal opener text. Unapplied guards read `no_fixture` and must read
#: `refused` once applied.
_SW_JULIA_HORARIO_PROBES: tuple[GuardProbe, ...] = (
    _horario_probe(
        "horario_ordenado", "julia_reeng_horario_valido",
        "Opening must be before closing: an inverted or empty window would never open (or imply a window across midnight, "
        "which the scheduler does not model).",
        "horario_abertura, horario_fechamento", "'20:00', '08:00'", "a business window that closes before it opens",
    ),
    _horario_probe(
        "dias_nao_vazio", "julia_reeng_dias_validos",
        "At least one weekday must be served, else Julia would never send; only ISO weekdays 1..7 exist.",
        "dias_atendimento", "ARRAY[]::smallint[]", "a business-hours config with no weekday",
    ),
    _horario_probe(
        "dias_iso", "julia_reeng_dias_validos",
        "Only ISO weekdays 1..7 are valid; 8 would never match a calendar day and silently shrink the window.",
        "dias_atendimento", "ARRAY[8]::smallint[]", "a business-hours config with weekday 8",
    ),
    _horario_probe(
        "portal_texto_com_link", "julia_reeng_portal_texto_valido",
        "A portal opener must carry the privacy-notice {link}: the LGPD disclosure is not optional.",
        "portal_primeiro_contato_texto", "'Ola, sou a Julia, assistente virtual.'", "a portal opener text without the privacy link",
    ),
)


_M_JULIA_EQUIPES = "276_lais_equipes.sql"
_T_JULIA_EQUIPES = (f"{_S}.julia_equipes", f"{_S}.julia_equipe_membros", f"{_S}.julia_atribuicoes", f"{_S}.julia_contatos")


def _equipes_probe(probe_id: str, guard: str, rationale: str, ops_sql: str, cond: str, what: str) -> GuardProbe:
    return _sw_junction_probe(
        probe_id=f"julia_equipes.{probe_id}", guard_name=guard, migration=_M_JULIA_EQUIPES, rationale=rationale,
        fixtures=("registry",), ops_sql=ops_sql, sqlstate_condition=cond, what=what, tabelas=_T_JULIA_EQUIPES,
    )


def _equipe_ins(cols: str = "", vals: str = "") -> str:
    extra_c = f", {cols}" if cols else ""
    extra_v = f", {vals}" if vals else ""
    return f"    INSERT INTO {_S}.julia_equipes (org_id, nome{extra_c})\n    VALUES (v_org, 'noc_probe'{extra_v});"


#: Migration 276 -- Julia wave 11 (Equipes). Unapplied guards read `no_fixture` (tables absent), `refused` once applied.
_SW_JULIA_EQUIPES_PROBES: tuple[GuardProbe, ...] = (
    _equipes_probe(
        "nome_valido", "julia_equipes_nome_valido",
        "A team with a blank name is unselectable in the page and in the Conversas filter.",
        _equipe_ins().replace("'noc_probe'", "'   '"), _CHECK, "a team with a blank name",
    ),
    _equipes_probe(
        "modo_valido", "julia_equipes_modo_valido",
        "The mode picks who assigns the attendant (SW funnel or Julia); an unknown value would assign nobody, silently.",
        _equipe_ins("modo", "'bogus'"), _CHECK, "a team with an unknown assignment mode",
    ),
    _equipes_probe(
        "nome_unico", "julia_equipes_org_nome_uq",
        "Two teams with the same name in one org are indistinguishable in the picker.",
        _equipe_ins() + "\n" + _equipe_ins().replace("'noc_probe'", "'NOC_PROBE'"), _UNIQ,
        "two teams with the same name (case-insensitive) in one org",
    ),
    _equipes_probe(
        "membro_ordem_nao_negativa", "julia_equipe_membros_ordem_nao_negativa",
        "The order is the round-robin sequence; a negative position would sort ahead of every real member.",
        _equipe_ins() + "\n"
        f"    INSERT INTO {_S}.julia_equipe_membros (equipe_id, org_id, user_id, ordem)\n"
        f"    SELECT id, v_org, gen_random_uuid(), -1 FROM {_S}.julia_equipes WHERE org_id = v_org AND nome = 'noc_probe';",
        _CHECK, "a team member with a negative ordem",
    ),
    _equipes_probe(
        "atribuicao_criterio_valido", "julia_atribuicoes_criterio_valido",
        "The criterion says WHY the attendant was picked (keep-last vs round-robin); free text breaks the audit.",
        _julia_contato_ins() + "\n" + _julia_child_ins("julia_atribuicoes", "user_id, criterio", "gen_random_uuid(), 'bogus'"),
        _CHECK, "an attribution with an unknown criterio",
    ),
    _equipes_probe(
        "atribuicao_motivo_valido", "julia_atribuicoes_motivo_valido",
        "The motivo is the audit trail of why an attendant was picked; free text would break the metrics grouping.",
        _julia_contato_ins() + "\n" + _julia_child_ins("julia_atribuicoes", "user_id, motivo", "gen_random_uuid(), 'bogus'"),
        _CHECK,
        "an attribution with an unknown motivo",
    ),
)


_M_JULIA_CLOUD = "275_lais_cloud.sql"
_T_JULIA_CLOUD = (
    f"{_S}.julia_contatos", f"{_S}.julia_modelos", f"{_S}.julia_disparos", f"{_S}.julia_disparo_alvos",
    f"{_S}.julia_proprietarios_contatos",
)
_CLOUD_TEL = "'5511999990000'"


def _cloud_probe(probe_id: str, guard: str, rationale: str, ops_sql: str, cond: str, what: str) -> GuardProbe:
    return _sw_junction_probe(
        probe_id=f"julia_cloud.{probe_id}", guard_name=guard, migration=_M_JULIA_CLOUD, rationale=rationale,
        fixtures=("registry",), ops_sql=ops_sql, sqlstate_condition=cond, what=what, tabelas=_T_JULIA_CLOUD,
    )


def _cloud_modelo_ins(cols: str = "", vals: str = "") -> str:
    extra_c = f", {cols}" if cols else ""
    extra_v = f", {vals}" if vals else ""
    return f"    INSERT INTO {_S}.julia_modelos (org_id, nome, corpo{extra_c})\n    VALUES (v_org, 'noc_probe', 'Oi'{extra_v});"


def _cloud_disparo_ins(cols: str = "", vals: str = "") -> str:
    """A probe modelo, then a disparo pointing at it (all rolled back)."""
    extra_c = f", {cols}" if cols else ""
    extra_v = f", {vals}" if vals else ""
    return (
        _cloud_modelo_ins() + "\n"
        f"    INSERT INTO {_S}.julia_disparos (org_id, nome, segmento, modelo_id{extra_c})\n"
        f"    SELECT v_org, 'noc_probe', 'leads_3_15', id{extra_v} FROM {_S}.julia_modelos\n"
        "    WHERE org_id = v_org AND nome = 'noc_probe';"
    )


def _cloud_alvo_ins(cols: str = "", vals: str = "") -> str:
    extra_c = f", {cols}" if cols else ""
    extra_v = f", {vals}" if vals else ""
    return (
        f"    INSERT INTO {_S}.julia_disparo_alvos (org_id, disparo_id, telefone{extra_c})\n"
        f"    SELECT v_org, id, {_CLOUD_TEL}{extra_v} FROM {_S}.julia_disparos\n"
        "    WHERE org_id = v_org AND nome = 'noc_probe';"
    )


def _cloud_prop_ins(cols: str = "", vals: str = "") -> str:
    extra_c = f", {cols}" if cols else ""
    extra_v = f", {vals}" if vals else ""
    return (
        f"    INSERT INTO {_S}.julia_proprietarios_contatos (org_id, telefone, imovel_codigo{extra_c})\n"
        f"    VALUES (v_org, {_CLOUD_TEL}, 'NOC1'{extra_v});"
    )


#: Migration 275 -- Julia wave 12 (Cloud-API pages). Unapplied guards read `no_fixture` (tables absent) and must
#: read `refused` once applied. (`whatsapp_connections_transporte_valido` is a column CHECK on a table other
#: migrations own -- covered structurally by tests/test_migration_julia_cloud.py.)
_SW_JULIA_CLOUD_PROBES: tuple[GuardProbe, ...] = (
    _cloud_probe(
        "modelos.nome_valido", "julia_modelos_nome_valido",
        "A template with a blank name is unselectable in the UI and has no Meta template name.",
        _cloud_modelo_ins().replace("'noc_probe'", "'   '"), _CHECK, "a modelo with a blank name",
    ),
    _cloud_probe(
        "modelos.categoria_valida", "julia_modelos_categoria_valida",
        "The 8 categories are the page's tabs and drive the Meta category mapping; anything else has no tab.",
        _cloud_modelo_ins("categoria", "'bogus'"), _CHECK, "a modelo in an unknown categoria",
    ),
    _cloud_probe(
        "modelos.corpo_valido", "julia_modelos_corpo_valido",
        "Meta refuses a template body over 1024 characters (and an empty one has nothing to send).",
        _cloud_modelo_ins().replace("'Oi'", "'   '"), _CHECK, "a modelo with an empty body",
    ),
    _cloud_probe(
        "modelos.parametros_lista", "julia_modelos_parametros_lista",
        "`parametros` is read as the ordered list of registry keys; an object would crash every send.",
        _cloud_modelo_ins("parametros", "'{}'::jsonb"), _CHECK, "a modelo whose parametros is not a JSON array",
    ),
    _cloud_probe(
        "modelos.status_valido", "julia_modelos_status_valido",
        "The status drives whether a disparo may use the modelo; a free-text value would escape the Meta lifecycle.",
        _cloud_modelo_ins("status", "'bogus'"), _CHECK, "a modelo with an unknown status",
    ),
    _cloud_probe(
        "modelos.nome_unico", "julia_modelos_org_nome_uq",
        "Two templates with the same name in one org would be indistinguishable in the picker.",
        _cloud_modelo_ins() + "\n" + _cloud_modelo_ins().replace("'noc_probe'", "'NOC_PROBE'"), _UNIQ,
        "two modelos with the same name (case-insensitive) in one org",
    ),
    _cloud_probe(
        "disparos.nome_valido", "julia_disparos_nome_valido",
        "A disparo with a blank name is unselectable in the list.",
        _cloud_disparo_ins().replace("SELECT v_org, 'noc_probe', 'leads_3_15'", "SELECT v_org, '   ', 'leads_3_15'"),
        _CHECK, "a disparo with a blank name",
    ),
    _cloud_probe(
        "disparos.tipo_valido", "julia_disparos_tipo_valido",
        "Only remarketing and atualizacao_anuncios have a send path.",
        _cloud_disparo_ins("tipo", "'bogus'"), _CHECK, "a disparo of an unknown tipo",
    ),
    _cloud_probe(
        "disparos.segmento_valido", "julia_disparos_segmento_valido",
        "An unknown segment selects no targets and bypasses the day-window logic.",
        _cloud_disparo_ins().replace("'leads_3_15'", "'bogus'"), _CHECK, "a disparo with an unknown segmento",
    ),
    _cloud_probe(
        "disparos.status_valido", "julia_disparos_status_valido",
        "The status drives the tabs and the dispatch preconditions; a free-text value would escape both.",
        _cloud_disparo_ins("status", "'bogus'"), _CHECK, "a disparo with an unknown status",
    ),
    _cloud_probe(
        "disparos.tipo_segmento", "julia_disparos_tipo_segmento",
        "Owner updates (atualizacao_anuncios) only ever target owners, and remarketing only leads: a mismatched "
        "pair would message a lead about a listing update or an owner about a remarketing offer.",
        _cloud_disparo_ins("tipo", "'atualizacao_anuncios'"), _CHECK,
        "an atualizacao_anuncios disparo aimed at a lead segment",
    ),
    _cloud_probe(
        "disparos.agendado_exige_data", "julia_disparos_agendado_exige_data",
        "A scheduled disparo with no instant would never fire and never be cancelled by the clock.",
        _cloud_disparo_ins("status", "'agendado'"), _CHECK, "a scheduled disparo without agendado_para",
    ),
    _cloud_probe(
        "disparos.total_nao_negativo", "julia_disparos_total_nao_negativo",
        "A negative target count corrupts the cap arithmetic.",
        _cloud_disparo_ins("total_alvos", "-1"), _CHECK, "a disparo with a negative total_alvos",
    ),
    _cloud_probe(
        "alvos.status_valido", "julia_alvos_status_valido",
        "The target flow pendente -> enviado -> respondido -> enviado_sw | erro is the audit trail of a send.",
        _cloud_disparo_ins() + "\n" + _cloud_alvo_ins("status", "'bogus'"), _CHECK, "a disparo target with an unknown status",
    ),
    _cloud_probe(
        "alvos.telefone_valido", "julia_alvos_telefone_valido",
        "Meta addresses a recipient by 10..15 digits; a formatted number would be rejected per target.",
        _cloud_disparo_ins() + "\n" + _cloud_alvo_ins().replace(_CLOUD_TEL, "'+55 (11) 9'"), _CHECK,
        "a disparo target with a non-digit phone",
    ),
    _cloud_probe(
        "alvos.um_destino", "julia_alvos_um_destino",
        "A target is a lead XOR an owner; both would double-count and cross the opt-out rule.",
        _julia_contato_ins() + "\n" + _cloud_prop_ins() + "\n" + _cloud_disparo_ins() + "\n"
        f"    INSERT INTO {_S}.julia_disparo_alvos (org_id, disparo_id, contato_id, proprietario_id, telefone)\n"
        f"    SELECT v_org, d.id, c.id, p.id, {_CLOUD_TEL}\n"
        f"      FROM {_S}.julia_disparos d, {_S}.julia_contatos c, {_S}.julia_proprietarios_contatos p\n"
        "     WHERE d.org_id = v_org AND d.nome = 'noc_probe'\n"
        f"       AND c.org_id = v_org AND c.connection_id = {_JULIA_CONEXAO} AND c.chat_id = 'noc_probe'\n"
        f"       AND p.org_id = v_org AND p.telefone = {_CLOUD_TEL};",
        _CHECK, "a disparo target pointing at both a contato and a proprietario",
    ),
    _cloud_probe(
        "alvos.unico_por_telefone", "julia_alvos_disparo_telefone_uq",
        "One message per phone per disparo: a duplicate target double-sends and burns the per-chat template cap.",
        _cloud_disparo_ins() + "\n" + _cloud_alvo_ins() + "\n" + _cloud_alvo_ins(), _UNIQ,
        "two targets with the same phone in one disparo",
    ),
    _cloud_probe(
        "proprietarios.telefone_valido", "julia_proprietarios_telefone_valido",
        "An owner is contacted by digits only; a malformed phone can never be opted out by number.",
        _cloud_prop_ins().replace(_CLOUD_TEL, "'abc'"), _CHECK, "an owner with a non-digit phone",
    ),
    _cloud_probe(
        "proprietarios.codigo_valido", "julia_proprietarios_codigo_valido",
        "Without an imovel codigo the confirmed status/price has no listing to update.",
        _cloud_prop_ins().replace("'NOC1'", "'   '"), _CHECK, "an owner with a blank imovel codigo",
    ),
    _cloud_probe(
        "proprietarios.opt_out_coerente", "julia_proprietarios_opt_out_coerente",
        "LGPD (contract 17): an opt-out without its instant (or the reverse) cannot be audited or honoured.",
        _cloud_prop_ins("opt_out", "true"), _CHECK, "an owner flagged opt_out without opt_out_at",
    ),
    _cloud_probe(
        "proprietarios.preco_positivo", "julia_proprietarios_preco_positivo",
        "A confirmed price of zero or less would blank the listing price on the next apply.",
        _cloud_prop_ins("preco_confirmado", "0"), _CHECK, "an owner with a non-positive confirmed price",
    ),
    _cloud_probe(
        "proprietarios.unico", "julia_proprietarios_org_tel_imovel_uq",
        "One owner row per (phone, listing): a duplicate would double-message the owner about the same listing.",
        _cloud_prop_ins() + "\n" + _cloud_prop_ins(), _UNIQ, "two owner rows for the same phone and imovel",
    ),
)


_M_JULIA_PREC_TIPO = "283_lais_proprietarios_preco_tipo.sql"

#: Migration 283 -- owner-confirmed price kind. Unapplied the guard reads `no_fixture` (column absent), `refused` once applied.
_SW_JULIA_PROPRIETARIOS_TIPO_PROBES: tuple[GuardProbe, ...] = (
    _sw_junction_probe(
        probe_id="julia_proprietarios.preco_tipo_valido", guard_name="julia_proprietarios_preco_tipo_valido",
        migration=_M_JULIA_PREC_TIPO,
        rationale="The overlay picks valor_venda vs valor_locacao from this value; free text would apply the confirmed price to neither (or the wrong) column.",
        fixtures=("registry",), ops_sql=_cloud_prop_ins("preco_confirmado, preco_tipo_confirmado", "1000, 'bogus'"),
        sqlstate_condition=_CHECK, what="an owner confirmation whose price kind is neither venda nor locacao",
        tabelas=_T_JULIA_CLOUD,
    ),
)


_M_CONDOMINIOS = "265_condominios.sql"
_T_COND = (f"{_S}.condominios", f"{_S}.condominio_aliases", f"{_S}.condominio_eventos")


def _cond_ins(cols: str = "", vals: str = "") -> str:
    extra_c = f", {cols}" if cols else ""
    extra_v = f", {vals}" if vals else ""
    return (
        f"    INSERT INTO {_S}.condominios (org_id, nome, nome_normalizado{extra_c})\n"
        f"    VALUES (v_org, 'NOC_PROBE', 'NOC_PROBE'{extra_v});"
    )


def _cond_child_ins(table: str, cols: str, vals: str) -> str:
    """Insert a condominio, then a child row pointing at it (rolled back)."""
    return (
        _cond_ins() + "\n"
        + f"    INSERT INTO {_S}.{table} (org_id, condominio_id, {cols})\n"
        f"    SELECT v_org, id, {vals} FROM {_S}.condominios\n"
        "    WHERE org_id = v_org AND nome_normalizado = 'NOC_PROBE';"
    )


def _cond_probe(probe_id: str, guard_name: str, rationale: str, ops_sql: str, cond: str, what: str) -> GuardProbe:
    return _sw_junction_probe(
        probe_id=probe_id, guard_name=guard_name, migration=_M_CONDOMINIOS, rationale=rationale,
        fixtures=("registry",), ops_sql=ops_sql, sqlstate_condition=cond, what=what, tabelas=_T_COND,
    )


#: Migration 265 -- condomínios master list. Unapplied guards read `no_fixture`
#: (the tables do not exist yet) and must read `refused` once applied.
_SW_CONDOMINIOS_PROBES: tuple[GuardProbe, ...] = (
    _cond_probe(
        "condominios.tipo_valido", "condominios_tipo_check",
        "tipo feeds the price evaluator's location driver; an out-of-vocabulary value would be a silent miss.",
        _cond_ins("tipo", "'castelo'"), _CHECK, "a condomínio with an unknown tipo",
    ),
    _cond_probe(
        "condominios.status_valido", "condominios_status_check",
        "Only sugerido/validado/descartado exist; another value would escape the validation workflow.",
        _cond_ins("status_validacao", "'noc_probe_bogus'"), _CHECK, "a condomínio with an unknown status_validacao",
    ),
    _cond_probe(
        "condominios.seguranca_faixa", "condominios_seguranca_check",
        "The security level is a 1-5 scale; outside it the evaluator's feature is meaningless.",
        _cond_ins("seguranca_nivel", "9"), _CHECK, "a condomínio with seguranca_nivel 9",
    ),
    _cond_probe(
        "condominios.distancia_nao_negativa", "condominios_distancia_check",
        "A negative distance to Raposo is a typing error that would corrupt the location feature.",
        _cond_ins("distancia_raposo_km", "-1"), _CHECK, "a condomínio with a negative distancia_raposo_km",
    ),
    _cond_probe(
        "condominios.nome_unico_por_cidade", "uq_sw_condominios_org_nome_cidade",
        "One condomínio per (org, name, cidade): a duplicate would split one place's imóveis across two rows.",
        _cond_ins() + "\n" + _cond_ins(), _UNIQ, "two condomínios with the same normalized name and cidade",
    ),
    _cond_probe(
        "condominio_aliases.origem_valida", "condominio_aliases_origem_check",
        "origem tells the owner where a spelling came from; an unknown value breaks the merge-undo logic.",
        _cond_child_ins("condominio_aliases", "alias, alias_normalizado, origem", "'X', 'X', 'noc_probe_bogus'"),
        _CHECK, "an alias with an unknown origem",
    ),
    _cond_probe(
        "condominio_eventos.tipo_valido", "condominio_eventos_tipo_check",
        "The audit trail is a closed vocabulary; an unknown event type would be unreadable history.",
        _cond_child_ins("condominio_eventos", "tipo", "'noc_probe_bogus'"),
        _CHECK, "an audit event with an unknown tipo",
    ),
    GuardProbe(
        id="condominio_eventos.append_only",
        product="social-wiring",
        schema=_SW_SCHEMA,
        guard_name="condominio_eventos_append_only",
        kind="write_refusal",
        migrations=(_M_CONDOMINIOS,),
        rationale="The merge/validate audit trail must be immutable; a rewritable log proves nothing.",
        sql=_do_block(
            "DECLARE\n  v_org uuid;\n  v_codigo text;\nBEGIN\n"
            + "".join(_table_fixture_check(t) for t in _T_COND)
            + "".join(
                f"  {select_sql.replace(' FROM ', ' INTO ' + into_vars + ' FROM ', 1)};\n"
                f"  IF {into_vars.split(',')[-1].strip()} IS NULL THEN\n"
                "    RAISE EXCEPTION 'NOC_PROBE:no_fixture: no row for the registry fixture';\n"
                "  END IF;\n"
                for select_sql, into_vars in (_SW_FIXTURES["registry"],)
            )
            + "  BEGIN\n"
            + _cond_child_ins("condominio_eventos", "tipo", "'sugerido'") + "\n"
            + f"    UPDATE {_S}.condominio_eventos SET tipo = 'merge' WHERE org_id = v_org;\n"
            "    RAISE EXCEPTION 'NOC_PROBE:permitted: rewriting an audit event succeeded -- the trigger did not fire';\n"
            "  EXCEPTION WHEN OTHERS THEN\n"
            "    IF SQLERRM LIKE 'NOC_PROBE:%' THEN\n      RAISE;\n"
            "    ELSIF SQLERRM LIKE '%condominio_eventos is append-only%' THEN\n"
            "      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;\n"
            "    ELSE\n"
            "      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;\n"
            "    END IF;\n  END;\nEND;\n"
        ),
    ),
)



_M_IMOVEL_HISTORICO = "349_imovel_historico_vista_escrita.sql"
_T_IMOVEL_HISTORICO = f"{_S}.imovel_historico"


def _imovel_historico_append_only_probe(op: str, attack_sql: str, what: str) -> GuardProbe:
    """Insert one history row (rolled back), then try `attack_sql` on it WITHOUT the erasure GUC."""
    return GuardProbe(
        id=f"imovel_historico.append_only_{op.lower()}",
        product="social-wiring",
        schema=_SW_SCHEMA,
        guard_name="guard_imovel_historico_append_only",
        kind="write_refusal",
        migrations=(_M_IMOVEL_HISTORICO,),
        rationale=("The imóvel action register is the audit of every Vista sync change and every value sent to "
                   "Vista (owner 2026-11-04): a rewritable history proves nothing. Only a future LGPD erasure "
                   "(GUC social_wiring.imovel_historico_expurgo) may DELETE."),
        sql=_do_block(
            "DECLARE\n  v_org uuid;\n  v_codigo text;\nBEGIN\n"
            + _table_fixture_check(_T_IMOVEL_HISTORICO)
            + "".join(
                f"  {select_sql.replace(' FROM ', ' INTO ' + into_vars + ' FROM ', 1)};\n"
                f"  IF {into_vars.split(',')[-1].strip()} IS NULL THEN\n"
                "    RAISE EXCEPTION 'NOC_PROBE:no_fixture: no row for the registry fixture';\n"
                "  END IF;\n"
                for select_sql, into_vars in (_SW_FIXTURES["registry"],)
            )
            + "  BEGIN\n"
            f"    INSERT INTO {_T_IMOVEL_HISTORICO} (org_id, codigo_canonical, origem, acao, campo)\n"
            "    VALUES (v_org, 'NOC_PROBE', 'sistema', 'campo_atualizado', 'noc_probe');\n"
            f"    {attack_sql}\n"
            f"    RAISE EXCEPTION 'NOC_PROBE:permitted: {what} succeeded -- the trigger did not fire';\n"
            "  EXCEPTION WHEN OTHERS THEN\n"
            "    IF SQLERRM LIKE 'NOC_PROBE:%' THEN\n      RAISE;\n"
            "    ELSIF SQLERRM LIKE '%imovel_historico is append-only%' THEN\n"
            "      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;\n"
            "    ELSE\n"
            "      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;\n"
            "    END IF;\n  END;\nEND;\n"
        ),
    )


#: Migration 349 -- imóvel action register. Unapplied reads `no_fixture`; applied must read `refused`.
_SW_IMOVEL_HISTORICO_PROBES: tuple[GuardProbe, ...] = (
    _imovel_historico_append_only_probe(
        "UPDATE",
        f"UPDATE {_T_IMOVEL_HISTORICO} SET detalhe = 'reescrito' WHERE org_id = v_org AND codigo_canonical = 'NOC_PROBE';",
        "rewriting a history row",
    ),
    _imovel_historico_append_only_probe(
        "DELETE",
        f"DELETE FROM {_T_IMOVEL_HISTORICO} WHERE org_id = v_org AND codigo_canonical = 'NOC_PROBE';",
        "deleting a history row without the erasure GUC",
    ),
)


_SW_IMOVEL_MANUAL_PROBES: tuple[GuardProbe, ...] = (
    _sw_junction_probe(
        probe_id="imovel_captacao.valores_positivos",
        guard_name="imovel_captacao_valores_positivos",
        migration=_M_CAPTACAO,
        rationale="A manual listing priced at zero or less would print and filter as a real price.",
        fixtures=("registry",),
        ops_sql=_captacao_ins("valor_venda", "0"),
        sqlstate_condition=_CHECK,
        what="an imovel_captacao row with valor_venda = 0",
        tabelas=(_T_CAPTACAO,),
    ),
    _sw_junction_probe(
        probe_id="imovel_captacao.comodos_nao_negativos",
        guard_name="imovel_captacao_comodos_nao_negativos",
        migration=_M_CAPTACAO,
        rationale="A negative room count is a typing error that would corrupt the catalog's filters.",
        fixtures=("registry",),
        ops_sql=_captacao_ins("dormitorios", "-1"),
        sqlstate_condition=_CHECK,
        what="an imovel_captacao row with dormitorios = -1",
        tabelas=(_T_CAPTACAO,),
    ),
    _sw_junction_probe(
        probe_id="imovel_dados.drive_folder_url_drive",
        guard_name="imovel_dados_drive_folder_url_drive",
        migration=_M_CAPTACAO,
        rationale="The deal's Drive link is opened by agents; only a Google Drive URL may be stored there.",
        fixtures=("registry",),
        ops_sql=(
            f"    INSERT INTO {_S}.imovel_dados (org_id, codigo, drive_folder_url)\n"
            "    VALUES (v_org, v_codigo, 'http://example.com/not-drive');"
        ),
        sqlstate_condition=_CHECK,
        what="an imovel_dados row with a non-Drive drive_folder_url",
        tabelas=(_T_CAPTACAO,),
    ),
    _sw_junction_probe(
        probe_id="imovel_duplicata_candidatos.score_faixa",
        guard_name="imovel_duplicata_score_faixa",
        migration=_M_DUPLICATAS,
        rationale="The duplicate score is a 0..1 confidence; outside it the review ordering is meaningless.",
        fixtures=("registry",),
        ops_sql=_duplicata_ins("codigo_vista, score", "'NOC_PROBE_V', 2"),
        sqlstate_condition=_CHECK,
        what="a duplicate candidate with score 2",
        tabelas=(_T_DUPLICATAS,),
    ),
    _sw_junction_probe(
        probe_id="imovel_duplicata_candidatos.status_valido",
        guard_name="imovel_duplicata_status_valido",
        migration=_M_DUPLICATAS,
        rationale="Only pendente/descartado/confirmado exist; another value would be neither shown nor resolved.",
        fixtures=("registry",),
        ops_sql=_duplicata_ins("codigo_vista, score, status", "'NOC_PROBE_V', 0.5, 'noc_probe_bogus'"),
        sqlstate_condition=_CHECK,
        what="a duplicate candidate with an out-of-vocabulary status",
        tabelas=(_T_DUPLICATAS,),
    ),
    _sw_junction_probe(
        probe_id="imovel_duplicata_candidatos.lados_distintos",
        guard_name="imovel_duplicata_lados_distintos",
        migration=_M_DUPLICATAS,
        rationale="An imóvel cannot be its own duplicate; such a pair could only be confirmed into a self-link.",
        fixtures=("registry",),
        ops_sql=_duplicata_ins("codigo_vista, score", "v_codigo, 0.5"),
        sqlstate_condition=_CHECK,
        what="a duplicate candidate pairing a código with itself",
        tabelas=(_T_DUPLICATAS,),
    ),
    _sw_junction_probe(
        probe_id="imovel_duplicata_candidatos.par_unico",
        guard_name="uq_imovel_duplicata_par",
        migration=_M_DUPLICATAS,
        rationale="One row per (manual, Vista) pair is what makes 'Não é o mesmo' permanent — a second row would re-suggest a dismissed pair.",
        fixtures=("registry",),
        ops_sql=(
            _registry_ins("NOC_PROBE_V") + "\n"
            + _duplicata_ins("codigo_vista, score", "'NOC_PROBE_V', 0.5") + "\n"
            + _duplicata_ins("codigo_vista, score", "'NOC_PROBE_V', 0.6")
        ),
        sqlstate_condition=_UNIQ,
        what="two candidate rows for the same (manual, Vista) pair",
        tabelas=(_T_DUPLICATAS,),
    ),
    _sw_junction_probe(
        probe_id="imovel_registry.vinculo_nao_a_si_mesmo",
        guard_name="imovel_registry_vinculo_nao_a_si_mesmo",
        migration=_M_DUPLICATAS,
        rationale="A registry row linked to itself would make the link resolver loop or resolve an imóvel to itself.",
        fixtures=("registry",),
        ops_sql=(
            f"    UPDATE {_S}.imovel_registry SET vinculado_a = id\n"
            "    WHERE org_id = v_org AND codigo_canonical = v_codigo;"
        ),
        sqlstate_condition=_CHECK,
        what="a registry row linked to itself",
        tabelas=(_T_VINCULO_EVENTOS,),
    ),
    _sw_junction_probe(
        probe_id="imovel_registry.um_manual_por_vista",
        guard_name="uq_imovel_registry_vinculado_a",
        migration=_M_DUPLICATAS,
        rationale="One manual record per Vista listing: two would make property-level legal data follow two sources at once.",
        fixtures=("registry",),
        ops_sql=(
            _registry_ins("NOC_PROBE_T") + "\n"
            + _registry_ins("NOC_PROBE_A", _REG_PROBE_TARGET) + "\n"
            + _registry_ins("NOC_PROBE_B", _REG_PROBE_TARGET)
        ),
        sqlstate_condition=_UNIQ,
        what="two manual registry rows linked to the same Vista row",
        tabelas=(_T_VINCULO_EVENTOS,),
    ),
    _sw_junction_probe(
        probe_id="imovel_vinculo_eventos.acao_valida",
        guard_name="imovel_vinculo_eventos_acao_valida",
        migration=_M_DUPLICATAS,
        rationale="The link audit trail only knows vincular/desvincular; any other action is an unreadable audit row.",
        fixtures=("registry",),
        ops_sql=(
            f"    INSERT INTO {_S}.imovel_vinculo_eventos (org_id, codigo_manual, codigo_vista, acao)\n"
            "    VALUES (v_org, v_codigo, 'NOC_PROBE_V', 'noc_probe_bogus');"
        ),
        sqlstate_condition=_CHECK,
        what="a link audit event with an unknown acao",
        tabelas=(_T_VINCULO_EVENTOS,),
    ),
)


# ---------------------------------------------------------------------------
# Registry — seed editorial workflow (`noctusai_lib.domain.sql_templates.
# editorial_tables`; project `seed-editorial-workflow`, slice E2).
#
# THE TEMPLATE IS NOT APPLIED ANYWHERE YET, so these probes cannot depend on a
# product schema: every probe CREATEs a scratch schema (`noc_probe_editorial`)
# and EXECUTEs the template's own DDL inside the rolled-back probe transaction
# (Postgres DDL is transactional), then attacks it. They therefore prove the
# TEMPLATE — write-once versions, append-only events, write-via-transition-only,
# the separation-of-duties re-check, the CHECK/UNIQUE guards — and keep proving
# whatever migration renders it later (a consumer's migration is `editorial_
# tables("<schema>")` output; same text, same behaviour). Nothing is borrowed
# from production, and a `no_fixture` only means the DDL itself failed to build.
# ---------------------------------------------------------------------------

_EDITORIAL_SCHEMA = "noc_probe_editorial"
_EDITORIAL_PRODUCT = "seed-editorial"
_EDITORIAL_PROVENANCE = ("seed:noctusai_lib.domain.sql_templates.editorial_tables",)
_E = _EDITORIAL_SCHEMA
_EDITORIAL_FN_SIG = f"{_E}.editorial_transition(uuid,uuid,text,uuid,text[],text,jsonb,text)"
_EDITORIAL_GUC = "editorial.in_transition"


def _e_create() -> str:
    return (
        f"v_item := {_E}.editorial_create_item(v_org, 'doc', 'probe', v_a, "
        "ARRAY['editorial:editar'], '{\"t\":1}'::jsonb, repeat('a', 64));"
    )


def _e_step(action: str, actor: str, grant: str, motivo: str | None = None) -> str:
    m = "NULL" if motivo is None else f"'{motivo}'"
    return f"PERFORM {_E}.editorial_transition(v_org, v_item, '{action}', {actor}, ARRAY['editorial:{grant}'], {m});"


_E_SUBMIT = _e_step("submit", "v_a", "editar")
_E_APPROVE_ED = _e_step("approve_editorial", "v_b", "revisar")
_E_SIGNOFF = _e_step("approve_security", "v_c", "revisar_seguranca")
_E_FLAG_ON = f"PERFORM set_config('{_EDITORIAL_GUC}', 'on', true);"


def _editorial_probe(
    *, probe_id: str, guard_name: str, steps: tuple[str, ...], guard_fragment: str, what: str,
    rationale: str, allowed: bool = False, ddl: str | None = None, schema: str = _E,
    product: str = _EDITORIAL_PRODUCT, provenance: tuple[str, ...] = _EDITORIAL_PROVENANCE,
) -> GuardProbe:
    """One probe against the template as built in a rolled-back scratch schema.
    `allowed=True` is the inverse polarity (the sanctioned path must succeed).
    `ddl`/`schema`/`product`/`provenance` let a CONSUMER migration that renders the
    template (agents 018) reuse the same attack harness against its own build."""
    from noctusai_lib.domain.sql_templates import editorial_tables

    if ddl is None:
        ddl = editorial_tables(schema)
    fn_sig = _EDITORIAL_FN_SIG.replace(_E, schema)
    assert "$tpl$" not in ddl and _PROBE_TAG not in ddl, "editorial DDL collides with a probe dollar-tag"
    fragment_lit = _sql_lit(guard_fragment)
    what_lit = _sql_lit(what)
    body = "\n    ".join(steps)
    ok_word, bad_word = ("allowed", "blocked") if allowed else ("permitted", "refused")
    if allowed:
        tail = (
            f"RAISE EXCEPTION 'NOC_PROBE:allowed: {what_lit} succeeded — the sanctioned path is not blocked';"
        )
        handler = f"""    IF SQLERRM LIKE 'NOC_PROBE:allowed:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{fragment_lit}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:blocked: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;"""
    else:
        tail = f"RAISE EXCEPTION 'NOC_PROBE:permitted: {what_lit} succeeded — the guard under test did not fire';"
        handler = f"""    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{fragment_lit}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;"""
    sql = _do_block(f"""
DECLARE
  v_org uuid := gen_random_uuid();
  v_a uuid := gen_random_uuid();
  v_b uuid := gen_random_uuid();
  v_c uuid := gen_random_uuid();
  v_d uuid := gen_random_uuid();
  v_agent uuid := gen_random_uuid();
  v_col uuid := gen_random_uuid();
  v_item uuid;
BEGIN
  EXECUTE 'CREATE SCHEMA {schema}';
  EXECUTE $tpl$
{ddl}
  $tpl$;
  IF to_regprocedure('{fn_sig}') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: {schema}.editorial_transition was not built from the editorial_tables DDL';
  END IF;
  BEGIN
    {body}
    {tail}
  EXCEPTION WHEN OTHERS THEN
{handler}
  END;
END;
""")
    return GuardProbe(
        id=probe_id,
        product=product,
        schema=schema,
        guard_name=guard_name,
        kind="write_allowed" if allowed else "write_refusal",
        migrations=provenance,
        rationale=rationale,
        sql=sql,
    )


_E_VER = f"{_E}.editorial_versions"
_E_EVT = f"{_E}.editorial_events"
_E_ITM = f"{_E}.editorial_items"

_EDITORIAL_PROBES: tuple[GuardProbe, ...] = (
    _editorial_probe(
        probe_id="editorial_versions.update_refused", guard_name="editorial_guard_immutable",
        steps=(_e_create(), f"UPDATE {_E_VER} SET content = '{{\"t\":2}}'::jsonb WHERE item_id = v_item;"),
        guard_fragment="editorial_version_immutable", what="UPDATE of an editorial version's content",
        rationale="A version is write-once: the approval trail points at exactly what was approved.",
    ),
    _editorial_probe(
        probe_id="editorial_versions.delete_refused", guard_name="editorial_guard_immutable",
        steps=(_e_create(), f"DELETE FROM {_E_VER} WHERE item_id = v_item;"),
        guard_fragment="editorial_version_immutable", what="DELETE of an editorial version",
        rationale="Deleting a version would erase what a reviewer approved.",
    ),
    _editorial_probe(
        probe_id="editorial_events.update_refused", guard_name="editorial_guard_immutable",
        steps=(_e_create(), f"UPDATE {_E_EVT} SET actor_id = v_b WHERE item_id = v_item;"),
        guard_fragment="editorial_event_append_only", what="UPDATE of an editorial event's actor",
        rationale="The event log records who approved; rewriting an actor falsifies the audit trail.",
    ),
    _editorial_probe(
        probe_id="editorial_events.delete_refused", guard_name="editorial_guard_immutable",
        steps=(_e_create(), f"DELETE FROM {_E_EVT} WHERE item_id = v_item;"),
        guard_fragment="editorial_event_append_only", what="DELETE of an editorial event",
        rationale="Append-only: an event can never be removed.",
    ),
    _editorial_probe(
        probe_id="editorial_items.direct_state_write_refused", guard_name="editorial_guard_via_transition",
        steps=(_e_create(), f"UPDATE {_E_ITM} SET state = 'publicado', published_version_n = 1 WHERE id = v_item;"),
        guard_fragment="editorial_write_via_transition_only", what="a direct UPDATE of editorial_items.state",
        rationale="State moves only through editorial_transition — a direct write would skip legality and separation of duties.",
    ),
    _editorial_probe(
        probe_id="editorial_items.direct_delete_refused", guard_name="editorial_guard_via_transition",
        steps=(_e_create(), f"DELETE FROM {_E_ITM} WHERE id = v_item;"),
        guard_fragment="editorial_write_via_transition_only", what="a direct DELETE of an editorial item",
        rationale="Items are archived through the workflow, never deleted around it.",
    ),
    _editorial_probe(
        probe_id="editorial_events.forged_insert_refused", guard_name="editorial_guard_via_transition",
        steps=(
            _e_create(),
            f"INSERT INTO {_E_EVT} (item_id, version_n, action, from_state, to_state, actor_id) "
            "VALUES (v_item, 1, 'publish', 'revisao_seguranca', 'publicado', v_d);",
        ),
        guard_fragment="editorial_write_via_transition_only", what="a forged 'publish' event inserted directly",
        rationale="An event can only be written by a transition that passed the checks.",
    ),
    _editorial_probe(
        probe_id="editorial_versions.forged_insert_refused", guard_name="editorial_guard_via_transition",
        steps=(
            _e_create(),
            f"INSERT INTO {_E_VER} (item_id, n, content, content_sha, author_id) "
            "VALUES (v_item, 2, '{\"t\":2}'::jsonb, repeat('b', 64), v_b);",
        ),
        guard_fragment="editorial_write_via_transition_only", what="a version inserted directly",
        rationale="A new version is minted only by an `edit` transition that passed the grant check.",
    ),
    _editorial_probe(
        probe_id="editorial_transition.self_approval_refused", guard_name="editorial_transition",
        steps=(_e_create(), _E_SUBMIT, _e_step("approve_editorial", "v_a", "revisar")),
        guard_fragment="editorial_self_approval", what="the author approving their own version",
        rationale="Separation of duties: the approver of a version is never its author.",
    ),
    _editorial_probe(
        probe_id="editorial_transition.same_approver_refused", guard_name="editorial_transition",
        steps=(_e_create(), _E_SUBMIT, _E_APPROVE_ED, _e_step("approve_security", "v_b", "revisar_seguranca")),
        guard_fragment="editorial_same_approver", what="the editorial approver also giving the security sign-off",
        rationale="Two different people must look at a version before it can publish.",
    ),
    _editorial_probe(
        probe_id="editorial_transition.publish_without_signoff_refused", guard_name="editorial_transition",
        steps=(_e_create(), _E_SUBMIT, _E_APPROVE_ED, _e_step("publish", "v_d", "publicar")),
        guard_fragment="editorial_security_signoff_missing", what="publishing before the security sign-off",
        rationale="No publish without this round's security/source sign-off.",
    ),
    _editorial_probe(
        probe_id="editorial_transition.missing_grant_refused", guard_name="editorial_transition",
        steps=(_e_create(), _e_step("submit", "v_a", "revisar")),
        guard_fragment="editorial_missing_grant", what="a submit by a caller holding the wrong grant",
        rationale="Each transition names the grant it needs; the DB re-checks the grants it is handed.",
    ),
    _editorial_probe(
        probe_id="editorial_transition.illegal_transition_refused", guard_name="editorial_transition",
        steps=(_e_create(), _e_step("publish", "v_d", "publicar")),
        guard_fragment="editorial_illegal_transition", what="publishing a draft straight from rascunho",
        rationale="The state machine is fixed: rascunho cannot jump to publicado.",
    ),
    _editorial_probe(
        probe_id="editorial_transition.edit_during_review_refused", guard_name="editorial_transition",
        steps=(
            _e_create(), _E_SUBMIT,
            f"PERFORM {_E}.editorial_transition(v_org, v_item, 'edit', v_a, ARRAY['editorial:editar'], NULL, "
            "'{\"t\":2}'::jsonb, repeat('c', 64));",
        ),
        guard_fragment="editorial_illegal_transition", what="editing a version that is under review",
        rationale="One working draft at a time: a version under review cannot be replaced silently.",
    ),
    _editorial_probe(
        probe_id="editorial_transition.send_back_needs_motivo", guard_name="editorial_transition",
        steps=(_e_create(), _E_SUBMIT, _e_step("send_back", "v_b", "revisar")),
        guard_fragment="editorial_motivo_required", what="a send-back with no motivo",
        rationale="A send-back must say why.",
    ),
    _editorial_probe(
        probe_id="editorial_transition.other_org_item_not_found", guard_name="editorial_transition",
        steps=(
            _e_create(),
            f"PERFORM {_E}.editorial_transition(gen_random_uuid(), v_item, 'submit', v_a, ARRAY['editorial:editar']);",
        ),
        guard_fragment="editorial_item_not_found", what="a transition on another org's item",
        rationale="The org filter is part of the function, not only of the API above it.",
    ),
    _editorial_probe(
        probe_id="editorial_create_item.missing_grant_refused", guard_name="editorial_create_item",
        steps=(
            f"v_item := {_E}.editorial_create_item(v_org, 'doc', 'probe', v_a, ARRAY['editorial:revisar'], "
            "'{\"t\":1}'::jsonb, repeat('a', 64));",
        ),
        guard_fragment="editorial_missing_grant", what="creating an item without editorial:editar",
        rationale="Drafting needs editorial:editar like every other step.",
    ),
    _editorial_probe(
        probe_id="editorial_items.state_vocabulary", guard_name="editorial_items_state_check",
        steps=(
            _E_FLAG_ON,
            f"INSERT INTO {_E_ITM} (org_id, kind, ref, state) VALUES (v_org, 'doc', 'probe', 'bogus');",
        ),
        guard_fragment="editorial_items_state_check", what="an out-of-vocabulary item state",
        rationale="States are the fixed five; the CHECK is the last line if a function is ever edited.",
    ),
    _editorial_probe(
        probe_id="editorial_items.published_not_after_current", guard_name="editorial_items_version_order_check",
        steps=(
            _E_FLAG_ON,
            f"INSERT INTO {_E_ITM} (org_id, kind, ref, state, published_version_n, current_version_n) "
            "VALUES (v_org, 'doc', 'probe', 'publicado', 3, 1);",
        ),
        guard_fragment="editorial_items_version_order_check", what="a published version newer than the current one",
        rationale="published_version_n can never point past the newest version.",
    ),
    _editorial_probe(
        probe_id="editorial_items.org_kind_ref_unique", guard_name="editorial_items_org_kind_ref_key",
        steps=(_e_create(), _e_create()),
        guard_fragment="editorial_items_org_kind_ref_key", what="a second item with the same (org, kind, ref)",
        rationale="One governed item per (org, kind, ref) — the consumer's natural key.",
    ),
    _editorial_probe(
        probe_id="editorial_versions.sha_shape", guard_name="editorial_versions_sha_check",
        steps=(
            _e_create(), _E_FLAG_ON,
            f"INSERT INTO {_E_VER} (item_id, n, content, content_sha, author_id) "
            "VALUES (v_item, 2, '{}'::jsonb, 'not-a-sha', v_a);",
        ),
        guard_fragment="editorial_versions_sha_check", what="a version with a malformed content_sha",
        rationale="content_sha is the integrity witness; it must be a sha256 hex digest.",
    ),
    _editorial_probe(
        probe_id="editorial_events.motivo_required_for_send_back_and_archive", guard_name="editorial_events_motivo_check",
        steps=(
            _e_create(), _E_FLAG_ON,
            f"INSERT INTO {_E_EVT} (item_id, version_n, action, from_state, to_state, actor_id) "
            "VALUES (v_item, 1, 'archive', 'rascunho', 'arquivado', v_a);",
        ),
        guard_fragment="editorial_events_motivo_check", what="an archive event with no motivo",
        rationale="Even a function bug cannot log an unexplained send-back/archive.",
    ),
    _editorial_probe(
        probe_id="editorial_transition.full_round_allowed", guard_name="editorial_transition", allowed=True,
        steps=(
            _e_create(), _E_SUBMIT, _E_APPROVE_ED, _E_SIGNOFF, _e_step("publish", "v_d", "publicar"),
            f"IF (SELECT published_version_n FROM {_E_ITM} WHERE id = v_item) IS DISTINCT FROM 1 THEN "
            "RAISE EXCEPTION 'editorial_publish_did_not_set_published_version_n'; END IF;",
        ),
        guard_fragment="editorial_", what="a full create/submit/approve/sign-off/publish round",
        rationale="The guards must not block the sanctioned path (the transition flag must work, "
        "three different people + the right grants must publish).",
    ),
)


# ---------------------------------------------------------------------------
# Registry — agents adopts the editorial workflow (migration 018; project
# `seed-editorial-workflow`, slice E5). Same scratch-schema technique as above,
# but the DDL is the REAL `018_editorial_workflow.sql` (schema `agents` rewritten
# to the scratch schema) on top of a minimal copy of 013's knowledge tables — so
# the probes prove the migration BEFORE it is applied anywhere, and keep proving
# it after. The headline probe is the backfill proof: governing a collection must
# change nothing `search_knowledge` returns (the #1 risk of E5 is hiding docs).
# ---------------------------------------------------------------------------

_AGENTS_ED_SCHEMA = "noc_probe_agents_ed"
_AE = _AGENTS_ED_SCHEMA
_AGENTS_ED_MIGRATION = "products/agents/backend/migrations/018_editorial_workflow.sql"

_AGENTS_ED_FIXTURE = """
CREATE TABLE __S__.knowledge_collections (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), org_id uuid NOT NULL, agent_id uuid NOT NULL,
  slug text NOT NULL, nome text NOT NULL DEFAULT 'c', tag text NULL, descricao text NOT NULL DEFAULT '',
  ordem int NOT NULL DEFAULT 0, created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(), UNIQUE (agent_id, slug));
CREATE TABLE __S__.knowledge_documents (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), org_id uuid NOT NULL,
  collection_id uuid NOT NULL REFERENCES __S__.knowledge_collections(id) ON DELETE CASCADE,
  agent_id uuid NOT NULL, slug text NOT NULL, titulo text NOT NULL,
  tipo text NOT NULL CHECK (tipo IN ('fonte','sintese','card','template','indice','outro')),
  proveniencia jsonb NOT NULL DEFAULT '{}', resumo text NULL, conteudo text NOT NULL,
  source_sha text NOT NULL, ativo boolean NOT NULL DEFAULT true,
  busca tsvector GENERATED ALWAYS AS (
    setweight(to_tsvector('portuguese', coalesce(titulo, '')), 'A') ||
    setweight(to_tsvector('portuguese', coalesce(resumo, '')), 'B') ||
    setweight(to_tsvector('portuguese', left(coalesce(conteudo, ''), 900000)), 'C')) STORED,
  created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (agent_id, slug));
CREATE TABLE __S__.knowledge_revisions (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), org_id uuid NOT NULL,
  document_id uuid NOT NULL REFERENCES __S__.knowledge_documents(id) ON DELETE CASCADE,
  op text NOT NULL CHECK (op IN ('create','update','archive','import')), snapshot jsonb NOT NULL,
  author_id uuid NULL, motivo text NULL, created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now());
"""


def _agents_ed_ddl() -> str:
    """013-shaped knowledge tables + the real 018 file, `agents` → scratch schema."""
    from settings import REPO_ROOT

    text = (REPO_ROOT / _AGENTS_ED_MIGRATION).read_text(encoding="utf-8")
    text = re.sub(r"\bagents\.", f"{_AE}.", text)
    text = text.replace("search_path = agents, public", f"search_path = {_AE}, public")
    # the dollar tags the harness reserves must not appear in the migration text
    return _AGENTS_ED_FIXTURE.replace("__S__", _AE) + text


_AE_FIXTURE_STEPS = (
    f"INSERT INTO {_AE}.knowledge_collections (id, org_id, agent_id, slug) VALUES (v_col, v_org, v_agent, 'c');",
    f"INSERT INTO {_AE}.knowledge_documents (org_id, collection_id, agent_id, slug, titulo, tipo, conteudo, "
    "source_sha, ativo) VALUES "
    "(v_org, v_col, v_agent, 'viva-a', 'Viva A', 'fonte', 'limiar alfa viva', 'sha-a', true), "
    "(v_org, v_col, v_agent, 'viva-b', 'Viva B', 'card', 'limiar beta viva', 'sha-b', true), "
    "(v_org, v_col, v_agent, 'arq', 'Arquivada', 'fonte', 'limiar arquivada', 'sha-z', false);",
)
_AE_GOVERN = f"PERFORM {_AE}.govern_collection(v_org, v_col, v_a);"
_AE_DOC = f"(SELECT id FROM {_AE}.knowledge_documents WHERE slug = 'viva-a')"
_AE_ITEM_OF_DOC = f"v_item := (SELECT editorial_item_id FROM {_AE}.knowledge_documents WHERE slug = 'viva-a');"


def _ae_probe(**kw) -> GuardProbe:
    steps = kw.pop("steps")
    return _editorial_probe(
        steps=(*_AE_FIXTURE_STEPS, *steps), ddl=_agents_ed_ddl(), schema=_AE, product="agents",
        provenance=(_AGENTS_ED_MIGRATION,), **kw,
    )


def _ae_count(where: str = "TRUE") -> str:
    return f"(SELECT count(*) FROM {_AE}.search_knowledge(v_org, v_agent, 'limiar', NULL, 20) WHERE {where})"


def _ae_publish_steps() -> tuple[str, ...]:
    """Governed doc `viva-a` is published v1; edit → v2 draft → full round → publish v2."""
    new = "'{\"titulo\":\"Viva A\",\"tipo\":\"fonte\",\"resumo\":null,\"conteudo\":\"limiar alfa NOVA\",\"proveniencia\":{},\"source_sha\":\"sha-a2\"}'::jsonb"
    return (
        _AE_GOVERN, _AE_ITEM_OF_DOC,
        f"PERFORM {_AE}.editorial_transition(v_org, v_item, 'edit', v_a, ARRAY['editorial:editar'], NULL, {new}, repeat('d', 64));",
        f"PERFORM {_AE}.editorial_transition(v_org, v_item, 'submit', v_a, ARRAY['editorial:editar']);",
        f"PERFORM {_AE}.editorial_transition(v_org, v_item, 'approve_editorial', v_b, ARRAY['editorial:revisar']);",
        f"PERFORM {_AE}.editorial_transition(v_org, v_item, 'approve_security', v_c, ARRAY['editorial:revisar_seguranca']);",
        f"PERFORM {_AE}.editorial_transition(v_org, v_item, 'publish', v_d, ARRAY['editorial:publicar']);",
    )


_AGENTS_EDITORIAL_PROBES: tuple[GuardProbe, ...] = (
    _ae_probe(
        probe_id="agents_editorial.backfill_keeps_retrieval", guard_name="govern_collection", allowed=True,
        steps=(
            "IF " + _ae_count() + " <> 2 THEN RAISE EXCEPTION 'agents_editorial_fixture_miscount'; END IF;",
            _AE_GOVERN,
            "IF " + _ae_count() + " <> 2 THEN RAISE EXCEPTION 'agents_editorial_backfill_hides_documents: search_knowledge changed'; END IF;",
            f"IF (SELECT count(*) FROM {_AE}.knowledge_documents WHERE ativo) <> 2 "
            f"OR (SELECT count(*) FROM {_AE}.knowledge_documents WHERE editorial_item_id IS NULL) <> 0 "
            f"OR (SELECT count(*) FROM {_AE}.editorial_items WHERE state = 'publicado' AND published_version_n = 1) <> 2 "
            f"OR (SELECT count(*) FROM {_AE}.editorial_items WHERE state = 'arquivado') <> 1 THEN "
            "RAISE EXCEPTION 'agents_editorial_backfill_wrong_state'; END IF;",
            # idempotent: a second call links nothing new and still hides nothing
            _AE_GOVERN,
            "IF " + _ae_count() + " <> 2 THEN RAISE EXCEPTION 'agents_editorial_backfill_hides_documents: second call'; END IF;",
        ),
        guard_fragment="agents_editorial_", what="governing a collection that already holds live documents",
        rationale="Backfill must make every live document the PUBLISHED v1 — retrieval returns exactly what it "
        "returned before (the E5 #1 risk: hiding documents).",
    ),
    _ae_probe(
        probe_id="agents_editorial.direct_content_edit_refused", guard_name="knowledge_guard_governed",
        steps=(_AE_GOVERN, f"UPDATE {_AE}.knowledge_documents SET conteudo = 'adulterado' WHERE slug = 'viva-a';"),
        guard_fragment="knowledge_governed_write_via_editorial", what="a direct UPDATE of a governed document's content",
        rationale="Live governed content changes only through the review (publish sync), never around it.",
    ),
    _ae_probe(
        probe_id="agents_editorial.direct_deactivate_refused", guard_name="knowledge_guard_governed",
        steps=(_AE_GOVERN, f"UPDATE {_AE}.knowledge_documents SET ativo = false WHERE slug = 'viva-a';"),
        guard_fragment="knowledge_governed_write_via_editorial", what="a direct deactivation of a governed document",
        rationale="Archiving a governed document goes through the editorial archive transition (with a motivo).",
    ),
    _ae_probe(
        probe_id="agents_editorial.unpublished_cannot_be_active", guard_name="knowledge_guard_governed",
        steps=(
            f"v_item := {_AE}.editorial_create_item(v_org, 'knowledge_document', v_agent::text || '/novo', v_a, "
            "ARRAY['editorial:editar'], '{\"titulo\":\"N\",\"tipo\":\"fonte\",\"conteudo\":\"x\",\"source_sha\":\"s\"}'::jsonb, "
            "repeat('e', 64));",
            f"INSERT INTO {_AE}.knowledge_documents (org_id, collection_id, agent_id, slug, titulo, tipo, conteudo, "
            "source_sha, ativo, editorial_item_id) VALUES (v_org, v_col, v_agent, 'novo', 'N', 'fonte', 'x', 's', true, v_item);",
        ),
        guard_fragment="knowledge_unpublished_cannot_be_active", what="activating a document whose item was never published",
        rationale="A draft must be invisible to retrieval until its first publish.",
    ),
    _ae_probe(
        probe_id="agents_editorial.one_document_per_item", guard_name="idx_agents_knowledge_documents_editorial_item",
        steps=(
            _AE_GOVERN,
            f"INSERT INTO {_AE}.knowledge_documents (org_id, collection_id, agent_id, slug, titulo, tipo, conteudo, "
            "source_sha, ativo, editorial_item_id) SELECT v_org, v_col, v_agent, 'dup', 'Dup', 'fonte', 'x', 's', false, "
            f"editorial_item_id FROM {_AE}.knowledge_documents WHERE slug = 'viva-a';",
        ),
        guard_fragment="idx_agents_knowledge_documents_editorial_item",
        what="pointing two documents at the same editorial item",
        rationale="One item governs exactly one document row; two rows sharing an item would publish into both.",
    ),
    _ae_probe(
        probe_id="agents_editorial.draft_is_invisible_published_keeps_serving", guard_name="knowledge_sync_published",
        allowed=True,
        steps=(
            _AE_GOVERN, _AE_ITEM_OF_DOC,
            f"PERFORM {_AE}.editorial_transition(v_org, v_item, 'edit', v_a, ARRAY['editorial:editar'], NULL, "
            "'{\"titulo\":\"Viva A\",\"tipo\":\"fonte\",\"resumo\":null,\"conteudo\":\"limiar alfa NOVA\","
            "\"proveniencia\":{},\"source_sha\":\"sha-a2\"}'::jsonb, repeat('d', 64));",
            f"IF (SELECT conteudo FROM {_AE}.knowledge_documents WHERE slug = 'viva-a') <> 'limiar alfa viva' "
            "OR " + _ae_count("slug = 'viva-a'") + " <> 1 THEN "
            "RAISE EXCEPTION 'agents_editorial_draft_leaked_or_published_stopped_serving'; END IF;",
        ),
        guard_fragment="agents_editorial_", what="minting a draft version of a published governed document",
        rationale="Edit-after-publish: the published version keeps serving, the draft is invisible.",
    ),
    _ae_probe(
        probe_id="agents_editorial.publish_syncs_the_row", guard_name="knowledge_sync_published", allowed=True,
        steps=(
            *_ae_publish_steps(),
            f"IF (SELECT conteudo FROM {_AE}.knowledge_documents WHERE slug = 'viva-a') <> 'limiar alfa NOVA' "
            f"OR (SELECT source_sha FROM {_AE}.knowledge_documents WHERE slug = 'viva-a') <> 'sha-a2' "
            f"OR NOT (SELECT ativo FROM {_AE}.knowledge_documents WHERE slug = 'viva-a') "
            f"OR (SELECT count(*) FROM {_AE}.knowledge_revisions WHERE op = 'update' AND motivo = 'editorial:publish') <> 1 THEN "
            "RAISE EXCEPTION 'agents_editorial_publish_did_not_sync'; END IF;",
        ),
        guard_fragment="agents_editorial_", what="publishing a new version of a governed document",
        rationale="Publish copies the published version onto the row in the same transaction, and writes the revision.",
    ),
    _ae_probe(
        probe_id="agents_editorial.archive_deactivates_the_row", guard_name="knowledge_sync_published", allowed=True,
        steps=(
            _AE_GOVERN, _AE_ITEM_OF_DOC,
            f"PERFORM {_AE}.editorial_transition(v_org, v_item, 'archive', v_d, ARRAY['editorial:publicar'], 'obsoleto');",
            f"IF (SELECT ativo FROM {_AE}.knowledge_documents WHERE slug = 'viva-a') "
            "OR " + _ae_count("slug = 'viva-a'") + " <> 0 THEN "
            "RAISE EXCEPTION 'agents_editorial_archive_did_not_deactivate'; END IF;",
        ),
        guard_fragment="agents_editorial_", what="archiving a governed document",
        rationale="Archive removes the document from retrieval atomically with the transition.",
    ),
    _ae_probe(
        probe_id="agents_editorial.ungoverned_documents_unaffected", guard_name="knowledge_guard_governed", allowed=True,
        steps=(
            f"UPDATE {_AE}.knowledge_documents SET conteudo = 'limiar alfa editada' WHERE slug = 'viva-a';",
            "IF " + _ae_count() + " <> 2 THEN RAISE EXCEPTION 'agents_editorial_ungoverned_write_blocked'; END IF;",
        ),
        guard_fragment="agents_editorial_", what="editing a document of a collection nobody governed",
        rationale="Package-sync collections stay ungoverned: the guard only bites linked (governed) documents.",
    ),
)

# ---------------------------------------------------------------------------
# Registry — social_wiring branding model (migration 204)
# ---------------------------------------------------------------------------
#
# Three partial unique indexes. Self-provisioning: mc_brand_kits has no FK on
# org_id (a fresh gen_random_uuid() org is enough) and mc_brand_references
# only references the probe's own kit, so no fixture row is needed. Every
# insert sits in the sub-block that always ends in RAISE — nothing persists.

_BRANDING_MIGRATIONS = ("204_branding_model.sql",)


def _branding_unique_probe(*, probe_id: str, guard_name: str, steps: str, what: str, rationale: str) -> GuardProbe:
    what_lit = _sql_lit(what)
    return GuardProbe(
        id=probe_id,
        product="social-wiring",
        schema=_SW_SCHEMA,
        guard_name=guard_name,
        kind="write_refusal",
        migrations=_BRANDING_MIGRATIONS,
        rationale=rationale,
        sql=_do_block(f"""
DECLARE
  v_org uuid := gen_random_uuid();
  v_kit uuid;
BEGIN
  IF to_regclass('{_SW_SCHEMA}.mc_brand_kits') IS NULL
     OR to_regclass('{_SW_SCHEMA}.mc_brand_references') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: branding tables do not exist (migration 204 not applied)';
  END IF;
  BEGIN
{steps}
    RAISE EXCEPTION 'NOC_PROBE:permitted: {what_lit} succeeded — the unique guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{guard_name}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
    )


_BRANDING_PROBES: tuple[GuardProbe, ...] = (
    _branding_unique_probe(
        probe_id="branding.one_template_per_org",
        guard_name="mc_brand_kits_one_template_per_org",
        steps=(
            f"    INSERT INTO {_SW_SCHEMA}.mc_brand_kits (org_id, name, is_template) VALUES (v_org, 'NOC probe A', true);\n"
            f"    INSERT INTO {_SW_SCHEMA}.mc_brand_kits (org_id, name, is_template) VALUES (v_org, 'NOC probe B', true);"
        ),
        what="a second Branding Template in the same org",
        rationale="One Branding Template per org: the clone-from-template flow reads 'the' template.",
    ),
    _branding_unique_probe(
        probe_id="branding.unowned_slug_unique",
        guard_name="mc_brand_kits_unowned_slug_uniq",
        steps=(
            f"    INSERT INTO {_SW_SCHEMA}.mc_brand_kits (org_id, name, slug) VALUES (v_org, 'NOC probe A', 'noc-probe');\n"
            f"    INSERT INTO {_SW_SCHEMA}.mc_brand_kits (org_id, name, slug) VALUES (v_org, 'NOC probe B', 'noc-probe');"
        ),
        what="two marca-less brandings with the same (org, slug)",
        rationale="NULL marca_id rows are distinct in the 007 index, so a slug-keyed import would duplicate them.",
    ),
    _branding_unique_probe(
        probe_id="branding.reference_asset_unique",
        guard_name="mc_brand_references_asset_uniq",
        steps=(
            f"    INSERT INTO {_SW_SCHEMA}.mc_brand_kits (org_id, name) VALUES (v_org, 'NOC probe') RETURNING id INTO v_kit;\n"
            f"    INSERT INTO {_SW_SCHEMA}.mc_brand_references (org_id, brand_kit_id, kind, label, storage_path) "
            "VALUES (v_org, v_kit, 'logo', 'noc-probe', 'noc/probe/a');\n"
            f"    INSERT INTO {_SW_SCHEMA}.mc_brand_references (org_id, brand_kit_id, kind, label, storage_path) "
            "VALUES (v_org, v_kit, 'logo', 'noc-probe', 'noc/probe/b');"
        ),
        what="a second uploaded asset with the same (branding, kind, label)",
        rationale="Re-importing a design system must replace, never duplicate, an uploaded asset.",
    ),
)


# ─── SW 218 — campanha intake (sw-lead-to-contract S1) ─────────────────────
_SW_218_SETUP = (
    _table_fixture_check("social_wiring.campanha_veiculacoes")
    + _PROBE_ORG_SETUP
    + """
  INSERT INTO social_wiring.campanhas (org_id, nome) VALUES (v_org, 'noc probe campanha')
  RETURNING id INTO v_prod;  -- v_prod reused as the campanha id
"""
)

_SW_218_PROBES: tuple[GuardProbe, ...] = (
    GuardProbe(
        id="social_wiring.campanha_veiculacoes.meta_ref_unique",
        product="social-wiring",
        schema=_SW_SCHEMA,
        guard_name="campanha_veiculacoes_meta_ref_unico",
        kind="write_refusal",
        migrations=("218_campanha_intake.sql",),
        sql=_constraint_refusal_probe(
            setup_sql=_SW_218_SETUP,
            op_sql="""
    INSERT INTO social_wiring.campanha_veiculacoes (org_id, campanha_id, canal, nivel, ref_tabela, ref_codigo)
    VALUES (v_org, v_prod, 'meta_ads', 'ad', 'ads_objects', 'noc-probe-ad'),
           (v_org, v_prod, 'meta_ads', 'ad', 'ads_objects', 'noc-probe-ad');
""",
            sqlstate_condition="unique_violation",
            constraint_names=("campanha_veiculacoes_meta_ref_unico",),
            what="the same Meta ad registered twice in one org",
        ),
        rationale=(
            "Lead intake resolves ad/adset/campaign/form ids to ONE campanha (CONTRACT §1.2); "
            "a duplicate row would make the imóvel link a guess."
        ),
    ),
    GuardProbe(
        id="social_wiring.campanha_veiculacoes.meta_requires_nivel",
        product="social-wiring",
        schema=_SW_SCHEMA,
        guard_name="campanha_veiculacoes_nivel_valido",
        kind="write_refusal",
        migrations=("218_campanha_intake.sql", "227_campanha_veiculacoes_nivel_not_null.sql"),
        sql=_constraint_refusal_probe(
            setup_sql=_SW_218_SETUP,
            op_sql="""
    INSERT INTO social_wiring.campanha_veiculacoes (org_id, campanha_id, canal, nivel, ref_tabela, ref_codigo)
    VALUES (v_org, v_prod, 'meta_ads', NULL, 'ads_objects', 'noc-probe-no-level');
""",
            sqlstate_condition="check_violation",
            constraint_names=("campanha_veiculacoes_nivel_valido",),
            what="a Meta veiculação without a nivel",
        ),
        rationale=(
            "Without the level, an id could match the wrong Meta object kind at intake "
            "(ad vs adset vs campaign vs form)."
        ),
    ),
)

# ---------------------------------------------------------------------------
# Registry — social_wiring.transcricoes (225): the shared voice-transcription layer.
# ---------------------------------------------------------------------------

_TRANSCRICOES_MIGRATION = "225_transcricoes.sql"
_TRANSCRICOES_SETUP = (
    _table_fixture_check("social_wiring.transcricoes")
    + _PROBE_ORG_SETUP
)

_TRANSCRICOES_PROBES: tuple[GuardProbe, ...] = (
    GuardProbe(
        id="social_wiring.transcricoes.reembolso_so_terminal",
        product="social-wiring",
        schema=_SW_SCHEMA,
        guard_name="transcricoes_reembolso_so_terminal",
        kind="write_refusal",
        migrations=(_TRANSCRICOES_MIGRATION,),
        sql=_constraint_refusal_probe(
            setup_sql=_TRANSCRICOES_SETUP,
            op_sql="""
    INSERT INTO social_wiring.transcricoes
        (org_id, user_id, contexto_tipo, contexto_ref, storage_path, bytes, duracao_s, formato,
         status, minutos_reembolsados)
    VALUES (v_org, gen_random_uuid(), 'noc_probe', 'noc-probe', 'noc/probe.webm', 1, 5, 'webm',
            'concluida', true);
""",
            sqlstate_condition="check_violation",
            constraint_names=("transcricoes_reembolso_so_terminal",),
            what="a refund recorded on a transcription that succeeded",
        ),
        rationale=(
            "Refunded minutes stop counting toward every quota window; a refund on a "
            "finished transcription would hand back minutes that were really used."
        ),
    ),
    GuardProbe(
        id="social_wiring.reservar_transcricao.limite_usuario",
        product="social-wiring",
        schema=_SW_SCHEMA,
        guard_name="reservar_transcricao",
        kind="write_refusal",
        migrations=(_TRANSCRICOES_MIGRATION,),
        sql=_do_block(f"""
DECLARE
  v_org uuid;
  v_user uuid := gen_random_uuid();
  v_res jsonb;
BEGIN
{_TRANSCRICOES_SETUP}
  PERFORM social_wiring.reservar_transcricao(
    gen_random_uuid(), v_org, v_user, 5, 100, 'webm', 'noc_probe', 'a', 'noc/a.webm');
  PERFORM social_wiring.reservar_transcricao(
    gen_random_uuid(), v_org, v_user, 5, 100, 'webm', 'noc_probe', 'b', 'noc/b.webm');
  v_res := social_wiring.reservar_transcricao(
    gen_random_uuid(), v_org, v_user, 5, 100, 'webm', 'noc_probe', 'c', 'noc/c.webm');
  IF (v_res->>'ok')::boolean THEN
    RAISE EXCEPTION 'NOC_PROBE:permitted: a third in-flight transcription for one user succeeded — the quota gate did not fire';
  ELSIF v_res->>'codigo' = 'limite_usuario' THEN
    RAISE EXCEPTION 'NOC_PROBE:refused: third in-flight transcription refused with %', v_res->>'codigo';
  ELSE
    RAISE EXCEPTION 'NOC_PROBE:ambiguous: refused with an unexpected code %', v_res->>'codigo';
  END IF;
END;
"""),
        rationale=(
            "The per-user in-flight cap (2) is what keeps one person from filling the "
            "single-lane transcriber queue; it lives in SQL so it is atomic under the advisory lock."
        ),
    ),
)


_CEREBRO_MIGRATION = "224_cs_cerebro.sql"


def _cerebro_unique_probe(
    *, probe_id: str, guard_name: str, rationale: str, setup_and_dupes: str, detail: str,
) -> GuardProbe:
    """Segundo Cérebro unique-index probe: borrow one real org, fabricate a probe
    marca (rolled back with everything else), run the duplicate-producing
    statements in `setup_and_dupes` (v_org / v_marca are in scope), expect the
    named index to refuse."""
    return GuardProbe(
        id=probe_id,
        product="social-wiring",
        schema=_SW_SCHEMA,
        guard_name=guard_name,
        kind="write_refusal",
        migrations=(_CEREBRO_MIGRATION,),
        rationale=rationale,
        sql=_do_block(f"""
DECLARE
  v_org uuid;
  v_marca uuid;
  v_brain uuid;
BEGIN
{_probe_own_org_sql('v_org', marca_var='v_marca', marca_slug='noc-probe-cerebro')}
  BEGIN
{setup_and_dupes}
    RAISE EXCEPTION 'NOC_PROBE:permitted: {detail} succeeded — the unique guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{guard_name}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
    )


_CEREBRO_PROBES: tuple[GuardProbe, ...] = (
    _cerebro_unique_probe(
        probe_id="cs_brains.marca_sistema.unique",
        guard_name="cs_brains_marca_sistema_uq",
        rationale=(
            "A marca has exactly one Sistema brain per template: the lazy "
            "`GET /brains` creation is idempotent only because this index turns a "
            "concurrent double-create into a conflict the service re-reads."
        ),
        setup_and_dupes=f"""    INSERT INTO {_SW_SCHEMA}.cs_brains (org_id, marca_id, kind, template_slug, name)
    VALUES (v_org, v_marca, 'sistema', 'nucleo-de-influencia', 'noc-probe-a');
    INSERT INTO {_SW_SCHEMA}.cs_brains (org_id, marca_id, kind, template_slug, name)
    VALUES (v_org, v_marca, 'sistema', 'nucleo-de-influencia', 'noc-probe-b');""",
        detail="second Sistema brain of the same template",
    ),
    _cerebro_unique_probe(
        probe_id="cs_brains.marca_name.unique",
        guard_name="cs_brains_marca_name_uq",
        rationale=(
            "Brain names are unique per marca, case-insensitively; the API "
            "pre-checks and answers 409, this index is the backstop under a race."
        ),
        setup_and_dupes=f"""    INSERT INTO {_SW_SCHEMA}.cs_brains (org_id, marca_id, kind, name)
    VALUES (v_org, v_marca, 'custom', 'noc probe brain');
    INSERT INTO {_SW_SCHEMA}.cs_brains (org_id, marca_id, kind, name)
    VALUES (v_org, v_marca, 'custom', 'NOC PROBE BRAIN');""",
        detail="case-variant duplicate brain name",
    ),
    _cerebro_unique_probe(
        probe_id="cs_brain_answers.brain_question.unique",
        guard_name="cs_brain_answers_brain_question_uq",
        rationale=(
            "One answer per (brain, question): autosave upserts by this key, so a "
            "second row would make 'the answer' ambiguous for review and synthesis."
        ),
        setup_and_dupes=f"""    INSERT INTO {_SW_SCHEMA}.cs_brains (org_id, marca_id, kind, template_slug, name)
    VALUES (v_org, v_marca, 'sistema', 'nucleo-de-influencia', 'noc-probe-a')
    RETURNING id INTO v_brain;
    INSERT INTO {_SW_SCHEMA}.cs_brain_answers (org_id, brain_id, question_id, text)
    VALUES (v_org, v_brain, 'nucleo-de-influencia.01', 'a');
    INSERT INTO {_SW_SCHEMA}.cs_brain_answers (org_id, brain_id, question_id, text)
    VALUES (v_org, v_brain, 'nucleo-de-influencia.01', 'b');""",
        detail="duplicate (brain, question) answer",
    ),
)


_CORE_JOBS_DEDUPE_UNIQUE_PROBE = GuardProbe(
    id="core.jobs.dedupe_key.unique",
    product="core",
    schema="public",
    guard_name="ux_jobs_dedupe_key",
    kind="write_refusal",
    migrations=("074_transcription_api.sql",),
    rationale=(
        "Core's job queue (seed jobs template; first consumer: the platform "
        "transcription API) dedupes enqueues on dedupe_key — without the "
        "unique index a retried submit enqueues the same transcription twice "
        "and the one-job-at-a-time worker burns its capacity on duplicates."
    ),
    sql=_do_block("""
DECLARE
  v_key text := 'noc_probe_dedupe_' || gen_random_uuid()::text;
BEGIN
  IF to_regclass('public.jobs') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: public.jobs does not exist (core migration transcription_api not applied)';
  END IF;
  BEGIN
    INSERT INTO public.jobs (type, payload, dedupe_key) VALUES ('noc_probe', '{}'::jsonb, v_key);
    INSERT INTO public.jobs (type, payload, dedupe_key) VALUES ('noc_probe', '{}'::jsonb, v_key);
    RAISE EXCEPTION 'NOC_PROBE:permitted: duplicate dedupe_key insert succeeded — the unique guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%ux_jobs_dedupe_key%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
)


# ---------------------------------------------------------------------------
# Registry — public.products SSO promotion guard (core migration 075).
# A transition INTO deploy_scope='live' without sso_callback_verified_at is
# refused (the probe verdict is recorded by POST /deploy-scope). Borrows an
# existing ativo dev product inside the rollback-only wrapper; nothing persists.
# ---------------------------------------------------------------------------

_SSO_PROMOTION_PROBE = GuardProbe(
    id="products.sso_promotion_requires_probe",
    product="core",
    schema="public",
    guard_name="enforce_sso_promotion_probe",
    kind="write_refusal",
    migrations=("075_sso_promotion_probe_guard.sql",),
    rationale=(
        "Promoting a product to live makes its SSO regime strict; only the API "
        "probes the served bundle. The trigger refuses a hand-written promotion "
        "that lacks the recorded probe verdict (SSO P2.1)."
    ),
    sql=_do_block("""
DECLARE
  v_id uuid;
  v_path text := 'INSERT';
BEGIN
  IF to_regprocedure('public.enforce_sso_promotion_probe()') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: enforce_sso_promotion_probe() missing — core 075 not applied';
  END IF;
  -- Path 1 (always runs, catalog-independent): INSERT a synthetic live row.
  BEGIN
    INSERT INTO public.products (nome, slug, url_base, ativo, deploy_scope, sso_callback_verified_at)
    VALUES ('noc-probe', 'noc-probe-sso-promotion', 'https://noc-probe.invalid', true, 'live', NULL);
    RAISE EXCEPTION 'NOC_PROBE:permitted: INSERT of a live product without a probe verdict succeeded — the guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM NOT LIKE '%without a passing SSO callback probe%' THEN
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected INSERT error (not the guard under test): %', SQLERRM;
    END IF;
  END;
  -- Path 2 (only when a dev product happens to exist): UPDATE transition.
  SELECT id INTO v_id FROM public.products WHERE ativo IS TRUE AND deploy_scope = 'dev' LIMIT 1;
  IF v_id IS NOT NULL THEN
    v_path := 'INSERT+UPDATE';
    BEGIN
      UPDATE public.products SET deploy_scope = 'live', sso_callback_verified_at = NULL WHERE id = v_id;
      RAISE EXCEPTION 'NOC_PROBE:permitted: UPDATE promotion to live without a probe verdict succeeded — the guard did not fire';
    EXCEPTION WHEN OTHERS THEN
      IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
        RAISE;
      ELSIF SQLERRM NOT LIKE '%without a passing SSO callback probe%' THEN
        RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected UPDATE error (not the guard under test): %', SQLERRM;
      END IF;
    END;
  END IF;
  RAISE EXCEPTION 'NOC_PROBE:refused: % path(s) refused by enforce_sso_promotion_probe', v_path;
END;
"""),
)


# ---------------------------------------------------------------------------
# Registry — social-wiring migration 239 (spawn_funil_card no silent drop).
# Incident 2026-10-10: the funil card was silently dropped by ON CONFLICT DO
# NOTHING against a GLOBAL unique on atendimentos.meta_ads_lead_id. Both probes
# are fully self-provisioning (fabricated orgs, a fabricated meta lead whose
# INSERT fires the real spawn trigger) inside the rolled-back transaction; the
# only `no_fixture` path is "migration 239 is not applied" — until then
# predeploy's db_guards leg is blocked, the same apply-before-deploy contract
# APPLIED.md states for schema_drift.
# ---------------------------------------------------------------------------

_SW_240_MIGRATIONS = ("240_spawn_funil_card_sem_descarte_silencioso.sql",)

_SW_240_META_UNIQUE_PROBE = GuardProbe(
    id="social-wiring.atendimentos.org_meta_lead.unique",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="uq_sw_atendimentos_org_meta_lead",
    kind="write_refusal",
    migrations=_SW_240_MIGRATIONS,
    rationale=(
        "One card per (org, meta lead) — scoped by ORG so a card another org "
        "holds can never block this org's card (the 2026-10-10 loss of 6 real "
        "cards). Proves both halves: a second card for the same meta lead in "
        "the same org is refused (23505 on this index), and the same meta "
        "lead in a DIFFERENT org is accepted (the old global unique refused "
        "that and is reported as `blocked`)."
    ),
    sql=_do_block("""
DECLARE
  v_a     uuid := gen_random_uuid();
  v_b     uuid := gen_random_uuid();
  v_m     text := 'noc_probe_' || gen_random_uuid()::text;
  v_stage uuid;
  v_phase text := 'setup';
BEGIN
  IF to_regclass('social_wiring.uq_sw_atendimentos_org_meta_lead') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: uq_sw_atendimentos_org_meta_lead does not exist (migration 239 not applied)';
  END IF;
  BEGIN
    -- The real spawn trigger creates the first card for (v_a, v_m).
    INSERT INTO social_wiring.meta_ads_leads (id, org_id) VALUES (v_m, v_a);
    SELECT id INTO v_stage FROM social_wiring.pipeline_stages
     WHERE org_id = v_a AND pipeline = 'funil' LIMIT 1;
    IF v_stage IS NULL THEN
      RAISE EXCEPTION 'NOC_PROBE:no_fixture: spawn trigger did not provision a funil stage/card for the fabricated org';
    END IF;
    v_phase := 'cross_org';
    INSERT INTO social_wiring.atendimentos (org_id, meta_ads_lead_id, etapa_id, titulo)
    VALUES (v_b, v_m, v_stage, 'noc_probe_other_org');
    v_phase := 'same_org';
    INSERT INTO social_wiring.atendimentos (org_id, meta_ads_lead_id, etapa_id, titulo)
    VALUES (v_a, v_m, v_stage, 'noc_probe_same_org_dup');
    RAISE EXCEPTION 'NOC_PROBE:permitted: a second card for the same (org, meta lead) was accepted — the unique guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:%' THEN
      RAISE;
    ELSIF v_phase = 'same_org' AND SQLERRM LIKE '%uq_sw_atendimentos_org_meta_lead%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSIF v_phase = 'cross_org' THEN
      RAISE EXCEPTION 'NOC_PROBE:blocked: the same meta lead in a DIFFERENT org was refused (global unique?): %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error in phase %: %', v_phase, SQLERRM;
    END IF;
  END;
END;
"""),
)

_SW_240_SPAWN_NO_SILENT_DROP_PROBE = GuardProbe(
    id="social-wiring.spawn_funil_card.no_silent_drop",
    product="social-wiring",
    schema=_SW_SCHEMA,
    guard_name="spawn_funil_card",
    kind="write_allowed",
    migrations=_SW_240_MIGRATIONS,
    rationale=(
        "The same-org collision: the meta lead's card is already linked to "
        "ANOTHER lead, then a new lead claims that meta lead. The lead's card "
        "must still exist (no silent drop) and the collision must be visible "
        "as a funil_card_anomalias row. A missing card or missing anomaly is "
        "reported as `violation`. Scope: the same-org shape only — the "
        "cross-org shape is proven by the org-scoped unique probe above "
        "(the card is created because no other org's row can conflict)."
    ),
    sql=_do_block("""
DECLARE
  v_a     uuid := gen_random_uuid();
  v_m     text := 'noc_probe_' || gen_random_uuid()::text;
  v_l0    uuid := gen_random_uuid();
  v_l2    uuid := gen_random_uuid();
  v_card  uuid;
  v_n_card int;
  v_n_anom int;
  v_phase text := 'setup';
BEGIN
  IF to_regclass('social_wiring.funil_card_anomalias') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: social_wiring.funil_card_anomalias does not exist (migration 239 not applied)';
  END IF;
  BEGIN
    -- Card C1 for the meta lead (made by the real trigger), then hand it to
    -- another lead L0 so the "lead_id IS NULL" merge lookup cannot find it.
    INSERT INTO social_wiring.meta_ads_leads (id, org_id) VALUES (v_m, v_a);
    INSERT INTO social_wiring.leads (id, org_id, data_entrada) VALUES (v_l0, v_a, CURRENT_DATE);
    DELETE FROM social_wiring.atendimentos WHERE lead_id = v_l0;
    UPDATE social_wiring.atendimentos SET lead_id = v_l0
     WHERE org_id = v_a AND meta_ads_lead_id = v_m
     RETURNING id INTO v_card;
    IF v_card IS NULL THEN
      RAISE EXCEPTION 'NOC_PROBE:no_fixture: spawn trigger did not create the meta lead card for the fabricated org';
    END IF;
    v_phase := 'collision';
    INSERT INTO social_wiring.leads (id, org_id, data_entrada, meta_lead_id)
    VALUES (v_l2, v_a, CURRENT_DATE, v_m);
    SELECT count(*) INTO v_n_card FROM social_wiring.atendimentos WHERE lead_id = v_l2;
    SELECT count(*) INTO v_n_anom FROM social_wiring.funil_card_anomalias
     WHERE org_id = v_a AND lead_id = v_l2 AND atendimento_existente_id = v_card;
    IF v_n_card = 1 AND v_n_anom = 1 THEN
      RAISE EXCEPTION 'NOC_PROBE:allowed: card kept for the colliding lead and the collision recorded (cards=%, anomalias=%)', v_n_card, v_n_anom;
    END IF;
    RAISE EXCEPTION 'NOC_PROBE:violation: silent drop — cards for the lead=% (want 1), anomaly rows=% (want 1)', v_n_card, v_n_anom;
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:%' THEN
      RAISE;
    ELSIF v_phase = 'collision' THEN
      RAISE EXCEPTION 'NOC_PROBE:blocked: lead insert with a colliding meta lead was refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error in phase %: %', v_phase, SQLERRM;
    END IF;
  END;
END;
"""),
)

_SW_240_PROBES: tuple[GuardProbe, ...] = (
    _SW_240_META_UNIQUE_PROBE,
    _SW_240_SPAWN_NO_SILENT_DROP_PROBE,
)


# ---------------------------------------------------------------------------
# Registry — social_wiring Esteira de reels guards (migration 241,
# esteira-contract.md 2.6). Every probe self-provisions its own fixture (two
# marcas, a headline + roteiro on marca B, a stage) inside the probe
# transaction and rolls back; nothing is borrowed from existing rows except
# the owning org id.
# ---------------------------------------------------------------------------

_SW_241_MIGRATION = "241_cs_esteira.sql"

_SW_241_DECLARE = """
DECLARE
  v_org uuid;
  v_org_b uuid;
  v_etapa_b uuid;
  v_marca_a uuid;
  v_marca_b uuid;
  v_etapa uuid;
  v_head_b uuid;
  v_rot_b uuid;
  v_post uuid;
  v_n bigint;
  v_marca_after uuid;
  v_head_after uuid;
"""

_SW_241_FIXTURE = f"""
{_probe_own_org_sql('v_org', marca_var='v_marca_a', marca_slug='noc-probe-esteira-a')}
{_probe_own_org_sql('v_org_b', marca_var='v_marca_b', marca_slug='noc-probe-esteira-b')}
  INSERT INTO {_SW_SCHEMA}.pipeline_stages (org_id, pipeline, slug, label, posicao)
  VALUES (v_org, 'esteira', 'noc_probe_esteira', 'noc probe', 9999) RETURNING id INTO v_etapa;
  INSERT INTO {_SW_SCHEMA}.pipeline_stages (org_id, pipeline, slug, label, posicao)
  VALUES (v_org_b, 'esteira', 'noc_probe_esteira', 'noc probe', 9999) RETURNING id INTO v_etapa_b;
  INSERT INTO {_SW_SCHEMA}.cs_headlines (org_id, marca_id, texto)
  VALUES (v_org_b, v_marca_b, 'noc probe headline') RETURNING id INTO v_head_b;
  INSERT INTO {_SW_SCHEMA}.cs_roteiros (org_id, marca_id, nome, headline_texto)
  VALUES (v_org_b, v_marca_b, 'noc probe roteiro', 'noc probe headline') RETURNING id INTO v_rot_b;
"""


def _sw241_post_ins(marca: str = "v_marca_a", *, cols: str = "", vals: str = "", titulo: str = "'noc probe post'") -> str:
    """One `cs_posts` insert (statement text, no trailing `;`) on the fixture stage."""
    # One marca per org (SW 339): marca B lives in the fixture's second org, with its own stage.
    org, etapa = ("v_org_b", "v_etapa_b") if marca == "v_marca_b" else ("v_org", "v_etapa")
    return (
        f"INSERT INTO {_SW_SCHEMA}.cs_posts (org_id, marca_id, titulo, etapa_id{cols}) "
        f"VALUES ({org}, {marca}, {titulo}, {etapa}{vals})"
    )


def _sw241_refusal_probe(
    *, probe_id: str, guard_name: str, statements: str, permitted_msg: str, rationale: str
) -> GuardProbe:
    """Refusal probe for a migration-241 guard. `statements` run in the inner block;
    the LAST one must be the refused write. Anything other than the named guard's
    error is `ambiguous`, never a silent pass."""
    return GuardProbe(
        id=probe_id,
        product="social-wiring",
        schema=_SW_SCHEMA,
        guard_name=guard_name,
        kind="write_refusal",
        migrations=(_SW_241_MIGRATION,),
        rationale=rationale,
        sql=_do_block(f"""
{_SW_241_DECLARE}
BEGIN
{_SW_241_FIXTURE}
  BEGIN
{statements}
    RAISE EXCEPTION 'NOC_PROBE:permitted: {_sql_lit(permitted_msg)} - the guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{guard_name}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
    )


def _sw241_stmt(sql: str) -> str:
    return f"    {sql};"


_SW_241_PROBES: tuple[GuardProbe, ...] = (
    _sw241_refusal_probe(
        probe_id="sw241_post_headline_outra_marca",
        guard_name="cs_posts_headline_marca_fk",
        statements=_sw241_stmt(_sw241_post_ins("v_marca_a", cols=", headline_id", vals=", v_head_b")),
        permitted_msg="post on marca A bound to a headline of marca B",
        rationale="The post->headline FK is composite on (id, marca_id): a post can never bind another marca's headline, even through a service-role bug.",
    ),
    _sw241_refusal_probe(
        probe_id="sw241_post_roteiro_outra_marca",
        guard_name="cs_posts_roteiro_marca_fk",
        statements=_sw241_stmt(_sw241_post_ins("v_marca_a", cols=", roteiro_id", vals=", v_rot_b")),
        permitted_msg="post on marca A bound to a roteiro of marca B",
        rationale="The post->roteiro FK is composite on (id, marca_id): a post can never bind another marca's roteiro.",
    ),
    _sw241_refusal_probe(
        probe_id="sw241_headline_unico_por_post",
        guard_name="cs_posts_headline_uq",
        statements=(
            _sw241_stmt(_sw241_post_ins("v_marca_b", cols=", headline_id", vals=", v_head_b"))
            + "\n"
            + _sw241_stmt(_sw241_post_ins("v_marca_b", cols=", headline_id", vals=", v_head_b", titulo="'noc probe post 2'"))
        ),
        permitted_msg="second post bound to the same headline",
        rationale="A headline belongs to at most one post.",
    ),
    _sw241_refusal_probe(
        probe_id="sw241_roteiro_unico_por_post",
        guard_name="cs_posts_roteiro_uq",
        statements=(
            _sw241_stmt(_sw241_post_ins("v_marca_b", cols=", roteiro_id", vals=", v_rot_b"))
            + "\n"
            + _sw241_stmt(_sw241_post_ins("v_marca_b", cols=", roteiro_id", vals=", v_rot_b", titulo="'noc probe post 2'"))
        ),
        permitted_msg="second post bound to the same roteiro",
        rationale="A roteiro belongs to at most one post.",
    ),
    _sw241_refusal_probe(
        probe_id="sw241_post_formato",
        guard_name="cs_posts_formato_check",
        statements=_sw241_stmt(_sw241_post_ins(cols=", formato", vals=", 'tiktok'")),
        permitted_msg="post with formato=tiktok",
        rationale="formato is a closed set (reel/carrossel/story/feed since migration 352); a new format is a deliberate migration, not a free-text value.",
    ),
    _sw241_refusal_probe(
        probe_id="sw241_post_titulo_vazio",
        guard_name="cs_posts_titulo_check",
        statements=_sw241_stmt(_sw241_post_ins(titulo="'  '")),
        permitted_msg="post with a blank titulo",
        rationale="A post needs a trimmed, non-empty working title (1..200).",
    ),
    _sw241_refusal_probe(
        probe_id="sw241_post_hashtags_max",
        guard_name="cs_posts_hashtags_max",
        statements=_sw241_stmt(
            _sw241_post_ins(cols=", hashtags", vals=", ARRAY(SELECT 'h' || g FROM generate_series(1, 31) g)")
        ),
        permitted_msg="post with 31 hashtags",
        rationale="Instagram allows at most 30 hashtags; the database refuses the 31st.",
    ),
    _sw241_refusal_probe(
        probe_id="sw241_post_permalink",
        guard_name="cs_posts_permalink_check",
        statements=_sw241_stmt(_sw241_post_ins(cols=", permalink", vals=", 'http://evil'")),
        permitted_msg="post with a non-instagram http permalink",
        rationale="The permalink is rendered as a link: https instagram.com only (no SSRF / open-redirect surface).",
    ),
    GuardProbe(
        id="sw241_stage_esteira_ok",
        product="social-wiring",
        schema=_SW_SCHEMA,
        guard_name="pipeline_stages_papel_check",
        kind="write_allowed",
        migrations=(_SW_241_MIGRATION,),
        rationale=(
            "The widened pipeline/papel CHECKs must accept the Esteira board: a stage with "
            "pipeline='esteira' and papel='postado' (a fabricated org, so no real board collides)."
        ),
        sql=_do_block(f"""
BEGIN
  -- no_fixture: none needed (a fabricated org id owns the stage; nothing real is borrowed)
  BEGIN
    INSERT INTO {_SW_SCHEMA}.pipeline_stages (org_id, pipeline, slug, label, posicao, papel)
    VALUES (gen_random_uuid(), 'esteira', 'noc_probe_postado', 'noc probe', 0, 'postado');
    RAISE EXCEPTION 'NOC_PROBE:allowed: esteira/postado stage insert succeeded - the widened CHECKs accept the board';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:allowed:%' THEN
      RAISE;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:blocked: esteira/postado stage insert was refused: %', SQLERRM;
    END IF;
  END;
END;
"""),
    ),
    GuardProbe(
        id="sw241_stage_pipeline_invalido",
        product="social-wiring",
        schema=_SW_SCHEMA,
        guard_name="pipeline_stages_pipeline_check",
        kind="write_refusal",
        migrations=(_SW_241_MIGRATION,),
        rationale="Widening the pipeline CHECK must not open it: an unknown pipeline key is still refused.",
        sql=_do_block(f"""
BEGIN
  -- no_fixture: none needed (a fabricated org id owns the stage; nothing real is borrowed)
  BEGIN
    INSERT INTO {_SW_SCHEMA}.pipeline_stages (org_id, pipeline, slug, label, posicao)
    VALUES (gen_random_uuid(), 'xyz', 'noc_probe_xyz', 'noc probe', 0);
    RAISE EXCEPTION 'NOC_PROBE:permitted: stage with pipeline=xyz inserted - the guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%pipeline_stages_pipeline_check%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
    ),
    GuardProbe(
        id="sw241_equipe_nome_unico",
        product="social-wiring",
        schema=_SW_SCHEMA,
        guard_name="cs_equipe_nome_uq",
        kind="write_refusal",
        migrations=(_SW_241_MIGRATION,),
        rationale="One team member per (org, lower(nome)): a case-variant re-add is refused, never a second person.",
        sql=_do_block(f"""
DECLARE
  v_org uuid;
BEGIN
{_probe_own_org_sql('v_org')}  BEGIN
    INSERT INTO {_SW_SCHEMA}.cs_equipe (org_id, nome) VALUES (v_org, 'noc probe equipe');
    INSERT INTO {_SW_SCHEMA}.cs_equipe (org_id, nome) VALUES (v_org, 'NOC PROBE EQUIPE');
    RAISE EXCEPTION 'NOC_PROBE:permitted: case-variant duplicate team member inserted - the guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%cs_equipe_nome_uq%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
    ),
    GuardProbe(
        id="sw241_headline_delete_nulls_only_fk",
        product="social-wiring",
        schema=_SW_SCHEMA,
        guard_name="cs_posts_headline_marca_fk",
        kind="state_assertion",
        migrations=(_SW_241_MIGRATION,),
        rationale=(
            "Deleting a bound headline must null ONLY cs_posts.headline_id (column-list SET NULL): "
            "marca_id is NOT NULL, so a plain SET NULL would make the delete fail or orphan the post."
        ),
        sql=_do_block(f"""
{_SW_241_DECLARE}
BEGIN
{_SW_241_FIXTURE}
  {_sw241_post_ins("v_marca_b", cols=", headline_id", vals=", v_head_b")} RETURNING id INTO v_post;
  BEGIN
    DELETE FROM {_SW_SCHEMA}.cs_headlines WHERE id = v_head_b;
  EXCEPTION WHEN OTHERS THEN
    RAISE EXCEPTION 'NOC_PROBE:violation: deleting a bound headline failed instead of nulling the FK: %', SQLERRM;
  END;
  SELECT marca_id, headline_id INTO v_marca_after, v_head_after
    FROM {_SW_SCHEMA}.cs_posts WHERE id = v_post;
  IF v_marca_after IS DISTINCT FROM v_marca_b OR v_head_after IS NOT NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:violation: after the headline delete marca_id=% headline_id=% (want marca intact, headline NULL)', v_marca_after, v_head_after;
  END IF;
  RAISE EXCEPTION 'NOC_PROBE:clean: headline delete nulled headline_id and left marca_id intact';
END;
"""),
    ),
    GuardProbe(
        id="sw241_status_pagina",
        product="social-wiring",
        schema=_SW_SCHEMA,
        guard_name="status_pagina_241",
        kind="state_assertion",
        migrations=(_SW_241_MIGRATION,),
        rationale=(
            "The nav rows 241 owns: branding/carrosseis are producao and the Esteira is desenvolvimento "
            "-- or producao once the owner promotes it (a promotion must not turn this probe red)."
        ),
        sql=_state_assertion_probe(
            select_count_sql=(
                f"SELECT (SELECT count(*) FROM (VALUES ('media-creation-branding'), ('media-creation-carrosseis')) AS e(n) "
                f"WHERE NOT EXISTS (SELECT 1 FROM {_SW_SCHEMA}.status_pagina p WHERE p.nome_pagina = e.n AND p.status = 'producao')) "
                f"+ (SELECT CASE WHEN EXISTS (SELECT 1 FROM {_SW_SCHEMA}.status_pagina WHERE nome_pagina = 'media-creation-esteira' "
                f"AND status IN ('desenvolvimento', 'producao')) THEN 0 ELSE 1 END) "
                "INTO v_count;"
            ),
            clean_message="status_pagina rows match migration 241",
            violation_message_prefix="status_pagina rows diverge from migration 241:",
        ),
    ),
    # --- remaining declared guards of 241 (the migration-guard-has-probe keeper wants every one) ---
    _sw241_refusal_probe(
        probe_id="sw241_movimento_pipeline_invalido",
        guard_name="pipeline_movimentos_pipeline_check",
        statements=_sw241_stmt(
            f"INSERT INTO {_SW_SCHEMA}.pipeline_movimentos (org_id, pipeline, entidade_id, para_etapa_id, responsavel_id) "
            "VALUES (v_org, 'xyz', gen_random_uuid(), v_etapa, gen_random_uuid())"
        ),
        permitted_msg="stage move recorded for pipeline=xyz",
        rationale="Widening the history table's pipeline CHECK for 'esteira' must not open it: an unknown pipeline key is still refused.",
    ),
    _sw241_refusal_probe(
        probe_id="sw241_post_legenda_max",
        guard_name="cs_posts_legenda_check",
        statements=_sw241_stmt(_sw241_post_ins(cols=", legenda", vals=", repeat('x', 2201)")),
        permitted_msg="post with a 2201-char legenda",
        rationale="Instagram captions are capped at 2 200 characters.",
    ),
    _sw241_refusal_probe(
        probe_id="sw241_post_primeiro_comentario_max",
        guard_name="cs_posts_primeiro_comentario_check",
        statements=_sw241_stmt(_sw241_post_ins(cols=", primeiro_comentario", vals=", repeat('x', 2201)")),
        permitted_msg="post with a 2201-char primeiro_comentario",
        rationale="The first comment is an Instagram comment: capped at 2 200 characters.",
    ),
    _sw241_refusal_probe(
        probe_id="sw241_post_links_producao_array",
        guard_name="cs_posts_links_producao_check",
        statements=_sw241_stmt(_sw241_post_ins(cols=", links_producao", vals=", '{}'::jsonb")),
        permitted_msg="post whose links_producao is a JSON object",
        rationale="links_producao is a list of {rotulo, url}; a non-array would break every reader.",
    ),
    _sw241_refusal_probe(
        probe_id="sw241_post_motivo_bloqueio_max",
        guard_name="cs_posts_motivo_bloqueio_check",
        statements=_sw241_stmt(_sw241_post_ins(cols=", motivo_bloqueio", vals=", repeat('x', 1001)")),
        permitted_msg="post with a 1001-char motivo_bloqueio",
        rationale="The block/cancel reason is capped at 1 000 characters.",
    ),
    _sw241_refusal_probe(
        probe_id="sw241_post_nota_descricao_unica",
        guard_name="uq_cs_post_notas_one_descricao",
        statements=(
            _sw241_stmt(_sw241_post_ins("v_marca_a") + " RETURNING id INTO v_post")
            + "\n"
            + _sw241_stmt(
                f"INSERT INTO {_SW_SCHEMA}.cs_post_notas (org_id, post_id, tipo, corpo) "
                "VALUES (v_org, v_post, 'descricao', 'noc probe a')"
            )
            + "\n"
            + _sw241_stmt(
                f"INSERT INTO {_SW_SCHEMA}.cs_post_notas (org_id, post_id, tipo, corpo) "
                "VALUES (v_org, v_post, 'descricao', 'noc probe b')"
            )
        ),
        permitted_msg="second live descricao note on one post",
        rationale="One live `descricao` note per post: the card has a single description.",
    ),
    _sw241_refusal_probe(
        probe_id="sw241_post_tag_nome_unico",
        guard_name="uq_cs_post_tags_org_nome",
        statements=(
            _sw241_stmt(f"INSERT INTO {_SW_SCHEMA}.cs_post_tags (org_id, nome, cor) VALUES (v_org, 'noc probe tag', '#aabbcc')")
            + "\n"
            + _sw241_stmt(f"INSERT INTO {_SW_SCHEMA}.cs_post_tags (org_id, nome, cor) VALUES (v_org, 'NOC PROBE TAG', '#aabbcc')")
        ),
        permitted_msg="case-variant duplicate post tag",
        rationale="One label per (org, lower(nome)): a case-variant re-add is refused, never a second tag.",
    ),
)


# ---------------------------------------------------------------------------
# Registry -- commerce.commerce_coupons guards (commerce 012, generated by the
# commerce organ). Self-contained: a coupon needs only a fresh org_id, no fixture row.
# ---------------------------------------------------------------------------

_COMMERCE_SCHEMA = "commerce"


def _commerce_coupon_probe(*, probe_id: str, guard_name: str, kind: str, rationale: str, rows_sql: str, permitted: str) -> GuardProbe:
    return GuardProbe(
        id=probe_id,
        product="commerce",
        schema=_COMMERCE_SCHEMA,
        guard_name=guard_name,
        kind="write_refusal",
        migrations=("012_commerce.sql",),
        rationale=rationale,
        sql=_do_block(f"""
DECLARE
  v_org uuid := gen_random_uuid();
BEGIN
  IF to_regclass('{_COMMERCE_SCHEMA}.commerce_coupons') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: {_COMMERCE_SCHEMA}.commerce_coupons does not exist (commerce 012 not applied)';
  END IF;
  BEGIN
    {rows_sql}
    RAISE EXCEPTION 'NOC_PROBE:permitted: {permitted} -- the {kind} guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{guard_name}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
    )


_COMMERCE_COUPON_PERCENT_PROBE = _commerce_coupon_probe(
    probe_id="commerce_coupons.percent_range",
    guard_name="commerce_coupons_percent_range",
    kind="check",
    rationale=(
        "A percent coupon above 100 would price an order below zero; the quote recomputes "
        "server-side, but the table must still refuse the row."
    ),
    rows_sql=f"INSERT INTO {_COMMERCE_SCHEMA}.commerce_coupons (org_id, code, kind, value) VALUES (v_org, 'PROBE', 'percent', 101);",
    permitted="a 101 percent coupon insert succeeded"  # no bare % -- it is a RAISE placeholder,
)

_COMMERCE_COUPON_CODE_UNIQUE_PROBE = _commerce_coupon_probe(
    probe_id="commerce_coupons.code.unique_per_org",
    guard_name="uq_commerce_coupons_org_code",
    kind="unique",
    rationale=(
        "Coupon codes are unique per org, case-insensitively: two 'PROMO'/'promo' rows would "
        "make the redeemed discount depend on read order."
    ),
    rows_sql=(
        f"INSERT INTO {_COMMERCE_SCHEMA}.commerce_coupons (org_id, code, kind, value) VALUES (v_org, 'PROMO', 'fixed', 100);\n"
        f"    INSERT INTO {_COMMERCE_SCHEMA}.commerce_coupons (org_id, code, kind, value) VALUES (v_org, 'promo', 'fixed', 100);"
    ),
    permitted="a case-variant duplicate coupon code insert succeeded",
)


# ---------------------------------------------------------------------------
# Orbity migration 018 (automation live) -- idempotency key, subject CHECKs,
# claim status vocabulary, WhatsApp connection webhook token uniqueness.
# Each probe provisions its own flow/step/execution specimen inside the
# rollback-only wrapper (nothing persists).
# ---------------------------------------------------------------------------

_ORBITY_SCHEMA = "orbity"

_ORBITY_FLOW_FIXTURE = (
    f"INSERT INTO {_ORBITY_SCHEMA}.automation_flows (id, org_id, name, trigger_type) "
    "VALUES (v_flow, v_org, 'noc_probe', 'task_created');"
)


def _orbity_018_probe(*, probe_id: str, guard_name: str, kind: str, rationale: str, setup_sql: str, rows_sql: str, permitted: str, table: str) -> GuardProbe:
    return GuardProbe(
        id=probe_id,
        product="orbity",
        schema=_ORBITY_SCHEMA,
        guard_name=guard_name,
        kind="write_refusal",
        migrations=("018_automation_live.sql",),
        rationale=rationale,
        sql=_do_block(f"""
DECLARE
  v_org uuid := gen_random_uuid();
  v_flow uuid := gen_random_uuid();
  v_step uuid := gen_random_uuid();
  v_exec uuid := gen_random_uuid();
BEGIN
  IF to_regclass('{_ORBITY_SCHEMA}.{table}') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: {_ORBITY_SCHEMA}.{table} does not exist (orbity 018 not applied)';
  END IF;
  {setup_sql}
  BEGIN
    {rows_sql}
    RAISE EXCEPTION 'NOC_PROBE:permitted: {permitted} -- the {kind} guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{guard_name}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
    )


_ORBITY_EXEC_INS = (
    f"INSERT INTO {_ORBITY_SCHEMA}.automation_executions (org_id, flow_id, subject_type, subject_id{{extra_cols}}) "
    "VALUES (v_org, v_flow, {subject_type}, {subject_id}{extra_vals});"
)

_ORBITY_018_PROBES: tuple[GuardProbe, ...] = (
    _orbity_018_probe(
        probe_id="orbity.whatsapp_connections.webhook_token_unique",
        guard_name="idx_orbity_whatsapp_connections_webhook_token",
        kind="unique",
        table="whatsapp_connections",
        rationale="The webhook token routes an unauthenticated inbound call to an org; two connections sharing one would cross-deliver messages between orgs.",
        setup_sql="",
        rows_sql=(
            f"INSERT INTO {_ORBITY_SCHEMA}.whatsapp_connections (org_id, user_id, label, base_url, encrypted_api_key, webhook_token) "
            "VALUES (v_org, gen_random_uuid(), 'a', 'http://x', 'k', 'noc_probe_tok');\n"
            f"    INSERT INTO {_ORBITY_SCHEMA}.whatsapp_connections (org_id, user_id, label, base_url, encrypted_api_key, webhook_token) "
            "VALUES (v_org, gen_random_uuid(), 'b', 'http://x', 'k', 'noc_probe_tok');"
        ),
        permitted="two connections with the same webhook_token were inserted",
    ),
    _orbity_018_probe(
        probe_id="orbity.automation_executions.subject_type_vocab",
        guard_name="automation_executions_subject_type_check",
        kind="check",
        table="automation_executions",
        rationale="subject_type selects how the engine loads the run's contact; an unknown value would resolve to no subject.",
        setup_sql=_ORBITY_FLOW_FIXTURE,
        rows_sql=_ORBITY_EXEC_INS.format(extra_cols="", extra_vals="", subject_type="'noc_probe_bogus'", subject_id="gen_random_uuid()"),
        permitted="an execution with an out-of-vocabulary subject_type was inserted",
    ),
    _orbity_018_probe(
        probe_id="orbity.automation_executions.one_resolvable_subject",
        guard_name="automation_executions_subject_check",
        kind="check",
        table="automation_executions",
        rationale="Every run needs a resolvable subject: a non-lead run without subject_id (or a lead run without lead_id) can never load its contact and would orphan.",
        setup_sql=_ORBITY_FLOW_FIXTURE,
        rows_sql=_ORBITY_EXEC_INS.format(extra_cols="", extra_vals="", subject_type="'task'", subject_id="NULL"),
        permitted="a task-subject execution without subject_id was inserted",
    ),
    _orbity_018_probe(
        probe_id="orbity.automation_executions.trigger_key_unique_per_flow",
        guard_name="automation_executions_flow_trigger_key_ux",
        kind="unique",
        table="automation_executions",
        rationale="The per-occurrence key is the idempotency guarantee: a re-delivered event must never start the same flow twice (a client would get the message twice).",
        setup_sql=_ORBITY_FLOW_FIXTURE,
        rows_sql=(
            _ORBITY_EXEC_INS.format(extra_cols=", trigger_key", extra_vals=", 'noc_probe_key'", subject_type="'task'", subject_id="gen_random_uuid()")
            + "\n    "
            + _ORBITY_EXEC_INS.format(extra_cols=", trigger_key", extra_vals=", 'noc_probe_key'", subject_type="'task'", subject_id="gen_random_uuid()")
        ),
        permitted="a second execution with the same (flow_id, trigger_key) was inserted",
    ),
    _orbity_018_probe(
        probe_id="orbity.automation_pending_actions.status_vocab",
        guard_name="automation_pending_actions_status_check",
        kind="check",
        table="automation_pending_actions",
        rationale="The drain's claim protocol depends on the closed status vocabulary (pending/processing/sent/skipped/failed); an unknown status would never be picked up nor recovered.",
        setup_sql=(
            _ORBITY_FLOW_FIXTURE
            + f"\n  INSERT INTO {_ORBITY_SCHEMA}.automation_steps (id, org_id, flow_id, ord, step_type) VALUES (v_step, v_org, v_flow, 0, 'end');"
            + "\n  " + _ORBITY_EXEC_INS.format(extra_cols="", extra_vals="", subject_type="'task'", subject_id="gen_random_uuid()").replace("(org_id, flow_id,", "(id, org_id, flow_id,").replace("VALUES (v_org,", "VALUES (v_exec, v_org,")
        ),
        rows_sql=(
            f"INSERT INTO {_ORBITY_SCHEMA}.automation_pending_actions (org_id, execution_id, step_id, scheduled_for, status) "
            "VALUES (v_org, v_exec, v_step, now(), 'noc_probe_bogus');"
        ),
        permitted="a pending action with an out-of-vocabulary status was inserted",
    ),
)


# ---------------------------------------------------------------------------
# Nós no Limiar (ex-monica) migration 015 (WhatsApp connections + inbox) -- the webhook token is the routing credential of the
# PUBLIC inbound webhook: two connections sharing one would cross-deliver messages between orgs.
# ---------------------------------------------------------------------------

_NOSNOLIMIAR_SCHEMA = "nosnolimiar"

# 015 created it as idx_monica_whatsapp_connections_webhook_token; nosnolimiar 024 renamed it (product rename 2026-11-14).
_NOSNOLIMIAR_WA_WEBHOOK_TOKEN_UNIQUE_PROBE = GuardProbe(
    id="nosnolimiar.whatsapp_connections.webhook_token_unique",
    product="nosnolimiar",
    schema=_NOSNOLIMIAR_SCHEMA,
    guard_name="idx_nosnolimiar_whatsapp_connections_webhook_token",
    kind="write_refusal",
    migrations=("015_whatsapp.sql", "024_rename_monica_indexes.sql"),
    rationale="The webhook token routes an unauthenticated inbound call to an org; two connections sharing one would cross-deliver conversations between orgs.",
    sql=_do_block(f"""
DECLARE
  v_org uuid := gen_random_uuid();
BEGIN
  IF to_regclass('{_NOSNOLIMIAR_SCHEMA}.whatsapp_connections') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: {_NOSNOLIMIAR_SCHEMA}.whatsapp_connections does not exist (nosnolimiar 015 not applied)';
  END IF;
  BEGIN
    INSERT INTO {_NOSNOLIMIAR_SCHEMA}.whatsapp_connections (org_id, user_id, label, base_url, encrypted_api_key, webhook_token)
    VALUES (v_org, gen_random_uuid(), 'a', 'http://x', 'k', 'noc_probe_tok');
    INSERT INTO {_NOSNOLIMIAR_SCHEMA}.whatsapp_connections (org_id, user_id, label, base_url, encrypted_api_key, webhook_token)
    VALUES (v_org, gen_random_uuid(), 'b', 'http://x', 'k', 'noc_probe_tok');
    RAISE EXCEPTION 'NOC_PROBE:permitted: two connections with the same webhook_token were inserted -- the unique guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%idx_nosnolimiar_whatsapp_connections_webhook_token%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
)


_M_JULIA_ENVIO = "270_lais_envio.sql"
_T_JULIA_ENVIO = (
    f"{_S}.julia_contatos", f"{_S}.julia_envio_regras", f"{_S}.julia_envio_politicas", f"{_S}.julia_envio_entregas",
)


def _envio_probe(probe_id: str, guard: str, rationale: str, ops_sql: str, cond: str, what: str) -> GuardProbe:
    return _sw_junction_probe(
        probe_id=f"julia_envio.{probe_id}", guard_name=guard, migration=_M_JULIA_ENVIO, rationale=rationale,
        fixtures=("registry",), ops_sql=ops_sql, sqlstate_condition=cond, what=what, tabelas=_T_JULIA_ENVIO,
    )


def _envio_regra_ins(cols: str = "operacao", vals: str = "'compra'") -> str:
    return f"    INSERT INTO {_S}.julia_envio_regras (org_id, {cols})\n    VALUES (v_org, {vals});"


def _envio_entrega_ins(gatilho: str = "'manual'", status: str = "'ok'", erro: str = "NULL") -> str:
    return _julia_contato_ins() + "\n" + _julia_child_ins("julia_envio_entregas", "gatilho, status, erro", f"{gatilho}, {status}, {erro}")


#: Migration 270 -- Julia wave 3 (envio ao SW). Unapplied guards read `no_fixture`, `refused` once applied.
_SW_JULIA_ENVIO_PROBES: tuple[GuardProbe, ...] = (
    _envio_probe(
        "regras.operacao_valida", "julia_envio_regras_operacao_valida",
        "The rule is looked up by the contato's operacao; an unknown value would never match any contato.",
        _envio_regra_ins("operacao", "'noc_probe_bogus'"), _CHECK, "a send rule for an unknown operacao",
    ),
    _envio_probe(
        "regras.grupos_array", "julia_envio_regras_grupos_array",
        "The evaluator iterates groups of criteria; an object/scalar would crash every qualification.",
        _envio_regra_ins("operacao, grupos", "'compra', '{}'::jsonb"), _CHECK, "a send rule whose grupos is not a JSON array",
    ),
    _envio_probe(
        "regras.operacao_unica", "julia_envio_regras_operacao_uq",
        "Two rules for the same (org, operacao) would make the send decision depend on row order.",
        _envio_regra_ins() + "\n" + _envio_regra_ins(), _UNIQ, "two send rules for the same operacao",
    ),
    _envio_probe(
        "politicas.frios_objeto", "julia_envio_politicas_frios_objeto",
        "The cold-lead policy is read as a mapping (ativo / modo / intervalo); a scalar would crash the timer.",
        f"    INSERT INTO {_S}.julia_envio_politicas (org_id, frios)\n    VALUES (v_org, '[]'::jsonb);",
        _CHECK, "a cold-lead policy that is not a JSON object",
    ),
    _envio_probe(
        "politicas.captacoes_valida", "julia_envio_politicas_captacoes_valida",
        "The captacao policy is enviar|notificar; anything else would silently behave as one of the two.",
        f"    INSERT INTO {_S}.julia_envio_politicas (org_id, captacoes)\n    VALUES (v_org, 'noc_probe_bogus');",
        _CHECK, "a captacao policy outside enviar|notificar",
    ),
    _envio_probe(
        "entregas.gatilho_valido", "julia_envio_entregas_gatilho_valido",
        "The delivery ledger is grouped by trigger in the Leads list; a free-text trigger escapes the vocabulary.",
        _envio_entrega_ins("'noc_probe_bogus'"), _CHECK, "a delivery with an unknown gatilho",
    ),
    _envio_probe(
        "entregas.status_valido", "julia_envio_entregas_status_valido",
        "A delivery is ok or erro; any other status is neither a success nor a retryable failure.",
        _envio_entrega_ins(status="'noc_probe_bogus'", erro="'x'"), _CHECK, "a delivery with an unknown status",
    ),
    _envio_probe(
        "entregas.erro_exige_mensagem", "julia_envio_entregas_erro_exige_mensagem",
        "A failed delivery without its error text cannot be diagnosed from the Leads list.",
        _envio_entrega_ins(status="'erro'"), _CHECK, "an erro delivery with no erro text",
    ),
)



_M_JULIA_CAPT = "278_lais_captacoes.sql"
_T_JULIA_CAPT = (f"{_S}.julia_contatos", f"{_S}.julia_captacoes")


def _capt_probe(probe_id: str, guard: str, rationale: str, ops_sql: str, cond: str, what: str) -> GuardProbe:
    return _sw_junction_probe(
        probe_id=f"julia_captacao.{probe_id}", guard_name=guard, migration=_M_JULIA_CAPT, rationale=rationale,
        fixtures=("registry",), ops_sql=ops_sql, sqlstate_condition=cond, what=what, tabelas=_T_JULIA_CAPT,
    )


def _capt_ins(cols: str = "status", vals: str = "'nova'") -> str:
    return _julia_contato_ins() + "\n" + _julia_child_ins("julia_captacoes", cols, vals)


#: Migration 278 -- Julia wave 8 (captacao). Unapplied guards read `no_fixture`, `refused` once applied.
_SW_JULIA_CAPTACAO_PROBES: tuple[GuardProbe, ...] = (
    _capt_probe(
        "status_valido", "julia_captacoes_status_valido",
        "The status drives which feed actions exist (registrar/descartar only on `nova`); free text escapes it.",
        _capt_ins("status", "'noc_probe_bogus'"), _CHECK, "a julia_captacao with an unknown status",
    ),
    _capt_probe(
        "operacao_valida", "julia_captacoes_operacao_valida",
        "The operacao prefills the imovel finalidades (venda|aluguel); any other token would fail the imovel write later.",
        _capt_ins("operacao", "'noc_probe_bogus'"), _CHECK, "a julia_captacao with an unknown operacao",
    ),
    _capt_probe(
        "registrada_exige_imovel", "julia_captacoes_registrada_exige_imovel",
        "A registrada capture must name the imovel it produced; otherwise the feed links to nothing.",
        _capt_ins("status", "'registrada'"), _CHECK, "a registrada julia_captacao with no imovel_id",
    ),
)


_M_JULIA_CRED = "281_lais_credito.sql"
_T_JULIA_CRED = (
    f"{_S}.julia_contatos", f"{_S}.julia_credito_config", f"{_S}.julia_credito_consentimentos", f"{_S}.julia_credito_analises",
)
_FK = "foreign_key_violation"


def _cred_probe(probe_id: str, guard: str, rationale: str, ops_sql: str, cond: str, what: str) -> GuardProbe:
    return _sw_junction_probe(
        probe_id=f"julia_credito.{probe_id}", guard_name=guard, migration=_M_JULIA_CRED, rationale=rationale,
        fixtures=("registry",), ops_sql=ops_sql, sqlstate_condition=cond, what=what, tabelas=_T_JULIA_CRED,
    )


def _cred_consent_ins(aceito: str = "true", versao: str = "'v1'") -> str:
    return _julia_contato_ins() + "\n" + _julia_child_ins("julia_credito_consentimentos", "aceito, texto_versao", f"{aceito}, {versao}")


def _cred_analise_ins(consent_aceito: str, cols: str = "", vals: str = "") -> str:
    """A probe contato + a consent row (aceito per arg) + an analysis pointing at it (all rolled back)."""
    extra_c = f", {cols}" if cols else ""
    extra_v = f", {vals}" if vals else ""
    return (
        _cred_consent_ins(consent_aceito)
        + f"\n    INSERT INTO {_S}.julia_credito_analises (org_id, contato_id, consentimento_id, provider{extra_c})\n"
        f"    SELECT org_id, contato_id, id, 'noc_probe'{extra_v} FROM {_S}.julia_credito_consentimentos\n"
        "    WHERE org_id = v_org;"
    )


def _cred_config_ins(cols: str, vals: str) -> str:
    return f"    INSERT INTO {_S}.julia_credito_config (org_id, {cols}) VALUES (v_org, {vals});"


#: Migration 281 -- Julia wave 13 (analise de credito). Unapplied guards read `no_fixture`, `refused` once applied.
_SW_JULIA_CREDITO_PROBES: tuple[GuardProbe, ...] = (
    _cred_probe(
        "config_provider_valido", "julia_credito_config_provider_valido",
        "The provider names a factory entry; free text would silently select nothing.",
        _cred_config_ins("provider", "'Not A Token!'"), _CHECK, "a julia_credito_config with a malformed provider",
    ),
    _cred_probe(
        "config_ativo_exige_provider", "julia_credito_config_ativo_exige_provider",
        "An org cannot switch the analysis on with no provider chosen: every run would die at the factory.",
        _cred_config_ins("ativo", "true"), _CHECK, "an active julia_credito_config with no provider",
    ),
    _cred_probe(
        "consent_texto_versao", "julia_credito_consentimentos_texto_versao_nao_vazia",
        "A consent must name the wording the lead agreed to (LGPD evidence); a blank version proves nothing.",
        _cred_consent_ins("true", "'  '"), _CHECK, "a credit consent with a blank texto_versao",
    ),
    _cred_probe(
        "analise_status_valido", "julia_credito_analises_status_valido",
        "The status drives the Interacoes badge and the reprocess rule; free text escapes both.",
        _cred_analise_ins("true", "status", "'noc_probe_bogus'"), _CHECK, "a credit analysis with an unknown status",
    ),
    _cred_probe(
        "analise_consentimento_aceito", "julia_credito_analises_consentimento_aceito",
        "An analysis row asserts it rests on an ACCEPTED consent (contract 17); false is never a valid state.",
        _cred_analise_ins("true", "consentimento_aceito", "false"), _CHECK, "a credit analysis flagged as resting on a refused consent",
    ),
    _cred_probe(
        "analise_consentimento_fk", "julia_credito_analises_consentimento_fk",
        "No financial query may exist behind a REFUSED consent: the composite FK only resolves to aceito = true rows.",
        _cred_analise_ins("false"), _FK, "a credit analysis pointing at a refused consent",
    ),
)


_M_JULIA_STAFF_PROT = "298_julia_staff_protecao_bloqueio.sql"
_T_JULIA_STAFF_PROT = (f"{_S}.julia_staff", f"{_S}.julia_numeros_bloqueados")


def _staff_prot_probe(probe_id: str, guard: str, rationale: str, ops_sql: str, cond: str, what: str) -> GuardProbe:
    return _sw_junction_probe(
        probe_id=f"julia_staff_protecao.{probe_id}", guard_name=guard, migration=_M_JULIA_STAFF_PROT, rationale=rationale,
        fixtures=("registry",), ops_sql=ops_sql, sqlstate_condition=cond, what=what, tabelas=_T_JULIA_STAFF_PROT,
    )


def _staff_ins(cols: str = "", vals: str = "") -> str:
    extra_c = f", {cols}" if cols else ""
    extra_v = f", {vals}" if vals else ""
    return f"    INSERT INTO {_S}.julia_staff (org_id, nome, papel{extra_c})\n    VALUES (v_org, 'noc_probe', 'operador'{extra_v});"


def _bloq_ins(cols: str, vals: str, numero: str = "'5511999990000'") -> str:
    return (
        f"    INSERT INTO {_S}.julia_numeros_bloqueados (org_id, numero, motivo, {cols})\n"
        f"    VALUES (v_org, {numero}, 'noc_probe', {vals});"
    )


#: Migration 298 -- Julia on a public number: org staff list + blocklist. Unapplied guards read `no_fixture`, `refused` once applied.
_SW_JULIA_STAFF_PROT_PROBES: tuple[GuardProbe, ...] = (
    _staff_prot_probe(
        "staff_identificavel", "julia_staff_identificavel",
        "A staff entry with neither a number nor a user identifies no one: it could never match an inbound nor author a human line.",
        _staff_ins(), _CHECK, "a julia_staff row with neither telefone nor user_id",
    ),
    _staff_prot_probe(
        "staff_telefone_unico", "julia_staff_org_telefone_uk",
        "One staff row per WhatsApp number per org: two rows would give one sender two roles.",
        _staff_ins("telefone", "'5511999990000'") + "\n" + _staff_ins("telefone", "'5511999990000'"), _UNIQ,
        "two julia_staff rows for the same (org, telefone)",
    ),
    _staff_prot_probe(
        "bloqueio_auto_expira", "julia_numeros_bloqueados_auto_expira",
        "An automatic block is always TEMPORARY; one with no expiry would lock a number out forever with nobody having decided it.",
        _bloq_ins("origem, gatilho, expira_em", "'automatico', 'limite_taxa', NULL"), _CHECK,
        "an automatic block with no expira_em",
    ),
    _staff_prot_probe(
        "bloqueio_origem_gatilho", "julia_numeros_bloqueados_origem_gatilho",
        "A manual block is by a user (gatilho manual) and an automatic one has a trigger: the mix would misreport why a number is blocked.",
        _bloq_ins("origem, gatilho", "'manual', 'limite_taxa'"), _CHECK, "a manual block carrying an automatic trigger",
    ),
    _staff_prot_probe(
        "bloqueio_desbloqueio", "julia_numeros_bloqueados_desbloqueio",
        "A lifted block must record when it was lifted: the rows are the audit history.",
        _bloq_ins("origem, ativo", "'manual', false"), _CHECK, "an inactive block with no desbloqueado_em",
    ),
    _staff_prot_probe(
        "bloqueio_ativo_unico", "julia_numeros_bloqueados_ativo_uk",
        "One ACTIVE block per number per org: a duplicate would make the unblock leave the number blocked.",
        _bloq_ins("origem, ativo", "'manual', true") + "\n" + _bloq_ins("origem, ativo", "'manual', true"), _UNIQ, "two active blocks for the same (org, numero)",
    ),
)


_M_JULIA_AVAL = "280_lais_avaliacoes_capi.sql"
_T_JULIA_AVAL = (
    f"{_S}.julia_contatos", f"{_S}.julia_avaliacao_config", f"{_S}.julia_avaliacao_pedidos",
    f"{_S}.julia_avaliacoes_cache", f"{_S}.julia_capi_eventos",
)


def _aval_probe(probe_id: str, guard: str, rationale: str, ops_sql: str, cond: str, what: str) -> GuardProbe:
    return _sw_junction_probe(
        probe_id=f"julia_avaliacoes.{probe_id}", guard_name=guard, migration=_M_JULIA_AVAL, rationale=rationale,
        fixtures=("registry",), ops_sql=ops_sql, sqlstate_condition=cond, what=what, tabelas=_T_JULIA_AVAL,
    )


def _aval_cfg_ins(cols: str, vals: str) -> str:
    return f"    INSERT INTO {_S}.julia_avaliacao_config (org_id, {cols})\n    VALUES (v_org, {vals});"


def _aval_cache_ins(nota: str = "5", externo: str = "'noc_probe'") -> str:
    return f"    INSERT INTO {_S}.julia_avaliacoes_cache (org_id, external_id, nota)\n    VALUES (v_org, {externo}, {nota});"


def _aval_pedido_ins(cols: str, vals: str) -> str:
    return _julia_contato_ins() + "\n" + _julia_child_ins("julia_avaliacao_pedidos", cols, vals)


def _capi_ins(cols: str = "evento, dedupe_key", vals: str = "'lead_qualificado', 'noc_probe'") -> str:
    return _julia_contato_ins() + "\n" + _julia_child_ins("julia_capi_eventos", cols, vals)


#: Migration 280 -- Julia wave 13 (avaliacoes + CAPI). Unapplied guards read `no_fixture`, `refused` once applied.
_SW_JULIA_AVALIACOES_PROBES: tuple[GuardProbe, ...] = (
    _aval_probe(
        "config.review_url_https", "julia_avaliacao_config_review_url_https",
        "The review link is sent to leads verbatim; a non-https (or whitespace-bearing) value would be a broken or unsafe link.",
        _aval_cfg_ins("google_review_url", "'ftp://noc_probe'"), _CHECK, "a review link that is not https",
    ),
    _aval_probe(
        "config.pixel_valido", "julia_avaliacao_config_pixel_valido",
        "The pixel id is the CAPI endpoint path segment; a non-numeric value would be an injection into the Graph URL.",
        _aval_cfg_ins("capi_pixel_id", "'noc_probe_bogus'"), _CHECK, "a CAPI pixel id that is not numeric",
    ),
    _aval_probe(
        "pedidos.status_valido", "julia_avaliacao_pedidos_status_valido",
        "The KPI 'pedidos enviados' counts status=enviado; free text would be counted as neither sent nor failed.",
        _aval_pedido_ins("status", "'noc_probe_bogus'"), _CHECK, "a review ask with an unknown status",
    ),
    _aval_probe(
        "pedidos.erro_exige_mensagem", "julia_avaliacao_pedidos_erro_exige_mensagem",
        "A failed review ask without its error text cannot be diagnosed.",
        _aval_pedido_ins("status", "'erro'"), _CHECK, "an erro review ask with no erro text",
    ),
    _aval_probe(
        "cache.nota_valida", "julia_avaliacoes_cache_nota_valida",
        "The distribution chart has five buckets (1-5 stars); any other value falls out of the average and the chart.",
        _aval_cache_ins("9"), _CHECK, "a review with a rating outside 1..5",
    ),
    _aval_probe(
        "cache.externo_unico", "julia_avaliacoes_cache_org_externo_uq",
        "The sync is idempotent on the Google review id; a duplicate would double-count the review in total and average.",
        _aval_cache_ins() + "\n" + _aval_cache_ins(), _UNIQ, "the same Google review cached twice for one org",
    ),
    _aval_probe(
        "capi.evento_valido", "julia_capi_eventos_evento_valido",
        "The event name maps 1:1 to a Meta event; an unknown one would be sent as an undefined signal.",
        _capi_ins("evento, dedupe_key", "'noc_probe_bogus', 'noc_probe'"), _CHECK, "a CAPI signal with an unknown evento",
    ),
    _aval_probe(
        "capi.status_valido", "julia_capi_eventos_status_valido",
        "The status decides whether the sender retries or stops; free text is neither.",
        _capi_ins("evento, dedupe_key, status", "'lead_qualificado', 'noc_probe', 'noc_probe_bogus'"), _CHECK,
        "a CAPI signal with an unknown status",
    ),
    _aval_probe(
        "capi.erro_exige_mensagem", "julia_capi_eventos_erro_exige_mensagem",
        "A failed CAPI signal without its error text cannot be diagnosed.",
        _capi_ins("evento, dedupe_key, status", "'lead_qualificado', 'noc_probe', 'erro'"), _CHECK,
        "an erro CAPI signal with no erro text",
    ),
    _aval_probe(
        "capi.enviado_exige_data", "julia_capi_eventos_enviado_exige_data",
        "A signal marked enviado without its send time lies about when Meta received it.",
        _capi_ins("evento, dedupe_key, status", "'lead_qualificado', 'noc_probe', 'enviado'"), _CHECK,
        "an enviado CAPI signal with no enviado_at",
    ),
    _aval_probe(
        "capi.dedupe_unico", "julia_capi_eventos_dedupe_uq",
        "(org, dedupe_key) unique is what makes a replayed hook send one signal, not two (double-counted conversions).",
        _capi_ins() + "\n" + _julia_child_ins("julia_capi_eventos", "evento, dedupe_key", "'lead_qualificado', 'noc_probe'"),
        _UNIQ, "the same CAPI signal recorded twice",
    ),
)


_M_SIMEC = "284_simec.sql"
_T_SIMEC = (
    f"{_S}.simec_configs", f"{_S}.simec_config_historico", f"{_S}.simec_readouts", f"{_S}.simec_leituras",
)
#: A throwaway Instagram connection (rolled back with the probe) — readouts/profile
#: layers hang off integration_accounts and prod has no Instagram row to borrow.
_SIMEC_ACC_INS = (
    f"    INSERT INTO {_S}.integration_accounts (org_id, provider, account_label, encrypted_credential)\n"
    "    VALUES (v_org, 'instagram', 'noc_probe_simec', '\\x00'::bytea);"
)
_SIMEC_ACC = (
    f"(SELECT id FROM {_S}.integration_accounts WHERE org_id = v_org AND account_label = 'noc_probe_simec')"
)
_SIMEC_FP = "'" + "0" * 64 + "'"


def _simec_probe(probe_id: str, guard: str, rationale: str, ops_sql: str, cond: str, what: str) -> GuardProbe:
    return _sw_junction_probe(
        probe_id=f"simec.{probe_id}", guard_name=guard, migration=_M_SIMEC, rationale=rationale,
        fixtures=("registry",), ops_sql=ops_sql, sqlstate_condition=cond, what=what, tabelas=_T_SIMEC,
    )


def _simec_cfg_ins(platform: str = "'instagram'", overrides: str = "'{}'::jsonb",
                   version: str = "1", account: str = "NULL") -> str:
    return (
        f"    INSERT INTO {_S}.simec_configs (org_id, platform, account_id, overrides, version)\n"
        f"    VALUES (v_org, {platform}, {account}, {overrides}, {version});"
    )


def _simec_readout_ins(platform: str = "'instagram'", start: str = "DATE '2026-10-01'",
                       end: str = "DATE '2026-10-07'", fingerprint: str = _SIMEC_FP) -> str:
    return (
        _SIMEC_ACC_INS
        + f"\n    INSERT INTO {_S}.simec_readouts (org_id, account_id, platform, source, period_start,"
        " period_end, history_start, config_version, config_fingerprint, config)\n"
        f"    VALUES (v_org, {_SIMEC_ACC}, {platform}, 'noc_probe', {start}, {end}, DATE '2026-07-03',"
        f" 'noc_probe', {fingerprint}, '{{}}'::jsonb);"
    )


def _simec_leitura_ins(status: str) -> str:
    return (
        _simec_readout_ins()
        + f"\n    INSERT INTO {_S}.simec_leituras (readout_id, org_id, account_id, status)\n"
        f"    SELECT id, org_id, account_id, {status} FROM {_S}.simec_readouts\n"
        "    WHERE org_id = v_org AND source = 'noc_probe';"
    )


#: Migration 284 -- SIMEC (marketing-intelligence P1). Unapplied guards read `no_fixture`, `refused` once applied.
_SW_SIMEC_PROBES: tuple[GuardProbe, ...] = (
    _simec_probe(
        "configs.platform_valida", "simec_configs_platform_valida",
        "Each platform has its own defaults and denominators (never compared across); an unknown platform has no defaults to layer on.",
        _simec_cfg_ins(platform="'noc_probe_bogus'"), _CHECK, "a SIMEC config layer for an unknown platform",
    ),
    _simec_probe(
        "configs.overrides_objeto", "simec_configs_overrides_objeto",
        "Overrides are a partial config OBJECT deep-merged onto the defaults; an array or scalar cannot be merged.",
        _simec_cfg_ins(overrides="'[]'::jsonb"), _CHECK, "a SIMEC config layer whose overrides is not an object",
    ),
    _simec_probe(
        "configs.version_positiva", "simec_configs_version_positiva",
        "The layer version is stamped on every readout's config label (org.vN); 0 or negative breaks traceability.",
        _simec_cfg_ins(version="0"), _CHECK, "a SIMEC config layer with version 0",
    ),
    _simec_probe(
        "configs.uma_camada_org", "uq_simec_configs_org",
        "Exactly one org layer per platform, else which overrides apply is ambiguous.",
        _simec_cfg_ins() + "\n" + _simec_cfg_ins(), _UNIQ, "two org-level SIMEC config layers for one platform",
    ),
    _simec_probe(
        "configs.uma_camada_conta", "uq_simec_configs_conta",
        "Exactly one profile layer per (platform, account), else which overrides apply is ambiguous.",
        _SIMEC_ACC_INS + "\n" + _simec_cfg_ins(account=_SIMEC_ACC) + "\n" + _simec_cfg_ins(account=_SIMEC_ACC),
        _UNIQ, "two profile-level SIMEC config layers for one account",
    ),
    _simec_probe(
        "historico.versao_unica", "simec_config_historico_versao_uq",
        "The history explains a readout's org.vN/perfil.vN label; two rows for one version make it ambiguous.",
        _simec_cfg_ins()
        + f"\n    INSERT INTO {_S}.simec_config_historico (config_id, org_id, platform, version, overrides)\n"
        f"    SELECT id, org_id, platform, 1, '{{}}'::jsonb FROM {_S}.simec_configs WHERE org_id = v_org AND account_id IS NULL;"
        + f"\n    INSERT INTO {_S}.simec_config_historico (config_id, org_id, platform, version, overrides)\n"
        f"    SELECT id, org_id, platform, 1, '{{}}'::jsonb FROM {_S}.simec_configs WHERE org_id = v_org AND account_id IS NULL;",
        _UNIQ, "two SIMEC config history rows for the same layer version",
    ),
    _simec_probe(
        "readouts.platform_valida", "simec_readouts_platform_valida",
        "A readout belongs to exactly one platform (Instagram and TikTok are never mixed).",
        _simec_readout_ins(platform="'noc_probe_bogus'"), _CHECK, "a SIMEC readout for an unknown platform",
    ),
    _simec_probe(
        "readouts.periodo_valido", "simec_readouts_periodo_valido",
        "An inverted period would place every reading in neither the period nor the baseline history.",
        _simec_readout_ins(start="DATE '2026-10-07'", end="DATE '2026-10-01'"), _CHECK,
        "a SIMEC readout whose period ends before it starts",
    ),
    _simec_probe(
        "readouts.fingerprint_sha256", "simec_readouts_fingerprint_sha256",
        "The fingerprint is the unforgeable identity of the config that produced the numbers (reliability rule 1).",
        _simec_readout_ins(fingerprint="'noc_probe'"), _CHECK, "a SIMEC readout with a non-sha256 config fingerprint",
    ),
    _simec_probe(
        "leituras.status_valido", "simec_leituras_status_valido",
        "The status is the seed calculator's validation verdict; the panel only counts 'ok' — free text escapes it.",
        _simec_leitura_ins("'noc_probe_bogus'"), _CHECK, "a SIMEC reading with an unknown status",
    ),
)


_M_MAYA = "286_atendimento_blocos_supervisao.sql"
_T_MAYA = (
    f"{_S}.atendimento_blocos", f"{_S}.atendimento_handoffs", f"{_S}.agente_scorecards", f"{_S}.supervisao_config",
)
#: Every maya-blocks probe writes under a throwaway org id (no table here has an org FK), so a real
#: org's own block config can never make a probe ambiguous -- and the rollback removes it anyway.
_MAYA_ORG = "    v_org := gen_random_uuid();\n"


def _maya_probe(probe_id: str, guard: str, rationale: str, ops_sql: str, cond: str, what: str) -> GuardProbe:
    return _sw_junction_probe(
        probe_id=f"maya.{probe_id}", guard_name=guard, migration=_M_MAYA, rationale=rationale,
        fixtures=(), ops_sql=_MAYA_ORG + ops_sql, sqlstate_condition=cond, what=what, tabelas=_T_MAYA,
    )


def _maya_bloco_ins(bloco: str = "'atendimento'", pipeline: str = "'funil'", etapas: str = "ARRAY['qualificacao']::text[]",
                    agent_key: str = "NULL") -> str:
    return (
        f"    INSERT INTO {_S}.atendimento_blocos (org_id, bloco, agent_key, pipeline, etapas)\n"
        f"    VALUES (v_org, {bloco}, {agent_key}, {pipeline}, {etapas});"
    )


def _maya_handoff_ins(de: str = "'sdr'", para: str = "'atendimento'", gatilho: str = "'novo_lead'",
                      status: str = "'emitido'", assumido: str = "NULL", origem: str = "gen_random_uuid()") -> str:
    return (
        f"    INSERT INTO {_S}.atendimento_handoffs (org_id, de_bloco, para_bloco, gatilho, origem_evento, status, assumido_at)\n"
        f"    VALUES (v_org, {de}, {para}, {gatilho}, {origem}, {status}, {assumido});"
    )


def _maya_scorecard_ins(bloco: str = "'sdr'", agent_key: str = "'lead-imob'", metricas: str = "'{}'::jsonb",
                        rubrica: str = "'sdr.v1'") -> str:
    return (
        f"    INSERT INTO {_S}.agente_scorecards (org_id, bloco, agent_key, dia, metricas, rubrica_versao)\n"
        f"    VALUES (v_org, {bloco}, {agent_key}, DATE '2026-10-19', {metricas}, {rubrica});"
    )


#: Migration 286 -- maya-blocks S1 (atendimento blocks, handoffs, Maya scorecards). Unapplied guards
#: read `no_fixture`, `refused` once applied. Contract: products/social-wiring/projects/maya-blocks/CONTRACT.md.
_SW_MAYA_BLOCOS_PROBES: tuple[GuardProbe, ...] = (
    _maya_probe(
        "blocos.bloco_valido", "atendimento_blocos_bloco_valido",
        "The block list is closed (sdr, atendimento, negociacao, juridico, financeiro, contador); a free-text block "
        "would own stages no supervisor rubric or handoff rule knows about.",
        _maya_bloco_ins(bloco="'noc_probe_bogus'"), _CHECK, "a block outside the closed list",
    ),
    _maya_probe(
        "blocos.pipeline_do_bloco", "atendimento_blocos_pipeline_do_bloco",
        "sdr owns the pre-card phase and therefore no stage; giving it stages would make the derived current block "
        "of a card ambiguous between sdr and the card-stage owner.",
        _maya_bloco_ins(bloco="'sdr'"), _CHECK, "an sdr block that owns pipeline stages",
    ),
    _maya_probe(
        "blocos.agent_key_formato", "atendimento_blocos_agent_key_formato",
        "agent_key names a studio agent key (e.g. lead-imob); a malformed key can never resolve to an agent.",
        _maya_bloco_ins(agent_key="'Noc Probe!'"), _CHECK, "a block whose agent_key is not a studio key",
    ),
    _maya_probe(
        "blocos.um_por_bloco", "atendimento_blocos_um_por_bloco",
        "One config row per (org, block), else which agent runs the block is ambiguous.",
        _maya_bloco_ins() + "\n" + _maya_bloco_ins(etapas="ARRAY['visitas']::text[]"),
        _UNIQ, "two config rows for one block in one org",
    ),
    _maya_probe(
        "blocos.etapas_validas", "atendimento_blocos_etapas_validas",
        "Stage slugs are matched against pipeline_stages.slug (^[a-z0-9_]+$); a malformed slug never matches a card.",
        _maya_bloco_ins(etapas="ARRAY['Noc Probe']::text[]"), _CHECK, "a block owning a malformed stage slug",
    ),
    _maya_probe(
        "blocos.etapas_disjuntas", "atendimento_blocos_etapas_disjuntas",
        "The current block is DERIVED from the card's stage: one stage owned by two blocks makes it ambiguous "
        "and every handoff on that boundary undefined.",
        _maya_bloco_ins() + "\n" + _maya_bloco_ins(bloco="'negociacao'"),
        _CHECK, "one stage owned by two blocks of the same pipeline",
    ),
    _maya_probe(
        "handoffs.blocos_validos", "atendimento_handoffs_blocos_validos",
        "A handoff names two blocks of the closed list; anything else cannot be scored by Maya.",
        _maya_handoff_ins(para="'noc_probe_bogus'"), _CHECK, "a handoff to a block outside the closed list",
    ),
    _maya_probe(
        "handoffs.blocos_distintos", "atendimento_handoffs_blocos_distintos",
        "A handoff is a block BOUNDARY crossing; a block handing to itself is a stage move, not a handoff.",
        _maya_handoff_ins(de="'atendimento'"), _CHECK, "a handoff from a block to itself",
    ),
    _maya_probe(
        "handoffs.gatilho_valido", "atendimento_handoffs_gatilho_valido",
        "gatilho says which table origem_evento points into (julia_eventos | pipeline_movimentos); a free-text "
        "trigger makes the reference unresolvable.",
        _maya_handoff_ins(gatilho="'noc_probe_bogus'"), _CHECK, "a handoff with an unknown trigger",
    ),
    _maya_probe(
        "handoffs.status_valido", "atendimento_handoffs_status_valido",
        "The status machine is emitido -> assumido | expirado; a free-text status escapes the not-assumido metric.",
        _maya_handoff_ins(status="'noc_probe_bogus'"), _CHECK, "a handoff with an unknown status",
    ),
    _maya_probe(
        "handoffs.status_coerente", "atendimento_handoffs_status_coerente",
        "assumido without assumido_at would count as taken-over with no time-to-assume; the timestamps are the "
        "evidence behind the status.",
        _maya_handoff_ins(status="'assumido'"), _CHECK, "an assumido handoff without assumido_at",
    ),
    _maya_probe(
        "handoffs.uma_por_origem", "atendimento_handoffs_uma_por_origem",
        "Sinks and hooks replay: one event emits at most one handoff, else Maya double-counts the transfer.",
        "    v_atendimento := gen_random_uuid();\n"
        + _maya_handoff_ins(origem="v_atendimento") + "\n" + _maya_handoff_ins(origem="v_atendimento"),
        _UNIQ, "two handoffs from one originating event",
    ),
    _maya_probe(
        "scorecards.bloco_valido", "agente_scorecards_bloco_valido",
        "A scorecard belongs to a block of the closed list.",
        _maya_scorecard_ins(bloco="'noc_probe_bogus'"), _CHECK, "a scorecard for a block outside the closed list",
    ),
    _maya_probe(
        "scorecards.metricas_objeto", "agente_scorecards_metricas_objeto",
        "metricas is a name -> value object read by the contract's metric names; an array or scalar has no names.",
        _maya_scorecard_ins(metricas="'[]'::jsonb"), _CHECK, "a scorecard whose metricas is not an object",
    ),
    _maya_probe(
        "scorecards.rubrica_formato", "agente_scorecards_rubrica_formato",
        "rubrica_versao (<bloco>.vN) names the formulas that produced the numbers; free text breaks comparability.",
        _maya_scorecard_ins(rubrica="'noc probe'"), _CHECK, "a scorecard with a malformed rubric version",
    ),
    _maya_probe(
        "scorecards.um_por_dia", "agente_scorecards_um_por_dia",
        "One scorecard per (org, block, agent, day) -- including human blocks (agent_key NULL, NULLS NOT DISTINCT); "
        "two rows for one day make the report ambiguous.",
        _maya_scorecard_ins(agent_key="NULL") + "\n" + _maya_scorecard_ins(agent_key="NULL"),
        _UNIQ, "two scorecards for one human block on one day",
    ),
    _maya_probe(
        "supervisao.horas_validas", "supervisao_config_horas_validas",
        "The not-assumido threshold is 1..168 hours; 0 would expire every handoff at birth.",
        f"    INSERT INTO {_S}.supervisao_config (org_id, horas_para_assumir) VALUES (v_org, 0);",
        _CHECK, "a supervision config with a 0-hour threshold",
    ),
    _maya_probe(
        "interacoes.primeira_resposta_coerente", "julia_interacoes_primeira_resposta_coerente",
        "First-response time = primeira_resposta_at - iniciada_at; a reply before the episode began is a negative "
        "time that would drag p50/p90 below zero.",
        f"    INSERT INTO {_S}.julia_contatos (id, org_id, connection_id, chat_id)\n"
        "    VALUES (v_org, v_org, gen_random_uuid(), 'noc_probe_maya');\n"
        f"    INSERT INTO {_S}.julia_interacoes (org_id, contato_id, iniciada_at, primeira_resposta_at)\n"
        "    VALUES (v_org, v_org, now(), now() - interval '1 minute');",
        _CHECK, "an episode whose first reply precedes its start",
    ),
)


_M_JULIA_V2_SUP = "288_julia_v2_supervisao.sql"


def _sw_julia_v2_probe(probe_id: str, guard: str, rationale: str, ops_sql: str, cond: str, what: str) -> GuardProbe:
    return _sw_junction_probe(
        probe_id=f"julia_v2.{probe_id}", guard_name=guard, migration=_M_JULIA_V2_SUP, rationale=rationale,
        fixtures=(), ops_sql=_MAYA_ORG + ops_sql, sqlstate_condition=cond, what=what, tabelas=_T_MAYA,
    )


def _julia_v2_interacao(coluna: str) -> str:
    return (
        f"    INSERT INTO {_S}.julia_contatos (id, org_id, connection_id, chat_id)\n"
        "    VALUES (v_org, v_org, gen_random_uuid(), 'noc_probe_julia_v2');\n"
        f"    INSERT INTO {_S}.julia_interacoes (org_id, contato_id, iniciada_at, {coluna})\n"
        "    VALUES (v_org, v_org, now(), now() - interval '1 minute');"
    )


#: Migration 288 -- julia-v2 SW-G (first-response agent/human split, the accept's handoff trigger). Unapplied guards
#: read `no_fixture`, `refused` once applied. Contract: products/agents/projects/julia-v2/CONTRACT.md section 7.
_SW_JULIA_V2_SUPERVISAO_PROBES: tuple[GuardProbe, ...] = (
    _sw_julia_v2_probe(
        "interacoes.primeira_resposta_agente_coerente", "julia_interacoes_primeira_resposta_agente_coerente",
        "Julia's first-response time = primeira_resposta_agente_at - iniciada_at; a reply before the episode began is "
        "a negative time that would drag the sdr.v2 p50/p90 below zero.",
        _julia_v2_interacao("primeira_resposta_agente_at"), _CHECK, "an episode whose agent reply precedes its start",
    ),
    _sw_julia_v2_probe(
        "interacoes.primeira_resposta_humana_coerente", "julia_interacoes_primeira_resposta_humana_coerente",
        "The human first-response time (tpr_humano_*) is reported beside Julia's; a negative one is as wrong.",
        _julia_v2_interacao("primeira_resposta_humana_at"), _CHECK, "an episode whose human reply precedes its start",
    ),
    _sw_julia_v2_probe(
        "handoffs.gatilho_valido", "atendimento_handoffs_gatilho_valido",
        "288 REPLACED this CHECK (adding aceite_proposta): the replacement must still refuse a free-text trigger, or a "
        "typo'd hook writes handoffs no rubric counts.",
        _maya_handoff_ins(gatilho="'noc_probe_bogus'"), _CHECK, "a handoff with an unknown trigger",
    ),
)


# ---------------------------------------------------------------------------
# Registry — agents browser-read lockdown (agents migration 036, security
# finding C2, 2026-10-19). The agents schema is exposed to PostgREST and every
# logged-in member of ANY org holds a session, so an agents table granting
# anything to anon/authenticated (or carrying a policy naming them) is readable
# from the browser. Every agents table except the allowlist (`status_pagina`,
# read by the frontend's `usePageStatus`) is service-role only. State
# assertions over the catalog -- no fixture, no write; `has_table_privilege`
# ignores RLS on purpose (a policy is not a grant, a grant is the exposure).
# ---------------------------------------------------------------------------

_AGENTS_BROWSER_LOCKDOWN_MIGRATIONS = ("036_revoke_authenticated_content.sql",)
_AGENTS_BROWSER_READABLE = "ARRAY['status_pagina']"
_AGENTS_BROWSER_TABLES_SQL = (
    "FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
    "WHERE n.nspname = 'agents' AND c.relkind IN ('r', 'p') "
    f"AND NOT (c.relname = ANY ({_AGENTS_BROWSER_READABLE}))"
)

_AGENTS_BROWSER_LOCKDOWN_PROBES: tuple[GuardProbe, ...] = (
    GuardProbe(
        id="agents.content_tables.no_browser_privileges",
        product="agents",
        schema=_AGENTS_SCHEMA,
        guard_name="agents_content_tables_no_browser_privileges",
        kind="state_assertion",
        migrations=_AGENTS_BROWSER_LOCKDOWN_MIGRATIONS,
        rationale=(
            "Julia's prompt, transcripts, leads and finance live in agents.* and the schema is exposed to "
            "PostgREST: a table-level OR column-level privilege for anon/authenticated lets any logged-in "
            "member of ANY org read it with the publishable key. Only the allowlist (status_pagina) may."
        ),
        sql=_state_assertion_probe(
            select_count_sql=(
                "SELECT count(*) INTO v_count " + _AGENTS_BROWSER_TABLES_SQL + " AND ("
                "has_table_privilege('authenticated', c.oid, 'SELECT, INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER') "
                "OR has_any_column_privilege('authenticated', c.oid, 'SELECT, INSERT, UPDATE, REFERENCES') "
                "OR has_table_privilege('anon', c.oid, 'SELECT, INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER') "
                "OR has_any_column_privilege('anon', c.oid, 'SELECT, INSERT, UPDATE, REFERENCES'));"
            ),
            clean_message="no agents table outside the allowlist grants anything to anon/authenticated",
            violation_message_prefix="agents table(s) readable/writable by anon/authenticated outside the allowlist:",
        ),
    ),
    GuardProbe(
        id="agents.content_tables.no_browser_policies",
        product="agents",
        schema=_AGENTS_SCHEMA,
        guard_name="agents_content_tables_no_browser_policies",
        kind="state_assertion",
        migrations=_AGENTS_BROWSER_LOCKDOWN_MIGRATIONS,
        rationale=(
            "A `*_select_own_org` policy TO authenticated is the second half of the exposure (the grant is the "
            "first): drop both so a stray re-grant cannot silently reopen the table."
        ),
        sql=_state_assertion_probe(
            select_count_sql=(
                "SELECT count(*) INTO v_count FROM pg_policies p WHERE p.schemaname = 'agents' "
                f"AND NOT (p.tablename = ANY ({_AGENTS_BROWSER_READABLE})) "
                "AND p.roles && ARRAY['public', 'anon', 'authenticated']::name[];"
            ),
            clean_message="no agents policy outside the allowlist names anon/authenticated/public",
            violation_message_prefix="agents policy(ies) naming anon/authenticated/public outside the allowlist:",
        ),
    ),
    GuardProbe(
        id="agents.status_pagina.browser_read_only",
        product="agents",
        schema=_AGENTS_SCHEMA,
        guard_name="agents_status_pagina_browser_read_only",
        kind="state_assertion",
        migrations=_AGENTS_BROWSER_LOCKDOWN_MIGRATIONS,
        rationale=(
            "status_pagina is the one browser-readable agents table (page-visibility flags). 001's GRANT ALL "
            "left write privileges that only the missing write policy held back: they are revoked so the "
            "table is read-only for the browser by grant, not by the absence of a policy."
        ),
        sql=_state_assertion_probe(
            select_count_sql=(
                "SELECT count(*) INTO v_count FROM (VALUES ('authenticated'), ('anon')) r(role) "
                "WHERE has_table_privilege(r.role, 'agents.status_pagina', 'INSERT, UPDATE, DELETE, TRUNCATE');"
            ),
            clean_message="anon/authenticated cannot write agents.status_pagina",
            violation_message_prefix="browser role(s) can write agents.status_pagina:",
        ),
    ),
)

# ---------------------------------------------------------------------------
# Registry -- core secrets tables (core 086) + igig schema (igig 044) browser
# lockdown, security findings #1/#2/#3/#5 (2026-10-19). Same shape as the agents
# probes above: catalog state assertions, no fixture, no write;
# `has_table_privilege` ignores RLS on purpose (a policy is not a grant, a grant
# is the exposure). core: org_settings / webhook_endpoints / webhook_deliveries /
# api_keys (vendor credentials, webhook secrets, key hashes). igig: every
# relation except the allowlisted `status_pagina`.
# ---------------------------------------------------------------------------

_CORE_BROWSER_LOCKDOWN_MIGRATIONS = ("086_revoke_browser_secrets_tables.sql",)
_IGIG_BROWSER_LOCKDOWN_MIGRATIONS = ("044_revoke_authenticated_content.sql",)
_CORE_SECRET_TABLES = "ARRAY['org_settings', 'webhook_endpoints', 'webhook_deliveries', 'api_keys']"


def _browser_lockdown_probes(
    *, product: str, schema: str, migrations: tuple[str, ...], scope_sql: str, policy_scope_sql: str, label: str,
    what: str,
) -> tuple[GuardProbe, GuardProbe]:
    """Grant probe + policy probe for one browser-closed schema slice (scope_sql filters pg_class `c`/`n`;
    policy_scope_sql filters pg_policies `p`)."""
    grants = GuardProbe(
        id=f"{product}.{label}.no_browser_privileges",
        product=product,
        schema=schema,
        guard_name=f"{product}_{label}_no_browser_privileges",
        kind="state_assertion",
        migrations=migrations,
        rationale=(
            f"{what} The schema is exposed to PostgREST and every logged-in user holds a session: a table- or "
            "column-level privilege for anon/authenticated is readable/writable from the browser with the "
            "publishable key."
        ),
        sql=_state_assertion_probe(
            select_count_sql=(
                "SELECT count(*) INTO v_count FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
                f"WHERE {scope_sql} AND ("
                "has_table_privilege('authenticated', c.oid, 'SELECT, INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER') "
                "OR has_any_column_privilege('authenticated', c.oid, 'SELECT, INSERT, UPDATE, REFERENCES') "
                "OR has_table_privilege('anon', c.oid, 'SELECT, INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER') "
                "OR has_any_column_privilege('anon', c.oid, 'SELECT, INSERT, UPDATE, REFERENCES'));"
            ),
            clean_message=f"{product} {label}: nothing grants anything to anon/authenticated",
            violation_message_prefix=f"{product} {label} relation(s) readable/writable by anon/authenticated:",
        ),
    )
    policies = GuardProbe(
        id=f"{product}.{label}.no_browser_policies",
        product=product,
        schema=schema,
        guard_name=f"{product}_{label}_no_browser_policies",
        kind="state_assertion",
        migrations=migrations,
        rationale=(
            "An org-isolation policy TO authenticated is the second half of the exposure (the grant is the "
            "first): drop both so a stray re-grant cannot silently reopen the table."
        ),
        sql=_state_assertion_probe(
            select_count_sql=(
                f"SELECT count(*) INTO v_count FROM pg_policies p WHERE {policy_scope_sql} "
                "AND p.roles && ARRAY['public', 'anon', 'authenticated']::name[];"
            ),
            clean_message=f"no {product} {label} policy names anon/authenticated/public",
            violation_message_prefix=f"{product} {label} policy(ies) naming anon/authenticated/public:",
        ),
    )
    return grants, policies


_CORE_BROWSER_LOCKDOWN_PROBES: tuple[GuardProbe, ...] = _browser_lockdown_probes(
    product="core", schema="public", migrations=_CORE_BROWSER_LOCKDOWN_MIGRATIONS, label="secret_tables",
    scope_sql=f"n.nspname = 'public' AND c.relkind IN ('r', 'p') AND c.relname = ANY ({_CORE_SECRET_TABLES})",
    policy_scope_sql=f"p.schemaname = 'public' AND p.tablename = ANY ({_CORE_SECRET_TABLES})",
    what="org_settings (vendor credentials, tier 1 of resolve_credential), webhook_endpoints/deliveries (url + "
         "signing secret) and api_keys (key hashes) are service-role only.",
)

_IGIG_BROWSER_LOCKDOWN_PROBES: tuple[GuardProbe, ...] = _browser_lockdown_probes(
    product="igig", schema="igig", migrations=_IGIG_BROWSER_LOCKDOWN_MIGRATIONS, label="content_tables",
    scope_sql="n.nspname = 'igig' AND c.relkind IN ('r', 'p', 'v', 'm', 'f') AND c.relname <> 'status_pagina'",
    policy_scope_sql="p.schemaname = 'igig' AND p.tablename <> 'status_pagina'",
    what="igig clients, leads, contracts, invoices, quotes and the credential vault (acesso.senha_cifrada, "
         "integracao.token_cifrado) are service-role only; only status_pagina is browser-readable.",
)


#: Migration 289 -- julia_* / lais_* are backend-only (security audit 2026-10-19 H1/H2). Unapplied: `violation`
#: (state) / `permitted` (write) -- exactly what the predeploy db_guards leg must block on until 289 is applied.
_M_JULIA_LOCKDOWN = "289_julia_db_lockdown.sql"
_JULIA_REL_PRED = r"c.relkind IN ('r', 'p', 'v', 'm') AND (c.relname LIKE 'julia\_%' OR c.relname LIKE 'lais\_%')"

_SW_JULIA_LOCKDOWN_PROBES: tuple[GuardProbe, ...] = (
    GuardProbe(
        id="julia_lockdown.no_caller_grants",
        product="social-wiring",
        schema=_SW_SCHEMA,
        guard_name="julia_db_lockdown",
        kind="state_assertion",
        migrations=(_M_JULIA_LOCKDOWN,),
        rationale=(
            "Lead PII lives in julia_*; the API enforces the per-lead A7 rule, so any anon/authenticated/PUBLIC grant "
            "on a julia_* table or lais_* compat view lets every org member read it over PostgREST, bypassing A7."
        ),
        sql=_state_assertion_probe(
            select_count_sql=(
                "SELECT count(*) INTO v_count FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace, "
                "LATERAL aclexplode(COALESCE(c.relacl, acldefault('r', c.relowner))) a "
                f"WHERE n.nspname = 'social_wiring' AND {_JULIA_REL_PRED} "
                "AND (a.grantee = 0 OR a.grantee IN (SELECT oid FROM pg_roles WHERE rolname IN ('anon', 'authenticated')));"
            ),
            clean_message="no julia_/lais_ relation grants to PUBLIC/anon/authenticated",
            violation_message_prefix="julia_/lais_ grant(s) to a caller role --",
        ),
    ),
    GuardProbe(
        id="julia_lockdown.no_caller_policies",
        product="social-wiring",
        schema=_SW_SCHEMA,
        guard_name="julia_db_lockdown",
        kind="state_assertion",
        migrations=(_M_JULIA_LOCKDOWN,),
        rationale="A caller-facing RLS policy on a julia_* table is a read path that skips A7 the day a grant returns.",
        sql=_state_assertion_probe(
            select_count_sql=(
                "SELECT count(*) INTO v_count FROM pg_policies p WHERE p.schemaname = 'social_wiring' "
                r"AND (p.tablename LIKE 'julia\_%' OR p.tablename LIKE 'lais\_%') "
                "AND p.roles && ARRAY['public', 'anon', 'authenticated']::name[];"
            ),
            clean_message="no caller-facing julia_ policy",
            violation_message_prefix="caller-facing julia_ RLS policy(ies) --",
        ),
    ),
    GuardProbe(
        id="julia_lockdown.no_definer_view_readable",
        product="social-wiring",
        schema=_SW_SCHEMA,
        guard_name="julia_db_lockdown",
        kind="state_assertion",
        migrations=(_M_JULIA_LOCKDOWN,),
        rationale=(
            "vw_portal_roi (081) was a definer-rights view with no org filter, SELECT-able by authenticated: any user of "
            "any org read every org's investment/leads/sales. No social_wiring view may be readable by a browser role "
            "unless it is security_invoker (the caller's RLS applies); vw_portal_roi is closed to them outright."
        ),
        sql=_state_assertion_probe(
            select_count_sql=(
                "SELECT count(*) INTO v_count FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace, "
                "LATERAL aclexplode(COALESCE(c.relacl, acldefault('r', c.relowner))) a "
                "WHERE n.nspname = 'social_wiring' AND c.relkind = 'v' "
                "AND (a.grantee = 0 OR a.grantee IN (SELECT oid FROM pg_roles WHERE rolname IN ('anon', 'authenticated'))) "
                "AND (c.relname = 'vw_portal_roi' "
                "OR NOT COALESCE('security_invoker=true' = ANY (c.reloptions), false));"
            ),
            clean_message="no definer-rights social_wiring view readable by a browser role; vw_portal_roi closed",
            violation_message_prefix="definer-rights view(s) readable by a browser role --",
        ),
    ),
    GuardProbe(
        id="julia_lockdown.authenticated_select_refused",
        product="social-wiring",
        schema=_SW_SCHEMA,
        guard_name="julia_db_lockdown",
        kind="write_refusal",
        migrations=(_M_JULIA_LOCKDOWN,),
        rationale="Behavioural proof: an authenticated caller selecting julia_contatos is refused by privilege (42501).",
        sql=_do_block("""
BEGIN
  IF to_regclass('social_wiring.julia_contatos') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: social_wiring.julia_contatos does not exist';
  END IF;
  BEGIN
    SET LOCAL ROLE authenticated;
    PERFORM 1 FROM social_wiring.julia_contatos LIMIT 1;
    RAISE EXCEPTION 'NOC_PROBE:permitted: authenticated SELECT on julia_contatos succeeded -- the lockdown did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLSTATE = '42501' AND SQLERRM LIKE 'permission denied%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: refused by something other than the missing grant: %', SQLERRM;
    END IF;
  END;
END;
"""),
    ),
)



# ── core 089 — org brand identities (CONTRACT projects/org-brand-identity §1) ──
_BRAND_TABLE = "public.org_brand_identities"
_BRAND_TOKENS = "'{\"schema\": \"noctus.brand-tokens/v1\"}'::jsonb"


def _brand_double_insert_probe(*, id: str, guard_name: str, rationale: str, first_sql: str,
                               second_sql: str) -> GuardProbe:
    """Two inserts where the SECOND must trip ``guard_name`` (if the FIRST already
    trips it — an existing row occupies the slot — the guard refused too)."""
    fixture = _PROBE_ORG_SETUP  # an OWN org: ux_org_brand_identities_active_org is one-active-per-org
    return GuardProbe(
        id=id, product="core", schema="public", guard_name=guard_name, kind="write_refusal",
        migrations=("089_org_brand_identities.sql",), rationale=rationale,
        sql=_do_block(f"""
DECLARE
  v_org uuid;
BEGIN
{fixture}  BEGIN
    {first_sql}
    {second_sql}
    RAISE EXCEPTION 'NOC_PROBE:permitted: second insert succeeded — {guard_name} did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{guard_name}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
    )


_CORE_BRAND_PROBES: tuple[GuardProbe, ...] = (
    GuardProbe(
        id="org_brand_identities.tokens.schema_check",
        product="core", schema="public", guard_name="org_brand_identities_tokens_schema",
        kind="write_refusal", migrations=("089_org_brand_identities.sql", "094_brand_tokens_schema_not_null.sql"),
        rationale=(
            "Every stored identity carries a noctus.brand-tokens/v1 document; a row "
            "with another (or no) schema would reach BrandProvider unvalidated."
        ),
        sql=_insert_check_probe(
            schema="public", table="org_brand_identities",
            columns_sql="org_id, version, status, tokens",
            values_sql="id, 900001, 'draft', '{}'::jsonb",
            fixture_from="public.organizations",
            fixture_description="no row in public.organizations to borrow an org from",
            guard_fragment="org_brand_identities_tokens_schema",
        ),
    ),
    _brand_double_insert_probe(
        id="org_brand_identities.active_org.unique",
        guard_name="ux_org_brand_identities_active_org",
        rationale="One ACTIVE identity per org — two would make /api/brand/current ambiguous.",
        first_sql=f"INSERT INTO {_BRAND_TABLE} (org_id, version, status, tokens) VALUES (v_org, 900001, 'active', {_BRAND_TOKENS});",
        second_sql=f"INSERT INTO {_BRAND_TABLE} (org_id, version, status, tokens) VALUES (v_org, 900002, 'active', {_BRAND_TOKENS});",
    ),
    _brand_double_insert_probe(
        id="org_brand_identities.active_platform.unique",
        guard_name="ux_org_brand_identities_active_platform",
        rationale="One ACTIVE platform (NOC standard) row — the fallback every org without an identity wears.",
        first_sql=f"INSERT INTO {_BRAND_TABLE} (org_id, version, status, tokens) VALUES (NULL, 900001, 'active', {_BRAND_TOKENS});",
        second_sql=f"INSERT INTO {_BRAND_TABLE} (org_id, version, status, tokens) VALUES (NULL, 900002, 'active', {_BRAND_TOKENS});",
    ),
    _brand_double_insert_probe(
        id="org_brand_identities.org_version.unique",
        guard_name="ux_org_brand_identities_org_version",
        rationale="Versions are unique per org (rollback addresses a version); a duplicate would make history ambiguous.",
        first_sql=f"INSERT INTO {_BRAND_TABLE} (org_id, version, status, tokens) VALUES (v_org, 900001, 'draft', {_BRAND_TOKENS});",
        second_sql=f"INSERT INTO {_BRAND_TABLE} (org_id, version, status, tokens) VALUES (v_org, 900001, 'draft', {_BRAND_TOKENS});",
    ),
)


_AGENT_PRODUCT_GRANT_ONE_LIVE_PROBE = GuardProbe(
    id="agents.grants.one_live_unique",
    product="agents",
    schema=_AGENTS_SCHEMA,
    guard_name="idx_agent_product_grants_one_live",
    kind="write_refusal",
    migrations=("060_agent_product_grants.sql",),
    rationale=(
        "Julia-line D1: ONE live (pendente/ativo) platform grant per (org, agent, product). The service pre-checks and answers "
        "409 grant_exists; this partial unique index is the backstop under a race (two concurrent creates would otherwise both "
        "mint and deliver a credential pair for the same wiring)."
    ),
    sql=_do_block(f"""
BEGIN
  IF to_regclass('{_AGENTS_SCHEMA}.agent_product_grants') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: {_AGENTS_SCHEMA}.agent_product_grants does not exist (migration 060 not applied)';
  END IF;
  BEGIN
    INSERT INTO {_AGENTS_SCHEMA}.agent_product_grants (org_id, agent_id, agent_key, product, status)
    VALUES ('00000000-0000-0000-0000-00000000a001', '00000000-0000-0000-0000-00000000a002', 'noc-probe', 'noc-probe', 'ativo');
    INSERT INTO {_AGENTS_SCHEMA}.agent_product_grants (org_id, agent_id, agent_key, product, status)
    VALUES ('00000000-0000-0000-0000-00000000a001', '00000000-0000-0000-0000-00000000a002', 'noc-probe', 'noc-probe', 'pendente');
    RAISE EXCEPTION 'NOC_PROBE:permitted: a second live grant for the same (org, agent, product) succeeded — the unique guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%idx_agent_product_grants_one_live%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
)


_AGENT_PRODUCT_GRANT_EVENTOS_APPEND_ONLY_PROBE = GuardProbe(
    id="agents.grants.eventos_append_only",
    product="agents",
    schema=_AGENTS_SCHEMA,
    guard_name="guard_agent_product_grant_eventos_append_only",
    kind="write_refusal",
    migrations=("083_agent_product_grant_eventos.sql",),
    rationale=(
        "EOA: the grant event log is the measurable record of every grant lifecycle change (created / activated / "
        "failed / revoked / tokens rotated, who and when); an UPDATE would rewrite it. Self-provisioning: the probe "
        "inserts a throwaway grant (the capture trigger writes `grant_criado`, so this also proves the capture fires) "
        "and tries to rewrite that event, all inside the rolled-back transaction."
    ),
    sql=_do_block(f"""
DECLARE
  v_grant uuid;
  v_ev uuid;
BEGIN
  IF to_regclass('{_AGENTS_SCHEMA}.agent_product_grant_eventos') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: {_AGENTS_SCHEMA}.agent_product_grant_eventos does not exist (migration 083 not applied)';
  END IF;
  INSERT INTO {_AGENTS_SCHEMA}.agent_product_grants (org_id, agent_id, agent_key, product, status)
  VALUES (gen_random_uuid(), gen_random_uuid(), 'noc-probe', 'noc-probe', 'pendente')
  RETURNING id INTO v_grant;
  SELECT id INTO v_ev FROM {_AGENTS_SCHEMA}.agent_product_grant_eventos
   WHERE grant_id = v_grant AND event_type = 'grant_criado' LIMIT 1;
  IF v_ev IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: inserting a grant wrote no grant_criado event (the capture trigger did not fire)';
  END IF;
  BEGIN
    UPDATE {_AGENTS_SCHEMA}.agent_product_grant_eventos SET para = 'ativo' WHERE id = v_ev;
    RAISE EXCEPTION 'NOC_PROBE:permitted: UPDATE on the append-only grant event log succeeded - the guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%append-only%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
)


_AGENTS_ONBOARDING_EVENTOS_APPEND_ONLY_PROBE = GuardProbe(
    id="agents.onboarding_eventos.append_only",
    product="agents",
    schema=_AGENTS_SCHEMA,
    guard_name="guard_onboarding_eventos_append_only",
    kind="write_refusal",
    migrations=("089_onboarding_sessoes.sql",),
    rationale=(
        "EOA: the onboarding interview ledger is the measurable record of every answer, refusal, import, summary and "
        "apply the interviewer made for a company; an UPDATE would rewrite what the client confirmed. Self-provisioning: "
        "the probe inserts a throwaway session and one event, then tries to rewrite that event, all inside the "
        "rolled-back transaction."
    ),
    sql=_do_block(f"""
DECLARE
  v_sessao uuid;
  v_ev uuid;
BEGIN
  IF to_regclass('{_AGENTS_SCHEMA}.onboarding_eventos') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: {_AGENTS_SCHEMA}.onboarding_eventos does not exist (migration 089 not applied)';
  END IF;
  INSERT INTO {_AGENTS_SCHEMA}.onboarding_sessoes (org_id, conversation_id, alvo_org_id, agent_key, product, grant_id, created_by)
  VALUES (gen_random_uuid(), gen_random_uuid(), gen_random_uuid(), 'noc-probe', 'noc-probe', gen_random_uuid(), gen_random_uuid())
  RETURNING id INTO v_sessao;
  INSERT INTO {_AGENTS_SCHEMA}.onboarding_eventos (sessao_id, event_type, item_n, dados)
  VALUES (v_sessao, 'resposta_registrada', 1, '{{}}'::jsonb)
  RETURNING id INTO v_ev;
  BEGIN
    UPDATE {_AGENTS_SCHEMA}.onboarding_eventos SET item_n = 2 WHERE id = v_ev;
    RAISE EXCEPTION 'NOC_PROBE:permitted: UPDATE on the append-only onboarding ledger succeeded - the guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%append-only%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
)

# 089 onboarding ledger: own group (self-provisions its session, no studio agent row), proven on the real chain in
# test_agents_camadas_probes_on_replay.py
_AGENTS_ONBOARDING_PROBES: tuple[GuardProbe, ...] = (_AGENTS_ONBOARDING_EVENTOS_APPEND_ONLY_PROBE,)


_ASSISTANT_EVENTOS_APPEND_ONLY_PROBE = GuardProbe(
    id="assistant.intake_messages_eventos.append_only",
    product="assistant",
    schema="assistant",
    guard_name="guard_intake_messages_eventos_append_only",
    kind="write_refusal",
    migrations=("015_intake.sql",),
    rationale=(
        "The intake event log is the measurable record of every outcome change (EOA): an UPDATE would rewrite history. "
        "Only the retention job's DELETE under the `assistant.retention_purge` flag is sanctioned. Self-provisioning: the "
        "probe creates its own connection + intake row + event through `assistant.append_intake` inside the rolled-back "
        "transaction, borrowing only an existing org id."
    ),
    sql=_do_block(f"""
DECLARE
  v_org_id uuid;
  v_conn uuid;
  v_ev uuid;
BEGIN
{_probe_own_org_sql('v_org_id')}  INSERT INTO assistant.whatsapp_connections (org_id, user_id, label, base_url, encrypted_api_key, webhook_token, paired_at)
  VALUES (v_org_id, gen_random_uuid(), 'noc-probe', 'http://probe.invalid', 'x', 'noc-probe-' || gen_random_uuid()::text, now() - interval '1 day')
  RETURNING id INTO v_conn;
  PERFORM assistant.append_intake(v_org_id, v_conn, 'noc-probe-msg', 'noc-probe-ref', 'chat', 'oi', now());
  SELECT e.id INTO v_ev FROM assistant.intake_messages_eventos e
    JOIN assistant.intake_messages m ON m.id = e.entidade_id WHERE m.connection_id = v_conn LIMIT 1;
  IF v_ev IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: append_intake produced no event row';
  END IF;
  BEGIN
    UPDATE assistant.intake_messages_eventos SET para = 'classified' WHERE id = v_ev;
    RAISE EXCEPTION 'NOC_PROBE:permitted: UPDATE on the append-only event log succeeded - the guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%append_only%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
)



_ASSISTANT_RESPOSTAS_EVENTOS_APPEND_ONLY_PROBE = GuardProbe(
    id="assistant.respostas_eventos.append_only",
    product="assistant",
    schema="assistant",
    guard_name="guard_respostas_eventos_append_only",
    kind="write_refusal",
    migrations=("021_respostas_eventos.sql",),
    rationale=(
        "The live-reply attempt log is the measurable record of every answer (or refusal) the Assistant gave: an UPDATE "
        "would rewrite history. Only the retention job's DELETE under the `assistant.retention_purge` flag is sanctioned. "
        "Self-provisioning: the probe creates its own connection + intake row + event (`assistant.append_intake`, "
        "`assistant.registrar_resposta`) inside the rolled-back transaction, borrowing only an existing org id."
    ),
    sql=_do_block(f"""
DECLARE
  v_org_id uuid;
  v_conn uuid;
  v_ev uuid;
BEGIN
{_probe_own_org_sql('v_org_id')}  INSERT INTO assistant.whatsapp_connections (org_id, user_id, label, base_url, encrypted_api_key, webhook_token, paired_at)
  VALUES (v_org_id, gen_random_uuid(), 'noc-probe', 'http://probe.invalid', 'x', 'noc-probe-' || gen_random_uuid()::text, now() - interval '1 day')
  RETURNING id INTO v_conn;
  PERFORM assistant.append_intake(v_org_id, v_conn, 'noc-probe-msg', 'noc-probe-ref', 'chat', 'oi', now());
  SELECT r.id INTO v_ev FROM assistant.registrar_resposta(v_org_id, v_conn, 'noc-probe-msg', 'enviada', NULL, '{{}}'::jsonb) r;
  IF v_ev IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: registrar_resposta produced no event row';
  END IF;
  BEGIN
    UPDATE assistant.respostas_eventos SET event_type = 'erro_envio' WHERE id = v_ev;
    RAISE EXCEPTION 'NOC_PROBE:permitted: UPDATE on the append-only event log succeeded - the guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%append_only%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
)


_ASSISTANT_GOOGLE_EVENTOS_APPEND_ONLY_PROBE = GuardProbe(
    id="assistant.google_conexao_eventos.append_only",
    product="assistant",
    schema="assistant",
    guard_name="guard_google_conexao_eventos_append_only",
    kind="write_refusal",
    migrations=("019_google_connection.sql",),
    rationale=(
        "The Google connection event log (connect / disconnect / reconnect_needed, who and when) is the measurable record of "
        "a credential lifecycle: an UPDATE or DELETE would rewrite it. Self-provisioning: the probe stores a throwaway grant "
        "row (the trigger writes the `connect` event, so this also proves the trigger fires) and tries to rewrite that "
        "event, all inside the rolled-back transaction; no organization row is borrowed."
    ),
    sql=_do_block("""
DECLARE
  v_org text := 'noc-probe-' || gen_random_uuid()::text;
  v_ev uuid;
BEGIN
  INSERT INTO assistant.oauth_credentials (org_id, provider, encrypted_tokens, metadata)
  VALUES (v_org, 'google_calendar', 'x', '{"account_email": "probe@invalid", "scopes": []}'::jsonb);
  SELECT e.id INTO v_ev FROM assistant.google_conexao_eventos e WHERE e.org_id = v_org LIMIT 1;
  IF v_ev IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: storing a grant produced no connect event (the event trigger did not fire)';
  END IF;
  BEGIN
    UPDATE assistant.google_conexao_eventos SET event_type = 'disconnect' WHERE id = v_ev;
    RAISE EXCEPTION 'NOC_PROBE:permitted: UPDATE on the append-only event log succeeded - the guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%append_only%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
)


_ASSISTANT_AGENT_GRANTS_EVENTOS_TYPE_PROBE = GuardProbe(
    id="assistant.agent_grants_eventos.event_type_vocabulary",
    product="assistant",
    schema="assistant",
    guard_name="agent_grants_eventos_event_type_check",
    kind="write_refusal",
    migrations=("026_agent_grants_per_agent.sql",),
    rationale=(
        "The agent-grant event vocabulary is closed (concedido / rotacionado / revogado / agente_alterado): the owner's "
        "grant-lifecycle metrics group by it, and 026 widened it so an agent change is its own event, never `rotacionado`. "
        "Self-provisioning: one INSERT of a made-up event type inside the rolled-back transaction; no row is borrowed "
        "(the only fixture is the table itself: `no_fixture` when 023 is not applied)."
    ),
    sql=_constraint_refusal_probe(
        setup_sql=_table_fixture_check("assistant.agent_grants_eventos"),
        op_sql="""
    INSERT INTO assistant.agent_grants_eventos (org_id, event_type, agent_key)
    VALUES ('noc-probe-org', 'bogus', 'noc-probe-agent');
""",
        sqlstate_condition="check_violation",
        constraint_names=("agent_grants_eventos_event_type_check",),
        what="an agent-grant event with an unknown event_type",
    ),
)


_ASSISTANT_AGENT_GRANTS_PER_AGENT_UNIQUE_PROBE = GuardProbe(
    id="assistant.agent_grants.per_agent_unique_index",
    product="assistant",
    schema="assistant",
    guard_name="agent_grants_org_provider_agent_key_uq",
    kind="state_assertion",
    migrations=("026_agent_grants_per_agent.sql",),
    rationale=(
        "The per-agent grant store upserts on UNIQUE (org_id, provider, agent_key); without a valid 3-column unique index the "
        "upsert fails (42P10) or a second agent's grant could duplicate the first. While the legacy PRIMARY KEY (org_id, "
        "provider) still stands it refuses a duplicate triple first, so a refusal probe could only ever see the PK: this "
        "asserts the index's presence and shape instead, and becomes a refusal probe when the contract migration drops the PK."
    ),
    sql=_state_assertion_probe(
        select_count_sql=(
            "SELECT count(*) INTO v_count FROM (SELECT 1) x WHERE NOT EXISTS ("
            "SELECT 1 FROM pg_index i JOIN pg_class c ON c.oid = i.indexrelid "
            "WHERE c.relname = 'agent_grants_org_provider_agent_key_uq' AND c.relnamespace = 'assistant'::regnamespace "
            "AND i.indisunique AND i.indisvalid AND i.indnatts = 3);"
        ),
        clean_message="assistant.agent_grants has a valid UNIQUE index on (org_id, provider, agent_key)",
        violation_message_prefix="the per-agent unique index on assistant.agent_grants is missing or not unique/valid:",
    ),
)


_ASSISTANT_AGENT_GRANTS_EVENTOS_APPEND_ONLY_PROBE = GuardProbe(
    id="assistant.agent_grants_eventos.append_only",
    product="assistant",
    schema="assistant",
    guard_name="guard_agent_grants_eventos_append_only",
    kind="write_refusal",
    migrations=("023_agents_grant.sql",),
    rationale=(
        "The agents-grant event log (concedido / rotacionado / revogado: when the platform wired or unwired the owner agent) is "
        "the measurable record of a credential lifecycle: an UPDATE or DELETE would rewrite it. Self-provisioning: the probe "
        "stores a throwaway grant row (the trigger writes the `concedido` event, so this also proves the trigger fires) and "
        "tries to rewrite that event, all inside the rolled-back transaction; no organization row is borrowed."
    ),
    sql=_do_block("""
DECLARE
  v_org text := 'noc-probe-' || gen_random_uuid()::text;
  v_ev uuid;
BEGIN
  INSERT INTO assistant.agent_grants (org_id, provider, encrypted_tokens, metadata)
  VALUES (v_org, 'agents', 'x', '{"agent_key": "probe", "grant_id": "probe", "token_prefix": "noc_probe000"}'::jsonb);
  SELECT e.id INTO v_ev FROM assistant.agent_grants_eventos e WHERE e.org_id = v_org LIMIT 1;
  IF v_ev IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: storing a grant produced no concedido event (the event trigger did not fire)';
  END IF;
  BEGIN
    UPDATE assistant.agent_grants_eventos SET event_type = 'revogado' WHERE id = v_ev;
    RAISE EXCEPTION 'NOC_PROBE:permitted: UPDATE on the append-only event log succeeded - the guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%append_only%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
)


def _assistant_ai_outputs_probe(probe_id: str, guard_name: str, attempt_sql: str, rationale: str) -> GuardProbe:
    """Self-provisioning (same shape as the 015 eventos probe): connection + intake row through
    `assistant.append_intake`, then the write that must be refused, all inside the rolled-back transaction."""
    return GuardProbe(
        id=probe_id,
        product="assistant",
        schema="assistant",
        guard_name=guard_name,
        kind="write_refusal",
        migrations=("017_classificador.sql",),
        rationale=rationale,
        sql=_do_block(f"""
DECLARE
  v_org_id uuid;
  v_conn uuid;
  v_intake uuid;
BEGIN
{_probe_own_org_sql('v_org_id')}  INSERT INTO assistant.whatsapp_connections (org_id, user_id, label, base_url, encrypted_api_key, webhook_token, paired_at)
  VALUES (v_org_id, gen_random_uuid(), 'noc-probe', 'http://probe.invalid', 'x', 'noc-probe-' || gen_random_uuid()::text, now() - interval '1 day')
  RETURNING id INTO v_conn;
  SELECT a.id INTO v_intake FROM assistant.append_intake(v_org_id, v_conn, 'noc-probe-msg', 'noc-probe-ref', 'chat', 'oi', now()) a;
  IF v_intake IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: append_intake produced no intake row';
  END IF;
  BEGIN
{attempt_sql}
    RAISE EXCEPTION 'NOC_PROBE:permitted: the write succeeded - {guard_name} did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{guard_name}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
    )


_ASSISTANT_AI_OUTPUTS_PROBES: tuple[GuardProbe, ...] = (
    _assistant_ai_outputs_probe(
        "assistant.ai_outputs.classificacao.unique",
        "ai_outputs_classificacao_unica",
        """    INSERT INTO assistant.ai_outputs (org_id, ref_type, ref_id, kind, label, prompt_version, model_version)
    VALUES (v_org_id, 'intake_message', v_intake, 'classification', 'outro', 'noc-probe@v', 'noc-probe-model');
    INSERT INTO assistant.ai_outputs (org_id, ref_type, ref_id, kind, label, prompt_version, model_version)
    VALUES (v_org_id, 'intake_message', v_intake, 'classification', 'agendamento', 'noc-probe@v', 'noc-probe-model');""",
        "One verdict per (message, prompt_version, model): the worker's re-run idempotency and the replay's "
        "'new version = new row, old rows untouched' both rest on this key.",
    ),
    _assistant_ai_outputs_probe(
        "assistant.ai_outputs.intake_label.allowed_values",
        "ai_outputs_intake_label_check",
        """    INSERT INTO assistant.ai_outputs (org_id, ref_type, ref_id, kind, label, prompt_version, model_version)
    VALUES (v_org_id, 'intake_message', v_intake, 'classification', 'talvez', 'noc-probe@v', 'noc-probe-model');""",
        "A classification of an intake message is `agendamento` or `outro` only; a third label would silently "
        "fall out of the stratified sample and of every precision/recall the S4 labels are compared against.",
    ),
)


def _assistant_feedback_events_probe(probe_id: str, guard_name: str, attempt_sql: str, rationale: str,
                                     *, fragment: str | None = None) -> GuardProbe:
    """Self-provisioning probe on `assistant.ai_feedback_events` (migration 018): no FK on labeler/subject, so the
    probe only borrows an existing org id; `attempt_sql` is the write that must be refused."""
    fragment_lit = _sql_lit(fragment or guard_name)
    return GuardProbe(
        id=probe_id, product="assistant", schema="assistant", guard_name=guard_name, kind="write_refusal",
        migrations=("018_rotulos_avaliacao.sql",), rationale=rationale,
        sql=_do_block(f"""
DECLARE
  v_org_id uuid;
  v_ev uuid;
BEGIN
{_probe_own_org_sql('v_org_id')}  INSERT INTO assistant.ai_feedback_events (org_id, labeler_id, subject_id, label, round)
  VALUES (v_org_id, gen_random_uuid(), gen_random_uuid(), 'nao_sei', 1)
  RETURNING id INTO v_ev;
  BEGIN
{attempt_sql}
    RAISE EXCEPTION 'NOC_PROBE:permitted: the write succeeded - {guard_name} did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{fragment_lit}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
    )


_ASSISTANT_FEEDBACK_EVENTS_PROBES: tuple[GuardProbe, ...] = (
    _assistant_feedback_events_probe(
        "assistant.ai_feedback_events.update_refused", "guard_ai_feedback_events_append_only",
        "    UPDATE assistant.ai_feedback_events SET label = 'agendamento' WHERE id = v_ev;",
        "The owner's labels are the ground truth the classifier is scored against: a relabel is a NEW event with the "
        "next round, never an UPDATE. A trigger refuses UPDATE and DELETE.", fragment="append_only",
    ),
    _assistant_feedback_events_probe(
        "assistant.ai_feedback_events.delete_refused", "guard_ai_feedback_events_append_only",
        "    DELETE FROM assistant.ai_feedback_events WHERE id = v_ev;",
        "A deleted label would silently change the agreement read; the table is append-only.", fragment="append_only",
    ),
    _assistant_feedback_events_probe(
        "assistant.ai_feedback_events.label_allowed_values", "ai_feedback_events_label_check",
        """    INSERT INTO assistant.ai_feedback_events (org_id, labeler_id, subject_id, label, round)
    VALUES (v_org_id, gen_random_uuid(), gen_random_uuid(), 'talvez', 1);""",
        "A label is agendamento | nao_agendamento | nao_sei; any other value would fall outside the agreement matrix.",
    ),
    _assistant_feedback_events_probe(
        "assistant.ai_feedback_events.round_positive", "ai_feedback_events_round_check",
        """    INSERT INTO assistant.ai_feedback_events (org_id, labeler_id, subject_id, label, round)
    VALUES (v_org_id, gen_random_uuid(), gen_random_uuid(), 'nao_sei', 0);""",
        "Rounds start at 1; the highest round is the effective label.",
    ),
)


_ASSISTANT_LINE_EVENTS_PROBES: tuple[GuardProbe, ...] = tuple(
    GuardProbe(
        id=f"assistant.whatsapp_line_events.{op.lower()}_refused", product="assistant", schema="assistant",
        guard_name="guard_whatsapp_line_events_append_only", kind="write_refusal",
        migrations=("020_whatsapp_line_events.sql",),
        rationale=("The WhatsApp line-policy refusal log is the audit trail of what protects a personal number: an UPDATE or "
                   "DELETE would rewrite it. Self-provisioning (no FK, no fixture)."),
        sql=_do_block(f"""
DECLARE
  v_ev uuid;
BEGIN
  INSERT INTO assistant.whatsapp_line_events (event, line, op, reason)
  VALUES ('noc-probe', 'http://probe.invalid', 'POST /x', 'noc-probe') RETURNING id INTO v_ev;
  IF v_ev IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: the probe event row was not inserted';
  END IF;
  BEGIN
    {stmt}
    RAISE EXCEPTION 'NOC_PROBE:permitted: {op} on the append-only line event log succeeded - the guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%append_only%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
    )
    for op, stmt in (("UPDATE", "UPDATE assistant.whatsapp_line_events SET reason = 'x' WHERE id = v_ev;"),
                     ("DELETE", "DELETE FROM assistant.whatsapp_line_events WHERE id = v_ev;"))
)


# social_wiring.conversation_retention_events (migration 392, gap L1): the append-only record of what the conversation
# retention purge simulated / executed. Self-provisioning (no FK, no fixture); every probe rolls back.
_SW_CONVERSATION_RETENTION_EVENTS_PROBES: tuple[GuardProbe, ...] = tuple(
    GuardProbe(
        id=f"social_wiring.conversation_retention_events.{op.lower()}_refused", product="social-wiring",
        schema="social_wiring", guard_name="guard_conversation_retention_events_append_only", kind="write_refusal",
        migrations=("393_conversation_retention_events.sql",),
        rationale=("The conversation-retention event log is the evidence of what the LGPD purge simulated and erased "
                   "(and the owner's basis for switching it from dry_run to delete): an UPDATE or DELETE would rewrite it."),
        sql=_do_block(f"""
DECLARE
  v_ev uuid;
BEGIN
  INSERT INTO social_wiring.conversation_retention_events
    (run_id, scope, kind, mode, retention_days, cutoff, idle_count, deal_linked_excluded, eligible_count,
     erased_count, failed_count)
  VALUES (gen_random_uuid(), 'run', 'retention_purge_simulated', 'dry_run', 180, now(), 0, 0, 0, 0, 0)
  RETURNING id INTO v_ev;
  IF v_ev IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: the probe event row was not inserted';
  END IF;
  BEGIN
    {stmt}
    RAISE EXCEPTION 'NOC_PROBE:permitted: {op} on the append-only retention event log succeeded - the guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%append_only%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
    )
    for op, stmt in (
        ("UPDATE", "UPDATE social_wiring.conversation_retention_events SET idle_count = 1 WHERE id = v_ev;"),
        ("DELETE", "DELETE FROM social_wiring.conversation_retention_events WHERE id = v_ev;"),
    )
)


# ---------------------------------------------------------------------------
# Registry — social_wiring CoreStudio post axes (migration 342). Reuses the
# migration-241 fixture (marca + esteira stage); every probe rolls back.
# ---------------------------------------------------------------------------

_SW_342_MIGRATION = "342_cs_post_axes.sql"


def _sw342_probe(*, probe_id: str, guard_name: str, statements: str, permitted_msg: str, rationale: str) -> GuardProbe:
    base = _sw241_refusal_probe(
        probe_id=probe_id, guard_name=guard_name, statements=statements, permitted_msg=permitted_msg, rationale=rationale,
    )
    return GuardProbe(
        id=base.id, product=base.product, schema=base.schema, guard_name=base.guard_name, kind=base.kind,
        migrations=(_SW_342_MIGRATION,), rationale=base.rationale, sql=base.sql,
    )


_SW_342_PUB_INS = (
    f"INSERT INTO {_SW_SCHEMA}.cs_post_publicacoes (org_id, post_id, rede, formato, publicar_em) "
    "VALUES (v_org, v_post, 'instagram', 'reel', now() + interval '1 day')"
)

_SW_342_PROBES: tuple[GuardProbe, ...] = (
    _sw342_probe(
        probe_id="sw342_post_eventos_append_only",
        guard_name="cs_post_eventos_imutavel",
        statements=(
            _sw241_stmt(_sw241_post_ins("v_marca_a")).replace(";", " RETURNING id INTO v_post;", 1)
            + "\n"
            + _sw241_stmt(
                f"INSERT INTO {_SW_SCHEMA}.cs_post_eventos (org_id, post_id, tipo) VALUES (v_org, v_post, 'publicado')"
            )
            + "\n"
            + _sw241_stmt(f"UPDATE {_SW_SCHEMA}.cs_post_eventos SET tipo = 'publicacao_falhou' WHERE post_id = v_post")
        ),
        permitted_msg="an event row was rewritten",
        rationale="The CoreStudio event ledger is append-only: no UPDATE or DELETE for anybody, the trigger refuses even the table owner.",
    ),
    _sw342_probe(
        probe_id="sw342_publicacao_alvo_unico",
        guard_name="cs_post_publicacoes_alvo_uq",
        statements=(
            _sw241_stmt(_sw241_post_ins("v_marca_a")).replace(";", " RETURNING id INTO v_post;", 1)
            + "\n"
            + _sw241_stmt(_SW_342_PUB_INS)
            + "\n"
            + _sw241_stmt(_SW_342_PUB_INS)
        ),
        permitted_msg="the same post queued twice for the same rede x formato x conta",
        rationale="A post is never queued twice for the same rede x formato x conta while the first is live (no double publish).",
    ),
)


# ---------------------------------------------------------------------------
# Registry — social_wiring Estruturas library + block-type catalog (migration 350, M1 of
# estruturas-contract.md section 3.1). Self-provisioning: every probe builds its OWN org / marca / perfil / video /
# Estrutura (direct INSERTs as the probe owner, through the same guards) inside the rolled-back transaction, so no
# prod row is borrowed. `statements` is the write under test; the LAST one must be the refused (or sanctioned) one.
# ---------------------------------------------------------------------------

_SW_350_MIGRATION = "350_cs_estruturas.sql"


def _sw350_probe(
    *, probe_id: str, guard_name: str, statements: str, permitted_msg: str, rationale: str,
    kind: str = "write_refusal", fragment: str | None = None, after_ok: str = "",
) -> GuardProbe:
    """Probe on a migration-350 guard. ``kind='write_refusal'``: ``statements`` must be refused by ``guard_name``
    (``fragment`` defaults to it, matched against the error text -- a constraint / trigger / function name).
    ``kind='write_allowed'``: ``statements`` is a SANCTIONED write (an FK action on the append-only usos): success
    is the pass; ``after_ok`` is a SQL block that re-checks the resulting state and RAISEs ``NOC_PROBE:blocked:``
    when it is wrong."""
    fragment_lit = _sql_lit(fragment or guard_name)
    pass_branch = (
        f"    RAISE EXCEPTION 'NOC_PROBE:permitted: {_sql_lit(permitted_msg)} - the guard did not fire';"
        if kind == "write_refusal"
        else f"{after_ok}\n    RAISE EXCEPTION 'NOC_PROBE:allowed: {_sql_lit(permitted_msg)}';"
    )
    ok_marker, bad_marker = (
        ("NOC_PROBE:permitted:", "refused") if kind == "write_refusal" else ("NOC_PROBE:allowed:", "blocked")
    )
    return GuardProbe(
        id=probe_id, product="social-wiring", schema=_SW_SCHEMA, guard_name=guard_name, kind=kind,
        migrations=(_SW_350_MIGRATION,), rationale=rationale,
        sql=_do_block(f"""
DECLARE
  v_org uuid; v_marca uuid; v_perfil uuid; v_viral uuid; v_tipo uuid; v_est uuid; v_bloco uuid;
  v_he uuid; v_ro uuid; v_ev uuid; v_tev uuid; v_uso uuid;
BEGIN
  IF to_regclass('{_SW_SCHEMA}.cs_estruturas') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:pending: {_SW_SCHEMA}.cs_estruturas does not exist (migration 350 not applied)';
  END IF;
{_probe_own_org_sql('v_org', marca_var='v_marca', marca_slug='noc-probe-est')}  INSERT INTO {_SW_SCHEMA}.cs_perfis_monitorados (org_id, handle) VALUES (v_org, 'noc.probe.est') RETURNING id INTO v_perfil;
  INSERT INTO {_SW_SCHEMA}.cs_virais (org_id, perfil_id, ig_media_id) VALUES (v_org, v_perfil, 'noc-probe-est') RETURNING id INTO v_viral;
  SELECT id INTO v_tipo FROM {_SW_SCHEMA}.cs_estrutura_tipos_bloco WHERE nome = 'Outro';
  IF v_tipo IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: the system block type "Outro" is missing from {_SW_SCHEMA}.cs_estrutura_tipos_bloco';
  END IF;
  INSERT INTO {_SW_SCHEMA}.cs_estruturas (perfil_id, viral_id, formula_headline, formato, objetivos, status, origem)
  VALUES (v_perfil, v_viral, 'noc probe', 'reels', ARRAY['alcance']::text[], 'ativa', 'manual') RETURNING id INTO v_est;
  INSERT INTO {_SW_SCHEMA}.cs_estrutura_blocos (estrutura_id, ordem, tipo_id, nome) VALUES (v_est, 1, v_tipo, 'noc probe') RETURNING id INTO v_bloco;
  INSERT INTO {_SW_SCHEMA}.cs_estrutura_eventos (estrutura_id, tipo, ator_tipo, versao) VALUES (v_est, 'criada', 'admin', 1) RETURNING id INTO v_ev;
  INSERT INTO {_SW_SCHEMA}.cs_estrutura_tipo_eventos (tipo_id, tipo) VALUES (v_tipo, 'editado') RETURNING id INTO v_tev;
  INSERT INTO {_SW_SCHEMA}.cs_headlines (org_id, marca_id, texto) VALUES (v_org, v_marca, 'noc probe') RETURNING id INTO v_he;
  INSERT INTO {_SW_SCHEMA}.cs_roteiros (org_id, marca_id, nome, headline_texto) VALUES (v_org, v_marca, 'noc probe', 'noc probe') RETURNING id INTO v_ro;
  INSERT INTO {_SW_SCHEMA}.cs_estrutura_usos (org_id, marca_id, estrutura_id, contexto, papel, ordem, headline_id, roteiro_id)
  VALUES (v_org, v_marca, v_est, 'chat', 'principal', 1, v_he, v_ro) RETURNING id INTO v_uso;
  BEGIN
{statements}
{pass_branch}
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE '{ok_marker}%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{fragment_lit}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:{bad_marker}: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
    )


_SW350_E = f"{_SW_SCHEMA}.cs_estruturas"
_SW350_USOS_ALLOWED_AFTER = {
    "headline": (
        f"    IF NOT EXISTS (SELECT 1 FROM {_SW_SCHEMA}.cs_estrutura_usos WHERE id = v_uso AND headline_id IS NULL AND roteiro_id = v_ro) THEN\n"
        "      RAISE EXCEPTION 'NOC_PROBE:blocked: the use did not survive the ON DELETE SET NULL of its headline';\n"
        "    END IF;"
    ),
    "marca": (
        f"    IF EXISTS (SELECT 1 FROM {_SW_SCHEMA}.cs_estrutura_usos WHERE id = v_uso) THEN\n"
        "      RAISE EXCEPTION 'NOC_PROBE:blocked: the use survived the ON DELETE CASCADE of its marca';\n"
        "    END IF;"
    ),
    "perfil": (
        f"    IF EXISTS (SELECT 1 FROM {_SW_SCHEMA}.cs_estrutura_usos WHERE id = v_uso) OR EXISTS (SELECT 1 FROM {_SW350_E} WHERE id = v_est) THEN\n"
        "      RAISE EXCEPTION 'NOC_PROBE:blocked: the profile purge left an Estrutura or a use behind';\n"
        "    END IF;"
    ),
}

_SW_350_PROBES: tuple[GuardProbe, ...] = (
    # append-only ledgers
    _sw350_probe(
        probe_id="sw350_estrutura_eventos_update_refused", guard_name="cs_estrutura_eventos_imutavel",
        statements=f"    UPDATE {_SW_SCHEMA}.cs_estrutura_eventos SET tipo = 'excluida' WHERE id = v_ev;",
        permitted_msg="an Estrutura event was rewritten",
        rationale="The Estrutura history (who changed which field from which provenance) is append-only: a rewritten row would falsify the field-review metric.",
    ),
    _sw350_probe(
        probe_id="sw350_estrutura_eventos_delete_refused", guard_name="cs_estrutura_eventos_imutavel",
        statements=f"    DELETE FROM {_SW_SCHEMA}.cs_estrutura_eventos WHERE id = v_ev;",
        permitted_msg="an Estrutura event was deleted",
        rationale="A deleted event would silently shorten the history; the table is append-only (it carries no content, so nothing needs erasing).",
    ),
    _sw350_probe(
        probe_id="sw350_tipo_eventos_update_refused", guard_name="cs_estrutura_tipo_eventos_imutavel",
        statements=f"    UPDATE {_SW_SCHEMA}.cs_estrutura_tipo_eventos SET tipo = 'excluido' WHERE id = v_tev;",
        permitted_msg="a block-type catalog event was rewritten",
        rationale="The catalog edit history is append-only.",
    ),
    _sw350_probe(
        probe_id="sw350_tipo_eventos_delete_refused", guard_name="cs_estrutura_tipo_eventos_imutavel",
        statements=f"    DELETE FROM {_SW_SCHEMA}.cs_estrutura_tipo_eventos WHERE id = v_tev;",
        permitted_msg="a block-type catalog event was deleted",
        rationale="The catalog edit history is append-only.",
    ),
    _sw350_probe(
        probe_id="sw350_events_truncate_refused", guard_name="cs_estruturas_recusa_truncate",
        statements=f"    TRUNCATE {_SW_SCHEMA}.cs_estrutura_eventos;",
        permitted_msg="the Estrutura event table was truncated",
        rationale="Row triggers never fire on TRUNCATE: without the statement-level refusal an append-only ledger can still be emptied in one statement.",
    ),
    # usos: append-only + the FK-action carve-outs
    _sw350_probe(
        probe_id="sw350_usos_update_refused", guard_name="cs_estrutura_usos_imutavel",
        statements=f"    UPDATE {_SW_SCHEMA}.cs_estrutura_usos SET papel = 'mistura' WHERE id = v_uso;",
        permitted_msg="a recorded use of an Estrutura was rewritten",
        rationale="Which Estrutura served which headline/roteiro is a fact table (approval rate per Estrutura joins it): a rewritten row corrupts the metric.",
    ),
    _sw350_probe(
        probe_id="sw350_usos_set_null_column_update_refused", guard_name="cs_estrutura_usos_imutavel",
        statements=f"    UPDATE {_SW_SCHEMA}.cs_estrutura_usos SET headline_id = NULL WHERE id = v_uso;",
        permitted_msg="a use's headline link was nulled by a direct UPDATE",
        rationale="Only the database's own ON DELETE SET NULL may null a use's link; the same UPDATE issued directly (trigger depth 0/1) is refused.",
    ),
    _sw350_probe(
        probe_id="sw350_usos_delete_refused", guard_name="cs_estrutura_usos_imutavel",
        statements=f"    DELETE FROM {_SW_SCHEMA}.cs_estrutura_usos WHERE id = v_uso;",
        permitted_msg="a recorded use of an Estrutura was deleted",
        rationale="A direct DELETE of a use is refused; only an FK cascade (estrutura / marca / org / opt-out purge) removes one.",
    ),
    _sw350_probe(
        probe_id="sw350_usos_set_null_allowed", guard_name="cs_estrutura_usos_imutavel", kind="write_allowed",
        statements=f"    DELETE FROM {_SW_SCHEMA}.cs_headlines WHERE id = v_he;",
        permitted_msg="deleting a headline nulled the use's link and the use survived, as it must",
        after_ok=_SW350_USOS_ALLOWED_AFTER["headline"],
        rationale="The guard must let the ON DELETE SET NULL of headline/roteiro through: deleting a headline must not fail because of the append-only use row.",
    ),
    _sw350_probe(
        probe_id="sw350_usos_marca_cascade_allowed", guard_name="cs_estrutura_usos_imutavel", kind="write_allowed",
        statements=f"    DELETE FROM {_SW_SCHEMA}.marcas WHERE id = v_marca;",
        permitted_msg="deleting the marca cascaded its uses, as it must",
        after_ok=_SW350_USOS_ALLOWED_AFTER["marca"],
        rationale="An append-only fact table must not block the ON DELETE CASCADE of its brand (account / org deletion).",
    ),
    _sw350_probe(
        probe_id="sw350_usos_optout_purge_allowed", guard_name="cs_estrutura_usos_imutavel", kind="write_allowed",
        statements=f"    DELETE FROM {_SW_SCHEMA}.cs_perfis_monitorados WHERE id = v_perfil;",
        permitted_msg="deleting the profile purged its Estruturas, blocks and uses, as it must",
        after_ok=_SW350_USOS_ALLOWED_AFTER["perfil"],
        rationale="The LGPD opt-out purge is a profile delete: it must cascade the Estruturas AND their uses (the contract's RESTRICT would have made it fail for any used Estrutura).",
    ),
    # block-type catalog: the system row
    _sw350_probe(
        probe_id="sw350_tipo_sistema_rename_refused", guard_name="cs_estrutura_tipos_bloco_protegido",
        statements=f"    UPDATE {_SW_SCHEMA}.cs_estrutura_tipos_bloco SET nome = 'Outros' WHERE id = v_tipo;",
        permitted_msg="the system block type Outro was renamed",
        rationale="`Outro` is where every block outside the catalog lands (the loaders and the AI rely on it by name): it cannot be renamed, deactivated or un-flagged.",
    ),
    _sw350_probe(
        probe_id="sw350_tipo_sistema_deactivate_refused", guard_name="cs_estrutura_tipos_bloco_protegido",
        statements=f"    UPDATE {_SW_SCHEMA}.cs_estrutura_tipos_bloco SET ativo = false WHERE id = v_tipo;",
        permitted_msg="the system block type Outro was deactivated",
        rationale="A deactivated `Outro` would leave blocks outside the catalog with nowhere to go.",
    ),
    _sw350_probe(
        probe_id="sw350_tipo_sistema_delete_refused", guard_name="cs_estrutura_tipos_bloco_protegido",
        statements=f"    DELETE FROM {_SW_SCHEMA}.cs_estrutura_tipos_bloco WHERE id = v_tipo;",
        permitted_msg="the system block type Outro was deleted",
        rationale="The system row cannot be deleted by any path (the FK would also RESTRICT it while a block uses it; the trigger refuses it always).",
    ),
    _sw350_probe(
        probe_id="sw350_tipo_nome_unique", guard_name="cs_estrutura_tipos_bloco_nome_uq",
        statements=(f"    INSERT INTO {_SW_SCHEMA}.cs_estrutura_tipos_bloco (nome, ordem, instrucao_referencia) "
                    "VALUES ('Outro', 9999, 'noc probe');"),
        permitted_msg="a second block type named Outro was inserted",
        rationale="Block types are looked up by exact name (the loaders map `tipo` -> id); a duplicate name makes the mapping ambiguous.",
    ),
    # cs_estruturas CHECKs / UNIQUEs
    _sw350_probe(
        probe_id="sw350_estrutura_ativa_exige_formato", guard_name="cs_estruturas_ativa_completa",
        statements=f"    UPDATE {_SW350_E} SET formato = NULL WHERE id = v_est;",
        permitted_msg="an ativa Estrutura lost its formato",
        rationale="Only `ativa` rows are offered to orgs and the AI; an ativa without formato / objetivos would reach generation unusable.",
    ),
    _sw350_probe(
        probe_id="sw350_estrutura_ativa_exige_objetivo", guard_name="cs_estruturas_ativa_completa",
        statements=f"    UPDATE {_SW350_E} SET objetivos = '{{}}'::text[] WHERE id = v_est;",
        permitted_msg="an ativa Estrutura lost all its objetivos",
        rationale="Only `ativa` rows are offered to orgs and the AI; an ativa without objetivos would reach generation unusable.",
    ),
    _sw350_probe(
        probe_id="sw350_estrutura_formato_valido", guard_name="cs_estruturas_formato_valido",
        statements=f"    UPDATE {_SW350_E} SET formato = 'video' WHERE id = v_est;",
        permitted_msg="an Estrutura got a formato outside reels|carrossel|stories|post",
        rationale="The formato drives the roteiro grammar and the card's cs_posts.formato mapping; any other value has no prompt.",
    ),
    _sw350_probe(
        probe_id="sw350_estrutura_status_valido", guard_name="cs_estruturas_status_valido",
        statements=f"    UPDATE {_SW350_E} SET status = 'publicada' WHERE id = v_est;",
        permitted_msg="an Estrutura got a status outside rascunho|ativa|arquivada",
        rationale="Retrieval offers `ativa` only: a stray status would silently hide or expose a row.",
    ),
    _sw350_probe(
        probe_id="sw350_estrutura_objetivos_validos", guard_name="cs_estruturas_objetivos_validos",
        statements=f"    UPDATE {_SW350_E} SET objetivos = ARRAY['alcance', 'alcance']::text[] WHERE id = v_est;",
        permitted_msg="an Estrutura got a duplicated objetivo",
        rationale="objetivos is a closed set of at most 4 distinct values (alcance|autoridade|conexao|venda).",
    ),
    _sw350_probe(
        probe_id="sw350_estrutura_formula_valida", guard_name="cs_estruturas_formula_valida",
        statements=f"    UPDATE {_SW350_E} SET formula_headline = ' com espaço ' WHERE id = v_est;",
        permitted_msg="an Estrutura got an untrimmed formula",
        rationale="The formula is stored trimmed (1..1000): a padded one makes the import's change detection and the dedupe unstable.",
    ),
    _sw350_probe(
        probe_id="sw350_estrutura_fonte_externa_par", guard_name="cs_estruturas_fonte_externa_par",
        statements=f"    UPDATE {_SW350_E} SET fonte_externa = 'corestudio' WHERE id = v_est;",
        permitted_msg="an Estrutura got a fonte_externa without its ref_externa",
        rationale="The load's idempotency key is the PAIR (fonte_externa, ref_externa): half of it identifies nothing.",
    ),
    _sw350_probe(
        probe_id="sw350_estrutura_fonte_ref_unique", guard_name="cs_estruturas_fonte_ref_uq",
        statements=(f"    UPDATE {_SW350_E} SET fonte_externa = 'corestudio', ref_externa = 'noc-probe' WHERE id = v_est;\n"
                    f"    INSERT INTO {_SW350_E} (perfil_id, formula_headline, status, origem, fonte_externa, ref_externa) "
                    "VALUES (v_perfil, 'noc probe 2', 'rascunho', 'manual', 'corestudio', 'noc-probe');"),
        permitted_msg="two Estruturas shared one (fonte_externa, ref_externa)",
        rationale="A re-run of the load must find its row again, never create a second one.",
    ),
    _sw350_probe(
        probe_id="sw350_estrutura_viral_auto_unique", guard_name="cs_estruturas_viral_auto_uq",
        statements=(f"    UPDATE {_SW350_E} SET origem = 'viral_auto' WHERE id = v_est;\n"
                    f"    INSERT INTO {_SW350_E} (perfil_id, viral_id, formula_headline, status, origem) "
                    "VALUES (v_perfil, v_viral, 'noc probe 2', 'rascunho', 'viral_auto');"),
        permitted_msg="one video got two auto-drafts",
        rationale="A newly analysed video auto-creates ONE draft Estrutura; a retry of the job must not create a second.",
    ),
    # usos uniques
    _sw350_probe(
        probe_id="sw350_usos_roteiro_unique", guard_name="cs_estrutura_usos_roteiro_uq",
        statements=(f"    INSERT INTO {_SW_SCHEMA}.cs_estrutura_usos (org_id, marca_id, estrutura_id, contexto, papel, ordem, roteiro_id) "
                    "VALUES (v_org, v_marca, v_est, 'roteiro_avancado', 'principal', 1, v_ro);"),
        permitted_msg="the same (estrutura, roteiro) use was counted twice",
        rationale="A retry of the attribution step must never double-count an Estrutura on a roteiro.",
    ),
    _sw350_probe(
        probe_id="sw350_usos_headline_unique", guard_name="cs_estrutura_usos_headline_uq",
        statements=(f"    INSERT INTO {_SW_SCHEMA}.cs_estrutura_usos (org_id, marca_id, estrutura_id, contexto, papel, ordem, headline_id) "
                    "VALUES (v_org, v_marca, v_est, 'lote_headlines', 'principal', 1, v_he);"),
        permitted_msg="the same (estrutura, headline) use was counted twice",
        rationale="A retry of the headline save must never double-count an Estrutura on a headline.",
    ),
    # importacoes lock
    _sw350_probe(
        probe_id="sw350_importacao_uma_em_andamento", guard_name="cs_estrutura_importacoes_uma_em_andamento_uq",
        statements=(f"    INSERT INTO {_SW_SCHEMA}.cs_estrutura_importacoes (fonte, arquivo_sha256, status) "
                    "VALUES ('referencia', repeat('a', 64), 'em_andamento');\n"
                    f"    INSERT INTO {_SW_SCHEMA}.cs_estrutura_importacoes (fonte, arquivo_sha256, status) "
                    "VALUES ('maquina_de_roteiros', repeat('b', 64), 'em_andamento');"),
        permitted_msg="two Estrutura loads were em_andamento at once",
        rationale="One load at a time: the importacao_em_andamento lock must hold where two admins cannot both pass a service-level check.",
    ),
)


# ---------------------------------------------------------------------------
# Registry — social_wiring library -> PLATFORM scope (migration 351, M2 of estruturas-contract.md section 3.2).
# Self-provisioning like the 350 probes: every probe builds its OWN platform profile (org_id NULL -- which itself proves
# the DROP NOT NULL) / video / Estrutura inside the rolled-back transaction. `statements` is the write under test.
# ---------------------------------------------------------------------------

_SW_351_MIGRATION = "351_cs_library_platform_scope.sql"


def _sw351_probe(
    *, probe_id: str, guard_name: str, statements: str, permitted_msg: str, rationale: str,
    kind: str = "write_refusal", fragment: str | None = None, after_ok: str = "",
) -> GuardProbe:
    """Probe on a migration-351 guard (same contract as ``_sw350_probe``): ``write_refusal`` = ``statements`` must be
    refused by ``guard_name``; ``write_allowed`` = a SANCTIONED write whose success is the pass (``after_ok`` re-checks the
    resulting state and RAISEs ``NOC_PROBE:blocked:`` when wrong)."""
    fragment_lit = _sql_lit(fragment or guard_name)
    pass_branch = (
        f"    RAISE EXCEPTION 'NOC_PROBE:permitted: {_sql_lit(permitted_msg)} - the guard did not fire';"
        if kind == "write_refusal"
        else f"{after_ok}\n    RAISE EXCEPTION 'NOC_PROBE:allowed: {_sql_lit(permitted_msg)}';"
    )
    ok_marker, bad_marker = (
        ("NOC_PROBE:permitted:", "refused") if kind == "write_refusal" else ("NOC_PROBE:allowed:", "blocked")
    )
    return GuardProbe(
        id=probe_id, product="social-wiring", schema=_SW_SCHEMA, guard_name=guard_name, kind=kind,
        migrations=(_SW_351_MIGRATION,), rationale=rationale,
        sql=_do_block(f"""
DECLARE
  v_perfil uuid; v_viral uuid; v_est uuid; v_ev uuid; v_pev uuid;
BEGIN
  IF to_regclass('{_SW_SCHEMA}.cs_perfil_eventos') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:pending: {_SW_SCHEMA}.cs_perfil_eventos does not exist (migration 351 not applied)';
  END IF;
  INSERT INTO {_SW_SCHEMA}.cs_perfis_monitorados (handle, monitorar) VALUES ('noc.probe.plat', false) RETURNING id INTO v_perfil;
  INSERT INTO {_SW_SCHEMA}.cs_virais (perfil_id, ig_media_id, ig_shortcode, origem_inclusao)
  VALUES (v_perfil, 'noc-probe-351', 'NOCPROBE351', 'link_manual') RETURNING id INTO v_viral;
  INSERT INTO {_SW_SCHEMA}.cs_estruturas (perfil_id, viral_id, formula_headline, formato, objetivos, status, origem)
  VALUES (v_perfil, v_viral, 'noc probe', 'reels', ARRAY['alcance']::text[], 'ativa', 'manual') RETURNING id INTO v_est;
  INSERT INTO {_SW_SCHEMA}.cs_estrutura_eventos (estrutura_id, tipo, ator_tipo, versao) VALUES (v_est, 'criada', 'admin', 1) RETURNING id INTO v_ev;
  INSERT INTO {_SW_SCHEMA}.cs_perfil_eventos (perfil_id, tipo, ator_tipo) VALUES (v_perfil, 'criado', 'admin') RETURNING id INTO v_pev;
  IF v_perfil IS NULL OR v_ev IS NULL OR v_pev IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: the self-provisioned fixture rows were not created';
  END IF;
  BEGIN
{statements}
{pass_branch}
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE '{ok_marker}%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{fragment_lit}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:{bad_marker}: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
    )


_SW_351_TABLES = "'cs_perfis_monitorados', 'cs_virais', 'cs_perfil_eventos'"
_SW_351_PROBES: tuple[GuardProbe, ...] = (
    _sw351_probe(
        probe_id="sw351_perfil_eventos_update_refused", guard_name="cs_perfil_eventos_imutavel",
        statements=f"    UPDATE {_SW_SCHEMA}.cs_perfil_eventos SET tipo = 'excluido' WHERE id = v_pev;",
        permitted_msg="a profile event was rewritten",
        rationale="Who did what to a library profile is append-only history: a rewritten row would falsify the audit of admin writes.",
    ),
    _sw351_probe(
        probe_id="sw351_perfil_eventos_delete_refused", guard_name="cs_perfil_eventos_imutavel",
        statements=f"    DELETE FROM {_SW_SCHEMA}.cs_perfil_eventos WHERE id = v_pev;",
        permitted_msg="a profile event was deleted",
        rationale="A deleted event would silently shorten the audit; the table is content-free, so nothing needs erasing.",
    ),
    _sw351_probe(
        probe_id="sw351_perfil_eventos_truncate_refused", guard_name="cs_estruturas_recusa_truncate",
        statements=f"    TRUNCATE {_SW_SCHEMA}.cs_perfil_eventos;",
        permitted_msg="the profile event ledger was truncated",
        rationale="Row triggers never fire on TRUNCATE; a statement-level refusal keeps the ledger append-only for a bulk wipe too.",
    ),
    _sw351_probe(
        probe_id="sw351_perfil_eventos_tipo_valido", guard_name="cs_perfil_eventos_tipo_check",
        statements=f"    INSERT INTO {_SW_SCHEMA}.cs_perfil_eventos (perfil_id, tipo, ator_tipo) VALUES (v_perfil, 'inventado', 'admin');",
        permitted_msg="a profile event of an unknown type was recorded",
        rationale="Event types are a closed enum so every metric over them has one definition.",
    ),
    _sw351_probe(
        probe_id="sw351_perfil_eventos_ator_valido", guard_name="cs_perfil_eventos_ator_tipo_check",
        statements=f"    INSERT INTO {_SW_SCHEMA}.cs_perfil_eventos (perfil_id, tipo, ator_tipo) VALUES (v_perfil, 'criado', 'inventado');",
        permitted_msg="a profile event of an unknown actor kind was recorded",
        rationale="Actor kinds are a closed enum: an admin write and a system write are told apart.",
    ),
    _sw351_probe(
        probe_id="sw351_perfil_plataforma_handle_unico", guard_name="cs_perfis_monitorados_plataforma_handle_uq",
        statements=f"    INSERT INTO {_SW_SCHEMA}.cs_perfis_monitorados (handle, monitorar) VALUES ('noc.probe.plat', false);",
        permitted_msg="the same handle was registered twice in the platform library",
        rationale="NULL org_id rows are distinct to the old (org, rede, handle) index: the platform handle needs its own unique key, or two admins create the same profile twice.",
    ),
    _sw351_probe(
        probe_id="sw351_viral_shortcode_unico", guard_name="cs_virais_ig_shortcode_uq",
        statements=f"    INSERT INTO {_SW_SCHEMA}.cs_virais (perfil_id, ig_media_id, ig_shortcode, origem_inclusao) VALUES (v_perfil, 'noc-probe-351-b', 'NOCPROBE351', 'link_manual');",
        permitted_msg="the same Instagram post was added twice by link",
        rationale="The add-by-link dedupe: one Instagram shortcode is one video in the library, whichever profile or path added it.",
    ),
    _sw351_probe(
        probe_id="sw351_viral_codigo_unico", guard_name="cs_virais_codigo_uq",
        statements=(f"    INSERT INTO {_SW_SCHEMA}.cs_virais (perfil_id, ig_media_id, codigo) OVERRIDING SYSTEM VALUE "
                    f"SELECT v_perfil, 'noc-probe-351-c', codigo FROM {_SW_SCHEMA}.cs_virais WHERE id = v_viral;"),
        permitted_msg="two library videos shared the same codigo",
        rationale="`codigo` is the global handle of a video once the library is platform-wide (the per-org unique no longer scopes it).",
    ),
    _sw351_probe(
        probe_id="sw351_viral_origem_valida", guard_name="cs_virais_origem_inclusao_valida",
        statements=f"    UPDATE {_SW_SCHEMA}.cs_virais SET origem_inclusao = 'inventada' WHERE id = v_viral;",
        permitted_msg="a video was given an unknown inclusion origin",
        rationale="origem_inclusao is a closed enum (sync | link_manual): the share of manually added videos is a metric.",
    ),
    _sw351_probe(
        probe_id="sw351_estrutura_evento_ator_valido", guard_name="cs_estrutura_eventos_ator_tipo_valido",
        statements=f"    INSERT INTO {_SW_SCHEMA}.cs_estrutura_eventos (estrutura_id, tipo, ator_tipo, versao) VALUES (v_est, 'excluida', 'inventado', 2);",
        permitted_msg="an Estrutura event of an unknown actor kind was recorded",
        rationale="The 351 rewrite of the ator_tipo CHECK must still refuse a value outside the closed set.",
    ),
    _sw351_probe(
        probe_id="sw351_estrutura_evento_ator_retencao_permitido", guard_name="cs_estrutura_eventos_ator_tipo_valido",
        kind="write_allowed",
        statements=f"    INSERT INTO {_SW_SCHEMA}.cs_estrutura_eventos (estrutura_id, tipo, ator_tipo, versao) VALUES (v_est, 'excluida', 'sistema_retencao', 2);",
        permitted_msg="the retention sweep recorded an Estrutura erasure",
        rationale="Retention erases the archived Estruturas of an unused profile; its event must be writable as sistema_retencao.",
    ),
    _sw351_probe(
        probe_id="sw351_purga_recusa_estruturas", guard_name="perfil_com_estruturas",
        statements=f"    PERFORM {_SW_SCHEMA}.cs_perfil_purgar(v_perfil, NULL, 'admin', 'excluido', false);",
        permitted_msg="a profile that owns Estruturas was erased without the explicit flag",
        rationale="An ordinary profile delete must refuse while Estruturas exist (the admin sees the count first); only the opt-out passes the flag.",
    ),
    _sw351_probe(
        probe_id="sw351_purga_optout_cascata_permitida", guard_name="cs_perfil_purgar", kind="write_allowed",
        statements=f"    PERFORM {_SW_SCHEMA}.cs_perfil_purgar(v_perfil, NULL, 'admin', 'optout_purgado', true);",
        permitted_msg="the opt-out purge erased the profile, its video and its Estrutura",
        after_ok=(
            f"    IF EXISTS (SELECT 1 FROM {_SW_SCHEMA}.cs_perfis_monitorados WHERE id = v_perfil)\n"
            f"       OR EXISTS (SELECT 1 FROM {_SW_SCHEMA}.cs_virais WHERE id = v_viral)\n"
            f"       OR EXISTS (SELECT 1 FROM {_SW_SCHEMA}.cs_estruturas WHERE id = v_est) THEN\n"
            "      RAISE EXCEPTION 'NOC_PROBE:blocked: the purge left the profile, its video or its Estrutura behind';\n"
            "    END IF;\n"
            f"    IF NOT EXISTS (SELECT 1 FROM {_SW_SCHEMA}.cs_estrutura_eventos WHERE estrutura_id = v_est AND tipo = 'excluida')\n"
            f"       OR NOT EXISTS (SELECT 1 FROM {_SW_SCHEMA}.cs_perfil_eventos WHERE perfil_id = v_perfil AND tipo = 'optout_purgado') THEN\n"
            "      RAISE EXCEPTION 'NOC_PROBE:blocked: the purge left no content-free event';\n"
            "    END IF;"
        ),
        rationale="LGPD opt-out: the erasure of a profile must take its videos and Estruturas with it in ONE transaction and leave only content-free events.",
    ),
    _sw351_probe(
        probe_id="sw351_perfil_plataforma_criar_idempotente", guard_name="cs_perfil_plataforma_criar", kind="write_allowed",
        statements=(f"    PERFORM {_SW_SCHEMA}.cs_perfil_plataforma_criar('noc.probe.novo', 'Nome', 'import', 'sistema_import', NULL, NULL);\n"
                    f"    PERFORM {_SW_SCHEMA}.cs_perfil_plataforma_criar('noc.probe.novo', 'Nome', 'import', 'sistema_import', NULL, NULL);"),
        permitted_msg="the load created a profile twice-called, once",
        after_ok=(
            f"    IF (SELECT count(*) FROM {_SW_SCHEMA}.cs_perfis_monitorados WHERE handle = 'noc.probe.novo' AND org_id IS NULL AND monitorar = false) <> 1\n"
            f"       OR (SELECT count(*) FROM {_SW_SCHEMA}.cs_perfil_eventos ev JOIN {_SW_SCHEMA}.cs_perfis_monitorados pf ON pf.id = ev.perfil_id"
            " WHERE pf.handle = 'noc.probe.novo' AND ev.tipo IN ('criado', 'importado') AND ev.ator_tipo = 'sistema_import') <> 2 THEN\n"
            "      RAISE EXCEPTION 'NOC_PROBE:blocked: the profile create is not idempotent or wrote the wrong events';\n"
            "    END IF;"
        ),
        rationale="The Estruturas load re-runs: creating the same library profile twice must yield one profile and one criado + importado pair.",
    ),
    _sw351_probe(
        probe_id="sw351_perfil_plataforma_criar_recusa_optout", guard_name="perfil_optout",
        statements=(f"    INSERT INTO {_SW_SCHEMA}.cs_biblioteca_optouts (handle, origem) VALUES ('noc.probe.optout', 'admin');\n"
                    f"    PERFORM {_SW_SCHEMA}.cs_perfil_plataforma_criar('noc.probe.optout', 'Nome', 'manual', 'admin', NULL, NULL, true, 'ativo');"),
        permitted_msg="a library profile was created for a creator who opted out",
        rationale="F3: the opt-out registry is checked INSIDE the creation transaction, so a registration racing an admin add / the load can never be written past.",
    ),
    _sw351_probe(
        probe_id="sw351_perfil_minimizar_zera_foto_e_seguidores", guard_name="cs_perfil_minimizar", kind="write_allowed",
        statements=(f"    UPDATE {_SW_SCHEMA}.cs_perfis_monitorados SET foto_path = 'platform/noc/foto.jpg', seguidores = 1234 WHERE id = v_perfil;\n"
                    f"    PERFORM {_SW_SCHEMA}.cs_perfil_minimizar(v_perfil, NULL, 'sistema');\n"
                    f"    PERFORM {_SW_SCHEMA}.cs_perfil_minimizar(v_perfil, NULL, 'sistema');"),
        permitted_msg="a retained profile was minimised once",
        after_ok=(
            f"    IF EXISTS (SELECT 1 FROM {_SW_SCHEMA}.cs_perfis_monitorados WHERE id = v_perfil AND (foto_path IS NOT NULL OR seguidores IS NOT NULL))\n"
            f"       OR (SELECT count(*) FROM {_SW_SCHEMA}.cs_perfil_eventos WHERE perfil_id = v_perfil AND tipo = 'minimizado') <> 1 THEN\n"
            "      RAISE EXCEPTION 'NOC_PROBE:blocked: the profile kept its photo / followers or the minimisation was not recorded exactly once';\n"
            "    END IF;"
        ),
        rationale="Owner decision 2026-11-15 (#4): a profile retained only for its Estruturas drops photo + follower count, once, with an event.",
    ),
    _sw351_probe(
        probe_id="sw351_revisao_desuso_sinaliza_uma_vez", guard_name="cs_estruturas_revisao_desuso", kind="write_allowed",
        statements=(f"    UPDATE {_SW_SCHEMA}.cs_estruturas SET created_at = now() - interval '30 months', updated_at = now() - interval '30 months' WHERE id = v_est;\n"
                    f"    PERFORM {_SW_SCHEMA}.cs_estruturas_revisao_desuso(24);\n"
                    f"    PERFORM {_SW_SCHEMA}.cs_estruturas_revisao_desuso(24);"),
        permitted_msg="an Estrutura unused for 30 months was flagged for review once",
        after_ok=(
            f"    IF NOT EXISTS (SELECT 1 FROM {_SW_SCHEMA}.cs_estruturas WHERE id = v_est AND status = 'ativa' AND revisao_desuso_em IS NOT NULL)\n"
            f"       OR (SELECT count(*) FROM {_SW_SCHEMA}.cs_estrutura_eventos WHERE estrutura_id = v_est AND tipo = 'revisao_por_desuso_sinalizada') <> 1 THEN\n"
            "      RAISE EXCEPTION 'NOC_PROBE:blocked: the review flag is missing, repeated, or the Estrutura was archived';\n"
            "    END IF;"
        ),
        rationale="Owner decision 2026-11-15 (#2): 24 months unused = flagged for ADMIN review, once per window, never auto-archived.",
    ),
    _sw351_probe(
        probe_id="sw351_rascunho_automatico_expira", guard_name="cs_estruturas_rascunhos_expirar", kind="write_allowed",
        statements=(f"    UPDATE {_SW_SCHEMA}.cs_estruturas SET status = 'rascunho', origem = 'viral_auto', created_at = now() - interval '100 days', updated_at = now() - interval '100 days' WHERE id = v_est;\n"
                    f"    PERFORM {_SW_SCHEMA}.cs_estruturas_rascunhos_expirar(90);"),
        permitted_msg="an unpublished auto-draft older than the retention window was deleted with its event",
        after_ok=(
            f"    IF EXISTS (SELECT 1 FROM {_SW_SCHEMA}.cs_estruturas WHERE id = v_est)\n"
            f"       OR (SELECT count(*) FROM {_SW_SCHEMA}.cs_estrutura_eventos WHERE estrutura_id = v_est AND tipo = 'rascunho_expirado') <> 1 THEN\n"
            "      RAISE EXCEPTION 'NOC_PROBE:blocked: the stale auto-draft survived or left no content-free event';\n"
            "    END IF;"
        ),
        rationale="EST-5 legal review: an AI draft nobody published within the retention window is third-party-derived text with no curator; it is erased, content-free event left.",
    ),
    GuardProbe(
        id="sw351_perfil_eventos_sem_handle", product="social-wiring", schema=_SW_SCHEMA,
        guard_name="cs_perfil_eventos_no_handle", kind="state_assertion", migrations=(_SW_351_MIGRATION,),
        sql=_state_assertion_probe(
            select_count_sql=(
                "SELECT count(*) FROM information_schema.columns"
                f" WHERE table_schema = '{_SW_SCHEMA}' AND table_name = 'cs_perfil_eventos' AND column_name = 'handle'"
                " INTO v_count;"
            ),
            clean_message="cs_perfil_eventos carries no handle column",
            violation_message_prefix="cs_perfil_eventos still has a handle column -",
        ),
        rationale="Owner decision 2026-11-15 (#1): a purged profile's history must not say who it was.",
    ),
    GuardProbe(
        id="sw351_biblioteca_sem_grant_navegador", product="social-wiring", schema=_SW_SCHEMA,
        guard_name="cs_library_platform_tier", kind="state_assertion", migrations=(_SW_351_MIGRATION,),
        sql=_state_assertion_probe(
            select_count_sql=(
                "SELECT (SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace"
                f" WHERE n.nspname = '{_SW_SCHEMA}' AND c.relname IN ({_SW_351_TABLES})"
                " AND (c.relacl::text LIKE '%authenticated=%' OR c.relacl::text LIKE '%anon=%'))"
                " + (SELECT count(*) FROM pg_policies"
                f" WHERE schemaname = '{_SW_SCHEMA}' AND tablename IN ({_SW_351_TABLES})"
                " AND (roles::text LIKE '%authenticated%' OR roles::text LIKE '%anon%' OR roles::text LIKE '%public%'))"
                " INTO v_count;"
            ),
            clean_message="the platform library tables hold no browser grant and no browser policy",
            violation_message_prefix="browser grant(s) / policies LIVE on the platform library tables -",
        ),
        rationale="The library is Platform IP (tier:platform): the API (service role) is the only door -- a browser grant or policy would let any member read or write the corpus straight through PostgREST.",
    ),
)


# ---------------------------------------------------------------------------
# Registry — social_wiring unified chat, propostas and the flow ledger (migration 352, M3 of
# estruturas-contract.md section 3.3). Self-provisioning like the 350 probes: every probe builds its OWN org / marca /
# profile / Estruturas / conversation / proposta inside the rolled-back transaction, so no prod row is borrowed.
# `statements` is the write under test; the LAST one must be the refused (or sanctioned) one.
# ---------------------------------------------------------------------------

_SW_352_MIGRATION = "352_cs_unified_chat.sql"


def _sw352_probe(
    *, probe_id: str, guard_name: str, statements: str, permitted_msg: str, rationale: str,
    kind: str = "write_refusal", after_ok: str = "", migrations: tuple[str, ...] = (_SW_352_MIGRATION,),
) -> GuardProbe:
    """Probe on a migration-352 guard. ``kind='write_refusal'``: ``statements`` must be refused by ``guard_name`` (a
    constraint / trigger / function name matched against the error text). ``kind='write_allowed'``: ``statements`` is a
    SANCTIONED write -- success is the pass; ``after_ok`` re-checks the resulting state and RAISEs
    ``NOC_PROBE:blocked:`` when it is wrong."""
    fragment_lit = _sql_lit(guard_name)
    pass_branch = (
        f"    RAISE EXCEPTION 'NOC_PROBE:permitted: {_sql_lit(permitted_msg)} - the guard did not fire';"
        if kind == "write_refusal"
        else f"{after_ok}\n    RAISE EXCEPTION 'NOC_PROBE:allowed: {_sql_lit(permitted_msg)}';"
    )
    ok_marker, bad_marker = (
        ("NOC_PROBE:permitted:", "refused") if kind == "write_refusal" else ("NOC_PROBE:allowed:", "blocked")
    )
    return GuardProbe(
        id=probe_id, product="social-wiring", schema=_SW_SCHEMA, guard_name=guard_name, kind=kind,
        migrations=migrations, rationale=rationale,
        sql=_do_block(f"""
DECLARE
  v_org uuid; v_marca uuid; v_perfil uuid; v_est uuid; v_est2 uuid; v_conv uuid; v_msg uuid; v_msg2 uuid; v_prop uuid;
  v_he uuid; v_ev uuid; v_etapa uuid;
BEGIN
  IF to_regclass('{_SW_SCHEMA}.cs_fluxo_eventos') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:pending: {_SW_SCHEMA}.cs_fluxo_eventos does not exist (migration 352 not applied)';
  END IF;
{_probe_own_org_sql('v_org', marca_var='v_marca', marca_slug='noc-probe-chat')}  INSERT INTO {_SW_SCHEMA}.cs_perfis_monitorados (org_id, handle) VALUES (v_org, 'noc.probe.chat') RETURNING id INTO v_perfil;
  INSERT INTO {_SW_SCHEMA}.cs_estruturas (perfil_id, formula_headline, status, origem)
  VALUES (v_perfil, 'noc probe 1', 'rascunho', 'manual') RETURNING id INTO v_est;
  INSERT INTO {_SW_SCHEMA}.cs_estruturas (perfil_id, formula_headline, status, origem)
  VALUES (v_perfil, 'noc probe 2', 'rascunho', 'manual') RETURNING id INTO v_est2;
  INSERT INTO {_SW_SCHEMA}.cs_chat_conversas (org_id, marca_id, user_id, agente, titulo)
  VALUES (v_org, v_marca, gen_random_uuid(), 'unificado', 'noc probe') RETURNING id INTO v_conv;
  INSERT INTO {_SW_SCHEMA}.cs_chat_mensagens (org_id, conversa_id, role, conteudo)
  VALUES (v_org, v_conv, 'assistant', 'noc probe') RETURNING id INTO v_msg;
  INSERT INTO {_SW_SCHEMA}.cs_chat_mensagens (org_id, conversa_id, role, conteudo)
  VALUES (v_org, v_conv, 'assistant', 'noc probe 2') RETURNING id INTO v_msg2;
  INSERT INTO {_SW_SCHEMA}.cs_chat_propostas (org_id, marca_id, conversa_id, mensagem_id, ordem, texto)
  VALUES (v_org, v_marca, v_conv, v_msg, 1, 'noc probe') RETURNING id INTO v_prop;
  INSERT INTO {_SW_SCHEMA}.cs_chat_proposta_estruturas (proposta_id, estrutura_id, ordem, principal)
  VALUES (v_prop, v_est, 1, true);
  INSERT INTO {_SW_SCHEMA}.cs_headlines (org_id, marca_id, texto) VALUES (v_org, v_marca, 'noc probe') RETURNING id INTO v_he;
  INSERT INTO {_SW_SCHEMA}.cs_fluxo_eventos (org_id, marca_id, conversa_id, proposta_id, tipo)
  VALUES (v_org, v_marca, v_conv, v_prop, 'propostas_geradas') RETURNING id INTO v_ev;
  INSERT INTO {_SW_SCHEMA}.pipeline_stages (org_id, pipeline, slug, label, posicao)
  VALUES (v_org, 'esteira', 'noc_probe_chat', 'noc probe', 9999) RETURNING id INTO v_etapa;
  IF v_ev IS NULL OR v_prop IS NULL OR v_est IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: the self-provisioned fixture rows were not created';
  END IF;
  BEGIN
{statements}
{pass_branch}
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE '{ok_marker}%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{fragment_lit}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:{bad_marker}: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
    )


_SW352 = _SW_SCHEMA
_SW352_EVENTO_AUSENTE = (
    f"    IF EXISTS (SELECT 1 FROM {_SW352}.cs_fluxo_eventos WHERE id = v_ev) THEN\n"
    "      RAISE EXCEPTION 'NOC_PROBE:blocked: the ledger row survived the ON DELETE CASCADE of its marca';\n"
    "    END IF;"
)

_SW_352_PROBES: tuple[GuardProbe, ...] = (
    # the flow ledger: append-only
    _sw352_probe(
        probe_id="sw352_fluxo_eventos_update_refused", guard_name="cs_fluxo_eventos_imutavel",
        statements=f"    UPDATE {_SW352}.cs_fluxo_eventos SET tipo = 'fluxo_concluido' WHERE id = v_ev;",
        permitted_msg="a flow event was rewritten",
        rationale="The chat -> roteiro -> card ledger feeds the funnel metrics: a rewritten row falsifies the stage counts.",
    ),
    _sw352_probe(
        probe_id="sw352_fluxo_eventos_delete_refused", guard_name="cs_fluxo_eventos_imutavel",
        statements=f"    DELETE FROM {_SW352}.cs_fluxo_eventos WHERE id = v_ev;",
        permitted_msg="a flow event was deleted",
        rationale="A deleted event silently shortens the funnel; only a DB-driven cascade (marca / org erase) may remove one.",
    ),
    _sw352_probe(
        probe_id="sw352_fluxo_eventos_truncate_refused", guard_name="cs_fluxo_recusa_truncate",
        statements=f"    TRUNCATE {_SW352}.cs_fluxo_eventos;",
        permitted_msg="the flow ledger was truncated",
        rationale="Row triggers never fire on TRUNCATE: without the statement-level refusal the append-only ledger can still be emptied in one statement.",
    ),
    _sw352_probe(
        probe_id="sw352_fluxo_eventos_marca_cascade_allowed", guard_name="cs_fluxo_eventos_imutavel", kind="write_allowed",
        statements=f"    DELETE FROM {_SW352}.marcas WHERE id = v_marca;",
        permitted_msg="deleting the marca cascaded its ledger rows, as it must",
        after_ok=_SW352_EVENTO_AUSENTE,
        rationale="An append-only ledger must not block the ON DELETE CASCADE of its brand (account / org deletion, LGPD erase).",
    ),
    _sw352_probe(
        probe_id="sw352_fluxo_eventos_tipo_valido", guard_name="cs_fluxo_eventos_tipo_check",
        statements=(f"    INSERT INTO {_SW352}.cs_fluxo_eventos (org_id, marca_id, conversa_id, tipo) "
                    "VALUES (v_org, v_marca, v_conv, 'evento_inventado');"),
        permitted_msg="a flow event with an unknown tipo was recorded",
        rationale="The event vocabulary is the metric's vocabulary: an unnamed tipo would be a row no funnel query counts.",
    ),
    # propostas
    _sw352_probe(
        probe_id="sw352_proposta_status_valido", guard_name="cs_chat_propostas_status_check",
        statements=f"    UPDATE {_SW352}.cs_chat_propostas SET status = 'feita' WHERE id = v_prop;",
        permitted_msg="a proposta got an unknown status",
        rationale="A proposta is `proposta` or `escolhida`: the claim/lease conditions branch on it.",
    ),
    _sw352_probe(
        probe_id="sw352_proposta_etapa_valida", guard_name="cs_chat_propostas_fluxo_etapa_check",
        statements=f"    UPDATE {_SW352}.cs_chat_propostas SET fluxo_etapa = 'quase_la' WHERE id = v_prop;",
        permitted_msg="a proposta got an unknown fluxo_etapa",
        rationale="The saga resumes from the last recorded etapa: an unknown value would strand the flow.",
    ),
    _sw352_probe(
        probe_id="sw352_proposta_ordem_unica", guard_name="cs_chat_propostas_mensagem_ordem_uq",
        statements=(f"    INSERT INTO {_SW352}.cs_chat_propostas (org_id, marca_id, conversa_id, mensagem_id, ordem, texto) "
                    "VALUES (v_org, v_marca, v_conv, v_msg, 1, 'noc probe dup');"),
        permitted_msg="two propostas took the same (mensagem, ordem)",
        rationale="A message's headlines are numbered once: a retried save must not duplicate the list the user clicks on.",
    ),
    _sw352_probe(
        probe_id="sw352_proposta_ordem_valida", guard_name="cs_chat_propostas_ordem_check",
        statements=f"    UPDATE {_SW352}.cs_chat_propostas SET ordem = 0 WHERE id = v_prop;",
        permitted_msg="a proposta was numbered below 1",
        rationale="Headlines are numbered from 1 (the list the user clicks on); ordem 0 would be a row the numbered list cannot show.",
    ),
    _sw352_probe(
        probe_id="sw352_proposta_texto_valido", guard_name="cs_chat_propostas_texto_check",
        statements=f"    UPDATE {_SW352}.cs_chat_propostas SET texto = '' WHERE id = v_prop;",
        permitted_msg="a proposta was saved with an empty headline",
        rationale="The proposta's text becomes the saved headline (1..1000 chars): an empty one would be refused at the click, after the user saw it.",
    ),
    _sw352_probe(
        probe_id="sw352_proposta_estrutura_max_tres", guard_name="cs_chat_proposta_estruturas_ordem_check",
        statements=(f"    INSERT INTO {_SW352}.cs_chat_proposta_estruturas (proposta_id, estrutura_id, ordem) "
                    "VALUES (v_prop, v_est2, 4);"),
        permitted_msg="a proposta cited a 4th Estrutura",
        rationale="A headline mixes at most three Estruturas (contract 3.3); the server-side parser caps it and the table backs it up.",
    ),
    _sw352_probe(
        probe_id="sw352_proposta_uma_principal", guard_name="cs_chat_proposta_estruturas_principal_uq",
        statements=(f"    INSERT INTO {_SW352}.cs_chat_proposta_estruturas (proposta_id, estrutura_id, ordem, principal) "
                    "VALUES (v_prop, v_est2, 2, true);"),
        permitted_msg="a proposta had two principal Estruturas",
        rationale="The principal Estrutura decides the roteiro's formato: exactly one per proposta.",
    ),
    _sw352_probe(
        probe_id="sw352_proposta_estrutura_slot_unico", guard_name="cs_chat_proposta_estruturas_ordem_uq",
        statements=(f"    INSERT INTO {_SW352}.cs_chat_proposta_estruturas (proposta_id, estrutura_id, ordem) "
                    "VALUES (v_prop, v_est2, 1);"),
        permitted_msg="two Estruturas shared one slot of a proposta",
        rationale="The citation order is the attribution order: one Estrutura per slot.",
    ),
    # the headline / message links
    _sw352_probe(
        probe_id="sw352_headline_proposta_unica", guard_name="cs_headlines_conversa_proposta_uq",
        statements=(f"    INSERT INTO {_SW352}.cs_headlines (org_id, marca_id, texto, conversa_id, proposta_id) "
                    "VALUES (v_org, v_marca, 'noc probe a', v_conv, v_prop);\n"
                    f"    INSERT INTO {_SW352}.cs_headlines (org_id, marca_id, texto, conversa_id, proposta_id) "
                    "VALUES (v_org, v_marca, 'noc probe b', v_conv, v_prop);"),
        permitted_msg="one proposta was saved as two headlines",
        rationale="A double click or a retried save of the same proposta is a lookup, never a second headline.",
    ),
    _sw352_probe(
        probe_id="sw352_mensagem_proposta_unica", guard_name="cs_chat_mensagens_proposta_uq",
        statements=(f"    INSERT INTO {_SW352}.cs_chat_mensagens (org_id, conversa_id, role, conteudo, tipo, proposta_id) "
                    "VALUES (v_org, v_conv, 'assistant', 'Criei', 'roteiro_gerado', v_prop);\n"
                    f"    INSERT INTO {_SW352}.cs_chat_mensagens (org_id, conversa_id, role, conteudo, tipo, proposta_id) "
                    "VALUES (v_org, v_conv, 'assistant', 'Criei', 'roteiro_gerado', v_prop);"),
        permitted_msg="the roteiro_gerado message was inserted twice for one proposta",
        rationale="The finalizer and a resumed click both reach the last step: the message must appear exactly once.",
    ),
    _sw352_probe(
        probe_id="sw352_mensagem_tipo_valido", guard_name="cs_chat_mensagens_tipo_check",
        statements=(f"    INSERT INTO {_SW352}.cs_chat_mensagens (org_id, conversa_id, role, conteudo, tipo) "
                    "VALUES (v_org, v_conv, 'assistant', 'x', 'outro');"),
        permitted_msg="a chat message got an unknown tipo",
        rationale="The FE renders by tipo (texto vs roteiro_gerado): an unknown value is a message nothing can draw.",
    ),
    # the widened CHECKs on the existing tables
    _sw352_probe(
        probe_id="sw352_conversa_agente_valido", guard_name="cs_chat_conversas_agente_check",
        statements=(f"    INSERT INTO {_SW352}.cs_chat_conversas (org_id, marca_id, user_id, agente, titulo) "
                    "VALUES (v_org, v_marca, gen_random_uuid(), 'outro', 'noc probe');"),
        permitted_msg="a conversation got an unknown agente",
        rationale="The vocabulary is headline | roteiro (legacy rows) | unificado; anything else is a write by code that predates the contract.",
    ),
    _sw352_probe(
        probe_id="sw352_conversa_agente_unificado_allowed", guard_name="cs_chat_conversas_agente_check", kind="write_allowed",
        statements=(f"    INSERT INTO {_SW352}.cs_chat_conversas (org_id, marca_id, user_id, agente, titulo) "
                    "VALUES (v_org, v_marca, gen_random_uuid(), 'unificado', 'noc probe');"),
        permitted_msg="a unified conversation was created, as it must",
        rationale="The N code writes `unificado`; the widened CHECK must accept it (and keep the legacy values the N-1 image writes).",
    ),
    _sw352_probe(
        probe_id="sw352_roteiro_formato_valido", guard_name="cs_roteiros_formato_check",
        statements=(f"    INSERT INTO {_SW352}.cs_roteiros (org_id, marca_id, nome, headline_texto, formato) "
                    "VALUES (v_org, v_marca, 'noc probe', 'noc probe', 'short');"),
        permitted_msg="a roteiro got an unknown formato",
        rationale="reels | carrossel | stories | post is the roteiro's grammar selector: an unknown value has no prompt.",
    ),
    _sw352_probe(
        probe_id="sw352_roteiro_formato_carrossel_allowed", guard_name="cs_roteiros_formato_check", kind="write_allowed",
        statements=(f"    INSERT INTO {_SW352}.cs_roteiros (org_id, marca_id, nome, headline_texto, formato) "
                    "VALUES (v_org, v_marca, 'noc probe', 'noc probe', 'carrossel');"),
        permitted_msg="a carrossel roteiro was created, as it must",
        rationale="All four formatos are supported (owner decision): the CHECK must accept each.",
    ),
    _sw352_probe(
        probe_id="sw352_posts_formato_valido", guard_name="cs_posts_formato_check",
        statements=(f"    INSERT INTO {_SW352}.cs_posts (org_id, marca_id, titulo, etapa_id, formato) "
                    "VALUES (v_org, v_marca, 'noc probe', v_etapa, 'video_longo');"),
        permitted_msg="a card got a formato outside reel|carrossel|story|feed",
        rationale="The card's formato is S1's vocabulary; the relaxed CHECK must still refuse everything else.",
    ),
    _sw352_probe(
        probe_id="sw352_posts_formato_carrossel_allowed", guard_name="cs_posts_formato_check", kind="write_allowed",
        statements=(f"    INSERT INTO {_SW352}.cs_posts (org_id, marca_id, titulo, etapa_id, formato) "
                    "VALUES (v_org, v_marca, 'noc probe', v_etapa, 'carrossel');"),
        permitted_msg="a carrossel card was created, as it must",
        rationale="The auto-card carries the roteiro's truthful formato (M3 relaxed the CHECK from reel only).",
    ),
)



# ---------------------------------------------------------------------------
# Registry — social_wiring roteiro-first in the unified chat (migration 358, M6 of estruturas-contract.md section 16.2).
# Same self-provisioned fixture as the 352 probes (one headline proposta `v_prop`); gated on 358 being applied.
# ---------------------------------------------------------------------------

_SW_358_MIGRATION = "358_cs_roteiro_primeiro.sql"


def _sw358_probe(**kw: Any) -> GuardProbe:
    return _sw352_probe(migrations=(_SW_358_MIGRATION,), **kw)


_SW_358_PROBES: tuple[GuardProbe, ...] = (
    _sw358_probe(
        probe_id="sw358_proposta_tipo_valido", guard_name="cs_chat_propostas_tipo_check",
        statements=f"    UPDATE {_SW352}.cs_chat_propostas SET tipo = 'outro' WHERE id = v_prop;",
        permitted_msg="a proposta got an unknown tipo",
        rationale="The proposta's tipo decides the escolher saga (headline-first vs roteiro-first): an unknown value has no saga.",
    ),
    _sw358_probe(
        probe_id="sw358_proposta_roteiro_exige_titulo_e_formato", guard_name="cs_chat_propostas_tipo_campos_check",
        statements=f"    UPDATE {_SW352}.cs_chat_propostas SET tipo = 'roteiro' WHERE id = v_prop;",
        permitted_msg="a roteiro proposta was saved without its titulo/formato",
        rationale="Saving a roteiro needs its name (titulo) and its grammar (formato): without them the click cannot save it.",
    ),
    _sw358_probe(
        probe_id="sw358_proposta_headline_sem_titulo", guard_name="cs_chat_propostas_tipo_campos_check",
        statements=f"    UPDATE {_SW352}.cs_chat_propostas SET titulo = 'T', formato = 'reels' WHERE id = v_prop;",
        permitted_msg="a headline proposta carried a roteiro titulo/formato",
        rationale="titulo/formato mark a roteiro: on a headline they would make the two directions indistinguishable in the metrics.",
    ),
    _sw358_probe(
        probe_id="sw358_proposta_titulo_valido", guard_name="cs_chat_propostas_titulo_check",
        statements=(f"    UPDATE {_SW352}.cs_chat_propostas SET tipo = 'roteiro', titulo = repeat('t', 121), "
                    "formato = 'reels' WHERE id = v_prop;"),
        permitted_msg="a roteiro title over 120 chars was stored",
        rationale="The title becomes the roteiro's nome and the card's label: the parser refuses (never cuts) a longer one, the table backs it up.",
    ),
    _sw358_probe(
        probe_id="sw358_proposta_formato_valido", guard_name="cs_chat_propostas_formato_check",
        statements=(f"    UPDATE {_SW352}.cs_chat_propostas SET tipo = 'roteiro', titulo = 'T', formato = 'short' "
                    "WHERE id = v_prop;"),
        permitted_msg="a roteiro proposta got an unknown formato",
        rationale="reels | carrossel | stories | post is the script's grammar and the card's formato: an unknown one has neither.",
    ),
    _sw358_probe(
        probe_id="sw358_proposta_headline_texto_max_1000", guard_name="cs_chat_propostas_texto_check",
        statements=f"    UPDATE {_SW352}.cs_chat_propostas SET texto = repeat('h', 1001) WHERE id = v_prop;",
        permitted_msg="a headline proposta over 1000 chars was stored",
        rationale="Widening texto for scripts must not widen it for headlines: the headline is saved to cs_headlines (<= 1000).",
    ),
    _sw358_probe(
        probe_id="sw358_proposta_roteiro_longo_allowed", guard_name="cs_chat_propostas_texto_check", kind="write_allowed",
        statements=(f"    UPDATE {_SW352}.cs_chat_propostas SET tipo = 'roteiro', titulo = 'T', formato = 'carrossel', "
                    "texto = repeat('r', 5000), fluxo_etapa = 'roteiro_salvo' WHERE id = v_prop;"),
        permitted_msg="a long carrossel script with etapa roteiro_salvo was stored, as it must",
        rationale="A complete carrossel script runs past 1000 chars and the roteiro-first saga records roteiro_salvo: both must be accepted.",
    ),
    _sw358_probe(
        probe_id="sw358_fluxo_eventos_roteiro_primeiro_allowed", guard_name="cs_fluxo_eventos_tipo_check", kind="write_allowed",
        statements=(f"    INSERT INTO {_SW352}.cs_fluxo_eventos (org_id, marca_id, conversa_id, tipo) VALUES "
                    "(v_org, v_marca, v_conv, 'roteiro_salvo'), (v_org, v_marca, v_conv, 'headline_gerando'), "
                    "(v_org, v_marca, v_conv, 'headline_gerada'), (v_org, v_marca, v_conv, 'headline_falhou'), "
                    "(v_org, v_marca, v_conv, 'roteiro_invalido');"),
        permitted_msg="the roteiro-first event vocabulary was recorded, as it must",
        rationale="Time-to-card and headline-failure rate per direction are counted from these five tipos.",
    ),
    _sw358_probe(
        probe_id="sw358_headline_modo_valido", guard_name="cs_headlines_modo_check",
        statements=(f"    INSERT INTO {_SW352}.cs_headlines (org_id, marca_id, texto, modo) "
                    "VALUES (v_org, v_marca, 'noc probe', 'inventado');"),
        permitted_msg="a headline got an unknown modo",
        rationale="modo says how a headline was born (manual | automatico | do_roteiro); an unknown one is unattributable.",
    ),
    _sw358_probe(
        probe_id="sw358_headline_modo_do_roteiro_allowed", guard_name="cs_headlines_modo_check", kind="write_allowed",
        statements=(f"    INSERT INTO {_SW352}.cs_headlines (org_id, marca_id, texto, modo) "
                    "VALUES (v_org, v_marca, 'noc probe', 'do_roteiro');"),
        permitted_msg="a headline generated from a roteiro was stored, as it must",
        rationale="The roteiro-first saga saves its generated headline with modo do_roteiro.",
    ),
    _sw358_probe(
        probe_id="sw358_roteiro_proposta_unica", guard_name="cs_roteiros_conversa_proposta_uq",
        statements=(f"    INSERT INTO {_SW352}.cs_roteiros (org_id, marca_id, nome, headline_texto, conversa_id, proposta_id) "
                    "VALUES (v_org, v_marca, 'noc probe a', 'noc probe', v_conv, v_prop);\n"
                    f"    INSERT INTO {_SW352}.cs_roteiros (org_id, marca_id, nome, headline_texto, conversa_id, proposta_id) "
                    "VALUES (v_org, v_marca, 'noc probe b', 'noc probe', v_conv, v_prop);"),
        permitted_msg="one roteiro proposta was saved as two roteiros",
        rationale="A double click or a retried save of the same roteiro proposta is a lookup, never a second roteiro.",
    ),
)


# ---------------------------------------------------------------------------
# Registry — social_wiring chat proposta publicacoes (migration 367, criacao-pipeline-contract.md 2.3, slice S9).
# Same self-provisioned fixture as the 352 probes (one headline proposta `v_prop`); gated on 367 being applied.
# ---------------------------------------------------------------------------

_SW_367_MIGRATION = "367_cs_chat_proposta_publicacoes.sql"
_SW367_TABLE = f"{_SW352}.cs_chat_proposta_publicacoes"
_SW367_TAGS = "ARRAY['#a', '#b', '#c', '#d', '#e']"


def _sw367_insert(**override: str) -> str:
    """One publicacao INSERT for the fixture proposta; ``override`` replaces a column's value (the rest is valid)."""
    cols = {
        "legenda": "'noc probe'", "hashtags": _SW367_TAGS, "cta_objetivo": "'alcance'",
        **override,
    }
    return (f"    INSERT INTO {_SW367_TABLE} (proposta_id, org_id, marca_id, numero, {', '.join(cols)}) "
            f"VALUES (v_prop, v_org, v_marca, 1, {', '.join(cols.values())});")


def _sw367_probe(**kw: Any) -> GuardProbe:
    return _sw352_probe(migrations=(_SW_367_MIGRATION,), **kw)


_SW_367_PROBES: tuple[GuardProbe, ...] = (
    _sw367_probe(
        probe_id="sw367_publicacao_legenda_valida", guard_name="cs_chat_proposta_publicacoes_legenda_check",
        statements=_sw367_insert(legenda="''"),
        permitted_msg="a publicacao with an empty legenda was stored",
        rationale="The card's caption comes from this row: an empty one would put an empty caption on the card.",
    ),
    _sw367_probe(
        probe_id="sw367_publicacao_hashtags_exatas", guard_name="cs_chat_proposta_publicacoes_hashtags_check",
        statements=_sw367_insert(hashtags="ARRAY['#a']"),
        permitted_msg="a publicacao without exactly five hashtags was stored",
        rationale="The contract writes exactly five hashtags per post (the card column allows up to five): the measure of the generator.",
    ),
    _sw367_probe(
        probe_id="sw367_publicacao_comentario_max", guard_name="cs_chat_proposta_publicacoes_comentario_check",
        statements=_sw367_insert(primeiro_comentario="repeat('c', 2201)"),
        permitted_msg="a first comment over 2200 chars was stored",
        rationale="The text is copied onto cs_posts.primeiro_comentario, whose own CHECK is 2200: refuse it here, not at the card.",
    ),
    _sw367_probe(
        probe_id="sw367_publicacao_cta_objetivo_valido", guard_name="cs_chat_proposta_publicacoes_cta_objetivo_check",
        statements=_sw367_insert(cta_objetivo="'inventado'"),
        permitted_msg="a publicacao got an unknown CTA objective",
        rationale="The CTA objective mix is a metric: an unknown value is uncountable.",
    ),
    _sw367_probe(
        probe_id="sw367_publicacao_fontes_array", guard_name="cs_chat_proposta_publicacoes_fontes_check",
        statements=_sw367_insert(fontes="'{}'::jsonb"),
        permitted_msg="a publicacao got a non-array fontes",
        rationale="fontes is a list of {url|afirmacao, verificada}: an object would break every reader.",
    ),
    _sw367_probe(
        probe_id="sw367_publicacao_valida_allowed", guard_name="cs_chat_proposta_publicacoes_hashtags_check", kind="write_allowed",
        statements=_sw367_insert(),
        permitted_msg="a valid publicacao (five hashtags, known objective) was stored, as it must",
        rationale="The Diretor's reply is stored per option through exactly this shape.",
    ),
    _sw367_probe(
        probe_id="sw367_fluxo_eventos_publicacao_allowed", guard_name="cs_fluxo_eventos_tipo_check", kind="write_allowed",
        statements=(f"    INSERT INTO {_SW352}.cs_fluxo_eventos (org_id, marca_id, conversa_id, tipo) VALUES "
                    "(v_org, v_marca, v_conv, 'opcoes_selecionadas'), (v_org, v_marca, v_conv, 'publicacao_gerada'), "
                    "(v_org, v_marca, v_conv, 'publicacao_invalida'), (v_org, v_marca, v_conv, 'publicacao_falhou');"),
        permitted_msg="the multi-select / publicacao event vocabulary was recorded, as it must",
        rationale="Batch size, publicacao coverage and apply-failure rate are counted from these four tipos.",
    ),
)


# ---------------------------------------------------------------------------
# Registry — social_wiring CoreStudio chat hardening (migration 370, 2026-11-19): the `mensagem_enviada` ledger row every
# user chat message writes in the same INSERT (the daily cap's source, survives conversation deletion), its one-per-
# message index, the widened tipo vocabulary and `cs_chat_proposta_salvar_roteiro` writing `cs_roteiros.estrutura_ids`.
# Same self-provisioned fixture as the 352 probes; gated on 370 being applied.
# ---------------------------------------------------------------------------

_SW_370_MIGRATION = "370_cs_chat_hardening.sql"
_SW370_USER = f"(SELECT user_id FROM {_SW352}.cs_chat_conversas WHERE id = v_conv)"


def _sw370_probe(**kw: Any) -> GuardProbe:
    return _sw352_probe(migrations=(_SW_370_MIGRATION,), **kw)


_SW_370_PROBES: tuple[GuardProbe, ...] = (
    _sw370_probe(
        probe_id="sw370_mensagem_enviada_registrada", guard_name="cs_chat_mensagem_enviada", kind="write_allowed",
        statements=(f"    INSERT INTO {_SW352}.cs_chat_mensagens (org_id, conversa_id, role, conteudo) "
                    "VALUES (v_org, v_conv, 'user', 'noc probe pedido') RETURNING id INTO v_he;"),
        permitted_msg="a user chat message recorded exactly one mensagem_enviada ledger row, as it must",
        after_ok=(
            f"    IF (SELECT count(*) FROM {_SW352}.cs_fluxo_eventos WHERE tipo = 'mensagem_enviada' AND mensagem_id = v_he\n"
            f"          AND org_id = v_org AND conversa_id = v_conv AND ator_id = {_SW370_USER}) <> 1 THEN\n"
            "      RAISE EXCEPTION 'NOC_PROBE:blocked: the user message left no (or more than one) mensagem_enviada row';\n"
            "    END IF;"
        ),
        rationale="The daily chat cap counts this ledger row, not cs_chat_mensagens: a conversation delete hard-deletes the "
                  "messages and used to reset the cap (agents-security audit 2026-11-19).",
    ),
    _sw370_probe(
        probe_id="sw370_mensagem_enviada_uma_por_mensagem", guard_name="cs_fluxo_eventos_mensagem_enviada_uq",
        statements=(f"    INSERT INTO {_SW352}.cs_chat_mensagens (org_id, conversa_id, role, conteudo) "
                    "VALUES (v_org, v_conv, 'user', 'noc probe pedido') RETURNING id INTO v_he;\n"
                    f"    INSERT INTO {_SW352}.cs_fluxo_eventos (org_id, marca_id, conversa_id, mensagem_id, tipo) "
                    "VALUES (v_org, v_marca, v_conv, v_he, 'mensagem_enviada');"),
        permitted_msg="a second mensagem_enviada row for the same message was stored",
        rationale="One ledger row per sent message: a duplicate would double-count the cap and the messages-sent metric.",
    ),
    _sw370_probe(
        probe_id="sw370_fluxo_eventos_tipos_allowed", guard_name="cs_fluxo_eventos_tipo_check", kind="write_allowed",
        statements=(f"    INSERT INTO {_SW352}.cs_fluxo_eventos (org_id, marca_id, conversa_id, tipo, contagem) VALUES "
                    "(v_org, v_marca, v_conv, 'headline_invalida', 2), (v_org, v_marca, v_conv, 'publicacao_invalida', 1);"),
        permitted_msg="headline_invalida (and the 367 vocabulary) was recorded, as it must",
        rationale="The unsafe-headline rate per reply is counted from headline_invalida; 370 restates the 367 list whole.",
    ),
    _sw370_probe(
        probe_id="sw370_salvar_roteiro_grava_estruturas", guard_name="cs_chat_proposta_salvar_roteiro", kind="write_allowed",
        statements=(f"    INSERT INTO {_SW352}.cs_chat_propostas (org_id, marca_id, conversa_id, mensagem_id, ordem, texto, tipo, titulo, formato)\n"
                    "    VALUES (v_org, v_marca, v_conv, v_msg2, 1, 'Fala um.', 'roteiro', 'noc probe', 'reels') RETURNING id INTO v_he;\n"
                    f"    INSERT INTO {_SW352}.cs_chat_proposta_estruturas (proposta_id, estrutura_id, ordem, principal)\n"
                    "    VALUES (v_he, v_est2, 2, false), (v_he, v_est, 1, true);\n"
                    f"    PERFORM {_SW352}.cs_chat_proposta_reivindicar(v_he, v_org, v_conv, {_SW370_USER}, 60);\n"
                    f"    PERFORM {_SW352}.cs_chat_proposta_salvar_roteiro(v_he, v_org, {_SW370_USER});"),
        permitted_msg="the roteiro saved from a roteiro proposta records its cited Estruturas, principal first",
        after_ok=(
            f"    IF (SELECT estrutura_ids FROM {_SW352}.cs_roteiros WHERE proposta_id = v_he) IS DISTINCT FROM ARRAY[v_est, v_est2] THEN\n"
            "      RAISE EXCEPTION 'NOC_PROBE:blocked: cs_roteiros.estrutura_ids is not the cited Estruturas (principal first)';\n"
            "    END IF;"
        ),
        rationale="EST-RO 6.7: roteiros per Estrutura is counted from cs_roteiros.estrutura_ids; prod saved {} on the "
                  "roteiro-first path (2026-11-19).",
    ),
)


# ---------------------------------------------------------------------------
# Registry — social_wiring.imovel_video_youtube + the widened imovel_historico.acao (371).
# ---------------------------------------------------------------------------

_SW_371_MIGRATION = "371_imovel_video_youtube.sql"
_T_IMOVEL_VIDEO_YOUTUBE = f"{_SW_SCHEMA}.imovel_video_youtube"


def _sw371_video_ins(video_id: str, origem: str) -> str:
    return (f"    INSERT INTO {_T_IMOVEL_VIDEO_YOUTUBE} (org_id, codigo, youtube_video_id, origem)\n"
            f"    VALUES (v_org, v_codigo, {video_id}, {origem});")


_SW_371_PROBES: tuple[GuardProbe, ...] = (
    _sw_junction_probe(
        probe_id="imovel_video_youtube.id_formato",
        guard_name="imovel_video_youtube_id_check",
        migration=_SW_371_MIGRATION,
        rationale="youtube_url is generated from the id and embedded on the property page: a non-11-char id is a broken link.",
        fixtures=("registry",),
        ops_sql=_sw371_video_ins("'id-curto'", "'manual'"),
        sqlstate_condition=_CHECK,
        what="an imovel_video_youtube row with a malformed video id",
        tabelas=(_T_IMOVEL_VIDEO_YOUTUBE,),
    ),
    _sw_junction_probe(
        probe_id="imovel_video_youtube.origem_valores",
        guard_name="imovel_video_youtube_origem_check",
        migration=_SW_371_MIGRATION,
        rationale="origem decides the Vista write-back (never echo a value that came from Vista): an unknown origem has no rule.",
        fixtures=("registry",),
        ops_sql=_sw371_video_ins("'dQw4w9WgXcQ'", "'outra'"),
        sqlstate_condition=_CHECK,
        what="an imovel_video_youtube row with an unknown origem",
        tabelas=(_T_IMOVEL_VIDEO_YOUTUBE,),
    ),
    _sw_junction_probe(
        probe_id="imovel_historico.acao_valores",
        guard_name="imovel_historico_acao_check",
        migration=_SW_371_MIGRATION,
        rationale="The imóvel action register is read by kind from acao: an unknown action would vanish from the timeline.",
        fixtures=("registry",),
        ops_sql=(f"    INSERT INTO {_T_IMOVEL_HISTORICO} (org_id, codigo_canonical, origem, acao)\n"
                 "    VALUES (v_org, v_codigo, 'sistema', 'acao_inexistente');"),
        sqlstate_condition=_CHECK,
        what="an imovel_historico row with an unknown acao",
        tabelas=(_T_IMOVEL_HISTORICO,),
    ),
)


# ---------------------------------------------------------------------------
# Registry — social_wiring per-org daily generation limits (migration 361, geracao-contract.md §9.4.1). The
# append-only change log `cs_limite_geracao_eventos` (who / old / new per limit change). Self-provisioning: each probe
# builds its OWN org and one `limite_definido` row inside the rolled-back transaction.
# ---------------------------------------------------------------------------

_SW_361_MIGRATION = "361_cs_limites_geracao.sql"


def _sw361_probe(
    *, probe_id: str, guard_name: str, statements: str, permitted_msg: str, rationale: str,
    kind: str = "write_refusal", after_ok: str = "",
) -> GuardProbe:
    """Probe on a migration-361 guard; same contract as ``_sw352_probe`` (``write_refusal`` / ``write_allowed``)."""
    fragment_lit = _sql_lit(guard_name)
    pass_branch = (
        f"    RAISE EXCEPTION 'NOC_PROBE:permitted: {_sql_lit(permitted_msg)} - the guard did not fire';"
        if kind == "write_refusal"
        else f"{after_ok}\n    RAISE EXCEPTION 'NOC_PROBE:allowed: {_sql_lit(permitted_msg)}';"
    )
    ok_marker, bad_marker = (
        ("NOC_PROBE:permitted:", "refused") if kind == "write_refusal" else ("NOC_PROBE:allowed:", "blocked")
    )
    return GuardProbe(
        id=probe_id, product="social-wiring", schema=_SW_SCHEMA, guard_name=guard_name, kind=kind,
        migrations=(_SW_361_MIGRATION,), rationale=rationale,
        sql=_do_block(f"""
DECLARE
  v_org uuid; v_ev uuid;
BEGIN
  IF to_regclass('{_SW_SCHEMA}.cs_limite_geracao_eventos') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:pending: {_SW_SCHEMA}.cs_limite_geracao_eventos does not exist (migration 361 not applied)';
  END IF;
{_probe_own_org_sql('v_org')}  INSERT INTO {_SW_SCHEMA}.cs_limite_geracao_eventos (org_id, chave, evento, valor_anterior, valor_novo)
  VALUES (v_org, 'roteiros_dia_usuario', 'limite_definido', NULL, 50) RETURNING id INTO v_ev;
  IF v_ev IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: the self-provisioned fixture rows were not created';
  END IF;
  BEGIN
{statements}
{pass_branch}
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE '{ok_marker}%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{fragment_lit}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:{bad_marker}: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
    )


_SW361_INS = f"    INSERT INTO {_SW_SCHEMA}.cs_limite_geracao_eventos (org_id, chave, evento, valor_anterior, valor_novo) VALUES "

_SW_361_PROBES: tuple[GuardProbe, ...] = (
    _sw361_probe(
        probe_id="sw361_limite_eventos_update_refused", guard_name="cs_limite_geracao_eventos_imutavel",
        statements=f"    UPDATE {_SW_SCHEMA}.cs_limite_geracao_eventos SET valor_novo = 1 WHERE id = v_ev;",
        permitted_msg="a limit change was rewritten",
        rationale="The change log answers who raised which limit, from what to what: a rewritten row falsifies it.",
    ),
    _sw361_probe(
        probe_id="sw361_limite_eventos_delete_refused", guard_name="cs_limite_geracao_eventos_imutavel",
        statements=f"    DELETE FROM {_SW_SCHEMA}.cs_limite_geracao_eventos WHERE id = v_ev;",
        permitted_msg="a limit change was deleted",
        rationale="A deleted change hides a raise; only the org's ON DELETE CASCADE may remove one.",
    ),
    _sw361_probe(
        probe_id="sw361_limite_eventos_truncate_refused", guard_name="cs_limite_geracao_recusa_truncate",
        statements=f"    TRUNCATE {_SW_SCHEMA}.cs_limite_geracao_eventos;",
        permitted_msg="the limit change log was truncated",
        rationale="Row triggers never fire on TRUNCATE: the statement-level refusal keeps the log append-only.",
    ),
    _sw361_probe(
        probe_id="sw361_limite_eventos_org_cascade_allowed", guard_name="cs_limite_geracao_eventos_imutavel",
        kind="write_allowed",
        statements="    DELETE FROM public.organizations WHERE id = v_org;",
        permitted_msg="deleting the org cascaded its limit change log, as it must",
        after_ok=(f"    IF EXISTS (SELECT 1 FROM {_SW_SCHEMA}.cs_limite_geracao_eventos WHERE id = v_ev) THEN\n"
                  "      RAISE EXCEPTION 'NOC_PROBE:blocked: the change row survived the ON DELETE CASCADE of its org';\n"
                  "    END IF;"),
        rationale="An append-only log must not block the org's erase (account deletion, LGPD).",
    ),
    _sw361_probe(
        probe_id="sw361_limite_eventos_chave_valida", guard_name="cs_limite_geracao_eventos_chave_check",
        statements=_SW361_INS + "(v_org, 'limite_inventado', 'limite_definido', NULL, 5);",
        permitted_msg="a change to an unknown limit was recorded",
        rationale="The key vocabulary is the resolver's (limites_geracao.LIMITES): any other key is a row no metric reads.",
    ),
    _sw361_probe(
        probe_id="sw361_limite_eventos_evento_valido", guard_name="cs_limite_geracao_eventos_evento_check",
        statements=_SW361_INS + "(v_org, 'roteiros_dia_usuario', 'limite_apagado', NULL, 5);",
        permitted_msg="a limit change with an unknown evento was recorded",
        rationale="A change is limite_definido or limite_restaurado; the metrics branch on it.",
    ),
    _sw361_probe(
        probe_id="sw361_limite_eventos_valor_positivo", guard_name="cs_limite_geracao_eventos_valor_novo_check",
        statements=_SW361_INS + "(v_org, 'roteiros_dia_usuario', 'limite_definido', 50, 0);",
        permitted_msg="a limit of zero was recorded",
        rationale="A daily limit is a finite integer >= 1: zero would read as 'blocked' or 'unlimited' depending on the reader.",
    ),
    _sw361_probe(
        probe_id="sw361_limite_eventos_forma_restaurado", guard_name="cs_limite_geracao_eventos_forma_check",
        statements=_SW361_INS + "(v_org, 'roteiros_dia_usuario', 'limite_restaurado', 50, 30);",
        permitted_msg="a restore carried a new value",
        rationale="A restore drops the org's own value (valor_novo NULL); a definido always carries one.",
    ),
)


# ---------------------------------------------------------------------------
# Registry — social_wiring criação pipeline (migrations 362-366, criacao-pipeline-contract.md section 2). Self-provisioning
# like the 352 probes: every probe builds its OWN org / marca / stage / post (and, for the ledger probes, one step through
# the real RPC) inside the rolled-back transaction. `statements` is the write under test; the LAST one must be refused.
# The ledger's CHECK probes switch the writer GUC on first, so the CHECK (not the append-only guard) is what answers.
# ---------------------------------------------------------------------------

_SW_362_MIGRATION = "362_cs_criacao_posts.sql"
_SW_363_MIGRATION = "363_cs_criacao_jobs.sql"
_SW_365_MIGRATION = "365_cs_consentimentos_voz.sql"
_SW_385_MIGRATION = "385_cs_criacao_jobs_fx_null_safe.sql"
_SW_366_MIGRATION = "366_cs_criacao_cotas.sql"
_SW362 = _SW_SCHEMA
_SW363_GUC_ON = "    PERFORM set_config('social_wiring.cs_criacao_jobs_registrar', 'on', true);\n"


def _sw365_insert(*, pessoa: str = "'Pessoa'", vendor: str = "'elevenlabs'", voice: str = "'v1'", doc: str = "'sw/doc.pdf'",
                  sha: str = "repeat('a', 64)", escopo: str = "'clone_voz'", cols: str = "", vals: str = "") -> str:
    return (
        f"    INSERT INTO {_SW362}.cs_consentimentos_voz "
        f"(org_id, marca_id, pessoa_nome, vendor, voice_id, documento_path, documento_sha256, escopo{cols}) "
        f"VALUES (v_org, v_marca, {pessoa}, {vendor}, {voice}, {doc}, {sha}, {escopo}{vals});"
    )


def _sw362_probe(
    *, probe_id: str, guard_name: str, statements: str, permitted_msg: str, rationale: str,
    migration: str = _SW_362_MIGRATION, with_job: bool = False,
) -> GuardProbe:
    """Write-refusal probe on a 362-366 guard (constraint / trigger-function name matched against the error text).
    Fixture: v_org, v_marca, v_etapa, v_post; ``with_job`` adds v_job, a pendente ledger step created through the real RPC."""
    fragment_lit = _sql_lit(guard_name)
    job_setup = (
        f"  PERFORM {_SW362}.cs_criacao_passo_registrar(v_org, v_post, 1, 'tts', 'pendente', '{{}}'::jsonb);\n"
        f"  SELECT id INTO v_job FROM {_SW362}.cs_criacao_jobs WHERE post_id = v_post AND passo = 'tts';\n"
        if with_job else ""
    )
    migrations = (_SW_362_MIGRATION,) if migration == _SW_362_MIGRATION else (_SW_362_MIGRATION, migration)
    return GuardProbe(
        id=probe_id, product="social-wiring", schema=_SW_SCHEMA, guard_name=guard_name, kind="write_refusal",
        migrations=migrations, rationale=rationale,
        sql=_do_block(f"""
DECLARE
  v_org uuid; v_marca uuid; v_etapa uuid; v_post uuid; v_job uuid;
BEGIN
  IF to_regclass('{_SW362}.cs_posts') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:pending: {_SW362}.cs_posts does not exist';
  END IF;
{_probe_own_org_sql('v_org', marca_var='v_marca', marca_slug='noc-probe-criacao')}  INSERT INTO {_SW362}.pipeline_stages (org_id, pipeline, slug, label, posicao)
  VALUES (v_org, 'esteira', 'noc_probe_criacao', 'noc probe', 9999) RETURNING id INTO v_etapa;
  INSERT INTO {_SW362}.cs_posts (org_id, marca_id, titulo, etapa_id) VALUES (v_org, v_marca, 'noc probe', v_etapa) RETURNING id INTO v_post;
{job_setup}  IF v_post IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: the self-provisioned fixture rows were not created';
  END IF;
  BEGIN
{statements}
    RAISE EXCEPTION 'NOC_PROBE:permitted: {_sql_lit(permitted_msg)} - the guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{fragment_lit}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
    )


def _sw362_post(probe_id: str, guard_name: str, set_clause: str, permitted_msg: str, rationale: str) -> GuardProbe:
    return _sw362_probe(
        probe_id=probe_id, guard_name=guard_name, permitted_msg=permitted_msg, rationale=rationale,
        statements=f"    UPDATE {_SW362}.cs_posts SET {set_clause} WHERE id = v_post;",
    )


def _sw363_job(probe_id: str, guard_name: str, set_clause: str, permitted_msg: str, rationale: str,
               migration: str = _SW_363_MIGRATION) -> GuardProbe:
    return _sw362_probe(
        probe_id=probe_id, guard_name=guard_name, permitted_msg=permitted_msg, rationale=rationale,
        migration=migration, with_job=True,
        statements=_SW363_GUC_ON + f"    UPDATE {_SW362}.cs_criacao_jobs SET {set_clause} WHERE id = v_job;",
    )


def _sw365_consent(probe_id: str, guard_name: str, permitted_msg: str, rationale: str, **kw: str) -> GuardProbe:
    return _sw362_probe(
        probe_id=probe_id, guard_name=guard_name, permitted_msg=permitted_msg, rationale=rationale,
        migration=_SW_365_MIGRATION, statements=_sw365_insert(**kw),
    )


_SW_362_PROBES: tuple[GuardProbe, ...] = (
    _sw362_post("sw362_post_criacao_estado_valido", "cs_posts_criacao_estado_check", "criacao_estado = 'inventado'",
                "a post got an unknown criação sub-state",
                "The sub-state is the contract's state machine (section 1): an unknown value has no mover and no card label."),
    _sw362_post("sw362_post_criacao_rota_valida", "cs_posts_criacao_rota_check", "criacao_rota = 'outra'",
                "a post got an unknown production route",
                "Routes are data keyed by name (mc/criacao_rotas.py): an unknown key has no job graph."),
    _sw362_post("sw362_post_falha_codigo_so_em_falhou", "cs_posts_falha_codigo_check", "falha_codigo = 'cota'",
                "a failure code was stored on a post that is not in the falhou sub-state",
                "A failure code outliving its failure would show a stale error on a healthy card."),
    _sw362_post("sw362_post_cta_objetivo_valido", "cs_posts_cta_objetivo_check", "cta_objetivo = 'vendas'",
                "a post got a CTA objective outside the contract's enum",
                "The CTA objective mix is a metric (section 2.2): a free-text value would fragment it."),
    _sw362_post("sw362_post_cta_justificativa_max", "cs_posts_cta_justificativa_check", "cta_justificativa = repeat('j', 1001)",
                "a CTA justification over 1000 chars was stored",
                "The justification is a short rationale shown on the card, not a second roteiro."),
    _sw362_post("sw362_post_fontes_array", "cs_posts_fontes_check", "fontes = '{}'::jsonb",
                "post fontes was stored as a non-array",
                "fontes is the list of sources the roteiro cites; the FE and the verifier iterate it as an array."),
    _sw363_job("sw363_job_rodada_minima", "cs_criacao_jobs_rodada_check", "rodada = 0",
               "a ledger step got round 0", "Rounds start at 1; round 0 would collide with 'no round yet' in the progress scope."),
    _sw363_job("sw363_job_passo_formato", "cs_criacao_jobs_passo_check", "passo = 'Mux 2'",
               "a ledger step got a malformed step name", "Step names key the job graph and the metrics: snake_case only."),
    _sw363_job("sw363_job_status_valido", "cs_criacao_jobs_status_check", "status = 'inventado'",
               "a ledger step got an unknown status", "The status vocabulary is the state machine the RPC advances."),
    _sw363_job("sw363_job_depende_de_max", "cs_criacao_jobs_depende_de_max",
               "depende_de = ARRAY(SELECT gen_random_uuid() FROM generate_series(1, 11))",
               "a ledger step depends on more than 10 steps", "A job graph with 11 predecessors is a bug, not a graph."),
    _sw363_job("sw363_job_terminal_tem_fim", "cs_criacao_jobs_terminado_check", "status = 'cancelado'",
               "a terminal step was stored without terminado_em",
               "Wall time and the month-to-date spend scan both read terminado_em: a terminal step without it vanishes from them."),
    _sw363_job("sw363_job_em_andamento_tem_inicio", "cs_criacao_jobs_iniciado_check", "status = 'em_andamento'",
               "a running step was stored without iniciado_em", "Duration is terminado_em - iniciado_em: a running step must carry its start."),
    _sw363_job("sw363_job_erro_so_em_falha", "cs_criacao_jobs_erro_check", "erro_codigo = 'x'",
               "an error code was stored on a step that did not fail",
               "A step failed iff it carries an error code: the per-step failure rate is counted from this."),
    _sw363_job("sw363_job_custos_nao_negativos", "cs_criacao_jobs_custos_check", "custo_usd = -1",
               "a negative cost was stored", "A negative cost would silently reduce the month's spend and the quota check."),
    _sw363_job("sw363_job_brl_exige_fx_ok", "cs_criacao_jobs_fx_check", "custo_brl = 1",
               "a BRL cost was stored without an ok exchange rate",
               "BRL is derived from USD at a known rate; without fx_status ok the figure is an estimate, which the ledger refuses.",
               migration=_SW_385_MIGRATION),
    _sw363_job("sw363_job_json_objeto", "cs_criacao_jobs_json_check", "unidades = '[]'::jsonb",
               "vendor units were stored as a non-object", "unidades / medicoes / resultado are read as key-value objects."),
    _sw363_job("sw363_job_nao_medido_coerente", "cs_criacao_jobs_nao_medido_check", "nao_medido = ARRAY['inventado']",
               "an unknown field was declared unmeasured",
               "nao_medido names measurable columns only; unmeasured is NULL plus the name, never free text."),
    _sw363_job("sw363_job_concluido_mede_ou_declara", "cs_criacao_jobs_concluido_medido_check",
               "status = 'concluido', iniciado_em = now(), terminado_em = now()",
               "a concluded step was stored with neither a cost/cpu measurement nor a nao_medido declaration",
               "Unmeasured is NULL plus nao_medido, never a silent gap: a concluded step must measure or declare."),
    _sw362_probe(
        probe_id="sw363_job_escrita_direta_recusada", guard_name="guard_cs_criacao_jobs_append_only",
        migration=_SW_363_MIGRATION, with_job=True,
        statements=f"    UPDATE {_SW362}.cs_criacao_jobs SET modelo = 'x' WHERE id = v_job;",
        permitted_msg="the ledger was updated outside cs_criacao_passo_registrar",
        rationale="The step ledger is the measured record: only the RPC (forward-only, with its event) may write it.",
    ),
    _sw365_consent("sw365_consent_pessoa_nome", "cs_consentimentos_voz_pessoa_check", "a consent was stored without a person's name",
                   "A consent for nobody cannot be shown to the person or audited.", pessoa="'   '"),
    _sw365_consent("sw365_consent_vendor_valido", "cs_consentimentos_voz_vendor_check", "a consent was stored for an unknown vendor",
                   "Consent is held per vendor (ElevenLabs, HeyGen): another vendor has no consent flow.", vendor="'google'"),
    _sw365_consent("sw365_consent_voice_id", "cs_consentimentos_voz_voice_check", "a consent was stored without a voice id",
                   "The clone gate looks a grant up by voice id: an empty one matches everything or nothing.", voice="''"),
    _sw365_consent("sw365_consent_documento_path", "cs_consentimentos_voz_doc_path_check", "a consent was stored without its document path",
                   "The signed term is the evidence: a consent without it is a claim.", doc="''"),
    _sw365_consent("sw365_consent_documento_sha256", "cs_consentimentos_voz_doc_sha_check", "a consent was stored with a malformed document hash",
                   "The hash pins the signed file so it cannot be swapped silently.", sha="'nothex'"),
    _sw365_consent("sw365_consent_escopo_valido", "cs_consentimentos_voz_escopo_check", "a consent was stored with an unknown scope",
                   "The scope says what was consented to (voice clone, avatar, both): an unknown one authorises nothing defined.", escopo="'tudo'"),
    _sw365_consent("sw365_consent_fase_valida", "cs_consentimentos_voz_fase_check", "a consent was stored with an unknown phase",
                   "A consent row is a grant or a revocation: nothing else.", cols=", fase", vals=", 'x'"),
    _sw365_consent("sw365_consent_revogacao_aponta_a_concessao", "cs_consentimentos_voz_revogacao_check",
                   "a revocation was stored without the grant it revokes or its date",
                   "A revocation that names no grant cannot clear one (the valid-consent derivation joins on it).",
                   cols=", fase", vals=", 'revogado'"),
    _sw362_probe(
        probe_id="sw365_consent_append_only", guard_name="guard_cs_consentimentos_voz_append_only", migration=_SW_365_MIGRATION,
        statements=_sw365_insert() + f"\n    UPDATE {_SW362}.cs_consentimentos_voz SET pessoa_nome = 'x' WHERE org_id = v_org;",
        permitted_msg="a voice consent row was updated",
        rationale="Biometric consent is evidence: a revocation is a new row, history is never rewritten.",
    ),
    _sw362_probe(
        probe_id="sw366_cota_limite_valido", guard_name="cs_criacao_cotas_limite_check", migration=_SW_366_MIGRATION,
        statements=f"    INSERT INTO {_SW362}.cs_criacao_cotas (org_id, limite_usd_cents) VALUES (v_org, -1);",
        permitted_msg="a negative vendor quota was stored",
        rationale="A negative limit would make every paid step 'over quota' or, inverted, read as unlimited.",
    ),
)


_M_VIDEOS_PRONTOS = "372_julia_videos_prontos.sql"
_T_VIDEOS_PRONTOS = (f"{_S}.julia_videos_prontos_config", f"{_S}.julia_videos_prontos_submissoes")


def _vp_probe(probe_id: str, *, guard_name: str, rationale: str, ops_sql: str, cond: str, what: str,
              fixtures: tuple[str, ...] = ("registry",)) -> GuardProbe:
    # `guard_name=` stays a keyword literal at each call: the keeper reads a branch's probes from the syntax tree
    return _sw_junction_probe(
        probe_id=f"julia_videos_prontos.{probe_id}", guard_name=guard_name, migration=_M_VIDEOS_PRONTOS, rationale=rationale,
        fixtures=fixtures, ops_sql=ops_sql, sqlstate_condition=cond, what=what, tabelas=_T_VIDEOS_PRONTOS,
    )


def _vp_config_ins(chat: str = "'120363000000000000@g.us'", privacy: str = "'private'") -> str:
    return (f"    INSERT INTO {_S}.julia_videos_prontos_config (org_id, connection_id, chat_id, privacy_status)\n"
            f"    VALUES (v_org, v_conexao, {chat}, {privacy});")


def _vp_sub_ins(remetente: str = "'noc-probe@c.us'", status: str = "'aguardando'") -> str:
    cols, vals = "org_id, chat_id, remetente, status", f"v_org, 'noc-probe@g.us', {remetente}, {status}"
    return f"    INSERT INTO {_S}.julia_videos_prontos_submissoes ({cols})\n    VALUES ({vals});"


#: Migration 372 -- Julia "Vídeos Prontos" (julia-videos-prontos-youtube S2). Unapplied guards read `no_fixture`.
_SW_372_PROBES: tuple[GuardProbe, ...] = (
    _vp_probe(
        "config.chat_grupo", guard_name="julia_videos_prontos_config_chat_grupo",
        rationale="The intake answers group messages only; a 1:1 chat as the Vídeos Prontos group would upload whatever a lead sends.",
        ops_sql=_vp_config_ins(chat="'5541999990000@c.us'"), cond=_CHECK, what="a Vídeos Prontos config on a non-group chat",
        fixtures=("conexao",),
    ),
    _vp_probe(
        "config.privacy_valida", guard_name="julia_videos_prontos_config_privacy_valida",
        rationale="The privacy goes straight to the YouTube upload; an unknown value would fail every upload of the org.",
        ops_sql=_vp_config_ins(privacy="'noc_probe_bogus'"), cond=_CHECK, what="a Vídeos Prontos config with an unknown privacy",
        fixtures=("conexao",),
    ),
    _vp_probe(
        "submissoes.status_valido", guard_name="julia_videos_prontos_submissoes_status_valido",
        rationale="The status drives pairing, the debounce no-op and the retry; an unknown one would strand the submission.",
        ops_sql=_vp_sub_ins(status="'noc_probe_bogus'"), cond=_CHECK, what="a submission with an unknown status",
    ),
    _vp_probe(
        "submissoes.aberta_unica", guard_name="julia_videos_prontos_submissoes_aberta_uq",
        rationale="One OPEN pairing slot per sender: two would split one property's code and folder across two submissions.",
        ops_sql=_vp_sub_ins() + "\n" + _vp_sub_ins(), cond=_UNIQ, what="two open pairing slots for the same sender",
    ),
)


_M_VP_MENSAGENS = "431_julia_videos_prontos_mensagens.sql"
_T_VP_MENSAGENS = (f"{_S}.julia_videos_prontos_mensagens", f"{_S}.julia_videos_prontos_submissoes")


def _vpm_probe(probe_id: str, *, guard_name: str, rationale: str, ops_sql: str, cond: str, what: str) -> GuardProbe:
    # `guard_name=` stays a keyword literal at each call: the keeper reads a branch's probes from the syntax tree
    return _sw_junction_probe(
        probe_id=f"julia_videos_prontos.{probe_id}", guard_name=guard_name, migration=_M_VP_MENSAGENS,
        rationale=rationale, fixtures=("registry",), ops_sql=ops_sql, sqlstate_condition=cond, what=what,
        tabelas=_T_VP_MENSAGENS,
    )


def _vpm_ins(mensagem_id: str = "'noc-probe-msg'", origem: str = "'webhook'", codigo: str = "'ONE00000'",
             pasta: str = "NULL") -> str:
    return (f"    INSERT INTO {_S}.julia_videos_prontos_mensagens (org_id, chat_id, remetente, mensagem_id, enviada_em, "
            f"origem, codigo, drive_folder_id)\n"
            f"    VALUES (v_org, 'noc-probe@g.us', 'noc-probe@c.us', {mensagem_id}, now(), {origem}, {codigo}, {pasta});")


#: Migration 431 -- the Vídeos Prontos group messages as dated rows (pairing by message time) + status `corrigida`.
_SW_431_PROBES: tuple[GuardProbe, ...] = (
    _vpm_probe(
        "mensagens.uma_por_mensagem", guard_name="julia_videos_prontos_mensagens_msg_uq",
        rationale="A webhook replay and the catch-up read of the group must store a message ONCE, else it pairs twice.",
        ops_sql=_vpm_ins() + "\n" + _vpm_ins(), cond=_UNIQ, what="the same WhatsApp message stored twice",
    ),
    _vpm_probe(
        "mensagens.origem_valida", guard_name="julia_videos_prontos_mensagens_origem_valida",
        rationale="`origem` measures how much arrives through the catch-up; an unknown value breaks that metric.",
        ops_sql=_vpm_ins(origem="'noc_probe_bogus'"), cond=_CHECK, what="a group message with an unknown origem",
    ),
    _vpm_probe(
        "mensagens.relevante", guard_name="julia_videos_prontos_mensagens_relevante",
        rationale="Only a message carrying a property code or a Drive folder is stored; an empty one would pair as noise.",
        ops_sql=_vpm_ins(codigo="NULL"), cond=_CHECK, what="a group message with neither a code nor a folder",
    ),
)



_M_CHAVEIRO = "432_chaveiro.sql"
_T_CHAVEIRO = (f"{_S}.chaves", f"{_S}.corretores_parceiros", f"{_S}.chave_events")


def _ch_probe(probe_id: str, *, guard_name: str, rationale: str, ops_sql: str, cond: str, what: str) -> GuardProbe:
    # `guard_name=` stays a keyword literal at each call: the keeper reads a branch's probes from the syntax tree
    return _sw_junction_probe(
        probe_id=f"chaveiro.{probe_id}", guard_name=guard_name, migration=_M_CHAVEIRO, rationale=rationale,
        fixtures=("registry",), ops_sql=ops_sql, sqlstate_condition=cond, what=what, tabelas=_T_CHAVEIRO,
    )


def _ch_chave_ins(col: str = "", val: str = "") -> str:
    extra_c, extra_v = (f", {col}", f", {val}") if col else ("", "")
    return (f"    INSERT INTO {_S}.chaves (org_id, codigo_imovel{extra_c})\n"
            f"    VALUES (v_org, v_codigo{extra_v});")


def _ch_parceiro_ins(col: str = "", val: str = "") -> str:
    vals = {"org_id": "v_org", "nome": "'Noc Probe'"}
    if col:
        vals[col] = val
    return (f"    INSERT INTO {_S}.corretores_parceiros ({', '.join(vals)})\n"
            f"    VALUES ({', '.join(vals.values())});")


#: Migration 432 -- the chaveiro: one row per physical key, its custody state, the partner corretores.
#: (The transition-log guards of `chave_events` -- append-only, seq, creation-first -- are derived from the
#: render's config marker by `transition_log_guard_probes`.)
_SW_432_PROBES: tuple[GuardProbe, ...] = (
    _ch_probe(
        "chaves.tipo_valido", guard_name="chaves_tipo_valido",
        rationale="The key type is a closed list the label and the termo print; an unknown one prints nonsense.",
        ops_sql=_ch_chave_ins("tipo", "'noc_probe_bogus'"), cond=_CHECK, what="a key with an unknown tipo",
    ),
    _ch_probe(
        "chaves.status_valido", guard_name="chaves_status_valido",
        rationale="The custody state drives every movement and every count; an unknown state is a key nobody can move.",
        ops_sql=_ch_chave_ins("status", "'noc_probe_bogus'"), cond=_CHECK, what="a key with an unknown status",
    ),
    _ch_probe(
        "chaves.descricao_tamanho", guard_name="chaves_descricao_tamanho",
        rationale="The description is printed on the label and the termo; a page-long one breaks both.",
        ops_sql=_ch_chave_ins("descricao", "repeat('x', 201)"), cond=_CHECK, what="a 201-char key description",
    ),
    _ch_probe(
        "chaves.numero_unico", guard_name="chaves_numero_unico",
        rationale="The label reference CH-000123 is derived from `numero`; two keys with one number share one label.",
        ops_sql=_ch_chave_ins("numero", "-424242") + "\n" + _ch_chave_ins("numero", "-424242"), cond=_UNIQ,
        what="two keys with the same label number",
    ),
    _ch_probe(
        "parceiros.cpf_formato", guard_name="corretores_parceiros_cpf_formato",
        rationale="CPF is stored as 11 digits only: the one-row-per-person index and the masking depend on it.",
        ops_sql=_ch_parceiro_ins("cpf", "'123.456.789-01'"), cond=_CHECK, what="a punctuated CPF",
    ),
    _ch_probe(
        "parceiros.nome_tamanho", guard_name="corretores_parceiros_nome_tamanho",
        rationale="The partner's name is the signer of the termo; a blank one is a termo nobody signed.",
        ops_sql=_ch_parceiro_ins("nome", "' x '"), cond=_CHECK, what="a partner corretor with a blank name",
    ),
    _ch_probe(
        "parceiros.creci_tamanho", guard_name="corretores_parceiros_creci_tamanho",
        rationale="CRECI is printed on the termo; an unbounded value is free text where a registration number belongs.",
        ops_sql=_ch_parceiro_ins("creci", "repeat('9', 31)"), cond=_CHECK, what="a 31-char CRECI",
    ),
    _ch_probe(
        "parceiros.telefone_tamanho", guard_name="corretores_parceiros_telefone_tamanho",
        rationale="A phone is at most an E.164 number with formatting; anything longer is not a phone.",
        ops_sql=_ch_parceiro_ins("telefone", "repeat('9', 33)"), cond=_CHECK, what="a 33-char telefone",
    ),
    _ch_probe(
        "parceiros.rg_tamanho", guard_name="corretores_parceiros_rg_tamanho",
        rationale="An RG is at most a short registration number; an unbounded value is free text in a document field.",
        ops_sql=_ch_parceiro_ins("rg", "repeat('9', 21)"), cond=_CHECK, what="a 21-char RG",
    ),
    _ch_probe(
        "parceiros.email_formato", guard_name="corretores_parceiros_email_formato",
        rationale="The e-mail is how the office reaches the partner; a value without user@domain reaches nobody.",
        ops_sql=_ch_parceiro_ins("email", "'noc-probe-sem-arroba'"), cond=_CHECK, what="an e-mail without @",
    ),
    _ch_probe(
        "parceiros.cnpj_formato", guard_name="corretores_parceiros_cnpj_formato",
        rationale="The agency CNPJ is stored as its 14 characters only; punctuation breaks every lookup by it.",
        ops_sql=_ch_parceiro_ins("imobiliaria_cnpj", "'12.345.678/0001-95'"), cond=_CHECK, what="a punctuated CNPJ",
    ),
    _ch_probe(
        "parceiros.imobiliaria_fk", guard_name="corretores_parceiros_imobiliaria_fk",
        rationale="A partner names an agency of THIS org; an id from nowhere (or another org) is an agency nobody can see.",
        ops_sql=_ch_parceiro_ins("imobiliaria_parceira_id", "gen_random_uuid()"), cond=_FK,
        what="a partner pointing at a nonexistent agency",
    ),
    _ch_probe(
        "parceiros.cpf_uq", guard_name="corretores_parceiros_cpf_uq",
        rationale="The same CPF is the same person: a second row splits one person's key history in two.",
        ops_sql=_ch_parceiro_ins("cpf", "'00000000191'") + "\n" + _ch_parceiro_ins("cpf", "'00000000191'"),
        cond=_UNIQ, what="two partner corretores with the same CPF",
    ),
    _ch_probe(
        "eventos.tipo_valido", guard_name="chave_events_tipo_valido",
        rationale="The movement vocabulary is closed (retirada, devolvida, entregue...); metrics count by it.",
        ops_sql=(f"    INSERT INTO {_S}.chave_events (org_id, entity_id, seq, from_state, to_state, event_type, actor_kind)\n"
                 "    VALUES (v_org, gen_random_uuid(), 2, 'no_escritorio', 'retirada', 'noc_probe_bogus', 'user');"),
        cond=_CHECK, what="a key event with an unknown type",
    ),
)


_M_434 = "434_empresa_socios_envolvidos.sql"
_M_443 = "443_registros_excluidos.sql"
_T_434 = (f"{_S}.empresa_eventos", f"{_S}.processo_envolvidos")


def _sw434_probe(probe_id: str, *, guard_name: str, rationale: str, ops_sql: str, cond: str, what: str,
                 fixtures: tuple[str, ...] = ("registry",)) -> GuardProbe:
    # `guard_name=` stays a keyword literal at each call: the keeper reads a branch's probes from the syntax tree
    return _sw_junction_probe(
        probe_id=f"sw434.{probe_id}", guard_name=guard_name, migration=_M_434, rationale=rationale,
        fixtures=fixtures, ops_sql=ops_sql, sqlstate_condition=cond, what=what, tabelas=_T_434,
    )


def _sw434_empresa_ins(col: str, val: str) -> str:
    return (f"    INSERT INTO {_S}.empresas (org_id, cnpj, {col})\n"
            f"    VALUES (v_org, '99888777000166', {val});")


def _sw434_env_ins(**over: str) -> str:
    vals = {"org_id": "v_org", "processo_id": "gen_random_uuid()", "papel": "'comprador'", "tipo": "'pessoa'",
            "envolvido_id": "gen_random_uuid()", "lado": "'comprador'", "desde": "now()"}
    vals.update(over)
    return (f"    INSERT INTO {_S}.processo_envolvidos ({', '.join(vals)})\n"
            f"    VALUES ({', '.join(vals.values())});")


def _sw434_evento_ins(**over: str) -> str:
    vals = {"org_id": "v_org", "empresa_id": "v_empresa", "evento": "'socio_vinculado'"}
    vals.update(over)
    return (f"    INSERT INTO {_S}.empresa_eventos ({', '.join(vals)})\n"
            f"    VALUES ({', '.join(vals.values())});")


#: Migration 441 -- leads born in Vista, read-only: the switch, one fact per client, and the trigger that keeps them off the board.
_M_441 = "441_vista_leads_leitura.sql"
_T_441 = (f"{_S}.vista_leads_config", f"{_S}.vista_leads_eventos")
_SW_441_PROBES: tuple[GuardProbe, ...] = (
    _sw_junction_probe(
        probe_id="sw441.vista_leads_config.desde", guard_name="vista_leads_config_desde", migration=_M_441,
        rationale="Turning the reading on without a first date would make the first run choose how far back to import people.",
        fixtures=(), tabelas=_T_441, sqlstate_condition=_CHECK, what="the reading turned on without a first date",
        ops_sql=f"    INSERT INTO {_S}.vista_leads_config (org_id, ativa) VALUES (gen_random_uuid(), true);",
    ),
    _sw_junction_probe(
        probe_id="sw441.vista_leads_eventos.lido", guard_name="vista_leads_eventos_lido", migration=_M_441,
        rationale="A fact about a client names the client and what became of it: without the code the same person would be imported again.",
        fixtures=(), tabelas=_T_441, sqlstate_condition=_CHECK, what="a client fact without its Vista code",
        ops_sql=f"    INSERT INTO {_S}.vista_leads_eventos (org_id, tipo) VALUES (gen_random_uuid(), 'cliente_lido');",
    ),
    _sw_junction_probe(
        probe_id="sw441.vista_leads_eventos.cliente_unique", guard_name="uq_vista_leads_cliente_lido", migration=_M_441,
        rationale="The reading window overlaps on purpose, so every client is seen several times; this index is what keeps it one lead.",
        fixtures=(), tabelas=_T_441, sqlstate_condition=_UNIQ, what="the same Vista client read twice",
        ops_sql=(f"    INSERT INTO {_S}.vista_leads_eventos (org_id, tipo, vista_codigo, resultado)\n"
                 "    SELECT o.id, 'cliente_lido', 'noc-probe', 'importado' FROM (SELECT gen_random_uuid() AS id) o, generate_series(1, 2);"),
    ),
    GuardProbe(
        id="sw441.spawn_funil_card.vista_sem_card", product="social-wiring", schema=_SW_SCHEMA, guard_name="spawn_funil_card",
        kind="write_allowed", migrations=(_M_441,),
        rationale="A lead read from Vista opens no card, and every other lead still opens exactly one: both halves, through the real trigger.",
        sql=_do_block("""
DECLARE
  v_org uuid := gen_random_uuid();
  v_vista uuid := gen_random_uuid();
  v_outro uuid := gen_random_uuid();
  v_n_vista int;
  v_n_outro int;
BEGIN
  IF to_regclass('social_wiring.vista_leads_eventos') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: social_wiring.vista_leads_eventos does not exist (migration 441 not applied)';
  END IF;
  INSERT INTO social_wiring.leads (id, org_id, data_entrada, external_source, external_lead_id) VALUES (v_vista, v_org, CURRENT_DATE, 'vista', 'noc-probe');
  INSERT INTO social_wiring.leads (id, org_id, data_entrada) VALUES (v_outro, v_org, CURRENT_DATE);
  SELECT count(*) INTO v_n_vista FROM social_wiring.atendimentos WHERE lead_id = v_vista;
  SELECT count(*) INTO v_n_outro FROM social_wiring.atendimentos WHERE lead_id = v_outro;
  IF v_n_vista = 0 AND v_n_outro = 1 THEN
    RAISE EXCEPTION 'NOC_PROBE:allowed: no card for the Vista lead, one for the other';
  END IF;
  RAISE EXCEPTION 'NOC_PROBE:violation: cards for the Vista lead=% (want 0), for the other=% (want 1)', v_n_vista, v_n_outro;
END;
"""),
    ),
)



#: Migration 444 -- clients who RETURN become leads too: one fact per (client, entry date), and that fact must name both.
_M_444 = "444_vista_leads_retornos.sql"
_SW_444_PROBES: tuple[GuardProbe, ...] = (
    _sw_junction_probe(
        probe_id="sw444.vista_leads_eventos.tipo", guard_name="vista_leads_eventos_tipo_check", migration=_M_444,
        rationale="The log takes only the kinds of fact the reading writes; widening it for returns must not open it to anything else.",
        fixtures=(), tabelas=_T_441, sqlstate_condition=_CHECK, what="a fact of a kind the reading never writes",
        ops_sql=f"    INSERT INTO {_S}.vista_leads_eventos (org_id, tipo) VALUES (gen_random_uuid(), 'noc_probe');",
    ),
    _sw_junction_probe(
        probe_id="sw444.vista_leads_eventos.retorno", guard_name="vista_leads_eventos_retorno", migration=_M_444,
        rationale="A return fact without its date cannot say which return was read: the next run would import that return again.",
        fixtures=(), tabelas=_T_441, sqlstate_condition=_CHECK, what="a return fact without the date of the return",
        ops_sql=(f"    INSERT INTO {_S}.vista_leads_eventos (org_id, tipo, vista_codigo, resultado)\n"
                 "    VALUES (gen_random_uuid(), 'retorno_lido', 'noc-probe', 'importado');"),
    ),
    _sw_junction_probe(
        probe_id="sw444.vista_leads_eventos.retorno_unique", guard_name="uq_vista_leads_retorno_lido", migration=_M_444,
        rationale="The window overlaps on purpose, so each return is seen several times; this index keeps it ONE lead per client and date.",
        fixtures=(), tabelas=_T_441, sqlstate_condition=_UNIQ, what="the same return of a Vista client read twice",
        ops_sql=(f"    INSERT INTO {_S}.vista_leads_eventos (org_id, tipo, vista_codigo, vista_data, resultado)\n"
                 "    SELECT o.id, 'retorno_lido', 'noc-probe', DATE '2026-12-20', 'importado' FROM (SELECT gen_random_uuid() AS id) o, generate_series(1, 2);"),
    ),
)

#: Migration 434 -- the EMPRESA box (numbers, sócio roles, document types, its events) and who takes part in which sale.
_SW_434_PROBES: tuple[GuardProbe, ...] = (
    _sw434_probe(
        "empresas.numeros_shape", guard_name="empresas_numeros_shape",
        rationale="IE / IM / NIRE are stored as their characters only (or ISENTO): punctuation or free text breaks the lookup and the contract.",
        ops_sql=_sw434_empresa_ins("inscricao_estadual", "'123.456.789.000'"), cond=_CHECK, what="a punctuated inscrição estadual",
    ),
    _sw434_probe(
        "participacoes.papeis", guard_name="cliente_empresa_participacoes_papeis_check",
        rationale="What a person is in a company is a closed list (sócio, administrador, representante legal); an unknown role signs nothing.",
        ops_sql=(f"    INSERT INTO {_S}.cliente_empresa_participacoes (org_id, cliente_id, empresa_id, origem, papeis)\n"
                 "    VALUES (v_org, v_cliente, v_empresa, 'manual', ARRAY['noc_probe_bogus']);"),
        cond=_CHECK, what="a participation with an unknown role", fixtures=("registry", "cliente", "empresa"),
    ),
    _sw434_probe(
        "documentos.tipo", guard_name="empresa_documentos_tipo_documento_check",
        rationale="The company's box holds a closed set of document types; an unknown one is a file no checklist can count.",
        ops_sql=(f"    INSERT INTO {_S}.empresa_documentos (org_id, empresa_id, storage_path, nome_original, mime_type, tamanho_bytes, tipo_documento)\n"
                 "    VALUES (v_org, v_empresa, 'noc-probe', 'noc-probe.pdf', 'application/pdf', 1, 'noc_probe_bogus');"),
        cond=_CHECK, what="a company document of an unknown type", fixtures=("registry", "empresa"),
    ),
    _sw434_probe(
        "eventos.evento", guard_name="empresa_eventos_evento_check",
        rationale="The company's event vocabulary is closed; the sócio history and its metrics count by it.",
        ops_sql=_sw434_evento_ins(evento="'noc_probe_bogus'"), cond=_CHECK, what="a company event of an unknown type",
        fixtures=("registry", "empresa"),
    ),
    _sw434_probe(
        "eventos.dados", guard_name="empresa_eventos_dados_check",
        rationale="An event's data is one JSON object of ids and enums; an array or a scalar is a payload nobody reads.",
        ops_sql=_sw434_evento_ins(dados="'[]'::jsonb"), cond=_CHECK, what="a company event whose data is not an object",
        fixtures=("registry", "empresa"),
    ),
    _sw_junction_probe(
        probe_id="sw443.eventos.empresa_fk", guard_name="empresa_eventos_sujeito_existe", migration=_M_443,
        rationale="A company event names a company that exists; an orphan event is history of nothing when it is written; the subject may be deleted later and the history stays (443).",
        fixtures=("registry", "empresa"), tabelas=_T_434, sqlstate_condition=_FK, what="a company event of a nonexistent company",
        ops_sql=_sw434_evento_ins(empresa_id="gen_random_uuid()"),
    ),
    _sw_junction_probe(
        probe_id="sw443.eventos.cliente_fk", guard_name="empresa_eventos_sujeito_existe", migration=_M_443,
        rationale="A sócio event names a person that exists; an id from nowhere is a sócio nobody can open when it is written; the subject may be deleted later and the history stays (443).",
        fixtures=("registry", "empresa"), tabelas=_T_434, sqlstate_condition=_FK, what="a sócio event of a nonexistent person",
        ops_sql=_sw434_evento_ins(cliente_id="gen_random_uuid()"),
    ),
    _sw434_probe(
        "envolvidos.papel", guard_name="processo_envolvidos_papel_check",
        rationale="The roles of a sale are a closed list; the projection is read by role (whose spouse, whose procurador).",
        ops_sql=_sw434_env_ins(papel="'noc_probe_bogus'"), cond=_CHECK, what="a participant with an unknown role",
    ),
    _sw434_probe(
        "envolvidos.tipo", guard_name="processo_envolvidos_tipo_check",
        rationale="A participant is a person or a company; anything else points into no box.",
        ops_sql=_sw434_env_ins(tipo="'noc_probe_bogus'"), cond=_CHECK, what="a participant of an unknown kind",
    ),
    _sw434_probe(
        "envolvidos.de_tipo", guard_name="processo_envolvidos_de_tipo_check",
        rationale="Whom a spouse / procurador / representante belongs to is a person or a company.",
        ops_sql=_sw434_env_ins(de_tipo="'noc_probe_bogus'", de_id="gen_random_uuid()"), cond=_CHECK, what="a dependent of an unknown kind",
    ),
    _sw434_probe(
        "envolvidos.lado", guard_name="processo_envolvidos_lado_check",
        rationale="A side is comprador or vendedor; a third side splits every count of the sale.",
        ops_sql=_sw434_env_ins(lado="'noc_probe_bogus'"), cond=_CHECK, what="a participant on an unknown side",
    ),
    _sw434_probe(
        "envolvidos.regime", guard_name="processo_envolvidos_regime_de_bens_check",
        rationale="The regime de bens is the seed's closed vocabulary (civil_status.REGIME_BENS_VALORES); the contract prints it.",
        ops_sql=_sw434_env_ins(papel="'conjuge'", regime_de_bens="'noc_probe_bogus'"), cond=_CHECK, what="a spouse with an unknown regime",
    ),
    _sw434_probe(
        "envolvidos.principal", guard_name="processo_envolvidos_principal",
        rationale="A dependent names both the kind and the id of whom it belongs to, or neither; half a pointer is a broken tree.",
        ops_sql=_sw434_env_ins(de_tipo="'pessoa'"), cond=_CHECK, what="a dependent with a kind but no id",
    ),
    _sw434_probe(
        "envolvidos.pk", guard_name="processo_envolvidos_pkey",
        rationale="One row per participant and role in force; a duplicate counts the same person twice in a sale.",
        ops_sql=("    v_cliente := gen_random_uuid();\n    v_empresa := gen_random_uuid();\n"
                 + _sw434_env_ins(processo_id="v_empresa", envolvido_id="v_cliente") + "\n"
                 + _sw434_env_ins(processo_id="v_empresa", envolvido_id="v_cliente")),
        cond=_UNIQ, what="the same participant twice in one sale and role",
    ),
)


_SW_373_MIGRATION = "373_cs_direcao_producao.sql"
_SW_373_INSERT = (
    f"    INSERT INTO {_SW362}.cs_post_eventos (org_id, post_id, tipo, dados) "
    "VALUES (v_org, v_post, 'direcao_solicitada', '{\"chave\": \"noc-probe\"}'::jsonb);"
)

_SW_373_PROBES: tuple[GuardProbe, ...] = (
    _sw362_probe(
        probe_id="sw373_direcao_solicitada_uma_por_chave", guard_name="cs_post_eventos_direcao_solicitada_uq",
        migration=_SW_373_MIGRATION, statements=_SW_373_INSERT + "\n" + _SW_373_INSERT,
        permitted_msg="the same approval pair was requested for production twice",
        rationale=(
            "The approval -> production trigger is idempotent by a database fact: one direcao_solicitada per (post, chave), "
            "so a double click or a retry can never queue two runs."
        ),
    ),
)


_M_WA_CHAT = "381_whatsapp_chat_janela.sql"
_T_WA_CHAT = (f"{_S}.whatsapp_linhas", f"{_S}.whatsapp_chat_envios")


def _wc_probe(probe_id: str, *, guard_name: str, rationale: str, ops_sql: str, cond: str, what: str) -> GuardProbe:
    # `guard_name=` stays a keyword literal at each call: the keeper reads a branch's probes from the syntax tree
    return _sw_junction_probe(
        probe_id=f"whatsapp_chat.{probe_id}", guard_name=guard_name, migration=_M_WA_CHAT, rationale=rationale,
        fixtures=("conexao",), ops_sql=ops_sql, sqlstate_condition=cond, what=what, tabelas=_T_WA_CHAT,
    )


def _wc_linha_ins(container: str = "'waha-equipe'", session: str = "'noc-probe'", extra_cols: str = "",
                  extra_vals: str = "") -> str:
    return (f"    INSERT INTO {_S}.whatsapp_linhas (org_id, user_id, container, session{extra_cols})\n"
            f"    VALUES (v_org, '00000000-0000-4000-8000-00000000c0de', {container}, {session}{extra_vals});")


def _wc_envio_ins(col: str = "", val: str = "") -> str:
    base_cols = "org_id, user_id, contato_tipo, contato_ref, frente, resultado"
    base_vals = "v_org, '00000000-0000-4000-8000-00000000c0de', 'lead', 'noc-probe', 'leads_followup', 'enviado'"
    vals = dict(zip([c.strip() for c in base_cols.split(",")], [v.strip() for v in base_vals.split(",")]))
    if col:
        vals[col] = val
    return (f"    INSERT INTO {_S}.whatsapp_chat_envios ({', '.join(vals)})\n"
            f"    VALUES ({', '.join(vals.values())});")


def _wc_append_only_probe(probe_id: str, *, guard_name: str, tabela: str, setup_sql: str, rationale: str) -> GuardProbe:
    """An UPDATE on an append-only ledger must raise the table's own trigger error (matched by its text)."""
    fragment = f"{tabela} is append-only"
    return GuardProbe(
        id=f"whatsapp_chat.{probe_id}", product="social-wiring", schema=_SW_SCHEMA, guard_name=guard_name,
        kind="write_refusal", migrations=(_M_WA_CHAT,), rationale=rationale,
        sql=_do_block(f"""
DECLARE
  v_org uuid; v_conexao uuid;
BEGIN
{"".join(_table_fixture_check(t) for t in _T_WA_CHAT)}  SELECT org_id, id INTO v_org, v_conexao FROM {_S}.whatsapp_connections LIMIT 1;
  IF v_conexao IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: no row for the conexao fixture';
  END IF;
{setup_sql}
  BEGIN
    UPDATE {_S}.{tabela} SET org_id = org_id WHERE org_id = v_org;
    RAISE EXCEPTION 'NOC_PROBE:permitted: an UPDATE on {tabela} succeeded - the guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{fragment}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
    )


#: Migration 381 -- the WhatsApp chat window (sw-whatsapp-chat-janela): line config + the send ledger (the line
#: history is the seed transition log, whose rendered guards the seed proves).
_SW_381_PROBES: tuple[GuardProbe, ...] = (
    _wc_probe("linhas.container_valido", guard_name="whatsapp_linhas_container_valido",
              rationale="The container names a declared WAHA instance; a free-form value would route sends nowhere.",
              ops_sql=_wc_linha_ins(container="'Bad Container!'"), cond=_CHECK, what="a line on a malformed container"),
    _wc_probe("linhas.session_valida", guard_name="whatsapp_linhas_session_valida",
              rationale="The session is a WAHA path segment; a malformed one breaks every send on the line.",
              ops_sql=_wc_linha_ins(session="'bad session/..'"), cond=_CHECK, what="a line on a malformed session"),
    _wc_probe("linhas.rotulo_tamanho", guard_name="whatsapp_linhas_rotulo_tamanho",
              rationale="The label is shown in the chat window header; it is bounded.",
              ops_sql=_wc_linha_ins(extra_cols=", rotulo", extra_vals=", repeat('x', 81)"), cond=_CHECK,
              what="a line label over 80 characters"),
    _wc_probe("linhas.frente_valida", guard_name="whatsapp_linhas_frente_valida",
              rationale="The frente places the line's inbox page; an unknown one is an inbox no page shows.",
              ops_sql=_wc_linha_ins(extra_cols=", frente", extra_vals=", 'noc_probe_bogus'"), cond=_CHECK,
              what="a line with an unknown frente"),
    _wc_probe("linhas.saude_valida", guard_name="whatsapp_linhas_saude_valida",
              rationale="The resolver trusts only `working`; an unknown health value must not exist.",
              ops_sql=_wc_linha_ins(extra_cols=", saude", extra_vals=", 'noc_probe_bogus'"), cond=_CHECK,
              what="a line with an unknown health value"),
    _wc_probe("linhas.saude_status_tamanho", guard_name="whatsapp_linhas_saude_status_tamanho",
              rationale="The raw WAHA status is bounded (it is never free text from the vendor).",
              ops_sql=_wc_linha_ins(extra_cols=", saude_status", extra_vals=", repeat('x', 41)"), cond=_CHECK,
              what="a health status over 40 characters"),
    _wc_probe("linhas.um_por_usuario", guard_name="whatsapp_linhas_um_por_usuario",
              rationale="One line per principal: two rows would make the resolver's choice arbitrary.",
              ops_sql=_wc_linha_ins() + "\n" + _wc_linha_ins(session="'noc-probe-2'"), cond=_UNIQ,
              what="two lines for the same principal"),
    _wc_probe("envios.tipo_valido", guard_name="whatsapp_chat_envios_tipo_valido",
              rationale="The subject kind decides the frente; an unknown one is an unattributable send.",
              ops_sql=_wc_envio_ins("contato_tipo", "'noc_probe_bogus'"), cond=_CHECK, what="a send to an unknown subject kind"),
    _wc_probe("envios.ref_tamanho", guard_name="whatsapp_chat_envios_ref_tamanho",
              rationale="The subject is referenced by id (bounded), never by a free-form value such as a phone list.",
              ops_sql=_wc_envio_ins("contato_ref", "repeat('x', 81)"), cond=_CHECK, what="a send with an oversized subject ref"),
    _wc_probe("envios.frente_valida", guard_name="whatsapp_chat_envios_frente_valida",
              rationale="Sends are counted per frente; an unknown frente is a send no front owns.",
              ops_sql=_wc_envio_ins("frente", "'noc_probe_bogus'"), cond=_CHECK, what="a send with an unknown frente"),
    _wc_probe("envios.linha_valida", guard_name="whatsapp_chat_envios_linha_valida",
              rationale="The fallback rate is propria vs sdr; an unknown line kind breaks it.",
              ops_sql=_wc_envio_ins("linha", "'noc_probe_bogus'"), cond=_CHECK, what="a send on an unknown line kind"),
    _wc_probe("envios.motivo_linha_valido", guard_name="whatsapp_chat_envios_motivo_linha_valido",
              rationale="The fallback reason is the resolver's closed enum; anything else is an unexplained fallback.",
              ops_sql=_wc_envio_ins("motivo_linha", "'noc_probe_bogus'"), cond=_CHECK, what="a send with an unknown line reason"),
    _wc_probe("envios.resultado_valido", guard_name="whatsapp_chat_envios_resultado_valido",
              rationale="The outcome is the metric (sent / opt-out refusal / failure / no line); it is a closed enum.",
              ops_sql=_wc_envio_ins("resultado", "'noc_probe_bogus'"), cond=_CHECK, what="a send with an unknown outcome"),
    _wc_append_only_probe(
        "envios.append_only", guard_name="whatsapp_chat_envios_append_only", tabela="whatsapp_chat_envios",
        setup_sql=_wc_envio_ins().replace("    ", "  ", 1),
        rationale="The send ledger is the measurement of the window; a sent / refused row is never rewritten.",
    ),
)


# ---------------------------------------------------------------------------
# Migration 376 -- Agenda + Tarefas (one-agentic-ops, frente agenda). Every probe owns its org and its parent rows
# (calendar, event, list, task, Google connection + mirror), all inside the rollback-only transaction; the guard is
# proven only when the refusing constraint / index (CONSTRAINT_NAME) or the trigger function's message names it.
# Unapplied migration -> no_fixture.
# ---------------------------------------------------------------------------

_M_AGENDA = "376_agenda_tarefas.sql"
_AG_TABELAS = (
    "agenda_calendarios", "agenda_compromissos", "agenda_compromisso_convidados", "agenda_listas", "agenda_tarefas",
    "agenda_eventos", "agenda_google_conexoes", "agenda_google_vinculos", "agenda_compromisso_google", "agenda_sync_pendencias",
)
_AG_USER = "'a0000000-0000-4000-8000-0000000a6e0d'::uuid"
_AG_BASE: dict[str, dict[str, str]] = {
    "agenda_calendarios": {"org_id": "v_org", "dono_tipo": "'org'", "nome": "'noc probe'"},
    "agenda_compromissos": {"org_id": "v_org", "calendario_id": "v_cal", "titulo": "'noc probe'", "inicio": "now()",
                            "fim": "now() + interval '1 hour'"},
    "agenda_compromisso_convidados": {"org_id": "v_org", "compromisso_id": "v_comp", "email": "'noc-probe@x.invalid'"},
    "agenda_listas": {"org_id": "v_org", "dono_tipo": "'org'", "nome": "'noc probe'"},
    "agenda_tarefas": {"org_id": "v_org", "lista_id": "v_lista", "titulo": "'noc probe'"},
    "agenda_eventos": {"org_id": "v_org", "entidade": "'tarefa'", "entidade_id": "v_tarefa", "intencao": "'tarefa_criada'",
                       "ator_tipo": "'sistema'"},
    "agenda_google_conexoes": {"org_id": "v_org", "escopo": "'usuario'", "user_id": "gen_random_uuid()", "credencial_chave": "'noc-probe'"},
    "agenda_google_vinculos": {"org_id": "v_org", "conexao_id": "v_conexao", "calendario_id": "v_cal", "google_calendar_id": "'noc-probe-2'"},
    "agenda_compromisso_google": {"id": "gen_random_uuid()", "org_id": "v_org", "compromisso_id": "v_comp", "vinculo_id": "v_vinculo",
                                  "google_event_id": "'noc-probe-ev'"},
    "agenda_sync_pendencias": {"id": "gen_random_uuid()", "org_id": "v_org", "vinculo_id": "v_vinculo", "compromisso_id": "v_comp",
                               "operacao": "'enviar'", "versao": "1"},
}


def _ag_ins(tabela: str, **valores: str) -> str:
    """One INSERT into an agenda table: the base row of that table with ``valores`` overriding / adding columns."""
    row = {**_AG_BASE[tabela], **valores}
    return f"    INSERT INTO {_S}.{tabela} ({', '.join(row)}) VALUES ({', '.join(row.values())});"


def _ag_probe(probe_id: str, *, guard_name: str, rationale: str, ops_sql: str, what: str) -> GuardProbe:
    # `guard_name=` stays a keyword literal at each call: the keeper reads a branch's probes from the syntax tree
    t = {k: f"{_S}.{k}" for k in _AG_TABELAS}
    setup = "".join(_table_fixture_check(q) for q in t.values()) + _probe_own_org_sql("v_org") + f"""\
  INSERT INTO {t['agenda_calendarios']} (org_id, dono_tipo, nome) VALUES (v_org, 'org', 'noc probe parent') RETURNING id INTO v_cal;
  INSERT INTO {t['agenda_compromissos']} (org_id, calendario_id, titulo, inicio, fim)
  VALUES (v_org, v_cal, 'noc probe parent', now(), now() + interval '1 hour') RETURNING id INTO v_comp;
  INSERT INTO {t['agenda_listas']} (org_id, dono_tipo, nome) VALUES (v_org, 'org', 'noc probe parent') RETURNING id INTO v_lista;
  INSERT INTO {t['agenda_tarefas']} (org_id, lista_id, titulo) VALUES (v_org, v_lista, 'noc probe parent') RETURNING id INTO v_tarefa;
  INSERT INTO {t['agenda_google_conexoes']} (org_id, escopo, user_id, credencial_chave)
  VALUES (v_org, 'usuario', gen_random_uuid(), 'noc-probe') RETURNING id INTO v_conexao;
  INSERT INTO {t['agenda_google_vinculos']} (org_id, conexao_id, calendario_id, google_calendar_id)
  VALUES (v_org, v_conexao, v_cal, 'noc-probe@group') RETURNING id INTO v_vinculo;
"""
    what_lit, guard_lit = _sql_lit(what), _sql_lit(guard_name)
    return GuardProbe(
        id=f"agenda.{probe_id}", product="social-wiring", schema=_SW_SCHEMA, guard_name=guard_name, kind="write_refusal",
        migrations=(_M_AGENDA,), rationale=rationale,
        sql=_do_block(f"""
DECLARE
  v_org uuid; v_cal uuid; v_comp uuid; v_lista uuid; v_tarefa uuid; v_conexao uuid; v_vinculo uuid; v_constraint text;
BEGIN
{setup}  BEGIN
{ops_sql}
    RAISE EXCEPTION 'NOC_PROBE:permitted: {what_lit} succeeded — the guard did not fire';
  EXCEPTION
    WHEN check_violation OR unique_violation THEN
      GET STACKED DIAGNOSTICS v_constraint = CONSTRAINT_NAME;
      IF v_constraint = '{guard_lit}' THEN
        RAISE EXCEPTION 'NOC_PROBE:refused: % refused by %', '{what_lit}', v_constraint;
      END IF;
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: refused by an unexpected constraint %', v_constraint;
    WHEN OTHERS THEN
      IF SQLERRM LIKE 'NOC_PROBE:%' THEN
        RAISE;
      ELSIF SQLERRM LIKE '%{guard_lit}%' THEN
        RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
      END IF;
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
  END;
END;
"""),
    )


_AG_ENUM = "An unknown value is a state nobody handles: the UI, the sync and the metrics read a closed enum."
_AG_DONO = "A personal row without its owner is visible to nobody and editable by everybody's default lookup."
_AG_PADRAO = "Exactly one default per owner: the task<->event link and first-touch defaults pick 'the' default."

_SW_376_PROBES: tuple[GuardProbe, ...] = (
    # calendars
    _ag_probe("calendario.dono_tipo", guard_name="agenda_calendarios_dono_tipo_valido", rationale=_AG_ENUM,
              ops_sql=_ag_ins("agenda_calendarios", dono_tipo="'noc_probe_bogus'"), what="a calendar with an unknown owner type"),
    _ag_probe("calendario.nome", guard_name="agenda_calendarios_nome_nao_vazio", rationale="A calendar without a name cannot be told apart.",
              ops_sql=_ag_ins("agenda_calendarios", nome="'   '"), what="a calendar with a blank name"),
    _ag_probe("calendario.criado_por", guard_name="agenda_calendarios_criado_por_tipo_valido", rationale=_AG_ENUM,
              ops_sql=_ag_ins("agenda_calendarios", criado_por_tipo="'noc_probe_bogus'"), what="a calendar with an unknown creator type"),
    _ag_probe("calendario.dono_usuario", guard_name="agenda_calendarios_dono_usuario", rationale=_AG_DONO,
              ops_sql=_ag_ins("agenda_calendarios", dono_tipo="'usuario'"), what="a personal calendar without its user"),
    _ag_probe("calendario.padrao_unico", guard_name="agenda_calendarios_padrao_uq", rationale=_AG_PADRAO,
              ops_sql=_ag_ins("agenda_calendarios", dono_tipo="'usuario'", dono_user_id=_AG_USER, padrao="true") + "\n"
              + _ag_ins("agenda_calendarios", dono_tipo="'usuario'", dono_user_id=_AG_USER, padrao="true"),
              what="two default calendars for one user"),
    # events
    _ag_probe("compromisso.visibilidade", guard_name="agenda_compromissos_visibilidade_valida", rationale=_AG_ENUM,
              ops_sql=_ag_ins("agenda_compromissos", visibilidade="'noc_probe_bogus'"), what="an event with an unknown visibility"),
    _ag_probe("compromisso.disponibilidade", guard_name="agenda_compromissos_disponibilidade_valida", rationale=_AG_ENUM,
              ops_sql=_ag_ins("agenda_compromissos", disponibilidade="'noc_probe_bogus'"), what="an event with an unknown busy/free"),
    _ag_probe("compromisso.lembretes", guard_name="agenda_compromissos_lembretes_lista",
              rationale="Reminders are planned by iterating a list: an object would plan none, silently.",
              ops_sql=_ag_ins("agenda_compromissos", lembretes="'{}'::jsonb"), what="an event whose reminders are not a list"),
    _ag_probe("compromisso.status", guard_name="agenda_compromissos_status_valido", rationale=_AG_ENUM,
              ops_sql=_ag_ins("agenda_compromissos", status="'noc_probe_bogus'"), what="an event with an unknown status"),
    _ag_probe("compromisso.criado_por", guard_name="agenda_compromissos_criado_por_tipo_valido", rationale=_AG_ENUM,
              ops_sql=_ag_ins("agenda_compromissos", criado_por_tipo="'noc_probe_bogus'"), what="an event with an unknown creator type"),
    _ag_probe("compromisso.origem", guard_name="agenda_compromissos_origem_valida", rationale=_AG_ENUM,
              ops_sql=_ag_ins("agenda_compromissos", origem="'noc_probe_bogus'"), what="an event with an unknown origin"),
    _ag_probe("compromisso.intervalo", guard_name="agenda_compromissos_intervalo",
              rationale="An event ending before it starts breaks the range query and every view's layout.",
              ops_sql=_ag_ins("agenda_compromissos", fim="now() - interval '1 hour'"), what="an event ending before it starts"),
    _ag_probe("compromisso.override_par", guard_name="agenda_compromissos_override_par",
              rationale="An override is (series, original start) or nothing: half of it replaces no instance.",
              ops_sql=_ag_ins("agenda_compromissos", original_inicio="now()"), what="an override without its series"),
    _ag_probe("compromisso.override_sem_rrule", guard_name="agenda_compromissos_override_sem_rrule",
              rationale="An override is one instance: a rule on it would make a series inside a series.",
              ops_sql=_ag_ins("agenda_compromissos", serie_id="v_comp", original_inicio="now()", rrule="'RRULE:FREQ=DAILY'"),
              what="an override carrying its own recurrence rule"),
    _ag_probe("compromisso.override_unico", guard_name="agenda_compromissos_override_uq",
              rationale="Two live overrides of one instance would render the instance twice.",
              ops_sql=_ag_ins("agenda_compromissos", serie_id="v_comp", original_inicio="'2026-12-07T12:00:00Z'") + "\n"
              + _ag_ins("agenda_compromissos", serie_id="v_comp", original_inicio="'2026-12-07T12:00:00Z'"),
              what="two overrides of the same instance"),
    # guests
    _ag_probe("convidado.resposta", guard_name="agenda_convidados_resposta_valida", rationale=_AG_ENUM,
              ops_sql=_ag_ins("agenda_compromisso_convidados", resposta="'noc_probe_bogus'"), what="a guest with an unknown RSVP"),
    _ag_probe("convidado.email_unico", guard_name="agenda_convidados_email_uq",
              rationale="One guest per address per event: a duplicate would get every invitation twice.",
              ops_sql=_ag_ins("agenda_compromisso_convidados") + "\n"
              + _ag_ins("agenda_compromisso_convidados", email="'NOC-PROBE@x.invalid'"), what="the same guest twice (case-insensitive)"),
    # lists
    _ag_probe("lista.dono_tipo", guard_name="agenda_listas_dono_tipo_valido", rationale=_AG_ENUM,
              ops_sql=_ag_ins("agenda_listas", dono_tipo="'noc_probe_bogus'"), what="a list with an unknown owner type"),
    _ag_probe("lista.nome", guard_name="agenda_listas_nome_nao_vazio", rationale="A list without a name cannot be told apart.",
              ops_sql=_ag_ins("agenda_listas", nome="''"), what="a list with a blank name"),
    _ag_probe("lista.criado_por", guard_name="agenda_listas_criado_por_tipo_valido", rationale=_AG_ENUM,
              ops_sql=_ag_ins("agenda_listas", criado_por_tipo="'noc_probe_bogus'"), what="a list with an unknown creator type"),
    _ag_probe("lista.dono_usuario", guard_name="agenda_listas_dono_usuario", rationale=_AG_DONO,
              ops_sql=_ag_ins("agenda_listas", dono_tipo="'usuario'"), what="a personal list without its user"),
    _ag_probe("lista.padrao_unico", guard_name="agenda_listas_padrao_uq", rationale=_AG_PADRAO,
              ops_sql=_ag_ins("agenda_listas", dono_tipo="'usuario'", dono_user_id=_AG_USER, padrao="true") + "\n"
              + _ag_ins("agenda_listas", dono_tipo="'usuario'", dono_user_id=_AG_USER, padrao="true"),
              what="two default lists for one user"),
    # tasks
    _ag_probe("tarefa.duracao", guard_name="agenda_tarefas_duracao_positiva",
              rationale="The linked event's end is start + duration: zero or negative makes an empty or inverted event.",
              ops_sql=_ag_ins("agenda_tarefas", duracao_minutos="0"), what="a task with a zero duration"),
    _ag_probe("tarefa.lembretes", guard_name="agenda_tarefas_lembretes_lista",
              rationale="Reminders are planned by iterating a list: an object would plan none, silently.",
              ops_sql=_ag_ins("agenda_tarefas", lembretes="'{}'::jsonb"), what="a task whose reminders are not a list"),
    _ag_probe("tarefa.criado_por", guard_name="agenda_tarefas_criado_por_tipo_valido", rationale=_AG_ENUM,
              ops_sql=_ag_ins("agenda_tarefas", criado_por_tipo="'noc_probe_bogus'"), what="a task with an unknown creator type"),
    _ag_probe("tarefa.hora_exige_data", guard_name="agenda_tarefas_hora_exige_data",
              rationale="A time without a day places the task (and its event) nowhere.",
              ops_sql=_ag_ins("agenda_tarefas", hora="'10:00'"), what="a task with a time but no date"),
    _ag_probe("tarefa.nao_e_propria_mae", guard_name="agenda_tarefas_nao_e_propria_mae",
              rationale="A task that is its own parent loops every subtask walk.",
              ops_sql=f"    UPDATE {_S}.agenda_tarefas SET pai_id = id WHERE id = v_tarefa;", what="a task made its own parent"),
    _ag_probe("tarefa.compromisso_unico", guard_name="agenda_tarefas_compromisso_uq",
              rationale="The task<->event link is 1:1: two tasks on one event would diverge on every edit.",
              ops_sql=_ag_ins("agenda_tarefas", compromisso_id="v_comp") + "\n" + _ag_ins("agenda_tarefas", compromisso_id="v_comp"),
              what="two tasks linked to the same event"),
    # intent log
    _ag_probe("evento.entidade", guard_name="agenda_eventos_entidade_valida", rationale=_AG_ENUM,
              ops_sql=_ag_ins("agenda_eventos", entidade="'noc_probe_bogus'"), what="an intent on an unknown entity"),
    _ag_probe("evento.intencao", guard_name="agenda_eventos_intencao_valida", rationale=_AG_ENUM,
              ops_sql=_ag_ins("agenda_eventos", intencao="'noc_probe_bogus'"), what="an unknown intent"),
    _ag_probe("evento.origem", guard_name="agenda_eventos_origem_valida", rationale=_AG_ENUM,
              ops_sql=_ag_ins("agenda_eventos", origem="'noc_probe_bogus'"), what="an intent with an unknown origin"),
    _ag_probe("evento.ator_tipo", guard_name="agenda_eventos_ator_tipo_valido", rationale=_AG_ENUM,
              ops_sql=_ag_ins("agenda_eventos", ator_tipo="'noc_probe_bogus'"), what="an intent by an unknown actor type"),
    _ag_probe("evento.append_only", guard_name="agenda_eventos_somente_insercao",
              rationale="The intent log is the agenda's measured history: an intent is never rewritten or deleted.",
              ops_sql=_ag_ins("agenda_eventos") + f"\n    UPDATE {_S}.agenda_eventos SET dados = '{{}}'::jsonb WHERE org_id = v_org;",
              what="an intent row updated in place"),
    # Google connections / mirrors / mapping / outbox
    _ag_probe("conexao.escopo", guard_name="agenda_google_conexoes_escopo_valido", rationale=_AG_ENUM,
              ops_sql=_ag_ins("agenda_google_conexoes", escopo="'noc_probe_bogus'"), what="a Google connection with an unknown scope"),
    _ag_probe("conexao.status", guard_name="agenda_google_conexoes_status_valido", rationale=_AG_ENUM,
              ops_sql=_ag_ins("agenda_google_conexoes", status="'noc_probe_bogus'"), what="a Google connection with an unknown status"),
    _ag_probe("conexao.usuario", guard_name="agenda_google_conexoes_usuario",
              rationale="A personal Google connection without its user would sync someone's calendar into no one's agenda.",
              ops_sql=_ag_ins("agenda_google_conexoes", user_id="NULL"), what="a personal Google connection without its user"),
    _ag_probe("conexao.dono_unico", guard_name="agenda_google_conexoes_dono_uq",
              rationale="One Google account per owner: two connections would push every event twice.",
              ops_sql=_ag_ins("agenda_google_conexoes", user_id=_AG_USER) + "\n" + _ag_ins("agenda_google_conexoes", user_id=_AG_USER),
              what="two Google connections for one user"),
    _ag_probe("vinculo.direcao", guard_name="agenda_google_vinculos_direcao_valida", rationale=_AG_ENUM,
              ops_sql=_ag_ins("agenda_google_vinculos", direcao="'noc_probe_bogus'"), what="a mirror with an unknown direction"),
    _ag_probe("vinculo.convites", guard_name="agenda_google_vinculos_convites_validos",
              rationale="The value is sent verbatim as Google's sendUpdates: an unknown one fails every push.",
              ops_sql=_ag_ins("agenda_google_vinculos", enviar_convites="'noc_probe_bogus'"), what="a mirror with an unknown sendUpdates"),
    _ag_probe("vinculo.unico", guard_name="agenda_google_vinculos_uq",
              rationale="One mirror per (connection, Google calendar): two would push and pull every event twice.",
              ops_sql=_ag_ins("agenda_google_vinculos") + "\n" + _ag_ins("agenda_google_vinculos"), what="the same Google calendar mirrored twice"),
    _ag_probe("mapa.par_unico", guard_name="agenda_compromisso_google_par_uq",
              rationale="One Google event per (event, mirror): a second mapping would duplicate the event in Google.",
              ops_sql=_ag_ins("agenda_compromisso_google") + "\n" + _ag_ins("agenda_compromisso_google", google_event_id="'noc-probe-ev-2'"),
              what="an event mapped twice into one mirror"),
    _ag_probe("mapa.gid_unico", guard_name="agenda_compromisso_google_gid_uq",
              rationale="One Google event maps to one agenda event: two would apply every pulled change to both.",
              ops_sql=_ag_ins("agenda_compromisso_google") + "\n"
              + f"    INSERT INTO {_S}.agenda_compromissos (org_id, calendario_id, titulo, inicio, fim)\n"
              "    VALUES (v_org, v_cal, 'noc probe 2', now(), now() + interval '1 hour') RETURNING id INTO v_comp;\n"
              + _ag_ins("agenda_compromisso_google"), what="one Google event mapped to two agenda events"),
    _ag_probe("pendencia.operacao", guard_name="agenda_sync_pendencias_operacao_valida", rationale=_AG_ENUM,
              ops_sql=_ag_ins("agenda_sync_pendencias", operacao="'noc_probe_bogus'"), what="a push with an unknown operation"),
    _ag_probe("pendencia.convites", guard_name="agenda_sync_pendencias_convites_validos",
              rationale="The value is sent verbatim as Google's sendUpdates: an unknown one fails the push.",
              ops_sql=_ag_ins("agenda_sync_pendencias", enviar_convites="'noc_probe_bogus'"), what="a push with an unknown sendUpdates"),
    _ag_probe("pendencia.status", guard_name="agenda_sync_pendencias_status_valido", rationale=_AG_ENUM,
              ops_sql=_ag_ins("agenda_sync_pendencias", status="'noc_probe_bogus'"), what="a push with an unknown status"),
)


# ---------------------------------------------------------------------------
# Registry — social_wiring meeting feedback / config CHECKs (391, F1-C2).
# ---------------------------------------------------------------------------

_MEETING_MIGRATION = ("391_ads_meeting_brief.sql",)
_MEETING_FIXTURE_FROM = f"{_SW_SCHEMA}.dec_sessions"
_MEETING_FIXTURE_DESC = f"no row in {_SW_SCHEMA}.dec_sessions to attach a probe meeting row to"


def _meeting_probe(probe_id: str, guard_name: str, table: str, columns_sql: str, values_sql: str, rationale: str,
                   migrations: tuple[str, ...] = _MEETING_MIGRATION) -> GuardProbe:
    return GuardProbe(
        id=probe_id,
        product="social-wiring",
        schema=_SW_SCHEMA,
        guard_name=guard_name,
        kind="write_refusal",
        migrations=migrations,
        rationale=rationale,
        sql=_insert_check_probe(
            schema=_SW_SCHEMA,
            table=table,
            columns_sql=columns_sql,
            values_sql=values_sql,
            fixture_from=_MEETING_FIXTURE_FROM,
            fixture_description=_MEETING_FIXTURE_DESC,
            guard_fragment=f'constraint "{guard_name}"',
        ),
    )


_MEETING_FEEDBACK_COLS = "org_id, session_id, week_start, imovel_code, quality, reason"
_MEETING_PROBES: tuple[GuardProbe, ...] = (
    _meeting_probe(
        "ads_meeting_feedback.quality.allowed_values", guard_name="ads_meeting_feedback_quality", table="ads_meeting_feedback",
        columns_sql=_MEETING_FEEDBACK_COLS, values_sql="org_id, id, current_date, 'NOC_PROBE', 'otimo', 'outro'",
        rationale="One's lead-quality verdict is the closed enum bom|misto|ruim: a free value would break every per-property quality metric.",
    ),
    _meeting_probe(
        "ads_meeting_feedback.reason.allowed_values", guard_name="ads_meeting_feedback_reason", table="ads_meeting_feedback",
        columns_sql=_MEETING_FEEDBACK_COLS, values_sql="org_id, id, current_date, 'NOC_PROBE', 'bom', 'texto livre'",
        rationale="The quality reason is a closed enum: free text could carry lead data (LGPD) and cannot be aggregated.",
    ),
    _meeting_probe(
        "ads_meeting_configs.version.positive", guard_name="ads_meeting_configs_positive", table="ads_meeting_configs",
        columns_sql="org_id, version, config, fingerprint", values_sql="org_id, 0, '{}'::jsonb, 'NOC_PROBE'",
        rationale="Config versions start at 1 (0 is the in-code default): a 0 row would shadow the defaults with an unreviewed snapshot.",
    ),
    _meeting_probe(
        "ads_meeting_events.event_type.allowed_values", guard_name="ads_meeting_events_type", table="ads_meeting_events",
        columns_sql="org_id, session_id, event_type", values_sql="org_id, id, 'encerrar'",
        rationale="A meeting's state is derived from its latest lifecycle event: only closed|reopened may exist, or the state is undefined.",
        migrations=("402_ads_meeting_lifecycle.sql",),
    ),
)


def _pre_venda_unique_probe(*, probe_id: str, table: str, guard_name: str, columns: str, first_values: str, second_values: str, rationale: str) -> GuardProbe:
    """Two inserts of the same key into a pre_venda table inside the rolled-back probe transaction; the second must hit the named unique index.
    Self-provisioning (no FK, no ambient row): the uuids are generated inside the block."""
    return GuardProbe(
        id=probe_id,
        product="social-wiring",
        schema=_SW_SCHEMA,
        guard_name=guard_name,
        kind="write_refusal",
        migrations=("407_pre_venda.sql",),
        rationale=rationale,
        sql=_do_block(f"""
DECLARE
  v_org uuid := gen_random_uuid();
  v_key uuid := gen_random_uuid();
BEGIN
  IF to_regclass('{_SW_SCHEMA}.{table}') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: {_SW_SCHEMA}.{table} does not exist yet (migration 407 not applied)';
  END IF;
  BEGIN
    INSERT INTO {_SW_SCHEMA}.{table} ({columns}) VALUES ({first_values});
    INSERT INTO {_SW_SCHEMA}.{table} ({columns}) VALUES ({second_values});
    RAISE EXCEPTION 'NOC_PROBE:permitted: second insert of the same key succeeded — the unique guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{guard_name}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
    )


def _pre_venda_check_probe(*, probe_id: str, guard_name: str, columns: str, values: str, rationale: str, migration: str) -> GuardProbe:
    """One insert into pre_venda_casos that the named CHECK must refuse, inside the rolled-back probe transaction.
    Self-provisioning (no FK, no ambient row): the uuids are generated inside the block."""
    return GuardProbe(
        id=probe_id,
        product="social-wiring",
        schema=_SW_SCHEMA,
        guard_name=guard_name,
        kind="write_refusal",
        migrations=(migration,),
        rationale=rationale,
        sql=_do_block(f"""
DECLARE
  v_org uuid := gen_random_uuid();
  v_key uuid := gen_random_uuid();
BEGIN
  IF to_regclass('{_SW_SCHEMA}.pre_venda_casos') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: {_SW_SCHEMA}.pre_venda_casos does not exist yet (migration 407 not applied)';
  END IF;
  BEGIN
    INSERT INTO {_SW_SCHEMA}.pre_venda_casos ({columns}) VALUES ({values});
    RAISE EXCEPTION 'NOC_PROBE:permitted: the row went in — the CHECK did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{guard_name}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
    )


_PRE_VENDA_CASOS_COLUNAS = "org_id, caso_id, cliente_id, situacao, entrou_em, topo_em, situacao_desde, terminal, atualizado_em"

_PRE_VENDA_PROBES: tuple[GuardProbe, ...] = (
    _pre_venda_unique_probe(
        probe_id="pre_venda_casos.aberto_por_pessoa.unique",
        table="pre_venda_casos",
        guard_name="uq_pre_venda_casos_aberto_por_pessoa",
        columns="org_id, caso_id, cliente_id, situacao, entrou_em, topo_em, situacao_desde, terminal, atualizado_em",
        first_values="v_org, gen_random_uuid(), v_key, 'novo', now(), now(), now(), false, now()",
        second_values="v_org, gen_random_uuid(), v_key, 'novo', now(), now(), now(), false, now()",
        rationale="A person has at most one OPEN case; a second open case for the same (org, person) is refused so intake and a merge can never fork the conversation.",
    ),
    _pre_venda_unique_probe(
        probe_id="pre_venda_papeis.ativo.unique",
        table="pre_venda_papeis",
        guard_name="uq_pre_venda_papeis_ativo",
        columns="org_id, user_id, papel",
        first_values="v_org, v_key, 'coordenacao'",
        second_values="v_org, v_key, 'coordenacao'",
        rationale="A stored role is granted once per (org, user, role) while active, so revoking it once really removes it.",
    ),
    _pre_venda_check_probe(
        probe_id="pre_venda_casos.situacao.check",
        guard_name="pre_venda_casos_situacao_check",
        columns=_PRE_VENDA_CASOS_COLUNAS,
        values="v_org, gen_random_uuid(), v_key, 'bogus', now(), now(), now(), false, now()",
        rationale="A case sits in one of the board's columns (including the credit one, 411); a made-up situation is refused so a stray event can never park a lead off the board.",
        migration="411_pre_venda_credito.sql",
    ),
    _pre_venda_check_probe(
        probe_id="pre_venda_casos.credito_origem.check",
        guard_name="pre_venda_casos_credito_origem_check",
        columns=_PRE_VENDA_CASOS_COLUNAS + ", credito_aprovado_origem",
        values="v_org, gen_random_uuid(), v_key, 'credito', now(), now(), now(), false, now(), 'bogus'",
        rationale="The origin of an approved credit is the bank's own app or the agency (banco|conosco); anything else is refused so the origin the proposal carries over is always one of the two.",
        migration="411_pre_venda_credito.sql",
    ),
)


# --- agents 100 (Bia v0 S6): conversations per user, deferred approvals, proposals, per-agent cost ----------------------
# Every probe self-provisions a throwaway agent + private conversation inside the rolled-back transaction, then attempts the
# forbidden operation. `migrations=("100_...",)` parks them as pending_migration until 100 is applied (never a false red).
_BIA_MIGRATIONS = ("100_bia_v0_schema.sql",)
_BIA_HASH = "'" + "a" * 64 + "'"
_BIA_SETUP = f"""
  v_org uuid := gen_random_uuid();
  v_u1 uuid := gen_random_uuid();
  v_u2 uuid := gen_random_uuid();
  v_agent uuid;
  v_c uuid;
  v_x uuid;"""
_BIA_PROVISION = f"""
  IF to_regclass('{_AGENTS_SCHEMA}.bia_propostas') IS NULL THEN
    RAISE EXCEPTION 'NOC_PROBE:no_fixture: {_AGENTS_SCHEMA}.bia_propostas does not exist (migration 100 not applied)';
  END IF;
  INSERT INTO {_AGENTS_SCHEMA}.agents (org_id, key, nome, runtime, ativo) VALUES (v_org, 'noc-probe-bia', 'Probe', 'llm', true)
  RETURNING id INTO v_agent;
  INSERT INTO {_AGENTS_SCHEMA}.conversations (org_id, agent_id, owner_user_id, titulo, privada_ao_dono)
  VALUES (v_org, v_agent, v_u1, 'noc probe', true) RETURNING id INTO v_c;"""


def _bia_probe(*, probe_id: str, guard_name: str, fragment: str, op_sql: str, permitted: str, rationale: str) -> GuardProbe:
    return GuardProbe(
        id=probe_id,
        product="agents",
        schema=_AGENTS_SCHEMA,
        guard_name=guard_name,
        kind="write_refusal",
        migrations=_BIA_MIGRATIONS,
        rationale=rationale,
        sql=_do_block(f"""
DECLARE{_BIA_SETUP}
BEGIN{_BIA_PROVISION}
  BEGIN
    {op_sql.strip()}
    RAISE EXCEPTION 'NOC_PROBE:permitted: {permitted} - the guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{fragment}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
    )


_BIA_PROPOR = (
    f"PERFORM {_AGENTS_SCHEMA}.bia_aprovacao_propor(v_org, v_u1, v_c, 'nota', '{{\"texto\": \"x\"}}'::jsonb, {_BIA_HASH}, 'r');"
)
_BIA_PROPOSTA_INS = (
    f"INSERT INTO {_AGENTS_SCHEMA}.bia_propostas (org_id, origem, observacao, numeros, fontes, sugestao, impacto, se_recusar, chave_tema) "
    "VALUES (v_org, 'resumo_diario', 'o', '[{\"rotulo\": \"x\"}]', '[{\"tipo\": \"f\"}]', 's', 'i', 'n', 'noc-probe-tema')"
)

# (table, SQL that makes one row exist in it, the UPDATE to attempt) -- each table has its own rendered
# guard_<table>_append_only (guc_carveout_guard_sql); the erase path is the only DELETE it allows.
_BIA_APPEND_ONLY: tuple[tuple[str, str, str], ...] = (
    ("conversa_eventos", "", "UPDATE {s}.conversa_eventos SET tipo = 'arquivada' WHERE conversa_id = v_c;"),
    (
        "conversa_avaliacoes",
        "INSERT INTO {s}.conversa_avaliacoes (org_id, conversa_id, usuario_id, nota, motivo) VALUES (v_org, v_c, v_u1, 5, 'concluido');",
        "UPDATE {s}.conversa_avaliacoes SET nota = 1 WHERE conversa_id = v_c;",
    ),
    (
        "approval_eventos",
        f"{_BIA_PROPOR}",
        "UPDATE {s}.approval_eventos SET tipo = 'recusada' WHERE org_id = v_org;",
    ),
    (
        "bia_proposta_eventos",
        f"{_BIA_PROPOSTA_INS};",
        "UPDATE {s}.bia_proposta_eventos SET tipo = 'expirada' WHERE org_id = v_org;",
    ),
    (
        "bia_aviso_eventos",
        "PERFORM {s}.bia_aviso_registrar(v_org, 'noc probe', NULL, 'sinalizar_melhoria', 'obs', 'noc-probe');",
        "UPDATE {s}.bia_aviso_eventos SET tipo = 'entregue' WHERE org_id = v_org;",
    ),
    (
        "agente_custos",
        "INSERT INTO {s}.agente_custos (org_id, agent_key, origem, correlation_id, modelo, custo_usd) VALUES (v_org, 'noc-probe-bia', 'turno', 'noc-probe-ao', 'm', 1);",
        "UPDATE {s}.agente_custos SET custo_usd = 0 WHERE org_id = v_org;",
    ),
    (
        "agente_orcamento_eventos",
        "PERFORM {s}.agente_orcamento_marcar(v_org, 'noc-probe-bia', 'aviso', 16, 20);",
        "UPDATE {s}.agente_orcamento_eventos SET custo_usd = 0 WHERE org_id = v_org;",
    ),
    (
        "bia_configuracao_eventos",
        "INSERT INTO {s}.bia_configuracoes (org_id, ligada) VALUES (v_org, true);",
        "UPDATE {s}.bia_configuracao_eventos SET tipo = 'desligada' WHERE org_id = v_org;",
    ),
    (
        "agent_message_feedback",
        "INSERT INTO {s}.messages (org_id, conversation_id, role, texto, usuario_dono) VALUES (v_org, v_c, 'assistant', 'r', v_u1) RETURNING id INTO v_x;\n"
        "    INSERT INTO {s}.agent_message_feedback (org_id, message_id, nota, user_id, origem) VALUES (v_org, v_x, 'like', v_u1, 'assistant');",
        "UPDATE {s}.agent_message_feedback SET nota = 'dislike' WHERE message_id = v_x;",
    ),
)

def _bia_append_only_probe(table: str, *, guard_name: str) -> GuardProbe:
    setup, update = next((su, up) for t, su, up in _BIA_APPEND_ONLY if t == table)
    return _bia_probe(
        probe_id=f"agents.bia.{table}.append_only",
        guard_name=guard_name,  # a literal at every call site: the keeper reads guard_name as data (ast)
        fragment="append-only",
        op_sql=(setup.replace("{s}", _AGENTS_SCHEMA) + "\n    " if setup else "") + update.replace("{s}", _AGENTS_SCHEMA),
        permitted=f"UPDATE on the append-only {table} succeeded",
        rationale=f"EOA: {table} is an immutable record (who/when/what); an UPDATE would rewrite history. Only the erasure path (GUC) may delete.",
    )


_AGENTS_BIA_PROBES: tuple[GuardProbe, ...] = (
    _bia_append_only_probe("conversa_eventos", guard_name="guard_conversa_eventos_append_only"),
    _bia_append_only_probe("conversa_avaliacoes", guard_name="guard_conversa_avaliacoes_append_only"),
    _bia_append_only_probe("approval_eventos", guard_name="guard_approval_eventos_append_only"),
    _bia_append_only_probe("bia_proposta_eventos", guard_name="guard_bia_proposta_eventos_append_only"),
    _bia_append_only_probe("bia_aviso_eventos", guard_name="guard_bia_aviso_eventos_append_only"),
    _bia_append_only_probe("agente_custos", guard_name="guard_agente_custos_append_only"),
    _bia_append_only_probe("agente_orcamento_eventos", guard_name="guard_agente_orcamento_eventos_append_only"),
    _bia_append_only_probe("bia_configuracao_eventos", guard_name="guard_bia_configuracao_eventos_append_only"),
    _bia_append_only_probe("agent_message_feedback", guard_name="guard_agent_message_feedback_append_only"),
    _bia_probe(
        probe_id="agents.bia.conversation_owner_binding",
        guard_name="uq_agents_conversations_id_owner",
        fragment="violates foreign key constraint",
        op_sql=f"INSERT INTO {_AGENTS_SCHEMA}.conversa_eventos (org_id, conversa_id, usuario_id, tipo) VALUES (v_org, v_c, v_u2, 'arquivada');",
        permitted="an event naming another user as the conversation owner was inserted",
        rationale="(id, owner_user_id) is the target of the composite FKs binding events/messages/ratings to the conversation's real owner; a foreign owner must be refused (the unique index is what makes that FK possible).",
    ),
    _bia_probe(
        probe_id="agents.bia.owner_never_changes",
        guard_name="bia_guard_conversa_dono",
        fragment="keeps its owner",
        op_sql=f"UPDATE {_AGENTS_SCHEMA}.conversations SET owner_user_id = v_u2 WHERE id = v_c;",
        permitted="the owner of a private conversation was reassigned",
        rationale="Per-user isolation: a private Bia conversation never changes hands.",
    ),
    _bia_probe(
        probe_id="agents.bia.message_client_id_unique",
        guard_name="uq_agents_messages_cliente_id",
        fragment="uq_agents_messages_cliente_id",
        op_sql=(
            f"INSERT INTO {_AGENTS_SCHEMA}.messages (org_id, conversation_id, role, texto, usuario_dono, mensagem_cliente_id) "
            "VALUES (v_org, v_c, 'user', 'a', v_u1, 'd1000000-0000-4000-8000-000000000001');\n"
            f"    INSERT INTO {_AGENTS_SCHEMA}.messages (org_id, conversation_id, role, texto, usuario_dono, mensagem_cliente_id) "
            "VALUES (v_org, v_c, 'user', 'b', v_u1, 'd1000000-0000-4000-8000-000000000001');"
        ),
        permitted="two messages with the same browser message id were accepted",
        rationale="The browser's own message id makes a double send a duplicate instead of two turns.",
    ),
    _bia_probe(
        probe_id="agents.bia.message_carries_owner",
        guard_name="bia_guard_mensagem_dono",
        fragment="carries its owner",
        op_sql=f"INSERT INTO {_AGENTS_SCHEMA}.messages (org_id, conversation_id, role, texto) VALUES (v_org, v_c, 'user', 'x');",
        permitted="a message of a private conversation without its owner was inserted",
        rationale="A message of a private conversation must say whose it is, so no read path can return it to another user.",
    ),
    _bia_probe(
        probe_id="agents.bia.approval_one_pending_card",
        guard_name="uq_agents_approvals_diferida_pendente",
        fragment="uq_agents_approvals_diferida_pendente",
        op_sql=_BIA_PROPOR + "\n    " + _BIA_PROPOR,
        permitted="two identical pending confirmation cards were created",
        rationale="A double 'propor' must not stack two live cards for the same request.",
    ),
    _bia_probe(
        probe_id="agents.bia.approval_deferred_validity_max_15_minutes",
        guard_name="approvals_diferida_check",
        fragment="approvals_diferida_check",
        op_sql=(
            f"INSERT INTO {_AGENTS_SCHEMA}.approvals (org_id, conversation_id, tool_name, tool_input, resumo, requested_by, "
            "instance_id, modo, acao, usuario_id, payload_sha256, expira_em, estado) "
            "VALUES (v_org, v_c, 'propor_nota', '{}'::jsonb, 'r', v_u1, 'diferida', 'diferida', 'nota', v_u1, "
            f"{_BIA_HASH}, now() + INTERVAL '2 hours', 'pendente');"
        ),
        permitted="a deferred confirmation card valid for longer than 15 minutes was inserted",
        rationale="A deferred card dies by itself after 15 minutes of server clock; the table refuses a longer validity.",
    ),
    _bia_probe(
        probe_id="agents.bia.approval_state_machine",
        guard_name="bia_aprovacao_ciclo",
        fragment="is not allowed",
        op_sql=(
            _BIA_PROPOR
            + f"\n    PERFORM {_AGENTS_SCHEMA}.bia_aprovacao_recusar(v_org, (SELECT id FROM {_AGENTS_SCHEMA}.approvals WHERE conversation_id = v_c AND modo = 'diferida'), v_u1);"
            + f"\n    UPDATE {_AGENTS_SCHEMA}.approvals SET estado = 'pendente' WHERE conversation_id = v_c AND modo = 'diferida';"
        ),
        permitted="a refused confirmation card was reopened",
        rationale="A decided card is terminal: it cannot be reopened (the single consumption is what the 15-minute confirm relies on).",
    ),
    _bia_probe(
        probe_id="agents.bia.proposal_one_live_per_theme",
        guard_name="uq_bia_propostas_tema_vivo",
        fragment="uq_bia_propostas_tema_vivo",
        op_sql=_BIA_PROPOSTA_INS + ";\n    " + _BIA_PROPOSTA_INS + ";",
        permitted="two live proposals on the same theme were accepted",
        rationale="The same theme never has two live proposals; a refusal frees it only as a new row.",
    ),
    _bia_probe(
        probe_id="agents.bia.proposal_state_machine",
        guard_name="bia_proposta_ciclo",
        fragment="is not allowed",
        op_sql=(
            _BIA_PROPOSTA_INS
            + f";\n    UPDATE {_AGENTS_SCHEMA}.bia_propostas SET estado = 'aprovada' WHERE org_id = v_org;"
        ),
        permitted="a proposal jumped from gerada to aprovada without being presented",
        rationale="A proposal must be presented before it can be decided; the owner-only flow cannot be skipped.",
    ),
    _bia_probe(
        probe_id="agents.bia.cost_stamp_idempotent",
        guard_name="uq_agente_custos_chamada",
        fragment="uq_agente_custos_chamada",
        op_sql=(
            f"INSERT INTO {_AGENTS_SCHEMA}.agente_custos (org_id, agent_key, origem, correlation_id, modelo, custo_usd) "
            "VALUES (v_org, 'noc-probe-bia', 'turno', 'noc-probe-1', 'm', 1);\n"
            f"    INSERT INTO {_AGENTS_SCHEMA}.agente_custos (org_id, agent_key, origem, correlation_id, modelo, custo_usd) "
            "VALUES (v_org, 'noc-probe-bia', 'turno', 'noc-probe-1', 'm', 1);"
        ),
        permitted="the same model call was stamped twice in the cost ledger",
        rationale="A retried stamp must not double-count spend against the per-agent monthly cap.",
    ),
)


# ---------------------------------------------------------------------------
# Registry — social_wiring.atendimento_negocio_eventos (425, negocio fechado / sinal / distrato).
# Self-provisioning: the table has no FK, so each probe needs only a probe-owned org.
# ---------------------------------------------------------------------------

_NEGOCIO_MIGRATIONS = ("425_negocio_fechamento.sql",)
_NEGOCIO_TABLE = f"{_SW_SCHEMA}.atendimento_negocio_eventos"


def _negocio_probe(*, id: str, guard_name: str, rationale: str, inserts: tuple[str, ...], permitted: str) -> GuardProbe:
    """A write_refusal probe on the negocio event table: run `inserts` (each a
    `(cols) VALUES (...)` tail; `v_org`, `v_ref` and `v_atd` are in scope) and
    expect the named guard to refuse the last one."""
    body = "".join(f"    INSERT INTO {_NEGOCIO_TABLE} {ins};\n" for ins in inserts)
    return GuardProbe(
        id=id,
        product="social-wiring",
        schema=_SW_SCHEMA,
        guard_name=guard_name,
        kind="write_refusal",
        migrations=_NEGOCIO_MIGRATIONS,
        rationale=rationale,
        sql=_do_block(f"""
DECLARE
  v_org uuid;
  v_ref uuid := gen_random_uuid();
  v_atd uuid := gen_random_uuid();
BEGIN
{_probe_own_org_sql('v_org')}  BEGIN
{body}    RAISE EXCEPTION 'NOC_PROBE:permitted: {permitted}';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{guard_name}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
    )


_NEGOCIO_PROBES: tuple[GuardProbe, ...] = (
    _negocio_probe(
        id="atendimento_negocio_eventos.forma.check",
        guard_name="negocio_evento_forma",
        rationale=(
            "Each event type carries the facts that make it a fact: a sinal confirmation without a parcela or a "
            "positive valor, or a distrato without who cancelled and the money, would close or cancel a deal with "
            "nothing to audit. The SQL writers fill them; this CHECK refuses any other writer that does not."
        ),
        inserts=(
            "(org_id, atendimento_id, tipo, parcela_id, valor) VALUES (v_org, v_atd, 'sinal_pagamento_confirmado', v_ref, 0)",
        ),
        permitted="a sinal confirmation with valor 0 was inserted — the shape check did not fire",
    ),
    _negocio_probe(
        id="atendimento_negocio_eventos.contrato_assinado.unique",
        guard_name="uq_negocio_eventos_contrato_assinado",
        rationale=(
            "The signing trigger and the backfill both write contrato_assinado with ON CONFLICT DO NOTHING; this "
            "index is what makes a re-signed (status flipped again) contract record its signature exactly once."
        ),
        inserts=(
            "(org_id, atendimento_id, tipo, contrato_id) VALUES (v_org, v_atd, 'contrato_assinado', v_ref)",
            "(org_id, atendimento_id, tipo, contrato_id) VALUES (v_org, v_atd, 'contrato_assinado', v_ref)",
        ),
        permitted="two contrato_assinado events for one contract both inserted — the unique guard did not fire",
    ),
    _negocio_probe(
        id="atendimento_negocio_eventos.estorno.unique",
        guard_name="uq_negocio_eventos_estorno",
        rationale=(
            "A confirmation can be reverted once; the function checks under an advisory lock, this index is what "
            "keeps a second estorno of the same confirmation out under any other writer."
        ),
        inserts=(
            "(org_id, atendimento_id, tipo, evento_ref_id, motivo) VALUES (v_org, v_atd, 'sinal_pagamento_estornado', v_ref, 'noc-probe')",
            "(org_id, atendimento_id, tipo, evento_ref_id, motivo) VALUES (v_org, v_atd, 'sinal_pagamento_estornado', v_ref, 'noc-probe')",
        ),
        permitted="two estornos of one confirmation both inserted — the unique guard did not fire",
    ),
    _negocio_probe(
        id="atendimento_negocio_eventos.distrato.unique",
        guard_name="uq_negocio_eventos_distrato",
        rationale=(
            "A distrato is terminal and its money (sinal retido / multa) is counted once in the metrics; this index "
            "is what refuses a second distrato of the same deal."
        ),
        inserts=(
            "(org_id, atendimento_id, tipo, parte_desistente, sinal_valor, sinal_retido, multa_valor) "
            "VALUES (v_org, v_atd, 'negocio_distratado', 'comprador', 10, true, 0)",
            "(org_id, atendimento_id, tipo, parte_desistente, sinal_valor, sinal_retido, multa_valor) "
            "VALUES (v_org, v_atd, 'negocio_distratado', 'vendedor', 10, false, 10)",
        ),
        permitted="two distratos of one deal both inserted — the unique guard did not fire",
    ),
)


# ---------------------------------------------------------------------------
# Registry — lead reports (migration 422): frozen runs, period CHECK, one scheduled run per period. The append-only
# `lead_relatorio_eventos` is a seed fact-log render: its probes are derived from the marker (`derive_fact_log_probes`).
# ---------------------------------------------------------------------------
# Self-provisioning: `org_id` carries no FK on these tables, so each probe inserts its own throwaway rows (rolled back).

_LEAD_REL_MIGRATIONS = ("422_leads_planilha_substituta.sql",)
#: `no_fixture` (never a false refusal) when migration 422 is not applied.
_LEAD_REL_FIXTURE = _table_fixture_check(f"{_SW_SCHEMA}.lead_relatorios")
_LEAD_REL_INSERT = (
    f"INSERT INTO {_SW_SCHEMA}.lead_relatorios (id, org_id, kind, periodo_inicio, periodo_fim, payload, origem)"
)


def _lead_rel_probe(*, probe_id: str, guard_name: str, fragment: str, setup_and_op: str, what: str, rationale: str) -> GuardProbe:
    frag, what_lit = _sql_lit(fragment), _sql_lit(what)
    return GuardProbe(
        id=probe_id, product="social-wiring", schema=_SW_SCHEMA, guard_name=guard_name, kind="write_refusal",
        migrations=_LEAD_REL_MIGRATIONS, rationale=rationale,
        sql=_do_block(f"""
DECLARE
  v_id uuid := gen_random_uuid();
BEGIN
{_LEAD_REL_FIXTURE}  BEGIN
{setup_and_op}
    RAISE EXCEPTION 'NOC_PROBE:permitted: {what_lit} succeeded — the guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{frag}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
    )


_LEAD_REL_ROW = (
    f"    {_LEAD_REL_INSERT}\n"
    "    VALUES (v_id, gen_random_uuid(), 'personalizado', DATE '2026-01-01', DATE '2026-01-31', '{}'::jsonb, 'manual');"
)
_LEAD_RELATORIOS_PROBES: tuple[GuardProbe, ...] = (
    _lead_rel_probe(
        probe_id="lead_relatorios.update_refused", guard_name="lead_relatorios_congelado", fragment="congelado",
        setup_and_op=_LEAD_REL_ROW + f"\n    UPDATE {_SW_SCHEMA}.lead_relatorios SET payload = '{{\"x\":1}}'::jsonb WHERE id = v_id;",
        what="UPDATE of a generated lead report",
        rationale="A report run is a dated fact: its computed payload is frozen so the number the owner read never changes later.",
    ),
    _lead_rel_probe(
        probe_id="lead_relatorios.delete_refused", guard_name="lead_relatorios_congelado", fragment="não é apagado",
        setup_and_op=_LEAD_REL_ROW + f"\n    DELETE FROM {_SW_SCHEMA}.lead_relatorios WHERE id = v_id;",
        what="DELETE of a generated lead report",
        rationale="A generated report is never deleted: events and deliveries reference it and it is the audit of what was read.",
    ),
    _lead_rel_probe(
        probe_id="lead_relatorios.periodo_ordenado_check", guard_name="lead_relatorios_periodo_ordenado",
        fragment='constraint "lead_relatorios_periodo_ordenado"',
        setup_and_op=(
            f"    {_LEAD_REL_INSERT}\n"
            "    VALUES (v_id, gen_random_uuid(), 'personalizado', DATE '2026-02-01', DATE '2026-01-01', '{}'::jsonb, 'manual');"
        ),
        what="INSERT of a report whose period ends before it starts",
        rationale="A report period must not end before it starts (the computation and every comparison window assume it).",
    ),
    _lead_rel_probe(
        probe_id="lead_relatorios.agendado_unico", guard_name="uq_sw_lead_relatorios_agendado",
        fragment="uq_sw_lead_relatorios_agendado",
        setup_and_op=(
            f"    {_LEAD_REL_INSERT}\n"
            "    VALUES (gen_random_uuid(), v_id, 'mensal', DATE '2026-01-01', DATE '2026-01-31', '{}'::jsonb, 'agendado');\n"
            f"    {_LEAD_REL_INSERT}\n"
            "    VALUES (gen_random_uuid(), v_id, 'mensal', DATE '2026-01-01', DATE '2026-01-31', '{}'::jsonb, 'agendado');"
        ),
        what="second scheduled report for the same org, kind and period",
        rationale="A restarted or misfired job must find the run it already made, never produce (and deliver) a second one.",
    ),
)


_LEAD_FUNIL_MIGRATIONS = ("433_lead_pessoa_intencao.sql",)
#: `no_fixture` (never a false refusal) while migration 433 is not applied: its own log table is the marker.
_LEAD_FUNIL_FIXTURE = _table_fixture_check(f"{_SW_SCHEMA}.lead_funil_events")


def _lead_funil_probe(*, probe_id: str, guard_name: str, fragment: str, setup_and_op: str, what: str, rationale: str) -> GuardProbe:
    frag, what_lit = _sql_lit(fragment), _sql_lit(what)
    return GuardProbe(
        id=probe_id, product="social-wiring", schema=_SW_SCHEMA, guard_name=guard_name, kind="write_refusal",
        migrations=_LEAD_FUNIL_MIGRATIONS, rationale=rationale,
        sql=_do_block(f"""
DECLARE
  v_org uuid := gen_random_uuid();
  v_cliente uuid := gen_random_uuid();
BEGIN
{_LEAD_FUNIL_FIXTURE}  BEGIN
{setup_and_op}
    RAISE EXCEPTION 'NOC_PROBE:permitted: {what_lit} succeeded — the guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{frag}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
    )


_LEAD_FUNIL_PROBES: tuple[GuardProbe, ...] = (
    _lead_funil_probe(
        probe_id="leads.funil_valido_check", guard_name="leads_funil_valido", fragment='constraint "leads_funil_valido"',
        setup_and_op=(
            f"    INSERT INTO {_SW_SCHEMA}.leads (org_id, data_entrada, funil) VALUES (v_org, DATE '2026-01-01', 'vender:fechado');"
        ),
        what="INSERT of a lead whose stage belongs to the other intention",
        rationale="A lead's stage must be one of ITS intention's stages (owner decision 2026-12-16); reports group by intention x stage.",
    ),
    _lead_funil_probe(
        probe_id="leads.cliente_mesma_org", guard_name="guard_leads_cliente_mesma_org", fragment="nao pertence a org do lead",
        setup_and_op=(
            f"    INSERT INTO {_SW_SCHEMA}.clientes (id, org_id) VALUES (v_cliente, gen_random_uuid());\n"
            f"    INSERT INTO {_SW_SCHEMA}.leads (org_id, data_entrada, cliente_id) VALUES (v_org, DATE '2026-01-01', v_cliente);"
        ),
        what="INSERT of a lead pointing to a person of another org",
        rationale="A lead may only point to a person of its own org: the person's documents and history never cross orgs.",
    ),
)


# ---------------------------------------------------------------------------
# Registry — document boxes (migration 435): the product CHECKs of the two fact logs (their immutability / erasure
# probes are derived from the seed fact-log marker), one person / imóvel row per legacy row, the entry-origin CHECK and
# the legacy rows' FKs to their destination. Self-provisioning where the table carries no FK (rolled back).
# ---------------------------------------------------------------------------

_DOC_CAIXA_MIGRATIONS = ("435_documentos_caixa.sql",)
_DOC_CAIXA_FIXTURE = _table_fixture_check(f"{_SW_SCHEMA}.documento_caixa_eventos")
_DOC_CAIXA_EVENTO = (
    f"    INSERT INTO {_SW_SCHEMA}.documento_caixa_eventos (id, org_id, tipo_evento, caixa, tipo_documento, tabela, documento_id)\n"
    "    VALUES (v_id, gen_random_uuid(), 'documento_guardado', 'pessoa', 'rg', 'cliente_documentos', gen_random_uuid());"
)
_DOC_CAIXA_LOTE = (
    f"    INSERT INTO {_SW_SCHEMA}.documento_caixa_lotes (id, org_id, pessoas, documentos_movidos)\n"
    "    VALUES (v_id, gen_random_uuid(), 1, 1);"
)


def _doc_caixa_probe(*, probe_id: str, guard_name: str, fragment: str, setup_and_op: str, what: str,
                     rationale: str, migrations: tuple[str, ...] = _DOC_CAIXA_MIGRATIONS,
                     fixture: str = _DOC_CAIXA_FIXTURE) -> GuardProbe:
    frag, what_lit = _sql_lit(fragment), _sql_lit(what)
    return GuardProbe(
        id=probe_id, product="social-wiring", schema=_SW_SCHEMA, guard_name=guard_name, kind="write_refusal",
        migrations=migrations, rationale=rationale,
        sql=_do_block(f"""
DECLARE
  v_id uuid := gen_random_uuid();
BEGIN
{fixture}  BEGIN
{setup_and_op}
    RAISE EXCEPTION 'NOC_PROBE:permitted: {what_lit} succeeded — the guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' OR SQLERRM LIKE 'NOC_PROBE:no_fixture:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{frag}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
    )


_DOC_CAIXA_PROBES: tuple[GuardProbe, ...] = (
    _doc_caixa_probe(
        probe_id="documento_caixa_eventos.caixa_check", guard_name="documento_caixa_eventos_caixa_check",
        fragment="documento_caixa_eventos_caixa_check",
        setup_and_op=_DOC_CAIXA_EVENTO.replace("'pessoa'", "'gaveta'"),
        what="INSERT of an event naming a box that does not exist",
        rationale="There are exactly four boxes (pessoa, empresa, imovel, negociacao); telemetry by box must not fork.",
    ),
    _doc_caixa_probe(
        probe_id="documento_caixa_eventos.tipo_evento_check", guard_name="documento_caixa_eventos_tipo_evento_check",
        fragment="documento_caixa_eventos_tipo_evento_check",
        setup_and_op=_DOC_CAIXA_EVENTO.replace("'documento_guardado'", "'documento_sumiu'"),
        what="INSERT of an event with an unknown type",
        rationale="The event vocabulary is closed (guardado | movido) so every reader knows every event.",
    ),
    _doc_caixa_probe(
        probe_id="documento_caixa_lotes.pessoas_check", guard_name="documento_caixa_lotes_pessoas_check",
        fragment="documento_caixa_lotes_pessoas_check",
        setup_and_op=_DOC_CAIXA_LOTE.replace("gen_random_uuid(), 1, 1", "gen_random_uuid(), -1, 1"),
        what="INSERT of a move run with a negative person count",
        rationale="Each confirmed run records how many people it covered; a negative count would corrupt the telemetry.",
    ),
    _doc_caixa_probe(
        probe_id="documento_caixa_lotes.movidos_check", guard_name="documento_caixa_lotes_movidos_check",
        fragment="documento_caixa_lotes_movidos_check",
        setup_and_op=_DOC_CAIXA_LOTE.replace("gen_random_uuid(), 1, 1", "gen_random_uuid(), 1, -1"),
        what="INSERT of a move run with a negative moved count",
        rationale="The run's counts are what the owner reads to see what moved; they cannot be negative.",
    ),
    _doc_caixa_probe(
        probe_id="documento_caixa_lotes.duplicados_check", guard_name="documento_caixa_lotes_duplicados_check",
        fragment="documento_caixa_lotes_duplicados_check",
        setup_and_op=(
            f"    INSERT INTO {_SW_SCHEMA}.documento_caixa_lotes (id, org_id, pessoas, documentos_movidos, duplicados)\n"
            "    VALUES (v_id, gen_random_uuid(), 1, 1, -1);"
        ),
        what="INSERT of a move run with a negative duplicate count",
        rationale="Duplicates linked instead of copied are reported per run; a negative count would corrupt the report.",
    ),
    _doc_caixa_probe(
        probe_id="documento_caixa_lotes.sem_imovel_check", guard_name="documento_caixa_lotes_sem_imovel_check",
        fragment="documento_caixa_lotes_sem_imovel_check",
        setup_and_op=(
            f"    INSERT INTO {_SW_SCHEMA}.documento_caixa_lotes (id, org_id, pessoas, documentos_movidos, sem_imovel)\n"
            "    VALUES (v_id, gen_random_uuid(), 1, 1, -1);"
        ),
        what="INSERT of a move run with a negative not-moved (sem_imovel) count",
        rationale="Rows left in place because their imóvel was ambiguous are reported per run; the count cannot be negative.",
    ),
    _doc_caixa_probe(
        probe_id="cliente_documentos.origem_entrada_check", guard_name="cliente_documentos_origem_entrada_check",
        fragment="cliente_documentos_origem_entrada_check",
        setup_and_op=(
            f"    PERFORM 1 FROM {_SW_SCHEMA}.cliente_documentos LIMIT 1;\n"
            "    IF NOT FOUND THEN\n"
            "      RAISE EXCEPTION 'NOC_PROBE:no_fixture: no person document to copy';\n"
            "    END IF;\n"
            f"    INSERT INTO {_SW_SCHEMA}.cliente_documentos (org_id, cliente_id, storage_path, nome_original, mime_type,\n"
            "      tamanho_bytes, tipo_documento, categoria_lgpd, origem_entrada)\n"
            "    SELECT org_id, cliente_id, storage_path, nome_original, mime_type, tamanho_bytes, tipo_documento,\n"
            f"      categoria_lgpd, 'pombo_correio' FROM {_SW_SCHEMA}.cliente_documentos LIMIT 1;"
        ),
        what="INSERT of a person document with an unknown entry origin",
        rationale="How a person document arrived (upload, whatsapp, movido from a deal) is a closed set read by the screens.",
    ),
    _doc_caixa_probe(
        probe_id="cliente_documentos.documento_origem_unico", guard_name="uq_sw_cliente_documentos_documento_origem",
        fragment="uq_sw_cliente_documentos_documento_origem",
        setup_and_op=(
            # The fixture is synthesised inside the rolled-back transaction: the first copy carries a
            # fresh origin id (v_id) and must be accepted, the second copy with the same id must be
            # refused. Waiting for a real moved row left the probe unverifiable until the first move
            # happened in prod (cut 40, 2026-12-20). documento_origem_id has no FK, so any uuid works.
            f"    PERFORM 1 FROM {_SW_SCHEMA}.cliente_documentos LIMIT 1;\n"
            "    IF NOT FOUND THEN\n"
            "      RAISE EXCEPTION 'NOC_PROBE:no_fixture: no person document to copy';\n"
            "    END IF;\n"
            "    FOR i IN 1..2 LOOP\n"
            f"      INSERT INTO {_SW_SCHEMA}.cliente_documentos (org_id, cliente_id, storage_path, nome_original, mime_type,\n"
            "        tamanho_bytes, tipo_documento, categoria_lgpd, documento_origem_id)\n"
            "      SELECT org_id, cliente_id, storage_path, nome_original, mime_type, tamanho_bytes, tipo_documento,\n"
            f"        categoria_lgpd, v_id FROM {_SW_SCHEMA}.cliente_documentos LIMIT 1;\n"
            "    END LOOP;"
        ),
        what="a second person row for the same moved deal document",
        rationale="One person row per legacy row is what makes the move idempotent; a rerun must never copy a file twice.",
    ),
    _doc_caixa_probe(
        probe_id="atendimento_documentos.movido_para_fk", guard_name="atendimento_documentos_movido_para_documento_id_fkey",
        fragment="atendimento_documentos_movido_para_documento_id_fkey",
        setup_and_op=(
            f"    PERFORM 1 FROM {_SW_SCHEMA}.atendimento_documentos LIMIT 1;\n"
            "    IF NOT FOUND THEN\n"
            "      RAISE EXCEPTION 'NOC_PROBE:no_fixture: no deal document to point at a missing person row';\n"
            "    END IF;\n"
            f"    UPDATE {_SW_SCHEMA}.atendimento_documentos SET movido_para_documento_id = v_id\n"
            f"     WHERE id = (SELECT id FROM {_SW_SCHEMA}.atendimento_documentos LIMIT 1);"
        ),
        what="a deal document marked moved to a person row that does not exist",
        rationale="A moved deal document must point at a real person row, or the file disappears from every screen.",
    ),
    _doc_caixa_probe(
        probe_id="imovel_documentos.documento_origem_unico", guard_name="uq_sw_imovel_documentos_documento_origem",
        fragment="uq_sw_imovel_documentos_documento_origem",
        setup_and_op=(
            # Synthesised fixture, same shape as the person probe above: two copies with one fresh origin id.
            f"    PERFORM 1 FROM {_SW_SCHEMA}.imovel_documentos LIMIT 1;\n"
            "    IF NOT FOUND THEN\n"
            "      RAISE EXCEPTION 'NOC_PROBE:no_fixture: no imóvel document to copy';\n"
            "    END IF;\n"
            "    FOR i IN 1..2 LOOP\n"
            f"      INSERT INTO {_SW_SCHEMA}.imovel_documentos (org_id, codigo, storage_path, nome_original, mime_type,\n"
            "        tamanho_bytes, tipo_documento, documento_origem_id)\n"
            "      SELECT org_id, codigo, storage_path, nome_original, mime_type, tamanho_bytes, tipo_documento,\n"
            f"        v_id FROM {_SW_SCHEMA}.imovel_documentos LIMIT 1;\n"
            "    END LOOP;"
        ),
        what="a second imóvel row for the same moved document",
        rationale="One imóvel row per legacy row is what makes the move idempotent; a rerun must never copy a file twice.",
    ),
    _doc_caixa_probe(
        probe_id="cliente_documentos.movido_para_imovel_fk",
        guard_name="cliente_documentos_movido_para_imovel_documento_id_fkey",
        fragment="cliente_documentos_movido_para_imovel_documento_id_fkey",
        setup_and_op=(
            f"    PERFORM 1 FROM {_SW_SCHEMA}.cliente_documentos LIMIT 1;\n"
            "    IF NOT FOUND THEN\n"
            "      RAISE EXCEPTION 'NOC_PROBE:no_fixture: no person document to point at a missing imóvel row';\n"
            "    END IF;\n"
            f"    UPDATE {_SW_SCHEMA}.cliente_documentos SET movido_para_imovel_documento_id = v_id\n"
            f"     WHERE id = (SELECT id FROM {_SW_SCHEMA}.cliente_documentos LIMIT 1);"
        ),
        what="a person document marked moved to an imóvel row that does not exist",
        rationale="A moved person document must point at a real imóvel row, or the file disappears from every screen.",
    ),
    _doc_caixa_probe(
        probe_id="atendimento_documentos.movido_para_imovel_fk",
        guard_name="atendimento_documentos_movido_para_imovel_documento_id_fkey",
        fragment="atendimento_documentos_movido_para_imovel_documento_id_fkey",
        setup_and_op=(
            f"    PERFORM 1 FROM {_SW_SCHEMA}.atendimento_documentos LIMIT 1;\n"
            "    IF NOT FOUND THEN\n"
            "      RAISE EXCEPTION 'NOC_PROBE:no_fixture: no deal document to point at a missing imóvel row';\n"
            "    END IF;\n"
            f"    UPDATE {_SW_SCHEMA}.atendimento_documentos SET movido_para_imovel_documento_id = v_id\n"
            f"     WHERE id = (SELECT id FROM {_SW_SCHEMA}.atendimento_documentos LIMIT 1);"
        ),
        what="a deal document marked moved to an imóvel row that does not exist",
        rationale="A moved deal document must point at a real imóvel row, or the file disappears from every screen.",
    ),
)


# Registry — the sale's / the lead's checklist files in their owner box (migration 438): the parte list widened with the
# spouses, the all-or-none pointer to the box row, one company row per origin row. CHECKs fire before any FK, so the
# rows are synthesised whole.
_DOC_VENDA_MIGRATIONS = ("438_documentos_da_venda_caixas.sql",)


def _doc_venda_insert(parte: str, caixa: str) -> str:
    return (
        f"    INSERT INTO {_SW_SCHEMA}.processo_documentos (documento_id, org_id, processo_id, parte, tipo, nome, mime,\n"
        "      tamanho_bytes, storage_key, estado, enviado_por, caixa)\n"
        f"    VALUES (v_id, gen_random_uuid(), gen_random_uuid(), '{parte}', 'pessoal', 'a.pdf', 'application/pdf',\n"
        f"      1, 'noc-probe', 'confirmado', gen_random_uuid(), {caixa});"
    )


_DOC_VENDA_PROBES: tuple[GuardProbe, ...] = (
    _doc_caixa_probe(
        probe_id="processo_documentos.parte_check", guard_name="processo_documentos_parte_check",
        fragment="processo_documentos_parte_check", setup_and_op=_doc_venda_insert("vizinho", "NULL"),
        what="INSERT of a sale document of a side that does not exist",
        rationale="The side says whose box the file goes to; an unknown side would leave a personal paper with no owner.",
        migrations=_DOC_VENDA_MIGRATIONS,
    ),
    _doc_caixa_probe(
        probe_id="processo_documentos.caixa_check", guard_name="processo_documentos_caixa_check",
        fragment="processo_documentos_caixa_check", setup_and_op=_doc_venda_insert("vendedor", "'pessoa'"),
        what="INSERT of a sale document that names a box but no row in it",
        rationale="A receipt that says it was filed must point at the filed row, or the file is lost between the two.",
        migrations=_DOC_VENDA_MIGRATIONS,
    ),
    _doc_caixa_probe(
        probe_id="pre_venda_documentos.caixa_check", guard_name="pre_venda_documentos_caixa_check",
        fragment="pre_venda_documentos_caixa_check",
        setup_and_op=(
            f"    INSERT INTO {_SW_SCHEMA}.pre_venda_documentos (documento_id, org_id, caso_id, parte, tipo, categoria, etapa, nome,\n"
            "      mime, tamanho_bytes, storage_key, enviado_por, responsavel_coleta_tipo, caixa)\n"
            "    VALUES (v_id, gen_random_uuid(), gen_random_uuid(), 'comprador', 'pessoal', 'identidade_comprador', 'credito', 'a.pdf',\n"
            "      'application/pdf', 1, 'noc-probe', gen_random_uuid(), 'escritorio', 'pessoa');"
        ),
        what="INSERT of a lead document that names a box but no row in it",
        rationale="A receipt that says it was filed must point at the filed row, or the file is lost between the two.",
        migrations=_DOC_VENDA_MIGRATIONS,
    ),
    _doc_caixa_probe(
        probe_id="empresa_documentos.documento_origem_unico", guard_name="uq_sw_empresa_documentos_documento_origem",
        fragment="uq_sw_empresa_documentos_documento_origem",
        setup_and_op=(
            f"    PERFORM 1 FROM {_SW_SCHEMA}.empresas LIMIT 1;\n"
            "    IF NOT FOUND THEN\n"
            "      RAISE EXCEPTION 'NOC_PROBE:no_fixture: no company to file a document of';\n"
            "    END IF;\n"
            "    FOR i IN 1..2 LOOP\n"
            f"      INSERT INTO {_SW_SCHEMA}.empresa_documentos (org_id, empresa_id, storage_path, nome_original, mime_type,\n"
            "        tamanho_bytes, tipo_documento, documento_origem_id)\n"
            "      SELECT org_id, id, 'noc-probe', 'a.pdf', 'application/pdf', 1, 'certidao_empresa', v_id\n"
            f"        FROM {_SW_SCHEMA}.empresas LIMIT 1;\n"
            "    END LOOP;"
        ),
        what="a second company row for the same sale document",
        rationale="One company row per origin row is what makes filing idempotent; a rerun must never file a paper twice.",
        migrations=_DOC_VENDA_MIGRATIONS,
    ),
)


# ---------------------------------------------------------------------------
# Registry — certidão history (migration 442): the two closed vocabularies of `certidao_eventos` (its immutability and
# erasure probes are derived from the seed fact-log marker). Self-provisioning, rolled back.
# ---------------------------------------------------------------------------

_CERT_EVENTOS_MIGRATIONS = ("442_certidao_eventos.sql",)
_CERT_EVENTOS_FIXTURE = _table_fixture_check(f"{_SW_SCHEMA}.certidao_eventos")
_CERT_EVENTO = (
    f"    INSERT INTO {_SW_SCHEMA}.certidao_eventos (id, org_id, consulta_id, tipo_evento, ator)\n"
    "    VALUES (v_id, gen_random_uuid(), gen_random_uuid(), 'consulta_criada', 'sistema');"
)

_CERT_EVENTOS_PROBES: tuple[GuardProbe, ...] = (
    _doc_caixa_probe(
        probe_id="certidao_eventos.tipo_evento_check", guard_name="certidao_eventos_tipo_evento_check",
        fragment="certidao_eventos_tipo_evento_check",
        setup_and_op=_CERT_EVENTO.replace("'consulta_criada'", "'consulta_sumiu'"),
        what="INSERT of a certidão event with an unknown type",
        rationale="The history's event vocabulary is closed so every reader knows every event.",
        migrations=_CERT_EVENTOS_MIGRATIONS, fixture=_CERT_EVENTOS_FIXTURE,
    ),
    _doc_caixa_probe(
        probe_id="certidao_eventos.ator_check", guard_name="certidao_eventos_ator_check",
        fragment="certidao_eventos_ator_check",
        setup_and_op=_CERT_EVENTO.replace("'sistema'", "'ninguem'"),
        what="INSERT of a certidão event with an unknown actor kind",
        rationale="Every event says whether a person or the system did it; a third value would hide who acted.",
        migrations=_CERT_EVENTOS_MIGRATIONS, fixture=_CERT_EVENTOS_FIXTURE,
    ),
)


def _signup_request_probe(*, guard_name: str, rationale: str, **wrong: str) -> GuardProbe:
    """Core 136: INSERT one throwaway sign-up request with the `wrong` values (no FK: the only fixture is the table)."""
    values = {"status": "'pending'", "org_type": "'individual'", **wrong}
    return GuardProbe(
        id=f"signup_requests.{guard_name}", product="core", schema="public", guard_name=guard_name, kind="write_refusal",
        migrations=("products/core/backend/migrations/136_signup_requests.sql",), rationale=rationale,
        sql=_do_block(f"""
BEGIN
{_table_fixture_check('public.signup_requests')}  BEGIN
    INSERT INTO public.signup_requests (org_id, link_digest, resend_digest, expires_at, {", ".join(values)})
    VALUES (gen_random_uuid(), gen_random_uuid()::text, gen_random_uuid()::text, now(), {", ".join(values.values())});
    RAISE EXCEPTION 'NOC_PROBE:permitted: INSERT into public.signup_requests succeeded — the constraint under test did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%constraint "{guard_name}"%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
"""),
    )


_SIGNUP_REQUEST_PROBES: tuple[GuardProbe, ...] = (
    _signup_request_probe(guard_name="signup_requests_status",
                          rationale="The state vocabulary is what the retention sweep and the link page branch on.",
                          status="'noc-probe'"),
    _signup_request_probe(guard_name="signup_requests_org_type",
                          rationale="The confirmation copies org_type into organizations, which has the same CHECK: a bad value "
                          "would only fail after the identity exists.", org_type="'noc-probe'"),
    _signup_request_probe(guard_name="signup_requests_closed_keeps_no_secret",
                          rationale="A closed request keeps neither the address nor the password digest (LGPD).",
                          status="'confirmed'", email="'noc-probe@invalid.example'"),
)


DEFAULT_REGISTRY: tuple[GuardProbe, ...] = (
    *_SIGNUP_REQUEST_PROBES,
    *_DOC_VENDA_PROBES,
    *_LEAD_RELATORIOS_PROBES,
    *_DOC_CAIXA_PROBES,
    *_CERT_EVENTOS_PROBES,
    *_LEAD_FUNIL_PROBES,
    *_AGENTS_BIA_PROBES,
    *_MATRICULA_PROBES,
    _ASSISTANT_EVENTOS_APPEND_ONLY_PROBE,
    _ASSISTANT_RESPOSTAS_EVENTOS_APPEND_ONLY_PROBE,
    _ASSISTANT_GOOGLE_EVENTOS_APPEND_ONLY_PROBE,
    _ASSISTANT_AGENT_GRANTS_EVENTOS_APPEND_ONLY_PROBE,
    _ASSISTANT_AGENT_GRANTS_EVENTOS_TYPE_PROBE,
    _ASSISTANT_AGENT_GRANTS_PER_AGENT_UNIQUE_PROBE,
    *_ASSISTANT_AI_OUTPUTS_PROBES,
    *_ASSISTANT_FEEDBACK_EVENTS_PROBES,
    *_ASSISTANT_LINE_EVENTS_PROBES,
    *_SW_CONVERSATION_RETENTION_EVENTS_PROBES,
    _AGENT_PRODUCT_GRANT_ONE_LIVE_PROBE,
    _AGENT_PRODUCT_GRANT_EVENTOS_APPEND_ONLY_PROBE,
    _AGENTS_ONBOARDING_EVENTOS_APPEND_ONLY_PROBE,
    _RUIDO_SHAPE_PROBE,
    _TITULO_PAREADO_PROBE,
    _ONUS_CREDOR_PAREADO_PROBE,
    _ACAO_CHECK_PROBE,
    _CERTIDAO_ACAO_CHECK_PROBE,
    _PROCESSO_PERMISSAO_CHECK_PROBE,
    *_ABERTURA_PROBES,
    _ABERTURA_UNIQUE_PROBE,
    *_MEETING_PROBES,
    _IMOBILIARIA_CNPJ_UNIQUE_PROBE,
    _PROCESSO_IMOVEL_OCUPADO_UNIQUE_PROBE,
    _CLIENTE_ORIGEM_EXCLUIDA_UNIQUE_PROBE,
    _CS_RESEARCH_ITEM_UNIQUE_PROBE,
    *_CS_WAVE2_PROBES,
    *_CS_GERACAO_PROBES,
    _VISITA_MOTIVO_CHECK_PROBE,
    _CS_POST_EVENTO_TIPO_PROBE,
    _JULIA_RELATORIO_DESTINO_USUARIO_PROBE,
    _JULIA_POST_INSTAGRAM_SHORTCODE_PROBE,
    *_ADS_INSIGHT_WINDOWS_PROBES,
    *_SW_384_PROBES,
    _JULIA_RELATORIO_CHAVE_UNIQUE_PROBE,
    *_VISTA_SAIDA_PROBES,
    _ASSISTANT_VALOR_FORMA_PROBE,
    _ASSISTANT_VALOR_CHAVE_UNIQUE_PROBE,
    _ORG_MEMBERSHIP_ENDED_IFF_REMOVED_PROBE,
    _NOCTUS_USERS_TELEFONE_E164_PROBE,
    *_PRODUCTS_DESTAQUE_PROBES,
    _JULIA_MENSAGEM_ORIGEM_PROBE,
    _JULIA_CHAT_CATEGORIA_PROBE,
    _JULIA_AGENTE_EXIGE_ATIVADO_EM_PROBE,
    _JULIA_CONEXAO_TRANSPORTE_PROBE,
    _JULIA_CONEXAO_SESSAO_UNICA_PROBE,
    _ROTEIRO_FEEDBACK_STATUS_CHECK_PROBE,
    _ENDERECO_REGISTRO_PROBE,
    _ULTIMA_TRANSFERENCIA_MANUAL_PROBE,
    _ULTIMA_TRANSFERENCIA_MANUAL_NATUREZA_PROBE,
    _ULTIMA_TRANSFERENCIA_MANUAL_NATUREZA_REQUER_DATA_PROBE,
    _ULTIMA_TRANSFERENCIA_MANUAL_EXCLUSIVA_PROBE,
    *_SW_CAMPOS_MANUAIS_PROBES,
    _EMPREENDIMENTO_MANUAL_PROBE,
    _IMOVEL_CONDOMINIO_OU_CASA_DE_RUA_PROBE,
    _IMOVEL_CONDOMINIO_MESMA_ORG_PROBE,
    _STORAGE_BUCKETS_PROBE,
    _SECDEF_EXECUTE_PROBE,
    _INTERESSADOS_EMAIL_UNIQUE_PROBE,
    *_ORG_PICKER_PROBES,
    _PLATFORM_ORG_REVOKE_REFUSED_PROBE,
    _PLATFORM_ORG_HOLDS_EVERY_PRODUCT_PROBE,
    _PLATFORM_ORG_NEW_PRODUCT_PROBE,
    _SW_ONE_PRIMARY_MARCA_PROBE,
    _SW_ONE_MARCA_PER_ORG_PROBE,
    _SW_ONE_PRIMARY_KIT_PROBE,
    _CERTIDAO_CONSULTA_ORIGEM_PROBE,
    _CERTIDAO_CONSULTA_DOCUMENTO_PROBE,
    *_AGENTS_STUDIO_PROBES,
    *_AGENTS_JULIA_V2_PROBES,
    *_AGENTS_GERACAO_PROBES,
    *_AGENTS_DB_SOURCE_PROBES,
    *_AGENTS_ISOLATION_PROBES,
    *_AGENTS_CAMADAS_PROBES,
    *_AGENTS_FALLBACK_PROBES,
    *_AGENTS_EVAL_LOOP_PROBES,
    *_AGENTS_EVAL_LOOP_CONFIG_PROBES,
    *_AGENTS_EVAL_UM_POR_USUARIO_PROBES,
    *_AGENTS_EMERGENCIA_PROBES,
    *_AGENTS_RETOMADA_PROBES,
    *_AGENTS_CATALOGO_PROBES,
    _ESTRUTURA_STATUS_PROBE,
    _IMOVEL_CONFLITO_ABERTO_PROBE,
    _CLIENTE_CONFLITO_STATUS_PROBE,
    _EMPRESA_CONFLITO_STATUS_PROBE,
    _ATENDIMENTO_CONFLITO_STATUS_PROBE,
    *_IGIG_PROBES,
    *_CORE_AUDIT_LOGS_PROBES,
    *_OWNER_RECIPIENT_EVENTS_PROBES,
    *_NOTIF_AUDIENCE_PROBES,
    *_AGENTS_EVAL_LOOP_EVENTOS_PROBES,
    *_AGENTS_EVAL_LOOP_REFINO_PROBES,
    *_AGENTS_EVAL_LOOP_REFINO_ENDURECIMENTO_PROBES,
    *_AGENTS_SW_CANAL_EVENTOS_PROBES,
    *_CORE_AI_USAGE_PROBES,
    *_CORE_FUNNEL_PROBES,
    *_PLATFORM_TEMPLATES_PROBES,
    *_CORE_CREDIT_PROBES,
    _SSO_PROMOTION_PROBE,
    *_MFA_POLICY_PROBES,
    *_SEED_ANON_LOCKDOWN_PROBES,
    *_ANON_SEQUENCE_PROBES,
    _ERP_CURRENT_ORG_ID_PROBE,
    *_SW_AI_TABLES_PROBES,
    _SW_CONTACTS_EMAIL_OPTIN_PROBE,
    _SW_CERTIDAO_RESULTADO_ORIGEM_PROBE,
    _SW_250_ESTRUTURA_PROBE,
    _SW_251_FAVORECIDOS_UNIQUE_PROBE,
    _ERASE_TEST_ORG_AUDIT_LOGS_PROBE,
    _CUSTOMER_GETS_NO_ORG_PROBE,
    _INVITATION_TOKEN_PROBE,
    _LICENSES_ONE_ACTIVE_PROBE,
    _SW_API_TOKEN_HASH_PROBE,
    _SW_RECIPIENT_CHANNEL_PROBE,
    _SW_TRANSCRICAO_FORMATO_PROBE,
    _SW_ROTEIRO_ESTRUTURA_IDS_MAX_PROBE,
    *_COMMUNITY_PROBES,
    *_SW_179_183_PROBES,
    *_SW_190_PROBES,
    *_SW_192_PROBES,
    *_SW_201_PROBES,
    *_SW_207_PROBES,
    *_SW_218_PROBES,
    *_SW_PROPOSTAS_PROBES,
    *_SW_IMOVEL_MANUAL_PROBES,
    *_SW_TRANSACOES_PROBES,
    *_SW_CONDOMINIOS_PROBES,
    *_SW_IMOVEL_HISTORICO_PROBES,
    *_SW_JULIA_PROBES,
    *_SW_PERGUNTAS_PROBES,
    *_SW_JULIA_VISITAS_PROBES,
    *_SW_JULIA_NOTIF_PROBES,
    *_SW_JULIA_REENG_PROBES,
    *_SW_JULIA_REGUA_ANCORA_PROBES,
    *_SW_JULIA_HORARIO_PROBES,
    *_SW_JULIA_CONV_PROBES,
    *_SW_JULIA_CLOUD_PROBES,
    *_SW_JULIA_PROPRIETARIOS_TIPO_PROBES,
    *_SW_JULIA_EQUIPES_PROBES,
    *_SW_231_PROBES,
    *_SW_240_PROBES,
    *_SW_241_PROBES,
    *_SW_342_PROBES,
    *_SW_350_PROBES,
    *_SW_351_PROBES,
    *_SW_352_PROBES,
    *_SW_358_PROBES,
    *_SW_361_PROBES,
    *_SW_362_PROBES,
    *_SW_373_PROBES,
    *_SW_367_PROBES,
    *_SW_370_PROBES,
    *_SW_371_PROBES,
    *_SW_JULIA_ENVIO_PROBES,
    *_SW_372_PROBES,
    *_SW_431_PROBES,
    *_SW_432_PROBES,
    *_SW_434_PROBES,
    *_SW_441_PROBES,
    *_SW_444_PROBES,
    *_SW_376_PROBES,
    *_SW_381_PROBES,
    *_SW_JULIA_CAPTACAO_PROBES,
    *_SW_JULIA_CREDITO_PROBES,
    *_SW_JULIA_STAFF_PROT_PROBES,
    *_SW_JULIA_AVALIACOES_PROBES,
    *_SW_SIMEC_PROBES,
    *_SW_MAYA_BLOCOS_PROBES,
    *_SW_JULIA_V2_SUPERVISAO_PROBES,
    *_SW_JULIA_LOCKDOWN_PROBES,
    *_EDITORIAL_PROBES,
    *_AGENTS_EDITORIAL_PROBES,
    *_BRANDING_PROBES,
    *_CEREBRO_PROBES,
    *_TRANSCRICOES_PROBES,
    _CORE_JOBS_DEDUPE_UNIQUE_PROBE,
    _COMMERCE_COUPON_PERCENT_PROBE,
    _COMMERCE_COUPON_CODE_UNIQUE_PROBE,
    *_ORBITY_018_PROBES,
    _NOSNOLIMIAR_WA_WEBHOOK_TOKEN_UNIQUE_PROBE,
    *_AGENTS_BROWSER_LOCKDOWN_PROBES,
    *_CORE_BROWSER_LOCKDOWN_PROBES,
    *_IGIG_BROWSER_LOCKDOWN_PROBES,
    *_CORE_BRAND_PROBES,
    *_PRE_VENDA_PROBES,
    *_NEGOCIO_PROBES,
)

#: Every `guard_name` the registry proves at least one probe for — the
#: membership set `check_migration_guard_has_probe` (compliance.py)
#: checks a newly-staged migration's guard objects against.
REGISTERED_GUARD_NAMES: frozenset[str] = frozenset(p.guard_name for p in DEFAULT_REGISTRY)


# ---------------------------------------------------------------------------
# Organ-derived probes -- a seed organ declares its guards ONCE
# (`noctusai_seed.organs.ORGAN_REGISTRY[...].guard_probes`, next to the generator); every product that rendered
# the organ's migration (found by the organ's header line, never by number) gets the organ's probes bound to
# ITS schema. A render therefore never needs a hand-written probe or `_GUARD_PROBE_ALLOWLIST` entry.
# A probe whose table is not in the target DB yet (migration pending) reports `pending` -- never a false green.
# ---------------------------------------------------------------------------

_ORGAN_PROBE_PREFIX = "organ"


def _organ_probe_sql(schema: str, probe: Any) -> str:
    """One `OrganGuardProbe` -> the standard probe body (pending guard, classified sub-block, sentinels)."""
    pending = "\n".join(
        f"  IF to_regclass('{_sql_lit(schema)}.{_sql_lit(t)}') IS NULL THEN\n"
        f"    RAISE EXCEPTION 'NOC_PROBE:pending: {_sql_lit(schema)}.{_sql_lit(t)} does not exist (organ migration not applied)';\n"
        "  END IF;"
        for t in probe.requires
    )
    body = probe.body.strip()
    if _PROBE_TAG in body or _PROBE_TAG in probe.declare:
        raise ValueError(f"organ guard {probe.guard_name!r}: probe text may not contain {_PROBE_TAG}")
    declare = probe.declare.strip()
    return _do_block(f"""
DECLARE
  v_org uuid := gen_random_uuid();
  {declare}
BEGIN
{pending}
  BEGIN
{body}
    RAISE EXCEPTION 'NOC_PROBE:permitted: {_sql_lit(probe.permitted)} succeeded -- the {probe.kind} guard did not fire';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:permitted:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{_sql_lit(probe.refusal_fragment)}%' THEN
      RAISE EXCEPTION 'NOC_PROBE:refused: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the guard under test): %', SQLERRM;
    END IF;
  END;
END;
""")


def _unverifiable_probe(probe_id: str, product: str, schema: str, why: str) -> GuardProbe:
    """A deliberately failing probe: what could not be derived is reported, never skipped."""
    return GuardProbe(
        id=probe_id, product=product, schema=schema, guard_name=probe_id, kind="write_refusal",
        rationale="organ-derived probes must be derivable for every product that rendered an organ migration",
        sql=_do_block(f"""
BEGIN
  RAISE EXCEPTION 'NOC_PROBE:no_fixture: {_sql_lit(why)}';
END;
"""),
    )


def derive_organ_probes(*, products_dir: Any = None, registry: Any = None) -> tuple[GuardProbe, ...]:
    """The probes of every organ guard, for every product with a rendered organ migration.

    Fail-closed: an organ registry that cannot be imported, or a product whose schema cannot be derived, yields a
    failing probe naming the cause instead of silently deriving nothing.
    """
    from settings import PRODUCTS_DIR

    root = products_dir or PRODUCTS_DIR
    if registry is None:
        try:
            from noctusai_seed.organs import ORGAN_REGISTRY as registry  # type: ignore[no-redef]
        except ImportError as exc:
            return (_unverifiable_probe(
                f"{_ORGAN_PROBE_PREFIX}.registry_unavailable", "<platform>", "public",
                f"cannot import noctusai_seed.organs ({exc}): organ-derived guard probes cannot be derived",
            ),)
    headers = {name: spec.migration_header for name, spec in registry.items() if getattr(spec, "guard_probes", None)}
    undeclared = {name: spec.migration_header for name, spec in registry.items() if not getattr(spec, "guard_probes", None)}
    longest = max((len(h) for h in {**headers, **undeclared}.values()), default=0)

    rendered: dict[tuple[str, str], list[str]] = {}
    for sql_file in sorted(root.glob("*/backend/migrations/*.sql")):
        try:
            with open(sql_file, encoding="utf-8") as fh:
                head = fh.read(longest + 1)
        except (OSError, UnicodeDecodeError):
            continue
        product = sql_file.parents[2].name
        for name, header in {**headers, **undeclared}.items():
            if head.startswith(header):
                rendered.setdefault((product, name), []).append(sql_file.name)

    probes: list[GuardProbe] = []
    for (product, organ), files in sorted(rendered.items()):
        if organ in undeclared:
            probes.append(_unverifiable_probe(
                f"{_ORGAN_PROBE_PREFIX}.{organ}.{product}.undeclared", product, "public",
                f"organ {organ!r} rendered into {product} declares no guard_probes",
            ))
            continue
        schema, source = _mp._resolve_schema(product, None, root)
        if source == "slug_fallback":
            probes.append(_unverifiable_probe(
                f"{_ORGAN_PROBE_PREFIX}.{organ}.{product}.schema", product, schema,
                f"cannot derive the DB schema of {product} from its create_product_app(schema=...) declaration",
            ))
            continue
        latest = sorted(files)[-1]
        for op in registry[organ].guard_probes(schema):
            probes.append(GuardProbe(
                id=f"{_ORGAN_PROBE_PREFIX}.{organ}.{product}.{op.probe_key}",
                product=product,
                schema=schema,
                guard_name=op.guard_name,
                kind="write_refusal",
                migrations=(latest,),
                rationale=op.rationale,
                sql=_organ_probe_sql(schema, op),
            ))
    return tuple(probes)


# ---------------------------------------------------------------------------
# Transition-log-derived probes -- `noctusai_lib.domain.transition_log` renders the events table + guard +
# erasure function per AGGREGATE (several per product, several per file), so it is found by its config
# marker (`-- transition-log-config: {...}`), not an organ header. Each marker re-derives the full config
# and so the guard probes; the erasure path gets an inverse-polarity `write_allowed` probe (the ONE gated
# delete MUST work: an erasure that silently deletes nothing is an LGPD finding). Fail-closed like the organs.
# KB § PATTERNS/backend/transition-log.md.
# ---------------------------------------------------------------------------

_TL_PROBE_PREFIX = "transition_log"


def _transition_log_erasure_probe(probe_id: str, product: str, cfg: Any, migrations: tuple[str, ...]) -> GuardProbe:
    from noctusai_lib.domain.transition_log.guards import erasure_probe_parts
    from noctusai_lib.domain.transition_log.sql import ERASURES_TABLE

    parts = erasure_probe_parts(cfg)
    fn = f"{cfg.schema}.{cfg.rpc('erase_subject')}"
    pending = "\n".join(
        f"  IF to_regclass('{_sql_lit(cfg.schema)}.{_sql_lit(t)}') IS NULL THEN\n"
        f"    RAISE EXCEPTION 'NOC_PROBE:pending: {_sql_lit(cfg.schema)}.{_sql_lit(t)} does not exist (transition log not applied)';\n"
        "  END IF;"
        for t in (cfg.events_table, ERASURES_TABLE)
    )
    sql = _do_block(f"""
DECLARE
  v_org uuid := gen_random_uuid();
  {parts['declare']}
BEGIN
{pending}
  BEGIN
{parts['setup']}
{parts['erase']}
    v_left := {parts['remaining']};
    IF v_left = 0 AND (v_res->>'deleted')::int = 1 THEN
      RAISE EXCEPTION 'NOC_PROBE:allowed: {_sql_lit(fn)} erased the subject under its flag (1 row, 0 left)';
    END IF;
    RAISE EXCEPTION 'NOC_PROBE:blocked: {_sql_lit(fn)} answered % and left % row(s) of the subject', v_res, v_left;
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:allowed:%' OR SQLERRM LIKE 'NOC_PROBE:blocked:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{_sql_lit(cfg.events_table)} is append-only%' THEN
      RAISE EXCEPTION 'NOC_PROBE:blocked: the guard refused the gated erasure: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the erasure path under test): %', SQLERRM;
    END IF;
  END;
END;
""")
    return GuardProbe(
        id=probe_id, product=product, schema=cfg.schema, guard_name=cfg.rpc("erase_subject"), kind="write_allowed",
        migrations=migrations, sql=sql,
        rationale=(f"{fn} is the ONE gated delete of {cfg.events_table} (LGPD erasure, owner decision 2026-11-07): "
                   "it must actually delete the subject's rows under its transaction-local flag."),
    )


def derive_transition_log_probes(*, products_dir: Any = None) -> tuple[GuardProbe, ...]:
    """The guard + erasure probes of every transition-log aggregate rendered into any product's migrations."""
    from settings import PRODUCTS_DIR

    root = products_dir or PRODUCTS_DIR
    try:
        from noctusai_lib.domain.transition_log import configs_in_migration, transition_log_guard_probes
        from noctusai_lib.domain.transition_log.sql import CONFIG_MARKER
    except ImportError as exc:
        return (_unverifiable_probe(
            f"{_TL_PROBE_PREFIX}.unavailable", "<platform>", "public",
            f"cannot import noctusai_lib.domain.transition_log ({exc}): transition-log probes cannot be derived",
        ),)
    latest: dict[tuple[str, str, str], tuple[Any, str]] = {}
    for sql_file in sorted(root.glob("*/backend/migrations/*.sql")):
        try:
            text = sql_file.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if CONFIG_MARKER not in text:
            continue
        product = sql_file.parents[2].name
        try:
            cfgs = configs_in_migration(text)
        except ValueError as exc:
            latest[(product, sql_file.name, "<unparseable>")] = (exc, sql_file.name)
            continue
        for cfg in cfgs:
            latest[(product, cfg.schema, cfg.aggregate)] = (cfg, sql_file.name)  # sorted walk: the last render wins
    probes: dict[str, GuardProbe] = {}
    for (product, schema, aggregate), (cfg, fname) in sorted(latest.items()):
        if aggregate == "<unparseable>":
            pid = f"{_TL_PROBE_PREFIX}.{product}.{schema}.marker"
            probes[pid] = _unverifiable_probe(pid, product, "public", f"{fname}: {cfg}")
            continue
        for op in transition_log_guard_probes(cfg):
            # the shared erasure-log guards repeat per aggregate of a schema: probe them once
            scope = cfg.schema if op.guard_name.startswith("transition_log_erasures") else cfg.aggregate
            pid = f"{_TL_PROBE_PREFIX}.{product}.{scope}.{op.probe_key}"
            probes.setdefault(pid, GuardProbe(
                id=pid, product=product, schema=cfg.schema, guard_name=op.guard_name, kind="write_refusal",
                migrations=(fname,), rationale=op.rationale, sql=_organ_probe_sql(cfg.schema, op),
            ))
        pid = f"{_TL_PROBE_PREFIX}.{product}.{cfg.aggregate}.erase_subject"
        probes[pid] = _transition_log_erasure_probe(pid, product, cfg, (fname,))
    return tuple(probes.values())


# ---------------------------------------------------------------------------
# Fact-log-derived probes -- `noctusai_lib.domain.fact_log` renders an APPEND-ONLY fact table + its guard + its
# gated erasure per TABLE, found by its config marker (`-- fact-log-config: {...}`). Same contract as the
# transition log: refusal probes per guard, an inverse-polarity `write_allowed` probe for the erasure, fail-closed
# on an unparseable marker. The schema's shared erasure-log guards take the transition log's probe ids, so a
# schema holding both kinds probes them once. KB § PATTERNS/backend/transition-log.md § 1.
# ---------------------------------------------------------------------------

_FL_PROBE_PREFIX = "fact_log"


def _fact_log_erasure_probe(probe_id: str, product: str, cfg: Any, migrations: tuple[str, ...]) -> GuardProbe:
    from noctusai_lib.domain.fact_log import erasure_probe_parts
    from noctusai_lib.domain.transition_log.sql import ERASURES_TABLE

    parts = erasure_probe_parts(cfg)
    fn = f"{cfg.schema}.{cfg.erase_function}"
    pending = "\n".join(
        f"  IF to_regclass('{_sql_lit(cfg.schema)}.{_sql_lit(t)}') IS NULL THEN\n"
        f"    RAISE EXCEPTION 'NOC_PROBE:pending: {_sql_lit(cfg.schema)}.{_sql_lit(t)} does not exist (fact log not applied)';\n"
        "  END IF;"
        for t in (cfg.table, ERASURES_TABLE)
    )
    sql = _do_block(f"""
DECLARE
  v_org uuid := gen_random_uuid();
  {parts['declare']}
BEGIN
{pending}
  BEGIN
{parts['setup']}
{parts['erase']}
    v_left := {parts['remaining']};
    IF v_left = 0 AND (v_res->>'deleted')::int = 1 THEN
      RAISE EXCEPTION 'NOC_PROBE:allowed: {_sql_lit(fn)} erased the subject under its flag (1 row, 0 left)';
    END IF;
    RAISE EXCEPTION 'NOC_PROBE:blocked: {_sql_lit(fn)} answered % and left % row(s) of the subject', v_res, v_left;
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'NOC_PROBE:allowed:%' OR SQLERRM LIKE 'NOC_PROBE:blocked:%' THEN
      RAISE;
    ELSIF SQLERRM LIKE '%{_sql_lit(cfg.table)} is append-only%' THEN
      RAISE EXCEPTION 'NOC_PROBE:blocked: the guard refused the gated erasure: %', SQLERRM;
    ELSE
      RAISE EXCEPTION 'NOC_PROBE:ambiguous: unexpected error (not the erasure path under test): %', SQLERRM;
    END IF;
  END;
END;
""")
    return GuardProbe(
        id=probe_id, product=product, schema=cfg.schema, guard_name=cfg.erase_function, kind="write_allowed",
        migrations=migrations, sql=sql,
        rationale=(f"{fn} is the ONE gated delete of {cfg.table} (LGPD erasure): it must actually delete the subject's "
                   "rows under its transaction-local flag."),
    )


def derive_fact_log_probes(*, products_dir: Any = None) -> tuple[GuardProbe, ...]:
    """The guard + erasure probes of every append-only fact table rendered into any product's migrations."""
    from settings import PRODUCTS_DIR

    root = products_dir or PRODUCTS_DIR
    try:
        from noctusai_lib.domain.fact_log import CONFIG_MARKER, configs_in_migration, fact_log_guard_probes
        from noctusai_lib.domain.transition_log.sql import ERASURES_TABLE
    except ImportError as exc:
        return (_unverifiable_probe(
            f"{_FL_PROBE_PREFIX}.unavailable", "<platform>", "public",
            f"cannot import noctusai_lib.domain.fact_log ({exc}): fact-log probes cannot be derived",
        ),)
    latest: dict[tuple[str, str, str], tuple[Any, str]] = {}
    for sql_file in sorted(root.glob("*/backend/migrations/*.sql")):
        try:
            text = sql_file.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if CONFIG_MARKER not in text:
            continue
        product = sql_file.parents[2].name
        try:
            cfgs = configs_in_migration(text)
        except ValueError as exc:
            latest[(product, sql_file.name, "<unparseable>")] = (exc, sql_file.name)
            continue
        for cfg in cfgs:
            latest[(product, cfg.schema, cfg.table)] = (cfg, sql_file.name)  # sorted walk: the last render wins
    probes: dict[str, GuardProbe] = {}
    for (product, schema, table), (cfg, fname) in sorted(latest.items()):
        if table == "<unparseable>":
            pid = f"{_FL_PROBE_PREFIX}.{product}.{schema}.marker"
            probes[pid] = _unverifiable_probe(pid, product, "public", f"{fname}: {cfg}")
            continue
        for op in fact_log_guard_probes(cfg):
            if op.guard_name.startswith(ERASURES_TABLE):  # the schema's shared erasure log: the transition log's probe id
                pid = f"{_TL_PROBE_PREFIX}.{product}.{cfg.schema}.{op.probe_key}"
            else:
                pid = f"{_FL_PROBE_PREFIX}.{product}.{cfg.table}.{op.probe_key}"
            probes.setdefault(pid, GuardProbe(
                id=pid, product=product, schema=cfg.schema, guard_name=op.guard_name, kind="write_refusal",
                migrations=(fname,), rationale=op.rationale, sql=_organ_probe_sql(cfg.schema, op),
            ))
        pid = f"{_FL_PROBE_PREFIX}.{product}.{cfg.table}.erase_subject"
        probes[pid] = _fact_log_erasure_probe(pid, product, cfg, (fname,))
    return tuple(probes.values())


def full_registry(*, products_dir: Any = None, registry: Any = None) -> tuple[GuardProbe, ...]:
    """`DEFAULT_REGISTRY` (hand-written, per-product) + the organ-, transition-log- and fact-log-derived probes: what a run
    executes. A shared erasure-log probe derived by both primitives for one schema runs once (same id)."""
    out: dict[str, GuardProbe] = {}
    for p in (
        *DEFAULT_REGISTRY,
        *derive_organ_probes(products_dir=products_dir, registry=registry),
        *derive_transition_log_probes(products_dir=products_dir),
        *derive_fact_log_probes(products_dir=products_dir),
    ):
        out.setdefault(p.id, p)
    return tuple(out.values())



# ---------------------------------------------------------------------------
# Top-level runner
# ---------------------------------------------------------------------------


def _migration_declared(product: str, filename: str) -> bool:
    """True when ``filename`` is a real migration file of ``product`` in this tree
    — only a DECLARED migration can be "pending"; a stale or misspelled name in a
    probe's ``migrations`` never parks the probe (it runs as usual)."""
    from settings import PRODUCTS_DIR

    return (PRODUCTS_DIR / product / "backend" / "migrations" / filename).is_file()


def _ledger_reader(executor: Any):
    """``product -> set(applied filenames) | None`` over the product's own
    ``schema_migrations`` (the ledger ``migrate_product`` writes). ``None`` =
    unknowable (no ledger / query failed / schema unresolved): the caller then
    runs the probe normally — an unknown ledger never parks a probe."""
    cache: dict[str, Any] = {}

    def lookup(product: str):
        if product in cache:
            return cache[product]
        applied = None
        try:
            from settings import PRODUCTS_DIR

            schema = _mp._resolve_schema(product, None, PRODUCTS_DIR)[0]
            q = '"' + schema.replace('"', '""') + '"'
            r = executor.execute(f"SELECT filename FROM {q}.schema_migrations;")
            if r.get("ok"):
                applied = {row.get("filename") for row in (r.get("rows") or []) if isinstance(row, dict)}
        except Exception as exc:  # noqa: BLE001 — unknowable ledger ⇒ run the probe; never park it
            logger.debug("verify_db_guards: ledger for %s unreadable (%s)", product, exc)
        cache[product] = applied
        return applied

    return lookup


def _pending_migrations(probe: GuardProbe, lookup, declared) -> list[str]:
    candidates = [m for m in probe.migrations if declared(probe.product, m)]
    if not candidates:
        return []  # nothing declared to wait for — no ledger round-trip at all
    applied = lookup(probe.product)
    if applied is None:
        return []
    return [m for m in candidates if m not in applied]


def verify_db_guards(
    *,
    executor: "_mp.SqlExecutor | None" = None,
    project_ref: str = DEFAULT_PROJECT_REF,
    registry: tuple[GuardProbe, ...] | None = None,
    ledger_lookup: Any = None,
    migration_declared: Any = None,
    probe_ids: list[str] | None = None,
) -> dict[str, Any]:
    """Run every probe in `registry` (default `DEFAULT_REGISTRY`) against
    the live database, inside its own rollback-only transaction. Never
    raises. A probe whose declared migration is not yet in its product's
    ledger is NOT run: it reports `status='pending_migration'` (named,
    non-blocking — collected under `pending`, never a failure and never a silent
    skip). Once the ledger shows the migration applied, the probe runs and a
    missing fixture is a failure again (2026-10-10: probes written ahead of
    SW 239 blocked every SW release from the dev tip).
    `status`: `'clean'` (every probe `pass`) | `'violations_found'`
    (>=1 `finding` — a guard did not fire) | `'unverified'` (>=1 `failure`,
    no findings) | `'not_configured'` (no credentials) | `'error'` (empty
    registry / bad input) | `'unverified_transient'` (no findings/failures, but >=1 probe hit a transport
    failure that survived the automatic paced retries -- re-run ONLY `retry_probe_ids` via `probe_ids=`).
    `probe_ids` restricts the run to those probe ids (unknown ids -> `status='error'`).
    """

    def _result(status: str, **overrides: Any) -> dict[str, Any]:
        base: dict[str, Any] = {
            "ok": status == "clean",
            "status": status,
            "checked": 0,
            "results": [],
            "findings": [],
            "failures": [],
            "pending": [],
            "transient": [],
            "retry_probe_ids": [],
            "error": None,
        }
        base.update(overrides)
        return base

    reg = registry if registry is not None else full_registry()
    if not reg:
        return _result("error", error="verify_db_guards: empty probe registry")
    if probe_ids is not None:
        wanted = list(dict.fromkeys(probe_ids))
        known = {p.id for p in reg}
        unknown = [i for i in wanted if i not in known]
        if unknown:
            return _result("error", error=f"verify_db_guards: unknown probe_ids {unknown[:10]}")
        reg = tuple(p for p in reg if p.id in set(wanted))

    if executor is None:
        executor = _mp.make_sql_executor(project_ref=project_ref)
    if executor is None:
        return _result(
            "not_configured",
            error=(
                "NOC-REMEDIATE[credentials]: no supabase_access_token resolved. "
                "Same DB-first resolution path as noctus.dev.migrate_product / "
                "noctus.dev.schema_drift. A guard you cannot connect to verify "
                "is not a guard you verified — this is a FAILURE for "
                "predeploy_check, not a skip."
            ),
        )

    lookup = ledger_lookup or _ledger_reader(executor)
    declared = migration_declared or _migration_declared
    results: list[dict[str, Any]] = []
    findings: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    pending: list[dict[str, Any]] = []
    transient: list[dict[str, Any]] = []
    for probe in reg:
        waiting = _pending_migrations(probe, lookup, declared)
        if waiting:
            r = {
                "id": probe.id, "probe_id": probe.id, "product": probe.product,
                "schema": probe.schema, "guard_name": probe.guard_name, "kind": probe.kind,
                "status": "pending_migration", "outcome": None, "severity": "info",
                "pending_migrations": waiting,
                "detail": (f"not run: {', '.join(waiting)} not yet in {probe.product}'s "
                           "schema_migrations ledger — the guard does not exist in this "
                           "database yet; it is probed once the migration is applied"),
            }
            results.append(r)
            pending.append(r)
            continue
        r = run_probe(probe, executor)
        results.append(r)
        if r["status"] == "pending_migration":
            pending.append(r)
        elif r["status"] == "finding":
            findings.append(r)
        elif r["status"] == "failure":
            failures.append(r)
        elif r["status"] == "unverified_transient":
            transient.append(r)

    if findings:
        status = "violations_found"
    elif failures:
        status = "unverified"
    elif transient:
        status = "unverified_transient"
    else:
        status = "clean"

    return _result(
        status,
        checked=len(reg) - len(pending),
        results=results,
        findings=findings,
        failures=failures,
        pending=pending,
        transient=transient,
        retry_probe_ids=[r["probe_id"] for r in transient],
    )


def register(server) -> None:
    @server.tool(
        name="noctus.dev.verify_db_guards",
        description=(
            "Executable proof that a declared database guard (trigger/CHECK/"
            "UNIQUE constraint) actually refuses what it claims to refuse — "
            "runs the exact forbidden operation against PRODUCTION inside a "
            "transaction that is rolled back by construction (see "
            "wrap_rollback_only), never by convention. The refusal IS the "
            "pass; an operation that SUCCEEDS is the finding. Fail-closed: a "
            "probe with no fixture row, an unclassifiable executor error, or "
            "no credentials is a FAILURE, never a silent skip. Wired into "
            "noctus.dev.predeploy_check as the db_guards leg. Seeded with the "
            "social_wiring.matricula_extracoes write-once trigger (6 frozen "
            "columns), its ruido shape CHECK, matricula_abertura_blocos's 3 "
            "CHECK constraints + its (extracao_id, campo) UNIQUE index, the "
            "platform-wide zero-public-storage-buckets state assertion, and "
            "core.audit_logs's append-only guard (UPDATE always refused, "
            "DELETE refused outside purge_expired_audit_logs). "
            "Transport failures (DNS/timeout/reset/429/502-504) are retried automatically (paced 1s/3s/9s); "
            "any that still fail come back status='unverified_transient' with `retry_probe_ids` -- pass them as "
            "`probe_ids` to re-run ONLY those probes. "
            "Returns {status, checked, results, findings, failures, transient, retry_probe_ids, error}. "
            "KB § PATTERNS/common/methodology-execution-discipline.md § 8."
        ),
    )
    def _verify_db_guards(project_ref: str = DEFAULT_PROJECT_REF, probe_ids: list[str] | None = None) -> dict:
        return verify_db_guards(project_ref=project_ref, probe_ids=probe_ids)


__all__ = [
    "GuardProbe",
    "DEFAULT_REGISTRY",
    "REGISTERED_GUARD_NAMES",
    "derive_organ_probes",
    "derive_fact_log_probes",
    "derive_transition_log_probes",
    "full_registry",
    "wrap_rollback_only",
    "run_probe",
    "verify_db_guards",
    "register",
]
