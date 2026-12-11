"""Tests for ``noctus.dev.verify_db_guards`` — executable proof that a
declared database guard actually REFUSES what it claims to refuse.

All tests are fully hermetic — a scripted ``_CannedExecutor`` (no real
Supabase calls), matching the ``SqlExecutor`` Protocol+Fake+Real DI seam
``noctus.dev.migrate_product`` establishes. No monkey-patching of our own
code (per ``KB § PATTERNS/compliance/testing.md``).

The runner's classification is ENTIRELY driven by the sentinel text a
probe's SQL would raise INSIDE Postgres (``NOC_PROBE:<outcome>: ...``) —
so these tests exercise the runner by scripting exactly that text back
from the executor, the same way a real Management-API HTTP error would
surface it. This is what makes the negative control meaningful: it does
not require a real database at all, only a faithful stand-in for what
Postgres would have said.
"""
from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "seed" / "lib" / "backend"))

from tools.noctus.dev.verify_db_guards import (  # noqa: E402
    _AGENTS_CAMADAS_PROBES,
    _AGENTS_CATALOGO_PROBES,
    _AGENTS_EMERGENCIA_PROBES,
    _AGENTS_EVAL_LOOP_CONFIG_PROBES,
    _AGENTS_EVAL_LOOP_EVENTOS_PROBES,
    _AGENTS_EVAL_LOOP_REFINO_PROBES,
    _AGENTS_EVAL_LOOP_REFINO_ENDURECIMENTO_PROBES,
    _AGENTS_SW_CANAL_EVENTOS_PROBES,
    _AGENTS_EVAL_LOOP_PROBES,
    _AGENTS_EVAL_UM_POR_USUARIO_PROBES,
    _AGENTS_FALLBACK_PROBES,
    _AGENTS_GERACAO_PROBES,
    _AGENTS_ONBOARDING_PROBES,
    _AGENTS_ISOLATION_PROBES,
    _AGENTS_BIA_PROBES,
    _AGENTS_JULIA_V2_PROBES,
    _AGENTS_RETOMADA_PROBES,
    DEFAULT_REGISTRY,
    REGISTERED_GUARD_NAMES,
    GuardProbe,
    _classify_setup_failure,
    run_probe,
    verify_db_guards,
    wrap_rollback_only,
)


class _CannedExecutor:
    """Returns a FIXED canned result for every ``execute()`` call,
    regardless of the SQL text — sufficient here because a probe's
    outcome is entirely determined by what Postgres WOULD have raised,
    which these tests script directly rather than re-deriving from SQL
    text."""

    def __init__(self, *, ok: bool, error: str | None = None, rows: list[dict] | None = None):
        self.ok = ok
        self.error = error
        self.rows = rows if rows is not None else []
        self.executed: list[str] = []

    def execute(self, sql: str) -> dict:
        self.executed.append(sql)
        return {"ok": self.ok, "rows": self.rows, "error": self.error}


_ANY_PROBE = GuardProbe(
    id="fixture.probe",
    product="fixture-product",
    schema="fixture_schema",
    guard_name="fixture_guard",
    kind="write_refusal",
    migrations=("000_fixture.sql",),
    rationale="a fixture probe for these tests",
    sql="DO $noc_probe$\nBEGIN\n  RAISE EXCEPTION 'NOC_PROBE:refused: fixture';\nEND;\n$noc_probe$;",
)


# ---------------------------------------------------------------------------
# wrap_rollback_only — the structural seam
# ---------------------------------------------------------------------------


class TestWrapRollbackOnly:
    def test_sandwiches_begin_and_rollback(self):
        wrapped = wrap_rollback_only(_ANY_PROBE.sql)
        lines = wrapped.strip().splitlines()
        assert lines[0] == "BEGIN;"
        assert lines[-1] == "ROLLBACK;"

    def test_never_emits_a_bare_commit(self):
        """No probe run through this wrapper can ever contain COMMIT —
        this is the module's own emitter, and it literally does not have
        the string 'COMMIT' anywhere in its vocabulary."""
        wrapped = wrap_rollback_only(_ANY_PROBE.sql)
        assert "COMMIT" not in wrapped.upper()

    def test_refuses_empty_sql(self):
        import pytest

        with pytest.raises(ValueError):
            wrap_rollback_only("")

    def test_refuses_a_probe_that_is_not_exactly_one_do_block(self):
        """A probe body that tries to smuggle a second top-level statement
        alongside the DO block (e.g. its own explicit COMMIT) is refused
        BEFORE it ever reaches the database — the static half of the
        rollback-only guarantee."""
        import pytest

        sneaky = _ANY_PROBE.sql + "\nCOMMIT;"
        with pytest.raises(ValueError):
            wrap_rollback_only(sneaky)

    def test_refuses_sql_missing_the_probe_tag(self):
        import pytest

        with pytest.raises(ValueError):
            wrap_rollback_only("SELECT 1;")

    def test_every_registry_probe_wraps_cleanly(self):
        """Every probe actually shipped in DEFAULT_REGISTRY is built via
        the shared `_do_block` constructor and wraps without error — this
        would fail loudly for any registry entry hand-assembled outside
        that seam."""
        for probe in DEFAULT_REGISTRY:
            wrapped = wrap_rollback_only(probe.sql)
            assert wrapped.startswith("BEGIN;\n")
            assert wrapped.rstrip().endswith("ROLLBACK;")
            assert "COMMIT" not in wrapped.upper()


# ---------------------------------------------------------------------------
# run_probe — classification from the sentinel channel
# ---------------------------------------------------------------------------


