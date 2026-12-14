"""Shared fixtures for the mcp/noctusai suite.

The `domain_product` fixture is the registry-derived replacement for the
hardcoded `mailing` slug that several tests used as their "a real domain
product" anchor. `mailing` was absorbed into `social-wiring/email_marketing`
and deleted in the social-wiring-absorption Wave-4 teardown; the mcp test
matrix is a derived surface the teardown grep missed. Resolving from the live
registry instead of freezing a slug literal is the hardcoded-product-slug-set
rule applied (feedback_hardcoded_product_slug_set_keeper) and closes the
dangling-deleted-product gap (feedback_dangling_deleted_product_path) for this
surface permanently — no future product deletion can re-redden these tests.
"""
import os
import sys
from pathlib import Path

import pytest

# The ledger store (`tools.noctus.dev._ledger_store`) defaults to the REAL
# store — git plumbing that pushes to origin/ledgers. The suite must never push
# anywhere, so it is pinned to the file-backed Fake for every test (assigned,
# not setdefault: a shell that exported `git` must not leak into the suite).
# Tests of the Real store build a `GitLedgerStore` on a temp bare repo directly.
os.environ["NOCTUS_LEDGER_STORE"] = "fake"
os.environ.setdefault("NOCTUS_REFUSAL_AUTOFILE", "0")  # the recurrence auto-file writes findings; tests opt in explicitly

# MCP root (parent of tests/)
_MCP_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_MCP_ROOT))

# The repo-root `dev_team` engine (imported lazily by `noctus.team.*` tools).
# Suite-wide, not per-file: `test_rollups.py` exercised the same imports but
# only passed when `test_team_tools.py` — which used to add this path itself —
# had run first in the same process. CI sharding (2026-09-21) broke that
# accidental order.
_DEV_TEAM_SRC = _MCP_ROOT.parents[1] / "dev_team" / "src"
if str(_DEV_TEAM_SRC) not in sys.path:
    sys.path.insert(0, str(_DEV_TEAM_SRC))

# When running from a git worktree the venv-installed noctusai_lib uses an
# editable-install MetaPathFinder that hardcodes the PRIMARY checkout path.
# That finder takes priority over sys.path, so a simple sys.path.insert can't
# override it. In a worktree we need to surgically redirect noctusai_lib to
# point at the local (edited) copy instead.
#
# Strategy: find the editable finder, patch its MAPPING to point at the
# worktree's seed lib, then evict any already-cached noctusai_lib modules so
# the next import picks up the worktree version. Only applied when a
# worktree seed lib exists AND it differs from the finder's current path.
_WORKTREE_ROOT = _MCP_ROOT.parent.parent  # .claude/worktrees/<name>
_WORKTREE_SEED_LIB = _WORKTREE_ROOT / "seed" / "lib" / "backend"

if _WORKTREE_SEED_LIB.exists():
    # The editable-install MetaPathFinder resolves noctusai_lib to the PRIMARY
    # checkout, not this worktree. For git-worktree isolation the two trees have
    # DIFFERENT files on disk (the worktree has our edits; primary does not).
    #
    # Strategy: evict ALL cached noctusai_lib.* modules from sys.modules, then
    # prepend the worktree seed lib to sys.path. The next import of any
    # noctusai_lib.* module picks up the worktree copy. The editable-install
    # MetaPathFinder only wins when sys.path doesn't have a plain-directory
    # entry that already satisfies the import — prepending takes priority.
    #
    # This replaces the surgical per-module redirect that used importlib.util
    # directly (which failed on relative imports inside build.py because
    # spec_from_file_location doesn't set the package context for relative
    # imports to resolve).
    _to_evict = [k for k in sys.modules if k.startswith("noctusai_lib")]
    for _k in _to_evict:
        del sys.modules[_k]
    if str(_WORKTREE_SEED_LIB) not in sys.path:
        sys.path.insert(0, str(_WORKTREE_SEED_LIB))

    # Same redirect for the seed FRAMEWORK (noctusai_seed): without it a worktree's
    # tests read the PRIMARY checkout's organ registry, so an organ registered only in
    # the worktree raises KeyError in test_organ_guard_probes (2026-11-07, event_store).
    _WORKTREE_SEED_FW = _WORKTREE_ROOT / "seed" / "framework" / "backend"
    if _WORKTREE_SEED_FW.exists():
        for _k in [k for k in sys.modules if k.startswith("noctusai_seed")]:
            del sys.modules[_k]
        if str(_WORKTREE_SEED_FW) not in sys.path:
            sys.path.insert(0, str(_WORKTREE_SEED_FW))

    # Legacy per-module redirect kept for extract_mined (the original worktree
    # change) as a belt-and-suspenders check — it's now a no-op since the
    # evict+prepend above handles it, but keep to avoid regressions.
    import importlib.util as _ilu
    _wt_extract_mined_path = (
        _WORKTREE_SEED_LIB / "noctusai_lib" / "graph" / "extract_mined.py"
    )
    if _wt_extract_mined_path.exists():
        _spec = _ilu.spec_from_file_location(
            "noctusai_lib.graph.extract_mined",
            str(_wt_extract_mined_path),
        )
        if _spec and _spec.loader:
            _mod = _ilu.module_from_spec(_spec)
            _spec.loader.exec_module(_mod)
            sys.modules["noctusai_lib.graph.extract_mined"] = _mod

    # W3: noctusai_lib.components is a new package (not in the primary checkout).
    # Force-load both the package __init__ and validation_signal from the worktree.
    _wt_components_dir = _WORKTREE_SEED_LIB / "noctusai_lib" / "components"
    if _wt_components_dir.exists() and "noctusai_lib.components" not in sys.modules:
        # Register the package first (its __init__.py depends on validation_signal).
        _vs_path = _wt_components_dir / "validation_signal.py"
        _init_path = _wt_components_dir / "__init__.py"

        if _vs_path.exists():
            # Load validation_signal first so the __init__ import works.
            _vs_spec = _ilu.spec_from_file_location(
                "noctusai_lib.components.validation_signal",
                str(_vs_path),
            )
            if _vs_spec and _vs_spec.loader:
                _vs_mod = _ilu.module_from_spec(_vs_spec)
                sys.modules["noctusai_lib.components.validation_signal"] = _vs_mod
                _vs_spec.loader.exec_module(_vs_mod)

        if _init_path.exists():
            _pkg_spec = _ilu.spec_from_file_location(
                "noctusai_lib.components",
                str(_init_path),
                submodule_search_locations=[str(_wt_components_dir)],
            )
            if _pkg_spec and _pkg_spec.loader:
                _pkg_mod = _ilu.module_from_spec(_pkg_spec)
                sys.modules["noctusai_lib.components"] = _pkg_mod
                _pkg_spec.loader.exec_module(_pkg_mod)

from tools.noctus.dev.products import list_products


def resolve_domain_product() -> str:
    """The alphabetically-first ACTIVE non-seed product that has a backend and
    ≥1 domain router, resolved from the live product registry.

    Active-only, because the analyzers it is compared against audit active
    products only (`analyzers._list_products` → `filter_active`). An asleep
    product resolved here can never appear in their output (2026-11-05: the
    catalog slept academia-de-reciclagem and the matrix test went red)."""
    from tools.noctus.dev.product_scope import filter_active

    products = list_products()
    active = set(filter_active([d["name"] for d in products]))
    for p in sorted((d for d in products if d["name"] in active), key=lambda d: d["name"]):
        if p["name"] != "seed" and p.get("has_backend") and p.get("routers"):
            return p["name"]
    raise AssertionError("no domain product with backend routers in registry")


@pytest.fixture(scope="session")
def domain_product() -> str:
    return resolve_domain_product()