class TestRunProbeClassification:
    def test_refused_is_a_pass(self):
        ex = _CannedExecutor(ok=False, error="ERROR: NOC_PROBE:refused: guard fired as expected")
        result = run_probe(_ANY_PROBE, ex)
        assert result["status"] == "pass"
        assert result["outcome"] == "refused"
        assert result["severity"] is None

    def test_clean_state_assertion_is_a_pass(self):
        ex = _CannedExecutor(ok=False, error="NOC_PROBE:clean: 0 public buckets")
        result = run_probe(_ANY_PROBE, ex)
        assert result["status"] == "pass"
        assert result["outcome"] == "clean"

    def test_permitted_is_a_high_severity_finding(self):
        """THE core case: the guard did NOT fire. This must never read as
        a pass."""
        ex = _CannedExecutor(ok=False, error="ERROR: NOC_PROBE:permitted: UPDATE succeeded, guard did not fire")
        result = run_probe(_ANY_PROBE, ex)
        assert result["status"] == "finding"
        assert result["outcome"] == "permitted"
        assert result["severity"] == "high"

    def test_allowed_is_a_pass(self):
        """The `write_allowed` (migration 165) inverse-polarity pair:
        success is the pass."""
        ex = _CannedExecutor(ok=False, error="ERROR: NOC_PROBE:allowed: UPDATE succeeded, sanctioned edit let through")
        result = run_probe(_ANY_PROBE, ex)
        assert result["status"] == "pass"
        assert result["outcome"] == "allowed"
        assert result["severity"] is None

    def test_blocked_is_a_high_severity_finding(self):
        """THE core case for a write_allowed probe: the guard fired on a
        SANCTIONED write. This must never read as a pass."""
        ex = _CannedExecutor(ok=False, error="ERROR: NOC_PROBE:blocked: texto_extraido não pode ser alterado")
        result = run_probe(_ANY_PROBE, ex)
        assert result["status"] == "finding"
        assert result["outcome"] == "blocked"
        assert result["severity"] == "high"

    def test_violation_state_assertion_is_a_critical_finding(self):
        ex = _CannedExecutor(ok=False, error="NOC_PROBE:violation: 2 public bucket(s) found")
        result = run_probe(_ANY_PROBE, ex)
        assert result["status"] == "finding"
        assert result["outcome"] == "violation"
        assert result["severity"] == "critical"

    def test_no_fixture_is_a_failure_never_a_skip(self):
        ex = _CannedExecutor(ok=False, error="NOC_PROBE:no_fixture: no row matching predicate")
        result = run_probe(_ANY_PROBE, ex)
        assert result["status"] == "failure"
        assert result["outcome"] == "no_fixture"

    def test_ambiguous_is_a_failure(self):
        """The wrong exception fired (not the guard under test) — this
        must not be misread as a refusal."""
        ex = _CannedExecutor(ok=False, error="NOC_PROBE:ambiguous: unrelated FK violation")
        result = run_probe(_ANY_PROBE, ex)
        assert result["status"] == "failure"
        assert result["outcome"] == "ambiguous"

    def test_unclassifiable_executor_error_is_a_failure(self):
        """A connectivity/HTTP error with no NOC_PROBE sentinel at all —
        the probe never even ran. Fail-closed, never a silent pass."""
        ex = _CannedExecutor(ok=False, error="HTTP 503 Service Unavailable")
        result = run_probe(_ANY_PROBE, ex)
        assert result["status"] == "failure"
        assert result["outcome"] is None

    def test_ok_true_with_no_sentinel_is_a_failure(self):
        """Every probe body raises on every branch (see module docstring)
        — an `ok=True` response means our own classification logic never
        ran. Silence must never be treated as a pass."""
        ex = _CannedExecutor(ok=True, rows=[])
        result = run_probe(_ANY_PROBE, ex)
        assert result["status"] == "failure"

    def test_malformed_probe_sql_is_refused_before_execution(self):
        bad_probe = GuardProbe(
            id="bad.probe",
            product="fixture-product",
            schema="fixture_schema",
            guard_name="bad_guard",
            kind="write_refusal",
            migrations=(),
            rationale="malformed on purpose",
            sql="SELECT 1;",  # not a DO $noc_probe$ block
        )
        ex = _CannedExecutor(ok=True)
        result = run_probe(bad_probe, ex)
        assert result["status"] == "failure"
        assert ex.executed == []  # never even reached the executor


# ---------------------------------------------------------------------------
# 🔴 Negative control — the classifier must FAIL a stubbed-to-permit guard.
# ---------------------------------------------------------------------------


class TestNegativeControl:
    def test_a_guard_stubbed_to_permit_is_never_reported_as_pass(self):
        """The meta-test: if the underlying guard logic were broken and
        silently permitted the forbidden write, this MUST NOT come back
        as status=pass. A probe/runner pair that can't fail here is the
        exact bug this tool exists to catch."""
        stubbed_permit = _CannedExecutor(
            ok=False,
            error=(
                "ERROR: NOC_PROBE:permitted: UPDATE "
                "social_wiring.matricula_extracoes.ruido for id=<uuid> "
                "succeeded — the write-once guard did not fire"
            ),
        )
        result = run_probe(DEFAULT_REGISTRY[0], stubbed_permit)
        assert result["status"] != "pass"
        assert result["status"] == "finding"
        assert result["severity"] == "high"


# ---------------------------------------------------------------------------
# The rollback property — nothing persists regardless of outcome.
# ---------------------------------------------------------------------------


class TestRollbackProperty:
    def test_every_probe_call_is_exactly_one_execute_and_always_carries_rollback(self):
        """Whatever the outcome, run_probe never issues more than the ONE
        wrapped statement per probe — the same statement that always ends
        in ROLLBACK; — so there is no second, unguarded call where a
        commit could sneak in."""
        for outcome_error in (
            "NOC_PROBE:refused: x",
            "NOC_PROBE:permitted: x",
            "NOC_PROBE:no_fixture: x",
        ):
            ex = _CannedExecutor(ok=False, error=outcome_error)
            run_probe(_ANY_PROBE, ex)
            assert len(ex.executed) == 1
            assert ex.executed[0].strip().startswith("BEGIN;")
            assert ex.executed[0].strip().endswith("ROLLBACK;")


# ---------------------------------------------------------------------------
# verify_db_guards — top-level aggregation + fail-closed posture
# ---------------------------------------------------------------------------


class TestVerifyDbGuards:
    def test_not_configured_when_no_executor_resolves(self, monkeypatch):
        """`executor=None` with no credentials resolvable -> not_configured,
        never a silent skip. Ambient-env absence is NOT enough to assert
        this hermetically: within the full test-suite process, an earlier
        test file's `configure_credentials(...)` call (real repo `.env`
        Supabase creds, used legitimately elsewhere) can leave the DB-first
        credential tier ABLE to resolve a real PAT for THIS test too — which
        would make `make_sql_executor()` return a REAL executor and this
        test's probe SQL would run against live production. Caught live
        2026-09-18: the full `mcp/noctusai/tests/` sweep actually executed
        `_ANY_PROBE`'s trivial fixture SQL against
        nyplttplcoyiiqjrvtiw.supabase.co (harmlessly — the wrap_rollback_only
        guarantee held — but a test must never depend on that for its own
        hermeticity). Same external-seam neutralization
        `test_check_storage_no_public_buckets.py` /
        `test_ensure_schema_exposure.py` / `test_migrate_product.py` use.
        """
        monkeypatch.delenv("SUPABASE_ACCESS_TOKEN", raising=False)
        monkeypatch.setattr(
            "noctusai_lib.config.credentials.resolve_credential",
            lambda *a, **k: None,
        )
        result = verify_db_guards(executor=None, registry=(_ANY_PROBE,))
        assert result["status"] == "not_configured"
        assert result["ok"] is False

    def test_empty_registry_is_an_error_not_a_silent_clean(self):
        result = verify_db_guards(executor=_CannedExecutor(ok=False, error="NOC_PROBE:refused: x"), registry=())
        assert result["status"] == "error"

    def test_all_pass_is_clean(self):
        ex = _CannedExecutor(ok=False, error="NOC_PROBE:refused: fixture")
        result = verify_db_guards(executor=ex, registry=(_ANY_PROBE,))
        assert result["status"] == "clean"
        assert result["ok"] is True
        assert result["checked"] == 1
        assert result["findings"] == []
        assert result["failures"] == []

    def test_one_finding_blocks_even_with_others_passing(self):
        class _SequencedExecutor:
            def __init__(self, responses):
                self._responses = list(responses)
                self.executed = []

            def execute(self, sql):
                self.executed.append(sql)
                return self._responses.pop(0)

        ex = _SequencedExecutor(
            [
                {"ok": False, "rows": None, "error": "NOC_PROBE:refused: x"},
                {"ok": False, "rows": None, "error": "NOC_PROBE:permitted: x"},
            ]
        )
        second_probe = GuardProbe(
            id="fixture.probe.2",
            product="fixture-product",
            schema="fixture_schema",
            guard_name="fixture_guard_2",
            kind="write_refusal",
            migrations=(),
            rationale="a second fixture probe",
            sql=_ANY_PROBE.sql,
        )
        result = verify_db_guards(executor=ex, registry=(_ANY_PROBE, second_probe))
        assert result["status"] == "violations_found"
        assert result["ok"] is False
        assert len(result["findings"]) == 1
        assert result["findings"][0]["guard_name"] == "fixture_guard_2"

    def test_a_failure_with_no_findings_is_unverified_not_clean(self):
        ex = _CannedExecutor(ok=False, error="NOC_PROBE:no_fixture: nothing to test against")
        result = verify_db_guards(executor=ex, registry=(_ANY_PROBE,))
        assert result["status"] == "unverified"
        assert result["ok"] is False