@pytest.fixture
def ledger_repo(tmp_path, monkeypatch):
    """A REAL ledger store on a temp bare repo — never the network.

    Builds ``origin.git`` (bare, `dev` = HEAD) + a clone whose
    ``project-history/`` holds the legacy dev copies, bootstraps
    ``origin/ledgers`` from them, then switches THIS test to the Real store
    (``NOCTUS_LEDGER_STORE=git``) with ``settings.LEDGER_ROOT`` pointed at the
    clone. Yields ``(bare, clone, show)`` where ``show(name)`` returns the
    ledger's content on the bare remote's ``ledgers`` branch ("" if absent).
    """
    import subprocess as _sp

    import settings as _settings
    from tools.noctus.dev import _ledger_store as _ls

    def g(cwd, *a):
        r = _sp.run(["git", *a], cwd=str(cwd), capture_output=True, text=True)
        assert r.returncode == 0, f"git {a}: {r.stderr}"
        return r.stdout

    bare = tmp_path / "origin.git"
    _sp.run(["git", "init", "-q", "--bare", str(bare)], check=True)
    clone = tmp_path / "primary"
    _sp.run(["git", "clone", "-q", str(bare), str(clone)], check=True, capture_output=True)
    g(clone, "config", "user.email", "t@example.com")
    g(clone, "config", "user.name", "t")
    (clone / "project-history").mkdir()
    (clone / "project-history" / "README.md").write_text("ledgers\n")
    g(clone, "add", "project-history")
    g(clone, "commit", "-qm", "init")
    g(clone, "push", "-q", "origin", "HEAD:refs/heads/dev")
    g(bare, "symbolic-ref", "HEAD", "refs/heads/dev")
    g(clone, "fetch", "-q", "origin")
    boot = _ls.GitLedgerStore(repo_root=clone, backoff_s=0).bootstrap(
        {"README.md": "test ledgers\n"}, message="seed")
    assert boot["ok"], boot
    monkeypatch.setenv(_ls.ENV_MODE, _ls.MODE_GIT)
    monkeypatch.setattr(_settings, "LEDGER_ROOT", clone)

    def show(name: str) -> str:
        r = _sp.run(["git", "show", f"refs/heads/ledgers:{name}"], cwd=str(bare),
                    capture_output=True, text=True)
        return r.stdout if r.returncode == 0 else ""

    yield bare, clone, show


_LIVE_DB_ENV_KEYS = ("SUPABASE_URL", "SUPABASE_SERVICE_ROLE_KEY")


@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_runtest_setup(item):
    """Snapshot the live-DB variables before ANY fixture of this test runs."""
    item._live_db_env_before = {k: os.environ.get(k) for k in _LIVE_DB_ENV_KEYS}
    return (yield)


@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_runtest_teardown(item, nextitem):
    """Fail LOUDLY, at the test that caused it, when a test leaves a live-DB
    variable behind in the process environment.

    2026-11-05: `_llm_bootstrap._source_env_for_key` copied the whole platform
    `.env` (prod SUPABASE_URL) into os.environ and never restored it; ~5000
    tests later a child pytest (test_scaffold_overlay) inherited it and the
    hermetic live-DB guard refused it -- a failure nowhere near its cause.

    A hook wrapper, not an autouse fixture: the check must run after EVERY
    fixture finalizer (monkeypatch's restore included). As a fixture its
    teardown order relative to monkeypatch depended on fixture instantiation
    order, and it flagged `monkeypatch.setenv` itself as a leak.
    """
    result = yield
    before = getattr(item, "_live_db_env_before", None)
    if before is None:
        return result
    leaked = [k for k in _LIVE_DB_ENV_KEYS if os.environ.get(k) != before[k]]
    for k in leaked:  # restore so one leaker is one failure, not a cascade
        if before[k] is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = before[k]
    assert not leaked, (
        f"{item.nodeid} leaked {leaked} into os.environ. Use monkeypatch.setenv/"
        "delenv, or stop the code under test from sourcing the platform .env "
        "(see env_bootstrap.load_repo_env + NO_ENV_FILE_VAR)."
    )
    return result