# ---------------------------------------------------------------------------
# Registry sanity — every seeded probe is well-formed.
# ---------------------------------------------------------------------------


class TestSelfProvisioning:
    """2026-09-19: the matricula_extracoes frozen-column probes moved from
    a dynamic-fixture design (search for an existing row matching a
    predicate) to self-provisioning (INSERT their own specimen row(s))
    after a live prod run showed `codigo`/`imovel_documento_id` reporting
    a PERMANENT `no_fixture` — zero matching rows in prod, a state that
    was never going to change, which would have made `predeploy_check`'s
    `db_guards` leg permanently red for a reason unrelated to
    correctness. These tests pin that every frozen-column probe is
    self-provisioning by construction, not by accident."""

    def _matricula_frozen_column_probes(self):
        return [
            p for p in DEFAULT_REGISTRY
            if p.guard_name == "matricula_extracoes_protege_concluida"
        ]

    def test_every_frozen_column_probe_inserts_its_own_specimen_row(self):
        probes = self._matricula_frozen_column_probes()
        # 6 pre-165 (texto_extraido, codigo, imovel_documento_id,
        # arquivo_origem_id, substituida_por, ruido) + 2 from migration 165
        # (the boilerplate-only deletion, both the allowed and the
        # still-refused directions).
        assert len(probes) == 8
        for probe in probes:
            assert "INSERT INTO social_wiring.matricula_extracoes" in probe.sql, (
                f"{probe.id} does not self-provision a matricula_extracoes row"
            )

    def test_codigo_probe_self_provisions_its_fk_target(self):
        probe = next(p for p in DEFAULT_REGISTRY if p.id == "matricula_extracoes.codigo.frozen_after_set")
        assert "INSERT INTO social_wiring.imovel_registry" in probe.sql

    def test_imovel_documento_id_probe_self_provisions_its_full_fk_chain(self):
        probe = next(
            p for p in DEFAULT_REGISTRY
            if p.id == "matricula_extracoes.imovel_documento_id.frozen_after_set"
        )
        assert "INSERT INTO social_wiring.imovel_registry" in probe.sql
        assert "INSERT INTO social_wiring.imoveis" in probe.sql
        assert "INSERT INTO social_wiring.imovel_documentos" in probe.sql

    def test_arquivo_origem_id_probe_self_provisions_its_fk_target(self):
        probe = next(
            p for p in DEFAULT_REGISTRY
            if p.id == "matricula_extracoes.arquivo_origem_id.frozen_after_set"
        )
        assert "INSERT INTO social_wiring.matricula_extracao_arquivos" in probe.sql

    def test_substituida_por_probe_self_provisions_both_of_its_own_rows(self):
        probe = next(
            p for p in DEFAULT_REGISTRY
            if p.id == "matricula_extracoes.substituida_por.frozen_after_set"
        )
        # Two INSERTs into matricula_extracoes: the superseded row, then
        # the row under test — self-referential, no other table involved.
        assert probe.sql.count("INSERT INTO social_wiring.matricula_extracoes") == 2

    def test_the_only_remaining_no_fixture_dependency_is_the_org_id_borrow(self):
        """Every frozen-column probe's `no_fixture` branch fires ONLY for
        the shared org_id borrow — never for a column-specific ambient
        predicate (the exact shape that broke live)."""
        for probe in self._matricula_frozen_column_probes():
            assert "no existing social_wiring.matricula_extracoes row to borrow an org_id from" in probe.sql


class TestBrandingProbes:
    """Migration 204's three partial unique indexes have real probes."""

    _GUARDS = {
        "mc_brand_kits_one_template_per_org",
        "mc_brand_kits_unowned_slug_uniq",
        "mc_brand_references_asset_uniq",
    }

    def test_each_index_has_a_probe_that_inserts_a_duplicate(self):
        probes = {p.guard_name: p for p in DEFAULT_REGISTRY if p.product == "social-wiring" and p.guard_name in self._GUARDS}
        assert set(probes) == self._GUARDS
        for probe in probes.values():
            assert probe.kind == "write_refusal"
            assert probe.sql.count("INSERT INTO social_wiring.mc_brand_") >= 2
            assert "NOC_PROBE:refused" in probe.sql

    def test_not_left_in_the_unprobeable_allowlist(self):
        from tools.noctus.dev.compliance import _GUARD_PROBE_ALLOWLIST

        assert not [e for e in _GUARD_PROBE_ALLOWLIST if e[1] in self._GUARDS]


class TestRegistrySanity:
    def test_registry_is_non_empty(self):
        assert len(DEFAULT_REGISTRY) >= 10

    def test_every_probe_has_a_registered_guard_name(self):
        for probe in DEFAULT_REGISTRY:
            assert probe.guard_name in REGISTERED_GUARD_NAMES

    def test_probe_ids_are_unique(self):
        ids = [p.id for p in DEFAULT_REGISTRY]
        assert len(ids) == len(set(ids))

    def test_every_probe_sql_contains_a_no_fixture_or_needs_no_fixture(self):
        """Every write_refusal / (fixture-dependent) probe declares an
        explicit no_fixture escape hatch; the platform-wide state
        assertion needs none (nothing is fixture-dependent about reading
        storage.buckets)."""
        for probe in DEFAULT_REGISTRY:
            if probe.kind == "state_assertion":
                continue
            assert "no_fixture" in probe.sql

    def test_every_probe_ends_in_a_sentinel_raising_branch_for_permitted(self):
        """Every probe's 'the guard misbehaved' branch raises a
        recognised sentinel — `permitted`/`violation` for the
        write_refusal/state_assertion pair, or `blocked` for the
        INVERSE-polarity `write_allowed` kind (migration 165), where the
        guard misbehaving means it wrongly refused a sanctioned write."""
        for probe in DEFAULT_REGISTRY:
            assert (
                "NOC_PROBE:permitted" in probe.sql
                or "NOC_PROBE:violation" in probe.sql
                or "NOC_PROBE:blocked" in probe.sql
            )

    def test_every_probe_wrapped_sql_parses_as_exactly_three_statements(self):
        """Structural sanity check (statement-count only — see the NEXT
        test for the actual quote-escaping regression guard, and its
        docstring for why THIS check alone would not have caught that
        bug): `noctusai_lib.testing.migration_parser._walk_statements`
        (the same dollar-quote/string-aware splitter
        `check_migration_guard_has_probe` uses) must see every wrapped
        probe as exactly `BEGIN;` / one DO block / `ROLLBACK;`. This DOES
        catch a different malformation class — an unbalanced dollar-tag,
        an unclosed paren, a stray top-level `;` outside any string —
        just not a Postgres-GRAMMAR-level defect inside an otherwise
        lexically-balanced string (the walker tracks quote/paren
        NESTING, not RAISE EXCEPTION's own argument grammar)."""
        from noctusai_lib.testing.migration_parser import _walk_statements

        for probe in DEFAULT_REGISTRY:
            wrapped = wrap_rollback_only(probe.sql)
            stmts = [s for s in _walk_statements(wrapped) if s.strip()]
            assert len(stmts) == 3, (
                f"{probe.id}: expected exactly 3 statements "
                f"(BEGIN;/DO block/ROLLBACK;), got {len(stmts)}: {stmts}"
            )
            assert stmts[0].strip() == "BEGIN;", probe.id
            assert stmts[1].strip().startswith("DO $noc_probe$"), probe.id
            assert stmts[2].strip() == "ROLLBACK;", probe.id

    def test_a_predicate_containing_a_quote_round_trips_through_the_shape_helpers(self):
        """THE actual regression test for the 2026-09-18 quote-escaping
        bug (caught live against prod, not by any test before this one).

        🔴 Verified by hand that the PRECEDING test (statement-count via
        `_walk_statements`) does NOT catch this bug and must not be
        mistaken for doing so: `status = 'concluida'` contributes an
        EVEN number of embedded quotes (one open, one close) to the
        message literal, so the walker's naive quote-toggle counting
        nets back to "not in a string" at the same point regardless of
        whether the escape ran — it still sees exactly one DO block,
        because splitting on TOP-LEVEL statement boundaries doesn't need
        the walker to understand RAISE EXCEPTION's own argument grammar.
        Postgres's real parser does need that, and rejects
        `'...literal1' concluida] to probe...'literal2'` as a malformed
        argument list — a defect this offline tool structurally cannot
        see. This test instead asserts the one thing that DOES prove the
        fix: the ESCAPED form (a doubled quote) must be the literal text
        `_sql_lit` produced, landing inside the rendered SQL. That
        assertion fails against the pre-fix generator (confirmed by hand
        against the actual pre-fix source before writing this test) and
        passes against the fixed one — the negative control this
        methodology requires of every guard-shaped check.
        """
        from tools.noctus.dev.verify_db_guards import (
            _frozen_column_probe,
            _insert_check_probe,
        )

        quoted_predicate = "status = 'concluida'"
        frozen_sql = _frozen_column_probe(
            schema="s", table="t", column="c",
            fixture_predicate=quoted_predicate,
            bad_value_sql="'x'",
            guard_fragment="cannot 'change' this",
        )
        # The escaped form (doubled quote) must appear in the rendered
        # SQL — proof the predicate's text actually reached the message
        # through `_sql_lit`, not merely that no error was raised.
        assert "status = ''concluida''" in frozen_sql
        # And the RAW (single-quote) form must NOT appear inside the
        # no_fixture message — that shape is exactly the pre-fix defect.
        assert "matching [status = 'concluida']" not in frozen_sql

        insert_sql = _insert_check_probe(
            schema="s", table="t", columns_sql="a, b", values_sql="1, 2",
            fixture_from="s.t",
            fixture_description="no row matching status = 'concluida' here",
            guard_fragment='constraint "it\'s a test"',
        )
        assert "status = ''concluida''" in insert_sql
        assert "matching status = 'concluida' here" not in insert_sql

    def test_run_probe_result_carries_both_id_and_probe_id(self):
        """2026-09-18: an external runner reading a bare `id` field printed
        `?` for every probe because run_probe only ever returned
        `probe_id`. Both keys must carry the same value."""
        ex = _CannedExecutor(ok=False, error="NOC_PROBE:refused: fixture")
        result = run_probe(_ANY_PROBE, ex)
        assert result["id"] == _ANY_PROBE.id
        assert result["probe_id"] == _ANY_PROBE.id


class TestAgentsStudioProbes:
    """Migrations 012 + 013 (agents Agent Studio) — one self-provisioning
    probe per guard object `check_migration_guard_has_probe` detects in
    those files, plus the extra refusal paths the wave-1 security review
    asked to prove (published DELETE, child DELETE, substituida -> ativa,
    compiled_prompts DELETE)."""

    _GUARDS = {
        "agent_versions_one_ativa_idx",
        "agent_versions_one_rascunho_idx",
        "guard_agent_version_immutable",
        "guard_version_child_immutable",
        "guard_skill_file_immutable",
        "guard_compiled_prompt_immutable",
        "guard_audit_log_append_only",
        "guard_client_entry_cap",
        "agents_publicacao_limiar_floor",
        "agent_versions_override_reason_len",
        "eval_results_status_check",
        "eval_runs_modelo_geracao_check",
        "eval_runs_limite_usd_check",
        "agent_personas_model_check",
        "agent_versions_model_check",
        "agent_versions_provider_check",
        "agents_runtime_check",
        # Lais A2 (migration 025).
        "conversations_channel_owner_check",
        # uq_agents_conversations_channel_ref: dropped by migration 035, probe retired (successor uq_agents_threads_channel)
        "uq_agents_channel_inbound_msg",
        "agent_audit_log_identifica_agente",
        # Julia-line E1 (migration 059): an org spec's tipo must be a typed format.
        "agent_version_specs_tipo_check",
        # Agent Packages A11/A12 (migration 070): DB-source dev agents.
        "agents_fonte_check",
        "guard_agent_fonte_immutable",
        "agents_superficie_claude_check",
        "agents_kind_check",
    }
    _MIGRATIONS = {
        ("012_agent_studio_definitions.sql",),
        ("013_agent_studio_knowledge_evals.sql",),
        ("013_agent_studio_knowledge_evals.sql", "014_agent_studio_cost.sql"),
        ("006_agents.sql", "015_haiku_model.sql"),
        ("012_agent_studio_definitions.sql", "015_haiku_model.sql"),
        ("012_agent_studio_definitions.sql", "024_llm_provider_runtime.sql"),
        ("012_agent_studio_definitions.sql", "025_channel_conversations.sql"),
        ("012_agent_studio_definitions.sql", "048_agent_lifecycle_delete.sql"),
        ("012_agent_studio_definitions.sql", "031_julia_v2_conteudo.sql", "059_spec_tipos_tipados.sql"),
        ("070_agent_db_source.sql",),
    }

    @staticmethod
    def _probes():
        # 012-017 studio guards only; migration 018 (editorial adoption) has its own class below.
        return [
            p for p in DEFAULT_REGISTRY
            if p.product == "agents" and not p.id.startswith("agents_editorial.")
            and not p.id.endswith(".anon_holds_no_sequence_privilege")
            # browser-read lockdown (036) = catalog state assertions, no fixture; own file asserts them
            and not p.id.startswith(("agents.content_tables.", "agents.status_pagina.", "agents.grants."))
            # Julia-line 060 platform grant ledger: one-live unique, own probe (service-role table, no agent fixture)
            # Julia v2 031-040: own group, proven on the real chain in test_agents_julia_v2_probes_on_replay.py
            and p not in _AGENTS_JULIA_V2_PROBES
            and p not in _AGENTS_GERACAO_PROBES
            # 073 agent layers: own group, proven on the real chain in test_agents_camadas_probes_on_replay.py
            and p not in _AGENTS_CAMADAS_PROBES
            # 074 fallback number: own group (runtime_settings, no agent fixture), same replay file
            and p not in _AGENTS_FALLBACK_PROBES
            and p not in _AGENTS_EVAL_LOOP_PROBES  # 075: same replay file
            and p not in _AGENTS_EVAL_LOOP_CONFIG_PROBES  # 086 loop config: same replay file
            and p not in _AGENTS_EVAL_UM_POR_USUARIO_PROBES  # 087 one run per user: same replay file
            and p not in _AGENTS_EVAL_LOOP_EVENTOS_PROBES  # 088 loop events append-only: same replay file
            and p not in _AGENTS_EVAL_LOOP_REFINO_PROBES  # 091 refine events: same replay file
            and p not in _AGENTS_EVAL_LOOP_REFINO_ENDURECIMENTO_PROBES  # 093 refine hardening: same replay file
            and p not in _AGENTS_SW_CANAL_EVENTOS_PROBES  # 090 channel events append-only: same replay file
            and p not in _AGENTS_ONBOARDING_PROBES  # 089 onboarding ledger: same replay file
            and p not in _AGENTS_EMERGENCIA_PROBES  # 079: same replay file
            and p not in _AGENTS_RETOMADA_PROBES  # 080 follow-up cap: same replay file
            and p not in _AGENTS_CATALOGO_PROBES  # 081 offer catalogue: same replay file
            and p not in _AGENTS_ISOLATION_PROBES
            and p not in _AGENTS_BIA_PROBES  # 100 Bia v0: proven on the real chain in test_agents_bia_schema_on_replay.py
        ]

    def test_every_studio_guard_has_a_probe(self):
        assert {p.guard_name for p in self._probes()} == self._GUARDS

    #: Guards a 012-014 migration creates and a LATER migration drops on purpose: their probe is retired, since a probe
    #: for a dropped guard reports `permitted` forever. 071 (parallel eval runs, owner 2026-11-09) drops this one.
    _RETIRED = {"eval_runs_one_active_per_version_idx"}

    def test_every_detected_guard_in_012_to_014_is_registered(self):
        from tools.noctus.dev.compliance import _detect_guard_objects

        root = Path(__file__).resolve().parents[3] / "products" / "agents" / "backend" / "migrations"
        for name in ("012_agent_studio_definitions.sql", "013_agent_studio_knowledge_evals.sql", "014_agent_studio_cost.sql"):
            detected = {g["guard_name"] for g in _detect_guard_objects((root / name).read_text())}
            assert detected <= self._GUARDS | self._RETIRED, (name, detected - self._GUARDS - self._RETIRED)

    def test_review_refusal_paths_are_probed(self):
        ids = {p.id for p in self._probes()}
        assert {
            "agent_versions.published_delete_refused",
            "agent_versions.substituida_to_ativa_refused",
            "agent_prompt_sections.child_delete_under_published_parent",
            "compiled_prompts.delete_refused",
            "agents.publicacao_limiar_floor",
            "agent_versions.override_reason_len",
        } <= ids

    def test_probes_self_provision_and_borrow_nothing(self):
        for p in self._probes():
            assert "gen_random_uuid()" in p.sql, p.id
            assert "INSERT INTO agents.agents" in p.sql, p.id
            assert "SELECT org_id" not in p.sql, p.id  # never borrows a real org
            assert "to_regclass('agents.agent_versions')" in p.sql, p.id
            assert p.migrations in self._MIGRATIONS, p.id

    def test_schema_constant_is_declared_once(self):
        src = (Path(__file__).resolve().parents[1] / "tools" / "noctus" / "dev" / "verify_db_guards.py").read_text()
        assert src.count('_AGENTS_SCHEMA = "agents"') == 1

    def test_probe_bodies_parse_as_plpgsql(self):
        parser = pytest.importorskip("pglast.parser")
        for p in self._probes():
            parser.parse_plpgsql_json(p.sql.replace("DO $noc_probe$", "CREATE FUNCTION f() RETURNS void LANGUAGE plpgsql AS $noc_probe$", 1))