@pytest.fixture(autouse=True)
def _isolate_guard_event_log(tmp_path, monkeypatch):
    """Guard runs in tests (and the hook subprocesses they spawn, which inherit
    the env) append to a per-test file, never the real
    `.claude/cache/guard-events.ndjson` (2026-11-05)."""
    monkeypatch.setenv("NOCTUS_GUARD_EVENT_LOG", str(tmp_path / "guard-events.ndjson"))
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)  # the steward refuses writes in a cloud session


@pytest.fixture(autouse=True)
def _isolate_steward_root(tmp_path, monkeypatch):
    """The release steward's files (`~/.noctus`: lease, ship-requests, release-notices) live per MACHINE. Since 2026-12-09 a
    confirmed `deploy_image` writes outcomes + notices there, so a test that deploys with no store injected would write the
    owner's REAL steward state. Point the default root at a per-test dir (tests that pin a root still pass one)."""
    monkeypatch.setenv("NOCTUS_STEWARD_DIR", str(tmp_path / "_steward-root"))


@pytest.fixture(autouse=True)
def _isolate_ledger_dev_copies(tmp_path, monkeypatch):
    """Point every moved ledger's `LEDGER_PATH` at an empty per-test path.

    Since 2026-09-24 every ledger read is the dual-read (the dev copy ∪ the
    ledger store) and the suite's Fake store is backed by each module's
    `LEDGER_PATH` — the REAL primary checkout's file unless a test points it
    elsewhere. Without this, any test that reaches a reader (the staleness
    guards, cleanup, the cache keepers, release) would silently merge
    production rows into its fixture, and a writer test that forgot to patch
    would append to the real file. Tests that need a local ledger still
    override these themselves."""
    import importlib

    iso = tmp_path / "_isolated-ledgers"
    targets = {
        "tools.noctus.dev.branch_pointer": ("LEDGER_PATH", "branch-tree.ndjson"),
        "tools.noctus.dev.auto_improvement": ("LEDGER_PATH", "auto-improvement.ndjson"),
        "tools.noctus.dev.ship_consent": ("LEDGER_PATH", "ship-consent.ndjson"),
        "tools.noctus.dev.absorption_tracking": ("LEDGER_PATH", "absorptions.ndjson"),
        "tools.noctus.dev.dispatch_budget": ("LEDGER_PATH", "dispatch-budget.ndjson"),
        "tools.noctus.dev.vector_costs": ("LEDGER_PATH", "vector-costs.ndjson"),
        "tools.noctus.dev._deploy_ledger": ("LEDGER_PATH", "deploys.ndjson"),
    }
    for mod_name, (attr, fname) in targets.items():
        mod = importlib.import_module(mod_name)
        monkeypatch.setattr(mod, attr, iso / fname)
    # The cost WRITE-AHEAD SPOOL is the path rows are appended to first; un-isolated, every test that reaches a
    # logged embed wrote to the owner's real spool (the 94 `provider: nostream` rows, 2026-08).
    monkeypatch.setattr(importlib.import_module("tools.noctus.dev.vector_costs"), "SPOOL_PATH",
                        iso / ".vector-costs-spool.ndjson")
    vcal = importlib.import_module("tools.noctus.dev.vector_calibration")
    monkeypatch.setattr(vcal, "SIGNALS_PATH", iso / "vector-signals.ndjson")
    monkeypatch.setattr(vcal, "DECISIONS_PATH", iso / "vector-calibration.ndjson")