class TestAgentsEditorialProbes:
    """Migration 018 (agents adopts the editorial workflow): every guard it declares is
    probed, the probes run the REAL migration text in a scratch schema (nothing borrowed
    from production), and the backfill proof is registered."""

    _MIG = "products/agents/backend/migrations/018_editorial_workflow.sql"

    @classmethod
    def _probes(cls):
        return [p for p in DEFAULT_REGISTRY if p.id.startswith("agents_editorial.")]

    def test_every_detected_guard_in_018_is_registered(self):
        from tools.noctus.dev.compliance import _detect_guard_objects

        text = (Path(__file__).resolve().parents[3] / self._MIG).read_text()
        detected = {g["guard_name"] for g in _detect_guard_objects(text)}
        registered = {p.guard_name for p in DEFAULT_REGISTRY}
        assert detected and detected <= registered, detected - registered

    def test_the_backfill_proof_and_the_publish_paths_are_probed(self):
        ids = {p.id for p in self._probes()}
        assert {
            "agents_editorial.backfill_keeps_retrieval",
            "agents_editorial.publish_syncs_the_row",
            "agents_editorial.archive_deactivates_the_row",
            "agents_editorial.direct_content_edit_refused",
            "agents_editorial.unpublished_cannot_be_active",
            "agents_editorial.ungoverned_documents_unaffected",
        } <= ids

    def test_probes_use_the_real_migration_in_a_scratch_schema(self):
        for p in self._probes():
            assert p.migrations == (self._MIG,), p.id
            assert p.schema == "noc_probe_agents_ed", p.id
            assert "SELECT org_id" not in p.sql, p.id
            assert "CREATE SCHEMA noc_probe_agents_ed" in p.sql, p.id
            assert "agents.knowledge_documents" not in p.sql, p.id  # never touches the live schema

    def test_probe_bodies_parse_as_plpgsql(self):
        parser = pytest.importorskip("pglast.parser")
        for p in self._probes():
            parser.parse_plpgsql_json(p.sql.replace(
                "DO $noc_probe$", "CREATE FUNCTION f() RETURNS void LANGUAGE plpgsql AS $noc_probe$", 1
            ))


class TestIgigCrmProbes:
    """igig CRM foundation (017/018/019 + the 006/010 guards whose SQLite
    mirrors that change touched): every detected guard is probed, and every
    probe fabricates its own rows (no production data borrowed)."""

    _ROOT = Path(__file__).resolve().parents[3] / "products" / "igig" / "backend" / "migrations"

    @staticmethod
    def _probes():
        # State assertions read the catalog and fabricate/borrow no rows (sequence lockdown, browser lockdown).
        return [p for p in DEFAULT_REGISTRY if p.product == "igig" and p.kind != "state_assertion"]

    def test_every_detected_guard_in_017_to_020_is_registered(self):
        from tools.noctus.dev.compliance import _detect_guard_objects

        registered = {p.guard_name for p in self._probes()}
        for name in ("017_igig_pipeline.sql", "018_igig_crm.sql", "019_card_hub.sql",
                     "020_igig_orcamentos.sql"):
            detected = {g["guard_name"] for g in _detect_guard_objects((self._ROOT / name).read_text())}
            assert detected and detected <= registered, (name, detected - registered)

    def test_the_touched_pre_017_guards_are_probed_too(self):
        registered = {p.guard_name for p in self._probes()}
        assert {"idx_igig_apontamento_aberto", "idx_igig_integracao_canal"} <= registered

    def test_every_probe_migration_file_exists(self):
        for p in self._probes():
            for m in p.migrations:
                assert (self._ROOT / m).is_file(), (p.id, m)

    def test_probes_self_provision_and_borrow_nothing(self):
        for p in self._probes():
            assert "v_org uuid := gen_random_uuid()" in p.sql, p.id
            assert "SELECT org_id" not in p.sql, p.id
            assert "to_regclass('igig.negocio')" in p.sql, p.id
            assert f"'%{p.guard_name}%'" in p.sql, p.id

    def test_probe_bodies_parse_as_plpgsql(self):
        parser = pytest.importorskip("pglast.parser")
        for p in self._probes():
            parser.parse_plpgsql_json(p.sql.replace(
                "DO $noc_probe$", "CREATE FUNCTION f() RETURNS void LANGUAGE plpgsql AS $noc_probe$", 1
            ))


class TestEditorialProbes:
    """Seed editorial workflow (`editorial_tables` template): every guard the
    template defines has a behaviour probe, and every probe builds its OWN
    scratch schema from the template inside the rolled-back transaction."""

    @staticmethod
    def _probes():
        return [p for p in DEFAULT_REGISTRY if p.product == "seed-editorial"]

    def test_every_detected_guard_in_the_template_is_registered(self):
        from noctusai_lib.domain.sql_templates import editorial_tables
        from tools.noctus.dev.compliance import _detect_guard_objects

        detected = {g["guard_name"] for g in _detect_guard_objects(editorial_tables("demo"))}
        registered = {p.guard_name for p in self._probes()}
        assert detected, "detector found no guard in the template — the test would be vacuous"
        assert detected <= registered, detected - registered
        assert {
            "editorial_guard_immutable", "editorial_guard_via_transition", "editorial_transition",
            "editorial_create_item", "editorial_items_state_check", "editorial_versions_sha_check",
            "editorial_events_motivo_check", "editorial_items_org_kind_ref_key",
        } <= registered

    def test_separation_of_duties_and_write_once_paths_are_probed(self):
        ids = {p.id for p in self._probes()}
        assert {
            "editorial_versions.update_refused", "editorial_versions.delete_refused",
            "editorial_events.update_refused", "editorial_events.delete_refused",
            "editorial_items.direct_state_write_refused", "editorial_events.forged_insert_refused",
            "editorial_transition.self_approval_refused", "editorial_transition.same_approver_refused",
            "editorial_transition.publish_without_signoff_refused", "editorial_transition.missing_grant_refused",
            "editorial_transition.illegal_transition_refused", "editorial_transition.full_round_allowed",
        } <= ids

    def test_the_sanctioned_path_has_an_inverse_polarity_probe(self):
        allowed = [p for p in self._probes() if p.kind == "write_allowed"]
        assert [p.id for p in allowed] == ["editorial_transition.full_round_allowed"]
        assert "NOC_PROBE:allowed" in allowed[0].sql and "NOC_PROBE:blocked" in allowed[0].sql

    def test_probes_self_provision_a_scratch_schema_and_borrow_nothing(self):
        for p in self._probes():
            assert "CREATE SCHEMA noc_probe_editorial" in p.sql, p.id
            assert "EXECUTE $tpl$" in p.sql and "editorial_create_item" in p.sql, p.id
            assert "SELECT org_id" not in p.sql, p.id
            assert "v_org uuid := gen_random_uuid()" in p.sql, p.id
            assert "no_fixture" in p.sql, p.id
            assert p.schema == "noc_probe_editorial"

    def test_probe_wraps_as_one_rollback_only_statement(self):
        for p in self._probes():
            wrapped = wrap_rollback_only(p.sql)
            assert wrapped.startswith("BEGIN;") and wrapped.endswith("ROLLBACK;")

    def test_probe_bodies_parse_as_plpgsql(self):
        parser = pytest.importorskip("pglast.parser")
        for p in self._probes():
            parser.parse_plpgsql_json(p.sql.replace(
                "DO $noc_probe$", "CREATE FUNCTION f() RETURNS void LANGUAGE plpgsql AS $noc_probe$", 1
            ))

    def test_a_refusal_sentinel_classifies_as_pass(self):
        p = next(p for p in self._probes() if p.id == "editorial_transition.self_approval_refused")
        ex = _CannedExecutor(ok=False, error="NOC_PROBE:refused: editorial_self_approval")
        assert run_probe(p, ex)["status"] == "pass"
        ex = _CannedExecutor(ok=False, error="NOC_PROBE:permitted: the author approving ... succeeded")
        assert run_probe(p, ex)["status"] == "finding"


class TestAnonSequenceProbes:
    """The template's 001 granted anon ALL on sequences in every product (cleared
    2026-10-10 by one forward migration per active product)."""

    _ROOT = Path(__file__).resolve().parents[3]

    def test_one_state_assertion_per_lockdown_migration(self):
        probes = [p for p in DEFAULT_REGISTRY if p.id.endswith(".anon_holds_no_sequence_privilege")]
        assert {p.product for p in probes} == {
            "seed", "social-wiring", "agents", "igig", "academia-de-reciclagem"}
        for p in probes:
            assert p.kind == "state_assertion"
            assert f"n.nspname = '{p.schema}'" in p.sql and "defaclobjtype = 'S'" in p.sql
            (migration,) = p.migrations
            assert (self._ROOT / "products" / p.product / "backend" / "migrations" / migration).is_file(), p.id



class TestSw241EsteiraProbes:
    """Migration 241 (Esteira de reels): the 13 contract probes (esteira-contract.md 2.6) + one per remaining declared guard."""

    _IDS = {
        "sw241_post_headline_outra_marca", "sw241_post_roteiro_outra_marca",
        "sw241_headline_unico_por_post", "sw241_roteiro_unico_por_post",
        "sw241_post_formato", "sw241_post_titulo_vazio", "sw241_post_hashtags_max",
        "sw241_post_permalink", "sw241_stage_esteira_ok", "sw241_stage_pipeline_invalido",
        "sw241_equipe_nome_unico", "sw241_headline_delete_nulls_only_fk", "sw241_status_pagina",
    }
    _EXTRA = {
        "sw241_movimento_pipeline_invalido", "sw241_post_legenda_max", "sw241_post_primeiro_comentario_max",
        "sw241_post_links_producao_array", "sw241_post_motivo_bloqueio_max", "sw241_post_nota_descricao_unica",
        "sw241_post_tag_nome_unico",
    }
    _KINDS = {
        "sw241_stage_esteira_ok": "write_allowed",
        "sw241_headline_delete_nulls_only_fk": "state_assertion",
        "sw241_status_pagina": "state_assertion",
    }

    def _probes(self):
        return {p.id: p for p in DEFAULT_REGISTRY if p.id.startswith("sw241_")}

    def test_all_thirteen_registered_with_the_contract_kind(self):
        probes = self._probes()
        assert self._IDS <= set(probes) and set(probes) == self._IDS | self._EXTRA
        for pid, p in probes.items():
            assert p.kind == self._KINDS.get(pid, "write_refusal"), pid
            assert p.product == "social-wiring" and p.migrations == ("241_cs_esteira.sql",), pid

    def test_each_names_a_constraint_the_migration_declares(self):
        sql = (REPO_ROOT / "products" / "social-wiring" / "backend" / "migrations" / "241_cs_esteira.sql").read_text(encoding="utf-8")
        for p in self._probes().values():
            if p.id == "sw241_status_pagina":
                continue
            assert p.guard_name in sql, p.id

    def test_refusal_probes_can_only_pass_on_the_named_guard(self):
        for p in self._probes().values():
            if p.kind == "write_refusal":
                assert f"LIKE '%{p.guard_name}%'" in p.sql and "NOC_PROBE:ambiguous" in p.sql, p.id

    def test_a_refused_scripted_outcome_passes(self):
        probe = self._probes()["sw241_post_formato"]
        ex = _CannedExecutor(ok=False, error='NOC_PROBE:refused: violates check constraint "cs_posts_formato_check"')
        assert run_probe(probe, ex)["status"] == "pass"