@pytest.fixture(autouse=True)
def _isolate_toolkit_freshness_state(monkeypatch):
    """`toolkit_freshness` keeps its baseline + TTL-cached verdict in module globals, and
    `_compute_verdict` LAZILY captures a baseline the first time any freshness-guarded tool
    (migrate_product / release / deploy_image / task_branch ...) runs with none. Without a
    per-test reset the first such test freezes a process-wide baseline mid-suite and a cached
    verdict outlives it, so a later test sees `toolkit_stale` (or a refusal) depending on which
    neighbour ran first -- an order-dependent red that vanishes in isolation. `monkeypatch`
    restores all four on teardown (2026-11-14, test-isolation-flakes)."""
    import tools.noctus.dev.toolkit_freshness as _tf

    for attr, val in (("_baseline", None), ("_loaded_at", None), ("_cached_verdict", None), ("_cached_at", 0.0)):
        monkeypatch.setattr(_tf, attr, val)


@pytest.fixture(autouse=True)
def _guard_release_default_runner_never_pushes(monkeypatch):
    """Sitewide safety net (F1, compliance review of release-no-freeze,
    2026-09-24): `release()` falls back to `release._default_run_local` —
    the REAL git runner against the REAL repo — whenever a test calls it
    (directly, or via `noctus.dev.release`) without injecting its own
    `run=`. A test that forgets to inject `run=` on a `stage='promote'`/
    `'bless'` `confirm=True` call could push to the real `main`/`prod` for
    real (the exact bug this guard was added to close:
    `test_refuse_posture_fresh_write_is_never_refused` did precisely this).

    WRAPS rather than replaces `_default_run_local` — every OTHER git
    subcommand still runs for real, because
    `test_default_runner_roundtrips_non_utf8_bytes` (test_release_riders.py)
    legitimately calls `_default_run_local` directly for read-only
    `log -p`/`patch-id` against a disposable tmp repo. Only `git push`
    reaching this function, from ANY test in this suite, is ALWAYS a bug —
    fix the test (inject `run=`), never widen this guard."""
    import tools.noctus.dev.release as _release_mod

    real = _release_mod._default_run_local

    def _guarded(cmd, env_extra=None, stdin=None):
        if "push" in cmd:
            raise AssertionError(
                "release._default_run_local reached a real `git push` "
                f"({cmd!r}) — a test forgot to inject run=. This would push "
                "to the REAL origin (possibly main/prod after the next "
                "bless). Fix the test; never widen this guard."
            )
        return real(cmd, env_extra=env_extra, stdin=stdin)

    monkeypatch.setattr(_release_mod, "_default_run_local", _guarded)


@pytest.fixture(scope="module", autouse=True)
def _release_studio_app_package():
    """`agent_package_build._load_studio` (reached via build/publish/pull tests) leaves the agents
    product's top-level `app` package in sys.modules. Evict it at module teardown so a later module
    importing another product's `app` (e.g. core's `app.routers.credentials`) is not shadowed — the
    full single-process run failed those tests while every isolated/sharded run passed."""
    yield
    apb = sys.modules.get("tools.noctus.dev.agent_package_build")
    if apb is not None:
        apb.reset_studio()


@pytest.fixture
def pglite():
    """Gate for PGlite-backed tests: skip locally, FAIL in CI (a self-skipping gate is zero coverage)."""
    import shutil

    node_dir = _MCP_ROOT / "node"
    if shutil.which("node") is None or not (node_dir / "node_modules" / "@electric-sql" / "pglite").is_dir():
        from noctusai_lib.testing.pglite import REQUIRE_REAL_PG_ENV, real_pg_required

        if os.environ.get("CI") or real_pg_required():
            pytest.fail(f"PGlite not installed ({'CI' if os.environ.get('CI') else REQUIRE_REAL_PG_ENV + '=1'}) - the mcp job's "
                        f"`npm ci` in mcp/noctusai/node must provide it (node on PATH + {node_dir}/node_modules/@electric-sql/pglite)")
        pytest.skip("node + PGlite not installed (run `npm ci` in mcp/noctusai/node)")


@pytest.fixture(autouse=True)
def _isolate_claude_transcripts(tmp_path, monkeypatch):
    """`slice_tokens` never reads this machine's real transcripts in a test."""
    monkeypatch.setenv("NOCTUS_CLAUDE_PROJECTS_DIR", str(tmp_path / "claude-projects"))