class TestPendingMigration:
    """A probe written ahead of its migration is `pending_migration` (named,
    non-blocking), never a failure (2026-10-10: the SW 239 probes made every SW
    release from the dev tip read `unverified`)."""

    _PROBE = GuardProbe(
        id="fixture.pending", product="fixture-product", schema="fixture_schema",
        guard_name="fixture_pending_guard", kind="write_refusal",
        migrations=("900_fixture.sql",), rationale="fixture", sql=_ANY_PROBE.sql,
    )

    def _run(self, *, applied, declared=True, error="NOC_PROBE:no_fixture: table missing"):
        ex = _CannedExecutor(ok=False, error=error)
        return verify_db_guards(
            executor=ex, registry=(self._PROBE,),
            ledger_lookup=lambda product: applied,
            migration_declared=lambda product, name: declared,
        ), ex

    def test_unapplied_migration_is_pending_not_failure_and_the_probe_never_runs(self):
        result, ex = self._run(applied={"001_init.sql"})
        assert result["status"] == "clean" and result["failures"] == []
        (p,) = result["pending"]
        assert p["status"] == "pending_migration" and p["pending_migrations"] == ["900_fixture.sql"]
        assert ex.executed == []

    def test_once_applied_a_missing_fixture_is_a_failure_again(self):
        result, _ = self._run(applied={"900_fixture.sql"})
        assert result["status"] == "unverified" and result["pending"] == []

    def test_unknowable_ledger_runs_the_probe(self):
        result, _ = self._run(applied=None)
        assert result["status"] == "unverified"

    def test_an_undeclared_migration_name_never_parks_a_probe(self):
        result, _ = self._run(applied=set(), declared=False)
        assert result["status"] == "unverified" and result["pending"] == []


class TestCheckDbGuardRegistryStatic:
    """`check_db_guard_registry_static` - the commit-time copy of the registry invariants (2026-11-05)."""

    def test_live_registry_is_clean(self):
        from tools.noctus.dev.compliance import check_db_guard_registry_static
        assert [i for i in check_db_guard_registry_static() if i["severity"] == "high"] == []

    def test_flags_duplicate_id_missing_migration_and_bad_shape(self, tmp_path, monkeypatch):
        from tools.noctus.dev import compliance
        from tools.noctus.dev import verify_db_guards as vdg
        good = vdg.DEFAULT_REGISTRY[0]
        dup = vdg.GuardProbe(id=good.id, product="x", schema="x", guard_name=good.guard_name, kind=good.kind,
                             sql="SELECT 1;", rationale="r",
                             migrations=("products/x/backend/migrations/999_nope.sql",))
        monkeypatch.setattr(vdg, "DEFAULT_REGISTRY", (good, dup))  # self-patch-ok: the registry is DATA under test; the keeper logic runs unpatched
        symbols = {i["symbol"] for i in compliance.check_db_guard_registry_static(tmp_path)}
        assert {"db-guard-registry-duplicate-id", "db-guard-registry-missing-migration",
                "db-guard-registry-no-sentinel", "db-guard-registry-shape"} <= symbols


# ---------------------------------------------------------------------------
# A probe that INSERTs owns its org (2026-11-15)
# ---------------------------------------------------------------------------
# SW 339 allows ONE marca per org: five probes that borrowed `FROM public.organizations LIMIT 1` and then
# inserted a marca failed setup the moment the borrowed org already had its brand, and predeploy read
# "db_guards unclassifiable". The same coupling hides in ANY probe that borrows a live org and inserts into
# a table some migration limits to one row per org. This derives the org-unique tables from the migrations
# themselves (nothing hand-listed) and refuses a borrow followed by an INSERT into one of them.

import re as _re
from pathlib import Path as _Path

_BORROW_RE = _re.compile(r"FROM\s+public\.organizations(?:\s+\w+)?\s+(?:ORDER\s+BY\s+created_at\s+)?LIMIT\s+1", _re.I)
_OWN_ORG_RE = _re.compile(r"INSERT\s+INTO\s+public\.organizations\b", _re.I)
_INSERT_STMT_RE = _re.compile(r"INSERT\s+INTO\s+([\w\".]+)([^;]*);", _re.I | _re.S)
_UNIQUE_INDEX_RE = _re.compile(
    r"CREATE\s+UNIQUE\s+INDEX\s+(?:IF\s+NOT\s+EXISTS\s+)?\w+\s+ON\s+([\w\".]+)\s*(?:USING\s+\w+\s*)?\(([^)]*)\)", _re.I
)
_CREATE_TABLE_RE = _re.compile(r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?([\w\".]+)\s*\((.*?)\n\)\s*;", _re.I | _re.S)

#: probe id -> why a borrowed-org INSERT into an org-unique table is still correct. Shrinks only: the test
#: below fails when an entry stops being flagged, so a fixed probe has to leave this list.
_BORROWED_ORG_TOLERATED: dict[str, str] = {
    "org_brand_identities.tokens.schema_check": (
        "the CHECK on `tokens` is evaluated before the unique index is touched, so the row never reaches "
        "ux_org_brand_identities_active_org; `_insert_check_probe` builds its row with INSERT ... SELECT FROM the fixture"
    ),
}


def _org_unique_tables(products_dir: _Path) -> set[str]:
    """`schema.table` for every table a migration limits to one row per org: a UNIQUE INDEX / UNIQUE / PRIMARY KEY on
    `(org_id)` alone (a partial index counts - its predicate still collides on a live org)."""
    found: set[str] = set()
    # product-scope: all — a one-row-per-org rule is a property of the schema, awake product or not
    for path in products_dir.glob("*/backend/migrations/*.sql"):
        sql = _re.sub(r"--[^\n]*", "", path.read_text(encoding="utf-8"))
        for m in _UNIQUE_INDEX_RE.finditer(sql):
            if [c.strip().strip('"') for c in m.group(2).split(",")] == ["org_id"]:
                found.add(m.group(1).replace('"', ""))
        for m in _CREATE_TABLE_RE.finditer(sql):
            body = m.group(2)
            if (
                _re.search(r"^\s*org_id\s+\w+[^,\n]*\b(UNIQUE|PRIMARY\s+KEY)\b", body, _re.I | _re.M)
                or _re.search(r"(UNIQUE|PRIMARY\s+KEY)\s*\(\s*org_id\s*\)", body, _re.I)
            ):
                found.add(m.group(1).replace('"', ""))
    return found


def _borrowed_org_inserts(sql: str, org_unique: set[str]) -> list[str]:
    """Org-unique tables `sql` INSERTs into after borrowing a live org (empty when it makes its own org).
    An INSERT carrying `ON CONFLICT` already tolerates an existing row, so it does not count."""
    if not _BORROW_RE.search(sql) or _OWN_ORG_RE.search(sql):
        return []
    hits = []
    for m in _INSERT_STMT_RE.finditer(sql):
        table = m.group(1).replace('"', "")
        if table in org_unique and not _re.search(r"ON\s+CONFLICT", m.group(2), _re.I):
            hits.append(table)
    return sorted(set(hits))


class TestProbesOwnTheirOrg:
    _PRODUCTS = _Path(__file__).resolve().parents[3] / "products"

    def test_no_probe_borrows_an_org_then_inserts_into_an_org_unique_table(self):
        org_unique = _org_unique_tables(self._PRODUCTS)
        assert "social_wiring.marcas" in org_unique  # the premise (SW 339) is really derived
        offenders = {
            p.id: hits
            for p in DEFAULT_REGISTRY
            if p.id not in _BORROWED_ORG_TOLERATED and (hits := _borrowed_org_inserts(p.sql, org_unique))
        }
        assert not offenders, (
            f"probes that borrow a live org and INSERT into a one-row-per-org table: {offenders}. "
            "Create the org (`_PROBE_ORG_SETUP`, rolled back with the probe) instead of borrowing one."
        )

    def test_every_tolerated_probe_still_needs_its_exemption(self):
        org_unique = _org_unique_tables(self._PRODUCTS)
        by_id = {p.id: p for p in DEFAULT_REGISTRY}
        for pid, reason in _BORROWED_ORG_TOLERATED.items():
            assert pid in by_id, f"{pid} left the registry: drop its exemption"
            assert reason.strip()
            assert _borrowed_org_inserts(by_id[pid].sql, org_unique), f"{pid} no longer borrows: drop its exemption"

    # red / green fixtures for the detector itself
    def test_detector_red_borrow_then_insert(self):
        sql = "SELECT id INTO v_org FROM public.organizations LIMIT 1;\nINSERT INTO sw.marcas (org_id) VALUES (v_org);"
        assert _borrowed_org_inserts(sql, {"sw.marcas"}) == ["sw.marcas"]

    def test_detector_red_ordered_borrow_and_insert_select(self):
        sql = "INSERT INTO sw.marcas (org_id) SELECT id FROM public.organizations ORDER BY created_at LIMIT 1;"
        assert _borrowed_org_inserts(sql, {"sw.marcas"}) == ["sw.marcas"]

    def test_detector_green_own_org(self):
        sql = (
            "INSERT INTO public.organizations (nome, slug) VALUES ('p', 'p') RETURNING id INTO v_org;\n"
            "SELECT id INTO v_x FROM public.organizations LIMIT 1;\nINSERT INTO sw.marcas (org_id) VALUES (v_org);"
        )
        assert _borrowed_org_inserts(sql, {"sw.marcas"}) == []

    def test_detector_green_on_conflict_and_non_unique_table(self):
        borrow = "SELECT id INTO v_org FROM public.organizations LIMIT 1;\n"
        assert _borrowed_org_inserts(borrow + "INSERT INTO sw.w (org_id) VALUES (v_org) ON CONFLICT (org_id) DO NOTHING;", {"sw.w"}) == []
        assert _borrowed_org_inserts(borrow + "INSERT INTO sw.log (org_id) VALUES (v_org);", {"sw.w"}) == []


class TestSetupFailedTelemetry:
    """A probe whose SETUP fails (raw Postgres error, no sentinel) is `setup_failed` with the
    SQLSTATE + constraint, never folded into the guard's verdict (2026-11-16: sw241 red on
    uq_marcas_one_per_org read as a generic unclassifiable failure)."""

    _DUP = (
        'ERROR: 23505: duplicate key value violates unique constraint "uq_marcas_one_per_org" '
        "DETAIL: Key (org_id)=(1b1c7682) already exists."
    )

    def test_unique_violation_in_setup_is_setup_failed_with_sqlstate_and_constraint(self):
        result = run_probe(_ANY_PROBE, _CannedExecutor(ok=False, error=self._DUP))
        assert result["status"] == "failure"
        assert result["outcome"] == "setup_failed"
        assert result["sqlstate"] == "23505"
        assert result["constraint"] == "uq_marcas_one_per_org"
        assert "NOT exercised" in result["detail"] and "uq_marcas_one_per_org" in result["detail"]

    def test_explicit_sqlstate_in_the_error_body_is_read(self):
        err = '{"message":"insert or update on table violates foreign key constraint \\"x_fk\\"","code":"23503"}'
        out = _classify_setup_failure(err)
        assert out and out["sqlstate"] == "23503" and out["outcome"] == "setup_failed"

    def test_setup_failed_is_never_a_finding_or_a_pass(self):
        result = run_probe(_ANY_PROBE, _CannedExecutor(ok=False, error=self._DUP))
        assert result["status"] not in ("pass", "finding")

    def test_a_sentinel_wins_over_the_setup_classifier(self):
        err = "NOC_PROBE:refused: duplicate key value violates unique constraint \"cs_posts_roteiro_uq\""
        assert run_probe(_ANY_PROBE, _CannedExecutor(ok=False, error=err))["outcome"] == "refused"

    def test_non_postgres_text_stays_the_generic_unclassifiable(self):
        result = run_probe(_ANY_PROBE, _CannedExecutor(ok=False, error="connection reset by peer"))
        assert result["outcome"] is None and result["status"] == "failure"

    def test_surfaces_in_the_verify_failures_list(self):
        out = verify_db_guards(registry=(_ANY_PROBE,), executor=_CannedExecutor(ok=False, error=self._DUP))
        assert out["status"] == "unverified"
        assert out["failures"][0]["outcome"] == "setup_failed"


class TestProbeOrgFixture:
    """Backstop: no probe borrows a prod org or builds its own org/marca by hand."""

    _SRC = REPO_ROOT / "mcp" / "noctusai" / "tools" / "noctus" / "dev" / "verify_db_guards.py"
    _MARCA_INSERT = re.compile(r"INSERT INTO \{?_?[A-Za-z_.]*\}?\.?marcas\b|INSERT INTO social_wiring\.marcas\b")
    _ORG_INSERT = re.compile(r"INSERT INTO public\.organizations \(nome, slug\)\s+VALUES \('NOC probe org \(guard\)'")

    def _strings_by_function(self):
        """AST walk: (enclosing function name, string text) for every string literal."""
        tree = ast.parse(self._SRC.read_text(encoding="utf-8"))
        out = []

        def visit(node, fn):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                fn = node.name
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                out.append((fn, node.value))
            for child in ast.iter_child_nodes(node):
                visit(child, fn)

        visit(tree, "<module>")
        return out

    def test_only_the_helper_inserts_the_probe_org_or_a_marca(self):
        offenders = [
            (fn, text[:70])
            for fn, text in self._strings_by_function()
            if (self._ORG_INSERT.search(text) or "INSERT INTO {_SW_SCHEMA}.marcas" in text) and fn != "_probe_own_org_sql"
        ]
        assert not offenders, f"probe org/marca setup must go through _probe_own_org_sql: {offenders}"

    def test_no_registered_probe_borrows_an_org_row_to_insert_under(self):
        # `SELECT id INTO v FROM public.organizations ... LIMIT 1` with no property predicate = a borrowed prod org.
        borrow = re.compile(r"INTO\s+\w+\s+FROM\s+public\.organizations\s+(?:ORDER BY \w+\s+)?LIMIT 1")
        bad = [p.id for p in DEFAULT_REGISTRY if borrow.search(p.sql)]
        assert not bad, f"probes borrowing an existing organization: {bad}"

    def test_a_marca_insert_always_targets_a_probe_owned_org_once(self):
        marca = re.compile(r"INSERT INTO \w+\.marcas \(org_id, slug, name\)\s+VALUES \((\w+),")
        own = re.compile(r"noc-probe:own-org (\w+):")
        for p in DEFAULT_REGISTRY:
            orgs = marca.findall(p.sql)
            assert len(orgs) == len(set(orgs)), f"{p.id}: two marcas in one org (uq_marcas_one_per_org)"
            assert set(orgs) <= set(own.findall(p.sql)), f"{p.id}: marca inserted under a non-probe-owned org"

    def test_the_sw241_fixture_uses_two_orgs_for_two_marcas(self):
        p = next(x for x in DEFAULT_REGISTRY if x.id == "sw241_roteiro_unico_por_post")
        assert "noc-probe:own-org v_org:" in p.sql and "noc-probe:own-org v_org_b:" in p.sql
