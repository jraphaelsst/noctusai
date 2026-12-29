"""
NoctusAI CLI — human-friendly interface to the same MCP tools.

Usage:
  python mcp/noctusai/cli.py --validate                       # Check compliance
  python mcp/noctusai/cli.py --review                          # Agent-primary review — returns prompt for in-session agent
  python mcp/noctusai/cli.py --review --headless               # Headless: OpenAI gpt-4o-mini files proposals, NEVER edits code
  python mcp/noctusai/cli.py --review --evaluate --product X   # Eval mode: OpenAI writes to proposals/evaluations/, agent adds its version + comparison.md
  python mcp/noctusai/cli.py --analyze                         # Run all analyzers
  python mcp/noctusai/cli.py --discover               # AI-powered discovery
  python mcp/noctusai/cli.py --metrics                # Code metrics
  python mcp/noctusai/cli.py --sync-prompts           # Sync all MASTER-PROMPTs
  python mcp/noctusai/cli.py --test                   # Run all tests
  python mcp/noctusai/cli.py --build                  # Build all frontends
  python mcp/noctusai/cli.py --proposals              # List proposals
  python mcp/noctusai/cli.py --catalog                # Regenerate shared-library catalog
  python mcp/noctusai/cli.py --improvements <project.md> # Regenerate improvements.md next to project file
"""
import argparse
import json
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))


def _reexec_under_venv() -> None:
    """Self-heal the interpreter: re-exec under the project venv when needed.

    The CLI's tools import `pydantic` / `noctusai_lib` / `noctusai_seed`, which live ONLY in the
    project venv (``mcp/noctusai/.venv`` — the same interpreter the MCP server
    runs under, per ``.mcp.json``). When the documented ``python
    mcp/noctusai/cli.py …`` resolves to a bare host interpreter without those
    deps, the CLI used to crash with ``ModuleNotFoundError: No module named
    'pydantic'``. This guard transparently re-execs under the venv so the
    documented command works regardless of which ``python`` is first on PATH.

    No-op when the deps are already importable (we're under the venv, or a host
    env that happens to have them). A sentinel env var prevents an exec loop if
    even the venv is missing deps (fresh clone before ``pip install``), letting
    the original import error surface honestly rather than spinning.
    """
    import os

    deps_ok = True
    try:
        # Probe BOTH deps the docstring names: a host python can carry pydantic
        # but never `noctusai_lib` (homebrew python3 does — the noc-harness mod
        # hit it 2026-10-06), and a pydantic-only probe then skips the re-exec.
        import pydantic  # noqa: F401
        import noctusai_lib  # noqa: F401
        # ... and the seed framework: a host env with the lib but not the framework (or the
        # framework missing from the venv) made verdicts depend on the launching python.
        import noctusai_seed  # noqa: F401
    except ImportError:
        deps_ok = False
    action, target = _venv_reexec_decision(
        deps_ok, os.environ.get("_NOCTUS_CLI_REEXEC") == "1", _venv_candidates())
    if action == "reexec":
        os.environ["_NOCTUS_CLI_REEXEC"] = "1"
        os.execv(target, [target, str(Path(__file__).resolve()), *sys.argv[1:]])
    if action == "error":
        print(target, file=sys.stderr)
        sys.exit(2)


def _venv_candidates() -> "list[Path]":
    """This checkout's venv, then the PRIMARY checkout's (a worktree has no `.venv` of its own —
    it is gitignored — so the documented `python mcp/noctusai/cli.py ...` died with
    ModuleNotFoundError there; the pre-commit hook resolves it the same way)."""
    import subprocess

    here = Path(__file__).resolve().parent
    out = [here / ".venv" / "bin" / "python"]
    try:
        common = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
                                cwd=str(here), capture_output=True, text=True, timeout=10).stdout.strip()
        if common:
            out.append(Path(common).parent / "mcp" / "noctusai" / ".venv" / "bin" / "python")
    except (OSError, subprocess.SubprocessError):
        pass
    return out


def _venv_reexec_decision(deps_ok: bool, already_reexeced: bool, candidates: "list[Path]") -> "tuple[str, str]":
    """Pure decision: ("run", "") | ("reexec", venv_python) | ("error", one-line message).
    Deps importable -> run. Loop guard set -> run (let the real import error surface, never spin).
    Deps missing + a venv python exists -> reexec. Else a clear exit-2 message, never a traceback."""
    if deps_ok or already_reexeced:
        return "run", ""
    for c in candidates:
        if Path(c).exists():
            return "reexec", str(c)
    want = candidates[0] if candidates else Path("mcp/noctusai/.venv/bin/python")
    return "error", (f"cli.py: toolkit deps (noctusai_lib) not importable and no venv at {want}; "
                     "create it: python3 -m venv mcp/noctusai/.venv && "
                     "mcp/noctusai/.venv/bin/pip install -r mcp/noctusai/requirements.txt")


_reexec_under_venv()

# Configure platform-standard logging BEFORE importing any tools/* module —
# imports may attach loggers; the formatter must be in place when they fire.
# Falls back to `logging.basicConfig` if `noctusai_lib` is not installed in
# this venv (e.g. fresh clone before `pip install -r requirements.txt`).
#
# use_stderr=True (2026-09-24, NOC-REMEDIATE[cli-stdout-log-noise] fix,
# compliance review of release-no-freeze): every dispatch branch below ends
# `print(json.dumps(r, indent=2, default=str))` as its FINAL stdout write —
# a caller that machine-parses that output (this file's own §R4
# fresh-subprocess fallback in `toolkit_freshness.py`, or anyone piping
# `cli.py` into `jq`) got INFO log lines interleaved BEFORE the JSON,
# breaking a naive `json.loads(stdout)` with "Extra data". Was `False`
# ("humans read --validate output directly" — logs+prose interleaved on one
# stream is fine for a human terminal); machine consumption needs the two
# streams kept separate. A human running the CLI interactively still sees
# every log line — just on stderr, not stdout — so nothing is silenced.
try:
    from noctusai_lib.logging_config import auto_configure_for_cli
    auto_configure_for_cli("noctusai-mcp-cli", use_stderr=True)
except ImportError as exc:
    import logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    )
    # Selective severity: when `noctusai_lib` itself is missing (the
    # expected case for a fresh clone or a one-shot CLI invocation
    # outside the venv), emit DEBUG — it's noise. When some OTHER dep
    # is missing (anthropic, supabase, redis, …), keep WARNING so the
    # operator sees a real broken state instead of a misleading "all
    # good" run.
    _missing = str(exc)
    _level = logging.DEBUG if "'noctusai_lib'" in _missing else logging.WARNING
    logging.getLogger(__name__).log(
        _level,
        "cli: noctusai_lib import failed (%s); using basicConfig fallback. "
        "If the message names a missing dep OTHER than noctusai_lib, run "
        "`pip install -r mcp/noctusai/requirements.txt` from %s.",
        exc, Path(__file__).parents[2],
    )

# Hook quiet mode (2026-11-05, gates audit): a git hook runs this CLI ~20-77
# times per commit, and each call printed a 3-line banner, a "worktree
# override" line and two env_bootstrap INFO lines — ~9 lines of noise per
# call, burying the one line that blocks. The hooks export NOCTUS_HOOK_QUIET=1;
# then INFO logs and the banner are dropped (WARNING+ and every check's own
# verdict line still print). NOCTUS_HOOK_VERBOSE=1 wins over quiet.
import os as _os_quiet
import logging as _logging_quiet
HOOK_QUIET = (
    _os_quiet.environ.get("NOCTUS_HOOK_QUIET") == "1"
    and _os_quiet.environ.get("NOCTUS_HOOK_VERBOSE") != "1"
)
if HOOK_QUIET:
    _logging_quiet.getLogger().setLevel(_logging_quiet.WARNING)
    _logging_quiet.getLogger("noctusai-mcp-cli").setLevel(_logging_quiet.WARNING)

GREEN = "\033[92m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
RED = "\033[91m"
BOLD = "\033[1m"
RESET = "\033[0m"


def _ensure_llm_configured() -> bool:
    """Configure the seed LLM client (idempotent) so CLI embed/search/chat
    commands work without the operator having to `source .env` first.

    Delegates to the SINGLE bootstrap shared with the embed funnel
    (`tools.noctus.dev._llm_bootstrap.ensure_llm_configured`) — the
    funnel-self-satisfies-preconditions fix. Keeping the .env-sourcing +
    configure_llm logic in one place is why a CLI invocation and an in-process
    MCP-server embed now behave identically. Returns False (graceful-degrade)
    when the seed lib isn't importable.
    KB § PATTERNS/common/funnel-self-satisfies-preconditions.md.
    """
    try:
        from tools.noctus.dev._llm_bootstrap import ensure_llm_configured
        return ensure_llm_configured()
    except ImportError:
        return False


def paths_aware_keeper_flags() -> list[str]:
    """The `--check-*` flags whose dispatch branch reads `args.paths` —
    DERIVED from this file's own AST, never a hand list (a hand list in the
    `--paths` help drifted the day a keeper gained `--paths`). A branch counts
    when its `elif` test names `args.check_<x>` and its body reads `args.paths`."""
    import ast
    tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))
    flags: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.If):
            continue
        tested = [n.attr for n in ast.walk(node.test)
                  if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name)
                  and n.value.id == "args" and n.attr.startswith("check_")]
        if not tested:
            continue
        reads_paths = any(
            isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name)
            and n.value.id == "args" and n.attr == "paths"
            for stmt in node.body for n in ast.walk(stmt))
        if reads_paths:
            flags.update("--" + a.replace("_", "-") for a in tested)
    return sorted(flags)
class _DidYouMeanParser(argparse.ArgumentParser):
    """ArgumentParser whose usage error names the closest real flag(s) instead of only echoing the typo
    (an unknown / abbreviated `--flag` is the commonest agent slip; allow_abbrev=False refuses prefixes)."""

    def error(self, message: str):
        import difflib
        import re as _re
        m = _re.search(r"unrecognized arguments?: (.+)$", message)
        hints: list[str] = []
        if m:
            known = [o for a in self._actions for o in a.option_strings if o.startswith("--")]
            for bad in m.group(1).split():
                if not bad.startswith("--"):
                    continue
                name = bad.split("=", 1)[0]
                close = difflib.get_close_matches(name, known, n=3, cutoff=0.6)
                close += [k for k in known if k.startswith(name) and k not in close][:3]
                if close:
                    hints.append(f"{name}: did you mean {' or '.join(close[:3])}?")
        self.print_usage(sys.stderr)
        self.exit(2, f"{self.prog}: error: {message}\n" + "".join(h + "\n" for h in hints))


def _task_branch_score_arg(raw: "str | None", flag: str = "--task-branch-score") -> "dict | None":
    """A task-branch JSON flag (`--task-branch-score`, `--task-branch-spike-record`) -> its dict; a malformed value is a loud error, never dropped."""
    if raw is None:
        return None
    try:
        val = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise SystemExit(f"{flag} must be a JSON object: {exc}")
    if not isinstance(val, dict):
        raise SystemExit(f"{flag} must be a JSON object")
    return val


def build_parser() -> argparse.ArgumentParser:
    """Construct the full `argparse.ArgumentParser` — split out from `main()`
    (2026-09-24, F3 compliance review of release-no-freeze) so the R4
    fresh-subprocess fallback's generated argv can be round-tripped through
    the REAL parser in a test, without triggering `main()`'s dispatch (which
    would actually RUN the tool). `main()` itself calls this too — one
    parser, never two definitions to keep in sync."""
    # allow_abbrev=False: an unambiguous prefix (`--deploy-image-conf`) used to run as the full flag and slip past the
    # release-steward CLI gates, which match exact flags (2026-11-10).
    parser = _DidYouMeanParser(description="NoctusAI — platform dev toolkit", allow_abbrev=False)
    parser.add_argument("--validate", action="store_true", help="Check seed compliance")
    parser.add_argument("--check-phase-state", action="store_true", help="Check §6 ↔ §11 phase-state consistency across PROJECT.md files. Exits 1 on any high-severity issue. Used by the pre-commit hook to block commits that ship mismatch.")
    parser.add_argument("--refs", metavar="PATTERN", help="Find every reference to PATTERN (literal string) across CLAUDE.md / KB / projects / mcp / seed / products. Replaces the manual `grep -rln` ritual.")
    parser.add_argument("--graph-build", nargs="?", const="repo", metavar="SCOPE", help="Build the noc knowledge graph and write `.noc-graph/{graph.json,graph.html,REPORT.md}`. Scope: `repo` (default), `product:<slug>`, `seed`, `kb`. Materializes the implicit relational index (AST + authored prose; no LLM). Backed by noctusai_lib.graph + the noctus.graph.* MCP umbrella.")
    parser.add_argument("--graph-output", metavar="DIR", help="With --graph-build: write artifacts to DIR (default `<repo>/.noc-graph`).")
    parser.add_argument("--graph-memory-root", metavar="DIR", help="With --graph-build: include agent memory dir (e.g. `~/.claude/projects/<workspace>/memory`).")
    parser.add_argument("--build", action="store_true", help="Run `npx vite build` across product frontends in parallel. Combine with `--changed` to scope to git-changed products + `--product P` to scope to one.")
    parser.add_argument("--changed", action="store_true", help="With --build / --test: scope to products with changes since HEAD (uses `git diff --name-only HEAD`).")
    parser.add_argument("--status", action="store_true", help="Cross-project state digest. Walks every PROJECT.md + reports status / sub-task progress / last-updated / flags.")
    parser.add_argument("--check-three-way-sync", action="store_true", help="Verify KB ↔ CLAUDE.md ↔ memory parity. Closes the gap that `verify-kb-sync.sh` cannot cover (memory lives outside the repo).")
    parser.add_argument("--scan-recurrence", action="store_true", help="Scan target files (product main.py / conftest.py / config) for repeated lines that should be absorbed into seed. N=2 → triage; N=3+ → MUST formalize per `KB § PATTERNS/project-execution.md § 2.7`.")
    parser.add_argument("--scan-helpers", action="store_true", help="Scan service/router/hook files for function/class NAMES recurring across products. Catches the absorption shape `--scan-recurrence` misses (`_safe_float`, `useMetas`, `_PipelineHooks`, etc.). Use BEFORE writing a new helper — if the name shows up here, absorb into `noctusai_lib` instead of reimplementing.")
    parser.add_argument("--scan-service-lines", action="store_true", help="Scan service/router lines for verbatim repetition across products. Catches ad-hoc patterns the helper-name scan misses (`datetime.fromisoformat(s.replace(\"Z\", \"+00:00\"))`, `raise HTTPException(...)` shapes, pagination expressions). Strict filter: line must be ≥60 chars + contain a function call.")
    parser.add_argument("--scan-blocks", action="store_true", help="AST-walk service/router files; find recurring try/except SHAPES (identifiers normalized away). Catches multi-line block patterns the line/name scans miss — e.g. 7 best-effort `audit_service.log` try/except blocks in core. Pair with `--scan-helpers` and `--scan-service-lines` for full absorption coverage.")
    parser.add_argument("--scan-within-product", action="store_true", help="Find helper names duplicated N+ times INSIDE one product (across files). Closes the gap that cross-product scans require N≥2 products. Use `--min-count` to tune (default 3).")
    parser.add_argument("--scan-pydantic", action="store_true", help="Find Pydantic BaseModel field-set shapes that recur across products. Catches the absorption signal the class-name scan misses — same field set under different class names. Each finding suggests `noctusai_lib.schemas.<canonical>`.")
    parser.add_argument("--scan-test-fixtures", action="store_true", help="Find pytest fixtures + test helpers recurring across products' test trees (conftest.py, tests/services, tests/routers, tests/integration). Stricter blacklist than `--scan-helpers` — excludes test_* methods + ALL_CAPS sample-data names. Catches `_db_with_grants`, `pytest_configure`, mock-builder shapes.")
    parser.add_argument("--scan-migrations", action="store_true", help="Scan SQL migration files for RLS policy / FK index / trigger / search_path patterns recurring across products. 5 known shapes probed; reports which products write each shape and how many times. RLS/trigger templates are absorption candidates for `noctusai_lib.sql.<helper>`.")
    parser.add_argument("--check-outlined", action="store_true", help="Keeper: every STAGED .py/.ts/.tsx must be AST-outline-able (no SyntaxError / parse failure). Exits 1 on any un-outline-able staged file. Used by the pre-commit hook so the platform stays AST-readable + narrow-read/AST-first tooling always functional.")
    parser.add_argument("--check-claude-md-router", action="store_true", help="Keeper: CLAUDE.md router discipline — §1 rules are ONE line (rule + `→` pointer, no inlined bodies) and the whole file stays under the word budget. Exits 1 on any violation. Pre-commit gate when CLAUDE.md is staged. MCP keeper check_claude_md_router; KB § PATTERNS/claude-md-router-discipline.md.")
    parser.add_argument("--check-detector-has-regression-test", action="store_true", help="Keeper: every check_* detector in compliance.py has a `class Test<DetectorCamel>` regression test. Exits 1 on any detector without one. Pre-commit gate when compliance.py or a mcp/noctusai/tests/test_check_*.py is staged (it used to block only at integrate). MCP keeper check_detector_has_regression_test; KB § PATTERNS/compliance/testing.md § Regression-test-the-detector.")
    parser.add_argument("--check-memory-md-index", action="store_true", help="Keeper: MEMORY.md auto-loaded-index discipline (sibling of --check-claude-md-router) — every `- [Title](file.md)` entry stays under the per-line cap and the whole file under the KB budget. MEMORY.md is OUT-OF-REPO (Claude-Code per-project store), so this gates at `validate` + this CLI flag, NOT at git commit. Silent skip if the per-project memory dir isn't configured. MCP keeper check_memory_md_index; sibling KB § PATTERNS/claude-md-router-discipline.md.")
    parser.add_argument("--check-vendored-skill-register", action="store_true", help="Keeper: every vendored .claude/skills/<name>/ (SKILL.md opens a `<!-- vendored: -->` comment) pins its origin at a 40-hex SHA, ships LICENSE + evals.md (>=3 scenarios) and has a VENDOR row in the vendored-skills.md §6a register; every VENDOR row has its skill. KB § PATTERNS/common/vendored-skills.md. WARN-first shadow at pre-commit.")
    parser.add_argument("--check-skill-format", action="store_true", help="Keeper: every .claude/skills/<name>/SKILL.md has valid required frontmatter (name: matching dir + non-empty description: with trigger phrases). Harness-layer authoring discipline.")
    parser.add_argument("--check-learning-ledger-lifecycle", action="store_true", help="Keeper (warn): learning-ledger groups past expiry while the last lifecycle sweep is >35 days old. Fix: noctus.dev.auto_improvement_sweep. KB § PATTERNS/common/methodology-codification-pipeline.md.")
    parser.add_argument("--skill-routing-report", action="store_true", help="Report: offline lexical (BM25) routing score of the prompt corpus against skill + command descriptions (top-1/top-3 + confusions). A proxy for the model's routing, never a gate. KB § PATTERNS/common/claude-md-router-discipline.md.")
    parser.add_argument("--check-skill-listing-budget", action="store_true", help="Keeper (warn): skill + command descriptions fit the harness skill-listing budget (per-item cap + total); an over-budget description is dropped from the listing and cannot phrase-trigger. KB § PATTERNS/common/claude-md-router-discipline.md.")
    parser.add_argument("--check-agent-format", action="store_true", help="Keeper: every .claude/agents/<name>.md has valid required frontmatter (name: matching filename + description: + EXPLICIT tools:). Omitting `tools:` inherits ~400 deferred tool names (KB § PATTERNS/dispatch-engineer-tuning.md).")
    parser.add_argument("--check-agent-archetype-contract", action="store_true", help="Keeper: advisor agents (architect/security/compliance-reviewer) declare NO Edit/Write in tools: (read-only contract enforced at the tool layer). Executor agents (backend-engineer/frontend-engineer/devops-engineer/product-engineer) body references `product-engineer` protocol.")
    parser.add_argument("--refresh-keeper-cache", action="store_true", help="Refresh the local keeper-pattern cache (.claude/cache/keeper-patterns.sqlite) from compliance.py + tests. Mirrors the keepers so doc-authoring agents can lookup patterns BEFORE authoring (avoid gated rework). Pair --force to bypass the in-sync short-circuit. Auto-run by pre-commit on compliance.py change; lazy-rebuilt on query-time source_sha mismatch. KB § PATTERNS/keeper-pattern-cache.md.")
    parser.add_argument("--check-agent-names-resolve", action="store_true", help="Keeper: agent names on methodology surfaces (.claude/**, KB, CLAUDE.md, CONTRACT*.md; subagent_type values, .claude/agents/<name>.md paths, backticked role-shaped names) must resolve to .claude/agents/<name>.md; deprecated aliases (`deprecated:` frontmatter) warn with the retirement note. MCP keeper check_agent_names_resolve.")
    parser.add_argument("--keeper-pattern-lookup", metavar="KEEPER_OR_FILE", help="Query the keeper-pattern cache by keeper-name substring OR file path (e.g. .claude/agents/devops-engineer.md → agent-format + agent-archetype). Print matching pattern rows. The keeper-check-before-doc'ing discipline starts here.")
    parser.add_argument("--check-keeper-cache-freshness", action="store_true", help="Keeper: the local cache must mirror compliance.py — cache_meta.source_sha must equal sha256(compliance.py). Severity high. Pre-commit gate (auto-refresh) + standalone CLI check. Run --refresh-keeper-cache to fix. (Pair --force with --refresh-keeper-cache to rebuild even when in-sync; the existing --force flag is shared.)")
    parser.add_argument("--refresh-agent-context-cache", action="store_true", help="Refresh the local agent-context cache (.claude/cache/agent-context.sqlite) from .claude/agents/*.md + each agent's owns_kb-declared KB paths. At dispatch, an agent's compact bundle (frontmatter + body + per-owned-KB extract) replaces N Reads. Per-agent bundle_sha guards in-sync agents; --force rebuilds anyway. Pair with --agent <name> to limit scope. Auto-run by pre-commit on agent.md OR owned-KB change. KB § PATTERNS/agent-context-architecture.md.")
    parser.add_argument("--agent-context", metavar="AGENT_NAME", help="Print the compact agent-context bundle for an agent — frontmatter + body + per-owned-KB compact extract. Lazy-rebuilds on bundle_sha mismatch.")
    parser.add_argument("--agent", metavar="AGENT_NAME", help="(scope flag) Limit --refresh-agent-context-cache to a single agent. No-op without --refresh-agent-context-cache.")
    parser.add_argument("--check-agent-context-cache-freshness", action="store_true", help="Keeper: the agent-context cache must mirror each agent's bundle_sha = sha256(agent.md ∪ owned_kb files). Severity high. Pre-commit gate (auto-refresh) + standalone CLI check. Run --refresh-agent-context-cache to fix.")
    parser.add_argument("--refresh-auto-improvement-cache", action="store_true", help="Refresh the local auto-improvement cache (.claude/cache/auto-improvement.sqlite) from project-history/auto-improvement.ndjson. The scoped-auto-improvement system's mirror leg. Tech-leads / agents consult this cache BEFORE editing a doc/agent to surface relevant past observations. Auto-run by pre-commit on ndjson change. KB § PATTERNS/scoped-auto-improvement.md.")
    parser.add_argument("--auto-improvement-propose-resolve-when", action="store_true", help="One-off backfill: propose resolve_when for OPEN auto-improvement rows that have none (superseded_by / path_exists signals). Dry-run by default: prints counts + 10 samples. Add --apply to rewrite the ledger (tech-lead only). KB § PATTERNS/common/scoped-auto-improvement.md.")
    parser.add_argument("--auto-improvement-sweep", action="store_true", help="Learning-lifecycle sweep of the auto-improvement ledger: expire unpromoted s1 groups below the confidence floor / past the age limit and revive recurred ones, by APPENDING learning-event rows with a reason (nothing deleted). Dry-run by default (prints counts); add --apply to append. MCP: noctus.dev.auto_improvement_sweep. KB § PATTERNS/common/methodology-codification-pipeline.md.")
    parser.add_argument("--auto-improvement-query", metavar="TARGET", help="Consult the auto-improvement cache for a target (path substring) — the consult-before-editing discipline. Returns most-recent-first list of surfaced drift/improvement observations relevant to that doc/agent.")
    parser.add_argument("--check-auto-improvement-cache-freshness", action="store_true", help="Keeper: the auto-improvement cache must mirror the ndjson ledger. Severity high. Pre-commit gate (auto-refresh) + standalone CLI check. Run --refresh-auto-improvement-cache to fix.")
    parser.add_argument("--check-codification-pipeline-health", action="store_true", help="Meta-keeper: verify the codification pipeline (s1→s2→s3→s4) is FLOWING. Surfaces warning when no s2/s3/s4 entries have landed within configured silence thresholds. Severity warning (advisory). KB § PATTERNS/common/scoped-auto-improvement.md.")
    parser.add_argument("--check-project-has-dispatch-routing", action="store_true", help="Stage-4 keeper: every PROJECT.md with §6 phases must carry §4a Dispatch routing (slice→lens · codification expectations s1-s4 · routes-not-taken · notes contract). Projects whose PROJECT.md first-commit predates 2026-05-26 are grandfathered automatically. Severity warning. KB § PATTERNS/common/dispatch-with-project-and-notes.md.")
    parser.add_argument("--codify-log", nargs=3, metavar=("STAGE", "TARGET", "DESCRIPTION"), help="Log a codification event with s-stage progression enforcement. STAGE ∈ {s1-emergent, s2-memory, s3-codified, s4-keeper}. TARGET = KB path / agent / keeper name. DESCRIPTION = what+why (min 20 chars). Enforces invariants: s4 requires preceding s3 for same target; s3 requires preceding s1|s2. Pass --force to bypass for backfill / same-commit compression. Solves the 5×-backfill slip from 2026-05-26. KB § PATTERNS/common/methodology-codification-pipeline.md.")
    parser.add_argument("--codify-source-ref", help="Optional provenance for --codify-log (commit SHA / session ID / project slug).")
    parser.add_argument("--vps-exec-sql", nargs=3, metavar=("SQL_FILE", "CONTAINER", "DB"), help="Execute a SQL script inside a containerized DB on the VPS. SQL_FILE = path to local .sql file (contents are streamed). Wraps the docker-cp+docker-exec-psql idiom (the working alternative to the silent-fail `ssh docker exec psql <<EOF` heredoc path). MCP: noctus.vps.exec_sql. KB § PATTERNS/devops/containerization-operations.md.")
    parser.add_argument("--vps-exec-sql-user", help="Override Postgres user for --vps-exec-sql (default = DB name).")
    parser.add_argument("--vps-exec-sql-host", default="noctus-vps", help="SSH host alias for --vps-exec-sql (default noctus-vps).")
    parser.add_argument("--vps-exec-sql-no-cleanup", action="store_true", help="Skip the tmp-file cleanup for --vps-exec-sql (debug only — leaves /tmp/<file>.sql in place on host + container).")
    parser.add_argument("--check-prod-cache-reachable", action="store_true", help="Safety gate: when NOCTUS_CACHE_BACKEND=postgres, verify the prod cache is reachable + pgvector extension installed. NO-OP for sqlite default. Severity high. KB § PATTERNS/devops/prod-deploy-safety-gates.md.")
    parser.add_argument("--check-cache-backend-env-matches-environment", action="store_true", help="Advisory: NOCTUS_CACHE_BACKEND env should match the detected environment (CI=postgres / container=postgres / local=sqlite). Severity warning. KB § PATTERNS/devops/prod-deploy-safety-gates.md.")
    parser.add_argument("--check-drift-shield", action="store_true", help="Pre-deploy DRIFT-SHIELD: surface OPEN auto-improvement entries touching files changed in origin/prod..origin/main. Severity warning. KB § PATTERNS/devops/prod-deploy-safety-gates.md.")
    parser.add_argument("--check-slip-shield", action="store_true", help="Pre-deploy SLIP-SHIELD: surface s2-memory codification slip candidates touching files in this deploy. Severity warning. KB § PATTERNS/devops/prod-deploy-safety-gates.md.")
    parser.add_argument("--check-pre-deploy-gate", action="store_true", help="Composite pre-deploy gate: runs reachable + backend-env + drift-shield + slip-shield in sequence. Use in CI / pre-deploy automation. KB § PATTERNS/devops/prod-deploy-safety-gates.md.")
    parser.add_argument("--check-waha-instances-render-sync", action="store_true", help="deploy/fleet/compose.waha.yml must equal the render of deploy/fleet/waha-instances.yml (one WAHA Core container per number, declared as data). Severity high. KB § CONTEXT/INTEGRATIONS/whatsapp.md.")
    parser.add_argument("--check-http-detail-echoes-exception", action="store_true", help="BLOCKING keeper (owner rule 'no-leaking' 2026-11-11): an HTTPException detail / error JSONResponse body never carries exception text (str(exc), f'{exc}', repr(exc), exc.args). Seed = zero tolerance; products ratcheted by deploy/security/http-detail-echo-baseline.json. Construction: noctusai_lib.api.integration_errors.integration_error. KB § PATTERNS/security/appsec-craft-canon.md.")
    parser.add_argument("--update-http-detail-echo-baseline", action="store_true", help="Shrink deploy/security/http-detail-echo-baseline.json to the echoes still present (never grows); add --grow only to seed it the first time.")
    parser.add_argument("--grow", action="store_true", help="With --update-http-detail-echo-baseline: allow adding entries (first seeding only).")
    parser.add_argument("--check-access-tier-routes", action="store_true", help="BLOCKING keeper (access tiers, owner directive 2026-11-05): every route of every ACTIVE product resolves to a tier (platform|service|org|public) and Platform IP (studio/agents definitions, evals, prompts, admin) never sits behind a weaker dependency. Ratcheted by deploy/security/access-tier-baseline.json. KB § PATTERNS/security/access-tiers.md.")
    parser.add_argument("--check-access-tier-tables", action="store_true", help="BLOCKING keeper: a Platform-IP table has no authenticated/anon grant and no non-admin TO authenticated policy in the migration chain (PostgREST exposure counts); with --paths (staged ADDED migrations) every new table must declare COMMENT ON TABLE ... IS 'tier:x'. Ratcheted. KB § PATTERNS/security/access-tiers.md.")
    parser.add_argument("--check-access-tier-streams", action="store_true", help="BLOCKING keeper: a route publishing message.delta-style partial LLM output to a browser must pass it through the leak filter (FiltroDeltas). Ratcheted. KB § PATTERNS/security/access-tiers.md.")
    parser.add_argument("--check-access-tier-fingerprint", action="store_true", help="BLOCKING keeper: every prompt-derived source (compiled text, textos, tool descriptions, decisions, skill bodies/files) is a leak-fingerprint source at the texto_fonte_do_prompt seam, and every agent tool is classified prompt-derived or not. Ratcheted.")
    parser.add_argument("--access-tier-exposure", metavar="JSON_FILE", default=None, help="Diff EFFECTIVE prod exposure (rows of the read-only queries, saved as JSON {grants,policies,db_schemas}) against declared Platform-IP tables; 'queries' prints the SQL to run through the supabase connector. Exit 1 on drift or unmeasured input.")
    parser.add_argument("--access-tier-catalog", action="store_true", help="Generate the endpoint access-tier catalog (every HTTP endpoint of the active products: tier, gates, Platform IP, verdict). --write regenerates project-history/access-tiers/endpoint-catalog.md.")
    parser.add_argument("--write", action="store_true", help="With --access-tier-catalog: write the generated catalog file instead of printing the summary.")
    parser.add_argument("--check-access-tier-ledger", action="store_true", help="BLOCKING keeper: the living access-tier findings ledger (project-history/access-tiers/findings.ndjson) agrees with the scanners: a NEW finding needs a row, a row marked fixed must not still be seen, an open row the scanners no longer see must be closed.")
    parser.add_argument("--check-findings-ledgers", action="store_true", help="BLOCKING keeper over EVERY registered living findings ledger (access-tier, Julia's mistakes, ...): a status that disagrees with the latest scan fails (new finding without a row, a row marked fixed that is still seen, an open row no longer seen). KB § PATTERNS/common/living-findings-ledgers.md.")
    parser.add_argument("--check-findings-fixed-on-dev", action="store_true", help="Keeper: every findings-ledger row marked fixed names a commit that is on origin/dev (the write path guarantees it; this catches hand edits / legacy rows). Shrink-only baseline project-history/findings-ledgers/fixed-on-dev-baseline.json. Unmeasurable (no origin/dev, shallow) never fails. KB § PATTERNS/common/living-findings-ledgers.md.")
    parser.add_argument("--check-findings-ledger-visibility", action="store_true", help="Backstop: the findings-injection hook is registered for SessionStart + SubagentStart and every registered ledger is on the roster it reads (visibility is injected by construction; nobody should hit this).")
    parser.add_argument("--findings-ledger-sarif", metavar="LEDGER", default=None, help="Export the ledger as SARIF 2.1.0 to stdout (or --out FILE) for GitHub code scanning (codeql-action/upload-sarif).")
    parser.add_argument("--wake-debt", metavar="ACTION", choices=("status", "record", "lower", "file", "check"), default=None, help="Wake-debt ratchet (noctus.dev.wake_debt): status | record (--wake-debt-products a,b: run every keeper raw on newly-woken products and baseline their debt) | lower (shrink to what the keepers see now) | file (findings-ledger rows for baselined items) | check. Writes are DRY-RUN unless --wake-debt-confirm. KB § PATTERNS/architect/product-working-scope.md § 4f.")
    parser.add_argument("--wake-debt-products", default="", help="With --wake-debt record: comma-separated newly-woken product slugs.")
    parser.add_argument("--wake-debt-confirm", dest="wake_debt_confirm", action="store_true", help="With --wake-debt: perform the write.")
    parser.add_argument("--check-wake-debt-baseline", action="store_true", help="Backstop keeper: deploy/fleet/woken-debt-baseline.json only shrinks vs origin/dev (no count grows; a new product entry is explained by its wake). Severity high; pre-commit shadow (warn) until promoted. KB § PATTERNS/architect/product-working-scope.md § 4f.")
    parser.add_argument("--findings-ledger-reconcile", metavar="LEDGER", default=None, help="The ledger's registered scanner writes it: add new rows, close fixed ones, reopen regressions (the tool is the only writer).")
    parser.add_argument("--access-tier-reconcile", action="store_true", help="Scanners write the findings ledger: add new findings, close fixed ones, reopen regressions (never hand-edit the ledger). With --access-tier-exposure FILE it reconciles the EFFECTIVE prod findings instead.")
    parser.add_argument("--found-by", default="keeper", help="With --access-tier-reconcile: who found it (keeper | audit | exposure-tool | <agent>).")
    parser.add_argument("--check-new-org-table-rls", action="store_true", help="BLOCKING DELTA gate (owner directive 2026-10-26, org-config isolation): a NEW migration's table with an org_id column must ENABLE ROW LEVEL SECURITY and be org-scoped-readable (CREATE POLICY ... org_id) or explicitly service-role-only (REVOKE ... FROM authenticated). Existing tables are baselined. `--paths` = staged ADDED migrations; omitted = migrations added vs origin/dev. Escape: `-- noc-allow: org-table-rls — <reason>`. Severity high. KB § PATTERNS/compliance/org-config-isolation.md.")
    parser.add_argument("--check-council-ledger-schema", action="store_true", help="Offline pre-commit gate: every project-history/council/**/*.ndjson row validates against the council-ledger contract and a staged diff only appends at EOF (append-only). --paths scopes to staged files; --staged enforces append-only against the index. KB-free contract: project-history/assistant-chatbot/contracts/council-ledger.md.")
    parser.add_argument("--staged", action="store_true", help="With --check-council-ledger-schema: also enforce append-only against the git index.")
    parser.add_argument("--council-ledger", dest="council_ledger", metavar="ACTION", help="Council ledger (open_session|record_objection|record_verdict|record_event|blind_view|full_view|report|status); args as JSON via --cl-args. MCP: noctus.dev.council_ledger.")
    parser.add_argument("--check-decision-log-schema", action="store_true", help="Offline pre-commit gate: every project-history/decisions/**/*.ndjson row validates against the decision-log contract (tier >= its criteria floor, sequential ids) and a staged diff only appends at EOF. --paths scopes to staged files; --staged enforces append-only against the index. Contract: project-history/assistant-chatbot/contracts/decision-log.md.")
    parser.add_argument("--decision-log", dest="decision_log", metavar="ACTION", help="Decision log (record|review|list|audit|report|ac_trace); args as JSON via --dl-args. MCP: noctus.dev.decision_log.")
    parser.add_argument("--dl-args", dest="dl_args", metavar="JSON", default=None, help="With --decision-log: JSON object of the action's arguments.")
    parser.add_argument("--cl-args", dest="cl_args", metavar="JSON", default=None, help="With --council-ledger: JSON object of the action's arguments.")
    parser.add_argument("--check-measurable-by-design", action="store_true", help="BLOCKING DELTA gate (owner rule 2026-11-09, measurement-by-design): a NEW migration's domain table needs a creation timestamp, and a lifecycle/status column needs an append-only transition capture (*_eventos table / audit trigger / transition-log organ). Warns on free-text outcomes, missing updated_at, event tables with no actor. Escape: `-- measurable: <reason>` (recorded to gate telemetry). --paths scopes to staged ADDED migrations; omitted = migrations added vs origin/dev. KB § PATTERNS/architect/measurement-by-design.md.")
    parser.add_argument("--check-org-owned-definition-not-instanciavel", action="store_true", help="An agent definition declared (products/*/ops/agents/**, agent package.yaml) with owner_product AND instanciavel=true would be instantiated in EVERY org. Severity high. KB § PATTERNS/compliance/org-config-isolation.md.")
    parser.add_argument("--check-tunnel-ingress-snapshot-sync", action="store_true", help="deploy/tunnel/ingress.yml is the declared SINGLE SOURCE OF TRUTH for public hostname->service routing; this asserts the committed config.yml.template ingress snapshot is derived from it (2026-08-10: it was 2 routes stale, and the LIVE config was a gitignored deploy-local copy nothing derived from). Severity high. KB § PATTERNS/devops/tunnel-ingress-source-of-truth.md.")
    parser.add_argument("--check-prod-exposure-consent", action="store_true", help="Prod-promotion consent gate: a product's FIRST arrival on deploy/fleet/docker-compose.prod.yml, deploy/tunnel/ingress.yml, or ALL_SLUGS in scripts/infra/build-and-push.sh IS the production-promotion decision (:latest ships it with no later gate) — requires a user-authored deploy/consent/<slug>.prod.yml in an isolated prior commit. Severity high. KB § PATTERNS/devops/prod-exposure-consent.md.")
    parser.add_argument("--check-prod-compose-hardening-parity", action="store_true", help="deploy/fleet/docker-compose.prod.yml's agents + academia-de-reciclagem security blocks (cap_drop/cap_add/security_opt/read_only/tmpfs/mem_limit) must stay byte-identical to noctus.dev.propagate's _C_HARDENING_AGENTS/_C_HARDENING_ACADEMIA — the one propagate source the dev-shape composes already reuse. A hand-copy into the separate prod compose can silently drift a security control. Severity high. KB § PATTERNS/devops/containerization.md.")
    parser.add_argument("--check-prod-compose-env-manifest-sync", action="store_true", help="deploy/fleet/env.fleet.keys must document every ${VAR} docker-compose.prod.yml + compose.infra.prod.yml interpolate from deploy/fleet/.env.fleet (compose-parse-time, NOT the root .env env_file: loads) — and a secret-shaped var (*_KEY/*_TOKEN/*_SECRET/*_PASSWORD) must never rely on a silently-empty default. 2026-09-16: JULIA_ANTHROPIC_API_KEY resolved to '' this way while /api/health stayed 200. Severity high. KB § GUIDES/production-deploy.md § 6.")
    parser.add_argument("--check-db-agent-mirror-integrity", action="store_true", help="Every committed DB-source agent mirror (.claude/agents/<key>.md carrying the 'GENERATED from Agents Studio' marker) must equal its last export: the body hashes to its studio.compiled_hash (never edited by hand), studio.key matches the file, agents/<key>/PACKAGE.json exists and carries the same version_id (no partial or mixed exports). Offline leg of Agent Packages §M5 (the online leg is the pre-push mirror check). Severity high. KB § PATTERNS/backend/db-source-agent-mirror.md.")
    parser.add_argument("--agent-mirror-check", action="store_true", help="Agent Packages §M5 online leg: for each committed DB-source mirror compare its studio.version_id with the newest published Studio version; stale/unverified mirrors are printed loudly and written to .agents-mirror-pending. NEVER fails (exit 0); called by the pre-push hook.")
    parser.add_argument("--check-structure-constructor-parity", action="store_true", help="Every field of an entity's record (e.g. agents' StudioAgentRecord) must reach every constructor surface named in its structure_parity.py manifest (store create signature, insert payload, row mapping, create request/response models, route forwarding, MCP payload keys) or be exempted there WITH a reason. Catches the green-tests/broken-creation class (owner 2026-11-08). Severity high. KB § PATTERNS/backend/structure-constructor-parity.md.")
    parser.add_argument("--check-contract-field-provenance-map", action="store_true", help="social-wiring's F5 contract generator (card_hub/contrato_gerador) emits ~140 distinct dotted placeholder tokens (AST-derived: modelo_texto.py's TEMPLATE string + contexto.montar_contexto's + derivacao.derivar_switches's return-dict keys — no hand-maintained list on the code side); every token must have a provenance row (clause, source document type, extractor code path, confirmed storage, confirm/promote step, status) in the literal § 3 token-inventory table of KNOWLEDGE-BASE/CONTEXT/PRODUCTS/social-wiring/CONTRACT-FIELD-PROVENANCE-MAP.md. Severity high. KB § CONTEXT/PRODUCTS/social-wiring/CONTRACT-FIELD-PROVENANCE-MAP.md § 3.")
    parser.add_argument("--check-contextualize-alignment", action="store_true", help="Keeper: CONTEXTUALIZE.md is the fresh-agent read map and must remain pointer-only (sibling discipline to check_claude_md_router). Enforces (a) file exists at repo root, (b) line cap, (c) every canonical-cores entry is referenced, (d) §4 roster lists every on-disk skill/command/agent and no phantom ones, (e) count claims equal the derived roster; no hand-written MCP tool count. Severity high.")
    parser.add_argument("--check-canonical-organ-consumption", action="store_true", help="Keeper: products must consume canonical cached organs from @noctusai/lib — no local re-implementations. Named-seam extensions allowed when declared. Severity high. KB § PATTERNS/architect/products-consume-canonical-organs.md.")
    parser.add_argument("--check-auth-boundary-false-green", action="store_true", help="Keeper: auth-boundary test assertions must NOT pair 401 with a maskable code — `status_code in (401, 404)` or `in (401, 422)` is a false-green escape hatch (route-absent ⇒ 404, or body-validation-before-auth ⇒ 422; test passes even when auth never fired). Only static AST analysis catches this class. Severity warning (advisory). KB § PATTERNS/compliance/auth-boundary-false-green.md.")
    parser.add_argument("--check-predeploy-leg-verify-or-block", action="store_true", help="Keeper: every leg in predeploy_check.py's DEFAULT_CHECKS (AST-derived, never a hand-list) must VERIFY (its ok reflects a real check that could fail) or BLOCK (fail-closed on an unverifiable state) — never silently return ok=True because it couldn't tell. A legitimate 'nothing to verify' skip is allowed ONLY when the leg's own message names it (contains 'skip', case-insensitive) — e.g. frontend_build's dependencies-not-installed short-circuit. Severity high. KB § PATTERNS/devops/predeploy-leg-verify-or-block.md.")
    parser.add_argument("--check-consent-routes", action="store_true", help="Keeper: seed consent routes (/consent, /consent/privacy-policy, /consent/terms-of-use) must stay mounted in seed/framework/frontend/src/app.tsx + exported from index.ts; no product may shadow them with a local re-declaration. Severity high. KB § PATTERNS/frontend/consent-routes-mandate.md.")
    parser.add_argument("--check-hashlib-usedforsecurity", action="store_true", help="Keeper: a weak-hash call (hashlib.md5/sha1/new(\"md5\"|\"sha1\", ...)) in the Bandit scope (products/*/backend/app + seed/lib/backend/noctusai_lib) used for a non-security purpose MUST pass usedforsecurity=False, or Bandit B324 (High) hard-fails CI. AST-based; a `# noqa: S324` does NOT satisfy it. Severity error (baseline 0). KB § PATTERNS/backend/backend.md § Recurring CI-hygiene standards.")
    parser.add_argument("--check-migration-number-collision", action="store_true", help="Keeper: two migrations claiming the same numeric prefix. Leg A (high) = duplicate ON DISK in one product — apply-order is undefined. Leg B (warning) = the same number used by DIFFERENT files across local branches; whichever merges second must renumber. Catches the class `ls migrations/` and `git log origin/dev` both miss, because an unpushed sibling branch is invisible to both. MCP keeper check_migration_number_collision.")
    parser.add_argument("--check-migration-applied-ledger-drift", action="store_true", help="Keeper (pre-push, DB round-trip, warning-only): per product, migration files on disk MINUS rows recorded in <real schema>.schema_migrations, intersected with names present in supabase_migrations.schema_migrations — the set applied through a path that never recorded it (the 2026-09 erp-imobiliario/personal-finance/therapy-platform phantom-schema incident, and any future gap of the same shape, e.g. the Supabase Management API's apply_migration path). Requires a resolvable supabase_access_token; when none resolves this SKIPS loudly (prints SKIPPED, never reads as a pass) rather than returning a silent empty result. MCP keeper check_migration_applied_ledger_drift.")
    parser.add_argument("--check-storage-bucket-public", action="store_true", help="Keeper (severity critical, NO allowlist / suppression marker / accept-with-rationale escape hatch — owner directive 2026-09-17): flags any path to a public Supabase Storage bucket. Leg A — a migration's `INSERT INTO storage.buckets` / `UPDATE storage.buckets SET public = true`. Leg B — any `get_public_url(` / `getPublicUrl(` call site (only makes sense against a public bucket; must be zero platform-wide). Leg C — a runtime `create_bucket(...)` passing `public=True`. Leg D (check_storage_service_only_policy) — a service-only organ bucket (`finance-attachments`) whose migration chain still ends with a `storage.objects` policy TO authenticated/anon/PUBLIC. THE INCIDENT: erp-certidoes (102 CPF-bearing objects) + erp-geral were public, and the /object/public/{bucket}/{path} route bypasses storage.objects RLS entirely — 17 policies gave zero protection. The sanctioned alternative (named in every finding) is a short-TTL signed URL minted at read time — StorageService.get_signed_url / noctusai_lib.integrations.storage. MCP keeper check_storage_bucket_public. KB § PATTERNS/backend/database-rls.md § Storage buckets — never public.")
    parser.add_argument("--check-db-guard-registry-static", action="store_true", help="Keeper (2026-11-05): offline invariants of verify_db_guards DEFAULT_REGISTRY - unique ids, every probe migration file exists, a recognised sentinel, rollback-wrapped SQL is BEGIN;/one DO block/ROLLBACK;. Sub-second; pre-commit runs it when verify_db_guards.py or a migration is staged. Severity high.")
    parser.add_argument("--gate-alignment", nargs="?", const="walls", default=None, metavar="ACTION", help="Gate alignment (build triad: construction + backstop gate + telemetry; KB § PATTERNS/common/gate-methodology-sync.md). ACTION = walls (default: rank gates firing in normal flow + effective false-positive rate; add --file-walls to hand them to the findings feed) | triad (run the meta-gate) | sources (report-only: changed KB docs with no sources section) | matrix (decision coverage) | declare (--gate G --mechanism M --owner O [--placement blocking|warn|report]) | render | refresh-baseline | trend (refusals this week vs last, by class) | refusals (recurrence by class + backlog telemetry; --file-walls opens the missing gate-walls finding for every class at N>=3 with no owner and upserts one auto-improvement row per class). Also exposed as MCP noctus.dev.gate_alignment.")
    parser.add_argument("--file-walls", action="store_true", help="With --gate-alignment walls: append SARIF-shaped wall findings to the ledger feed.")
    parser.add_argument("--gate", default=None, help="With --gate-alignment declare: the gate id (keeper:check-x | guard:x | ci:x).")
    parser.add_argument("--mechanism", default=None, help="With --gate-alignment declare: pointer to the construction leg, or 'none (reason)'.")
    parser.add_argument("--owner", default=None, help="With --gate-alignment declare: the agent/file that owns the gate.")
    parser.add_argument("--gate-source", default="", help="With --gate-alignment declare: the standard/rule read BEFORE codifying (a NEW gate must cite it).")
    parser.add_argument("--decision", default="", help="With --gate-alignment declare: one-line rule the gate serves; appends its decision-matrix row (a NEW gate needs one).")
    parser.add_argument("--decision-branch", default="", help="With --gate-alignment declare --decision: the row's owning branch (default pending:<gate>).")
    parser.add_argument("--existing", action="store_true", help="With --gate-alignment declare: the gate already lives on dev (landed by another branch): declare its row without the new-gate shadow/source/matrix requirements.")
    parser.add_argument("--placement", default="warn", help="With --gate-alignment declare: blocking|warn|report (new gates start warn = shadow).")
    parser.add_argument("--check-refusal-classes-owned", action="store_true", help="Backstop gate (pre-push, blocking): a refusal class that fired >=3 times in 14 days with no owner (declared-intended in refusal-class-policy.json / branch-tree pointer / open|in-progress|accepted gate-walls row / NOC-REMEDIATE[<class>]) is a recurring mistake nobody owns; the enqueue andon hard-refuses from 2026-11-21. Reads the machine-local gate event log. Fix: `--gate-alignment refusals --file-walls` (opens the missing findings). KB § PATTERNS/common/gate-methodology-sync.md.")
    parser.add_argument("--check-gate-triad", action="store_true", help="Meta-gate (build triad, 2026-11-05): every wired gate is declared in the gate inventory with a construction mechanism (or 'none (reason)') and an owner, every decision-matrix row has its legs, and every gate maps to a row. Legacy gates without a mechanism sit in a SHRINK-ONLY baseline. Severity high. Fix: `--gate-alignment declare ...`. KB § PATTERNS/common/gate-methodology-sync.md.")
    parser.add_argument("--check-new-dependency-justified", action="store_true", help="Keeper (measured comparison, 2026-11-05, WARN-first shadow): a NEW dependency added to a package.json/requirements file needs a COMPARISON RECORD (job, in-repo alternative, >=2 numeric metrics, decision) in mcp/noctusai/dependency-additions.json - the gate checks the record, never whether the tool is standard. `--paths` = staged files. Severity medium. KB § PATTERNS/common/gate-methodology-sync.md.")
    parser.add_argument("--check-migration-guard-has-probe", action="store_true", help="Keeper (gate↔methodology-sync backstop for noctus.dev.verify_db_guards, 2026-09-18): a migration that defines a genuine guard (a trigger function that RAISE EXCEPTIONs, a named CHECK/UNIQUE constraint) must have a corresponding GuardProbe registered — otherwise the guard is 'structurally verified' only, the exact class of bug verify_db_guards exists to catch. Statement-scoped detection (noctusai_lib.testing.migration_parser's dollar-quote/string-aware statement walker, not a naive grep) — ignores comments/string literals and a passive updated_at-style trigger (no RAISE, refuses nothing). `--paths` (staged-files idiom, same as --check-storage-bucket-public) scopes to migrations actually touched in this commit — diff-scoped, never a full-corpus retroactive sweep, so it is forward-looking only. Co-located allowlist `_GUARD_PROBE_ALLOWLIST` in compliance.py for a guard that genuinely cannot be probed (e.g. RLS, which this tool's Management-API SqlExecutor structurally bypasses). Severity high. MCP keeper check_migration_guard_has_probe.")
    parser.add_argument("--check-ledger-pii", action="store_true", help="Keeper (severity critical, no suppression marker): personal data (CPF/CNPJ with valid check digit, BR phone, non-team email, labelled RG / nascimento / casamento date) in a permanent ledger or history file (project-history/**, findings.md, *.ndjson). Findings name file:line + kind, never the value. Runtime twin: tools/noctus/dev/_pii_guard.assert_no_pii on every ledger writer. Born from the 2026-10-19 LGPD incident (valid CPF + phone in auto-improvement.ndjson, replicated to origin/ledgers).")
    parser.add_argument("--check-schema-wide-anon-grant", action="store_true", help="Keeper (severity critical, NO allowlist / suppression marker — same posture as --check-storage-bucket-public): flags a schema-wide table GRANT or default-privilege GRANT naming `anon`. Leg A — `GRANT ... ON ALL TABLES IN SCHEMA <s> TO ...anon...`. Leg B — `ALTER DEFAULT PRIVILEGES IN SCHEMA <s> GRANT ... ON TABLES TO ...anon...`. Sequence grants are deliberately exempt (no row data). THE INCIDENT (2026-09-20): the seed's own `001_seed.sql` used to grant `ALL` on every current+future table to `anon`, propagated into 9 product schemas; in the live `social_wiring` schema this let `anon` read+write 4 out-of-band backup tables (21,567 rows of names/emails/birthdates) that never got an RLS policy. Comments are stripped before matching (noctusai_lib.testing.migration_parser), so a migration's own prose citing the historical shape never trips it. `--paths` (staged-files idiom) scopes to files touched in this commit — diff-scoped, same reasoning as --check-storage-bucket-public (immutable pre-fix `001_*.sql` history stays on disk forever and would otherwise permanently redden a full-tree sweep). MCP keeper check_schema_wide_anon_grant. KB § PATTERNS/backend/database-rls.md.")
    # The accepting-keeper list is derived (paths_aware_keeper_flags), and only
    # when help is actually being rendered — normal invocations skip the AST parse.
    _paths_keepers = (", ".join(paths_aware_keeper_flags())
                      if any(a in ("-h", "--help") for a in sys.argv[1:]) else "see --help")
    parser.add_argument("--paths", default="", help=f"Comma-separated repo-relative paths to narrow a keeper's sweep (accepted by: {_paths_keepers}). Omitted, the keeper scans its full default scope.")
    parser.add_argument("--check-primary-checkout-commit", action="store_true", help="Keeper: refuse a WORK commit on a shared branch (dev/main/prod) in the PRIMARY checkout — the self-branching rule that CLAUDE.md has mandated since inception and that was violated in essentially every session, because nothing fails at commit time and the cost lands later as a non-fast-forward at integrate/deploy. Ledger-only commits (project-history/) pass; escape hatch NOCTUS_ALLOW_PRIMARY_COMMIT=1. Severity high. MCP keeper check_primary_checkout_commit.")
    parser.add_argument("--check-absorption-source-frozen", action="store_true", help="Keeper (Phase 5a, owner rule 2026-11-12): refuse a commit staging a change under products/<source>/ for an absorption SOURCE (erp-imobiliario, igig, therapy-platform, community - DERIVED from the absorptions ledger, stage absorb_only) unless the branch is absorb-<source>-*; pure deletions (A6 retire) pass. Severity high. MCP keeper check_absorption_source_frozen.")
    parser.add_argument("--check-absorption-pilot-is-canon", action="store_true", help="Keeper (Phase 5a): refuse an absorption SOURCE as the pilot of a capability row in absorptions.ndjson or of an organ sidecar (*.organ.yaml pilot: key); re-point to the canon. Severity high. MCP keeper check_absorption_pilot_is_canon.")
    parser.add_argument("--check-guardian-tool-authorship", action="store_true", help="Keeper: refuse a commit staging release_steward.py or task_branch.py when the committing session holds the live release-steward lease (the guardian never authors steward tooling; hand it to the tooling branch steward). No lease / expired lease / unknown session passes. Severity high. MCP keeper check_guardian_tool_authorship.")
    parser.add_argument("--check-git-hooks-bypass", action="store_true", help="Keeper: a tracked script/Makefile/CI-workflow/subprocess-call that hardcodes a git hooks bypass (`-c core.hooksPath=…`, `--config`/`--config-env` targeting core.hooksPath, a persistent `git config core.hooksPath <value>` SET, a `GIT_CONFIG_KEY_*=core.hooksPath` env-injection, or `--no-verify`/`-n` on commit/push). Static backstop for the PreToolUse `decide_git_bypass` gate (`primary_write_guard.py`) — born from a `-c core.hooksPath=<relative>` override that silently skipped every hook, exit 0, no warning, because git resolves a relative hooksPath against the cwd and a linked worktree's `.git` is a FILE. `.md` prose is out of scope (cannot execute); co-located allowlist for the one genuine non-bypass SET (bootstrap-seed-workspace.sh provisioning a separate sibling repo). Severity high. MCP keeper check_git_hooks_bypass.")
    parser.add_argument("--check-merge-drivers-have-contract-coverage", action="store_true", help="Keeper: every custom `merge=<name>` in .gitattributes has a SPECS fixture in mcp/noctusai/tests/test_merge_driver_contract.py (the one contract: markers + both sides on a real conflict, exit 0 on a clean merge, writes only %%A). Exits 1 on any uncovered driver. KB § PATTERNS/common/auto-generated-merge-drivers.md.")
    parser.add_argument("--check-merge-drivers-registered-in-ci", action="store_true", help="Keeper: every custom `merge=<name>` in .gitattributes must be registered by scripts/hooks/register-merge-drivers.sh, and .github/workflows/merge-queue.yml must invoke that script (an unregistered driver = plain text merge = queue ejections on derived kb-counts blocks, 2026-11-05). Severity high. MCP keeper check_merge_drivers_registered_in_ci.")
    parser.add_argument("--check-git-hook-file-tampering", action="store_true", help="Keeper: a tracked script/Makefile/CI-workflow/subprocess-call that removes, truncates, `chmod -x`'s, or overwrites a file under `.git/hooks/`, or writes `.git/config` directly (`rm`/`> `/`chmod`/`cp`/`mv`/`tee`/`echo … >>`). Sibling of check_git_hooks_bypass: that one is git-ARGV-shaped and cannot see a plain filesystem op that disables a hook exactly as effectively, with the same silent exit-0-no-error result. `chmod` is mode-aware (`+x` is a repair, not a violation). Static backstop for the PreToolUse `decide_hook_integrity` gate (`primary_write_guard.py`). Co-located allowlist for `scripts/hooks/install-hooks.sh`'s sanctioned remove-then-recreate-symlink reinstall flow. Severity high. MCP keeper check_git_hook_file_tampering.")
    parser.add_argument("--check-conftest-env-setdefault", action="store_true", help="Keeper: a product conftest that defers a CREDENTIAL/ENDPOINT env key to the ambient environment via `os.environ.setdefault`. Reads as 'provide a default', means 'whatever the developer exported wins'. p-studio 2026-08-19: the platform .env carries ASAAS_WEBHOOK_TOKEN= (present, EMPTY), so setdefault no-opped and 15 of 20 webhook tests went red under a loaded .env while all 20 passed in a plain shell. The same file deferred SUPABASE_SERVICE_ROLE_KEY and PROVEDOR_COBRANCA, so the real values would have built a real service-role client and a real payment adapter. A locally-generated Fernet session key is exempt. Remedy: noctusai_lib.testing.conftest_helpers.own_test_env. Severity high. MCP keeper check_conftest_env_setdefault.")
    parser.add_argument("--check-conflict-markers", action="store_true", help="Keeper: a tracked file committed with unresolved merge-conflict markers. Flags only when an opener (7+ '<') AND a closer (7+ '>') both appear at line start, so a lone '=======' Markdown underline or section divider is not a false positive. Found on origin/dev 2026-08-04 in a RENAMED migration, where git emits the 8-char marker variant that visual scanning misses; the header sat in a comment block so every semantic gate and the live schema both looked clean. Severity high. MCP keeper check_conflict_markers.")
    parser.add_argument("--check-lying-loading-state", action="store_true", help="Keeper: TanStack Query v5 `isLoading` is FALSE during a background refetch (`isLoading === isPending && isFetching`); a `loading=`/`isLoading=` JSX prop or a hand-rolled `!X.isLoading && ... .length === 0` guard falls through to its EMPTY branch mid-refetch, rendering \"no data\" over live data. Live incident 2026-07-21/22 (social-wiring Leads, 12,177 leads / 28 brokers, fixed b0cb47b1). Scans products/*/frontend/src/**/*.tsx. Severity warning (observe-first on a brand-new detector). Escape hatch: `lying-loading-ok` comment. KB § PATTERNS/frontend/lying-loading-state.md.")
    parser.add_argument("--check-no-self-monkeypatch", action="store_true", help="Keeper: tests that patch OUR OWN code instead of exercising it (CLAUDE.md §1). Same predicate the PreToolUse `test_seam_guard` denies writes with — one definition, two enforcement points. Exists as a TARGETED flag because the only other way to run it was the ~15-minute compliance suite, and a feedback loop that slow is how 56 findings accumulated unnoticed. Escape hatch: `# self-patch-ok: <reason>` on the patching line. KB § PATTERNS/compliance/testing.md.")
    parser.add_argument("--check-no-direct-llm-sdk-import", action="store_true", help="Keeper (D26): refuse direct `anthropic`/`openai` SDK imports in active products' backend app code. LLM calls go through `noctusai_lib.integrations.llm`, which records every call into the central ledger public.ai_usage (attributed + priced, D25) and enforces the org budget. Escape hatch: `# llm-sdk-direct-ok: <seed gap>`. Severity high.")
    parser.add_argument("--check-no-direct-vendor-sdk-import", action="store_true", help="Keeper (W2-C, WARN-first): direct `stripe`/`resend`/`googleapiclient`/`google.oauth2`/`facebook_business`/`boto3` imports in active products' backend app code belong behind the seed seams. RATCHET against mcp/noctusai/tests/vendor_sdk_import_baseline.json. Escape `# vendor-sdk-direct-ok: <seed gap>`. Severity warning (never blocks yet).")
    parser.add_argument("--lower-vendor-sdk-import-baseline", action="store_true", help="Lower vendor_sdk_import_baseline.json to min(current, baseline) per file (never raises a count).")
    parser.add_argument("--check-postgrest-schema-qualified-table", action="store_true", help="Keeper: a Supabase/PostgREST client is ALREADY schema-bound, so `.table(name)`/`.from_(name)` resolves RELATIVE to that schema and never parses a dot as a separator. `db.table(f\"{deps._db.schema}.invitations\")` therefore asks for `<schema>.<schema>.<table>` → 500 \"Could not find the table ... in the schema cache\" on EVERY call, phrased so it reads as a missing migration. Invisible to unit tests: MockSupabaseClient keys tables by whatever string it is handed, so a qualified fixture agrees with a qualified caller (fixture-vs-real false-green). Live incident 2026-08-06 — seed team router, all 9 products mounting it, green in CI ~3 months. Scans seed/** + products/*/backend/** *.py for the interpolated + literal shapes. Severity high. Escape hatch: `postgrest-qualified-ok` comment. KB § PATTERNS/backend/postgrest-schema-targeting.md.")
    parser.add_argument("--check-hand-copied-org-admin", action="store_true", help="Keeper: awake product frontends must not hand-copy the org-admin UX gate (`isProductAdmin || org.role owner/admin`) — use useIsOrgAdmin()/isOrgAdmin(ctx) from @noctusai/lib. Severity high; blocking.")
    parser.add_argument("--check-private-unique-violation-predicate", action="store_true", help="Keeper: no private PostgREST unique-violation predicate outside noctusai_lib.primitives.postgrest_errors. Severity high; blocking.")
    parser.add_argument("--check-private-accent-fold", action="store_true", help="Keeper: no private unicodedata NFKD/NFD accent fold outside noctusai_lib.primitives.accents. Severity high; blocking.")
    parser.add_argument("--check-org-role-without-org-id", action="store_true", help="Keeper (B3): resolve_org_role/is_org_admin/require_org_admin_role called without org_id= decide admin in the HOME org, not the request's selected org. Severity high; blocking.")
    parser.add_argument("--check-no-metadata-authz", action="store_true", help="Keeper: user_metadata org_id/role/org_role is USER-WRITABLE — forbid backend reads of it for authorization/scoping (trusted source: public.noctus_users). Severity high; blocking.")
    parser.add_argument("--check-polling-request-budget", action="store_true", help="Keeper (2026-11-10, Supabase egress incident: ~620k REST calls/day polling an EMPTY queue): every forever-loop declares what it costs per day. R1 a `while` that sleeps/timed-waits, R2 a periodic registration (seed scheduler register(hours|minutes|seconds), add_job interval, Worker/poll_interval_seconds), R4 TS refetchInterval/setInterval need `# poll-budget: <cadence>; <k> calls/tick; worst <N>/day; idle=<backoff|event|fixed>` (`//` in TS, with `hidden=<paused|runs>`) within 3 lines; the declaration is valid only with a `<N>/day` figure. R3 a `.select(\"*\")` / `.limit(>1000)` in a tick/gate/stats/loop function is a finding even when declared (count or name columns; escape `# poll-budget-ok: <why>`). AST only (ast + ts-morph). Severity high; blocking; no baseline. --paths scopes to staged files. KB § PATTERNS/backend/polling-request-budget.md.")
    parser.add_argument("--check-card-hub-service-only", action="store_true", help="Keeper: a seed card_hub table holds no authenticated/anon privilege at the end of its product's migration chain (service-only by construction; security triage 2026-11-07). Severity critical; blocking. --paths limits it to the tables the staged migrations touch.")
    parser.add_argument("--check-no-authenticated-grant-on-content-tables", action="store_true", help="Keeper: an agents migration (>= 036) must not GRANT SELECT or CREATE POLICY TO authenticated/anon on a table outside the browser-readable allowlist (the agents schema is PostgREST-exposed; security finding C2). Severity critical; blocking.")
    parser.add_argument("--check-secdef-migration-revokes-execute", action="store_true", help="Keeper: a migration creating a SECURITY DEFINER function must REVOKE EXECUTE FROM PUBLIC/anon/authenticated in the same file (static twin of the verify_db_guards secdef probe). Legacy files baselined. Severity high; blocking.")
    parser.add_argument("--check-transition-log-hand-written", action="store_true", help="Keeper: a NEW migration may not hand-write transition history (a from/to state column pair, or a BEFORE UPDATE OR DELETE trigger on a history-named table); render it with noctusai_lib.domain.transition_log.transition_log_migration. Legacy copies baselined (transition_log_hand_written_baseline.json, shrink-only); reasoned non-fit: `-- transition-log-ok: <table> <reason>`. Severity high; shadow (warn) in pre-commit. KB § PATTERNS/backend/transition-log.md.")
    parser.add_argument("--check-guc-carveout-guard-hand-written", action="store_true", help="Keeper: a NEW migration may not hand-write a trigger function that gates a table mutation on a transaction-local flag (current_setting('<ns>.<flag>', true) = 'on'); render it with noctusai_lib.domain.sql_templates.guc_carveout_guard_sql (marker comment accepted). Six legacy copies baselined (guc_carveout_guard_baseline.json). Severity high; blocking. KB § PATTERNS/backend/database-rls.md.")
    parser.add_argument("--check-migration-untyped-empty-array", action="store_true", help="Keeper: untyped empty `ARRAY[]` (no ::type) in migration SQL fails on apply with 42P18. Severity high; blocking.")
    parser.add_argument("--check-postgrest-unbounded-query", action="store_true", help="Keeper: PostgREST silently caps ANY select at `db-max-rows` (Supabase default 1 000) — no error, no warning, `response.data` just comes back short. SEVEN instances shipped to production in one session (2026-08-13/14): portal-roi reported 1 000 leads instead of 13 255, a backfill silently repointed 1 000 of 1 365 negociações, a review queue dropped 177 of 1 177 rows. A second shape: `.in_(col, values)` rides in the URL query string, so an unbatched ~1 000-item collection is a bare 400 (\"JSON could not be generated\") with no hint about length. Flags a `.select(...).execute()` chain with no `.range()`/`.single()`/`.maybe_single()`/in-cap-`.limit()`/PK-`.eq(\"id\",...)` on it (severity `info` — risk is a function of a row count this keeper cannot see), and an `.in_()` fed a collection with no provable bound and no `_batched`-style loop (severity `warning` — structurally risky regardless of table cardinality, and the shape that actually took `/clientes/revisao` down). Deliberately heuristic (no table-cardinality knowledge) — non-blocking at either tier, observe-first (promote the `.in_()`-shape to blocking once a fleet sweep shows its false-positive rate is low). Escape hatch: `postgrest-unbounded-ok: <why>` comment (must state a reason, not just cite the keeper). KB § PATTERNS/backend/postgrest-row-cap.md.")
    parser.add_argument("--check-license-gate-by-construction", action="store_true", help="Keeper (round 2, 2026-10-06): the license gate holds BY CONSTRUCTION — no active product hand-rolls an org dependency that skips the seed trusted resolver, opts out (enforce_license=False / own configure_license_gate / license_checker=), and NO `role == 'admin'` branch bypasses a license check (public.licenses is the single source of truth; the platform org holds every license via core 068); the seed wiring must stay in place. Severity critical. KB § PATTERNS/backend/tenancy-license-gate.md.")
    parser.add_argument("--check-org-picker-ready-policies", action="store_true", help="Keeper (org picker): a product whose migration chain last sets products.org_picker_ready=true must have no policy (latest definition) still using public.current_org_id()/current_user_org_id()/an inline noctus_users org subquery -- convert to current_org_id_for('<schema>') first. Severity critical. KB § PATTERNS/backend/tenancy-license-gate.md.")
    parser.add_argument("--check-org-identity-function-parity", action="store_true", help="Keeper (SEC-2 customer-role isolation, 2026-09-28): every re-declaration of the shared public.current_org_id()/current_user_org_id()/current_org_role()/is_customer()/current_customer_org_id() in any migration must equal the canonical rendering of noctusai_lib.domain.sql_templates.org_identity_function_sql() (derived from CUSTOMER_ORG_ROLES), and roles.ts CUSTOMER_ORG_ROLES must equal roles.py. One stale copy in any chain silently re-opens every org-scoped RLS policy fleet-wide to end customers on a fresh apply. `--paths` scopes to staged migrations (pre-commit); omitted = full audit. Severity critical. KB § PATTERNS/backend/database-rls.md.")
    parser.add_argument("--check-status-pagina-role-parity", action="store_true", help="Keeper: the `dev_veem_desenvolvimento` RLS role array in every *_status_pagina_dev_visibility.sql must match the seed frontend `DEV_ROLES` const. Two halves of one gate in two languages across N+1 files, no shared source — divergence is split-brain (RLS returns a row the FE hides, or the reverse) and BOTH modes look like \"the page is just missing\". KB § PATTERNS/frontend/status-pagina-dev-visibility.md.")
    parser.add_argument("--check-admin-gate-hand-rolled", action="store_true", help="Keeper (advisory, observe-first): a product backend that hand-rolls `role in (\"admin\", ...)` / `role == \"admin\"` instead of composing a seed admin gate factory — the admin-MFA gate (platform-admin-mfa M2) would be skipped there. Exits 0 (warning severity); prints every hit. Escape: `# admin-gate-ok: <reason>`. projects/platform-admin-mfa/PROJECT.md §5 point 8.")
    parser.add_argument("--check-stranded-branches", action="store_true", help="Keeper (advisory): remote work branches holding commits NOT on `dev` whose newest commit is older than 7 days. Counts by PATCH-EQUIVALENCE (`git cherry`), never `rev-list` distance — on 2026-09-19 two of four 'unmerged' branches carried nothing at all (content already on dev, byte-identical), and a naive ahead-count reports those as pending work forever, which trains people to ignore the signal. The one branch that DID carry work had an approach superseded the next day by a production incident fix, so merging it on autopilot would have reverted that fix. Advisory by design: a long-running branch is not a defect, and a blocking gate here gets routed around. Severity warning. KB § PATTERNS/common/branching.md.")
    parser.add_argument("--check-mcp-tools-reject-unknown-args", action="store_true", help="Keeper: `build_server()` must call `install_strict_tool_arguments(server)` AFTER `register_all`. FastMCP registers its handler with validate_input=False, so the lowlevel server never validates a call against the advertised inputSchema and pydantic drops undeclared fields — every parameter then falls back to its default. For `noctus.dev.task_branch` that default is the read-only `action='status'`, so a caller typo (`payload=`, `slugg=`) returns ok:true with a full listing and a failed start/integrate/cleanup is indistinguishable from success (2026-09-19 incident). Installing BEFORE register_all is also blocked: the registry would be empty and the gate would pass everything while appearing wired. Severity high. KB § PATTERNS/common/gate-methodology-sync.md.")
    parser.add_argument("--check-harness-mod", action="store_true", help="Keeper: a Claude Code mod (.claude/mods/*) is a UX layer over the canonical Python gates, never a gate. (a) marketplace.json <-> plugin.json (name+version) <-> settings.json enabledPlugins/extraKnownMarketplaces, every mods/* folder listed; (b) mod .ts only spawns `cli.py --harness-*` and emits no `deny:` outside a .catch handler; (c) >=1 *.test.ts per mod; (d) userConfig kill-switch keys/titles never name guard/gate/keeper/hook. Severity high.")
    parser.add_argument("--check-no-vendor-study-in-git", action="store_true", help="Keeper: vendor-derived reverse-engineering material (projects/**/captures/**, exported app data/page bundles) must not be tracked; it lives in ~/Documents/repository/NoctusAI/_private-studies/<target>/ outside git (skill noc-reverse-engineer). Exit 1 on any tracked file.")
    parser.add_argument("--check-motion-import-boundary", action="store_true", help="Keeper: Motion (`motion`/`motion/*`/`framer-motion`) may be imported ONLY via `@noctusai/lib/marketing` — never in products/*/frontend/src, templates/product-seed/frontend/src, or seed/lib/frontend/src outside marketing/. ts-morph AST scan, active products only. Escape: `// noc-allow: motion-import — why`. Severity high. KB § PATTERNS/frontend/marketing-organs-and-motion.md.")
    parser.add_argument("--check-tailwind-v4-class-names", action="store_true", help="Keeper (2026-11-09, Tailwind 4 + lucide 1.x): no v3-only names that changed what they render (`shadow-sm` -> use `shadow-xs`, `outline-none` -> use `outline-hidden`) and no `Facebook`/`Instagram`/`Youtube` import from lucide-react (gone in 1.x; use @noctusai/lib/brand-icons) in seed/lib, seed/framework and ACTIVE products' frontend/src. Comment lines skipped. Escape: `noc-allow: tailwind-v3-class — why` on the line. WARN-first shadow. Severity high. KB § PATTERNS/frontend/frontend.md.")
    parser.add_argument("--check-worker-idle-polling", action="store_true", help="Keeper: a job worker's idle poll is a per-tick RPC. Refuses Worker(max_idle_interval_seconds < 120 or == poll_interval), DEFAULT_MAX_IDLE_INTERVAL_SECONDS < 300, a fixed short sleep or an unbounded .select( inside run_forever / claim_gate*. Prod saw 56k claim_next_job/24h at a 30s cap (W1-C 2026-11-12). Escape: `# poll-ok: <reason>`. Severity high. KB § PATTERNS/backend/polling-request-budget.md.")
    parser.add_argument("--check-waha-image-freshness", action="store_true", help="Keeper: every WAHA image ref on the prod deploy surface (derived, not a hand list) carries a noweb-YYYY.M.N tag, is not older than 90 days (warns past 60) and all refs share one tag - WhatsApp refuses outdated clients (Julia line, 2026-12-01). Severity high. KB § CONTEXT/INTEGRATIONS/whatsapp.md.")
    parser.add_argument("--check-supply-chain-pin", action="store_true", help="Keeper: every third-party GitHub Action is pinned to a full commit SHA and every prod-surface compose image (deploy/{fleet,services,legacy,tunnel}) to a digest or an x.y[.z] version tag - never :latest / a bare major / no tag (tj-actions 2025, trivy-action 2026-03: a mutable tag is a re-pointable supply chain). Escape for images: `# pin-ok: <reason>`. Severity high. KB § PATTERNS/devops/ci-security-gates.md.")
    parser.add_argument("--check-applied-md-ledger-parity", action="store_true", help="Keeper: every `## NNN — ... — [NOT] APPLIED` heading in products/*/backend/migrations/APPLIED.md must agree with migrations-applied.json (the ledger is the source of truth; noctus.dev.record_applied_migrations rewrites the headings). Severity high. KB § PATTERNS/backend/migrate-product-mcp-tool.md.")
    parser.add_argument("--check-override-is-range", action="store_true", help="Keeper: every npm `overrides` entry must be a RANGE (^/~/>=), never an exact version. An exact override wins over every peer range and direct dep, can never be upgraded by npm install, and is invisible in the dependency list — while adding NO reproducibility, because package-lock.json already pins the resolution for npm ci. The seed copies overrides into 12 products, so one pin freezes the fleet (postcss, ws, react-router, 2026-08-11). Opt-out: a `pin-ok`/`deliberate-freeze` rationale comment. Severity high. KB § PATTERNS/devops/product-lockfile-and-slug-drift.md.")
    parser.add_argument("--check-hardcoded-product-slug-set", action="store_true", help="Keeper: a literal collection of >=3 live product slugs (seed/lib/backend/tests/*.py, AST) or a hardcoded bash array (scripts/infra/*.sh, e.g. `ALL_SLUGS=(...)`) must derive from parse_products_registry() / the live fleet compose file instead — a frozen literal goes stale the moment the fleet changes (product added/removed/consolidated/never-deployed) and can silently misattribute failures OR abort an entire build. Opt-out: a `slug-literal-ok`/`registry-exempt`/`not-a-product-set` rationale comment. Severity warning. KB § PATTERNS/devops/product-lockfile-and-slug-drift.md.")
    parser.add_argument("--check-product-lockfile-dep-sync", action="store_true", help="Keeper: a product's package-lock.json must carry a `node_modules/<dep>` entry for every dep its package.json declares (FRAMEWORK_DEPS + the live seed-organ transitive-dep scan) — a stale lockfile snapshot passes `check_framework_deps` (package.json declaration) yet still breaks a clean `npm ci` (Rollup/Vite import-resolution failure), invisible in dev where an already-populated node_modules masks the gap. N=3 in one week: @dnd-kit, recharts/@radix-ui-react-tabs, the ALL_SLUGS sibling. Severity high. KB § PATTERNS/devops/product-lockfile-and-slug-drift.md.")
    parser.add_argument("--check-dependabot-product-coverage", action="store_true", help="Keeper: .github/dependabot.yml must carry an npm block for every products/<slug>/frontend with a package.json, no block may point at a directory whose package.json no longer exists, and every npm block must carry the 8-entry fleet-major `ignore:` guard (unguarded/partially-guarded is the actual hole). 2026-08-13 incident: igig (live since 2026-08-09), orbity, and products/seed had ZERO Dependabot coverage — nothing was watching those directories. Fix: --refresh-dependabot-coverage. Severity high. KB § PATTERNS/devops/product-lockfile-and-slug-drift.md.")
    parser.add_argument("--check-kb-vector-canonical", action="store_true", help="Keeper: the KB vector cache is an index over the markdown KB, never a content store (orphan rows, stale source_sha). Advisory (warnings, exit 0). Run by embedding-cache-gate.yml.")
    parser.add_argument("--check-workflow-cli-flags-exist", action="store_true", help="Keeper: every `cli.py --<flag>` a .github/workflows run: block invokes must be defined by this parser (derived from its AST). Severity high. KB § PATTERNS/devops/dev-main-ci-gates.md.")
    parser.add_argument("--check-workflow-mcp-requirements-path", action="store_true", help="Keeper: every workflow `pip install -r <file>` must resolve to an existing file from the step's working directory (toolkit requirements: mcp/noctusai/requirements.txt). Severity high. KB § PATTERNS/devops/dev-main-ci-gates.md.")
    parser.add_argument("--check-workflow-actionlint", action="store_true", help="Run actionlint (+shellcheck) over .github/workflows. Binary absent => INCONCLUSIVE (exit 0 locally, never a silent pass); add --actionlint-require (CI) to make absent exit 1. KB § PATTERNS/devops/dev-main-ci-gates.md.")
    parser.add_argument("--actionlint-require", action="store_true", help="With --check-workflow-actionlint: a missing actionlint binary is a failure, not inconclusive.")
    parser.add_argument("--check-workflow-job-timeouts", action="store_true", help="Keeper: every GitHub Actions job (no `uses:`) must declare timeout-minutes <= ceiling (merge-queue drain 360), and every apt/apt-get step a step timeout. 2026-11-05: a hung apt step with no timeout held a merge-queue batch (and 13 queued entries) for 1.5h+. Severity high. KB § PATTERNS/devops/merge-queue.md.")
    parser.add_argument("--check-ci-test-matrix-coverage", action="store_true", help="Keeper: .github/workflows/test.yml's product-backend-tests / product-frontend-tests `matrix: product:` lists must include every product that QUALIFIES (has real test files for that suite) — a missing entry means that product's tests silently never run in CI. 2026-08-13: igig/orbity/seed backend suites + orbity's frontend suite were never collected. Fix: --refresh-ci-matrix-coverage. Severity high. KB § PATTERNS/devops/product-lockfile-and-slug-drift.md.")
    parser.add_argument("--check-seed-test-root-ci-coverage", action="store_true", help="Keeper: every seed/*/backend with pytest files and every seed/*/frontend with vitest specs must have a workflow step that RUNS that suite. Sibling of --check-ci-test-matrix-coverage, whose domain is products/* and so could never see these. 2026-09-09: seed/lib/backend (3637 tests), seed/framework/backend (203) and seed/lib/frontend (375) had NO job at all — the packages every product imports were the only ones ungated. Matches on the RUN command, not on working-directory: seed-typecheck.yml visited seed/lib/frontend for months running only tsc. Severity high. KB § PATTERNS/devops/product-lockfile-and-slug-drift.md.")
    parser.add_argument("--check-model-dump-json-mode", action="store_true", help="Keeper (2026-10-15, orbity live 502): in ACTIVE products' backend/app, a pydantic `.model_dump()` without mode=\"json\" must not flow into a supabase .insert/.update/.upsert or a create_/update_/upsert_/insert_ (and pt-BR criar/atualizar/inserir) write call — UUID/datetime/Decimal fields raise 'Object of type UUID is not JSON serializable'. AST, intra-function data-flow. `--paths` (staged-files idiom) scopes to files touched in this commit and blocks; omitted = full audit with per-product counts. Escape: `# noc-allow: model-dump-json — <reason>`. Severity high. KB § PATTERNS/backend/backend.md § Pydantic → supabase writes.")
    parser.add_argument("--check-raw-waha-client-construction", action="store_true", help="Keeper (line policy v1, D46): a WAHA client is built ONLY by the seed factory noctusai_lib.integrations.whatsapp.get_whatsapp_client — a raw `WahaClient(...)` in seed/** backend or ACTIVE products' backend skips the line policy (fail-closed write refusal). AST, tests + the factory module exempt. `--paths` (staged-files idiom) scopes to files touched in this commit; omitted = full audit. Escape: `# noc-allow: raw-waha-client -- <reason>`. Severity high. KB § CONTEXT/INTEGRATIONS/whatsapp.md § 6a.")
    parser.add_argument("--check-redis-client-via-seam", action="store_true", help="Keeper: every Redis client (redis.Redis/StrictRedis/from_url/ConnectionPool.from_url, aioredis) in seed/** backend and ACTIVE products' backend must be built by noctusai_lib.integrations.redis (the auth seam) — AST, tests/fakeredis exempt. `--paths` (staged-files idiom) scopes to files touched in this commit; omitted = full audit. Severity high. KB § PATTERNS/backend/redis-auth-seam.md.")
    parser.add_argument("--check-not-configured-carries-marker", action="store_true", help="Keeper: every *NotConfigured / *NaoConfigurado exception class in the seed or an active product's backend/app/ must subclass noctusai_lib.primitives.not_configured.IntegrationNotConfigured (directly or via a marked in-scope base) — unmarked, check_stand_in_conformance leg A misreads the fail-closed integration as a stand-in violation (2026-10-10). --paths narrows to the staged products (a staged seed file keeps the fleet). Severity high.")
    parser.add_argument("--check-product-declared-imports", action="store_true", help="Keeper: every RUNTIME third-party import in an active product's backend/app/ — plus IMPLIED deps (fastapi Form/File/UploadFile → python-multipart, pydantic EmailStr → email-validator) — must be declared by that product's requirements.txt or the seed lib/framework pyproject (what the image actually installs). The 2026-10-10 core prod crash-loop: Form/File without python-multipart, invisible to every shared-venv gate. --paths narrows to the staged products. Severity high. KB § PATTERNS/devops/product-lockfile-and-slug-drift.md.")
    parser.add_argument("--check-seed-declared-imports", action="store_true", help="Keeper: every RUNTIME third-party import in seed/*/backend/<pkg>/ must name a distribution declared in THAT package's pyproject.toml. Static — never consults the installed environment, which is the thing that lies. Generalises the 2026-09-09 bcrypt incident: the seed-test CI jobs only catch an undeclared import where a test exercises it; this catches the rest. First run found apscheduler (module-level in noctusai_lib.api.scheduler), starlette (direct in noctusai_seed.app), postgrest + pytest (module-level in noctusai_lib.testing). try/except-ImportError and TYPE_CHECKING imports are exempt by design. Severity high. KB § PATTERNS/devops/product-lockfile-and-slug-drift.md.")
    parser.add_argument("--check-every-test-file-is-gated", action="store_true", help="Keeper (OPEN-WORLD): every tracked test file must sit under an area some workflow actually runs. Sibling of --check-ci-test-matrix-coverage (products) and --check-seed-test-root-ci-coverage (seed), which are closed-world and can only police roots they already know — which is how every gap in this family was found by accident. This one asks the inverse: given every test file git tracks, is there anywhere it could hide? Found dev_team + 14 MCP connectors + codemods + the product-seed template (714 tests) and then seed/framework/frontend (55) that the seed keeper had wrongly written off. Severity high. KB § PATTERNS/devops/product-lockfile-and-slug-drift.md.")
    parser.add_argument("--check-product-guide-cochange", action="store_true", help="Keeper (commit-time, over the STAGED diff): a commit that stages non-test behaviour files of a product with a help-chat knowledge guide (products/<slug>/backend/app/** or frontend/src/**) — or the seed help_chat domain — must also stage that guide (derived from create_help_chat_router(knowledge_path=...) consumers). Escape hatch: a `Guide-Unaffected: <reason>` commit-message trailer (pass the message via --commit-msg-file; wired in scripts/hooks/commit-msg). Severity high. KB § PATTERNS/common/live-state-alignment.md.")
    parser.add_argument("--guide-range", metavar="BASE..TIP", default=None, help="With --check-product-guide-cochange: check each non-merge commit of this range on its own diff + message (CI leg).")
    parser.add_argument("--check-doc-staleness", action="store_true", help="Keeper (CI + pre-push): deterministic doc-staleness gate. With --doc-range BASE..TIP: change-coupling (covered code changed materially, covering docs untouched; ack via `Docs-Reviewed: <doc> — <reason>` trailer). Without: claim checks over every living doc (cited paths exist; 'scaffold only / nothing implemented / NOT applied' vs the code) judged against the shrink-only ratchet mcp/noctusai/tests/doc_staleness_baseline.json, plus age warnings. Severity high. KB § PATTERNS/common/doc-staleness-gate.md.")
    parser.add_argument("--doc-range", metavar="BASE..TIP", default=None, help="With --check-doc-staleness: run the change-coupling leg over this range.")
    parser.add_argument("--doc-staged", action="store_true", help="With --check-doc-staleness: the COMMIT leg -- coupling over the STAGED diff (code a doc covers staged materially without that doc staged). With --commit-msg-file the `Docs-Reviewed:` trailers are honoured (commit-msg hook, blocking); without it (pre-commit) the fix-list is printed as an early heads-up.")
    parser.add_argument("--write-doc-coverage-cache", action="store_true", help="Rebuild .claude/cache/doc-coverage.json ({living doc: covered code globs}) that the PostToolUse hook claude-inject-doc-coverage.py reads at edit time. Honours --worktree-path. KB § PATTERNS/common/doc-staleness-gate.md.")
    parser.add_argument("--doc-baseline", choices=["init", "shrink"], default=None, help="With --check-doc-staleness: rewrite the ratchet (init = first snapshot; shrink = drop fixed entries; never grows).")
    parser.add_argument("--doc-suggest", action="store_true", help="With --check-doc-staleness: print the exact docs to update and the claims that are false.")
    parser.add_argument("--commit-msg-file", default=None, help="With --check-product-guide-cochange / --check-lgpd-entry-removal: path of the commit message file (so the Guide-Unaffected / LGPD-Entry-Removed trailer escape hatch can be read).")
    parser.add_argument("--check-lgpd-entry-removal", action="store_true", help="Keeper (commit-msg stage, over the STAGED LGPD-WARNINGS.md vs HEAD; merge-aware): a commit must not REMOVE an unresolved `- [ ]` entry (identity = the concern+path pair; ticking `- [x]`, in-place edits and additions are fine; changing the concern/path text reads as remove+add). Override: a `LGPD-Entry-Removed: <concern or path prefix> \u2014 <reason>` trailer (read from --commit-msg-file; reason mandatory). With --lgpd-range BASE..TIP it runs the CI leg instead: every commit of the range vs its parent with its OWN message. Severity high. Born from the 2026-10-10 loss of an unresolved entry in a conflict resolution. KB § PATTERNS/common/lgpd-entry-keeper.md.")
    parser.add_argument("--lgpd-range", metavar="BASE..TIP", default=None, help="With --check-lgpd-entry-removal: check each commit of this range against its parent (CI leg).")
    parser.add_argument("--merge-gate-inventory", nargs=3, metavar=("BASE", "OURS", "THEIRS"), default=None, help="3-way merge of gate-alignment-inventory.json (pure: reads the three files, writes ONLY --out). gates = union (a key changed differently on both sides conflicts), decisions = ours + theirs' new entries (renumbered past max on id collision, duplicates dropped), output sorted + byte-stable. Exit 0 clean, 10 conflicted (ours kept in --out), 2 usage/IO error. Shell half: scripts/hooks/merge-gate-inventory.sh (merge driver `gate-inventory`). KB § PATTERNS/common/auto-generated-merge-drivers.md.")
    parser.add_argument("--merge-ledger-render", nargs=4, metavar=("PATH", "BASE", "OURS", "THEIRS"), default=None, help="Merge a GENERATED render (project-history/*/FINDINGS.md, gate-alignment-inventory.md) by regenerating it from its source (ndjson ledger / inventory JSON, recovered from the render blobs). Pure: writes ONLY --out. Exit 0 rendered, 10 not derivable here (caller falls back to the plain 3-way merge), 2 usage/IO error. Shell half: scripts/hooks/merge-ledger-render.sh (merge driver `ledger-render`). KB § PATTERNS/common/auto-generated-merge-drivers.md.")
    parser.add_argument("--merge-lgpd-warnings", nargs=3, metavar=("BASE", "OURS", "THEIRS"), default=None, help="Entry-aware 3-way merge of LGPD-WARNINGS.md (pure: reads the three files, writes ONLY --out). Exit 0 clean, 10 conflicted (markers around just the conflicting block in --out), 2 usage/IO error. The shell half is scripts/hooks/merge-lgpd-warnings.sh (git merge driver `lgpd-warnings`). KB § PATTERNS/common/auto-generated-merge-drivers.md.")
    parser.add_argument("--check-llm-prompt-from-registry", action="store_true", help="Keeper (WARN-first shadow since 2026-11-08, never blocks): every call through the seed LLM seam (chat_completion*, chat_with_tools, run_tool_loop*, analyze_image*, digest.narrative, create_help_chat_router) or a vendor SDK (messages.create, chat.completions.create, responses.create, images.edit, ClaudeSDKClient) NOT fed by noctusai_lib.integrations.prompt_registry, plus prompt-shaped constants and repo .md files loaded as a system prompt. Owner rule: agent prompts come 100%% from the database, never from code. AST-based; shrink-only ratchet baseline mcp/noctusai/tests/llm_prompt_from_registry_baseline.json (only a NEW file or a GROWN count is flagged). `--paths` narrows reporting; --llm-prompt-log files one auto-improvement drift row per flagged file; --llm-prompt-replay lists every site ignoring the baseline (false-alarm research). KB § PATTERNS/ai/prompts-from-registry.md.")
    parser.add_argument("--refresh-llm-prompt-from-registry-baseline", action="store_true", help="Write/SHRINK the --check-llm-prompt-from-registry ratchet baseline (first run records current sites; afterwards min(current, recorded); vanished files drop out; never adds).")
    parser.add_argument("--llm-prompt-log", action="store_true", help="With --check-llm-prompt-from-registry: file one auto-improvement drift row per flagged file (target llm_prompt_not_from_registry:<file>).")
    parser.add_argument("--llm-prompt-replay", action="store_true", help="With --check-llm-prompt-from-registry: research mode, print EVERY site in the tree (ignores the baseline) grouped per product.")
    parser.add_argument("--check-http-call-without-timeout", action="store_true", help="Keeper (ratchet, 2026-11-16): every outbound HTTP call under mcp/noctusai/tools (httpx.Client/AsyncClient/get|post|request, requests.*, urllib.request.urlopen) carries an explicit non-None `timeout=` or goes through tools/noctus/dev/_http.py (connect/read timeouts + TOTAL deadline + one bounded retry + telemetry). AST-based. migrate_product hung 45 min on a CLOSE_WAIT socket. Suppress: `# noc-allow: http-timeout -- <reason>`. Baseline mcp/noctusai/tests/http_timeout_baseline.json (shrink-only). `--paths` narrows reporting. Severity high. KB § PATTERNS/architect/mcp-tool-conventions.md.")
    parser.add_argument("--check-config-sem-tela", action="store_true", help="Keeper (ratchet, WARN-first shadow, 2026-12-10): an owner/admin CONFIGURATION or PERMISSION write endpoint (PUT/POST/PATCH/DELETE with a configuracao|equipe|papeis|permissoes|config path segment or an owner guard, or an owner-only key of a role table like ACESSO_DO_EVENTO) in an awake backend must be called by an awake frontend, else the owner edits it by writing to the prod DB (3x on 2026-12-10). Escape: `# NOC-REMEDIATE[config-sem-tela]: <why>; tracked: <where> -- YYYY-MM-DD`. Baseline mcp/noctusai/tests/config_sem_tela_baseline.json (shrink-only). Severity high. KB § PATTERNS/frontend/product-internal-wiring.md.")
    parser.add_argument("--refresh-config-sem-tela-baseline", action="store_true", help="Shrink-only refresh of the --check-config-sem-tela baseline (first run records the open set; later runs only drop retired entries, never add).")
    parser.add_argument("--check-documento-grava-pela-caixa", action="store_true", help="Keeper (ratchet, 2026-12-16): a social-wiring document is stored only through app/services/documento_caixas.py::guardar (the owner box of its tipo, catalog fontes.CAIXA_DO_TIPO). AST: insert/upsert into a document table or a call into a box store outside the seam. Baseline mcp/noctusai/tests/documento_grava_pela_caixa_baseline.json (shrink-only). Escape: `# NOC-REMEDIATE[documento-caixa]: <why>; tracked: <where> -- YYYY-MM-DD`. `--paths` narrows reporting. Severity high.")
    parser.add_argument("--refresh-documento-grava-pela-caixa-baseline", action="store_true", help="Shrink-only refresh of the --check-documento-grava-pela-caixa baseline (first run records current legacy sites; later runs only lower counts / drop fixed files, never add).")
    parser.add_argument("--refresh-http-timeout-baseline", action="store_true", help="Shrink-only refresh of the --check-http-call-without-timeout baseline (first run records current offenders; later runs only lower counts / drop fixed files, never add).")
    parser.add_argument("--check-migration-number-refs-in-tests", action="store_true", help="Keeper (ratchet, 2026-10-10): an awake product's backend test must not reference a migration by NUMBER (\"217_x.sql\", migrations/217_) — task_branch integrate renumbers colliding migrations, breaking the test. Use noctusai_lib.testing.migrations.migration_path(root, name_suffix). Pre-existing offenders are baselined in mcp/noctusai/tests/migration_number_refs_baseline.json; only a new file or grown count blocks. `--paths` narrows reporting (pre-commit). Severity high. KB § PATTERNS/compliance/testing.md.")
    parser.add_argument("--check-local-pipeline-board", action="store_true", help="Keeper (severity warning, shadow-first): no NEW product-local pipeline board/card layer in an AWAKE product (`mover-etapa` route, `move_card`/`group_into_colunas` call, `<PipelineBoard>`/`<KanbanBoard>` render) — consume the seed funnel organ (`noctusai_lib.domain.pipeline.funnel` + `FunnelBoard`). A file with `NOC-REMEDIATE[pipeline-board-organ]` is exempt; the marker count only shrinks. KB § PATTERNS/common/remediation-markers.md.")
    parser.add_argument("--refresh-pipeline-board-markers-baseline", action="store_true", help="Shrink-only refresh of the --check-local-pipeline-board marker-count baseline (first run records; later runs only lower it).")
    parser.add_argument("--refresh-migration-number-refs-baseline", action="store_true", help="Shrink-only refresh of the --check-migration-number-refs-in-tests baseline (first run records current offenders; later runs only lower counts / drop fixed files, never add).")
    parser.add_argument("--lower-mutation-invalidate-only-baseline", action="store_true", help="Re-derive mcp/noctusai/tests/mutation_invalidate_only_baseline.json DOWNWARD from the tree (min(baseline, current) per file; never raises). Run after migrating mutations to useCacheWriteMutation, and to resolve a baseline merge conflict between parallel slices. KB § PATTERNS/frontend/mutation-cache-writes.md.")
    parser.add_argument("--async-handlers-to-def", metavar="PRODUCT", help="libcst codemod: convert PRODUCT's awaitless `async def` route handlers to plain `def` (threadpooled, no event-loop blocking). DRY-RUN unless --apply. MCP: noctus.dev.async_handlers_to_def. KB § PATTERNS/backend/request-path-latency.md.")
    parser.add_argument("--apply", action="store_true", help="With --async-handlers-to-def, --auto-improvement-propose-resolve-when or --auto-improvement-sweep: write the change (default is a dry-run plan).")
    parser.add_argument("--check-async-handler-sync-db", action="store_true", help="Keeper (2026-10-21): an async def route handler that calls the SYNC supabase client directly (.execute() / .auth.* / .storage ops, not awaited) blocks the event loop for the whole round-trip, so concurrent requests serialize (orbity staircase 985/1524/2081 ms). RATCHET against mcp/noctusai/tests/async_handler_sync_db_baseline.json (per file; may only go down). Fix: plain `def` when the handler awaits nothing, else `await anyio.to_thread.run_sync(...)`. Escape: '# noc-allow: sync-in-async — why' on the async def line. Severity high. KB § PATTERNS/backend/request-path-latency.md.")
    parser.add_argument("--lower-async-handler-sync-db-baseline", action="store_true", help="Lower mcp/noctusai/tests/async_handler_sync_db_baseline.json to min(current, baseline) per file after converting handlers (never raises a count).")
    parser.add_argument("--check-signed-url-ttl", action="store_true", help="Keeper (2026-11-14, security S1): a signed-URL creation (StorageBackend.signed_url / create_signed_url, a `signed_url` def default, a *SIGNED_URL*TTL* constant) whose TTL resolves above 600 s without a `ttl_reason=`/`reason=` kwarg (kwarg name pending confirmation) or `# signed-url-ttl-ok: why`. RATCHET against mcp/noctusai/tests/signed_url_ttl_baseline.json. Severity high. KB § PATTERNS/security/url-hygiene.md.")
    parser.add_argument("--lower-signed-url-ttl-baseline", action="store_true", help="Lower signed_url_ttl_baseline.json to min(current, baseline) per file (never raises a count).")
    parser.add_argument("--check-pii-query-params", action="store_true", help="Keeper (2026-11-14, security S4): a FastAPI route/dependency parameter that is a URL query param (explicit Query() or plain scalar on GET/DELETE) with a PII-like name (email/cpf/cnpj/telefone/phone/celular/whatsapp/rg/endereco/documento/full_name...). RATCHET against mcp/noctusai/tests/pii_query_params_baseline.json. Escape `# pii-query-ok: why` on the param line. Severity high. KB § PATTERNS/security/url-hygiene.md.")
    parser.add_argument("--lower-pii-query-params-baseline", action="store_true", help="Lower pii_query_params_baseline.json to min(current, baseline) per file (never raises a count).")
    parser.add_argument("--lower-form-submit-refusal-baseline", action="store_true", help="Re-derive mcp/noctusai/tests/form_submit_refusal_baseline.json DOWNWARD from the tree (min(baseline, current) per file; never raises). Run after routing a form submit's refusal to the screen (useRecusaDoFormulario), and to resolve a baseline merge conflict between parallel slices. KB § PATTERNS/frontend/silent-refusal.md.")
    parser.add_argument("--check-silent-refusal", action="store_true", help="Keeper (2026-10-24, N=4: F75b F76 F78 F86): a refusal the user never sees — a query's empty branch (rows.length === 0 / isEmpty=) reachable while the query is in ERROR (a failed search read as 'Nenhum … encontrado' + 'Cadastrar novo'), or an upload whose failure nobody observes (mutate with no onError and an unread error, a fire-and-forget onUpload, useUploadDocumento whose erro is never rendered). ts-morph AST scan (mcp/noctusai/node/silent_refusal_scan.mjs) over active products + seed frontends. Fix: QueryErrorState / !q.isError guard; useUploadDocumento + <UploadErro> from @noctusai/lib/upload-refusal. Escape: '// noc-allow: silent-refusal — why'. Severity high. KB § PATTERNS/frontend/silent-refusal.md.")
    parser.add_argument("--check-stale-after-write", action="store_true", help="Keepers (2026-10-24) check_mutation_family_write + check_job_start_without_handoff, one scan: (a) a raw useMutation that setQueryData's a key whose family (reads whose key EXTENDS it, derived from the product's own query keys) it never refreshes — setQueryData is exact, the derived reads stay stale (social-wiring F88); (b) a mutation that starts server-side async work (job/consulta id in its response type, a 202, or an invalidate-only allow saying 'queued/background') without handOffToPolling (@noctusai/lib) — the refetch races the worker and jobPolling never starts (F87). Active products + seed FE. Escapes on the useMutation line: 'noc-allow: exact-write — why' / 'noc-allow: no-job-handoff — why'. Severity high. KB § PATTERNS/frontend/mutation-cache-writes.md.")
    parser.add_argument("--check-module-page-status-rows", action="store_true", help="Keeper (WARN-first, W1-6): every page key a module declares (BE PageSpec / FE defineModule) has a status_pagina row seeded by the mounting product's migrations; a missing row hides the nav item silently. Ratchet baseline mcp/noctusai/tests/module_page_status_rows_baseline.json; phase W9 flips it to blocking. Escape: '# noc-allow: module-page-status-row — why'. KB § PATTERNS/frontend/status-pagina-dev-visibility.md.")
    parser.add_argument("--lower-module-page-status-rows-baseline", action="store_true", help="Re-derive mcp/noctusai/tests/module_page_status_rows_baseline.json DOWNWARD from the tree (never adds).")
    parser.add_argument("--check-stage-list-not-in-code", action="store_true", help="Keeper (WARN-first, W1-6): a funnel stage list is a market CrmPreset, not a literal in code (StageDefault(/LeadStage( call or a literal stage tuple outside a market crm_preset.py / the seed preset mechanism). Per-file ratchet mcp/noctusai/tests/stage_list_not_in_code_baseline.json; phase W9 flips it to blocking. Escape: '# noc-allow: stage-list — why'. Roadmap crm-cms-erp-vertical-seeds ADR-2.")
    parser.add_argument("--lower-stage-list-not-in-code-baseline", action="store_true", help="Re-derive mcp/noctusai/tests/stage_list_not_in_code_baseline.json DOWNWARD from the tree (never raises an entry).")
    parser.add_argument("--check-mutation-invalidate-only", action="store_true", help="Keeper (2026-10-21): a TanStack useMutation({...}) that neither draws its change (onMutate) nor writes the server's answer (setQueryData) makes the screen wait for write + refetch (orbity lead note ~2 s late). RATCHET against mcp/noctusai/tests/mutation_invalidate_only_baseline.json (per file; may only go down, a lowered count must lower the baseline). Fix: useCacheWriteMutation from @noctusai/lib/cache-writes. Escape: '// noc-allow: invalidate-only — why' on the useMutation line. Severity high. KB § PATTERNS/frontend/mutation-cache-writes.md.")
    parser.add_argument("--check-agent-prompt-text-in-code", action="store_true", help="Keeper (Julia v2 D3): prompt text — ToolSpec(description=...), SectionInput(conteudo=...), *_SYSTEM = ..., long UPPER_CASE string constants — must not live in products/agents/backend/app/{channels,studio,runtime} (+ routers/channels_router.py): every string a model reads is an agents DB row. RATCHET against products/agents/backend/prompt-text-baseline.json (per file; a file may carry fewer literals, never more, and a lowered count must lower the baseline). Escape: '# noc-allow: prompt-text-in-code — why'. Severity high. KB § PATTERNS/backend/backend.md.")
    parser.add_argument("--check-llm-usage-context-entry", action="store_true", help="Keeper: a metered LLM call (chat_with_tools/chat_completion*/run_tool_loop) in products/<slug>/backend/app whose file has no llm_usage_context scope records ai_usage.agent_key NULL (per-agent/per-session cost lost). Allowlist with reasons in compliance.py. Severity warning. KB § PATTERNS/backend/llm-usage.md.")
    parser.add_argument("--check-upload-route-body-override", action="store_true", help="Keeper: every UploadFile-declaring route under products/<slug>/backend/app/ (any annotation shape — UploadFile, list[UploadFile]/List[UploadFile], UploadFile | None, Optional[UploadFile], Annotated[UploadFile, File(...)]) must have a matching entry in that product's max_body_path_overrides map — a real byte ceiling, or the explicit noctusai_lib.api.middleware.KEEP_DEFAULT_MAX_BODY opt-out. A forgotten entry silently caps the route at the 1 MB webhook-DoS default and 413s in production on any realistically-sized upload, before the handler that would have accepted it ever runs. 2026-08-31: only social-wiring had ANY entries (and was missing 3 of its own routes); erp-imobiliario/igig/adconnect/therapy-platform had zero. STATIC backstop for the exhaustive runtime refusal in create_product_app / noctusai_seed.upload_route_overrides — see that module's docstring for this keeper's narrower static-resolution scope. No auto-fix (the ceiling is a per-route judgment call). Severity high. KB § PATTERNS/backend/upload-route-body-override-derivation.md.")
    parser.add_argument("--check-stand-in-conformance", action="store_true", help="Keeper: a test double (mock/wrapper) must satisfy the same CONTRACT as the real thing it replaces. Built against THREE same-day production failures (2026-09-22) where a stand-in was more permissive than the real thing, so the suite stayed green while production could not work: `imovel_dados` (MockSupabaseClient accepted a `datetime.date` write payload httpx's stdlib JSON encoder refuses — fixed by `_validate_json_serializable`, leg B(iii) pins the call stays wired), `_SchemaPinnedAdminClient` (a `__slots__` wrapper missing `__weakref__` broke every `WeakKeyDictionary`-keyed cache the moment it ran against real dependency resolution — CI green, predeploy_check clean; leg A resolves each product's OWN FastAPI dependency graph against a REAL client object built with dummy JWT-shaped credentials, construction-only, never a live request, and leg B(i)/B(ii) assert the resolved objects stay weak-referenceable and identity-stable for the two accessor names — `get_admin_client`/`get_scoped_admin_client` — whose own docstrings promise it), and `atendimento_contrato_versoes` (a cross-column CHECK `CheckManifest`'s single-column shape cannot express, silently unenforced — leg B(iv) inventories migration-declared cross-column CHECKs against `ConditionalPresenceManifest` coverage; an unlisted one is a finding). NEVER a false green: a product whose dependency graph can't be resolved (missing venv, import failure, timeout) reports `inconclusive`, never `ok` — mirrors `noctus.dev.gate_sweep`'s posture. Scoped to `ativo=true` products (`_active_product_dirs`) for CI speed; legs A/B(i)/B(ii) run one short subprocess PER ACTIVE product in parallel. Leg B(iv) is DELIBERATELY advisory: the fleet-wide migration scan correctly surfaces a substantial number of PRE-EXISTING cross-column CHECK constraints unrelated to this fix that nobody has reviewed yet — an unreviewed backlog, not a broken detector; escape hatch for a reviewed one: `_KNOWN_UNENFORCEABLE_CROSS_COLUMN_CHECKS` in `tools/noctus/dev/stand_in_conformance.py`. KB: see that module's docstring for the full account (no KB doc yet — new detector).")
    parser.add_argument("--check-piped-exit-code-pattern", action="store_true", help="Keeper: verdict-channel-integrity — flags `$?` read off a PIPELINE (reads the LAST stage's exit status, not the judged command's), a pipe into tail/head/grep/sed/awk/cat used directly as an if/&&/|| condition, and either shape with no effective pipefail backing it (severity escalates to high — the verdict is DEFINITELY wrong, not merely fragile; void for a plain bash-shell GitHub Actions run: step, which defaults to pipefail). Scans every .sh file, the extensionless scripts/hooks/ entrypoints, and .github/workflows/*.yml run: steps — excludes .claude/worktrees/** and archive/** (each linked worktree is a full checkout; an unscoped walk over-counted the same 16 real sites ~7x, 2026-09-20). Two real 2026-09-17 incidents: `if git merge ... | tail -1; then` read tail's status on a clean merge; `npx tsc --noEmit | tail -5 && echo \"rc=$?\"` printed tail's $?, not tsc's. `--paths` (staged-files idiom, same as --check-storage-bucket-public) scopes to files touched in this commit; every real finding on this tree today is `warning`, so pre-commit wires this non-blocking. Opt-out: `# noctusai-keeper: allow-piped-exit-code`. KB § PATTERNS/common/methodology-execution-discipline.md § 6.")
    parser.add_argument("--check-ledger-drain-after-settle", action="store_true", help="Keeper (pre-push HARD-BLOCK): every append-only project-history ledger written during a task_branch run must have a stage that SHIPS it — the drain leg must exist in BOTH the integrate and cleanup result paths AND run AFTER cache_settle. Closes the 4+-incident stranded-ledger-row recurrence. Severity high. KB § PATTERNS/common/self-branching-mode.md.")
    parser.add_argument("--check-engineer-slice-scored", action="store_true", help="Backstop for the task_branch integrate slice-score gate: landed engineer slices (branch-tree pointer) with no slice-scores.ndjson row. Blocks only on this session's own pointers. KB § CONTEXT/PATTERNS/common/dispatch-token-log.md.")
    parser.add_argument("--check-guard-hooks-registered", action="store_true", help="Every scripts/hooks/claude-guard-*.py must be referenced by a hook entry in .claude/settings.json (unregistered guard = silent no-op).")
    parser.add_argument("--check-stale-branch-pointers", action="store_true", help="Safety net (pre-push) behind the task_branch pointer lifecycle: on_going/integrated-worktree-live pointers whose branch landed on origin/dev and whose worktree is gone. A provably landed pointer is HEALED to shipped (not reported); a failed heal blocks only on pointers owned by this session (CLAUDE_CODE_SESSION_ID), others are warnings. KB § CONTEXT/PATTERNS/architect/branch-tree-tracking.md §3.")
    parser.add_argument("--ensure-branch-pointer", metavar="BRANCH", help="Pre-push construction leg of the branch-tree mirror keeper: write (no pointer) or refresh (>24h behind the tip, terminal status, unresolvable commit) the pointer of BRANCH through the branch_pointer writer; a fresh pointer is a no-op. Exit 1, naming why, when the pointer cannot be written - the keeper then blocks. Judges the tree of --worktree-path. KB § CONTEXT/PATTERNS/architect/branch-tree-tracking.md §5.")
    parser.add_argument("--check-branch-tree-mirror", metavar="BRANCH", nargs="?", const="__all__", help="Keeper (pre-push HARD-BLOCK): for the given branch (or all non-terminal branches when omitted) verify the branch-tree mirror — pointer exists + non-stale + git↔claude mirror intact + valid status + no shipped-but-ahead contradiction. Severity high. KB § CONTEXT/PATTERNS/architect/branch-tree-tracking.md §5.")
    parser.add_argument("--check-dangling-remote-branches", action="store_true", help="Keeper: flag origin/* branches with unique content older than 7 days. Squash-aware (git-cherry + subject-on-dev). Advisory-only (severity warning); never a commit-blocker. Surfaces in review + session-end sweep. KB § CONTEXT/PATTERNS/common/learn-before-archive.md.")
    parser.add_argument("--check-keeper-delta", action="store_true", help="Gate: run ONLY the compliance.py keepers this branch added/changed (AST diff vs the merge-base of --keeper-delta-base-ref, plus keepers calling a changed helper) over every active product, and fail on any high/critical fingerprint not in tests/compliance_baseline.json. The seconds-scale slice of TestSeedCompliance::test_all_products_compliant that an integrate budget can fit. tools/noctus/dev/keeper_delta.py.")
    parser.add_argument("--keeper-delta-base-ref", default="origin/dev", help="With --check-keeper-delta: the ref the branch diff is measured against (default origin/dev).")
    parser.add_argument("--check-eight-way-sync", action="store_true", help="Keeper: the 8-way methodology surface sync (CLAUDE.md / MEMORY.md / .claude/agents/ / KB / CONTEXTUALIZE.md / .claude/skills/ / .claude/commands/ / .claude/cache/). Composition gate — re-runs kb_sync + contextualize + agent_kb + skills_listed + commands_listed + memory_md_index + all_cache_freshness sub-keepers. Severity high. KB § PATTERNS/common/eight-way-sync.md.")
    parser.add_argument("--check-seven-way-sync", action="store_true", help="DEPRECATED: back-compat alias for --check-eight-way-sync. Prints a one-line deprecation warning and dispatches to the new flag. Target removal: ~1 cycle.")
    parser.add_argument("--check-six-way-sync", action="store_true", help="DEPRECATED: back-compat alias for --check-eight-way-sync (two promotions back). Will be removed once external callers migrate.")
    parser.add_argument("--check-all-cache-freshness", action="store_true", help="Keeper: composes the 8 per-cache freshness keepers (keeper-patterns / agent-context / auto-improvement / code-embeddings / noc-graph / kb-embeddings / corpus-embeddings / memory-embeddings) into one named gate — the 8th methodology surface (.claude/cache/, live agent read path). Severity per-sub-keeper. KB § PATTERNS/common/eight-way-sync.md.")
    parser.add_argument("--settle-structural-caches", action="store_true", help="Heal-on-contact: refresh any STALE zero-OpenAI STRUCTURAL cache (keeper-patterns / agent-context / auto-improvement / noc-graph) — only-stale + source_sha-guarded (no-op when fresh). Closes the post-merge-FF / out-of-commit-append / Tier-1-cross-tree staleness gaps no event-hook can catch. Embedding caches untouched (OpenAI cost). KB § PATTERNS/common/cache-auto-freshness.md.")
    parser.add_argument("--check-skills-listed-in-router", action="store_true", help="Keeper sub-leg of check_eight_way_sync: every .claude/skills/<name>/ MUST be referenced in CLAUDE.md §2 'Procedure skills' line; every skill named in CLAUDE.md MUST exist on disk. Severity high.")
    parser.add_argument("--check-commands-listed-in-router", action="store_true", help="Keeper sub-leg of check_eight_way_sync: every .claude/commands/<name>.md MUST be referenced in CLAUDE.md §2 'Slash commands' line; every command named in CLAUDE.md MUST exist on disk. Severity high.")
    parser.add_argument("--refresh-kb-embeddings", action="store_true", help="Re-populate the local KB embeddings cache (.claude/cache/kb-embeddings.sqlite) from KNOWLEDGE-BASE/**/*.md. Embeds via OpenAI text-embedding-3-small through noctusai_lib.integrations.llm (no new external dep). ADDITIVE discovery layer — does not replace owns_kb / INDEX.md / grep. KB § PATTERNS/common/kb-vector-search.md.")
    parser.add_argument("--refresh-memory-embeddings", action="store_true", help="Re-populate the local memory-embeddings cache (.claude/cache/memory-embeddings.sqlite) from the out-of-repo agent memory dir (`~/.claude/projects/<workspace>/memory/`). Per-file source_sha skip. KB § PATTERNS/common/memory-embeddings.md.")
    parser.add_argument("--memory-search", metavar="QUERY", help="Semantic search over agent memory. Returns top-K chunks by cosine similarity. Pair --top-k N.")
    parser.add_argument("--refresh-corpus-embeddings", action="store_true", help="Re-populate the local corpus-embeddings cache (.claude/cache/corpus-embeddings.sqlite) from CHANGELOG.md + templates/ + .claude/agents/*.md FULL body + .claude/skills/**/SKILL.md + PROJECT-HISTORY.md. KB § PATTERNS/common/corpus-embeddings.md.")
    parser.add_argument("--corpus-search", metavar="QUERY", help="Semantic search over the in-repo corpus (heterogeneous; pair --source-type to scope to changelog/template/agent/skill/history).")
    parser.add_argument("--source-type", metavar="TYPE", help="With --corpus-search: scope to one source type (changelog/template/agent/skill/history).")
    parser.add_argument("--check-memory-embeddings-cache-freshness", action="store_true", help="Keeper: memory-embeddings cache source_sha matches the on-disk memory dir. KB § PATTERNS/common/memory-embeddings.md.")
    parser.add_argument("--check-corpus-embeddings-cache-freshness", action="store_true", help="Keeper: corpus-embeddings cache source_sha matches the in-repo corpus files. KB § PATTERNS/common/corpus-embeddings.md.")
    parser.add_argument("--kb-search", metavar="QUERY", help="Semantic search over the KB — embeds the query, returns top-K KB chunks by cosine similarity. Use for fuzzy-intent queries where exact terminology is unknown. For named patterns, use grep + INDEX.md.")
    parser.add_argument("--top-k", type=int, default=5, help="Number of results to return for --kb-search (default 5).")
    parser.add_argument("--check-kb-embeddings-cache-freshness", action="store_true", help="Keeper: KB embeddings cache should mirror each KB doc's sha256. Severity WARNING (not high) — vector search is advisory; stale cache degrades discovery but never breaks correctness. Auto-refresh in pre-commit on KB doc change.")
    parser.add_argument("--refresh-code-embeddings", action="store_true", help="Re-populate the local code embeddings cache (.claude/cache/code-embeddings.sqlite) from the tracked source roots (mcp/, noctusai_lib/, products/seed/). Python files chunked at module-level FunctionDef/AsyncFunctionDef/ClassDef via stdlib ast; TS/TSX one chunk per file. ADDITIVE discovery layer — does not replace grep / scan_recurrence. KB § CONTEXT/PATTERNS/common/code-embeddings.md.")
    parser.add_argument("--refresh-noc-graph", action="store_true", help="Rebuild the noc-graph cache (.claude/cache/noc-graph.sqlite) — the 8th keeper-mirror cache. Aggregates code (AST) + KB + harness (.claude/agents+skills+commands) + landscape (CLAUDE.md+CLAUDE/+CONTEXTUALIZE.md) + memory + cli flags + auto-improvement events into a structured graph. Per-aggregate-source-sha skip when in-sync. Also re-derives .noc-graph/{graph.json,graph.html,REPORT.md}. KB § PATTERNS/architect/noc-graph.md.")
    parser.add_argument("--check-noc-graph-cache-freshness", action="store_true", help="Keeper: noc-graph cache aggregate_source_sha matches the live aggregate over (code corpus + KB + harness + landscape + memory + cli + history). KB § PATTERNS/architect/noc-graph.md.")
    parser.add_argument("--check-graph-extractor-corpus-sanity", action="store_true", help="Keeper (warning severity): light corpus floor-checks on the noc-graph cache content — node/edge kind floors that catch a buggy extractor producing a fresh-but-wrong cache. Paired with test_graph_extractor_correctness.py (full regression). KB § PATTERNS/common/extractor-correctness-vs-mirror.md.")
    parser.add_argument("--check-cache-uses-locking-helper", action="store_true", help="Keeper (high severity): every SQLite cache connection must route through cache_backend.apply_locking_pragmas (WAL + busy_timeout), not a raw inline `PRAGMA journal_mode=WAL`. Guards the writer-contention regression fixed 2026-05-30. KB § PATTERNS/common/cache-locking-discipline.md.")
    parser.add_argument("--check-embed-funnel-self-configures", action="store_true", help="Keeper (high severity): every direct generate_embedding() call in tools/ must self-configure the LLM (ensure_llm_configured) in the same funnel — the live MCP server never calls configure_llm() at startup. Guards the recurring 'LLM not configured' embed-funnel drift (patched reactively for embed_sync 2026-05-30 + embed_text 2026-05-31). KB § PATTERNS/common/funnel-self-satisfies-preconditions.md.")
    parser.add_argument("--code-search", metavar="QUERY", help="Semantic search over the code corpus — embeds the query, returns top-K matching code symbols by cosine similarity. Use for fuzzy-intent queries ('find helpers that extract a phone number') where exact identifiers are unknown.")
    parser.add_argument("--check-code-embeddings-cache-freshness", action="store_true", help="Keeper: code embeddings cache should mirror each source file's sha256. Severity WARNING (advisory layer). Auto-refresh in pre-commit on staged .py/.ts/.tsx change.")
    parser.add_argument("--kb-ratify", metavar="REASON", help="Snapshot the current kb_validate_owns_kb findings as approved-canonical baseline. REQUIRED reason explains why (future-us reads it). Persists durably to project-history/kb-baselines/. KB § CONTEXT/PATTERNS/common/vector-baseline.md.")
    parser.add_argument("--kb-baseline-diff", metavar="AGAINST", nargs="?", const="latest", help="Compare current owns_kb validation against a ratified baseline (default: latest). Shows new_findings + resolved_findings + corpus-drift flag — the signal-vs-noise differentiator.")
    parser.add_argument("--kb-baseline-list", action="store_true", help="Chronological summary of every ratified baseline — id, ratified_at, reason, finding_count.")
    parser.add_argument("--check-kb-semantic-drift", action="store_true", help="Keeper: surfaces when live owns_kb validation diverges from latest ratified baseline by > threshold. Severity WARNING. Suggests ratification when no baseline exists yet.")
    parser.add_argument("--code-ratify", metavar="REASON", help="Snapshot the current code_recurrence_scan output as approved-canonical baseline. REQUIRED reason explains why. Persists durably to project-history/code-baselines/. Sister of --kb-ratify.")
    parser.add_argument("--code-baseline-diff", metavar="AGAINST", nargs="?", const="latest", help="Compare current code recurrence matches against a ratified baseline (default: latest). Shows new_matches + resolved_matches + corpus-drift flag.")
    parser.add_argument("--code-baseline-list", action="store_true", help="Chronological summary of every ratified code-recurrence baseline.")
    parser.add_argument("--check-code-recurrence-drift", action="store_true", help="Keeper: surfaces when live code recurrence scan diverges from latest ratified baseline by > threshold. Severity WARNING.")
    parser.add_argument("--scan-outlined", action="store_true", help="Audit: scan the WHOLE platform (products/seed/mcp/scripts/noctusai_lib) for files the AST/outline tooling cannot read. Read-only — surfaces the un-outline-able pattern so it can be fixed. MCP-exposed as noctus.dev.scan_outlined.")
    parser.add_argument("--scan-remediation-markers", action="store_true", help="Batch-sweep + triage the NOC-REMEDIATE deferral markers (KB § PATTERNS/remediation-markers.md): parse class + age, group by class, flag malformed (no class/date) + FORBIDDEN on-`except` markers, surface classes at N≥3 (promote to project/seed lift). MCP-exposed as noctus.dev.scan_remediation_markers; exit 1 on defects. Pass --worktree-path to scan an isolated worktree.")
    parser.add_argument("--scan-live-state-claims", action="store_true", help="Advisory scan: resolve live-state claims (org ids, emails, prod SHAs) in auto-memory / 02-LANDSCAPE / product READMEs+guides against the live source (Supabase organizations + noctus_users, origin/prod). Exit 1 on any mismatch. MCP-exposed as noctus.dev.scan_live_state_claims. KB § PATTERNS/common/live-state-alignment.md.")
    parser.add_argument("--scan-wiring", metavar="PRODUCT", help="Static wiring-check for ONE product (the product-internal-wiring rule, legs 2/4/5). Scans products/<PRODUCT>/frontend + /backend for: (A) FE api.<method>('<path>') calls with no matching backend route (404 class); (B) selecting `name` on a nome-table (plans/products/organizations — the 500 class); (C) Promise.all([bare fetches]) under one shared try/catch (all-zeros class). Route-exists != wired. MCP-exposed as noctus.dev.scan_wiring; pass --worktree-path to scan an isolated worktree.")
    parser.add_argument("--min-count", type=int, default=None, help="Override min_count threshold for any --scan-* (default varies per scan).")
    parser.add_argument("--review", action="store_true", help="Observation-only review. Default: return issues + prompt for the in-session agent. --headless fires OpenAI gpt-4o-mini. --evaluate writes both paths side-by-side to proposals/evaluations/. NEVER modifies code.")
    parser.add_argument("--headless", action="store_true", help="With --review: author proposals via OpenAI (no in-session agent required).")
    parser.add_argument("--evaluate", action="store_true", help="With --review: write OpenAI proposals to proposals/evaluations/ for side-by-side comparison with agent-authored versions.")
    parser.add_argument("--model", default="gpt-4o-mini", help="OpenAI model for --headless / --evaluate. Default: gpt-4o-mini.")
    parser.add_argument("--analyze", action="store_true", help="Run all analyzers")
    parser.add_argument("--discover", action="store_true", help="AI-powered discovery")
    parser.add_argument("--metrics", action="store_true", help="Code metrics")
    parser.add_argument("--sync-prompts", action="store_true", help="Sync all MASTER-PROMPTs")
    parser.add_argument("--test", action="store_true", help="Run all backend tests")
    # `--build` is defined above (parallel + scoped version supersedes the
    # legacy sequential build-all wrapper).
    parser.add_argument("--proposals", action="store_true", help="List proposals")
    parser.add_argument("--verify-kb-sync", action="store_true", help="Verify CLAUDE.md pointers + KB INDEX.md are in sync")
    # ── Absorbed-script flags (scripts-mcp-absorption: every former
    # scripts/*.sh|*.py is now a noctus.dev.* tool; these flags are the
    # muscle-memory CLI surface + the pre-commit thin-dispatcher entry). ──
    parser.add_argument("--mole", metavar="MODE", choices=["scan", "sweep"], help="Storage-hygiene mole (absorbed scripts/mole.sh). MODE=scan|sweep. Pair --force for a destructive sweep. MCP: noctus.dev.mole.")
    parser.add_argument("--update-kb-counts", action="store_true", help="Regenerate KB derived count blocks (absorbed scripts/update-kb-counts.py). Pair --check for drift-only (exit 1 on drift). MCP: noctus.dev.kb_sync.")
    parser.add_argument("--render-kb-counts", metavar="REPO_REL_PATH", help="Regenerate REPO_REL_PATH's kb-counts blocks from the tree and write the result to --out. Touches NO tracked file (the pure sibling of --update-kb-counts). Pair --source FILE to rewrite that file's content instead of the working-tree copy — this is how the merge driver scripts/hooks/merge-kb-counts.sh regenerates counts inside git's merge result (%%A) without mutating the working tree, which is what used to make `git rebase` unfinishable. KB § PATTERNS/common/auto-generated-merge-drivers.md.")
    parser.add_argument("--source", metavar="FILE", help="Content source for --render-kb-counts (default: the target path itself).")
    parser.add_argument("--out", metavar="FILE", help="Destination for --render-kb-counts. Required: the render goes to a file, never stdout, so the CLI banner (and any future stdout logging) cannot corrupt a doc via the merge driver.")
    parser.add_argument("--check", action="store_true", help="Drift-check mode for --update-kb-counts / --render-project-history / --gen-promotions-index / --propagate (report only, exit 1 on drift; no write).")
    parser.add_argument("--force", action="store_true", help="Authorize the destructive path for --mole sweep / --archive-clean / --cleanup-stale-worktrees (default = dry-run/report).")
    parser.add_argument("--sync-seed-template", action="store_true", help="Sync products/seed → templates/product-seed (absorbed scripts/sync-seed-template.sh). Pair --dry for preview. MCP: noctus.dev.sync_seed_template.")
    parser.add_argument("--check-seed-template-sync", action="store_true", help="Keeper: templates/product-seed/ must equal products/seed/ rendered by the sync (copy + placeholders), EXCEPT the declared divergences in templates/product-seed-divergences.json — whose content is exempt but whose template file must still exist (and still name a seed file). Today: the template's 001/003 migrations are idempotent (migration_replay applies new files twice) while the seed's are applied, therefore immutable. Severity high. KB § PATTERNS/backend/migration-chain-replay.md.")
    parser.add_argument("--dry", action="store_true", help="Preview mode for --sync-seed-template / --propagate (no write).")
    parser.add_argument("--stamp-seed-version", action="store_true", help="Stamp short SHA + /VERSION SemVer into seed _version_static.py. MCP: noctus.dev.stamp_seed_version.")
    parser.add_argument("--check-version-bump", action="store_true", help="Gate MAJOR-bump authorization: refuse working-tree VERSION whose MAJOR exceeds HEAD's unless .major-bump-authorized marker exists. Autonomous PATCH/MINOR pass. KB § PATTERNS/common/versioning.md. MCP: noctus.dev.version_guard.")
    parser.add_argument("--render-project-history", action="store_true", help="Render project-history/ledger.ndjson → PROJECT-HISTORY.md (absorbed scripts/render-project-history.py). Pair --check for drift gate. MCP: noctus.dev.render_project_history.")
    parser.add_argument("--check-project-history-staged", action="store_true", help="Pre-commit gate: a commit staging project-history/ledger.ndjson must stage the PROJECT-HISTORY.md rendered from that staged ledger (exit 1 + the fix command on drift).")
    parser.add_argument("--backfill-project-history", action="store_true", help="Stamp historical ledger rows from archive/ (absorbed scripts/backfill-project-history.py). Pair --dry. MCP: noctus.dev.backfill_project_history.")
    parser.add_argument("--gen-promotions-index", action="store_true", help="Regenerate a seed-workspace's derived PROMOTIONS.md (absorbed scripts/gen-promotions-index.py). Pair --check for the drift gate. MCP: noctus.dev.gen_promotions_index.")
    parser.add_argument("--archive-clean", action="store_true", help="Keep today+yesterday archive folders, classify D-2+ stale (absorbed scripts/archive-clean.sh). USER-INVOKED; pair --force to delete. MCP: noctus.dev.archive_clean.")
    parser.add_argument("--check-disk-usage", action="store_true", help="Disk-pressure monitor 70/80/90 bands (absorbed scripts/disk-usage-monitor.sh). MCP: noctus.dev.check_disk_usage.")
    parser.add_argument("--check-framework-deps", action="store_true", help="Audit product frontend package.json framework-dep parity (absorbed scripts/check-framework-deps.py). MCP: noctus.dev.check_framework_deps.")
    parser.add_argument("--scrub-worktree-dotenvs", action="store_true", help="Replace every worktree .env that is still a SYMLINK to the primary .env (its production secrets) with the scrubbed file (VITE_* + non-secret keys). Run by the SessionStart sweep.")
    parser.add_argument("--cleanup-stale-worktrees", action="store_true", help="Remove worktrees merged to origin/main (absorbed scripts/cleanup-stale-worktrees.sh). Dry-run unless --force. MCP: noctus.dev.cleanup_stale_worktrees.")
    parser.add_argument("--harness-status", action="store_true", help="Print ONE JSON object (schema noc.harness_status/v1) for the noc-harness Claude Code mod: session tree/branch/dirty, dev drift, reminders; --hs-full adds caches/auto-improvement/pointers/worktrees/dispatcher. Never fetches; exit 0 even when sections fail (see `errors`). MCP: noctus.dev.harness_status.")
    parser.add_argument("--hs-full", action="store_true", help="With --harness-status: full mode (slower, ~60s cadence).")
    parser.add_argument("--hs-cwd", metavar="PATH", default=None, help="With --harness-status: the session cwd to evaluate (default: cwd).")
    parser.add_argument("--harness-panel", metavar="NAME", default=None, help="Print ONE JSON object (schema noc.harness_panel/v1) for a noc-harness mod panel: vectors|baselines|codify|gates. Unknown name -> exit 1. MCP: noctus.dev.harness_panel.")
    parser.add_argument("--harness-claim-worktree", action="store_true", help="Read {\"session_id\", \"worktree\"} (claim) or {\"session_id\", \"release\": true} on stdin; the primary-write guard REDIRECTS that session's primary-checkout Edit/Write into the claimed worktree. Exit 1 on error. MCP: noctus.dev.harness_claim_worktree.")
    parser.add_argument("--harness-route", action="store_true", help="Read {\"prompt\": str} on stdin; print noc.harness_route/v1 (relevant MEMORY-<topic>.md files via semantic memory search). Exit 0 even on provider errors (see `errors`). MCP: noctus.dev.harness_route.")
    parser.add_argument("--harness-event", action="store_true", help="Read ONE JSON event object on stdin ({kind,target,summary,detail?,session_id?,source}) and record it as an s1 auto-improvement entry. Exit 1 on error. MCP: noctus.dev.harness_event.")
    parser.add_argument("--tmp-cleanup", action="store_true", help="Sweep retired engineer-dispatch patch artifacts from /tmp (patch-id-on-dev OR aged-out OR malformed). DRY-RUN unless --force. MCP: noctus.dev.tmp_cleanup.")
    parser.add_argument("--tmp-cleanup-max-age-days", type=int, default=14, help="With --tmp-cleanup: age threshold beyond which unmatched patches are retired (default 14).")
    parser.add_argument("--cache-pull", action="store_true", help="Pull remote prod pgvector cache → local SQLite (inverse of cache_deploy_mirror). Bootstrap a fresh-clone / new-machine without paying ~30 min OpenAI re-embed. Pair --cache-pull-only to scope. MCP: noctus.dev.cache_pull. KB § PATTERNS/common/cache-portable-architecture.md.")
    parser.add_argument("--cache-pull-only", metavar="NAMES", help="With --cache-pull: comma-separated subset (e.g. 'kb-embeddings,code-embeddings'). Default = all.")
    parser.add_argument("--check-merge-loss", action="store_true", help="Merge-loss detector (SHADOW: always exit 0). For the merge in progress (MERGE_HEAD; result = the index) or --merge-sha SHA, lists every non-trivial line one side ADDED vs the merge-base that is MISSING from the result (unless the other side removed that base region). Appends a row to merge-loss-detector.ndjson and files an auto-improvement finding on a drop; --no-log makes it a pure read. Wired into scripts/hooks/pre-commit (MERGE_HEAD) and the merge-queue workflow. MCP: noctus.dev.merge_loss_check. KB § PATTERNS/common/auto-generated-merge-drivers.md.")
    parser.add_argument("--merge-sha", metavar="SHA", default=None, help="With --check-merge-loss: a merge commit to judge instead of the merge in progress.")
    parser.add_argument("--no-log", action="store_true", help="With --check-merge-loss: do not write the telemetry row / finding (pure read).")
    parser.add_argument("--check-merge-debt", action="store_true", help="Unmerged-to-origin/main backlog monitor (absorbed scripts/merge-debt-monitor.sh, read-only). MCP: noctus.dev.check_merge_debt.")
    parser.add_argument("--propagate", metavar="TARGET", choices=["composes", "dockerfiles", "both"], nargs="?", const="both", help="Containerization codegen from products/seed/ (absorbed scripts/propagate-{composes,dockerfiles}.sh). Pair --check (drift gate) or --dry. MCP: noctus.dev.propagate.")
    parser.add_argument("--render-organ-consumers", action="store_true", help="Check EVERY active product's committed organ migration render against its seed organ generator (exit 1 on drift, lists the drifted consumers); pair --write to re-render them. The derived-artifact check for a seed organ generator change (pre-commit runs it when an organ generator is staged). MCP: noctus.dev.render_organ_migration all_consumers=True. KB § PATTERNS/architect/vertical-seed.md.")
    parser.add_argument("--smoke-fleet", action="store_true", help="Post-fleet-up /api/health smoke (absorbed scripts/smoke-fleet.sh). Exit 0 healthy / 1 degraded. MCP: noctus.dev.smoke_fleet.")
    parser.add_argument("--predeploy-check", metavar="PRODUCT", help="Pre-deploy gate for a product: framework-dep parity + frontend build + backend pytest; classify failures, auto-fix the framework-dep class (with --fix), report+learn unknowns. Exit 0 ready / 1 not-ready, where status distinguishes 'blocked' (a real failure) from 'inconclusive' (the harness could not measure — e.g. pytest died at collection because the interpreter lacks a dep the product DECLARES; that is a verdict on the setup, not the code). MCP: noctus.dev.predeploy_check.")
    parser.add_argument("--fix", action="store_true", help="With --predeploy-check: auto-fix the safe (framework-dep) failure class in-process. With --check-framework-deps: borrow real version ranges from the seed's own package.json(s)/donor product; never writes \"*\".")
    parser.add_argument("--deploy-pull", action="store_true", help="Run the §2a safe-pull drill on the deploy target over SSH (inspect→decide→backup→ff-only→verify). DRY-RUN unless --deploy-confirm; refuses non-FF / deploy-local overlap; never emits reset/checkout/clean/push. MCP: noctus.dev.deploy_pull.")
    parser.add_argument("--deploy-confirm", action="store_true", help="With --deploy-pull: actually perform the ff-only merge (a production action). Without it, plan/dry-run only.")
    parser.add_argument("--deploy-target", default="origin/prod", help="With --deploy-pull: the ref the VPS fast-forwards to (default origin/prod).")
    parser.add_argument("--deploy-host", default="noctus-vps", help="With --deploy-pull/--deploy-image: the SSH host alias for the deploy target (default noctus-vps).")
    parser.add_argument("--absorb-check", choices=["contradictions", "marks"], default=None, help="READ-ONLY: documents the code contradicts, or uncertain claims to recheck (KB § PATTERNS/common/reverse-engineering-craft.md).")
    parser.add_argument("--absorb-check-path", default=".", help="With --absorb-check: the product folder, spec or study.")
    parser.add_argument("--absorb-check-code-root", default=None, help="With --absorb-check marks: where the cited file:line evidence lives.")
    parser.add_argument("--deploy-image", metavar="PRODUCT", help="Atomic product-image redeploy with rollback (§2a C2): snapshot :previous → compose pull → up -d → health-probe → roll back on health failure. DRY-RUN unless --deploy-image-confirm; never emits rmi/prune/down. Every confirmed run appends one row to deploys.ndjson on origin/ledgers (ledger_status on the result; a ledger failure never fails the deploy); read them with --deploy-dora. MCP: noctus.dev.deploy_image.")
    parser.add_argument("--deploy-image-confirm", action="store_true", help="With --deploy-image: actually perform the image swap (a production action). Without it, plan/dry-run only.")
    parser.add_argument("--deploy-image-source", default="pull", choices=["pull", "local"], help="With --deploy-image: 'pull' (GHCR model, default) compose-pulls the image; 'local' (build-on-VPS model) swaps an already-built local tag.")
    parser.add_argument("--deploy-image-tag", default="latest", help="With --deploy-image: the image tag to swap to (default 'latest').")
    parser.add_argument("--deploy-image-skip-boot-smoke", action="store_true", help="With --deploy-image: bypass the in-image boot smoke run before the swap — almost always wrong.")
    parser.add_argument("--deploy-image-skip-ancestry-check", action="store_true", help="With --deploy-image: bypass the PROD-PIN ancestry guard (tag='latest'+source='pull' must descend from origin/prod) — almost always wrong.")
    parser.add_argument("--deploy-image-skip-compose-drift-check", action="store_true", help="With --deploy-image: bypass the VPS compose-drift precheck (VPS checkout behind the image's deploy/fleet/) — run noctus.dev.deploy_pull instead; recorded in the result.")
    parser.add_argument("--deploy-image-redis-auth", choices=["auto", "off"], default="auto", help="With --deploy-image: Redis-auth override mode. auto (default) adds compose.redis-auth.prod.yml to every compose call when present and refuses a listed service without its env; off skips it (recorded in the payload and the ledger). KB § PATTERNS/devops/redis-acl-lockdown.md.")
    parser.add_argument("--deploy-image-allow-inactive", action="store_true", help="With --deploy-image: bypass the catalog-scope refusal for a deliberate, supervised reactivation — almost always wrong.")
    parser.add_argument("--deploy-image-allow-stale-toolkit", action="store_true", help="With --deploy-image: bypass the toolkit-staleness refusal for THIS CLI process (rarely needed here — a freshly-launched cli.py process is never stale against itself; this mirrors the MCP tool's own allow_stale_toolkit escape hatch for a human invoking the CLI directly against a long-lived local checkout). Never set automatically by the R4 fresh-subprocess fallback — the child never needs it. See toolkit_freshness.refuse_gate.")
    parser.add_argument("--projection-reconcile", action="store_true", help="READ-ONLY: fold each registered append-only log and diff it against its stored state row (projection check). consistent|drift|inconclusive|skipped per pair; exit 0 only when every measured pair is consistent. MCP: noctus.dev.projection_reconcile.")
    parser.add_argument("--projection-reconcile-pairs", default=None, help="With --projection-reconcile: comma-separated pair ids (default: all registered).")
    parser.add_argument("--projection-reconcile-product", default=None, help="With --projection-reconcile: only pairs of this product slug.")
    parser.add_argument("--projection-reconcile-sample", type=int, default=5, help="With --projection-reconcile: mismatches sampled per pair (max 50).")
    parser.add_argument("--verify-db-guards", action="store_true", help="Run the behaviour probes proving each declared DB guard refuses what it claims (rollback-only, against prod). Transport failures are retried automatically; any that still fail come back status='unverified_transient' with retry_probe_ids. MCP: noctus.dev.verify_db_guards.")
    parser.add_argument("--verify-db-guards-probe-ids", default=None, help="With --verify-db-guards: comma-separated probe ids to run ONLY (the retry button for retry_probe_ids).")
    parser.add_argument("--verify-db-guards-project-ref", default=None, help="With --verify-db-guards: Supabase project ref (default: the platform project).")
    parser.add_argument("--finance-params-staleness", action="store_true", help="Calendar-driven staleness report of the BR tax-parameter registry (seed finance/params): rows grouped verificacao_vencida / vigencia_terminando / vigencia_encerrada_sem_sucessor + `escalate` (no successor and vigencia ends in <=15 days or already ended). Never blocks; exit 0 unless the registry is unreadable (inconclusive, exit 1). MCP: noctus.dev.finance_params_staleness. Fix via skill noc-tax-params.")
    parser.add_argument("--finance-params-log", action="store_true", help="With --finance-params-staleness: append one auto-improvement drift row per stale key (resolve_when finance_param_fresh:<key>) + a run summary.")
    parser.add_argument("--finance-params-today", default=None, metavar="YYYY-MM-DD", help="With --finance-params-staleness: override today (test clock).")
    parser.add_argument("--check-finance-params-schema", action="store_true", help="Keeper (blocking, pre-commit, only when finance/params/*.yaml is staged): load the tax-parameter registry with its REAL loader and report any load error (schema, overlapping vigencia, float value, especialista <2 fonte_url, future verificado_em). Severity high. KB § PATTERNS/finance/br-tax-advisor-canon.md; skill noc-tax-params.")
    parser.add_argument("--tax-canon-baseline", choices=["init", "shrink"], default=None, help="With --check-tax-canon-no-inline-params: write the shrink-only ratchet (init = first snapshot; shrink = drop fixed entries; never grows).")
    parser.add_argument("--check-tax-canon-no-inline-params", action="store_true", help="Keeper (blocking, pre-commit, only when br-tax-advisor-canon.md is staged): a percentage or BRL literal in the tax canon that equals a registry value must sit next to its registry key in backticks (e.g. `simples.fator_r.limiar`); canon values are read from the registry, never retyped. Shrink-only ratchet baseline for pre-existing literals. Severity high. skill noc-tax-params.")
    parser.add_argument("--deploy-verify", action="store_true", help="The INDEPENDENT prod revision-drift witness — read-only, ZERO dependency on --deploy-image having run. Roster is CATALOG-DRIVEN (ativo=true AND deploy_scope='live' + core, not the compose file) — or --deploy-verify-products to check named slugs (incl. inactive ones) deliberately. Per actionable product: running container revision vs the freshly-resolved prod branch tip, fed through the build-scope diff predicate (a stale-but-untouched revision is expected; only a diff touching the product's own build inputs is drift) + health + startup_hook_error. A catalog-live product with no running container is its own 'missing' finding; non-actionable products are reported (never dropped) in skipped_inactive. Exit 0 only when status='verified'. MCP: noctus.dev.deploy_verify.")
    parser.add_argument("--cloudflare-dns", default=None, metavar="ACTION", help="DNS for the cloudflared tunnel hostnames: check (default, read-only DoH diff vs deploy/tunnel/ingress.yml) | route (DRY-RUN unless --cloudflare-dns-confirm; creates CNAMEs via cloudflared-in-docker on the VPS) | list (zone records; needs cloudflare_api_token). MCP: noctus.dev.cloudflare_dns.")
    parser.add_argument("--cloudflare-dns-hosts", default=None, help="With --cloudflare-dns: comma-separated hostnames (route targets / extra check hosts).")
    parser.add_argument("--cloudflare-dns-all-missing", action="store_true", help="With --cloudflare-dns route: target every ingress.yml host that has no DNS.")
    parser.add_argument("--cloudflare-dns-confirm", action="store_true", help="With --cloudflare-dns route: actually create the records.")
    parser.add_argument("--deploy-verify-products", default=None, help="With --deploy-verify: comma-separated product slugs to check deliberately (bypasses the catalog — every named slug is treated as actionable, including an inactive one). Default: the catalog-derived live roster.")
    parser.add_argument("--release", metavar="STAGE", choices=["status", "manifest", "bless", "promote", "backmerge"], help="The dev→main (bless) / main→prod (promote) release gates. DRY-RUN unless --release-confirm. MCP: noctus.dev.release. Also the R4 (release-no-freeze) fresh-subprocess target: a stale primary MCP server re-execs a confirm=True release call here, against the current on-disk code.")
    parser.add_argument("--release-confirm", action="store_true", help="With --release: actually push (a production action). Without it, plan/dry-run only.")
    parser.add_argument("--release-sha", default=None, help="With --release stage=promote: pin to an earlier-blessed main sha instead of main's current tip. REFUSED on stage=bless (bless always picks its own target).")
    parser.add_argument("--release-mode", default="ff", choices=["ff", "cut", "refuse"], help="With --release stage=bless: 'ff' (default) fast-forwards to the newest qualifying-green descendant; 'cut' builds a release/<stamp> of approved commits only; 'refuse' blocks on any unapproved work.")
    parser.add_argument("--release-branch", default=None, help="With --release stage=bless mode=cut (2nd call): the release/<stamp> branch to bless once its own CI is green.")
    parser.add_argument("--release-allow-stale-toolkit", action="store_true", help="With --release: bypass the toolkit-staleness refusal for THIS CLI process (rarely needed here — a freshly-launched cli.py process is never stale against itself; mirrors the MCP tool's own escape hatch). Never set automatically by the R4 fresh-subprocess fallback — the child never needs it. See toolkit_freshness.refuse_gate.")
    parser.add_argument("--migration-replay", nargs="*", metavar="PATH", help="Replay product migration chains on a fresh PGlite (core first, versioned Supabase stubs) and judge them against products/<slug>/backend/migration-replay.json (known residue, each with a NOC-REMEDIATE destination). PATHs = new/changed migrations: applied as a whole file, then a second time (idempotency). Exit 0 green · 1 red · 2 inconclusive (the harness could not measure — never green). MCP: noctus.dev.migration_replay. KB § PATTERNS/backend/migration-chain-replay.md.")
    parser.add_argument("--migration-replay-products", default=None, help="Comma-separated product slugs to replay (default: the products the PATHs touch; with neither, every active product).")
    parser.add_argument("--migration-replay-source", default="worktree", help="Where migration files are read from: worktree (default) | index (pre-commit: the staged blobs) | <git sha>.")
    parser.add_argument("--migration-replay-base", default=None, help="CI: add every migration/config path changed in BASE..HEAD to the PATHs.")
    parser.add_argument("--migrate-product", metavar="PRODUCT", help="Apply a product's SQL migrations to the shared Supabase project. DRY-RUN unless --migrate-product-confirm. MCP: noctus.dev.migrate_product. Also an R4 fresh-subprocess target.")
    parser.add_argument("--migrate-product-confirm", action="store_true", help="With --migrate-product: actually apply pending migrations (a production action). Without it, dry-run only.")
    parser.add_argument("--migrate-product-target", default=None, help="With --migrate-product: apply/list ONLY this one file (refused while an earlier file is pending).")
    parser.add_argument("--migrate-product-upto", default=None, help="With --migrate-product: apply/list every pending file up to AND including this one, in order.")
    parser.add_argument("--migrate-product-allow-out-of-order", action="store_true", help="With --migrate-product-target: allow applying it while earlier files are pending (deliberate only).")
    parser.add_argument("--migrate-product-sha", default=None, help="With --migrate-product: read migration files via `git show <sha>:<path>` instead of the working tree (R3, release-no-freeze) — the exact set that existed at that commit. Skips the stale-tree refusal (moot for a pinned historical commit).")
    parser.add_argument("--migrate-product-project-ref", default="nyplttplcoyiiqjrvtiw", help="With --migrate-product: the Supabase project reference.")
    parser.add_argument("--migrate-product-schema", default=None, help="With --migrate-product: override the auto-derived schema.")
    parser.add_argument("--migrate-product-worktree-path", default=None, help="With --migrate-product: pins both which tree the stale-tree check inspects and where migrations are read from (same semantics as --predeploy-check's worktree_path).")
    parser.add_argument("--migrate-product-allow-stale-tree", action="store_true", help="With --migrate-product: bypass the stale-tree refusal — almost always wrong.")
    parser.add_argument("--migrate-product-allow-inactive", action="store_true", help="With --migrate-product: bypass the catalog-scope refusal for a deliberate, supervised reactivation — almost always wrong.")
    parser.add_argument("--migrate-product-allow-stale-toolkit", action="store_true", help="With --migrate-product: bypass the toolkit-staleness refusal for THIS CLI process (rarely needed here — a freshly-launched cli.py process is never stale against itself; mirrors the MCP tool's own escape hatch). Never set automatically by the R4 fresh-subprocess fallback — the child never needs it. See toolkit_freshness.refuse_gate.")
    parser.add_argument("--task-branch", metavar="ACTION", choices=["status", "start", "enqueue", "landed", "integrate", "cleanup", "train", "sync_primary"], help="The self-branching-mode per-task git lifecycle. enqueue = the DEFAULT landing path (push to the CI merge queue, KB § PATTERNS/devops/merge-queue.md); landed = read the queue verdict + run the post-landing tail; integrate = the legacy local-gates path (queue-down fallback). DRY-RUN unless --task-branch-confirm. MCP: noctus.dev.task_branch. Also an R4 fresh-subprocess target for its mutating (start/integrate/cleanup, confirm=True) actions.")
    parser.add_argument("--merge-queue", metavar="ACTION", choices=["list", "status", "watch"], help="Read-only view of the CI merge queue (the one path into dev): list = waiting entries + verdicts; status = one enqueued sha's verdict (--merge-queue-sha); watch = long-running, one flushed line per transition (MQ / MQ-LEFT / MQ-BATCH per finished candidate batch, red or cancelled included / MQ-WATCH-ERROR; --merge-queue-interval). Every failure still prints a JSON object with status=error. MCP: noctus.dev.merge_queue. KB § PATTERNS/devops/merge-queue.md.")
    parser.add_argument("--tunnel-config", metavar="ACTION", choices=["render", "check", "apply"], help="Make deploy/tunnel/ingress.yml canonical for the cloudflared tunnel: render = offline ingress block; check = read-only drift diff vs the LIVE VPS config; apply = backup + rewrite + restart (DRY-RUN unless --tunnel-config-confirm). MCP: noctus.dev.tunnel_config. KB § PATTERNS/devops/tunnel-ingress-source-of-truth.md.")
    parser.add_argument("--tunnel-config-confirm", action="store_true", help="With --tunnel-config=apply: actually write the live config + restart the tunnel (production mutation).")
    parser.add_argument("--redis-acl", metavar="ACTION", choices=["check", "render"], help="Prod Redis ACL lockdown, derived from the live roster: check = the override (host-local, gitignored, written by render --services) and the cutover marker are consistent, pass-file modes reported (offline); render = plan (add --redis-acl-write to write the gitignored aclfiles/env/pass files from REDIS_ACL_MASTER_SECRET; --redis-acl-services writes the override + cutover marker). Never touches the VPS. MCP: noctus.dev.redis_acl. KB § PATTERNS/devops/redis-acl-lockdown.md.")
    parser.add_argument("--ghcr-access", metavar="ACTION", choices=["status", "install"], help="Private-GHCR access for the VPS in the one safe order. status = per-package visibility (anonymous probe) + VPS login (read-only). install = write the classic read:packages PAT to the VPS .env.fleet (0600, over ssh stdin), `docker login ghcr.io` there, verify, and only then print the package-settings URLs for the owner's visibility flip; DRY-RUN unless --ghcr-access-confirm. Token from the GHCR_READ_TOKEN env var, or one line on stdin with --ghcr-access-token-stdin; never an argument, never printed. MCP: noctus.dev.ghcr_access.")
    parser.add_argument("--ghcr-access-confirm", action="store_true", help="With --ghcr-access=install: perform the install (otherwise a plan).")
    parser.add_argument("--ghcr-access-token-stdin", action="store_true", help="With --ghcr-access=install: read the token from one line of stdin instead of the GHCR_READ_TOKEN env var.")
    parser.add_argument("--image-pin", metavar="ACTION", choices=["check", "pin", "bump"], help="Construction half of the supply-chain pin keeper: check = list unpinned images on deploy/{fleet,services,legacy,tunnel} (offline); pin = resolve+write a digest for each (dry-run unless --image-pin-write); bump = move --image-pin-image to --image-pin-tag at its current digest. MCP: noctus.dev.image_pin.")
    parser.add_argument("--image-pin-write", action="store_true", help="With --image-pin=pin|bump: rewrite the compose files.")
    parser.add_argument("--image-pin-image", default=None, help="With --image-pin=bump: the image name (e.g. n8nio/n8n).")
    parser.add_argument("--image-pin-tag", default=None, help="With --image-pin=bump: the target tag.")
    parser.add_argument("--redis-acl-write", action="store_true", help="With --redis-acl=render: write the files (needs REDIS_ACL_MASTER_SECRET in env or deploy/fleet/.env.fleet).")
    parser.add_argument("--redis-acl-services", metavar="SVC,SVC", default=None, help="With --redis-acl=render --redis-acl-write: the services to CUT OVER (written to the host-local compose.redis-auth.prod.yml). Re-render without a service to roll it back; an empty value removes the override.")
    parser.add_argument("--merge-queue-interval", type=float, default=60, help="With --merge-queue=watch: poll interval in seconds.")
    parser.add_argument("--merge-queue-idle-exit", action="store_true", help="With --merge-queue=watch: print MQ-IDLE and exit 0 once the queue is empty AND no handed run is pending (run it under scripts/bg_run.py --done-when; no 30-min Monitor cap to re-arm).")
    parser.add_argument("--steward-feed", metavar="ACTION", choices=["register", "pending", "autodrain"], help="The release steward's handed-run registry (one append per handoff; the --merge-queue watch polls every registered run, enqueues on green, records landings). register needs --feed-slug --feed-run --feed-sha [--feed-after SLUG]; pending lists what the watch still waits on; autodrain runs ONE inbox auto-drain pass (lease holder only: enqueue every request filed deliverable, ack it; plan only without --feed-confirm) - the watch spawns it every minute. KB § PATTERNS/devops/release-steward.md § 7b, § 7f.")
    parser.add_argument("--feed-confirm", action="store_true", help="With --steward-feed autodrain: actually enqueue + ack (steward lease required). Without it: the read-only plan.")
    parser.add_argument("--feed-slug", default=None, help="With --steward-feed register: the feat/<slug> handed off.")
    parser.add_argument("--feed-run", default=None, help="With --steward-feed register: the gh run id of the test.yml run.")
    parser.add_argument("--feed-sha", default=None, help="With --steward-feed register: the full sha that run tested.")
    parser.add_argument("--feed-after", default=None, help="With --steward-feed register: enqueue only after this slug has finished (ordering).")
    parser.add_argument("--merge-queue-sha", default=None, help="With --merge-queue=status: the enqueued sha.")
    parser.add_argument("--task-branch-slugs", default=None, help="With --task-branch=train: comma-separated ready feat/<slug> branches to merge --no-ff into ONE train-<name> branch (omit => dry-run candidate listing; --task-branch-slug names the train). Merge-all-before-integrating: one integrate of the train lands them all.")
    parser.add_argument("--task-branch-train-order", default="given", choices=["given", "auto"], help="With --task-branch=train: merge order - 'given' (as listed) or 'auto' (least path-overlap first).")
    parser.add_argument("--task-branch-slug", default=None, help="With --task-branch: the feat/<slug> worktree/branch name.")
    parser.add_argument("--task-branch-branch", default=None, help="With --task-branch enqueue|integrate|landed|cleanup: the real branch name when it is not feat/<slug> (docs/x, fix/x ...); omitted => resolved among the conventional prefixes.")
    parser.add_argument("--task-branch-verdict-ref", default=None, help="With --task-branch enqueue: where the scoped keepers/tests verdict lives (delivery-contract item 5); default = the filed request's.")
    parser.add_argument("--task-branch-confirm", action="store_true", help="With --task-branch: actually perform the git lifecycle step (a write). Without it, plan/dry-run only.")
    parser.add_argument("--task-branch-project", default=None, help="With --task-branch action=start: the branch-tree pointer's project (default: inherited from parent's pointer).")
    parser.add_argument("--task-branch-brief", default=None, help="With --task-branch action=start: the branch-tree pointer's brief text.")
    parser.add_argument("--task-branch-paths", default=None, help="With --task-branch action=start: comma-separated collision-zone paths for the branch-tree pointer.")
    parser.add_argument("--task-branch-agent", default=None, help="With --task-branch action=start: the branch-tree pointer's agent.")
    parser.add_argument("--task-branch-spike-exit", default=None, metavar="NOTE", help="With --task-branch cleanup of a spike/* branch: 'learning|spec|dropped: <note>'. Needs --task-branch-spike-record. Both are saved, then the spike's worktree, local and remote branch are discarded.")
    parser.add_argument("--task-branch-spike-record", default=None, metavar="JSON", help="With --task-branch cleanup of a spike/* branch: the repeatable experiment as a JSON object {question, hypothesis, setup, steps[], result, conclusion, code?, replicates?}. KB § PATTERNS/common/spike-track.md.")
    parser.add_argument("--task-branch-role", default=None, help="With --task-branch action=start: the branch-tree pointer's role.")
    parser.add_argument("--task-branch-parent", default=None, help="With --task-branch action=start: the branch-tree pointer's parent branch.")
    parser.add_argument("--task-branch-no-wire-env", action="store_true", help="With --task-branch action=start: skip the §5a verification-env auto-wiring (default is to wire it).")
    parser.add_argument("--task-branch-wire-products", default=None, help="With --task-branch action=start: comma-separated product slugs whose node_modules wire_env overlays (overrides the scope derived from --task-branch-paths; '*' = every product).")
    parser.add_argument("--verbose", action="store_true", help="Keepers that collapse advisory output (e.g. --check-eight-way-sync's cache-staleness warnings) print every line instead of a one-line summary. Env NOCTUS_HOOK_VERBOSE=1 does the same from a git hook.")
    parser.add_argument("--task-branch-verbose", action="store_true", help="With --task-branch action=start: full inline wire_env would_wire/wired/skipped lists instead of the compact {count, sample} shape.")
    parser.add_argument("--cleanup-respect-min-age", action="store_true", help="With --cleanup-stale-worktrees --force: keep the min-age guard (never take a brand-new worktree). Used by the SessionStart sweep.")
    parser.add_argument("--release-steward", metavar="ACTION", choices=["status", "mine", "claim", "heartbeat", "handoff", "release", "request", "inbox", "ack", "role", "roles", "reconcile", "withdraw", "ask", "position", "decision", "deliverable", "verdicts", "notices"], help="The release steward: ONE elected leader session per machine handles CI queueing AND deploy; everyone else files deliveries (request) and keeps building. Exit code: 0 done or filed, 3 needs_resync (refused by the delivery contract), 1 error. Session identity = --steward-session-id or $CLAUDE_CODE_SESSION_ID. This is also the first-claim bootstrap path. MCP: noctus.dev.release_steward. KB § PATTERNS/devops/release-steward.md.")
    parser.add_argument("--steward-session-id", default=None, help="With --release-steward: the caller's session id (default $CLAUDE_CODE_SESSION_ID).")
    parser.add_argument("--steward-name", default=None, help="With --release-steward claim/request: a human-readable session name (e.g. noctusai-51).")
    parser.add_argument("--steward-reason", default=None, help="With --release-steward claim: why this session holds the lane.")
    parser.add_argument("--steward-ttl-s", type=int, default=None, help="With --release-steward claim: heartbeat TTL in seconds (default 7200 / $NOCTUS_STEWARD_TTL_S).")
    parser.add_argument("--steward-slug", default=None, help="With --release-steward request/ack: the feat/<slug> name.")
    parser.add_argument("--steward-branch", default=None, help="With --release-steward request: the branch (default feat/<slug>).")
    parser.add_argument("--steward-head-sha", default=None, help="With --release-steward request: the head sha to ship (default: resolved from the branch).")
    parser.add_argument("--steward-products", default=None, help="With --release-steward request: comma-separated products touched.")
    parser.add_argument("--steward-migrations", action="store_true", help="With --release-steward request: the delivery carries migrations.")
    parser.add_argument("--steward-notes", default=None, help="With --release-steward request/ack/handoff/release: free-text notes.")
    parser.add_argument("--steward-inline-reason", default=None, choices=["orchestrator_owned", "single_coherent_voice", "shared_state", "owner_directed"], help="With --release-steward request: why an over-cutoff (>=100 LoC or >=3 files) inline delivery was not dispatched. Needs --steward-inline-note. Shadow period: omitting it is a warning naming the specialists to dispatch. KB § PATTERNS/architect/parallelization-first-orchestration.md (Enforcement).")
    parser.add_argument("--steward-inline-note", default=None, help="With --steward-inline-reason: >=10 chars saying why.")
    parser.add_argument("--steward-supersedes", default=None, help="With --release-steward request: the OLDER slug this filing replaces; once accepted, the older request is closed as withdrawn ('superseded by <slug>'), no separate withdraw.")
    parser.add_argument("--bp-inline-reason", default=None, choices=["orchestrator_owned", "single_coherent_voice", "shared_state", "owner_directed"], dest="bp_inline_reason", help="With --branch-pointer-update: closed-set reason an over-cutoff inline delivery was not dispatched (needs --bp-inline-note).")
    parser.add_argument("--bp-inline-note", default=None, dest="bp_inline_note", help="With --bp-inline-reason: >=10 chars saying why.")
    parser.add_argument("--check-orchestrator-inline-over-cutoff", action="store_true", help="Keeper (WARN-first shadow, never blocks): branch-tree pointers of inline agents (self-branch|tech-lead|orchestrator) landed on/after 2026-11-07 whose delivery is >=100 LoC or >=3 files with no recorded inline_reason. Names the specialists to dispatch. --inline-cutoff-log files one auto-improvement drift row per branch; --inline-cutoff-replay-days N is the false-alarm research mode. KB § PATTERNS/architect/parallelization-first-orchestration.md (Enforcement).")
    parser.add_argument("--inline-cutoff-log", action="store_true", help="With --check-orchestrator-inline-over-cutoff: file one auto-improvement drift row per finding (target orchestrator_inline_over_cutoff:<branch>).")
    parser.add_argument("--check-ac-test-trace", action="store_true", help="Keeper (WARN-first shadow since 2026-12-04, pre-push): when the branch's commits carry a `Spec: <path>` trailer, every acceptance-criterion id of that spec (parsed by decision_log.spec_criteria) must appear in a test file the branch changes (regex ac[-_ ]?0*<id>([^0-9]|$), files *test* / *spec.ts). Exits 1 on a missing id or an unmeasurable trace; no Spec trailer = n/a (exit 0). Same trace as `noctus.dev.decision_log action=ac_trace` and the `ac_test_trace` field of task_branch enqueue. KB § PATTERNS/architect/fe-be-contract-first-dispatch.md.")
    parser.add_argument("--ac-trace-base", default="origin/dev", help="With --check-ac-test-trace: the base ref of the branch range (default origin/dev).")
    parser.add_argument("--inline-cutoff-replay-days", type=int, default=None, help="With --check-orchestrator-inline-over-cutoff: research mode, evaluate pointers since N days ago instead of the shadow start date (report only).")
    parser.add_argument("--steward-outcome", default=None, choices=["enqueued", "landed", "ejected", "deployed", "withdrawn", "needs_resync", "deploy_failed"], help="With --release-steward ack: the request's new outcome.")
    parser.add_argument("--steward-dev-sha", default=None, help="With --release-steward ack: the dev sha it landed as.")
    parser.add_argument("--steward-prod-sha", default=None, help="With --release-steward ack outcome=deployed|deploy_failed: the prod revision (required for those two).")
    parser.add_argument("--steward-to-session-id", default=None, help="With --release-steward handoff: transfer the lane to this session id.")
    parser.add_argument("--steward-to-name", default=None, help="With --release-steward handoff: offer the lane to this named session (it accepts with claim).")
    parser.add_argument("--steward-role", default=None, help="With --release-steward role: the role (dev-steward is derived; branch-steward:<branch>, agents, products/sw, assistant, ...).")
    parser.add_argument("--steward-role-op", default=None, choices=["set", "clear", "list", "sent", "audit"], help="With --release-steward role: set (default) or clear; with notices: list (default), sent (needs --steward-slug, * = all) or audit (backstop; --steward-deadline-min = grace in minutes).")
    parser.add_argument("--steward-verdict-ref", default=None, help="With --release-steward request|deliverable: where the scoped keepers/tests verdict lives (delivery-contract item 5).")
    parser.add_argument("--steward-run-scoped", action="store_true", help="With --release-steward request|deliverable: force delivery-contract item 5 (the CI-blocking keeper set + real-tree keeper tests + the selected suites, env-scrubbed, on the merge tree; minutes). `request` already runs it by default when no --steward-verdict-ref is given; on `deliverable` it is opt-in. A red that names no failing test stores its rc + output tail + export path (see `verdicts`).")
    parser.add_argument("--steward-branches", default=None, help="With --release-steward request: comma-separated ORDERED branches of a split delivery (drained as ONE train + ONE enqueue).")
    parser.add_argument("--steward-question", default=None, help="With --release-steward ask: the one bounded question (kind=needs_info).")
    parser.add_argument("--steward-addressed-to", default=None, help="With --release-steward ask: a registered role (default: the requester session).")
    parser.add_argument("--steward-deadline-min", type=float, default=None, help="With --release-steward ask: minutes until the question expires (default 30).")
    parser.add_argument("--steward-ref", default=None, help="With --release-steward position: the needs_info id (ni-N) being answered.")
    parser.add_argument("--steward-confirm", action="store_true", help="With --release-steward reconcile: actually ack the already-landed requests.")
    parser.add_argument("--steward-since", default=None, help="With --release-steward verdicts: only records at/after this ISO timestamp.")
    parser.add_argument("--steward-score", default=None, metavar="JSON", help="With --release-steward request: the slice-score payload as a JSON object ({model, q:{Q1..Q7}, duration_minutes?, agent?, engineer_return?, ...}, the dispatch_log_completion score shape). An engineer slice with no slice-scores row (delivery-contract item 6 slice_scored) gets a JUDGED row from it; without it the filing writes a PROVISIONAL row from measured data anyway (nothing to remember). Carries the MCP score= across the fresh-subprocess hop.")
    parser.add_argument("--slice-score-auto", action="store_true", help="noctus.dev.slice_score_auto: give an engineer slice its PROVISIONAL slice-scores row from measured data if it has none (transcript tokens/tool uses/wall time, rework commits, changed files, red-evidence; Q1..Q7 null). Needs --slice-score-auto-branch or --slice-score-auto-transcript. DRY-RUN unless --slice-score-auto-confirm. Run DETACHED by the SubagentStop hook (scripts/hooks/claude-slice-score-at-handback.py).")
    parser.add_argument("--slice-score-auto-branch", default=None, help="With --slice-score-auto: the landing branch (feat/<slug>, fix/<slug>, ...).")
    parser.add_argument("--slice-score-auto-transcript", default=None, help="With --slice-score-auto: a subagent transcript (.jsonl); the branch it pushed most is scored.")
    parser.add_argument("--slice-score-auto-agent", default=None, help="With --slice-score-auto: the subagent type, used when the branch has no branch-tree pointer.")
    parser.add_argument("--slice-score-auto-source", default="auto-at-handback", choices=["auto-at-handback", "auto-at-filing", "auto-at-enqueue"], help="With --slice-score-auto: the moment recorded in the row's `source`.")
    parser.add_argument("--slice-score-auto-confirm", action="store_true", help="With --slice-score-auto: write the row (default: plan only).")
    parser.add_argument("--steward-include-done", action="store_true", help="With --release-steward inbox/mine: include finished requests.")
    parser.add_argument("--task-branch-post-integrate", action="store_true", help="Run task_branch integrate's slow best-effort tail (structural cache settle, then the primary ledger drain). Spawned DETACHED by integrate on the real runner; prints the JSON result.")
    parser.add_argument("--task-branch-post-dev-branch", default="dev", help="With --task-branch-post-integrate: the dev branch name.")
    parser.add_argument("--task-branch-post-remote", default="origin", help="With --task-branch-post-integrate: the remote.")
    parser.add_argument("--task-branch-accept-unmeasured", default=None, help="With --task-branch integrate: comma-separated in-scope merged-tip gates that TIMED OUT and that you knowingly accept as unmeasured (requires --task-branch-accept-unmeasured-reason). Without it a timed-out in-scope gate blocks the integrate (status gate_timeout).")
    parser.add_argument("--task-branch-accept-unmeasured-reason", default=None, help="With --task-branch-accept-unmeasured: the audited reason (recorded in the integrate result and the branch pointer).")
    parser.add_argument("--task-branch-accept-unscored", default=None, metavar="REASON", help="With --task-branch integrate: land an engineer slice that has no slice-scores.ndjson row, with this audited reason (>=10 chars; recorded in the result). Without it an unscored engineer slice is refused (refused=slice_unscored).")
    parser.add_argument("--task-branch-score", default=None, metavar="JSON", help="With --task-branch integrate|enqueue: the slice-score payload as a JSON object ({model, q:{Q1..Q7}, duration_minutes?, agent?, engineer_return?, ...}, the dispatch_log_completion score shape). With --task-branch-confirm it WRITES a JUDGED slice-scores row (plan mode reports would_score); without it an unscored engineer slice gets a PROVISIONAL row from measured data (would_auto_score in plan mode) - it is never refused for a missing score. Carries the MCP score= across the fresh-subprocess hop.")
    parser.add_argument("--task-branch-keep-worktree", action="store_true", help="With --task-branch integrate: do NOT auto-clean the worktree after a successful integrate (default: integrate tears down its worktree + merged branch).")
    parser.add_argument("--task-branch-allow-stale-toolkit", action="store_true", help="With --task-branch: bypass the toolkit-staleness refusal on a mutating action for THIS CLI process (rarely needed here — a freshly-launched cli.py process is never stale against itself; mirrors the MCP tool's own escape hatch). Never set automatically by the R4 fresh-subprocess fallback — the child never needs it. See toolkit_freshness.refuse_gate.")
    parser.add_argument("--catalog", action="store_true", help="Regenerate shared-library catalog (symbols, importers, orphans, duplicates)")
    parser.add_argument("--component-bundle", metavar="NAME", help="Return the structured organ bundle for a seed-lib frontend component (source, types, tests, deps, consumers, wiring_snippet, validation_status, last_touched). KB § PATTERNS/architect/component-bundle-tool.md")
    parser.add_argument("--component-list", action="store_true", help="List all seed organs (reusable components) with derived validation status. Sort with --sort (consumers_desc|name|last_touched); filter with --filter-status (validated|emerging|shelfware|unknown, comma-separated). MCP: noctus.dev.component_list. KB § PATTERNS/architect/component-list-and-validation.md.")
    parser.add_argument("--find-reusable-component", metavar="QUERY", help="Find reusable seed organs by semantic intent query. Embeds the query → cosine-top-K search over organ chunks in code-embeddings cache. Use --top-k N to control result count (default 5). Use --filter-status to narrow by validation_status. Falls back to keyword search when embedding provider unreachable. MCP: noctus.dev.find_reusable_component. KB § PATTERNS/architect/seed-organ-canonical-set.md")
    parser.add_argument("--register-organ", metavar="NAME", help="Embed a named seed organ into the code-embeddings cache (chunk_kind='organ'). Idempotent. MCP: noctus.dev.register_organ.")
    parser.add_argument("--register-all-canonical-organs", action="store_true", help="Register all 5 Phase-1 canonical seed organs (LoginForm/ForgotPasswordPage/AcceptInvitePage/ResourceManager/DigestCard). Idempotent. MCP: noctus.dev.register_all_canonical_organs.")
    parser.add_argument("--organ-knowledge-append", metavar="NAME", help="Append a knowledge entry to an organ's journey then re-embed inline. Requires --organ-field + --organ-entry; --organ-entry-json parses the entry as JSON (for manual_validation_log / e2e_test). --no-organ-re-embed to batch. MCP: noctus.dev.organ_knowledge_append. KB § PATTERNS/common/build-learn-cache-mindset.md")
    parser.add_argument("--organ-knowledge-query", metavar="NAME", help="Return an organ's accumulated build-learn-cache journey (8 knowledge fields + metadata). MCP: noctus.dev.organ_knowledge_query.")
    parser.add_argument("--organ-field", help="Knowledge field for --organ-knowledge-append (known_facts|errors_encountered|drifts_surfaced|alternatives_considered|manual_validation_log|integration_test_status|e2e_test|bugs_fixed_during_dev).")
    parser.add_argument("--organ-entry", help="Knowledge entry value for --organ-knowledge-append (a string, or JSON when --organ-entry-json is set).")
    parser.add_argument("--organ-entry-json", action="store_true", help="Parse --organ-entry as JSON before appending (for structured fields like manual_validation_log / e2e_test).")
    parser.add_argument("--no-organ-re-embed", action="store_true", help="Skip the inline re-embed after --organ-knowledge-append (batch mode).")
    parser.add_argument("--sort", default="consumers_desc", choices=["consumers_desc", "name", "last_touched"], help="Sort order for --component-list (default: consumers_desc).")
    parser.add_argument("--filter-status", metavar="STATUSES", help="Comma-separated status filter for --component-list or --find-reusable-component (e.g. 'shelfware' or 'validated,emerging').")
    parser.add_argument("--improvements", metavar="PROJECT", help="Regenerate improvements.md next to the project file (run after ticking a phase header to [x]). Captures improvement opportunities discovered during each completed phase — NOT a preview of upcoming phases.")
    parser.add_argument("--lgpd-flag", action="store_true", help="Record an LGPD concern in LGPD-WARNINGS.md. Requires --lgpd-concern, --lgpd-path, --lgpd-reason; --lgpd-mitigation optional. Does NOT block.")
    parser.add_argument("--lgpd-concern", help="Short label for the concern (e.g. 'patient-text-in-cache')")
    parser.add_argument("--lgpd-path", help="Code location (file:line or brief locator)")
    parser.add_argument("--lgpd-reason", help="One-to-three sentences on how this breaks or approaches LGPD")
    parser.add_argument("--lgpd-mitigation", help="Optional suggested fix")
    parser.add_argument("--lgpd-list", action="store_true", help="List all LGPD concerns and their resolved state")
    parser.add_argument("--count-tokens", metavar="PATH", help="Count tokens for a file, directory, or glob. Tokenizer cascade: tiktoken (if installed) → chars/4 approximation. Reports `tokenizer_used` so callers know the precision. Used by methodology-extraction Phase 5 measurement and project-history-ledger.")
    parser.add_argument("--count-tokens-text", metavar="TEXT", help="Count tokens for an inline string (skip filesystem). Use with --count-tokens for both at once.")
    parser.add_argument("--count-tokens-ext", metavar="EXTS", help="Comma-separated file extensions to include when --count-tokens points at a directory. Default: '.md'. Use '*' to include everything.")
    parser.add_argument("--outline-python", metavar="PATH", help="Return a Python file's symbol tree (classes / functions / methods / constants / imports) without bodies. Makes the narrow-read rule ergonomic — read structure first, fetch bodies on demand. Stdlib `ast` (no extra deps).")
    parser.add_argument("--outline-typescript", metavar="PATH", help="Return a TS / TSX file's symbol tree (classes, interfaces, types, functions, arrow-fn consts, methods, constants, imports). Same shape as --outline-python. Regex-based (no Node spawn, no npm install) — see `mcp/noctusai/tools/outline_typescript.py` for the design tradeoff.")
    parser.add_argument("--product", help="Scope to one product")
    parser.add_argument(
        "--worktree-path",
        "--root",
        dest="worktree_path",
        metavar="PATH",
        default=None,
        help=(
            "Override the repo root the CLI walks. Use from inside a git worktree "
            "(e.g. `.claude/worktrees/agent-<hex>/`) so --review / --validate / scan / "
            "improvements / status / etc. read the worktree's products/ tree instead of "
            "the canonical noc clone the file-relative resolver would pick. Defaults to "
            "the marker-resolved workspace (`get_noctusai_home()`)."
        ),
    )
    parser.add_argument("--json", action="store_true", help="JSON output")
    parser.add_argument("--compose-brief", action="store_true", help="Auto-compose an engineer dispatch brief by querying kb-embeddings, auto-improvement, and agent-context keeper-mirror caches. Requires --files (comma-sep target files) and --description. Optionally --agent to pin agent; omit for auto-routing. Graceful-degrade when caches are empty. MCP: noctus.dev.engineer_brief_compose. KB § PATTERNS/common/agent-context-architecture.md.")
    parser.add_argument("--files", metavar="FILES", help="Comma-separated target file paths for --compose-brief (e.g. mcp/noctusai/tools/noctus/dev/foo.py,mcp/noctusai/cli.py).")
    parser.add_argument("--description", metavar="TEXT", help="Task description text for --compose-brief.")
    parser.add_argument("--latency-report", metavar="PRODUCT", default=None, help="Fast-responses gate: p50/p95/count per route template (req_timing log lines from the seed RequestTimingMiddleware) vs deploy/fleet/latency-budgets.json; verdict ok|over_budget|inconclusive. MCP: noctus.dev.latency_report. KB § PATTERNS/backend/request-path-latency.md.")
    parser.add_argument("--perf-probe", metavar="ACTION", default=None, help="Scoped browser-side performance analysis: snippet|ingest|report|compare|list. Sub-flags: --pp-scope --pp-label --pp-capture --pp-before --pp-after --pp-store --pp-overwrite --pp-pages --pp-endpoints --pp-kind --pp-offset --pp-size (+ --json). MCP: noctus.dev.perf_probe. KB § PATTERNS/common/performance-analysis.md.")
    for _f in ("scope", "label", "capture", "before", "after", "store", "kind"):
        parser.add_argument(f"--pp-{_f}", default=None, help=f"With --perf-probe: {_f}.")
    parser.add_argument("--pp-pages", action="append", default=None, help="With --perf-probe: page-path glob filter (repeatable).")
    parser.add_argument("--pp-endpoints", action="append", default=None, help="With --perf-probe: endpoint glob filter (repeatable).")
    parser.add_argument("--pp-overwrite", action="store_true", help="With --perf-probe ingest: replace an existing label.")
    parser.add_argument("--pp-offset", type=int, default=0, help="With --perf-probe snippet --pp-kind read: slice offset.")
    parser.add_argument("--pp-size", type=int, default=1000, help="With --perf-probe snippet --pp-kind read: slice size.")
    parser.add_argument("--spa-smoke", action="store_true", help="Post-deploy gate for the FRONTEND: per live product, assert the shell serves a mount point + bundle tag, the bundle is real JS (not the SPA HTML fallback, which 200s), and a deep link 200s. Closes the gap where container-health, /api/health and an edge 200 are all green while every user sees a blank page. MCP: noctus.dev.spa_smoke. KB § PATTERNS/devops/prod-deploy-safety-gates.md.")
    parser.add_argument("--prod-watchdog", action="store_true", help="OFF-HOST prod liveness check: /api/health for core + every build-scope slug (browser UA), core `/`, and ONE restricted-key SSH call reading host metrics (journald/heartbeat age, MemAvailable, swap, load). Classifies up|degraded|down (2 consecutive failed runs before down). DRY by default — prints the report, sends nothing, writes state only with --watchdog-state. MCP: noctus.dev.prod_watchdog. KB § PATTERNS/devops/prod-watchdog.md.")
    parser.add_argument("--mq-watchdog", action="store_true", help="OFF-HOST merge-queue watchdog (CI runs it every 10 min): LANDED / EJECTED / BATCH-RED / DRAIN-FAIL / STALL / BLIND, one message per run via WhatsApp/email. Dry by default; --send sends; --watchdog-state PATH keeps dedupe state. MCP: noctus.dev.mq_watchdog. KB § PATTERNS/devops/merge-queue.md.")
    parser.add_argument("--watchdog-state", metavar="PATH", help="With --prod-watchdog: the JSON state file (counters, dedupe, SSH backoff).")
    parser.add_argument("--send", action="store_true", help="With --prod-watchdog: send REAL alerts (Resend email / WAHA WhatsApp). Default is a dry run.")
    parser.add_argument("--watchdog-test-alert", action="store_true", help="With --prod-watchdog: also push a TEST message through every configured alert channel.")
    parser.add_argument("--product-scope-report", nargs="?", const="__all__", metavar="SLUG", help="Per product, ask every gate surface's real listing code whether it CHECKS or SKIPS the product (CI jobs, compliance keepers, gate_sweep seed fan-out, run_all_tests/build/smoke/predeploy, dependabot, propagate) and compare deploy/fleet/active-scope.txt with the live catalog. Verdicts: awake | asleep | MIXED | STALE. Optional SLUG narrows to one product. MCP: noctus.dev.product_scope_report. KB § PATTERNS/architect/product-working-scope.md § 4c.")
    parser.add_argument("--refresh-build-scope", action="store_true", help="Regenerate deploy/fleet/build-scope.txt — the products whose images a PUSH-triggered build rebuilds. Derived from the catalog (ativo=true AND deploy_scope='live') plus core. Also regenerates deploy/fleet/active-scope.txt (ativo=true, any scope, + core) AND every artifact derived from scope (dependabot.yml, test.yml matrices, composes/Dockerfiles) via scope_settle. Run after activating/deactivating a product. Needs SUPABASE_URL + SUPABASE_SERVICE_ROLE_KEY. MCP: noctus.dev.refresh_build_scope. KB § PATTERNS/devops/product-lockfile-and-slug-drift.md.")
    parser.add_argument("--refresh-dependabot-coverage", action="store_true", help="Repair .github/dependabot.yml: add an npm block for every products/<slug>/frontend with a package.json missing one, and append the fleet-major `ignore:` guard to any npm block that lacks it (full or partial). Targeted repair, not a rewrite — every existing comment/entry survives byte-for-byte. Idempotent. Stale blocks (directory has no package.json any more) are reported, never removed. Pass --dry to preview. MCP: noctus.dev.refresh_dependabot_coverage. KB § PATTERNS/devops/product-lockfile-and-slug-drift.md.")
    parser.add_argument("--refresh-ci-matrix-coverage", action="store_true", help="Repair .github/workflows/test.yml: append every qualifying-but-missing product to the product-backend-tests / product-frontend-tests `matrix: product:` lists (qualifying = has real test files for that suite). Targeted repair — every existing line/comment survives. Idempotent. Stale entries (tests gone) are reported, never removed. Pass --dry to preview. MCP: noctus.dev.refresh_ci_matrix_coverage. KB § PATTERNS/devops/product-lockfile-and-slug-drift.md.")
    parser.add_argument("--vector-costs-drain-spool", action="store_true", help="Fold the untracked cost spool (project-history/.vector-costs-spool.ndjson) into the tracked vector-costs.ndjson ledger and empty it. Run by the pre-commit hook so cost rows ride inside a real commit instead of a ledger-only chore commit. Idempotent. MCP: noctus.dev.vector_costs_drain_spool. KB § PATTERNS/common/vector-cost-tracking.md § Fold-into-commit.")
    parser.add_argument("--vector-costs-report", action="store_true", help="Aggregate the vector embedding cost ledger by day/week/month. Filter with --namespace and --since; granularity with --group-by. MCP: noctus.dev.vector_costs_report. KB § PATTERNS/common/vector-cost-tracking.md.")
    parser.add_argument("--vector-costs-total", action="store_true", help="Quick total aggregate of the vector embedding cost ledger. Filter with --namespace and --since. MCP: noctus.dev.vector_costs_total.")
    parser.add_argument("--dispatch-budget-log", action="store_true", help="Append one dispatch token-budget row to project-history/dispatch-budget.ndjson. Requires --agent (existing flag), --budget-slug, --input-tokens, --output-tokens, --budget-model. Optional: --source-ref. MCP: noctus.dev.dispatch_budget_log. KB § PATTERNS/common/dispatch-budget-telemetry.md.")
    parser.add_argument("--dispatch-budget-report", action="store_true", help="Aggregate the dispatch-budget ledger by (agent, model) within a rolling window. Optional --agent (existing flag), --budget-model, --window-days (default 7; 0=all-time). MCP: noctus.dev.dispatch_budget_report. KB § PATTERNS/common/dispatch-budget-telemetry.md.")
    parser.add_argument("--dispatch-budget-summary", action="store_true", help="One-shot totals of the dispatch-budget ledger. Optional --agent (existing flag), --budget-model, --window-days (default 0=all-time). MCP: noctus.dev.dispatch_budget_summary. KB § PATTERNS/common/dispatch-budget-telemetry.md.")
    parser.add_argument("--surface-to-tech-lead", action="store_true", help="File a structured surface note when blocked. Requires --surface-reason, --surface-proposal, --surface-state, --surface-attempted. Optional --worktree-path for explicit wt. MCP: noctus.dev.surface_to_tech_lead. KB § PATTERNS/common/surface-and-resume-tooling.md.")
    parser.add_argument("--surface-reason", metavar="REASON", help="With --surface-to-tech-lead: one-line summary of the blocker.")
    parser.add_argument("--surface-proposal", metavar="MD", help="With --surface-to-tech-lead: proposal markdown (≤200 lines).")
    parser.add_argument("--surface-state", metavar="MD", help="With --surface-to-tech-lead: current state markdown.")
    parser.add_argument("--surface-attempted", metavar="MD", help="With --surface-to-tech-lead: attempted resolution markdown.")
    parser.add_argument("--list-pending-surfaces", action="store_true", help="List surface notes awaiting tech-lead response. Pass --include-responded to see all. MCP: noctus.dev.list_pending_surfaces. KB § PATTERNS/common/surface-and-resume-tooling.md.")
    parser.add_argument("--include-responded", action="store_true", help="With --list-pending-surfaces: include already-responded surfaces.")
    parser.add_argument("--respond-and-resume", metavar="SURFACE_ID", dest="respond_and_resume_id", help="Respond to a pending surface and compose ResumeBundle. Requires --surface-decision, --surface-rationale. Optional --surface-updated-brief. MCP: noctus.dev.respond_and_resume. KB § PATTERNS/common/surface-and-resume-tooling.md.")
    parser.add_argument("--surface-decision", metavar="DECISION", choices=["approve", "reject", "adapt"], help="With --respond-and-resume: approve | reject | adapt.")
    parser.add_argument("--surface-rationale", metavar="MD", help="With --respond-and-resume: tech-lead rationale (required, durable knowledge).")
    parser.add_argument("--surface-updated-brief", metavar="MD", help="With --respond-and-resume --surface-decision=adapt: the revised brief text.")
    parser.add_argument("--dispatch-resume-brief", metavar="SURFACE_ID", dest="dispatch_resume_brief_id", help="Compose the full dispatch-ready brief for a responded surface. Pass verbatim to Agent() brief. MCP: noctus.dev.dispatch_resume_brief. KB § PATTERNS/common/surface-and-resume-tooling.md.")
    parser.add_argument("--usage-sync-deliveries", action="store_true", help="Ingest slice-scores + dispatch-budget (origin/ledgers) into public.dev_deliveries. Use --since/--usage-until (ISO) and --dry to preview (no DB needed). MCP: noctus.dev.usage_eval action=sync_deliveries.")
    parser.add_argument("--usage-until", metavar="ISO", dest="usage_until", help="With --usage-sync-deliveries: exclusive upper bound (ISO timestamp).")
    parser.add_argument("--budget-slug", metavar="SLUG", dest="budget_slug", help="With --dispatch-budget-log: branch/task slug (e.g. 'feat/r1-f11').")
    parser.add_argument("--input-tokens", metavar="N", type=int, dest="input_tokens", help="With --dispatch-budget-log: input token count.")
    parser.add_argument("--output-tokens", metavar="N", type=int, dest="output_tokens", help="With --dispatch-budget-log: output token count.")
    parser.add_argument("--budget-model", metavar="MODEL", dest="budget_model", help="With --dispatch-budget-log/report/summary: model name (e.g. 'claude-sonnet-4-6').")
    parser.add_argument("--source-ref", metavar="REF", dest="source_ref", help="With --dispatch-budget-log: optional source ref (e.g. 'session:2026-05-28').")
    parser.add_argument("--window-days", metavar="DAYS", type=int, default=0, dest="window_days", help="With --dispatch-budget-report/--dispatch-budget-summary: rolling window in days (0=all-time).")
    parser.add_argument("--namespace", metavar="NS", help="With --vector-costs-report / --vector-costs-total: filter to one namespace (e.g. 'kb-embeddings').")
    parser.add_argument("--since", metavar="DATE", help="With --vector-costs-report / --vector-costs-total: only rows with ts >= DATE (ISO YYYY-MM-DD).")
    parser.add_argument("--group-by", metavar="GRANULARITY", default="day", choices=["day", "week", "month"], help="With --vector-costs-report: aggregation granularity (default: day).")
    # ── branch_pointer flags ─────────────────────────────────────────────────
    parser.add_argument("--branch-pointer-append", action="store_true", dest="branch_pointer_append", help="Append a new pointer row for a branch (pre-self-branch claim). Requires --bp-branch, --bp-base, --bp-commit, --bp-role, --bp-agent, --bp-parent, --bp-paths, --bp-status, --bp-brief. Optional: --bp-notes, --bp-worktree, --bp-session, --bp-no-push. MCP: noctus.dev.branch_pointer action=append. KB § CONTEXT/PATTERNS/architect/branch-tree-tracking.md.")
    parser.add_argument("--branch-pointer-update", action="store_true", dest="branch_pointer_update", help="Append a delta row for an existing branch (latest-by-ts wins). Requires --bp-branch. Optional: --bp-status, --bp-base, --bp-commit, --bp-paths, --bp-brief, --bp-notes, --bp-no-push, --bp-local. Append-only flags (--bp-role/--bp-agent/--bp-parent/--bp-worktree/--bp-session) are refused. MCP: noctus.dev.branch_pointer action=update.")
    parser.add_argument("--branch-pointer-query", action="store_true", dest="branch_pointer_query", help="Resolve latest-per-branch from dev's copy. Optional: --bp-status, --bp-branch, --bp-agent, --bp-paths (collision-zone filter). MCP: noctus.dev.branch_pointer action=query.")
    parser.add_argument("--branch-pointer-list", action="store_true", dest="branch_pointer_list", help="Live map of all non-terminal pointers (pass --bp-terminal to include shipped/canceled/stale). MCP: noctus.dev.branch_pointer action=list.")
    parser.add_argument("--branch-pointer-cache-exempt", action="store_true", dest="branch_pointer_cache_exempt", help="Exit 0 if ALL paths in --bp-paths are cache-exempt (only branch-tree.ndjson changed → skip cache refresh). Exit 1 otherwise. Used by the pre-push hook. MCP: noctus.dev.should_skip_cache_refresh.")
    parser.add_argument("--bp-branch", metavar="BRANCH", dest="bp_branch", help="With --branch-pointer-*: branch name (JOIN KEY).")
    parser.add_argument("--bp-base", metavar="BASE", dest="bp_base", help="With --branch-pointer-append: fork-base branch.")
    parser.add_argument("--bp-commit", metavar="SHA", dest="bp_commit", help="With --branch-pointer-append/update: current tip commit.")
    parser.add_argument("--bp-role", metavar="ROLE", choices=["orchestrator", "engineer", "steward"], dest="bp_role", help="With --branch-pointer-append: orchestrator | engineer | steward (a branch steward).")
    parser.add_argument("--bp-agent", metavar="AGENT", dest="bp_agent", help="With --branch-pointer-append/query: claude-tree node label.")
    parser.add_argument("--bp-parent", metavar="PARENT", dest="bp_parent", help="With --branch-pointer-append: who dispatched this (claude parent edge).")
    parser.add_argument("--bp-paths", metavar="PATH", nargs="+", dest="bp_paths", help="With --branch-pointer-append/update/query: collision-zone paths (or changed-file list for --branch-pointer-cache-exempt).")
    parser.add_argument("--bp-status", metavar="STATUS", dest="bp_status", help="With --branch-pointer-append/update/query: on_going|shipped|blocked|canceled|stale|deferred|integrated-worktree-live (branch landed but its worktree dir still exists — non-terminal, still blocks removal).")
    parser.add_argument("--bp-brief", metavar="TEXT", dest="bp_brief", help="With --branch-pointer-append/update: one-liner commit/branch description.")
    parser.add_argument("--bp-notes", metavar="TEXT", dest="bp_notes", help="With --branch-pointer-append/update: durable annotations / inter-agent comms.")
    parser.add_argument("--bp-worktree", metavar="PATH", dest="bp_worktree", help="With --branch-pointer-append: worktree path (or null).")
    parser.add_argument("--bp-session", metavar="SESSION", dest="bp_session", help="With --branch-pointer-append: owning session label.")
    parser.add_argument("--bp-no-push", action="store_true", dest="bp_no_push", help="With --branch-pointer-append/update: skip the FF-push to dev (local-only write).")
    parser.add_argument("--bp-local", action="store_true", dest="bp_local", help="With --branch-pointer-update/query/list: read from local file, not dev's copy.")
    parser.add_argument("--method-trial", dest="method_trial", metavar="ACTION", help="Methodology trial (open|observe|verdict|status|report); args as JSON via --mt-args. MCP: noctus.dev.method_trial. KB § PATTERNS/common/method-trials.md.")
    parser.add_argument("--mt-args", dest="mt_args", metavar="JSON", default=None, help="With --method-trial: JSON object of the action's arguments (slug, target, hypothesis, metrics, ...).")
    parser.add_argument("--bp-terminal", action="store_true", dest="bp_terminal", help="With --branch-pointer-list: include terminal statuses (shipped/canceled/stale).")
    parser.add_argument("--transcription-submit", metavar="PATH", dest="transcription_submit", help="Upload a local file to the platform transcription API; prints the 202 body. Needs NOCTUS_TRANSCRIPTION_TOKEN. MCP: noctus.transcription.submit.")
    parser.add_argument("--transcription-get", metavar="ID", dest="transcription_get", help="Fetch a transcription job by id. MCP: noctus.transcription.get.")
    parser.add_argument("--transcription-transcribe", metavar="PATH", dest="transcription_transcribe", help="Submit a file and poll until terminal/timeout. MCP: noctus.transcription.transcribe.")
    parser.add_argument("--transcription-batch", nargs=2, metavar=("SRC_DIR", "OUT_DIR"), dest="transcription_batch", help="Transcribe every *.mp3 in SRC_DIR into OUT_DIR/<stem>.txt|.json (resumable, <=3 in flight, honours 429). MCP: noctus.transcription.batch.")
    parser.add_argument("--transcription-idioma", metavar="LANG", default="pt", dest="transcription_idioma", help="With --transcription-submit/-transcribe: language (default pt).")
    parser.add_argument("--transcription-rotulo", metavar="TEXT", dest="transcription_rotulo", help="With --transcription-submit/-transcribe: optional label (<=120 chars).")
    parser.add_argument("--transcription-segmentos", action="store_true", dest="transcription_segmentos", help="With --transcription-submit: also return timed segments.")
    parser.add_argument("--transcription-timeout", metavar="SECONDS", type=float, default=3600, dest="transcription_timeout", help="--transcription-transcribe: client-side wait budget. --transcription-batch: NO-PROGRESS window -- stops only when nothing is accepted or finished for this long (default 3600).")
    parser.add_argument("--source-register", action="store_true", help="Source-reliability register (skill noc-research): read the folded per-source view or log one event. MCP: noctus.dev.source_register.")
    parser.add_argument("--source-register-confirm", action="store_true", help="With --source-register --source-register-action log: append (a write). Without it, dry-run only.")
    for _sr in ("action", "query", "tier-filter", "source", "outcome", "tier", "label", "claim", "evidence", "question", "note", "by", "events"):
        parser.add_argument(f"--source-register-{_sr}", default="read" if _sr == "action" else "", dest=f"source_register_{_sr.replace('-', '_')}", help=f"With --source-register: the {_sr} argument.")
    parser.add_argument("--source-register-limit", type=int, default=50, dest="source_register_limit", help="With --source-register: max rows on read.")
    parser.add_argument("--source-register-allow-stale-toolkit", action="store_true", help="With --source-register: bypass the toolkit-staleness fresh-subprocess hop (escape hatch).")
    parser.add_argument("--supabase-breaker", action="store_true", help="Supabase request breaker over prod Redis: status | rearm | trip (independent of Supabase). MCP: noctus.dev.supabase_breaker.")
    for _sb in ("action", "source", "product", "reason", "by", "ssh-host"):
        parser.add_argument(f"--supabase-breaker-{_sb}", default="status" if _sb == "action" else ("noctus-vps" if _sb == "ssh-host" else ""), dest=f"supabase_breaker_{_sb.replace('-', '_')}", help=f"With --supabase-breaker: the {_sb} argument.")
    parser.add_argument("--supabase-breaker-confirm", action="store_true", help="With --supabase-breaker: apply (a write). Without it, dry-run only.")
    parser.add_argument("--supabase-breaker-allow-stale-toolkit", action="store_true", help="With --supabase-breaker: bypass the toolkit-staleness fresh-subprocess hop (escape hatch).")
    parser.add_argument("--waha-instance-owner-hand", nargs=2, metavar=("ACTION", "LINE"), dest="waha_instance_owner_hand", help="OWNER ONLY, by hand, in a Terminal.app window (D49): run as `PATH=/usr/bin:/bin:/usr/sbin:/sbin:$PATH mcp/noctusai/.venv/bin/python mcp/noctusai/cli.py --waha-instance-owner-hand apply <line>`. provision|apply ONE `personal: true` WAHA line that noctus.dev.waha_instance refuses for every agent. Refuses without an interactive TTY, inside an agent harness (CLAUDECODE / CLAUDE_CODE_*), unless the shell's parent is macOS Terminal.app ONLY, judged on its real image + code signature read from the kernel (only system shells/login in between, the app started by launchd, every process started after its parent), with PYTHON*/DYLD_* unset, PATH starting /usr/bin:/bin and no other process on the tty, on any policy other than the strict read-only shadow shape or one the VPS checkout does not declare identically; you TYPE the line name and CONFIRMO on /dev/tty. Every attempt is audited (waha-owner-hand.ndjson). Deliberately NOT an MCP tool. KB § CONTEXT/INTEGRATIONS/whatsapp.md § 6a.")
    parser.add_argument("--waha-owner-hand-host", default="noctus-vps", dest="waha_owner_hand_host", help="With --waha-instance-owner-hand: the SSH host alias of the VPS (default noctus-vps).")
    parser.add_argument("--supabase-request-budget", action="store_true", help="Measure Supabase request volume from the project's edge logs (ok|warn|critical|unknown; needs SUPABASE_ACCESS_TOKEN). MCP: noctus.dev.supabase_request_budget.")
    parser.add_argument("--srb-window-hours", type=float, default=1.0, help="With --supabase-request-budget: window in hours (max 24).")
    parser.add_argument("--srb-start", default=None, help="With --supabase-request-budget: ISO start (use with --srb-end).")
    parser.add_argument("--srb-end", default=None, help="With --supabase-request-budget: ISO end (use with --srb-start).")
    parser.add_argument("--photo-label-dataset", action="store_true", help="Label real-estate photos (room type + quality/edit attributes) with the vision registry row fotos.rotular (Anthropic); resumable CSV. MCP: noctus.dev.photo_label_dataset.")
    for _f, _h in (("out-csv", "output CSV (required; resumable)"), ("csv-in", "input CSV with a `file` column"),
                   ("photos-dir", "directory globbed recursively for jpg/jpeg/png/webp"), ("base-dir", "base for relative `file` paths"),
                   ("concurrency", "parallel calls (default 3, max 8)"), ("limit", "max photos this run")):
        parser.add_argument(f"--photo-label-dataset-{_f}", default=None, help=f"With --photo-label-dataset: {_h}.")
    parser.add_argument("--photo-label-dataset-run", action="store_true", help="With --photo-label-dataset: really label (dry_run=False). Needs --photo-label-dataset-confirm.")
    parser.add_argument("--photo-label-dataset-confirm", action="store_true", help="With --photo-label-dataset: apply (a write). Without it, dry-run only.")
    parser.add_argument("--photo-label-dataset-allow-stale-toolkit", action="store_true", help="With --photo-label-dataset: bypass the toolkit-staleness fresh-subprocess hop (escape hatch).")
    parser.add_argument("--bg-process", action="store_true", help="Safety net for THIS session's own background processes (list/declare/undeclare/salvage/stop). MCP: noctus.dev.bg_process.")
    parser.add_argument("--bg-process-action", default="list", help="With --bg-process: list|declare|undeclare|salvage|stop.")
    parser.add_argument("--bg-process-pid", type=int, default=None, help="With --bg-process: target pid.")
    parser.add_argument("--bg-process-purpose", default="", help="With --bg-process action=declare: what the long-lived process is for.")
    parser.add_argument("--bg-process-reason", default="", help="With --bg-process action=salvage|stop: why it is being stopped.")
    parser.add_argument("--bg-process-learnings", default="", help="With --bg-process action=salvage|stop: the learnings line.")
    parser.add_argument("--bg-process-term-grace-s", type=float, default=10.0, help="With --bg-process action=stop: seconds to wait after TERM before KILL.")
    parser.add_argument("--bg-process-session-id", default=None, help="With --bg-process: session id (default CLAUDE_CODE_SESSION_ID).")
    parser.add_argument("--bg-process-confirm", action="store_true", help="With --bg-process: apply a write (declare/undeclare/salvage/stop). Without it, dry-run only.")
    parser.add_argument("--bg-process-allow-stale-toolkit", action="store_true", help="With --bg-process: bypass the toolkit-staleness fresh-subprocess hop (escape hatch).")
    parser.add_argument("--platform-service-key", action="store_true", help="Issue/list/revoke/rotate a platform service key (noc_, issuer noctus-platform, scope platform:admin); mint/rotate print the secret ONCE. MCP: noctus.dev.platform_service_key.")
    parser.add_argument("--platform-service-key-action", default="list", choices=["list", "mint", "revoke", "rotate"], help="With --platform-service-key: the action (default list).")
    parser.add_argument("--platform-service-key-org-id", default="", help="With --platform-service-key: the org that owns the key (UUID).")
    parser.add_argument("--platform-service-key-label", default="", help="With --platform-service-key action=mint: the key name (actor service:<label>).")
    parser.add_argument("--platform-service-key-token-id", default="", help="With --platform-service-key action=revoke|rotate: the key id.")
    parser.add_argument("--platform-service-key-scopes", default="", help="With --platform-service-key action=mint: comma-separated scopes (default platform:admin).")
    parser.add_argument("--platform-service-key-expires-in-days", type=int, default=None, help="With --platform-service-key action=mint: expiry in days (omit = no expiry).")
    parser.add_argument("--platform-service-key-product", default="social-wiring", help="With --platform-service-key: the product whose api_tokens holds the key.")
    parser.add_argument("--platform-service-key-confirm", action="store_true", help="With --platform-service-key: apply (a write). Without it, dry-run only.")
    parser.add_argument("--platform-service-key-allow-stale-toolkit", action="store_true", help="With --platform-service-key: bypass the toolkit-staleness fresh-subprocess hop (escape hatch).")
    parser.add_argument("--agent-watch", action="store_true", help="Poll THIS session's background agents; exit on the first stall suspect / all finished / timeout (launch in the background after dispatch). MCP: noctus.dev.agent_watch.")
    parser.add_argument("--agent-watch-session-id", default=None, help="With --agent-watch: session id (default CLAUDE_CODE_SESSION_ID).")
    parser.add_argument("--agent-watch-ids", default="", help="With --agent-watch: comma-separated agent ids to watch (default: every running agent).")
    parser.add_argument("--agent-watch-poll-s", type=float, default=30.0, help="With --agent-watch: seconds between scans (5-300).")
    parser.add_argument("--agent-watch-max-runtime-s", type=float, default=3600.0, help="With --agent-watch: exit with status=timeout after this many seconds (max 4h).")
    parser.add_argument("--agent-watch-stall-s", type=float, default=None, help="With --agent-watch: override the generating-phase stall threshold (default 240, env NOCTUS_AGENT_STALL_S).")
    parser.add_argument("--agent-watch-once", action="store_true", help="With --agent-watch: one snapshot, no polling.")
    parser.add_argument("--skill-vet-scan", metavar="DIR", default=None, help="Static pre-scan of a DOWNLOADED, untrusted skill/agent/framework candidate DIR for vendored-skills §3 red flags + footprint inventory; never executes. No hits is NOT safe. MCP: noctus.dev.skill_vet_scan.")
    parser.add_argument("--ac-matrix", metavar="SPEC_PATH", default=None, help="AC <-> test <-> commit matrix for the spec at SPEC_PATH (repo-relative): tests and AC: commits per criterion + untested/uncommitted/orphans. Report only, exit 0. MCP: noctus.dev.ac_matrix.")
    parser.add_argument("--ac-matrix-range", metavar="GIT_RANGE", default=None, help="With --ac-matrix: git range to read commits from (default: origin/dev commits carrying `Spec: <spec>`).")
    parser.add_argument("--deploy-dora", action="store_true", help="READ-ONLY DORA delivery metrics from the deploys.ndjson ledger (origin/ledgers; one row per confirmed --deploy-image run): deploy frequency per ISO week, change fail rate (rows-only lower bound), lead time commit -> deployed row. status ok | unmeasured | error. MCP: noctus.dev.deploy_dora. KB § PATTERNS/devops/sre-craft-canon.md §8.")
    parser.add_argument("--process-cost", action="store_true", help="READ-ONLY report: findings opened vs closed, wall commits, auto-loaded context (KB § PATTERNS/common/methodology-gc.md).")
    parser.add_argument("--release-risk", action="store_true", help="READ-ONLY risk tier (auto|owner) of a landed range with the reasons (migration, exposure surface, route, money, auth/legal, outbound messages, data deletion, infra config, unclassified) and the products whose image changes. Fail-closed. Range: --release-risk-base..--release-risk-tip (default origin/prod..origin/main). MCP: noctus.dev.release_risk. KB § PATTERNS/devops/release-steward.md § 10.")
    parser.add_argument("--release-risk-base", default="origin/prod", help="With --release-risk: range base (default origin/prod).")
    parser.add_argument("--release-risk-tip", default="origin/main", help="With --release-risk: range tip (default origin/main).")
    parser.add_argument("--auto-cut", metavar="ACTION", choices=["status", "tick", "resume"], help="The steward's risk-judged cut: tick classifies prod..candidate and, for tier `auto` with a clean predeploy_check, blesses + promotes, then deploys the changed products once the prod image is built (DRY unless --auto-cut-confirm; confirm needs the steward lease). Tier `owner` is HELD with one line. status shows state; resume clears `paused`. Kill switch: NOCTUS_AUTO_CUT=off or ~/.noctus/auto-cut.off. MCP: noctus.dev.auto_cut. KB § PATTERNS/devops/release-steward.md § 10.")
    parser.add_argument("--auto-cut-confirm", action="store_true", help="With --auto-cut tick: actually bless/promote/deploy (production). Without it, plan only.")
    parser.add_argument("--release-escalation", metavar="ACTION", choices=["record", "report"], help="Release-lane escalation telemetry: record one row each time a question goes to the owner (--escalation-kind, --escalation-category, --escalation-summary [--escalation-slug]); report counts per category + the questions the rubric does not own. MCP: noctus.dev.release_escalation. KB § PATTERNS/devops/release-steward.md § 10.")
    parser.add_argument("--escalation-kind", default="question", choices=["question", "hold"], help="With --release-escalation record.")
    parser.add_argument("--escalation-category", default="other", help="With --release-escalation record: money|prod_schema_data|messages_to_people|new_exposure_surface|legal_consent|product_scope|infra_config|unclassified|predeploy_not_clean|process|other.")
    parser.add_argument("--escalation-summary", default="", help="With --release-escalation record: one line saying what was escalated.")
    parser.add_argument("--escalation-slug", default=None, help="With --release-escalation record: the request slug it concerns.")
    parser.add_argument("--owner-digest", action="store_true", help="READ-ONLY draft of the owner digest: what landed on origin/dev and why (KB § PATTERNS/common/cognitive-debt.md).")
    parser.add_argument("--owner-digest-hours", type=float, default=24, help="With --owner-digest: window in hours (default 24).")
    parser.add_argument("--deploy-dora-weeks", type=int, default=12, help="With --deploy-dora: window in ISO weeks, current week included (default 12).")
    parser.add_argument("--deploy-dora-product", default=None, help="With --deploy-dora: only this product's rows.")
    parser.add_argument("--fold-eval", action="store_true", help="Fold-eval harness (Part A): golden tasks x configs in throwaway worktrees via headless Claude Code. MCP: noctus.dev.fold_eval.")
    parser.add_argument("--fold-eval-action", default="manifest", help="With --fold-eval: manifest|plan|run|batch|report.")
    parser.add_argument("--fold-eval-task", default=None, help="With --fold-eval --fold-eval-action run: task id or slug.")
    parser.add_argument("--fold-eval-tasks", default=None, help="With plan/batch: comma-separated task ids/slugs (default all).")
    parser.add_argument("--fold-eval-config", default="A", help="With run: config A|B-ops-steward-fold.")
    parser.add_argument("--fold-eval-configs", default=None, help="With plan/batch: comma-separated configs.")
    parser.add_argument("--fold-eval-repeat", type=int, default=1, help="With run: repeat number (label).")
    parser.add_argument("--fold-eval-repeats", type=int, default=2, help="With plan/batch: repeats per task x config.")
    parser.add_argument("--fold-eval-max-runs", type=int, default=1, help="With run/batch: refuse a plan larger than this.")
    parser.add_argument("--fold-eval-model", default=None, help="With run/batch: claude model alias for the agent run.")
    parser.add_argument("--fold-eval-max-budget-usd", type=float, default=6.0, help="With run/batch: per-run spend cap.")
    parser.add_argument("--fold-eval-timeout-s", type=float, default=1800, help="With run/batch: per-run timeout.")
    parser.add_argument("--fold-eval-no-judge", action="store_true", help="With run/batch: skip the (d)/(e) judge call.")
    parser.add_argument("--fold-eval-keep-worktree", action="store_true", help="With run/batch: keep the trial worktree.")
    parser.add_argument("--fold-eval-trial-slug", default=None, help="With run/batch: method_trial slug (default fold-eval-baseline for config A).")
    parser.add_argument("--fold-eval-rerun", action="store_true", help="With batch: re-run everything (default resumes: valid results skipped, killed/timeout runs marked _invalid-*); earlier valid results move to _invalid-superseded-*.")
    parser.add_argument("--fold-eval-confirm", action="store_true", help="With --fold-eval run/batch: apply (a write: paid agent runs). Without it, plan only.")
    parser.add_argument("--fold-eval-allow-stale-toolkit", action="store_true", help="With --fold-eval: bypass the toolkit-staleness fresh-subprocess hop (escape hatch).")
    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()
    # `--apply` is shared by several mode flags; alone it would silently do nothing.
    if args.apply and not (args.async_handlers_to_def or args.auto_improvement_propose_resolve_when or args.auto_improvement_sweep):
        parser.error("--apply needs a mode flag: --async-handlers-to-def, --auto-improvement-propose-resolve-when or --auto-improvement-sweep")
    # Harness mod fast path: runs on every Claude turn (<400 ms budget), so it
    # returns BEFORE the env bootstrap + banner + worktree rebind below. It needs
    # none of them (refs-only git + local caches; --hs-cwd carries the tree).
    if args.harness_status:
        from tools.noctus.dev.harness_status import harness_status
        print(json.dumps(harness_status(full=args.hs_full, cwd=args.hs_cwd), default=str))
        sys.exit(0)

    if args.harness_panel:
        from tools.noctus.dev.harness_status import harness_panel
        _r = harness_panel(args.harness_panel)
        print(json.dumps(_r, default=str))
        sys.stdout.flush()
        # os._exit: a budget-abandoned daemon thread must not hold the process open.
        os._exit(0 if _r.get("status") == "ok" else 1)

    if args.harness_claim_worktree:
        from tools.noctus.dev.harness_status import harness_claim_worktree
        try:
            _payload = json.loads(sys.stdin.read())
        except json.JSONDecodeError:
            _payload = None
        _r = harness_claim_worktree(_payload)
        print(json.dumps(_r, default=str))
        sys.exit(1 if _r.get("status") == "error" else 0)

    if args.harness_route:
        from tools.noctus.dev.harness_status import harness_route
        try:
            _payload = json.loads(sys.stdin.read())
        except json.JSONDecodeError as _exc:
            _payload = {"prompt": None}
        print(json.dumps(harness_route(_payload), default=str))
        sys.exit(0)

    if args.harness_event:
        from tools.noctus.dev.harness_status import harness_event
        try:
            _payload = json.loads(sys.stdin.read())
        except json.JSONDecodeError as _exc:
            _r = {"status": "error", "error": f"stdin is not valid JSON: {_exc}"}
        else:
            _r = harness_event(_payload)
        print(json.dumps(_r, default=str))
        sys.exit(0 if _r.get("status") == "logged" else 1)

    # If the caller passed an explicit worktree path, override the module-level
    # `settings.REPO_ROOT` / `settings.PRODUCTS_DIR` BEFORE any `tools.*` module
    # is lazily imported. Every tool that does `from settings import REPO_ROOT,
    # PRODUCTS_DIR` snapshots the value at import time — so the override has to
    # land before those imports fire. Tool imports are guarded by the
    # `elif args.<flag>:` branches below, so they happen after this block.
    #
    # Engineers calling from a worktree (`python mcp/noctusai/cli.py --review
    # --product P --worktree-path /path/to/worktree`) used to need to symlink
    # or shell out to `run_review(products_dir=...)` directly. This closes the
    # gap surfaced by Engineers AAA + BBB + ZZ during keeper-trio Wave 1.
    if args.worktree_path:
        wt = Path(args.worktree_path).expanduser().resolve()
        if not wt.is_dir():
            print(f"  {RED}Error:{RESET} --worktree-path is not a directory: {wt}")
            sys.exit(2)
        import settings as _settings_mod
        _settings_mod.REPO_ROOT = wt
        _settings_mod.PRODUCTS_DIR = wt / "products"
        # Surface the override loudly — every later command reports against the
        # worktree, not noc; the operator should see exactly what was rebound.
        # Also-item (compliance review, 2026-09-24): stderr, not stdout — the
        # same reasoning as F2's banner/logging move: a `--json` caller's
        # stdout parse must be exact (only the JSON payload), and this line
        # is diagnostic, not data.
        if not HOOK_QUIET:
            print(f"  {YELLOW}worktree override:{RESET} REPO_ROOT={wt}", file=sys.stderr)

    # Load the repo's `.env` into THIS process — the CLI/hooks leg of the
    # shared server+CLI credential bootstrap (`env_bootstrap.py`). The MCP
    # server has loaded its own `.env` at import time since 2026-08-31; the
    # CLI never did, so any DB-backed keeper invoked via `scripts/hooks/*`
    # (e.g. `--check-migration-applied-ledger-drift`) SKIPped for want of a
    # credential the server resolved fine. Runs AFTER the `--worktree-path`
    # override above — `settings.REPO_ROOT` may legitimately point at a
    # worktree here (a worktree carries no `.env` of its own;
    # `env_bootstrap.load_repo_env` falls back to the PRIMARY checkout via
    # `git rev-parse --git-common-dir`) — and BEFORE any tool branch below
    # can touch a DB-backed credential.
    from settings import REPO_ROOT as _env_repo_root
    from env_bootstrap import load_repo_env
    load_repo_env(_env_repo_root)

    # stderr (2026-09-24, NOC-REMEDIATE[cli-stdout-log-noise] fix, paired with
    # the auto_configure_for_cli(use_stderr=True) change above): this banner
    # printed unconditionally on EVERY dispatch, ahead of whatever
    # `print(json.dumps(...))` a flag below emits — the other half of the
    # stdout noise a machine parser had to work around.
    if not HOOK_QUIET:
        print(f"\n{BOLD}╔══════════════════════════════════════════════════════════╗{RESET}", file=sys.stderr)
        print(f"{BOLD}║                NoctusAI Dev Toolkit                      ║{RESET}", file=sys.stderr)
        print(f"{BOLD}╚══════════════════════════════════════════════════════════╝{RESET}\n", file=sys.stderr)

    if args.validate:
        from tools.noctus.dev.compliance import check_all_products
        score, issues = check_all_products()
        color = GREEN if score == 100 else RED
        print(f"  {BOLD}Score: {color}{score}/100{RESET}  |  Issues: {len(issues)}")
        for i in issues:
            # Per-product checks key on `product`; the global checks
            # (phase-state, dispatch-routing, out-of-contract trees, …) key on
            # a file/path instead — label by whichever scope the issue carries.
            scope = i.get("product") or i.get("file") or i.get("path") or "global"
            print(f"    {RED}[{i['severity']}]{RESET} {scope}: {i['issue']}")

    elif args.check_phase_state:
        from tools.noctus.dev.compliance import check_phase_state_consistency
        issues = check_phase_state_consistency()
        if not issues:
            print(f"  {GREEN}✓ §6 ↔ §11 phase-state consistency clean.{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} phase-state consistency issue(s) found:{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['product']} — {i['issue']}")
        print(
            f"\n  {BOLD}Fix the §6 live state before committing.{RESET}\n"
            f"  Per `KB § PATTERNS/project-execution.md § 2 Self-check before claiming a phase is done`."
        )
        sys.exit(1)

    elif args.check_outlined:
        import subprocess as _sp
        from tools.noctus.dev.compliance import check_files_outlined
        from settings import REPO_ROOT  # honours the line-144 worktree override
        staged = [
            ln for ln in _sp.run(
                ["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR"],
                capture_output=True, text=True,
            ).stdout.splitlines()
            if ln.strip()
        ]
        src = [REPO_ROOT / f for f in staged
               if f.rsplit(".", 1)[-1] in {"py", "pyi", "ts", "tsx", "js", "jsx", "mjs", "cjs"}]
        issues = check_files_outlined(paths=src) if src else []
        if not issues:
            print(f"  {GREEN}✓ All staged source files are AST-outline-able.{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} staged file(s) NOT AST-outline-able:{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        print(
            f"\n  {BOLD}Fix the parse error before committing.{RESET}\n"
            f"  Per `KB § PATTERNS/ast.md § Always-outline-able platform`."
        )
        sys.exit(1)

    elif args.scan_outlined:
        from tools.noctus.dev.compliance import check_files_outlined
        issues = check_files_outlined()
        if not issues:
            print(f"  {GREEN}✓ Whole platform is AST-outline-able (zero un-outline-able files).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} un-outline-able file(s) platform-wide:{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(1)

    elif args.check_claude_md_router:
        from tools.noctus.dev.compliance import check_claude_md_router
        issues = check_claude_md_router()
        if not issues:
            print(f"  {GREEN}✓ CLAUDE.md router discipline clean.{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} CLAUDE.md router issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        print(
            f"\n  {BOLD}Keep CLAUDE.md pointer-only: §1 = rule + `→` pointer (one line); bodies in KB / a skill.{RESET}\n"
            f"  Per `KB § PATTERNS/claude-md-router-discipline.md`."
        )
        sys.exit(1)

    elif args.check_detector_has_regression_test:
        from tools.noctus.dev.compliance import check_detector_has_regression_test
        _wt = getattr(args, "worktree_path", None)
        issues = check_detector_has_regression_test(Path(_wt) if _wt else None)
        if not issues:
            print(f"  {GREEN}✓ every check_* detector has a regression test.{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} detector(s) without a regression test:{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['issue']}")
        sys.exit(1)

    elif args.check_memory_md_index:
        from tools.noctus.dev.compliance import check_memory_md_index
        issues = check_memory_md_index()
        if not issues:
            print(f"  {GREEN}✓ MEMORY.md index discipline clean.{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} MEMORY.md index issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        print(
            f"\n  {BOLD}Keep MEMORY.md entries tight: title + pointer + one recall hook (+ wikilinks).{RESET}\n"
            f"  Per `KB § PATTERNS/claude-md-router-discipline.md` (sibling pattern)."
        )
        sys.exit(1)

    elif args.refresh_keeper_cache:
        from tools.noctus.dev.cache_backend import acquire_refresh_lock
        with acquire_refresh_lock("keeper-patterns") as _ok:
            if not _ok:
                print(f"  {GREEN}✓ keeper-pattern refresh skipped — another process holds the lock.{RESET}")
                sys.exit(0)
            from tools.noctus.dev import keeper_pattern_cache as kpc
            r = kpc.refresh(force=args.force)
        if r["status"] == "in-sync":
            print(f"  {GREEN}✓ keeper-pattern cache in-sync (source_sha={r['source_sha'][:12]}; --force to rebuild).{RESET}")
        else:
            print(f"  {GREEN}✓ keeper-pattern cache rebuilt — {r['rows_written']} rows (source_sha={r['source_sha'][:12]}).{RESET}")
        sys.exit(0)
    elif args.keeper_pattern_lookup:
        from tools.noctus.dev import keeper_pattern_cache as kpc
        arg = args.keeper_pattern_lookup
        # File-path heuristic vs keeper-name: a path-shaped arg gets file_path, else keeper_name.
        rows = kpc.lookup(file_path=arg) if "/" in arg or arg.endswith(".md") else kpc.lookup(keeper_name=arg)
        if not rows:
            print(f"  {YELLOW}(no patterns matched '{arg}'){RESET}")
            sys.exit(0)
        print(f"  {GREEN}✓ {len(rows)} pattern row(s) for '{arg}':{RESET}")
        for r in rows[:30]:
            sev = r.get("severity") or "—"
            print(f"    [{sev}] {r['keeper_name']} ({r['pattern_kind']}) — {r['source_file']}:{r['source_line']}")
            if r.get("pattern_value"):
                preview = r["pattern_value"][:120].replace("\n", " ⏎ ")
                print(f"        {preview}{'…' if len(r['pattern_value']) > 120 else ''}")
        if len(rows) > 30:
            print(f"    … and {len(rows) - 30} more")
        sys.exit(0)
    elif args.check_keeper_cache_freshness:
        from tools.noctus.dev.compliance import check_keeper_cache_freshness
        issues = check_keeper_cache_freshness()
        if not issues:
            print(f"  {GREEN}✓ keeper-pattern cache fresh (mirrors compliance.py).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} keeper-cache-freshness issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(1)
    elif args.refresh_agent_context_cache:
        from tools.noctus.dev.cache_backend import acquire_refresh_lock
        with acquire_refresh_lock("agent-context") as _ok:
            if not _ok:
                print(f"  {GREEN}✓ agent-context refresh skipped — another process holds the lock.{RESET}")
                sys.exit(0)
            from tools.noctus.dev import agent_context_cache as acc
            r = acc.refresh(force=args.force, agent_name=args.agent)
        scope = f" (agent={args.agent})" if args.agent else ""
        if r["status"] == "in-sync":
            print(f"  {GREEN}✓ agent-context cache in-sync{scope} ({len(r['skipped'])} agent(s) skipped; --force to rebuild).{RESET}")
        else:
            print(f"  {GREEN}✓ agent-context cache rebuilt{scope} — refreshed {len(r['refreshed'])} agent(s), {r['rows_written']} rows.{RESET}")
            if r["refreshed"]:
                print(f"    refreshed: {', '.join(r['refreshed'])}")
        sys.exit(0)
    elif args.agent_context:
        from tools.noctus.dev import agent_context_cache as acc
        b = acc.lookup(args.agent_context)
        if not b.get("ok"):
            print(f"  {RED}✗ {b.get('error', 'lookup failed')}{RESET}")
            sys.exit(1)
        print(f"  {GREEN}✓ agent `{b['agent_name']}` bundle (bundle_sha={b['bundle_sha'][:12]}, cached_at={b['cached_at']}):{RESET}")
        print(f"    body: {len(b['body'])} chars")
        print(f"    owned_kb: {len(b['owned_kb'])} doc(s)")
        for o in b["owned_kb"][:5]:
            extract_first_line = (o["extract"].splitlines()[0] if o["extract"] else "(empty)")[:80]
            print(f"      · {o['path']} → {extract_first_line}")
        if len(b["owned_kb"]) > 5:
            print(f"      … and {len(b['owned_kb']) - 5} more")
        sys.exit(0)
    elif args.check_agent_context_cache_freshness:
        from tools.noctus.dev.compliance import check_agent_context_cache_freshness
        issues = check_agent_context_cache_freshness()
        if not issues:
            print(f"  {GREEN}✓ agent-context cache fresh (each agent's bundle_sha matches live).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} agent-context-cache-freshness issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(1)
    elif args.refresh_auto_improvement_cache:
        from tools.noctus.dev.cache_backend import acquire_refresh_lock
        with acquire_refresh_lock("auto-improvement") as _ok:
            if not _ok:
                print(f"  {GREEN}✓ auto-improvement refresh skipped — another process holds the lock.{RESET}")
                sys.exit(0)
            from tools.noctus.dev import auto_improvement as ai
            # 2026-09-18: `worktree_path` was silently dropped here — unlike
            # `agent_context_cache`'s AGENTS_DIR (which follows the global
            # `--worktree-path` -> settings.REPO_ROOT rebind above), this
            # module's `LEDGER_PATH` is pinned to `settings.LEDGER_ROOT`,
            # which DELIBERATELY unwraps the worktree boundary back to the
            # primary checkout (ledger durability — see LEDGER_ROOT's own
            # docstring) and is IMMUNE to that rebind. So a bare
            # `--refresh-auto-improvement-cache --worktree-path <wt>` refreshed
            # the cache from the PRIMARY's ndjson while the freshness check
            # (correctly worktree-scoped via `repo_root`) compared it against
            # the WORKTREE's — a structurally unsatisfiable "STALE" verdict,
            # no matter how many times the suggested remedy re-ran. Thread it.
            r = ai.refresh(force=args.force, worktree_path=ai.invoking_tree(args.worktree_path))
        if r["status"] == "in-sync":
            print(f"  {GREEN}✓ auto-improvement cache in-sync (source_sha={r['source_sha'][:12]}; --force to rebuild).{RESET}")
        else:
            print(f"  {GREEN}✓ auto-improvement cache rebuilt — {r['rows_written']} rows (source_sha={r['source_sha'][:12]}).{RESET}")
        sys.exit(0)
    elif args.auto_improvement_propose_resolve_when:
        from tools.noctus.dev import auto_improvement as ai
        res = ai.propose_resolve_when(apply=args.apply)
        mode = "DRY-RUN" if res["dry_run"] else "APPLIED"
        print(f"  {GREEN}{mode}: {len(res['proposals'])} proposal(s), {res['no_signal']} with no signal, {res['applied']} rewritten.{RESET}")
        for p_ in res["proposals"][:10]:
            print(f"    {p_['target']}  ->  {p_['resolve_when']}  (ts={p_['ts']})")
        sys.exit(0)
    elif args.auto_improvement_sweep:
        from tools.noctus.dev import auto_improvement as ai
        res = ai.sweep_learnings(confirm=args.apply)
        mode = "DRY-RUN" if res["dry_run"] else "APPLIED"
        print(f"  {GREEN}{mode}: expired={res['expired']} {res['expired_by_reason']} revived={res['revived']} "
              f"decayed={res['decayed']} live={res['live']} exempt={res['exempt']} "
              f"already_expired={res['already_expired']}{RESET}")
        for w in res["would_expire"][:5]:
            print(f"    {w['target']}  conf={w['confidence']}  last_confirmed={w['last_confirmed']}  ({w['reason']})")
        sys.exit(0 if res["ok"] else 1)
    elif args.auto_improvement_query:
        from tools.noctus.dev import auto_improvement as ai
        rows = ai.query(target=args.auto_improvement_query, open_only=True, limit=50)
        if not rows:
            print(f"  {YELLOW}(no open auto-improvement entries for '{args.auto_improvement_query}'){RESET}")
            sys.exit(0)
        print(f"  {GREEN}✓ {len(rows)} open entr(ies) for '{args.auto_improvement_query}':{RESET}")
        for r in rows:
            short = r["description"][:120].replace("\n", " ")
            print(f"    [{r['status']}] {r['kind']:11s} {r['scope']:6s} {r['target']}")
            print(f"        {short}{'…' if len(r['description']) > 120 else ''}")
            print(f"        ts={r['ts']} agent={r['agent']} source_ref={r['source_ref']}")
        sys.exit(0)
    elif args.check_auto_improvement_cache_freshness:
        from tools.noctus.dev.compliance import check_auto_improvement_cache_freshness
        issues = check_auto_improvement_cache_freshness()
        if not issues:
            print(f"  {GREEN}✓ auto-improvement cache fresh (mirrors ndjson).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} auto-improvement-cache-freshness issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(1)
    elif args.check_codification_pipeline_health:
        from tools.noctus.dev.compliance import check_codification_pipeline_health
        issues = check_codification_pipeline_health()
        if not issues:
            print(f"  {GREEN}✓ codification pipeline alive (s2 + s3 + s4 entries within thresholds).{RESET}")
            sys.exit(0)
        print(f"  {YELLOW}⚠ {len(issues)} codification-pipeline-health issue(s):{RESET}")
        for i in issues:
            print(f"    {YELLOW}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(0)  # advisory — don't fail CI on pipeline silence
    elif args.check_project_has_dispatch_routing:
        from tools.noctus.dev.compliance import check_project_has_dispatch_routing
        issues = check_project_has_dispatch_routing()
        if not issues:
            print(f"  {GREEN}✓ every PROJECT.md with §6 phases carries §4a Dispatch routing (or is grandfathered).{RESET}")
            sys.exit(0)
        print(f"  {YELLOW}⚠ {len(issues)} project-missing-dispatch-routing issue(s):{RESET}")
        for i in issues:
            print(f"    {YELLOW}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(0)  # advisory
    elif args.codify_log:
        from tools.noctus.dev.codify import codify_log
        stage, target, description = args.codify_log
        result = codify_log(
            stage=stage,
            target=target,
            description=description,
            source_ref=args.codify_source_ref,
            force=getattr(args, 'force', False),
        )
        if result.get("ok"):
            entry = result["entry"]
            print(f"  {GREEN}✓ codify_log wrote {stage} entry for target {target!r}.{RESET}")
            print(f"  ledger: {result['ledger_path']}")
            print(f"  source_ref: {entry.get('source_ref')}")
            sys.exit(0)
        print(f"  {RED}✗ codify_log refused: {result.get('error')}{RESET}")
        if result.get("missing_prereq"):
            print(f"  {RED}missing prereq: {result['missing_prereq']}{RESET}")
            print(f"  {YELLOW}override: re-run with --force (and --codify-source-ref <rationale>){RESET}")
        sys.exit(1)
    elif args.vps_exec_sql:
        from tools.noctus.dev.vps_exec_sql import exec_sql
        sql_file, container, db = args.vps_exec_sql
        from pathlib import Path as _P
        sql_path = _P(sql_file)
        if not sql_path.exists():
            print(f"  {RED}✗ SQL file not found: {sql_file}{RESET}")
            sys.exit(1)
        sql_content = sql_path.read_text(encoding="utf-8")
        result = exec_sql(
            sql=sql_content,
            container=container,
            db=db,
            user=args.vps_exec_sql_user,
            host=args.vps_exec_sql_host,
            cleanup=not args.vps_exec_sql_no_cleanup,
        )
        if result.get("ok"):
            print(f"  {GREEN}✓ exec_sql succeeded on {result['container']} / {result['db']}.{RESET}")
            if result.get("stdout"):
                print(f"  {GREEN}stdout:{RESET}")
                for line in result["stdout"].splitlines():
                    print(f"    {line}")
            if not result.get("cleanup_ok", True):
                print(f"  {YELLOW}⚠ cleanup left tmp file: {result.get('cleanup_err', '')}{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ exec_sql failed at step '{result.get('step')}': {result.get('error') or result.get('stderr', '').strip()}{RESET}")
        if result.get("stderr"):
            for line in (result["stderr"] or "").splitlines():
                print(f"    {line}")
        sys.exit(result.get("returncode", 1) or 1)
    elif args.check_prod_cache_reachable:
        from tools.noctus.dev.compliance import check_prod_cache_reachable
        issues = check_prod_cache_reachable()
        if not issues:
            print(f"  {GREEN}✓ prod cache reachable (or sqlite NO-OP).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} prod-cache-reachable issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(1)
    elif args.check_cache_backend_env_matches_environment:
        from tools.noctus.dev.compliance import check_cache_backend_env_matches_environment
        issues = check_cache_backend_env_matches_environment()
        if not issues:
            print(f"  {GREEN}✓ cache backend env matches environment.{RESET}")
            sys.exit(0)
        print(f"  {YELLOW}⚠ {len(issues)} cache-backend-env issue(s):{RESET}")
        for i in issues:
            print(f"    {YELLOW}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(0)  # advisory
    elif args.check_drift_shield:
        from tools.noctus.dev.compliance import check_drift_shield
        issues = check_drift_shield()
        if not issues:
            print(f"  {GREEN}✓ drift-shield clean (no open entries touch this deploy).{RESET}")
            sys.exit(0)
        print(f"  {YELLOW}⚠ {len(issues)} drift-shield issue(s):{RESET}")
        for i in issues:
            print(f"    {YELLOW}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(0)  # advisory
    elif args.check_slip_shield:
        from tools.noctus.dev.compliance import check_slip_shield
        issues = check_slip_shield()
        if not issues:
            print(f"  {GREEN}✓ slip-shield clean (no codification slips touch this deploy).{RESET}")
            sys.exit(0)
        print(f"  {YELLOW}⚠ {len(issues)} slip-shield issue(s):{RESET}")
        for i in issues:
            print(f"    {YELLOW}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(0)  # advisory
    elif args.check_pre_deploy_gate:
        from tools.noctus.dev.compliance import check_pre_deploy_gate
        issues = check_pre_deploy_gate()
        if not issues:
            print(f"  {GREEN}✓ pre-deploy gate clean (all 4 safety keepers green).{RESET}")
            sys.exit(0)
        highs = [i for i in issues if i.get("severity") == "high"]
        warns = [i for i in issues if i.get("severity") != "high"]
        if highs:
            print(f"  {RED}✗ {len(highs)} HIGH-severity pre-deploy issue(s):{RESET}")
            for i in highs:
                print(f"    {RED}[high]{RESET} {i['file']} — {i['issue']}")
        if warns:
            print(f"  {YELLOW}⚠ {len(warns)} advisory pre-deploy issue(s):{RESET}")
            for i in warns:
                print(f"    {YELLOW}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(1 if highs else 0)
    elif args.check_waha_instances_render_sync:
        from settings import REPO_ROOT
        from tools.noctus.dev.compliance import check_waha_instances_render_sync
        issues = check_waha_instances_render_sync(repo_root=REPO_ROOT)
        if not issues:
            print(f"  {GREEN}✓ compose.waha.yml is the render of waha-instances.yml.{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} waha-instances drift issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(1)
    elif args.check_council_ledger_schema:
        from settings import REPO_ROOT
        from tools.noctus.dev.compliance import check_council_ledger_schema
        _cl_paths = [p for p in (args.paths or "").split(",") if p] or None
        issues = check_council_ledger_schema(repo_root=REPO_ROOT, paths=_cl_paths, staged=bool(getattr(args, "staged", False)))
        if not issues:
            print(f"  {GREEN}✓ council-ledger-schema: every ledger row validates and the ledger is append-only.{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} council-ledger-schema finding(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(1)
    elif args.check_decision_log_schema:
        from settings import REPO_ROOT
        from tools.noctus.dev.compliance import check_decision_log_schema
        _dl_paths = [p for p in (args.paths or "").split(",") if p] or None
        issues = check_decision_log_schema(repo_root=REPO_ROOT, paths=_dl_paths, staged=bool(getattr(args, "staged", False)))
        if not issues:
            print(f"  {GREEN}✓ decision-log-schema: every decision row validates and the log is append-only.{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} decision-log-schema finding(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(1)
    elif args.check_measurable_by_design:
        from settings import REPO_ROOT
        from tools.noctus.dev.compliance import check_measurable_by_design
        from tools.noctus.dev.gate_alignment import record_event
        _mb_paths = [p for p in (args.paths or "").split(",") if p] or None
        _mb_escapes: list = []
        issues = check_measurable_by_design(repo_root=REPO_ROOT, paths=_mb_paths, escapes_out=_mb_escapes)
        for e in _mb_escapes:  # telemetry leg: every recorded exception is an `allow` event on the gate
            record_event("keeper:check-measurable-by-design", "allow", kind="keeper", target=f"{e['file']}:{e['table']}",
                         reason=e["reason"][:200], source="escape")
            print(f"    {YELLOW}[escape]{RESET} {e['file']} {e['table']} — measurable: {e['reason']}")
        blocking = [i for i in issues if i["severity"] != "warning"]
        for i in issues:
            if i["severity"] == "warning":
                print(f"    {YELLOW}[warning]{RESET} {i['file']}:{i.get('line', 0)} — {i['issue']}")
        if not blocking:
            print(f"  {GREEN}✓ measurable-by-design: every new domain table is dated and every lifecycle has an event capture.{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(blocking)} measurable-by-design finding(s):{RESET}")
        for i in blocking:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']}:{i.get('line', 0)} — {i['issue']}")
        sys.exit(1)
    elif args.check_new_org_table_rls:
        from settings import REPO_ROOT
        from tools.noctus.dev.compliance import check_new_org_table_rls
        _org_paths = [p for p in (args.paths or "").split(",") if p] or None
        issues = check_new_org_table_rls(repo_root=REPO_ROOT, paths=_org_paths)
        if not issues:
            print(f"  {GREEN}✓ new-org-table-rls: every new org_id table enables RLS and is org-scoped or service-role-only.{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} new-org-table-rls finding(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']}:{i.get('line', 0)} — {i['issue']}")
        sys.exit(1)
    elif args.check_http_detail_echoes_exception or args.update_http_detail_echo_baseline:
        from settings import REPO_ROOT
        from tools.noctus.dev import http_detail_echo
        from tools.noctus.dev.compliance import check_http_detail_echoes_exception
        from tools.noctus.dev.gate_alignment import record_event
        if args.update_http_detail_echo_baseline:
            counts = http_detail_echo.write_baseline(REPO_ROOT, grow=args.grow)
            print(f"  baseline written: {counts} ({sum(counts.values())} total)")
            sys.exit(0)
        issues = check_http_detail_echoes_exception(repo_root=REPO_ROOT)
        stale = http_detail_echo.stale_entries(REPO_ROOT)
        if stale:  # telemetry: the backlog is draining; the baseline shrinks with --update-http-detail-echo-baseline
            print(f"  {YELLOW}note: {len(stale)} baseline entr(ies) already fixed; run --update-http-detail-echo-baseline to shrink.{RESET}")
        record_event("keeper:check-http-detail-echoes-exception", "deny" if issues else "pass", kind="keeper",
                     target="http-detail-echo",
                     reason=f"new_findings={len(issues)} baseline_size={len(http_detail_echo.load_baseline(REPO_ROOT))}")
        if not issues:
            print(f"  {GREEN}✓ no new HTTP error body echoes exception text (seed clean; product baseline respected).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} http-detail-echo finding(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']}:{i.get('line', 0)} — {i['issue']}")
        sys.exit(1)
    elif args.check_findings_fixed_on_dev:
        from tools.noctus.dev.compliance import check_findings_fixed_on_dev
        issues = check_findings_fixed_on_dev(repo_root=Path(args.worktree_path).expanduser().resolve() if args.worktree_path else None)
        if not issues:
            print(f"  {GREEN}✓ findings-fixed-on-dev clean: every fixed row's commit is on origin/dev.{RESET}"); sys.exit(0)
        print(f"  {RED}✗ {len(issues)} findings-fixed-on-dev issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(1)

    elif args.check_access_tier_routes or args.check_access_tier_tables or args.check_access_tier_streams or args.check_access_tier_fingerprint or args.check_access_tier_ledger or args.check_findings_ledgers or args.check_findings_ledger_visibility:
        from settings import REPO_ROOT
        from tools.noctus.dev.compliance import (
            check_access_tier_fingerprint, check_access_tier_ledger, check_findings_ledger_visibility, check_findings_ledgers, check_access_tier_routes, check_access_tier_streams,
            check_access_tier_tables)
        if args.check_findings_ledger_visibility:
            issues, label = check_findings_ledger_visibility(repo_root=REPO_ROOT), "findings-visibility"
        elif args.check_findings_ledgers:
            issues, label = check_findings_ledgers(repo_root=REPO_ROOT), "findings-ledger drift"
        elif args.check_access_tier_ledger:
            issues, label = check_access_tier_ledger(repo_root=REPO_ROOT), "access-tier ledger"
        elif args.check_access_tier_streams:
            issues, label = check_access_tier_streams(repo_root=REPO_ROOT), "access-tier stream"
        elif args.check_access_tier_fingerprint:
            issues, label = check_access_tier_fingerprint(repo_root=REPO_ROOT), "leak-fingerprint"
        elif args.check_access_tier_routes:
            issues = check_access_tier_routes(repo_root=REPO_ROOT)
            label = "access-tier route"
        else:
            issues = check_access_tier_tables(
                repo_root=REPO_ROOT, paths=[p for p in (args.paths or "").split(",") if p] or None)
            label = "access-tier table"
        if not issues:
            print(f"  {GREEN}✓ no new {label} violation (baseline respected).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} {label} finding(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']}:{i.get('line', 0)} — {i['issue']}")
        sys.exit(1)
    elif args.access_tier_exposure:
        from settings import REPO_ROOT
        from tools.noctus.dev import access_tier_findings, access_tiers
        if args.access_tier_exposure == "queries":
            print(json.dumps(access_tiers.EXPOSURE_QUERIES, indent=1))
            sys.exit(0)
        out = access_tiers.diff_exposure(json.loads(Path(args.access_tier_exposure).read_text(encoding="utf-8")), REPO_ROOT)
        if args.access_tier_reconcile:
            out["ledger"] = access_tier_findings.reconcile_effective(out, REPO_ROOT, found_by=args.found_by)
        print(json.dumps(out, indent=1, ensure_ascii=False))
        sys.exit(0 if out["ok"] else 1)
    elif args.findings_ledger_sarif:
        from settings import REPO_ROOT
        from tools.noctus.dev import findings_ledger
        doc = json.dumps(findings_ledger.export_sarif(args.findings_ledger_sarif, REPO_ROOT), indent=1, ensure_ascii=False)
        if getattr(args, "out", None):
            Path(args.out).write_text(doc + "\n", encoding="utf-8")
        else:
            print(doc)
        sys.exit(0)
    elif args.wake_debt:
        from settings import REPO_ROOT
        from tools.noctus.dev import wake_debt
        out = wake_debt.run(args.wake_debt, [x for x in args.wake_debt_products.split(",") if x], args.wake_debt_confirm, str(REPO_ROOT))
        print(json.dumps(out, indent=1, default=str))
        sys.exit(0 if out.get("ok") else 1)
    elif args.check_wake_debt_baseline:
        from tools.noctus.dev.compliance import check_wake_debt_baseline
        issues = check_wake_debt_baseline()
        if not issues:
            print(f"  {GREEN}✓ wake-debt-baseline: clean (shrink-only; every entry explained by a wake).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} wake-debt baseline issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('file','?')} — {i['issue']}")
        sys.exit(1)
    elif args.findings_ledger_reconcile:
        from settings import REPO_ROOT
        from tools.noctus.dev import findings_ledger
        out = findings_ledger.reconcile(args.findings_ledger_reconcile, REPO_ROOT, found_by=args.found_by)
        print(json.dumps(out, indent=1))
        sys.exit(0 if out.get("ok") else 1)
    elif args.access_tier_reconcile:
        from settings import REPO_ROOT
        from tools.noctus.dev import access_tier_findings
        print(json.dumps(access_tier_findings.reconcile(REPO_ROOT, found_by=args.found_by), indent=1))
        sys.exit(0)
    elif args.access_tier_catalog:
        from settings import REPO_ROOT
        from tools.noctus.dev import access_tiers
        print(json.dumps(access_tiers.access_tier_catalog(write=bool(getattr(args, "write", False)), worktree_path=str(REPO_ROOT)), indent=1, ensure_ascii=False))
        sys.exit(0)
    elif args.check_org_owned_definition_not_instanciavel:
        from settings import REPO_ROOT
        from tools.noctus.dev.compliance import check_org_owned_definition_not_instanciavel
        issues = check_org_owned_definition_not_instanciavel(repo_root=REPO_ROOT)
        if not issues:
            print(f"  {GREEN}✓ no org/product-owned agent definition is opened to every org.{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} org-owned definition finding(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(1)
    elif args.check_tunnel_ingress_snapshot_sync:
        # compliance snapshots REPO_ROOT at import; pass it explicitly so
        # --worktree-path is honoured (same reason as scan_wiring below).
        from settings import REPO_ROOT
        from tools.noctus.dev.compliance import check_tunnel_ingress_snapshot_sync
        issues = check_tunnel_ingress_snapshot_sync(repo_root=REPO_ROOT)
        if not issues:
            print(f"  {GREEN}✓ tunnel ingress snapshot derived from ingress.yml.{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} tunnel-ingress drift issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(1)
    elif args.check_prod_compose_hardening_parity:
        from settings import REPO_ROOT
        from tools.noctus.dev.compliance import check_prod_compose_hardening_parity
        issues = check_prod_compose_hardening_parity(repo_root=REPO_ROOT)
        if not issues:
            print(f"  {GREEN}✓ prod compose hardening blocks match the propagate source.{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} prod-compose-hardening-parity issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(1)
    elif args.check_prod_compose_env_manifest_sync:
        from settings import REPO_ROOT
        from tools.noctus.dev.compliance import check_prod_compose_env_manifest_sync
        issues = check_prod_compose_env_manifest_sync(repo_root=REPO_ROOT)
        if not issues:
            print(f"  {GREEN}✓ deploy/fleet/env.fleet.keys is in sync with the prod compose interpolation.{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} prod-compose-env-manifest-sync issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(1)
    elif args.check_db_agent_mirror_integrity:
        from settings import REPO_ROOT
        from tools.noctus.dev.compliance import check_db_agent_mirror_integrity
        issues = check_db_agent_mirror_integrity(repo_root=REPO_ROOT)
        if not issues:
            print(f"  {GREEN}✓ db-agent-mirror-integrity: every DB-source mirror equals its last export.{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} db-agent-mirror-integrity issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(1)
    elif args.agent_mirror_check:
        from settings import REPO_ROOT
        from tools.noctus.dev.agent_export import mirror_check
        out = mirror_check(repo_root=str(REPO_ROOT))
        for key, r in out["results"].items():
            if r["status"] == "current":
                print(f"  {GREEN}✓ agent mirror {key} is current ({r.get('versao')}).{RESET}")
            elif r["status"] == "stale":
                print(f"  {RED}⚠ agent mirror {key} is STALE: local {r.get('local')} < published {r.get('publicada')} — {r['fix']}.{RESET}", file=sys.stderr)
            else:
                print(f"  {RED}⚠ agent mirror {key} UNVERIFIED (not proven current): {r.get('motivo')}.{RESET}", file=sys.stderr)
        sys.exit(0)
    elif args.check_structure_constructor_parity:
        from settings import REPO_ROOT
        from tools.noctus.dev.compliance import check_structure_constructor_parity
        issues = check_structure_constructor_parity(repo_root=REPO_ROOT)
        if not issues:
            print(f"  {GREEN}✓ structure-constructor-parity: every record field reaches every constructor surface.{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} structure-constructor-parity issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(1)
    elif args.check_contract_field_provenance_map:
        from settings import REPO_ROOT
        from tools.noctus.dev.compliance import check_contract_field_provenance_map
        issues = check_contract_field_provenance_map(repo_root=REPO_ROOT)
        if not issues:
            print(f"  {GREEN}✓ contract-field-provenance-map: every contrato_gerador placeholder has a documented row.{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} contract-field-provenance-map issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('product','?')} {i['file']} — {i['issue']}")
        sys.exit(1)
    elif args.check_prod_exposure_consent:
        from tools.noctus.dev.compliance import check_prod_exposure_consent
        issues = check_prod_exposure_consent()
        if not issues:
            print(f"  {GREEN}✓ prod-exposure-consent clean (no un-consented new arrivals).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} prod-exposure-consent issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['product']} — {i['issue']}")
        sys.exit(1)
    elif args.check_contextualize_alignment:
        from tools.noctus.dev.compliance import check_contextualize_alignment
        issues = check_contextualize_alignment()
        if not issues:
            print(f"  {GREEN}✓ CONTEXTUALIZE.md aligned (pointer-only + canonical cores + roster/counts fresh vs disk).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} contextualize-alignment issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(1)
    elif args.check_keeper_delta:
        from settings import REPO_ROOT
        from tools.noctus.dev.keeper_delta import keeper_delta
        r = keeper_delta(Path(REPO_ROOT), args.keeper_delta_base_ref)
        if r["not_aggregated"]:
            print(f"  {YELLOW}⚠ changed keeper(s) not called by check_all_products (no baseline gate): "
                  f"{', '.join(r['not_aggregated'])}{RESET}")
        if r["ok"]:
            print(f"  {GREEN}✓ keeper-delta: {len(r['ran'])} changed keeper(s) "
                  f"({', '.join(r['ran']) or 'none'}) add no high/critical fingerprint vs the baseline.{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ keeper-delta: {len(r['new_fingerprints'])} NEW high/critical fingerprint(s) from "
              f"{', '.join(r['ran'])} vs tests/compliance_baseline.json:{RESET}")
        for fp in r["new_fingerprints"]:
            print(f"    {RED}{fp}{RESET}")
        sys.exit(1)
    elif args.check_eight_way_sync or args.check_seven_way_sync or args.check_six_way_sync:
        # --check-seven-way-sync and --check-six-way-sync are back-compat
        # aliases; all three routes call the same composition keeper
        # (which now covers 8 surfaces after the 7→8 promotion).
        if args.check_seven_way_sync:
            print(f"  {YELLOW}⚠ --check-seven-way-sync is deprecated → use --check-eight-way-sync.{RESET}")
        if args.check_six_way_sync:
            print(f"  {YELLOW}⚠ --check-six-way-sync is deprecated → use --check-eight-way-sync.{RESET}")
        from tools.noctus.dev.compliance import check_eight_way_sync
        issues = check_eight_way_sync()
        if not issues:
            print(f"  {GREEN}✓ 8-way sync clean (CLAUDE.md / MEMORY.md / agents / KB / CONTEXTUALIZE.md / skills / commands / cache all aligned).{RESET}")
            sys.exit(0)
        # Split by severity: warning-only issues print but don't block;
        # any high issue blocks. Preserves the pre-promotion blocking
        # behavior while honoring per-sub-keeper severities (e.g.
        # noc-graph-cache-stale is auto-recoverable, severity=warning).
        any_high = any(i.get("severity") == "high" for i in issues)
        prefix_char = "✗" if any_high else "⚠"
        prefix_color = RED if any_high else YELLOW
        # Advisory cache-staleness warnings (one per stale FILE — 150+ after a
        # busy day) collapse to ONE summary line unless --verbose /
        # NOCTUS_HOOK_VERBOSE=1: a wall of advisory lines buries the blocker.
        import os
        # `_run_composed_keeper` prefixes: eight-way-sync → cache-freshness →
        # all-cache-freshness → <sub-cache>.
        cache_prefix = "eight-way-sync-cache-freshness::all-cache-freshness-"
        verbose = args.verbose or os.environ.get("NOCTUS_HOOK_VERBOSE") == "1"
        collapsed: dict[str, int] = {}
        detail: list[str] = []
        for i in issues:
            sym = i.get("symbol", "?")
            if (not verbose and i.get("severity") != "high"
                    and sym.startswith(cache_prefix)):
                sub = sym[len(cache_prefix):].split("::", 1)[0]
                collapsed[sub] = collapsed.get(sub, 0) + 1
                continue
            sev_color = RED if i.get("severity") == "high" else YELLOW
            detail.append(f"    {sev_color}[{i['severity']}]{RESET} {i.get('file', '?')} — {i['issue']} ({sym})")
        if detail:
            print(f"  {prefix_color}{prefix_char} {len(issues)} eight-way-sync issue(s):{RESET}")
            print("\n".join(detail))
        if collapsed:
            parts = ", ".join(f"{k} {v}" for k, v in sorted(collapsed.items(), key=lambda kv: -kv[1]))
            print(f"  {YELLOW}⚠ {sum(collapsed.values())} stale cache entr(ies), advisory — NOT blocking — {parts}; "
                  f"refreshed at push (or /refresh-caches). Per-file detail: --verbose / NOCTUS_HOOK_VERBOSE=1.{RESET}")
        # Make blocking-vs-advisory unmistakable: the commit aborts ONLY on the
        # high-severity issue(s). Embedding-cache staleness is severity=warning
        # (the pre-push hook batch-refreshes them) — it never blocks, so do NOT
        # manually `--refresh-*` to "unblock" a commit. (Misreading a warning as
        # the blocker is a recurring operator-error; this line closes it.)
        n_high = sum(1 for i in issues if i.get("severity") == "high")
        n_warn = len(issues) - n_high
        if any_high:
            # Name WHAT failed and WHERE on the line people read — the symbol
            # alone (`eight-way-sync-agent-kb::?`) sent operators digging.
            blockers = "\n".join(
                f"      {i.get('symbol', '?')} — {i.get('file', '?')}: {str(i.get('issue', ''))[:200]}"
                for i in issues if i.get("severity") == "high")
            print(f"  {RED}✗ BLOCKED by {n_high} high-severity issue(s):{RESET}\n{blockers}")
            if n_warn:
                print(f"  {YELLOW}  ({n_warn} advisory warning(s) — NOT blocking; embeddings refresh at push, don't manually refresh){RESET}")
        elif detail:  # all-collapsed ⇒ the summary line above already said it
            print(f"  {YELLOW}⚠ {n_warn} advisory warning(s) — NOT blocking (commit proceeds); embeddings refresh at push.{RESET}")
        sys.exit(1 if any_high else 0)
    elif args.settle_structural_caches:
        from tools.noctus.dev.refresh_all_caches import settle_structural_caches
        r = settle_structural_caches()
        if r.get("healed"):
            print(f"  {GREEN}✓ healed-on-contact (structural, zero-OpenAI): {', '.join(r['healed'])}.{RESET}")
        else:
            print(f"  {GREEN}✓ structural caches already coherent — nothing to heal.{RESET}")
        if r.get("stale_embedding"):
            print(f"  {YELLOW}⚠ embedding cache(s) stale (OpenAI cost — refresh at push/--refresh-*): {', '.join(r['stale_embedding'])}.{RESET}")
        sys.exit(0 if r.get("ok", True) else 1)
    elif args.check_all_cache_freshness:
        from tools.noctus.dev.compliance import check_all_cache_freshness
        # Heal-on-contact: the zero-OpenAI STRUCTURAL caches self-heal whenever
        # freshness is observed (this is the universal contact point that closes
        # the post-merge-FF / out-of-commit-append / Tier-1-cross-tree gaps no
        # event-hook can catch). Embedding caches are left for the keeper to
        # warn about (OpenAI cost stays human-in-the-loop).
        # KB § PATTERNS/common/cache-auto-freshness.md § Heal-on-contact.
        from tools.noctus.dev.refresh_all_caches import settle_structural_caches
        _settled = settle_structural_caches()
        if _settled.get("healed"):
            print(f"  {GREEN}✓ healed-on-contact (structural, zero-OpenAI): "
                  f"{', '.join(_settled['healed'])}.{RESET}")
        issues = check_all_cache_freshness()
        if not issues:
            print(f"  {GREEN}✓ all 8 keeper-mirror caches fresh (keeper-patterns / agent-context / auto-improvement / code-embeddings / noc-graph / kb-embeddings / corpus-embeddings / memory-embeddings).{RESET}")
            sys.exit(0)
        # Mixed severities; report all then exit non-zero if any HIGH.
        any_high = any(i.get("severity") == "high" for i in issues)
        prefix = RED if any_high else YELLOW
        print(f"  {prefix}{'✗' if any_high else '⚠'} {len(issues)} all-cache-freshness issue(s):{RESET}")
        for i in issues:
            sev_color = RED if i.get("severity") == "high" else YELLOW
            print(f"    {sev_color}[{i['severity']}]{RESET} {i.get('file', '?')} — {i['issue']} ({i.get('symbol', '?')})")
        sys.exit(1 if any_high else 0)
    elif args.check_skills_listed_in_router:
        from tools.noctus.dev.compliance import check_skills_listed_in_router
        issues = check_skills_listed_in_router()
        if not issues:
            print(f"  {GREEN}✓ skills ↔ CLAUDE.md §2 router in sync.{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} skills-router-sync issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(1)
    elif args.check_commands_listed_in_router:
        from tools.noctus.dev.compliance import check_commands_listed_in_router
        issues = check_commands_listed_in_router()
        if not issues:
            print(f"  {GREEN}✓ commands ↔ CLAUDE.md §2 router in sync.{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} commands-router-sync issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(1)
    elif args.check_memory_embeddings_cache_freshness:
        from tools.noctus.dev import memory_embeddings as mee
        import sqlite3
        if mee._resolve_memory_dir() is None:
            print(f"  {YELLOW}⚠ no memory dir resolvable — gate is no-op.{RESET}")
            sys.exit(0)
        live_sha = mee.cache_source_sha()
        if not mee.CACHE_PATH.exists():
            print(f"  {YELLOW}⚠ memory-embeddings cache absent — run --refresh-memory-embeddings.{RESET}")
            sys.exit(1)
        try:
            conn = sqlite3.connect(str(mee.CACHE_PATH))
            cur = conn.execute("SELECT value FROM cache_meta WHERE key='source_sha'")
            row = cur.fetchone()
            conn.close()
            cached = row[0] if row else None
        except sqlite3.Error:
            cached = None
        if cached != live_sha:
            print(f"  {YELLOW}⚠ memory-embeddings stale (cached={cached!r}, live={live_sha!r}) — refresh recommended.{RESET}")
            sys.exit(1)
        print(f"  {GREEN}✓ memory-embeddings cache fresh (sha={live_sha}).{RESET}")
        sys.exit(0)
    elif args.check_corpus_embeddings_cache_freshness:
        from tools.noctus.dev import corpus_embeddings as cee
        import sqlite3
        live_sha = cee.cache_source_sha()
        if not cee.CACHE_PATH.exists():
            print(f"  {YELLOW}⚠ corpus-embeddings cache absent — run --refresh-corpus-embeddings.{RESET}")
            sys.exit(1)
        try:
            conn = sqlite3.connect(str(cee.CACHE_PATH))
            cur = conn.execute("SELECT value FROM cache_meta WHERE key='source_sha'")
            row = cur.fetchone()
            conn.close()
            cached = row[0] if row else None
        except sqlite3.Error:
            cached = None
        if cached != live_sha:
            print(f"  {YELLOW}⚠ corpus-embeddings stale (cached={cached!r}, live={live_sha!r}) — refresh recommended.{RESET}")
            sys.exit(1)
        print(f"  {GREEN}✓ corpus-embeddings cache fresh (sha={live_sha}).{RESET}")
        sys.exit(0)
    elif args.refresh_memory_embeddings:
        from tools.noctus.dev.cache_backend import acquire_refresh_lock
        with acquire_refresh_lock("memory-embeddings") as _ok:
            if not _ok:
                print(f"  {GREEN}✓ memory embeddings refresh skipped — another process holds the lock.{RESET}")
                sys.exit(0)
            _ensure_llm_configured()
            from tools.noctus.dev import memory_embeddings as mee
        r = mee.refresh(force=args.force)
        if r.get("status") == "no-memory-dir":
            print(f"  {YELLOW}⚠ {r.get('message', 'memory dir not found')}{RESET}")
        elif r["status"] == "in-sync":
            print(f"  {GREEN}✓ memory embeddings cache in-sync ({len(r['skipped'])} doc(s); --force to rebuild).{RESET}")
        elif r.get("status") == "quota_exhausted":
            print(f"  {YELLOW}⚠ memory embeddings refresh ABORTED — provider quota exhausted (insufficient_quota). Cache untouched; top up the OpenAI account.{RESET}")
        else:
            print(f"  {GREEN}✓ memory embeddings cache rebuilt — {r['rows_written']} chunks across {len(r['refreshed'])} doc(s).{RESET}")
            if r["errors"]:
                print(f"  {YELLOW}⚠ {len(r['errors'])} error(s):{RESET}")
                for e in r["errors"][:5]:
                    print(f"    {e}")
        sys.exit(0 if r["ok"] else 1)
    elif args.memory_search:
        _ensure_llm_configured()
        from tools.noctus.dev import memory_embeddings as mee
        from tools.noctus.dev._embedding_corpus import EmbeddingUnavailable
        try:
            hits = mee.search(args.memory_search, top_k=args.top_k)
        except EmbeddingUnavailable as exc:
            print(f"  {RED}✗ embedding_unavailable: {exc.provider_error} — fall back to grep memory/KB/project-history{RESET}")
            sys.exit(2)
        if not hits:
            print(f"  {YELLOW}(no hits for {args.memory_search!r} — cache empty or provider unreachable){RESET}")
            sys.exit(0)
        print(f"  {GREEN}✓ Top {len(hits)} hits for {args.memory_search!r}:{RESET}")
        for h in hits:
            print(f"  [{h['score']:.3f}] {h['path']}#{h['chunk_idx']}")
            print(f"    {h['chunk_text'][:200]!r}")
        sys.exit(0)
    elif args.refresh_corpus_embeddings:
        from tools.noctus.dev.cache_backend import acquire_refresh_lock
        with acquire_refresh_lock("corpus-embeddings") as _ok:
            if not _ok:
                print(f"  {GREEN}✓ corpus embeddings refresh skipped — another process holds the lock.{RESET}")
                sys.exit(0)
            _ensure_llm_configured()
            from tools.noctus.dev import corpus_embeddings as cee
        r = cee.refresh(force=args.force)
        if r["status"] == "in-sync":
            print(f"  {GREEN}✓ corpus embeddings cache in-sync ({len(r['skipped'])} doc(s); --force to rebuild).{RESET}")
        elif r.get("status") == "quota_exhausted":
            print(f"  {YELLOW}⚠ corpus embeddings refresh ABORTED — provider quota exhausted (insufficient_quota). Cache untouched; top up the OpenAI account.{RESET}")
        else:
            print(f"  {GREEN}✓ corpus embeddings cache rebuilt — {r['rows_written']} chunks across {len(r['refreshed'])} doc(s).{RESET}")
            if r["errors"]:
                print(f"  {YELLOW}⚠ {len(r['errors'])} error(s):{RESET}")
                for e in r["errors"][:5]:
                    print(f"    {e}")
        sys.exit(0 if r["ok"] else 1)
    elif args.corpus_search:
        _ensure_llm_configured()
        from tools.noctus.dev import corpus_embeddings as cee
        from tools.noctus.dev._embedding_corpus import EmbeddingUnavailable
        try:
            hits = cee.search(args.corpus_search, top_k=args.top_k, source_type=getattr(args, 'source_type', None))
        except EmbeddingUnavailable as exc:
            print(f"  {RED}✗ embedding_unavailable: {exc.provider_error} — fall back to grep memory/KB/project-history{RESET}")
            sys.exit(2)
        if not hits:
            print(f"  {YELLOW}(no hits for {args.corpus_search!r}){RESET}")
            sys.exit(0)
        print(f"  {GREEN}✓ Top {len(hits)} hits for {args.corpus_search!r}:{RESET}")
        for h in hits:
            print(f"  [{h['score']:.3f}] [{h['source_type']}] {h['path']}#{h['chunk_idx']}")
            print(f"    {h['chunk_text'][:200]!r}")
        sys.exit(0)
    elif args.refresh_kb_embeddings:
        from tools.noctus.dev.cache_backend import acquire_refresh_lock
        with acquire_refresh_lock("kb-embeddings") as _ok:
            if not _ok:
                print(f"  {GREEN}✓ kb embeddings refresh skipped — another process holds the lock.{RESET}")
                sys.exit(0)
            _ensure_llm_configured()
            from tools.noctus.dev import kb_embeddings as kbe
        r = kbe.refresh(force=args.force)
        if r["status"] == "in-sync":
            print(f"  {GREEN}✓ kb embeddings cache in-sync ({len(r['skipped'])} doc(s); --force to rebuild).{RESET}")
        elif r.get("status") == "quota_exhausted":
            print(f"  {YELLOW}⚠ kb embeddings refresh ABORTED — provider quota exhausted (insufficient_quota). Cache untouched; top up the OpenAI account.{RESET}")
        else:
            print(f"  {GREEN}✓ kb embeddings cache rebuilt — {r['rows_written']} chunks across {len(r['refreshed'])} doc(s).{RESET}")
            if r["errors"]:
                print(f"  {YELLOW}⚠ {len(r['errors'])} error(s):{RESET}")
                for e in r["errors"][:5]:
                    print(f"    {e}")
        sys.exit(0 if r["ok"] else 1)
    elif args.kb_search:
        _ensure_llm_configured()
        from tools.noctus.dev import kb_embeddings as kbe
        from tools.noctus.dev._embedding_corpus import EmbeddingUnavailable
        try:
            hits = kbe.search(args.kb_search, top_k=args.top_k)
        except EmbeddingUnavailable as exc:
            print(f"  {RED}✗ embedding_unavailable: {exc.provider_error} — fall back to grep memory/KB/project-history{RESET}")
            sys.exit(2)
        if not hits:
            print(f"  {YELLOW}(no hits for {args.kb_search!r} — cache empty or embedding provider unreachable){RESET}")
            sys.exit(0)
        print(f"  {GREEN}✓ Top {len(hits)} hits for {args.kb_search!r}:{RESET}")
        for h in hits:
            preview = h["chunk_text"].splitlines()[0][:80] if h["chunk_text"] else ""
            print(f"    [{h['score']:.3f}] {h['path']}#chunk{h['chunk_idx']}")
            print(f"        {preview}…")
        sys.exit(0)
    elif args.check_kb_embeddings_cache_freshness:
        # NOTE: drift-found — CLI flag historically pointed at a name that
        # never existed; the actual keeper is `check_kb_vector_canonical`.
        # Fixed in-flight as part of W2-E3' (sibling code-embeddings keeper
        # arrived; surfaced the bug). Pre-existing debt → fix on contact.
        from tools.noctus.dev.compliance import check_kb_vector_canonical
        issues = check_kb_vector_canonical()
        if not issues:
            print(f"  {GREEN}✓ kb embeddings cache fresh.{RESET}")
            sys.exit(0)
        # Warning-severity keeper — surface but don't exit non-zero (advisory layer).
        print(f"  {YELLOW}⚠ {len(issues)} kb-embeddings-cache-freshness issue(s) (warnings, not blockers):{RESET}")
        for i in issues:
            print(f"    {YELLOW}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(0)
    elif args.refresh_code_embeddings:
        from tools.noctus.dev.cache_backend import acquire_refresh_lock
        with acquire_refresh_lock("code-embeddings") as _ok:
            if not _ok:
                print(f"  {GREEN}✓ code embeddings refresh skipped — another process holds the lock.{RESET}")
                sys.exit(0)
            _ensure_llm_configured()
            from tools.noctus.dev import code_embeddings as ce
        r = ce.refresh(force=args.force)
        if r["status"] == "in-sync":
            print(f"  {GREEN}✓ code embeddings cache in-sync ({len(r['skipped'])} file(s); --force to rebuild).{RESET}")
        elif r.get("status") == "quota_exhausted":
            print(f"  {YELLOW}⚠ code embeddings refresh ABORTED — provider quota exhausted (insufficient_quota). Cache untouched; top up the OpenAI account.{RESET}")
        else:
            print(f"  {GREEN}✓ code embeddings cache rebuilt — {r['rows_written']} chunks across {len(r['refreshed'])} file(s).{RESET}")
            if r["errors"]:
                print(f"  {YELLOW}⚠ {len(r['errors'])} error(s):{RESET}")
                for e in r["errors"][:5]:
                    print(f"    {e}")
        sys.exit(0 if r["ok"] else 1)
    elif args.code_search:
        _ensure_llm_configured()
        from tools.noctus.dev import code_embeddings as ce
        from tools.noctus.dev._embedding_corpus import EmbeddingUnavailable
        try:
            hits = ce.search(args.code_search, top_k=args.top_k)
        except EmbeddingUnavailable as exc:
            print(f"  {RED}✗ embedding_unavailable: {exc.provider_error} — fall back to grep memory/KB/project-history{RESET}")
            sys.exit(2)
        if not hits:
            print(f"  {YELLOW}(no hits for {args.code_search!r} — cache empty or embedding provider unreachable){RESET}")
            sys.exit(0)
        print(f"  {GREEN}✓ Top {len(hits)} hits for {args.code_search!r}:{RESET}")
        for h in hits:
            preview = h["chunk_text"].splitlines()[0][:80] if h["chunk_text"] else ""
            label = f"{h['symbol_name']} ({h['kind']})" if h["symbol_name"] else f"({h['kind']})"
            print(f"    [{h['score']:.3f}] {h['path']} :: {label}")
            print(f"        {preview}…")
        sys.exit(0)
    elif args.check_code_embeddings_cache_freshness:
        from tools.noctus.dev.compliance import check_code_embeddings_cache_freshness
        issues = check_code_embeddings_cache_freshness()
        if not issues:
            print(f"  {GREEN}✓ code embeddings cache fresh.{RESET}")
            sys.exit(0)
        print(f"  {YELLOW}⚠ {len(issues)} code-embeddings-cache-freshness issue(s) (warnings, not blockers):{RESET}")
        for i in issues:
            print(f"    {YELLOW}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(0)
    elif args.refresh_noc_graph:
        from tools.noctus.dev.cache_backend import acquire_refresh_lock
        with acquire_refresh_lock("noc-graph") as _ok:
            if not _ok:
                print(f"  {GREEN}✓ noc-graph refresh skipped — another process holds the lock.{RESET}")
                sys.exit(0)
            from tools.noctus.dev import noc_graph_cache as ng
            r = ng.refresh(force=args.force)
        if r["status"] == "in-sync":
            print(f"  {GREEN}✓ noc-graph cache in-sync (sha={r['source_sha']}; --force to rebuild).{RESET}")
        else:
            print(f"  {GREEN}✓ noc-graph cache rebuilt — {r.get('nodes', 0)} nodes / {r.get('edges', 0)} edges in {r.get('build_seconds')}s (sha={r['source_sha']}).{RESET}")
        sys.exit(0 if r["ok"] else 1)
    elif args.check_noc_graph_cache_freshness:
        from tools.noctus.dev.compliance import check_noc_graph_cache_freshness
        issues = check_noc_graph_cache_freshness()
        if not issues:
            print(f"  {GREEN}✓ noc-graph cache fresh.{RESET}")
            sys.exit(0)
        print(f"  {YELLOW}⚠ {len(issues)} noc-graph-cache-freshness issue(s) (warnings, not blockers):{RESET}")
        for i in issues:
            print(f"    {YELLOW}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(0)
    elif args.check_graph_extractor_corpus_sanity:
        from tools.noctus.dev.compliance import check_graph_extractor_corpus_sanity
        issues = check_graph_extractor_corpus_sanity()
        if not issues:
            print(f"  {GREEN}✓ graph-extractor corpus sanity clean (all node/edge kind floors met).{RESET}")
            sys.exit(0)
        print(f"  {YELLOW}⚠ {len(issues)} graph-extractor-corpus-sanity issue(s) (warnings, not blockers):{RESET}")
        for i in issues:
            print(f"    {YELLOW}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(0)
    elif args.check_cache_uses_locking_helper:
        from tools.noctus.dev.compliance import check_cache_uses_locking_helper
        issues = check_cache_uses_locking_helper()
        if not issues:
            print(f"  {GREEN}✓ every cache connection uses apply_locking_pragmas (no raw WAL).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} raw-WAL cache connection(s) — use cache_backend.apply_locking_pragmas:{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']}:{i.get('line','?')} — {i['issue']}")
        sys.exit(1)
    elif args.check_embed_funnel_self_configures:
        from tools.noctus.dev.compliance import check_embed_funnel_self_configures
        issues = check_embed_funnel_self_configures()
        if not issues:
            print(f"  {GREEN}✓ every direct generate_embedding() call self-configures the LLM (ensure_llm_configured).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} embed call(s) without ensure_llm_configured() — the MCP-server path will raise 'LLM not configured':{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']}:{i.get('line','?')} — {i['issue']}")
        sys.exit(1)
    elif args.kb_ratify:
        from tools.noctus.dev import kb_baseline as kbb
        result = kbb.ratify(args.kb_ratify)
        if not result["ok"]:
            print(f"  {RED}✗ {result['error']}{RESET}")
            sys.exit(1)
        print(f"  {GREEN}✓ baseline ratified: {result['baseline_id']} ({result['finding_count']} finding(s)).{RESET}")
        print(f"    path: {result['path']}")
        sys.exit(0)
    elif args.kb_baseline_diff:
        from tools.noctus.dev import kb_baseline as kbb
        result = kbb.diff(against=args.kb_baseline_diff)
        if not result["ok"]:
            print(f"  {RED}✗ {result.get('error', 'diff failed')}{RESET}")
            sys.exit(1)
        bid = result.get("baseline_id") or "(none)"
        print(f"  {GREEN}✓ diff vs baseline {bid}: "
              f"new={len(result['new_findings'])} resolved={len(result['resolved_findings'])} "
              f"unchanged={result['unchanged_count']}{RESET}")
        if result.get("kb_corpus_drifted"):
            print(f"  {YELLOW}⚠ KB corpus shifted since baseline — resolved may be artifacts.{RESET}")
        sys.exit(0)
    elif args.kb_baseline_list:
        from tools.noctus.dev import kb_baseline as kbb
        baselines = kbb.list_baselines()
        if not baselines:
            print(f"  {YELLOW}(no baselines ratified yet — call --kb-ratify <reason>){RESET}")
            sys.exit(0)
        print(f"  {GREEN}✓ {len(baselines)} ratified baseline(s):{RESET}")
        for b in baselines:
            print(f"    [{b['baseline_id']}] {b['ratified_at']} — {b['finding_count']} finding(s) — {b['reason']}")
        sys.exit(0)
    elif args.check_kb_semantic_drift:
        from tools.noctus.dev.compliance import check_kb_semantic_drift
        issues = check_kb_semantic_drift()
        if not issues:
            print(f"  {GREEN}✓ kb semantic drift within threshold.{RESET}")
            sys.exit(0)
        print(f"  {YELLOW}⚠ {len(issues)} kb-semantic-drift issue(s) (warnings, not blockers):{RESET}")
        for i in issues:
            print(f"    {YELLOW}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(0)
    elif args.code_ratify:
        from tools.noctus.dev import code_baseline as cb
        result = cb.ratify(args.code_ratify)
        if not result["ok"]:
            print(f"  {RED}✗ {result['error']}{RESET}")
            sys.exit(1)
        print(f"  {GREEN}✓ code baseline ratified: {result['baseline_id']} ({result['pair_count']} pair(s)).{RESET}")
        print(f"    path: {result['path']}")
        sys.exit(0)
    elif args.code_baseline_diff:
        from tools.noctus.dev import code_baseline as cb
        result = cb.diff(against=args.code_baseline_diff)
        if not result["ok"]:
            print(f"  {RED}✗ {result.get('error', 'diff failed')}{RESET}")
            sys.exit(1)
        bid = result.get("baseline_id") or "(none)"
        print(f"  {GREEN}✓ diff vs code-baseline {bid}: "
              f"new={len(result['new_matches'])} resolved={len(result['resolved_matches'])} "
              f"unchanged={result['unchanged_count']}{RESET}")
        if result.get("code_corpus_drifted"):
            print(f"  {YELLOW}⚠ Code corpus shifted since baseline — resolved may be artifacts.{RESET}")
        sys.exit(0)
    elif args.code_baseline_list:
        from tools.noctus.dev import code_baseline as cb
        baselines = cb.list_baselines()
        if not baselines:
            print(f"  {YELLOW}(no code baselines ratified yet — call --code-ratify <reason>){RESET}")
            sys.exit(0)
        print(f"  {GREEN}✓ {len(baselines)} ratified code-baseline(s):{RESET}")
        for b in baselines:
            print(f"    [{b['baseline_id']}] {b['ratified_at']} — {b['pair_count']} pair(s) — {b['reason']}")
        sys.exit(0)
    elif args.check_code_recurrence_drift:
        from tools.noctus.dev.compliance import check_code_recurrence_drift
        issues = check_code_recurrence_drift()
        if not issues:
            print(f"  {GREEN}✓ code recurrence drift within threshold.{RESET}")
            sys.exit(0)
        print(f"  {YELLOW}⚠ {len(issues)} code-recurrence-drift issue(s) (warnings, not blockers):{RESET}")
        for i in issues:
            print(f"    {YELLOW}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(0)
    elif args.check_canonical_organ_consumption:
        from tools.noctus.dev.compliance import check_canonical_organ_consumption
        issues = check_canonical_organ_consumption()
        if not issues:
            print(f"  {GREEN}✓ canonical-organ-consumption: clean.{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} canonical-organ-consumption issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('product','?')} {i.get('file','?')} — {i['issue']}")
        blocking = any(i.get("severity") in ("high", "critical") for i in issues)
        sys.exit(1 if blocking else 0)

    elif args.check_auth_boundary_false_green:
        from tools.noctus.dev.compliance import check_auth_boundary_false_green
        issues = check_auth_boundary_false_green()
        if not issues:
            print(f"  {GREEN}✓ auth-boundary-false-green: clean.{RESET}")
            sys.exit(0)
        print(f"  {YELLOW}⚠ {len(issues)} auth-boundary-false-green issue(s) (warnings):{RESET}")
        for i in issues:
            print(f"    {YELLOW}[{i['severity']}]{RESET} {i.get('product','?')} {i.get('file','?')} — {i['issue']}")
        # severity=warning only — do NOT block commits (informational gate).
        sys.exit(0)

    elif args.check_predeploy_leg_verify_or_block:
        from tools.noctus.dev.compliance import check_predeploy_leg_verify_or_block
        issues = check_predeploy_leg_verify_or_block()
        if not issues:
            print(f"  {GREEN}✓ predeploy-leg-verify-or-block: every DEFAULT_CHECKS leg verifies or blocks.{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} predeploy-leg-verify-or-block issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('file','?')} — {i['issue']}")
        sys.exit(1)

    elif args.check_consent_routes:
        from tools.noctus.dev.compliance import check_consent_routes_mounted
        issues = check_consent_routes_mounted()
        if not issues:
            print(f"  {GREEN}✓ consent-routes: seed mounts clean; no product shadows.{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} consent-routes issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('product','?')} {i.get('file','?')} — {i['issue']}")
        blocking = any(i.get("severity") in ("high", "critical") for i in issues)
        sys.exit(1 if blocking else 0)

    elif args.check_hashlib_usedforsecurity:
        from tools.noctus.dev.compliance import check_hashlib_usedforsecurity
        issues = check_hashlib_usedforsecurity()
        if not issues:
            print(f"  {GREEN}✓ hashlib-usedforsecurity: clean (all weak-hash calls pass usedforsecurity=).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} hashlib-usedforsecurity issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('product','?')} {i.get('file','?')} — {i['issue']}")
        blocking = any(i.get("severity") in ("high", "critical", "error") for i in issues)
        sys.exit(1 if blocking else 0)

    elif args.check_primary_checkout_commit:
        from tools.noctus.dev.compliance import check_primary_checkout_commit
        issues = check_primary_checkout_commit()
        if not issues:
            print(f"  {GREEN}✓ primary-checkout-commit: clean (not a work commit on a shared branch in the primary checkout).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ work commit on a shared branch in the PRIMARY checkout:{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('file','?')}")
            print(f"      {i['issue']}")
        sys.exit(1)

    elif args.check_absorption_source_frozen:
        from tools.noctus.dev.compliance import check_absorption_source_frozen
        from tools.noctus.dev.compliance import check_asleep_product_frozen
        _root = Path(args.worktree_path).expanduser().resolve() if args.worktree_path else None
        issues = check_absorption_source_frozen(repo_root=_root) or check_asleep_product_frozen(repo_root=_root)
        if not issues:
            print(f"  {GREEN}✓ absorption-source-frozen: clean (no change staged under a frozen absorption source or an asleep product).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ change staged under a frozen absorption source or an asleep product:{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('file','?')}")
            print(f"      {i['issue']}")
        sys.exit(1)

    elif args.check_absorption_pilot_is_canon:
        from tools.noctus.dev.compliance import check_absorption_pilot_is_canon
        issues = check_absorption_pilot_is_canon(
            repo_root=Path(args.worktree_path).expanduser().resolve() if args.worktree_path else None)
        if not issues:
            print(f"  {GREEN}✓ absorption-pilot-is-canon: clean (no absorption source is a pilot).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ an absorption source is named as a pilot:{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('file','?')}")
            print(f"      {i['issue']}")
        sys.exit(1)

    elif args.check_guardian_tool_authorship:
        from tools.noctus.dev.compliance import check_guardian_tool_authorship
        issues = check_guardian_tool_authorship(
            repo_root=Path(args.worktree_path).expanduser().resolve() if args.worktree_path else None)
        if not issues:
            print(f"  {GREEN}✓ guardian-tool-authorship: clean (no steward tooling staged by the lease holder).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ guardian staged steward tooling:{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('file','?')}")
            print(f"      {i['issue']}")
        sys.exit(1)

    elif args.check_git_hooks_bypass:
        from tools.noctus.dev.compliance import check_git_hooks_bypass
        # `--paths a,b,c` narrows the sweep (the pre-commit hook passes the
        # staged set); omitted, the whole tracked tree is scanned.
        _paths = [p for p in (args.paths or "").split(",") if p] or None
        issues = check_git_hooks_bypass(paths=_paths)
        if not issues:
            print(f"  {GREEN}✓ git-hooks-bypass: clean (no tracked file hardcodes a hooks bypass).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} tracked file(s) hardcode a git hooks bypass:{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('file','?')} — {i['issue']}")
        sys.exit(1)

    elif args.check_merge_drivers_have_contract_coverage:
        from tools.noctus.dev.compliance import check_merge_drivers_have_contract_coverage
        issues = check_merge_drivers_have_contract_coverage()
        if not issues:
            print(f"  {GREEN}✓ merge-drivers-have-contract-coverage: clean.{RESET}"); sys.exit(0)
        print(f"  {RED}✗ {len(issues)} merge-drivers-have-contract-coverage issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} \u2014 {i['issue']}")
        sys.exit(1)

    elif args.check_merge_drivers_registered_in_ci:
        from tools.noctus.dev.compliance import check_merge_drivers_registered_in_ci
        issues = check_merge_drivers_registered_in_ci()
        if not issues:
            print(f"  {GREEN}✓ merge-drivers-registered-in-ci: clean.{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} merge-driver registration gap(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('file','?')} — {i['issue']}")
        sys.exit(1)

    elif args.check_git_hook_file_tampering:
        from tools.noctus.dev.compliance import check_git_hook_file_tampering
        # `--paths a,b,c` narrows the sweep (the pre-commit hook passes the
        # staged set); omitted, the whole tracked tree is scanned.
        _paths = [p for p in (args.paths or "").split(",") if p] or None
        issues = check_git_hook_file_tampering(paths=_paths)
        if not issues:
            print(f"  {GREEN}✓ git-hook-file-tampering: clean (no tracked file disables a hook by filesystem op).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} tracked file(s) tamper with a git hook FILE directly:{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('file','?')} — {i['issue']}")
        sys.exit(1)

    elif args.check_conftest_env_setdefault:
        from tools.noctus.dev.compliance import check_conftest_env_setdefault
        issues = check_conftest_env_setdefault()
        if not issues:
            print(f"  {GREEN}\u2713 conftest-env: clean (no conftest defers a credential/endpoint key to the ambient env).{RESET}")
            sys.exit(0)
        print(f"  {RED}\u2717 {len(issues)} conftest(s) let the ambient environment decide what the suite talks to:{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('file','?')} \u2014 {i['issue']}")
        sys.exit(1)

    elif args.check_conflict_markers:
        from tools.noctus.dev.compliance import check_conflict_markers
        # `--paths a,b,c` narrows the sweep (the pre-commit hook passes the
        # staged set); omitted, the whole tracked tree is scanned.
        _paths = [p for p in (args.paths or "").split(",") if p] or None
        issues = check_conflict_markers(paths=_paths)
        if not issues:
            print(f"  {GREEN}✓ conflict-markers: clean (no tracked file carries unresolved markers).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} file(s) committed mid-conflict:{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('file','?')} — {i['issue']}")
        sys.exit(1)

    elif args.check_migration_number_collision:
        from tools.noctus.dev.compliance import check_migration_number_collision
        issues = check_migration_number_collision()
        if not issues:
            print(f"  {GREEN}✓ migration-number-collision: clean (no duplicate numbers on disk or across branches).{RESET}")
            sys.exit(0)
        high = [i for i in issues if i.get("severity") in ("high", "critical", "error")]
        warn = [i for i in issues if i not in high]
        if high:
            print(f"  {RED}✗ {len(high)} duplicate migration number(s) ON DISK:{RESET}")
            for i in high:
                print(f"    {RED}[{i['severity']}]{RESET} {i.get('product','?')} — {i['issue']}")
        if warn:
            print(f"  {YELLOW}⚠ {len(warn)} cross-branch migration-number claim(s):{RESET}")
            for i in warn:
                print(f"    {YELLOW}[{i['severity']}]{RESET} {i.get('product','?')} — {i['issue']}")
        # Leg A blocks (undefined apply-order is already broken); Leg B is a
        # heads-up for whoever merges second and must not block them.
        sys.exit(1 if high else 0)

    elif args.check_migration_applied_ledger_drift:
        from tools.noctus.dev.compliance import check_migration_applied_ledger_drift
        issues = check_migration_applied_ledger_drift()
        skipped = [i for i in issues if i.get("severity") == "skipped"]
        real = [i for i in issues if i.get("severity") != "skipped"]
        if skipped:
            # A skip must never read as a pass — printed distinctly, exit 0
            # (this keeper is observe-first; it cannot block on "couldn't check").
            for i in skipped:
                print(f"  {YELLOW}⚠ migration-applied-ledger-drift: SKIPPED — {i['issue']}{RESET}")
            sys.exit(0)
        if not real:
            print(f"  {GREEN}✓ migration-applied-ledger-drift: clean (every applied file is recorded in its product's own ledger).{RESET}")
            sys.exit(0)
        print(f"  {YELLOW}⚠ {len(real)} migration-applied-ledger-drift finding(s):{RESET}")
        for i in real:
            print(f"    {YELLOW}[{i['severity']}]{RESET} {i.get('product','?')} — {i['issue']}")
        # Warning-only (observe-first cadence on a new detector against a
        # large pre-existing backlog) — never blocks the push.
        sys.exit(0)

    elif args.check_storage_bucket_public:
        from tools.noctus.dev.compliance import check_storage_bucket_public
        # `--paths` (comma-separated, staged-files idiom shared with
        # `--check-conflict-markers`) scopes the scan to THIS commit's
        # staged files — pre-commit's mode, so immutable history (001/011)
        # never re-blocks a commit that never touches it. Omitted, this is
        # the full-tree audit mode — see the function's own docstring for
        # why that duality is diff-scoping, not a suppression mechanism.
        _storage_paths = [p for p in (args.paths or "").split(",") if p] or None
        issues = check_storage_bucket_public(paths=_storage_paths)
        # Second leg of the SAME gate (one wall, one inventory row): a service-only organ's bucket must end its
        # migration chain with no `storage.objects` policy open to authenticated/anon/PUBLIC (finance-attachments
        # incident 2026-11-07). Final-state replay per touched chain; `--paths` picks which chains.
        from tools.noctus.dev.compliance import check_storage_service_only_policy
        # SHADOW (inventory placement=warn, new-gate rule): reported, never blocking until its precision record exists;
        # the real-tree pytest (test_storage_service_only_policy_keeper) is the hard backstop meanwhile.
        for w in check_storage_service_only_policy(paths=_storage_paths):
            print(f"  {YELLOW}⚠ storage-service-only (shadow, non-blocking): {w['issue']}{RESET}")
        if not issues:
            print(f"  {GREEN}✓ storage-bucket-public: clean (no public bucket declaration, no get_public_url/getPublicUrl call site, no runtime public bucket creation).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} storage-bucket-public finding(s) — NO override, NO suppression marker, NO accept-with-rationale (owner directive 2026-09-17):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']}:{i['line']} — {i['issue']}")
        # Every leg is `critical` and every leg BLOCKS — there is no lesser
        # severity band to let through. See the keeper's module docstring in
        # compliance.py for why this keeper carries no allowlist.
        sys.exit(1)

    elif args.check_db_guard_registry_static:
        from tools.noctus.dev.compliance import check_db_guard_registry_static
        issues = check_db_guard_registry_static()
        high = [i for i in issues if i["severity"] == "high"]
        for i in issues:
            col = RED if i["severity"] == "high" else YELLOW
            print(f"    {col}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        if not high:
            print(f"  {GREEN}✓ db-guard-registry-static: registry invariants hold ({len(issues)} warning(s)).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(high)} db-guard-registry finding(s) — CI would eject this.{RESET}")
        sys.exit(1)

    elif args.absorb_check:
        from tools.noctus.dev.absorb_check import absorb_check as _absorb_check
        r = _absorb_check(args.absorb_check, args.absorb_check_path, args.absorb_check_code_root)
        print(json.dumps(r, indent=2, ensure_ascii=False))
        sys.exit(0 if r.get("ok") else 1)  # a report, not a gate
    elif args.gate_alignment is not None:
        from tools.noctus.dev.gate_alignment import run_action
        _ga = run_action(args.gate_alignment, gate=args.gate or "", mechanism=args.mechanism or "",
                         owner=args.owner or "", placement=args.placement, file=args.file_walls, existing=args.existing,
                         source=args.gate_source, decision=args.decision, branch=args.decision_branch)
        print(json.dumps(_ga, indent=1, ensure_ascii=False))
        sys.exit(0 if _ga.get("ok", True) else 1)
    elif args.check_refusal_classes_owned:
        from tools.noctus.dev.compliance import check_refusal_classes_owned
        issues = check_refusal_classes_owned()
        if not issues:
            print(f"  {GREEN}✓ refusal-classes-owned: every recurring refusal class has an open fix.{RESET}"); sys.exit(0)
        print(f"  {YELLOW}! {len(issues)} unowned refusal class(es):{RESET}")
        for i in issues:
            print(f"    {YELLOW}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(1)
    elif args.check_gate_triad:
        from tools.noctus.dev.compliance import check_gate_triad
        issues = check_gate_triad()
        if not issues:
            print(f"  {GREEN}✓ gate-triad: every gate declares its construction leg, owner and decision row.{RESET}"); sys.exit(0)
        print(f"  {RED}✗ {len(issues)} gate-triad issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(1)
    elif args.check_new_dependency_justified:
        from tools.noctus.dev.compliance import check_new_dependency_justified
        _paths = [p for p in (args.paths or "").split(",") if p] or None
        issues = check_new_dependency_justified(paths=_paths)
        if not issues:
            print(f"  {GREEN}✓ new-dependency-justified: no unjustified new dependency.{RESET}"); sys.exit(0)
        print(f"  {RED}✗ {len(issues)} new-dependency issue(s) (warn-first):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(1)
    elif args.check_migration_guard_has_probe:
        from tools.noctus.dev.compliance import check_migration_guard_has_probe
        # `--paths` scopes to THIS commit's staged migration files (same
        # diff-scoping idiom as --check-storage-bucket-public, and for the
        # same reason: forward-looking only, never a retroactive sweep of
        # the existing migration corpus).
        _guard_paths = [p for p in (args.paths or "").split(",") if p] or None
        issues = check_migration_guard_has_probe(paths=_guard_paths)
        if not issues:
            print(f"  {GREEN}✓ migration-guard-has-probe: every guard-shaped DDL object in scope has a registered behaviour probe.{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} migration-guard-has-probe finding(s) — a declared guard with no executable proof it refuses anything:{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(1)

    elif args.check_ledger_pii:
        from tools.noctus.dev.compliance import check_ledger_pii
        _pii_paths = [p for p in (args.paths or "").split(",") if p] or None
        issues = check_ledger_pii(paths=_pii_paths)
        if not issues:
            print(f"  {GREEN}✓ ledger-pii: clean (no CPF/CNPJ/phone/email/RG/personal date in ledger files).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} ledger-pii finding(s) (values withheld):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']}:{i['line']} — {i['kind']}")
        sys.exit(1)

    elif args.check_schema_wide_anon_grant:
        from tools.noctus.dev.compliance import check_schema_wide_anon_grant
        # `--paths` (staged-files idiom, same as --check-storage-bucket-public)
        # scopes to THIS commit's staged migration files — diff-scoped, never
        # a full-corpus retroactive sweep: the pre-2026-09-20 `001_*.sql`
        # history stays on disk forever (a migration is a record of what WAS
        # applied, never a mutable snapshot of current intent), so a full-tree
        # sweep would permanently redden this gate. A NEWLY staged
        # schema-wide anon grant blocks unconditionally.
        _anon_grant_paths = [p for p in (args.paths or "").split(",") if p] or None
        issues = check_schema_wide_anon_grant(paths=_anon_grant_paths)
        if not issues:
            print(f"  {GREEN}✓ schema-wide-anon-grant: clean (no blanket ON ALL TABLES / ALTER DEFAULT PRIVILEGES grant naming anon).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} schema-wide-anon-grant finding(s) — NO override, NO suppression marker:{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']}:{i['line']} — {i['issue']}")
        sys.exit(1)

    elif args.check_no_self_monkeypatch:
        # REGRESSION semantics, deliberately mirroring `check_all` / CI: exit 1
        # only on findings that are NOT in the committed baseline. The repo
        # carries ~70 pre-existing high findings; failing on those would make
        # this flag permanently red, and a permanently-red gate gets ignored
        # (the same reasoning `deploy_verify` states for its catalog roster).
        # What an engineer needs before committing is "did *I* add one", and
        # that is exactly the question CI asks.
        import json as _json

        from tools.noctus.dev.compliance import check_no_self_monkeypatch
        sys.path.insert(0, str(Path(__file__).resolve().parent / "tests"))
        from refresh_compliance_baseline import fingerprint as _fp

        issues = check_no_self_monkeypatch()
        baseline_path = Path(__file__).resolve().parent / "tests" / "compliance_baseline.json"
        try:
            known = set(_json.loads(baseline_path.read_text())["fingerprints"])
        except (OSError, ValueError, KeyError) as exc:
            # Loud, not silent: without the baseline this cannot tell new from
            # old, and quietly reporting "clean" would be the false green.
            print(f"  {RED}✗ cannot read compliance baseline ({exc}) — "
                  f"refusing to report a verdict.{RESET}")
            sys.exit(2)

        new_high = [
            i for i in issues
            if i.get("severity") == "high" and _fp(i) not in known
        ]
        if not new_high:
            print(f"  {GREEN}✓ no-self-monkeypatch: no NEW findings "
                  f"({len(issues)} pre-existing, baselined).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(new_high)} NEW self-monkeypatch finding(s) "
              f"(fix the seam — do NOT grow the baseline):{RESET}")
        for i in new_high[:25]:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('product','?')} — {i['issue']}")
        if len(new_high) > 25:
            print(f"    ... and {len(new_high) - 25} more")
        sys.exit(1)

    elif args.check_lying_loading_state:
        from tools.noctus.dev.compliance import check_lying_loading_state
        issues = check_lying_loading_state()
        if not issues:
            print(f"  {GREEN}✓ lying-loading-state: clean.{RESET}")
            sys.exit(0)
        print(f"  {YELLOW}⚠ {len(issues)} lying-loading-state issue(s) (warnings — observe-first cadence):{RESET}")
        for i in issues:
            print(f"    {YELLOW}[{i['severity']}]{RESET} {i.get('product','?')} {i.get('file','?')} — {i['issue']}")
        # severity=warning only — do NOT block commits (new detector, observe-first).
        sys.exit(0)

    elif args.check_hand_copied_org_admin:
        from tools.noctus.dev.compliance import check_hand_copied_org_admin
        issues = check_hand_copied_org_admin()
        if not issues:
            print(f"  {GREEN}✓ hand-copied-org-admin: clean (no inline org-admin gate in awake product frontends).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} hand-copied org-admin gate(s) — use useIsOrgAdmin()/isOrgAdmin(ctx) from @noctusai/lib:{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(1)

    elif args.check_private_unique_violation_predicate:
        from tools.noctus.dev.compliance import check_private_unique_violation_predicate
        issues = check_private_unique_violation_predicate()
        if not issues:
            print(f"  {GREEN}✓ private-unique-violation-predicate: clean.{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} private unique-violation predicate(s) — import is_unique_violation from noctusai_lib.primitives.postgrest_errors:{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(1)

    elif args.check_private_accent_fold:
        from tools.noctus.dev.compliance import check_private_accent_fold
        issues = check_private_accent_fold()
        if not issues:
            print(f"  {GREEN}✓ private-accent-fold: clean.{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} private accent fold(s) — import fold_accents / fold_accents_ascii from noctusai_lib.primitives.accents:{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(1)

    elif args.check_org_role_without_org_id:
        from tools.noctus.dev.compliance import check_org_role_without_org_id
        issues = check_org_role_without_org_id()
        if not issues:
            print(f"  {GREEN}✓ org-role-without-org-id: clean (every org-role decision names the selected org).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} org-role call(s) deciding in the HOME org (B3):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('file','?')} — {i['issue']}")
        sys.exit(1)

    elif args.check_no_metadata_authz:
        from tools.noctus.dev.compliance import check_no_metadata_authz
        issues = check_no_metadata_authz()
        if not issues:
            print(f"  {GREEN}✓ no-metadata-authz: clean (no backend authorization reads user_metadata org/role).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} user_metadata org/role read(s) in backend authz/scoping paths — each is a cross-tenant hole:{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('file','?')} — {i['issue']}")
        sys.exit(1)

    elif args.check_polling_request_budget:
        from tools.noctus.dev.compliance import check_polling_request_budget
        issues = check_polling_request_budget(paths=[p for p in (args.paths or "").split(",") if p] or None)
        if not issues:
            print(f"  {GREEN}✓ polling-request-budget: clean (every loop / periodic registration / poll declares its per-day cost).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} polling-request-budget issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('file','?')}:{i.get('line','?')} — {i['issue']}")
        sys.exit(1)
    elif args.check_card_hub_service_only:
        from tools.noctus.dev.compliance import check_card_hub_service_only
        issues = check_card_hub_service_only(paths=[p for p in (args.paths or "").split(",") if p] or None)
        if not issues:
            print(f"  {GREEN}✓ card-hub-service-only: clean (no card-hub table is reachable by anon/authenticated).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} card-hub table(s) reachable from the browser:{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('file','?')} — {i['issue']}")
        sys.exit(1)

    elif args.check_no_authenticated_grant_on_content_tables:
        from tools.noctus.dev.compliance import check_no_authenticated_grant_on_content_tables
        issues = check_no_authenticated_grant_on_content_tables()
        if not issues:
            print(f"  {GREEN}✓ no-authenticated-grant-on-content-tables: clean (agents tables stay service-role only).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} agents table grant(s)/policy(ies) readable from the browser:{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('file','?')} — {i['issue']}")
        sys.exit(1)

    elif args.check_secdef_migration_revokes_execute:
        from tools.noctus.dev.compliance import check_secdef_migration_revokes_execute
        issues = check_secdef_migration_revokes_execute()
        if not issues:
            print(f"  {GREEN}✓ secdef-migration-revokes-execute: clean (every new SECURITY DEFINER function revokes caller EXECUTE).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} SECURITY DEFINER function(s) callable by anon/authenticated:{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('file','?')} — {i['issue']}")
        sys.exit(1)

    elif args.check_transition_log_hand_written:
        from tools.noctus.dev.compliance import check_transition_log_hand_written
        issues = check_transition_log_hand_written()
        if not issues:
            print(f"  {GREEN}✓ transition-log-hand-written: clean (no new hand-written transition history).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} hand-written transition-history shape(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('file','?')} — {i['issue']}")
        sys.exit(1)

    elif args.check_guc_carveout_guard_hand_written:
        from tools.noctus.dev.compliance import check_guc_carveout_guard_hand_written
        issues = check_guc_carveout_guard_hand_written()
        if not issues:
            print(f"  {GREEN}✓ guc-carveout-guard-hand-written: clean (every new GUC carve-out guard is rendered by the helper).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} hand-written GUC carve-out guard(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('file','?')} — {i['issue']}")
        sys.exit(1)

    elif args.check_migration_untyped_empty_array:
        from tools.noctus.dev.compliance import check_migration_untyped_empty_array
        issues = check_migration_untyped_empty_array()
        if not issues:
            print(f"  {GREEN}✓ migration-untyped-empty-array: clean.{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} untyped empty ARRAY[] literal(s) (42P18 on apply):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('file','?')} — {i['issue']}")
        sys.exit(1)

    elif args.check_no_direct_vendor_sdk_import:
        from tools.noctus.dev.compliance import check_no_direct_vendor_sdk_import
        issues = check_no_direct_vendor_sdk_import()
        if not issues:
            print(f"  {GREEN}\u2713 no-direct-vendor-sdk-import: clean (no file above its baseline).{RESET}")
            sys.exit(0)
        print(f"  {RED}\u2717 {len(issues)} no-direct-vendor-sdk-import issue(s) (WARN-first):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('file','?')} \u2014 {i['issue']}")
        sys.exit(1)

    elif args.lower_vendor_sdk_import_baseline:
        from tools.noctus.dev.compliance import lower_vendor_sdk_import_baseline
        _bl = lower_vendor_sdk_import_baseline()
        print(f"  baseline lowered: {len(_bl)} file(s), {sum(_bl.values())} import(s).")
        sys.exit(0)

    elif args.check_no_direct_llm_sdk_import:
        from tools.noctus.dev.compliance import check_no_direct_llm_sdk_import
        issues = check_no_direct_llm_sdk_import()
        if not issues:
            print(f"  {GREEN}✓ no-direct-llm-sdk-import: clean (every LLM call goes through the seed seam).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} direct LLM SDK import(s) — unbilled, invisible to public.ai_usage:{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('file','?')} — {i['issue']}")
        sys.exit(1)

    elif args.check_postgrest_schema_qualified_table:
        from tools.noctus.dev.compliance import check_postgrest_schema_qualified_table
        issues = check_postgrest_schema_qualified_table()
        if not issues:
            print(f"  {GREEN}✓ postgrest-schema-qualified-table: clean (all table names are schema-relative).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} schema-qualified PostgREST table name(s) — each is a guaranteed runtime 500:{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('file','?')} — {i['issue']}")
        # severity=high — a qualified name NEVER works against real PostgREST.
        sys.exit(1)

    elif args.check_postgrest_unbounded_query:
        from tools.noctus.dev.compliance import check_postgrest_unbounded_query
        issues = check_postgrest_unbounded_query()
        if not issues:
            print(f"  {GREEN}✓ postgrest-unbounded-query: clean.{RESET}")
            sys.exit(0)
        warn = [i for i in issues if i["severity"] == "warning"]
        info = [i for i in issues if i["severity"] != "warning"]
        # `.in_()`-shape (warning) is structurally risky regardless of table
        # cardinality — printed first, own count. Select-shape (info) is
        # audit-worthy but its risk is entirely a function of a row count
        # this keeper cannot see — kept visible, not diluting the warning
        # tier (KB § PATTERNS/backend/postgrest-row-cap.md).
        print(
            f"  {YELLOW}⚠ {len(warn)} .in_()-shape warning(s) + {len(info)} "
            f"select-shape info(s) — observe-first cadence:{RESET}"
        )
        for i in warn:
            print(f"    {YELLOW}[{i['severity']}]{RESET} {i.get('file','?')} — {i['issue']}")
        for i in info:
            print(f"    [{i['severity']}] {i.get('file','?')} — {i['issue']}")
        # Non-blocking regardless of tier — heuristic, no table-cardinality
        # knowledge; do NOT block commits (new detector, observe-first,
        # matches check_lying_loading_state's cadence).
        sys.exit(0)

    elif args.check_license_gate_by_construction:
        from tools.noctus.dev.compliance import check_license_gate_by_construction
        issues = check_license_gate_by_construction()
        if not issues:
            print(f"  {GREEN}✓ license_gate_by_construction clean.{RESET}"); sys.exit(0)
        print(f"  {RED}✗ {len(issues)} license_gate_by_construction issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(1)
    elif args.check_org_picker_ready_policies:
        from tools.noctus.dev.compliance import check_org_picker_ready_policies
        issues = check_org_picker_ready_policies()
        if not issues:
            print(f"  {GREEN}✓ org-picker readiness: no ready product carries a home-only policy.{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} org-picker readiness issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('product','?')} {i.get('file','?')} — {i['issue']}")
        sys.exit(1)
    elif args.check_org_identity_function_parity:
        from tools.noctus.dev.compliance import check_org_identity_function_parity
        _oif_paths = [p for p in (args.paths or "").split(",") if p] or None
        issues = check_org_identity_function_parity(paths=_oif_paths)
        if not issues:
            print(f"  {GREEN}✓ org-identity function parity: every re-declaration matches the canonical rendering.{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} org-identity function parity issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('product','?')} {i.get('file','?')} — {i['issue']}")
        sys.exit(1)

    elif args.check_status_pagina_role_parity:
        from tools.noctus.dev.compliance import check_status_pagina_role_parity
        issues = check_status_pagina_role_parity()
        if not issues:
            print(f"  {GREEN}✓ status_pagina role parity: RLS policies match the frontend DEV_ROLES.{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} status_pagina role-parity issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('product','?')} {i.get('file','?')} — {i['issue']}")
        blocking = any(i.get("severity") in ("high", "critical", "error") for i in issues)
        sys.exit(1 if blocking else 0)

    elif args.check_admin_gate_hand_rolled:
        from tools.noctus.dev.compliance import check_admin_gate_hand_rolled
        issues = check_admin_gate_hand_rolled()
        if not issues:
            print(f"  {GREEN}✓ admin_gate_hand_rolled clean.{RESET}")
            sys.exit(0)
        print(f"  {RED}! {len(issues)} hand-rolled admin check(s) (advisory):{RESET}")
        for i in issues:
            print(f"    [{i['severity']}] {i['file']} — {i['issue']}")
        blocking = any(i.get("severity") in ("high", "critical", "error") for i in issues)
        sys.exit(1 if blocking else 0)

    elif args.check_stranded_branches:
        from tools.noctus.dev.compliance import check_stranded_branches
        issues = check_stranded_branches()
        if not issues:
            print(f"  {GREEN}✓ stranded-branches: no work branch is carrying unmerged commits past the age threshold.{RESET}")
            sys.exit(0)
        print(f"  {YELLOW}⚠ {len(issues)} stranded branch(es):{RESET}")
        for i in issues:
            print(f"    {YELLOW}[{i['severity']}]{RESET} {i.get('file','?')} — {i['issue']}")
        sys.exit(0)  # advisory — never blocks

    elif args.check_mcp_tools_reject_unknown_args:
        from tools.noctus.dev.compliance import check_mcp_tools_reject_unknown_args
        issues = check_mcp_tools_reject_unknown_args()
        if not issues:
            print(f"  {GREEN}✓ mcp-strict-tool-args: the strict-argument gate is installed after register_all.{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} strict-argument gate problem(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('file','?')} — {i['issue']}")
        blocking = any(i.get("severity") in ("high", "critical", "error") for i in issues)
        sys.exit(1 if blocking else 0)

    elif args.check_harness_mod:
        from tools.noctus.dev.compliance import check_harness_mod_integrity
        issues = check_harness_mod_integrity()
        if not issues:
            print(f"  {GREEN}\u2713 harness-mod: clean (mods consistent, spawn only cli.py --harness-*, tested).{RESET}")
            sys.exit(0)
        print(f"  {RED}\u2717 {len(issues)} harness-mod integrity problem(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('file','?')} \u2014 {i['issue']}")
        blocking = any(i.get("severity") in ("high", "critical", "error") for i in issues)
        sys.exit(1 if blocking else 0)

    elif args.check_no_vendor_study_in_git:
        from tools.noctus.dev.compliance import check_no_vendor_study_in_git
        issues = check_no_vendor_study_in_git()
        if not issues:
            print(f"  {GREEN}\u2713 no-vendor-study-in-git: clean (no tracked vendor capture/export).{RESET}")
            sys.exit(0)
        print(f"  {RED}\u2717 {len(issues)} tracked vendor-study file(s):{RESET}")
        for i in issues[:20]:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']}")
        print(f"    {issues[0]['issue']}")
        sys.exit(1)

    elif args.check_motion_import_boundary:
        from tools.noctus.dev.compliance import check_motion_import_boundary
        issues = check_motion_import_boundary()
        if not issues:
            print(f"  {GREEN}\u2713 motion-import-boundary: clean.{RESET}"); sys.exit(0)
        print(f"  {RED}\u2717 {len(issues)} motion-import-boundary issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} \u2014 {i['issue']}")
        sys.exit(1)
    elif args.check_tailwind_v4_class_names:
        from tools.noctus.dev.compliance import check_tailwind_v4_class_names
        issues = check_tailwind_v4_class_names()
        if not issues:
            print(f"  {GREEN}\u2713 tailwind-v4-class-names: clean.{RESET}"); sys.exit(0)
        print(f"  {RED}\u2717 {len(issues)} tailwind-v4-class-names issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} \u2014 {i['issue']}")
        sys.exit(1)
    elif args.check_worker_idle_polling:
        from tools.noctus.dev.compliance import check_worker_idle_polling
        issues = check_worker_idle_polling()
        if not issues:
            print(f"  {GREEN}\u2713 worker-idle-polling: clean.{RESET}")
            sys.exit(0)
        print(f"  {RED}\u2717 {len(issues)} worker-idle-polling issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} \u2014 {i['issue']}")
        sys.exit(1)
    elif args.check_waha_image_freshness:
        from tools.noctus.dev.compliance import check_waha_image_freshness
        issues = check_waha_image_freshness()
        for i in issues:
            color = RED if i["severity"] != "warning" else ""
            print(f"    {color}[{i['severity']}]{RESET} {i['file']} \u2014 {i['issue']}")
        blocking = [i for i in issues if i["severity"] != "warning"]
        if not issues:
            print(f"  {GREEN}\u2713 waha-image-freshness: clean (every WAHA ref versioned, fresh, one tag).{RESET}")
        sys.exit(1 if blocking else 0)
    elif args.check_supply_chain_pin:
        from tools.noctus.dev.compliance import check_supply_chain_pin
        issues = check_supply_chain_pin()
        if not issues:
            print(f"  {GREEN}\u2713 supply-chain-pin: clean (every Action SHA-pinned, every prod image pinned).{RESET}")
            sys.exit(0)
        print(f"  {RED}\u2717 {len(issues)} unpinned supply-chain ref(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} \u2014 {i['issue']}")
        sys.exit(1)
    elif args.check_applied_md_ledger_parity:
        from tools.noctus.dev.compliance import check_applied_md_ledger_parity
        issues = check_applied_md_ledger_parity()
        if not issues:
            print(f"  {GREEN}\u2713 applied-md-ledger-parity: clean.{RESET}")
            sys.exit(0)
        print(f"  {RED}\u2717 {len(issues)} APPLIED.md heading(s) disagree with the ledger:{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} \u2014 {i['issue']}")
        sys.exit(1)
    elif args.check_override_is_range:
        from tools.noctus.dev.compliance import check_override_is_range
        issues = check_override_is_range()
        if not issues:
            print(f"  {GREEN}\u2713 override-is-range: clean (no exact-version override).{RESET}")
            sys.exit(0)
        print(f"  {RED}\u2717 {len(issues)} exact-override freeze(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('product','?')} {i.get('file','?')} — {i['issue']}")
        blocking = any(i.get("severity") in ("high", "critical", "error") for i in issues)
        sys.exit(1 if blocking else 0)

    elif args.check_hardcoded_product_slug_set:
        from tools.noctus.dev.compliance import check_hardcoded_product_slug_set
        issues = check_hardcoded_product_slug_set()
        if not issues:
            print(f"  {GREEN}✓ hardcoded-product-slug-set: clean (no frozen slug literal).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} hardcoded-product-slug-set issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('product','?')} {i.get('file','?')} — {i['issue']}")
        blocking = any(i.get("severity") in ("high", "critical", "error") for i in issues)
        sys.exit(1 if blocking else 0)

    elif args.check_product_lockfile_dep_sync:
        from tools.noctus.dev.compliance import check_product_lockfile_dep_sync
        issues = check_product_lockfile_dep_sync()
        if not issues:
            print(f"  {GREEN}✓ product-lockfile-dep-sync: clean (every required dep is in every product's lockfile).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} product-lockfile-dep-sync issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('product','?')} {i.get('file','?')} — {i['issue']}")
        blocking = any(i.get("severity") in ("high", "critical", "error") for i in issues)
        sys.exit(1 if blocking else 0)

    elif args.check_dependabot_product_coverage:
        from tools.noctus.dev.compliance import check_dependabot_product_coverage
        issues = check_dependabot_product_coverage()
        if not issues:
            print(f"  {GREEN}✓ dependabot-product-coverage: clean (every product has a guarded npm block).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} dependabot-product-coverage issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('product','?')} {i.get('file','?')} — {i['issue']}")
        blocking = any(i.get("severity") in ("high", "critical", "error") for i in issues)
        sys.exit(1 if blocking else 0)

    elif args.check_kb_vector_canonical:
        from tools.noctus.dev.compliance import check_kb_vector_canonical
        issues = check_kb_vector_canonical()
        if not issues:
            print(f"  {GREEN}✓ kb-vector-canonical: clean.{RESET}")
            sys.exit(0)
        print(f"  {YELLOW}⚠ {len(issues)} kb-vector-canonical issue(s) (warnings, not blockers):{RESET}")
        for i in issues:
            print(f"    {YELLOW}[{i.get('severity','warning')}]{RESET} {i.get('file','?')} — {i['issue']}")
        sys.exit(0)

    elif args.check_workflow_cli_flags_exist or args.check_workflow_mcp_requirements_path or args.check_workflow_actionlint:
        from tools.noctus.dev import compliance as _c
        if args.check_workflow_cli_flags_exist:
            name, issues = "workflow-cli-flags-exist", _c.check_workflow_cli_flags_exist()
        elif args.check_workflow_mcp_requirements_path:
            name, issues = "workflow-mcp-requirements-path", _c.check_workflow_mcp_requirements_path()
        else:
            name, issues = "workflow-actionlint", _c.check_workflow_actionlint(require=args.actionlint_require)
        blocking = [i for i in issues if i.get("severity") != "inconclusive"]
        if not issues:
            print(f"  {GREEN}✓ {name}: clean.{RESET}")
            sys.exit(0)
        for i in issues:
            col = YELLOW if i.get("severity") == "inconclusive" else RED
            print(f"    {col}[{i['severity']}]{RESET} {i.get('file','?')} — {i['issue']}")
        print(f"  {RED if blocking else YELLOW}{'✗' if blocking else '?'} {len(issues)} {name} issue(s).{RESET}")
        sys.exit(1 if blocking else 0)

    elif args.check_workflow_job_timeouts:
        from tools.noctus.dev.compliance import check_workflow_job_timeouts
        issues = check_workflow_job_timeouts()
        if not issues:
            print(f"  {GREEN}✓ workflow-job-timeouts: clean (every job declares a timeout).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} workflow-job-timeouts issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('file','?')} — {i['issue']}")
        sys.exit(1)

    elif args.check_ci_test_matrix_coverage:
        from tools.noctus.dev.compliance import check_ci_test_matrix_coverage
        issues = check_ci_test_matrix_coverage()
        if not issues:
            print(f"  {GREEN}✓ ci-test-matrix-coverage: clean (every qualifying product is in its matrix).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} ci-test-matrix-coverage issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('product','?')} {i.get('file','?')} — {i['issue']}")
        blocking = any(i.get("severity") in ("high", "critical", "error") for i in issues)
        sys.exit(1 if blocking else 0)

    elif args.check_every_test_file_is_gated:
        from tools.noctus.dev.compliance import check_every_test_file_is_gated
        issues = check_every_test_file_is_gated()
        if not issues:
            print(f"  {GREEN}\u2713 every-test-file-is-gated: clean (no tracked test file lives outside a gated area).{RESET}")
            sys.exit(0)
        print(f"  {RED}\u2717 {len(issues)} ungated test area(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('file','?')} \u2014 {i['issue']}")
        blocking = any(i.get("severity") in ("high", "critical", "error") for i in issues)
        sys.exit(1 if blocking else 0)

    elif args.check_model_dump_json_mode:
        from tools.noctus.dev.compliance import model_dump_json_mode_report
        _mdj_paths = [p for p in (args.paths or "").split(",") if p] or None
        rep = model_dump_json_mode_report(paths=_mdj_paths)
        if not rep["total"]:
            print(f"  {GREEN}\u2713 model-dump-json-mode: clean (no raw model_dump() reaches a supabase write).{RESET}")
            sys.exit(0)
        print(f"  {RED}\u2717 {rep['total']} model-dump-json-mode finding(s) — per product: {rep['by_product']}{RESET}")
        for i in rep["findings"]:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']}:{i['line']} \u2014 {i['issue']}")
        sys.exit(1)

    elif args.check_raw_waha_client_construction:
        from tools.noctus.dev.compliance import check_raw_waha_client_construction
        _rw_paths = [p for p in (args.paths or "").split(",") if p] or None
        issues = check_raw_waha_client_construction(paths=_rw_paths)
        if not issues:
            print(f"  {GREEN}\u2713 raw-waha-client-construction: clean (every WAHA client is built by get_whatsapp_client).{RESET}")
            sys.exit(0)
        print(f"  {RED}\u2717 {len(issues)} raw-waha-client-construction finding(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']}:{i['line']} \u2014 {i['issue']}")
        sys.exit(1)

    elif args.check_redis_client_via_seam:
        from tools.noctus.dev.compliance import check_redis_client_via_seam
        _redis_paths = [p for p in (args.paths or "").split(",") if p] or None
        issues = check_redis_client_via_seam(paths=_redis_paths)
        if not issues:
            print(f"  {GREEN}\u2713 redis-client-via-seam: clean (every Redis client is built by noctusai_lib.integrations.redis).{RESET}")
            sys.exit(0)
        print(f"  {RED}\u2717 {len(issues)} redis-client-via-seam finding(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']}:{i['line']} \u2014 {i['issue']}")
        sys.exit(1)

    elif args.check_not_configured_carries_marker:
        from tools.noctus.dev.compliance import check_not_configured_carries_marker
        _ncm_paths = [p for p in (args.paths or "").split(",") if p] or None
        issues = check_not_configured_carries_marker(paths=_ncm_paths)
        if not issues:
            print(f"  {GREEN}\u2713 not-configured-carries-marker: clean (every not-configured exception carries IntegrationNotConfigured).{RESET}")
            sys.exit(0)
        print(f"  {RED}\u2717 {len(issues)} not-configured-carries-marker issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('product','?')} {i.get('file','?')} \u2014 {i['issue']}")
        sys.exit(1)
    elif args.check_product_declared_imports:
        from tools.noctus.dev.compliance import check_product_declared_imports
        _pdi_paths = [p for p in (args.paths or "").split(",") if p] or None
        issues = check_product_declared_imports(paths=_pdi_paths)
        if not issues:
            print(f"  {GREEN}\u2713 product-declared-imports: clean (every runtime import / implied dep is declared for the image).{RESET}")
            sys.exit(0)
        print(f"  {RED}\u2717 {len(issues)} product-declared-imports issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('product','?')} {i.get('file','?')} \u2014 {i['issue']}")
        sys.exit(1)
    elif args.check_seed_declared_imports:
        from tools.noctus.dev.compliance import check_seed_declared_imports
        issues = check_seed_declared_imports()
        if not issues:
            print(f"  {GREEN}\u2713 seed-declared-imports: clean (every runtime import names a declared distribution).{RESET}")
            sys.exit(0)
        print(f"  {RED}\u2717 {len(issues)} seed-declared-imports issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('product','?')} {i.get('file','?')} \u2014 {i['issue']}")
        blocking = any(i.get("severity") in ("high", "critical", "error") for i in issues)
        sys.exit(1 if blocking else 0)

    elif args.check_seed_test_root_ci_coverage:
        from tools.noctus.dev.compliance import check_seed_test_root_ci_coverage
        issues = check_seed_test_root_ci_coverage()
        if not issues:
            print(f"  {GREEN}\u2713 seed-test-root-ci-coverage: clean (every seed suite with tests is actually run by a workflow).{RESET}")
            sys.exit(0)
        print(f"  {RED}\u2717 {len(issues)} seed-test-root-ci-coverage issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('product','?')} {i.get('file','?')} \u2014 {i['issue']}")
        blocking = any(i.get("severity") in ("high", "critical", "error") for i in issues)
        sys.exit(1 if blocking else 0)

    elif args.scan_live_state_claims:
        from tools.noctus.dev.scan_live_state_claims import scan_live_state_claims
        r = scan_live_state_claims()
        print(f"  live-state claims: {r['claims_total']} total, counts={r['counts']}, prod tip: {r['prod_tip']}")
        for e in r["errors"]:
            print(f"  {RED}! {e}{RESET}")
        for c in r["claims"]:
            print(f"    [{c['status']}] {c['file']}:{c['line']} {c['kind']} {c['claim']} -> {c['live'] or '-'} {c['note']}")
        sys.exit(0 if r["ok"] else 1)

    elif args.write_doc_coverage_cache:
        from tools.noctus.dev import doc_staleness as _ds
        _croot = Path(args.worktree_path) if getattr(args, "worktree_path", None) else _ds.REPO_ROOT
        _cr = _ds.write_coverage_cache(_croot)
        print(f"  doc-coverage cache: {_cr['docs']} covering docs -> {_cr['path']}")
        sys.exit(0)

    elif args.check_doc_staleness:
        from tools.noctus.dev import doc_staleness as _ds
        _root = Path(args.worktree_path) if getattr(args, "worktree_path", None) else None
        _root = _root or _ds.REPO_ROOT
        if args.doc_baseline:
            _r = _ds.write_baseline(_root, _ds.check_claims(_root), args.doc_baseline)
            print(f"  doc-staleness baseline {args.doc_baseline}: {_r}")
            sys.exit(0 if _r.get("ok") else 1)
        if args.doc_staged:
            _dmsg = ""
            if args.commit_msg_file:
                try:
                    _dmsg = Path(args.commit_msg_file).read_text(encoding="utf-8")
                except OSError as exc:
                    print(f"  {RED}\u2717 cannot read --commit-msg-file: {exc}{RESET}")
                    sys.exit(1)
            _issues = _ds.check_staged(_root, _dmsg)
            _res = {"range": _issues, "new": []}
        elif args.doc_range:
            _issues = _ds.check_range(_root, args.doc_range)
            _res = {"range": _issues, "new": []}
        else:
            _res = _ds.check_tree(_root)
            _issues = _res["new"]
            print(f"  doc-staleness: {_res['docs_scanned']} living docs, {len(_res['findings'])} stale claim(s) "
                  f"({_res['baselined']} baselined, {len(_issues)} NEW).")
            if _res["fixed_in_baseline"]:
                print(f"  {len(_res['fixed_in_baseline'])} baseline entr(ies) now fixed -- shrink the ratchet: "
                      f"python mcp/noctusai/cli.py --check-doc-staleness --doc-baseline shrink")
            if _res["age_warnings"]:
                print("  age warnings (covered code moved far past the doc's last touch):")
                for _a in _res["age_warnings"][:15]:
                    print(f"    - {_a['doc']}: {_a['code_commits_since']} code commits / {_a['days_behind']}d behind")
        if args.doc_suggest or _issues:
            print(_ds.suggest(_res))
        if not _issues:
            print(f"  {GREEN}\u2713 doc-staleness: clean.{RESET}")
            sys.exit(0)
        print(f"  {RED}\u2717 {len(_issues)} doc-staleness issue(s) -- update the docs (or, for coupling, add a "
              f"`Docs-Reviewed: <doc> — <reason>` trailer){RESET}")
        sys.exit(1)

    elif args.check_product_guide_cochange:
        from tools.noctus.dev.compliance import check_product_guide_cochange
        _msg = None
        if args.commit_msg_file:
            try:
                _msg = Path(args.commit_msg_file).read_text(encoding="utf-8")
            except OSError as exc:
                print(f"  {RED}\u2717 cannot read --commit-msg-file: {exc}{RESET}")
                sys.exit(2)
        if args.guide_range:
            from tools.noctus.dev.compliance import check_product_guide_cochange_range
            issues = check_product_guide_cochange_range(args.guide_range)
        else:
            issues = check_product_guide_cochange(commit_message=_msg)
        if not issues:
            print(f"  {GREEN}\u2713 product-guide-cochange: clean (no staged behaviour change without its help-chat guide).{RESET}")
            sys.exit(0)
        print(f"  {RED}\u2717 {len(issues)} product-guide-cochange issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('product','?')} {i.get('file','?')} \u2014 {i['issue']}")
        blocking = any(i.get("severity") in ("high", "critical", "error") for i in issues)
        sys.exit(1 if blocking else 0)

    elif args.merge_gate_inventory:
        from tools.noctus.dev.gate_alignment import merge_inventory
        if not args.out:
            print("--merge-gate-inventory requires --out FILE", file=sys.stderr)
            sys.exit(2)
        try:
            _texts = [Path(f).expanduser().read_text(encoding="utf-8") if Path(f).expanduser().exists() else ""
                      for f in args.merge_gate_inventory]
            _merged, _conflicted, _notes = merge_inventory(*_texts)
        except (OSError, ValueError) as exc:  # UnicodeDecodeError / JSONDecodeError are ValueErrors
            print(f"--merge-gate-inventory: cannot merge: {exc}", file=sys.stderr)
            sys.exit(2)
        for _n in _notes:
            print(_n, file=sys.stderr)
        Path(args.out).expanduser().write_text(_merged, encoding="utf-8")
        sys.exit(10 if _conflicted else 0)

    elif args.merge_ledger_render:
        from tools.noctus.dev.ledger_render_merge import merge_render
        if not args.out:
            print("--merge-ledger-render requires --out FILE", file=sys.stderr)
            sys.exit(2)
        _rel, *_files = args.merge_ledger_render
        try:
            _text, _notes = merge_render(_rel, *[Path(f).expanduser() for f in _files],
                                       root=Path(args.worktree_path).expanduser().resolve() if args.worktree_path else None)
        except (OSError, ValueError, KeyError) as exc:
            print(f"--merge-ledger-render: cannot render: {exc}", file=sys.stderr)
            sys.exit(2)
        for _n in _notes:
            print(_n, file=sys.stderr)
        if _text is None:
            sys.exit(10)
        Path(args.out).expanduser().write_text(_text, encoding="utf-8")
        sys.exit(0)

    elif args.merge_lgpd_warnings:
        from tools.noctus.dev.lgpd import merge_warnings
        if not args.out:
            print("--merge-lgpd-warnings requires --out FILE", file=sys.stderr)
            sys.exit(2)
        try:
            _texts = [Path(f).expanduser().read_text(encoding="utf-8") if Path(f).expanduser().exists() else ""
                      for f in args.merge_lgpd_warnings]
        except (OSError, UnicodeDecodeError) as exc:
            print(f"--merge-lgpd-warnings: cannot read input: {exc}", file=sys.stderr)
            sys.exit(2)
        _merged, _conflicted = merge_warnings(*_texts)
        Path(args.out).expanduser().write_text(_merged, encoding="utf-8")
        sys.exit(10 if _conflicted else 0)

    elif args.check_lgpd_entry_removal:
        from settings import REPO_ROOT as _LGPD_ROOT
        from tools.noctus.dev.compliance import check_lgpd_entry_removal, check_lgpd_entry_removal_range
        if args.lgpd_range:
            issues = check_lgpd_entry_removal_range(args.lgpd_range, repo_root=Path(_LGPD_ROOT))
        else:
            _msg = None
            if args.commit_msg_file:
                try:
                    _msg = Path(args.commit_msg_file).read_text(encoding="utf-8")
                except OSError as exc:
                    print(f"  {RED}\u2717 cannot read --commit-msg-file: {exc}{RESET}")
                    sys.exit(2)
            issues = check_lgpd_entry_removal(repo_root=Path(_LGPD_ROOT), commit_message=_msg)
        if not issues:
            print(f"  {GREEN}\u2713 lgpd-entry-removal: clean (no unresolved LGPD entry removed).{RESET}")
            sys.exit(0)
        print(f"  {RED}\u2717 {len(issues)} lgpd-entry-removal issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('file','?')} \u2014 {i['issue']}")
        sys.exit(1 if any(i.get("severity") in ("high", "critical", "error") for i in issues) else 0)

    elif args.check_llm_prompt_from_registry:
        from tools.noctus.dev.compliance import check_llm_prompt_from_registry
        if args.llm_prompt_replay:
            from tools.noctus.dev import llm_prompt_registry_scan as _lps
            from tools.noctus.dev.compliance import REPO_ROOT as _LP_ROOT
            _found = _lps.scan_tree(_LP_ROOT)
            _by: dict[str, int] = {}
            for _rel, _f in _found.items():
                _k = _rel.split("/")[1] if _rel.startswith("products/") else _rel.split("/")[0]
                _by[_k] = _by.get(_k, 0) + len(_f)
            print(f"  llm-prompt-from-registry replay: {sum(_by.values())} site(s) in {len(_found)} file(s); per product: {json.dumps(dict(sorted(_by.items())))}")
            sys.exit(0)
        _lp_paths = [p for p in (args.paths or "").split(",") if p] or None
        issues = check_llm_prompt_from_registry(paths=_lp_paths, log=args.llm_prompt_log)
        if not issues:
            print(f"  {GREEN}\u2713 llm-prompt-from-registry: no new LLM call site outside the prompt registry; ratchet holds.{RESET}")
            sys.exit(0)
        print(f"  {YELLOW}\u26a0 {len(issues)} llm-prompt-from-registry issue(s) (shadow, never blocks):{RESET}")
        for i in issues:
            print(f"    {YELLOW}[{i['severity']}]{RESET} {i.get('product','?')} {i.get('file','?')} \u2014 {i['issue']}")
        sys.exit(0)

    elif args.refresh_llm_prompt_from_registry_baseline:
        from tools.noctus.dev.compliance import refresh_llm_prompt_from_registry_baseline
        _bl = refresh_llm_prompt_from_registry_baseline()
        print(f"  baseline refreshed: {len(_bl)} file(s), {sum(_bl.values())} site(s).")
        sys.exit(0)

    elif args.check_config_sem_tela:
        from tools.noctus.dev.compliance import check_config_sem_tela, config_sem_tela_stale_baseline
        issues = check_config_sem_tela()
        _stale = config_sem_tela_stale_baseline()
        if _stale:
            print(f"  note: {len(_stale)} baseline entr(ies) retired -- run --refresh-config-sem-tela-baseline: {', '.join(_stale[:5])}")
        if not issues:
            print(f"  {GREEN}\u2713 config-sem-tela: every config/permission endpoint has a screen, a marker or a baseline entry.{RESET}")
            sys.exit(0)
        print(f"  {RED}\u2717 {len(issues)} config-sem-tela issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} \u2014 {i['issue']}")
        sys.exit(1)

    elif args.refresh_config_sem_tela_baseline:
        from tools.noctus.dev.compliance import refresh_config_sem_tela_baseline
        _bl = refresh_config_sem_tela_baseline()
        print(f"  baseline refreshed: {len(_bl)} entr(ies).")
        sys.exit(0)

    elif args.check_http_call_without_timeout:
        from tools.noctus.dev.compliance import check_http_call_without_timeout
        _hct_paths = [p for p in (args.paths or "").split(",") if p] or None
        issues = check_http_call_without_timeout(paths=_hct_paths)
        if not issues:
            print(f"  {GREEN}\u2713 http-call-without-timeout: every outbound HTTP call is bounded.{RESET}")
            sys.exit(0)
        print(f"  {RED}\u2717 {len(issues)} http-call-without-timeout issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} \u2014 {i['issue']}")
        sys.exit(1)

    elif args.check_documento_grava_pela_caixa:
        from tools.noctus.dev.compliance import check_documento_grava_pela_caixa
        _dgc_paths = [p for p in (args.paths or "").split(",") if p] or None
        issues = check_documento_grava_pela_caixa(paths=_dgc_paths)
        if not issues:
            print(f"  {GREEN}\u2713 documento-grava-pela-caixa: every document is stored through the box seam.{RESET}")
            sys.exit(0)
        print(f"  {RED}\u2717 {len(issues)} documento-grava-pela-caixa issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} \u2014 {i['issue']}")
        sys.exit(1)

    elif args.refresh_documento_grava_pela_caixa_baseline:
        from tools.noctus.dev.compliance import refresh_documento_grava_pela_caixa_baseline
        _bl = refresh_documento_grava_pela_caixa_baseline()
        print(f"  baseline refreshed: {len(_bl)} file(s), {sum(_bl.values())} site(s).")
        sys.exit(0)

    elif args.refresh_http_timeout_baseline:
        from tools.noctus.dev.compliance import refresh_http_timeout_baseline
        _bl = refresh_http_timeout_baseline()
        print(f"  baseline refreshed: {len(_bl)} file(s), {sum(_bl.values())} site(s).")
        sys.exit(0)

    elif args.check_migration_number_refs_in_tests:
        from tools.noctus.dev.compliance import check_migration_number_refs_in_tests
        _mnr_paths = [p for p in (args.paths or "").split(",") if p] or None
        issues = check_migration_number_refs_in_tests(paths=_mnr_paths)
        if not issues:
            print(f"  {GREEN}\u2713 migration-number-refs-in-tests: no new by-number migration references.{RESET}")
            sys.exit(0)
        print(f"  {RED}\u2717 {len(issues)} migration-number-refs-in-tests issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('product','?')} {i.get('file','?')} \u2014 {i['issue']}")
        sys.exit(1)

    elif args.check_local_pipeline_board:
        from tools.noctus.dev.compliance import check_local_pipeline_board
        _lpb_paths = [p for p in (args.paths or "").split(",") if p] or None
        issues = check_local_pipeline_board(paths=_lpb_paths)
        if not issues:
            print(f"  {GREEN}\u2713 local-pipeline-board: no new product-local board/card layer; marker ratchet holds.{RESET}")
            sys.exit(0)
        print(f"  {YELLOW}\u26a0 {len(issues)} local-pipeline-board issue(s):{RESET}")
        for i in issues:
            print(f"    {YELLOW}[{i['severity']}]{RESET} {i.get('product','?')} {i.get('file','?')} \u2014 {i['issue']}")
        sys.exit(1 if any(i.get("severity") in ("high", "critical", "error") for i in issues) else 0)

    elif args.refresh_pipeline_board_markers_baseline:
        from tools.noctus.dev.compliance import refresh_pipeline_board_markers_baseline
        print(f"  baseline refreshed: {refresh_pipeline_board_markers_baseline()} marker file(s).")
        sys.exit(0)

    elif args.refresh_migration_number_refs_baseline:
        from tools.noctus.dev.compliance import refresh_migration_number_refs_baseline
        _bl = refresh_migration_number_refs_baseline()
        print(f"  baseline refreshed: {len(_bl)} file(s), {sum(_bl.values())} reference(s).")
        sys.exit(0)

    elif args.lower_mutation_invalidate_only_baseline:
        from tools.noctus.dev.compliance import lower_mutation_invalidate_only_baseline
        _bl = lower_mutation_invalidate_only_baseline()
        print(f"  baseline lowered: {len(_bl)} file(s), {sum(_bl.values())} invalidate-only mutation(s) left.")
        sys.exit(0)

    elif args.async_handlers_to_def:
        from tools.noctus.dev.async_handlers_to_def import async_handlers_to_def
        _r = async_handlers_to_def(args.async_handlers_to_def, apply=args.apply)
        print(json.dumps(_r, indent=2, ensure_ascii=False))
        sys.exit(0 if _r.get("ok") else 1)

    elif args.check_async_handler_sync_db:
        from tools.noctus.dev.compliance import check_async_handler_sync_db
        issues = check_async_handler_sync_db()
        if not issues:
            print(f"  {GREEN}✓ async-handler-sync-db: clean (no file above its baseline).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} async-handler-sync-db issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('file','?')} — {i['issue']}")
        sys.exit(1)

    elif args.check_signed_url_ttl or args.check_pii_query_params:
        from tools.noctus.dev import compliance as _cmp
        _name, _fn = ("signed-url-ttl", _cmp.check_signed_url_ttl) if args.check_signed_url_ttl else ("pii-query-params", _cmp.check_pii_query_params)
        issues = _fn()
        if not issues:
            print(f"  {GREEN}\u2713 {_name}: clean (no file above its baseline).{RESET}")
            sys.exit(0)
        print(f"  {RED}\u2717 {len(issues)} {_name} issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('file','?')} \u2014 {i['issue']}")
        sys.exit(1)

    elif args.lower_signed_url_ttl_baseline or args.lower_pii_query_params_baseline:
        from tools.noctus.dev import url_hygiene as _uh
        _lo = _uh.lower_signed_url_ttl_baseline if args.lower_signed_url_ttl_baseline else _uh.lower_pii_query_params_baseline
        _bl = _lo()
        print(f"  baseline lowered: {len(_bl)} file(s), {sum(_bl.values())} hit(s).")
        sys.exit(0)

    elif args.lower_async_handler_sync_db_baseline:
        from tools.noctus.dev.compliance import lower_async_handler_sync_db_baseline
        _bl = lower_async_handler_sync_db_baseline()
        print(f"  baseline lowered: {len(_bl)} file(s), {sum(_bl.values())} handler(s).")
        sys.exit(0)

    elif args.lower_form_submit_refusal_baseline:
        from tools.noctus.dev.compliance import lower_form_submit_refusal_baseline
        _bl = lower_form_submit_refusal_baseline()
        print(f"  baseline lowered: {len(_bl)} file(s), {sum(_bl.values())} unrendered form-submit refusal(s).")
        sys.exit(0)
    elif args.check_silent_refusal:
        from tools.noctus.dev.compliance import check_silent_refusal, _FSR_BASELINE_REL, REPO_ROOT as _FSR_ROOT
        issues = check_silent_refusal()
        try:
            _fsr = json.loads(_FSR_ROOT.joinpath(*_FSR_BASELINE_REL).read_text(encoding="utf-8")).get("arquivos", {})
            print(f"  form-submit refusal ratchet: {sum(_fsr.values())} baselined site(s) in {len(_fsr)} file(s) (only goes down).")
        except (OSError, ValueError):
            print("  form-submit refusal ratchet: baseline unreadable.")
        if not issues:
            print(f"  {GREEN}✓ silent-refusal: clean (no empty-over-error branch, no unobserved upload refusal, no form submit above its baseline).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} silent-refusal issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('file','?')} — {i['issue']}")
        sys.exit(1)
    elif args.check_stale_after_write:
        from tools.noctus.dev.compliance import check_stale_after_write
        issues = check_stale_after_write()
        if not issues:
            print(f"  {GREEN}✓ stale-after-write: clean (every write refreshes its family; every job start hands off).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} stale-after-write issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('file','?')} — {i['issue']}")
        sys.exit(1)

    elif args.check_module_page_status_rows or args.check_stage_list_not_in_code:
        from tools.noctus.dev import compliance as _cmp
        _name, _fn = (("module_page_status_rows", _cmp.check_module_page_status_rows) if args.check_module_page_status_rows
                      else ("stage_list_not_in_code", _cmp.check_stage_list_not_in_code))
        issues = _fn()
        if not issues:
            print(f"  {GREEN}✓ {_name} clean (warn-first; baseline-ratcheted).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} {_name} issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('product','?')} {i.get('file','?')} — {i['issue']}")
        # warn-first: only a high/critical severity blocks (W9 flips these keepers to `high`).
        sys.exit(1 if any(i.get("severity") in ("high", "critical", "error") for i in issues) else 0)

    elif args.lower_module_page_status_rows_baseline or args.lower_stage_list_not_in_code_baseline:
        from tools.noctus.dev import compliance as _cmp
        _bl = (_cmp.lower_module_page_status_rows_baseline() if args.lower_module_page_status_rows_baseline
               else _cmp.lower_stage_list_not_in_code_baseline())
        print(f"  {GREEN}✓ baseline lowered:{RESET} {_bl}")
        sys.exit(0)

    elif args.check_mutation_invalidate_only:
        from tools.noctus.dev.compliance import check_mutation_invalidate_only
        issues = check_mutation_invalidate_only()
        if not issues:
            print(f"  {GREEN}✓ mutation-invalidate-only: clean (no file above its baseline).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} mutation-invalidate-only issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('file','?')} — {i['issue']}")
        sys.exit(1)

    elif args.check_agent_prompt_text_in_code:
        from tools.noctus.dev.compliance import check_agent_prompt_text_in_code
        issues = check_agent_prompt_text_in_code()
        if not issues:
            print(f"  {GREEN}✓ agent-prompt-text-in-code: clean (no prompt literal above the baseline).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} agent-prompt-text-in-code issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('file','?')} — {i['issue']}")
        sys.exit(1)

    elif args.check_llm_usage_context_entry:
        from tools.noctus.dev.compliance import check_llm_usage_context_entry
        issues = check_llm_usage_context_entry()
        if not issues:
            print(f"  {GREEN}✓ llm-usage-context-entry: clean.{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} llm-usage-context-entry issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('product','?')} {i.get('file','?')} — {i['issue']}")
        sys.exit(1)

    elif args.check_upload_route_body_override:
        from tools.noctus.dev.compliance import check_upload_route_body_override
        issues = check_upload_route_body_override()
        if not issues:
            print(f"  {GREEN}✓ upload-route-body-override: clean (every UploadFile route has a max_body_path_overrides entry).{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} upload-route-body-override issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('product','?')} {i.get('file','?')} — {i['issue']}")
        blocking = any(i.get("severity") in ("high", "critical", "error") for i in issues)
        sys.exit(1 if blocking else 0)

    elif args.check_stand_in_conformance:
        from tools.noctus.dev.compliance import check_stand_in_conformance
        issues = check_stand_in_conformance()
        if not issues:
            print(f"  {GREEN}✓ stand-in-conformance: clean (every stand-in resolved cleanly against a real object; no unlisted cross-column CHECK).{RESET}")
            sys.exit(0)
        inconclusive = [i for i in issues if i.get("status") == "inconclusive"]
        findings = [i for i in issues if i.get("status") == "finding"]
        # Leg B(iv) is DELIBERATELY advisory — the fleet-wide migration scan
        # surfaces a substantial PRE-EXISTING backlog of unreviewed
        # cross-column CHECK constraints unrelated to any one fix; blocking
        # every commit on that backlog would be a big-bang gate this
        # detector's first landing does not intend to be. Legs A/B(i)/B(ii)/
        # B(iii) block — they pin the three failures this detector was built
        # against and this repo is proven clean on today.
        blocking_findings = [f for f in findings if f.get("leg") != "B(iv)"]
        if inconclusive:
            print(f"  {YELLOW}⚠ {len(inconclusive)} stand-in-conformance INCONCLUSIVE (not measured, not ok):{RESET}")
            for i in inconclusive:
                print(f"    {YELLOW}[{i['leg']}]{RESET} {i.get('product','?')} {i.get('file','?')} — {i['issue']}")
        if findings:
            print(f"  {RED}✗ {len(findings)} stand-in-conformance finding(s):{RESET}")
            for i in findings:
                marker = "(advisory — leg B(iv), pre-existing backlog)" if i.get("leg") == "B(iv)" else ""
                print(f"    {RED}[{i['severity']}/{i['leg']}]{RESET} {i.get('product','?')} {i.get('file','?')} — {i['issue']} {marker}")
        blocking = any(f.get("severity") in ("high", "critical", "error") for f in blocking_findings)
        sys.exit(1 if blocking else 0)

    elif args.check_piped_exit_code_pattern:
        from tools.noctus.dev.compliance import check_piped_exit_code_pattern
        # `--paths` (comma-separated, staged-files idiom shared with
        # `--check-storage-bucket-public`) scopes the scan to THIS commit's
        # staged shell/hook/workflow surface — pre-commit's mode, so an
        # immutable pre-existing offender never re-blocks a commit that
        # never touches it. Omitted, this is the full-tree audit mode.
        _piped_paths = [p for p in (args.paths or "").split(",") if p] or None
        issues = check_piped_exit_code_pattern(paths=_piped_paths)
        if not issues:
            print(f"  {GREEN}✓ piped-exit-code-pattern: clean (no $?/if/&&/|| read off a pipeline's LAST stage).{RESET}")
            sys.exit(0)
        print(f"  {YELLOW}⚠ {len(issues)} piped-exit-code-pattern issue(s) (advisory — every finding measured on this tree is `warning`, see the keeper's docstring):{RESET}")
        for i in issues:
            print(f"    {YELLOW}[{i['severity']}]{RESET} {i.get('file','?')} — {i['issue']}")
        blocking = any(i.get("severity") in ("high", "critical", "error") for i in issues)
        sys.exit(1 if blocking else 0)

    elif args.check_ledger_drain_after_settle:
        from tools.noctus.dev.compliance import check_ledger_drain_after_settle
        issues = check_ledger_drain_after_settle()
        if not issues:
            print(f"  {GREEN}✓ ledger-drain: every ledger written in a run has a stage that ships it.{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} ledger-drain issue(s) (HARD-BLOCK):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('file','?')} — {i['issue']}")
        sys.exit(1)

    elif args.check_engineer_slice_scored:
        from tools.noctus.dev.compliance import check_engineer_slice_scored
        issues = check_engineer_slice_scored()
        high = [i for i in issues if i["severity"] == "high"]
        if not issues:
            print(f"  {GREEN}✓ engineer-slice-scored: every landed engineer slice has a score row.{RESET}")
            sys.exit(0)
        print(f"  {RED if high else YELLOW}{'✗' if high else '⚠'} {len(issues)} unscored engineer slice(s) ({len(high)} owned by this session → blocking):{RESET}")
        for i in issues:
            print(f"    [{i['severity']}] {i['issue']}")
        sys.exit(1 if high else 0)

    elif args.check_orchestrator_inline_over_cutoff:
        from tools.noctus.dev.compliance import check_orchestrator_inline_over_cutoff
        _since = None
        if args.inline_cutoff_replay_days is not None:
            import datetime as _dt
            _since = (_dt.date.today() - _dt.timedelta(days=args.inline_cutoff_replay_days)).isoformat()
        issues = check_orchestrator_inline_over_cutoff(since=_since, log=args.inline_cutoff_log)
        if not issues:
            print(f"  {GREEN}\u2713 orchestrator-inline-over-cutoff: no unexplained over-cutoff inline delivery.{RESET}")
            sys.exit(0)
        print(f"  {YELLOW}\u26a0 {len(issues)} unexplained over-cutoff inline delivery(ies) (shadow, never blocks):{RESET}")
        for i in issues:
            print(f"    [{i['severity']}] {i['issue']}")
        sys.exit(0)

    elif args.check_ac_test_trace:
        from tools.noctus.dev.compliance import check_ac_test_trace
        issues = check_ac_test_trace(base=args.ac_trace_base)
        if not issues:
            print(f"  {GREEN}\u2713 ac-test-trace: every cited acceptance criterion has a changed test (or no Spec: trailer).{RESET}")
            sys.exit(0)
        print(f"  {YELLOW}\u26a0 {len(issues)} ac-test-trace issue(s) (warning here; enqueue refuses from 2026-12-11):{RESET}")
        for i in issues:
            print(f"    [{i['severity']}] {i['file']} \u2014 {i['issue']}")
        sys.exit(1)

    elif args.check_guard_hooks_registered:
        from tools.noctus.dev.compliance import check_guard_hooks_registered
        issues = check_guard_hooks_registered()
        if not issues:
            print(f"  {GREEN}✓ guard-hooks-registered: every claude-guard-*.py is wired in .claude/settings.json.{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} unregistered guard hook(s):{RESET}")
        for i in issues:
            print(f"    [{i['severity']}] {i['issue']}")
        sys.exit(1)

    elif args.check_stale_branch_pointers:
        from tools.noctus.dev.compliance import check_stale_branch_pointers
        from tools.noctus.dev import branch_pointer as _bp
        _healed: list[str] = []
        issues = check_stale_branch_pointers(
            heal=lambda b, note: _bp.update(branch=b, status="shipped", notes=note, push_dev=True), healed_out=_healed)
        high = [i for i in issues if i["severity"] == "high"]
        if _healed:
            print(f"  {GREEN}✓ stale-branch-pointers: healed {len(_healed)} landed pointer(s) to shipped: {', '.join(_healed)}{RESET}")
        if not issues:
            print(f"  {GREEN}✓ stale-branch-pointers: every landed branch's pointer is closed.{RESET}")
            sys.exit(0)
        color = RED if high else YELLOW
        print(f"  {color}{'✗' if high else '⚠'} {len(issues)} stale branch pointer(s) "
              f"({len(high)} owned by this session → blocking):{RESET}")
        for i in issues:
            print(f"    [{i['severity']}] {i['issue']}")
        sys.exit(1 if high else 0)

    elif args.ensure_branch_pointer is not None:
        import settings as _bp_settings
        from tools.noctus.dev.branch_pointer import ensure_for_push
        _ens = ensure_for_push(branch=args.ensure_branch_pointer, root=_bp_settings.REPO_ROOT)
        if not _ens.get("ok"):
            print(f"  {RED}✗ branch-pointer for '{args.ensure_branch_pointer}' could not be written: {_ens.get('error')}{RESET}")
            sys.exit(1)
        _note = f" ({'; '.join(_ens['reasons'])})" if _ens.get("reasons") else ""
        _pub = "" if _ens.get("published", True) else f" - NOT published to origin/ledgers ({_ens.get('publish_error')}); spooled, publishes with the next write"
        print(f"  {GREEN}✓ branch-pointer {_ens['action']}: {args.ensure_branch_pointer}{_note}{_pub}{RESET}")
        sys.exit(0)

    elif args.check_branch_tree_mirror is not None:
        from tools.noctus.dev.compliance import check_branch_tree_mirror
        branch_arg = None if args.check_branch_tree_mirror == "__all__" else args.check_branch_tree_mirror
        issues = check_branch_tree_mirror(branch=branch_arg)
        if not issues:
            label = branch_arg or "all non-terminal branches"
            print(f"  {GREEN}✓ branch-tree-mirror: {label} — pointer intact.{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} branch-tree-mirror issue(s) (HARD-BLOCK):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('file','?')} — {i['issue']}")
        sys.exit(1)

    elif args.check_dangling_remote_branches:
        from tools.noctus.dev.compliance import check_dangling_remote_branches
        issues = check_dangling_remote_branches()
        if not issues:
            print(f"  {GREEN}✓ dangling-remote-branches: 0 unique-aged remote branches.{RESET}")
            sys.exit(0)
        print(f"  {YELLOW}⚠ {len(issues)} dangling-remote-branch finding(s) (advisory):{RESET}")
        for i in issues:
            print(f"    {YELLOW}[{i['severity']}]{RESET} {i.get('file','?')} — {i['issue'][:120]}")
        # severity=warning only — advisory, never blocks commits.
        sys.exit(0)

    elif args.check_learning_ledger_lifecycle:
        from tools.noctus.dev.compliance import check_learning_ledger_lifecycle
        issues = check_learning_ledger_lifecycle()
        if not issues:
            print(f"  {GREEN}✓ learning_ledger_lifecycle clean.{RESET}"); sys.exit(0)
        print(f"  {YELLOW}⚠ {len(issues)} learning_ledger_lifecycle finding(s) (advisory):{RESET}")
        for i in issues:
            print(f"    {YELLOW}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        # severity=warning (shadow) — advisory, never blocks.
        sys.exit(0)

    elif args.skill_routing_report:
        from tools.noctus.dev import skill_routing_eval
        print(skill_routing_eval.format_report(skill_routing_eval.evaluate(skill_routing_eval.load_entries(), skill_routing_eval.load_corpus())))
        sys.exit(0)

    elif args.check_skill_listing_budget:
        from tools.noctus.dev.compliance import check_skill_listing_budget
        issues = check_skill_listing_budget()
        if not issues:
            print(f"  {GREEN}✓ skill_listing_budget clean.{RESET}"); sys.exit(0)
        print(f"  {YELLOW}⚠ {len(issues)} skill_listing_budget finding(s) (advisory):{RESET}")
        for i in issues:
            print(f"    {YELLOW}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        # severity=warning (shadow) — advisory, never blocks commits.
        sys.exit(0)

    elif args.check_vendored_skill_register:
        from tools.noctus.dev.compliance import check_vendored_skill_register
        issues = check_vendored_skill_register()
        if not issues:
            print(f"  {GREEN}✓ vendored_skill_register clean.{RESET}"); sys.exit(0)
        print(f"  {RED}✗ {len(issues)} vendored_skill_register issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        sys.exit(1)

    elif args.check_skill_format or args.check_agent_format or args.check_agent_archetype_contract or args.check_agent_names_resolve:
        from tools.noctus.dev.compliance import (
            check_skill_format, check_agent_format, check_agent_archetype_contract,
            check_agent_names_resolve,
        )
        issues: list = []
        which = []
        if args.check_skill_format:
            issues += check_skill_format(); which.append("skill-format")
        if args.check_agent_format:
            issues += check_agent_format(); which.append("agent-format")
        if args.check_agent_archetype_contract:
            issues += check_agent_archetype_contract(); which.append("agent-archetype-contract")
        if args.check_agent_names_resolve:
            issues += check_agent_names_resolve(); which.append("agent-names-resolve")
        label = " + ".join(which)
        if not issues:
            print(f"  {GREEN}✓ harness-layer {label}: clean.{RESET}")
            sys.exit(0)
        print(f"  {RED}✗ {len(issues)} harness-layer {label} issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} — {i['issue']}")
        # Exit 1 only if any HIGH/CRITICAL (warnings don't block).
        blocking = any(i.get("severity") in ("high", "critical") for i in issues)
        sys.exit(1 if blocking else 0)

    elif args.refs:
        from tools.noctus.dev.refs import find_refs
        result = find_refs(args.refs)
        print(f"  {BOLD}Pattern:{RESET} {result.pattern}")
        print(f"  {BOLD}Files scanned:{RESET} {result.total_files}")
        print(f"  {BOLD}Total matches:{RESET} {result.total_matches}\n")
        if args.json:
            print(json.dumps(result.to_dict(), indent=2))
        else:
            grouped = {}
            for m in result.matches:
                grouped.setdefault(m.file, []).append((m.line, m.text))
            for file in sorted(grouped):
                print(f"  {BOLD}{file}{RESET}")
                for ln, text in grouped[file][:8]:
                    print(f"    {ln}: {text[:140]}")
                if len(grouped[file]) > 8:
                    print(f"    … {len(grouped[file]) - 8} more matches")

    elif args.graph_build:
        from tools.noctus.graph.build import build_and_write
        result = build_and_write(
            scope=args.graph_build,
            output_dir=args.graph_output,
            memory_root=args.graph_memory_root,
        )
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print(f"  {BOLD}Scope:{RESET} {result['scope']}")
            print(f"  {BOLD}Nodes:{RESET} {result['nodes_count']}")
            print(f"  {BOLD}Edges:{RESET} {result['edges_count']}")
            print(f"  {BOLD}Clustering:{RESET} {result['clustering']}")
            print(f"  {BOLD}Took:{RESET} {result['took_seconds']}s")
            print(f"  {BOLD}Output:{RESET} {result['output_dir']}")
            print(f"    {GREEN}graph.json{RESET}  {result['paths']['json']}")
            print(f"    {GREEN}graph.html{RESET}  {result['paths']['html']}")
            print(f"    {GREEN}REPORT.md{RESET}   {result['paths']['report']}")
            print(f"\n  Open `{result['paths']['html']}` in a browser. Or query via MCP: `noctus.graph.query`.")

    elif args.build:
        from tools.noctus.dev.build import build_products
        slugs = [args.product] if args.product else None
        result = build_products(slugs=slugs, changed_only=args.changed)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            color = GREEN if result["all_green"] else RED
            print(f"  {BOLD}Total:{RESET} {result['total_duration_seconds']}s  |  All green: {color}{result['all_green']}{RESET}")
            for r in result["results"]:
                color = GREEN if r["success"] else RED
                print(f"    {color}{'✓' if r['success'] else '✗'}{RESET} {r['product']:<20} {r['duration_seconds']:>6.2f}s  {r['summary'][:80]}")

    elif args.status:
        from tools.noctus.dev.status import project_status_digest
        result = project_status_digest()
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print(f"  {BOLD}Total projects:{RESET} {result['total']}")
            for bucket, count in result["buckets"].items():
                if count > 0:
                    print(f"    {bucket}: {count}")
            print()
            for p in result["projects"]:
                icon = p["status_icon"] if p["status_icon"] != "none" else "·"
                progress = p["subtask_progress"]
                flags = f" {RED}[{len(p['flags'])} flags]{RESET}" if p["flags"] else ""
                print(f"  {icon} {p['slug']:<40} {p['location']:<25} {progress:>10}{flags}")

    elif args.check_three_way_sync:
        from tools.noctus.dev.three_way_sync import check_three_way_sync
        result = check_three_way_sync()
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print(f"  {BOLD}Memory dir:{RESET} {result['memory_dir']}")
            print(f"  {BOLD}Memory files checked:{RESET} {result['checked']}")
            stats = result.get("stats") or {}
            for k, v in stats.items():
                print(f"    {k}: {v}")
            issues = result.get("issues") or []
            if not issues:
                print(f"  {GREEN}✓ three-way sync clean.{RESET}")
            else:
                color = RED if any(i["severity"] == "high" for i in issues) else YELLOW
                print(f"  {color}{len(issues)} issue(s):{RESET}")
                for i in issues[:30]:
                    sev_color = RED if i["severity"] == "high" else YELLOW
                    print(f"    {sev_color}[{i['severity']}]{RESET} {i['file']}: {i['issue'][:160]}")
                if len(issues) > 30:
                    print(f"    … {len(issues) - 30} more")

    elif args.scan_recurrence:
        from tools.noctus.dev.recurrence import scan_recurrence
        result = scan_recurrence()
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            stats = result["stats"]
            print(f"  {BOLD}Findings:{RESET} {stats['total_findings']} (high: {stats['high_severity']}, warning: {stats['warning_severity']})")
            for f in result["findings"][:30]:
                color = RED if f["severity"] == "high" else YELLOW
                print(f"  {color}[{f['severity']}]{RESET} {f['classification']} ×{f['count']}: {f['line_text'][:90]}")
                for o in f["occurrences"][:5]:
                    print(f"      • {o}")
                if len(f["occurrences"]) > 5:
                    print(f"      … {len(f['occurrences']) - 5} more")

    elif args.scan_helpers:
        from tools.noctus.dev.recurrence import scan_cross_product_helpers
        result = scan_cross_product_helpers()
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            stats = result["stats"]
            print(f"  {BOLD}Cross-product helpers:{RESET} {stats['total_findings']} names recur (high N>=3: {stats['high_severity']}, warning N=2: {stats['warning_severity']})")
            print()
            for f in result["findings"][:40]:
                color = RED if f["severity"] == "high" else YELLOW
                print(f"  {color}[{f['severity']}]{RESET} {BOLD}{f['helper_name']}{RESET}  in {f['product_count']} products: {', '.join(f['products'])}")
                # Suggestion text — wrap at 100 chars for readability
                sugg = f["suggestion"]
                while sugg:
                    print(f"      → {sugg[:96]}")
                    sugg = sugg[96:]

    elif args.scan_blocks:
        from tools.noctus.dev.recurrence import scan_block_patterns
        kw = {"min_count": args.min_count} if args.min_count else {}
        result = scan_block_patterns(**kw)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            stats = result["stats"]
            print(f"  {BOLD}Block-pattern recurrence:{RESET} {stats['total_findings']} (high N>={stats.get('must_formalize_threshold', 3)}: {stats['high_severity']}, warning: {stats['warning_severity']})")
            print()
            for f in result["findings"][:20]:
                color = RED if f["severity"] == "high" else YELLOW
                body = ", ".join(f["body_targets"][:3])
                exc = f["handler_shape"][0] if f["handler_shape"] else ""
                print(f"  {color}[{f['severity']}]{RESET} ×{f['occurrence_count']} ({f['product_count']}p)  body=[{body}]  except=[{exc[:60]}]")
                for o in f["occurrences"][:5]:
                    print(f"      • {o}")
                if len(f["occurrences"]) > 5:
                    print(f"      … {len(f['occurrences']) - 5} more")
                sugg = f["suggestion"]
                while sugg:
                    print(f"      → {sugg[:96]}")
                    sugg = sugg[96:]

    elif args.scan_within_product:
        from tools.noctus.dev.recurrence import scan_within_product_helpers
        kw = {"min_count": args.min_count} if args.min_count else {}
        result = scan_within_product_helpers(**kw)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            stats = result["stats"]
            print(f"  {BOLD}Within-product recurrence:{RESET} {stats['total_findings']} (high N>=5: {stats['high_severity']}, warning: {stats['warning_severity']})")
            print()
            for f in result["findings"][:25]:
                color = RED if f["severity"] == "high" else YELLOW
                print(f"  {color}[{f['severity']}]{RESET} {BOLD}{f['product']}/{f['helper_name']}{RESET} ×{f['file_count']} files")
                for fp in f["files"][:4]:
                    print(f"      • {fp}")
                if len(f["files"]) > 4:
                    print(f"      … {len(f['files']) - 4} more")

    elif args.scan_test_fixtures:
        from tools.noctus.dev.recurrence import scan_test_fixture_recurrence
        kw = {"min_count": args.min_count} if args.min_count else {}
        result = scan_test_fixture_recurrence(**kw)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            stats = result["stats"]
            print(f"  {BOLD}Test fixture recurrence:{RESET} {stats['total_findings']} (high N>=3: {stats['high_severity']}, warning: {stats['warning_severity']})")
            print()
            for f in result["findings"][:30]:
                color = RED if f["severity"] == "high" else YELLOW
                print(f"  {color}[{f['severity']}]{RESET} {BOLD}{f['helper_name']}{RESET}  in {f['product_count']} products: {', '.join(f['products'])}")

    elif args.scan_migrations:
        from tools.noctus.dev.recurrence import scan_migration_patterns
        kw = {"min_count": args.min_count} if args.min_count else {}
        result = scan_migration_patterns(**kw)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            stats = result["stats"]
            print(f"  {BOLD}SQL migration patterns:{RESET} {stats['total_findings']} (high N>=3: {stats['high_severity']}, warning: {stats['warning_severity']})  ({stats['patterns_probed']} probes)")
            print()
            for f in result["findings"]:
                color = RED if f["severity"] == "high" else YELLOW
                print(f"  {color}[{f['severity']}]{RESET} {BOLD}{f['pattern_name']}{RESET}  in {f['product_count']}p ({f['total_occurrences']} occurrences)")
                for p, n in sorted(f["occurrences_by_product"].items(), key=lambda x: -x[1]):
                    print(f"      • {p}: {n}×")
                sugg = f["suggestion"]
                while sugg:
                    print(f"      → {sugg[:96]}")
                    sugg = sugg[96:]

    elif args.scan_pydantic:
        from tools.noctus.dev.recurrence import scan_pydantic_model_shapes
        kw = {"min_count": args.min_count} if args.min_count else {}
        result = scan_pydantic_model_shapes(**kw)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            stats = result["stats"]
            print(f"  {BOLD}Pydantic shape recurrence:{RESET} {stats['total_findings']} (high N>=3: {stats['high_severity']}, warning: {stats['warning_severity']})")
            print()
            for f in result["findings"][:20]:
                color = RED if f["severity"] == "high" else YELLOW
                cn = sorted({o["class_name"] for o in f["occurrences"]})
                fields = ", ".join(f"{n}: {t}" for n, t in f["field_set"][:5])
                print(f"  {color}[{f['severity']}]{RESET} ×{f['product_count']}p  classes={cn}  fields=({fields})")
                for o in f["occurrences"][:5]:
                    print(f"      • {o['class_name']} @ {o['file']}")

    elif args.scan_service_lines:
        from tools.noctus.dev.recurrence import scan_service_line_recurrence
        result = scan_service_line_recurrence()
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            stats = result["stats"]
            print(f"  {BOLD}Service-line recurrence:{RESET} {stats['total_findings']} lines recur (high N>=3: {stats['high_severity']}, warning N=2: {stats['warning_severity']})")
            print()
            for f in result["findings"][:30]:
                color = RED if f["severity"] == "high" else YELLOW
                print(f"  {color}[{f['severity']}]{RESET} ×{f['product_count']}p: {f['line_text'][:100]}")
                print(f"      products: {', '.join(f['products'])}")
                sugg = f["suggestion"]
                if sugg:
                    while sugg:
                        print(f"      → {sugg[:96]}")
                        sugg = sugg[96:]

    elif args.scan_wiring:
        from tools.noctus.dev.scan_wiring import scan_wiring
        # Honour the line-170 worktree override: scan_wiring defaults to
        # `REPO_ROOT` when `repo_root=None`, and that import-time snapshot
        # predates the rebind — so pass the (possibly overridden) value.
        from settings import REPO_ROOT
        result = scan_wiring(args.scan_wiring, repo_root=REPO_ROOT)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            if not result.get("ok", False):
                print(f"  {RED}✗ {result.get('error', 'scan failed')}{RESET}")
            else:
                t = result["totals"]
                color = GREEN if t["total"] == 0 else RED
                print(f"  {BOLD}Wiring scan ({result['product']}):{RESET} {color}{t['total']} finding(s){RESET}  "
                      f"(routes: {t['missing_routes']}, name-on-nome: {t['name_on_nome']}, "
                      f"shared-catch: {t['shared_catch_promise_all']})")
                print(f"  {BOLD}Diagnostics:{RESET} {result['fe_calls_found']} FE api-calls, "
                      f"{result['backend_routes_found']} backend routes")
                for leg, key in (("Leg A — missing routes", "missing_routes"),
                                 ("Leg B — name-on-nome", "name_on_nome"),
                                 ("Leg C — shared-catch Promise.all", "shared_catch_promise_all")):
                    for f in result[key][:20]:
                        print(f"    {RED}[{key}]{RESET} {f['file']}:{f['line']} — {f['detail'][:110]}")
                print(f"  {YELLOW}Next:{RESET} {result['next_action']}")
        sys.exit(1 if (result.get("ok", False) and result["totals"]["total"] > 0) else (2 if not result.get("ok", False) else 0))

    elif args.scan_remediation_markers:
        from tools.noctus.dev.scan_remediation_markers import scan_remediation_markers
        from settings import REPO_ROOT
        result = scan_remediation_markers(repo_root=REPO_ROOT)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            color = GREEN if result["exit_code"] == 0 else RED
            print(f"  {BOLD}NOC-REMEDIATE markers:{RESET} {result['total']} total  "
                  f"{color}({len(result['malformed'])} malformed, {len(result['on_except'])} on-except){RESET}")
            if result["by_class"]:
                print(f"  {BOLD}By class:{RESET} " + ", ".join(f"{c}={n}" for c, n in result["by_class"].items()))
            if result["promote_candidates"]:
                print(f"  {YELLOW}Promote (N≥3):{RESET} {', '.join(result['promote_candidates'])}")
            for label, key in (("FORBIDDEN on-except", "on_except"), ("malformed", "malformed")):
                for f in result[key][:20]:
                    print(f"    {RED}[{label}]{RESET} {f['path']}:{f['line']} — {f['text'][:90]}")
        sys.exit(result["exit_code"])

    elif args.review:
        from tools.noctus.dev.review import run_review
        mode = "evaluate" if args.evaluate else ("headless" if args.headless else "agent")
        # When --worktree-path is given the settings rebind above already
        # routes PRODUCTS_DIR; we also pass `products_dir=` explicitly to
        # `run_review` so the override is REDUNDANT-but-explicit (closes the
        # gap if a future refactor relinks review.py to anything that isn't
        # `from settings import PRODUCTS_DIR`).
        run_kwargs = {
            "product_slug": args.product,
            "mode": mode,
            "model": args.model,
        }
        if args.worktree_path:
            run_kwargs["products_dir"] = Path(args.worktree_path).expanduser().resolve() / "products"
        result = run_review(**run_kwargs)
        print(f"  {BOLD}Mode:{RESET} {mode}  |  Issues found: {result['issues_found']}")

        if mode == "agent":
            print(f"  {BOLD}No proposals filed by this call.{RESET} The in-session agent authors them.")
            print(f"  Agent review prompt (scroll up or pipe to a file):\n")
            print(result["review_prompt"])
        elif mode == "headless":
            color = GREEN if result["final_score"] == 100 else RED
            print(f"  Score: {color}{result['final_score']}/100{RESET}  |  Remaining: {result['remaining_issues']}")
            print(f"  LLM-authored: {result['llm_authored']}  |  Skeletons: {result['skeletons']}  |  Model: {args.model}")
            print(f"  {BOLD}No code was modified.{RESET} Review proposals in products/<product>/proposals/")
        elif mode == "evaluate":
            print(f"  {BOLD}Eval folder:{RESET} products/<product>/proposals/{result['eval_subdir']}/")
            print(f"  OpenAI proposals filed: {len([r for r in result['openai_results'] if r.get('mode') == 'llm'])}")
            print(f"  {YELLOW}Next:{RESET} in-session agent writes its own proposals + comparison.md in the same folder.")
        if args.json:
            print(json.dumps(result, indent=2, default=str))

    elif args.analyze:
        from tools.noctus.dev.analyzers import run_all_analyzers
        results = run_all_analyzers()
        print(f"  Duplicated functions: {len(results['duplicated_functions'])}")
        print(f"  Inline hooks: {len(results['inline_hooks'])}")
        print(f"  Python dep mismatches: {len(results['python_dep_mismatches'])}")
        tc = results['test_coverage']
        print(f"  Test gaps: {len(tc['issues'])}")
        if args.json:
            print(json.dumps(results, indent=2, default=str))

    elif args.discover:
        from tools.noctus.dev.analyzers import run_all_analyzers
        from tools.noctus.dev.ai_brain import analyze_findings, is_ai_available
        if not is_ai_available():
            print(f"  {YELLOW}AI disabled — set OPENAI_API_KEY{RESET}")
        else:
            findings = run_all_analyzers()
            proposals = analyze_findings(findings)
            for p in proposals:
                if p.get("type") == "proposal":
                    print(f"  {GREEN}→{RESET} {p['title']}")
                elif p.get("type") == "healthy":
                    print(f"  {GREEN}Platform healthy{RESET}")

    elif args.metrics:
        from tools.noctus.dev.analyzers import get_code_metrics
        metrics = get_code_metrics()
        print(f"  {'Product':<20} {'BE':<8} {'FE':<8} {'R':<4} {'S':<4} {'P':<4} {'H':<4}")
        print(f"  {'─'*20} {'─'*8} {'─'*8} {'─'*4} {'─'*4} {'─'*4} {'─'*4}")
        for m in metrics:
            print(f"  {m['product']:<20} {m['backend_lines']:<8} {m['frontend_lines']:<8} {m['routers']:<4} {m['services']:<4} {m['pages']:<4} {m['hooks']:<4}")

    elif args.sync_prompts:
        from tools.noctus.dev.master_prompts import verify_master_prompt
        bundle = verify_master_prompt(all_products=True, write=True)
        for r in bundle["products"]:
            status = f"{GREEN}synced{RESET}" if r.get("synced") else "up to date"
            print(f"  {r.get('slug', '?')}: {status}")

    elif args.test:
        from tools.noctus.dev.testing import run_all_tests
        results = run_all_tests()
        for r in results["products"]:
            color = GREEN if r.get("success") else RED
            print(f"  {r['product']:<20} {color}{r.get('passed', 0)} passed, {r.get('failed', 0)} failed{RESET}")
        print(f"\n  Total: {results['total_passed']} passed, {results['total_failed']} failed")

    # NOTE: `args.build` is handled earlier (parallel + scoped version with
    # `--changed` / `--product` support). The legacy `tools.testing.
    # build_all_frontends()` is kept available for direct callers but no
    # longer routed through the CLI.

    elif args.proposals:
        from tools.noctus.dev.proposals import list_proposals
        for p in list_proposals():
            color = GREEN if p["status"] == "accepted" else YELLOW if p["status"] == "pending" else RED
            print(f"  {color}[{p['status']}]{RESET} {p['title']} ({p['agent']})")

    elif args.verify_kb_sync:
        from tools.kb_sync import verify_kb_sync
        result = verify_kb_sync()
        if result["stdout"]:
            print(result["stdout"], end="")
        if result["stderr"]:
            print(result["stderr"], end="", file=sys.stderr)
        sys.exit(result["exit_code"])

    elif args.catalog:
        from tools.noctus.dev.catalog import generate_catalog
        result = generate_catalog(write=True)
        summary = result["summary"]
        print(f"  {BOLD}Catalog written:{RESET} {result['output_path']}")
        print(f"    {summary['total_symbols']} symbols · {summary['products']} products scanned")
        orph_color = YELLOW if summary['orphans'] else GREEN
        dup_color = YELLOW if summary['duplicate_candidates'] else GREEN
        print(f"    {orph_color}{summary['orphans']} orphans{RESET} · "
              f"{summary['single_consumer']} single-consumer · "
              f"{dup_color}{summary['duplicate_candidates']} duplicate candidates{RESET}")
        if args.json:
            print(json.dumps(result, indent=2, default=str))

    elif args.component_bundle:
        from tools.noctus.dev.component_bundle import bundle_component
        bundle = bundle_component(args.component_bundle)
        if bundle is None:
            print(f"  {RED}component not found:{RESET} {args.component_bundle!r}")
            sys.exit(1)
        data = bundle.model_dump()
        if args.json:
            print(json.dumps(data, indent=2, default=str))
        else:
            status_color = GREEN if data["validation_status"] == "validated" else YELLOW
            print(f"  {BOLD}component_bundle:{RESET} {args.component_bundle}")
            print(f"    validation_status: {status_color}{data['validation_status']}{RESET}")
            print(f"    last_touched:      {data['last_touched'] or '(untracked)'}")
            print(f"    types ({len(data['types'])}): {', '.join(data['types'][:3])}{'...' if len(data['types']) > 3 else ''}")
            print(f"    deps  ({len(data['deps'])}): {', '.join(data['deps'][:3])}{'...' if len(data['deps']) > 3 else ''}")
            print(f"    consumers ({len(data['consumers'])}): {', '.join(data['consumers'][:2])}{'...' if len(data['consumers']) > 2 else ''}")
            print(f"    tests: {'yes' if data['tests'] else 'none'}")
            print(f"    wiring_snippet:")
            for line in data["wiring_snippet"].splitlines()[:5]:
                print(f"      {line}")

    elif getattr(args, "component_list", False):
        from tools.noctus.dev.component_list import list_components
        filter_statuses = (
            [s.strip() for s in args.filter_status.split(",")]
            if getattr(args, "filter_status", None)
            else None
        )
        sort_order = getattr(args, "sort", "consumers_desc")
        entries = list_components(sort=sort_order, filter_status=filter_statuses)
        if args.json:
            print(json.dumps([e.model_dump() for e in entries], indent=2, default=str))
        else:
            total = len(entries)
            status_counts: dict[str, int] = {}
            for e in entries:
                status_counts[e.validation_status] = status_counts.get(e.validation_status, 0) + 1
            print(f"  {BOLD}Component catalog{RESET} ({total} organs)")
            parts = []
            for s, n in sorted(status_counts.items()):
                color = GREEN if s == "validated" else (YELLOW if s == "emerging" else (RED if s == "shelfware" else RESET))
                parts.append(f"{color}{n} {s}{RESET}")
            if parts:
                print(f"    " + " · ".join(parts))
            print("")
            print(f"  {'Name':<32} {'Consumers':>10}  {'Status':<12}")
            print(f"  {'-' * 32} {'-' * 10}  {'-' * 12}")
            for entry in entries:
                color = GREEN if entry.validation_status == "validated" else (
                    YELLOW if entry.validation_status == "emerging" else (
                    RED if entry.validation_status == "shelfware" else RESET))
                print(
                    f"  {entry.name:<32} {entry.consumers_count:>10}  "
                    f"{color}{entry.validation_status:<12}{RESET}"
                )

    elif getattr(args, "find_reusable_component", None):
        from tools.noctus.dev.find_reusable_component import find_reusable_component as _frc
        filter_statuses = (
            [s.strip() for s in args.filter_status.split(",")]
            if getattr(args, "filter_status", None)
            else None
        )
        top_k = getattr(args, "top_k", 5)
        matches = _frc(args.find_reusable_component, top_k=top_k, filter_status=filter_statuses)
        if args.json:
            print(json.dumps([m.model_dump() for m in matches], indent=2, default=str))
        else:
            print(f"  {BOLD}find_reusable_component:{RESET} {args.find_reusable_component!r}")
            print(f"  {top_k} requested · {len(matches)} returned")
            print("")
            if not matches:
                print(f"  {YELLOW}No matches found.{RESET} Register organs first: --register-all-canonical-organs")
            for m in matches:
                color = GREEN if m.validation_status == "validated" else (
                    YELLOW if m.validation_status == "emerging" else (
                    RED if m.validation_status == "shelfware" else RESET))
                print(f"  {BOLD}{m.name}{RESET} (score={m.score:.3f})")
                print(f"    {color}{m.validation_status}{RESET} · {m.consumers_count} consumers · {m.path or 'path unknown'}")
                print(f"    snippet: {m.snippet[:80].strip()!r}")

    elif getattr(args, "register_organ", None):
        _ensure_llm_configured()
        from tools.noctus.dev.find_reusable_component import register_organ as _ro
        result = _ro(args.register_organ)
        if args.json:
            print(json.dumps(result, indent=2, default=str))
        else:
            status_color = GREEN if result.get("ok") else RED
            print(f"  {BOLD}register_organ:{RESET} {args.register_organ!r}")
            print(f"    {status_color}{result.get('status', 'unknown')}{RESET} · sha={result.get('source_sha', '')[:12]} · rows={result.get('rows_written', 0)}")

    elif getattr(args, "register_all_canonical_organs", False):
        _ensure_llm_configured()
        from tools.noctus.dev.find_reusable_component import register_all_canonical_organs as _raco
        results = _raco()
        if args.json:
            print(json.dumps(results, indent=2, default=str))
        else:
            print(f"  {BOLD}register_all_canonical_organs{RESET}")
            for r in results:
                status_color = GREEN if r.get("ok") else RED
                print(f"    {status_color}{r['name']:<28}{RESET} {r.get('status', 'unknown'):<20} sha={r.get('source_sha', '')[:12]}")

    elif getattr(args, "organ_knowledge_append", None):
        from tools.noctus.dev.organ_knowledge import organ_knowledge_append as _oka
        field = getattr(args, "organ_field", None)
        raw_entry = getattr(args, "organ_entry", None)
        if not field or raw_entry is None:
            print(f"  {RED}--organ-knowledge-append requires --organ-field and --organ-entry.{RESET}")
            return
        entry: object = raw_entry
        if getattr(args, "organ_entry_json", False):
            entry = json.loads(raw_entry)
        # The re-embed leg touches OpenAI; ensure LLM is configured unless batching.
        re_embed = not getattr(args, "no_organ_re_embed", False)
        if re_embed:
            _ensure_llm_configured()
        result = _oka(args.organ_knowledge_append, field, entry, re_embed=re_embed)
        if args.json:
            print(json.dumps(result, indent=2, default=str))
        else:
            status_color = GREEN if result.get("ok") else RED
            print(f"  {BOLD}organ_knowledge_append:{RESET} {args.organ_knowledge_append!r}.{field}")
            print(f"    {status_color}{result.get('status', 'unknown')}{RESET} · action={result.get('action', '-')} · re_embedded={result.get('re_embedded', False)} · sha={result.get('source_sha', '')[:12]}")

    elif getattr(args, "organ_knowledge_query", None):
        from tools.noctus.dev.organ_knowledge import organ_knowledge_query as _okq, LIST_FIELDS, SCALAR_FIELDS, OBJECT_FIELDS
        result = _okq(args.organ_knowledge_query)
        if args.json:
            print(json.dumps(result, indent=2, default=str))
        else:
            if not result.get("ok"):
                print(f"  {RED}organ_knowledge_query: {result.get('status')}{RESET} — {args.organ_knowledge_query!r}")
            else:
                print(f"  {BOLD}{result['name']}{RESET} · {result.get('validation_status', 'unknown')} · {result.get('path', 'path unknown')}")
                for k in sorted(LIST_FIELDS):
                    vals = result.get(k) or []
                    print(f"    {BOLD}{k}{RESET} ({len(vals)})")
                    for v in vals:
                        print(f"      - {str(v)[:100]}")
                for k in sorted(SCALAR_FIELDS):
                    print(f"    {BOLD}{k}{RESET}: {result.get(k)}")
                for k in sorted(OBJECT_FIELDS):
                    print(f"    {BOLD}{k}{RESET}: {result.get(k)}")

    elif args.lgpd_list:
        from tools.noctus.dev.lgpd import list_warnings
        result = list_warnings()
        unresolved = result.get("unresolved_count", 0)
        resolved = result.get("resolved_count", 0)
        color = YELLOW if unresolved else GREEN
        print(f"  {BOLD}LGPD warnings:{RESET} {result['file']}")
        print(f"    {color}{unresolved} unresolved{RESET} · {resolved} resolved")
        for e in result.get("entries", []):
            mark = f"{GREEN}✓{RESET}" if e["resolved"] else f"{YELLOW}◯{RESET}"
            print(f"    {mark} {e['concern']} @ {e['code_path']}")
        if args.json:
            print(json.dumps(result, indent=2, default=str))

    elif args.lgpd_flag:
        from tools.noctus.dev.lgpd import flag
        missing = [n for n, v in [
            ("--lgpd-concern", args.lgpd_concern),
            ("--lgpd-path", args.lgpd_path),
            ("--lgpd-reason", args.lgpd_reason),
        ] if not v]
        if missing:
            print(f"  {RED}Error:{RESET} missing required args: {', '.join(missing)}")
            sys.exit(2)
        result = flag(
            code_path=args.lgpd_path,
            concern=args.lgpd_concern,
            reason=args.lgpd_reason,
            mitigation=args.lgpd_mitigation,
        )
        if result.get("error"):
            print(f"  {RED}Error:{RESET} {result['error']}")
            sys.exit(1)
        # Always print the notification prominently — even in --json mode.
        print(f"\n  {YELLOW}{result['notification']}{RESET}\n")
        if args.json:
            print(json.dumps(result, indent=2, default=str))

    elif args.improvements:
        from tools.noctus.dev.improvements import generate_improvements
        result = generate_improvements(args.improvements, write=True)
        if result.get("error"):
            print(f"  {RED}Error:{RESET} {result['error']}")
            sys.exit(1)
        done = sum(1 for p in result["phases"] if p["done"])
        total = len(result["phases"])
        with_imp = len(result["phases_with_improvements"])
        missing = len(result["completed_without_improvements"])
        done_color = GREEN if result["all_done"] else YELLOW
        miss_color = YELLOW if missing else GREEN
        print(f"  {BOLD}Improvements written:{RESET} {result['output_path']}")
        print(f"    {done_color}{done}/{total} phases complete{RESET} · "
              f"{with_imp} with recorded improvements · "
              f"{miss_color}{missing} completed without a block{RESET}")
        if args.json:
            print(json.dumps(result, indent=2, default=str))

    elif args.outline_python or args.outline_typescript:
        if args.outline_python:
            from tools.noctus.dev.outline_python import outline_python
            result = outline_python(args.outline_python)
        else:
            from tools.noctus.dev.outline_typescript import outline_typescript
            result = outline_typescript(args.outline_typescript)
        if args.json:
            print(json.dumps(result.to_dict(), indent=2))
        elif result.parse_error:
            print(f"  {RED}Parse error:{RESET} {result.parse_error}")
            sys.exit(1)
        else:
            print(f"  {BOLD}File:{RESET} {result.path}  ({result.total_lines} lines, {result.symbol_count} symbols)")
            if result.imports:
                print(f"\n  {BOLD}Imports:{RESET}")
                for s in result.imports:
                    print(f"    L{s.line:>4}  {s.name[:80]}")
            if result.constants:
                print(f"\n  {BOLD}Constants:{RESET}")
                for s in result.constants:
                    print(f"    L{s.line:>4}  {s.name}")
            if result.classes:
                print(f"\n  {BOLD}Classes / interfaces / types:{RESET}")
                for s in result.classes:
                    deco = (" @" + " @".join(s.decorators)) if s.decorators else ""
                    doc = f"  — {s.docstring_first_line[:60]}" if s.docstring_first_line else ""
                    # Use the actual kind as the keyword prefix (class / interface / type)
                    prefix = s.kind if s.kind in {"class", "interface", "type"} else "class"
                    print(f"    L{s.line:>4}-{s.end_line:<4}  {prefix} {s.name}{deco}{doc}")
                    cls_methods = [m for m in result.methods if m.parent == s.name]
                    for m in cls_methods:
                        async_marker = " (async)" if m.kind.startswith("async") else ""
                        m_doc = f"  — {m.docstring_first_line[:60]}" if m.docstring_first_line else ""
                        print(f"      L{m.line:>4}-{m.end_line:<4}  {m.name}{async_marker}{m_doc}")
            if result.functions:
                print(f"\n  {BOLD}Functions:{RESET}")
                for s in result.functions:
                    async_marker = " (async)" if s.kind.startswith("async") else ""
                    deco = (" @" + " @".join(s.decorators)) if s.decorators else ""
                    doc = f"  — {s.docstring_first_line[:60]}" if s.docstring_first_line else ""
                    print(f"    L{s.line:>4}-{s.end_line:<4}  {s.name}{async_marker}{deco}{doc}")

    elif args.count_tokens or args.count_tokens_text:
        from tools.noctus.dev.cost_evaluation import count_tokens
        exts = DEFAULT_EXTENSIONS = (".md",)
        if args.count_tokens_ext:
            raw = [e.strip() for e in args.count_tokens_ext.split(",") if e.strip()]
            exts = tuple("*" if e == "*" else (e if e.startswith(".") else f".{e}") for e in raw)
        result = count_tokens(
            path=args.count_tokens,
            text=args.count_tokens_text,
            extensions=exts,
        )
        if args.json:
            print(json.dumps(result.to_dict(), indent=2))
        else:
            tok_label = result.tokenizer_used
            tok_color = GREEN if tok_label.startswith("tiktoken") else YELLOW
            print(f"  {BOLD}Tokenizer:{RESET} {tok_color}{tok_label}{RESET}")
            if tok_label.startswith("approximate"):
                print(f"  {YELLOW}(install `tiktoken` in the venv for ~5-10% precision vs ~25% on the approximation){RESET}")
            print(f"  {BOLD}Total tokens:{RESET} {result.total_tokens:,}")
            print(f"  {BOLD}Total chars:{RESET}  {result.total_chars:,}")
            print(f"  {BOLD}Total words:{RESET}  {result.total_words:,}")
            print(f"  {BOLD}Total lines:{RESET}  {result.total_lines:,}")
            print(f"  {BOLD}Files:{RESET}        {result.file_count}")
            if result.inline_text_tokens:
                print(f"  {BOLD}Inline text tokens:{RESET} {result.inline_text_tokens:,}")
            if result.per_file and len(result.per_file) <= 30:
                print()
                for fc in result.per_file:
                    print(f"    {fc.tokens:>8,} tok  {fc.lines:>6,} lines  {fc.path}")
            elif result.per_file:
                print(f"\n  ({len(result.per_file)} files — pass --json for full breakdown)")

    elif args.mole:
        from tools.noctus.dev.mole import run_mole
        r = run_mole(mode=args.mole, force=args.force)
        print(json.dumps(r, indent=2, default=str))
        sys.exit(int(r.get("exit_code", 0)))

    elif args.render_kb_counts:
        # Pure with respect to the REPO: the only thing written is --out, which
        # the caller owns (the merge driver hands us its own temp file).
        # Diagnostics go to stderr and the exit code is non-zero on failure, so
        # the driver can fall back to surfacing the conflict rather than acting
        # on a half-rendered file.
        # Imported HERE, not at module top: --worktree-path rebinds
        # settings.REPO_ROOT above, and only a lazy import sees the override.
        from settings import REPO_ROOT as _REPO_ROOT
        from tools.kb_sync import render_kb_counts
        if not args.out:
            print("--render-kb-counts requires --out FILE", file=sys.stderr)
            sys.exit(2)
        target = Path(_REPO_ROOT) / args.render_kb_counts
        source = Path(args.source).expanduser() if args.source else target
        if not source.is_file():
            print(f"--render-kb-counts: no such source file: {source}", file=sys.stderr)
            sys.exit(2)
        Path(args.out).expanduser().write_text(
            render_kb_counts(target, source.read_text(encoding="utf-8")),
            encoding="utf-8",
        )
        sys.exit(0)

    elif args.update_kb_counts:
        # Explicit repo_root, not the settings.REPO_ROOT rebind + lazy-import
        # ordering trick --render-kb-counts (above) relies on: that trick
        # only works because THIS is a fresh subprocess where kb_sync has
        # never been imported before this line. update_kb_counts() now takes
        # the override directly, so this call is correct independent of
        # import order or process lifetime (see its own docstring).
        from tools.kb_sync import update_kb_counts
        repo_root = (
            Path(args.worktree_path).expanduser().resolve() if args.worktree_path else None
        )
        r = update_kb_counts(check=args.check, repo_root=repo_root)
        print(r.get("message", json.dumps(r, default=str)))
        sys.exit(int(r.get("exit_code", 1 if r.get("drift") else 0)))

    elif args.check_seed_template_sync:
        from tools.noctus.dev.sync_seed_template import check_seed_template_sync
        issues = check_seed_template_sync()
        if not issues:
            print(f"  {GREEN}\u2713 seed-template-sync: clean (template == rendered seed + declared divergences).{RESET}")
            sys.exit(0)
        print(f"  {RED}\u2717 {len(issues)} seed\u2194template drift(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i.get('file','?')} \u2014 {i['issue']}")
        sys.exit(1)

    elif args.sync_seed_template:
        from tools.noctus.dev.sync_seed_template import sync_seed_template
        r = sync_seed_template(dry=args.dry)
        print(r.get("message", json.dumps(r, default=str)))
        sys.exit(0 if r.get("ok", False) else 1)

    elif args.stamp_seed_version:
        from tools.noctus.dev.stamp_seed_version import stamp_seed_version
        r = stamp_seed_version()
        print(r.get("message", json.dumps(r, default=str)))
        sys.exit(0 if r.get("ok", False) else 1)

    elif args.check_version_bump:
        from tools.noctus.dev.version_guard import check_version_bump
        from settings import REPO_ROOT
        r = check_version_bump(repo_root=REPO_ROOT)
        print(r.get("message", json.dumps(r, default=str)))
        sys.exit(0 if r.get("ok", False) else 1)

    elif args.render_project_history:
        from tools.noctus.dev.history import render_project_history
        # The caller's tree, not the primary's: LEDGER_ROOT is the history.py default for the MCP
        # server (it has no caller cwd), but a CLI run inside a worktree must render THAT tree's
        # files (invoking_tree = --worktree-path, else settings.REPO_ROOT when it is not the primary).
        from tools.noctus.dev.auto_improvement import invoking_tree
        r = render_project_history(check=args.check, worktree_path=invoking_tree(args.worktree_path))
        print(json.dumps(r, default=str))
        sys.exit(1 if (args.check and r.get("drift")) else 0)

    elif args.check_project_history_staged:
        from tools.noctus.dev.history import check_project_history_staged
        r = check_project_history_staged(repo_root=REPO_ROOT)
        print(json.dumps(r, default=str))
        if r["drift"]:
            print(f"[noc-guard:project-history-staged] ledger.ndjson is staged without the matching PROJECT-HISTORY.md. Fix: {r['fix']}", file=sys.stderr)
        sys.exit(1 if r["drift"] else 0)

    elif args.backfill_project_history:
        from tools.noctus.dev.history import backfill_project_history
        r = backfill_project_history(dry_run=args.dry)
        print(json.dumps(r, default=str))
        sys.exit(0)

    elif args.gen_promotions_index:
        from tools.noctus.dev.promotion import gen_promotions_index
        r = gen_promotions_index(check=args.check)
        print(json.dumps(r, default=str))
        sys.exit(1 if (args.check and r.get("drift")) else 0)

    elif args.archive_clean:
        from tools.noctus.dev.archive import archive_clean
        r = archive_clean(force=args.force)
        print(json.dumps(r, indent=2, default=str))
        sys.exit(0)

    elif args.check_disk_usage:
        from tools.noctus.dev.disk_usage import check_disk_usage
        r = check_disk_usage()
        print(json.dumps(r, indent=2, default=str))
        sys.exit(int(r.get("exit_code", 0)))

    elif args.check_framework_deps:
        # drift-fix-on-contact (2026-09-23): the KB doc advertised `--fix`
        # for this flag, but it was never wired through — `args.fix` exists
        # only for `--predeploy-check`. Wiring it here makes the doc true.
        from tools.noctus.dev.check_framework_deps import check_framework_deps
        r = check_framework_deps(fix=args.fix)
        print(json.dumps(r, indent=2, default=str))
        sys.exit(int(r.get("exit_code", 1 if r.get("drift") else 0)))

    elif args.scrub_worktree_dotenvs:
        from tools.noctus.dev.task_branch import scrub_worktree_dotenvs
        from settings import REPO_ROOT as _ROOT
        r = scrub_worktree_dotenvs(str(_ROOT))
        print(json.dumps(r, indent=2, default=str))
        sys.exit(1 if r["failed"] else 0)

    elif args.cleanup_stale_worktrees:
        from tools.noctus.dev.cleanup_worktrees import cleanup_stale_worktrees
        r = cleanup_stale_worktrees(force=args.force, respect_min_age=bool(getattr(args, 'cleanup_respect_min_age', False)))
        print(json.dumps(r, indent=2, default=str))
        sys.exit(0)

    elif args.tmp_cleanup:
        from tools.noctus.dev.tmp_cleanup import tmp_cleanup
        r = tmp_cleanup(dry_run=not args.force, max_age_days=args.tmp_cleanup_max_age_days)
        print(json.dumps(r, indent=2, default=str))
        sys.exit(0 if r.get("ok") else 1)

    elif args.cache_pull:
        from tools.noctus.dev.cache_deploy_mirror import pull_all
        only = [s.strip() for s in args.cache_pull_only.split(",")] if args.cache_pull_only else None
        r = pull_all(only=only)
        print(json.dumps(r, indent=2, default=str))
        sys.exit(0 if r.get("ok") else 1)

    elif args.check_merge_loss:
        from tools.noctus.dev.merge_loss import merge_loss_check
        r = merge_loss_check(merge_sha=args.merge_sha, worktree_path=args.worktree_path, log=not args.no_log)
        print(json.dumps(r, indent=2, default=str))
        if r["verdict"] == "dropped":
            print(f"[merge-loss] SHADOW: {r['dropped_count']} added line(s) missing from the merge result "
                  f"(not blocking) — see KB § PATTERNS/common/auto-generated-merge-drivers.md", file=sys.stderr)
        elif r["verdict"] == "unmeasurable":
            print(f"[merge-loss] UNMEASURABLE (not a pass): {r.get('error')}", file=sys.stderr)
        sys.exit(0)  # shadow: promotion to blocking is gated on measured false-alarm data

    elif args.check_merge_debt:
        from tools.noctus.dev.merge_debt import check_merge_debt
        r = check_merge_debt()
        print(json.dumps(r, indent=2, default=str))
        sys.exit(int(r.get("exit_code", 0)))

    elif args.propagate:
        from tools.noctus.dev.propagate import propagate_composes, propagate_dockerfiles
        codes = []
        if args.propagate in ("composes", "both"):
            rc = propagate_composes(dry=args.dry, check=args.check)
            print(json.dumps(rc, default=str)); codes.append(int(rc.get("exit_code", 0)))
        if args.propagate in ("dockerfiles", "both"):
            rd = propagate_dockerfiles(dry=args.dry, check=args.check)
            print(json.dumps(rd, default=str)); codes.append(int(rd.get("exit_code", 0)))
        sys.exit(max(codes) if codes else 0)

    elif args.render_organ_consumers:
        from tools.noctus.dev.render_organ_migration import render_all_consumers
        r = render_all_consumers(write=args.write, worktree_path=args.worktree_path)
        print(json.dumps(r, indent=2, default=str))
        sys.exit(0 if r["ok"] else 1)

    elif args.smoke_fleet:
        from tools.noctus.dev.smoke_fleet import smoke_fleet
        r = smoke_fleet()
        print(json.dumps(r, indent=2, default=str))
        sys.exit(int(r.get("exit_code", 0)))

    elif args.predeploy_check:
        from tools.noctus.dev.predeploy_check import predeploy_check
        # worktree_path was silently dropped here until 2026-11-04 — a "pinned"
        # run measured the CLI's own tree instead of the one named.
        r = predeploy_check(args.predeploy_check, auto_fix=bool(getattr(args, "fix", False)),
                            worktree_path=getattr(args, "worktree_path", None))
        print(json.dumps(r, indent=2, default=str))
        sys.exit(int(r.get("exit_code", 0)))

    elif args.deploy_pull:
        from tools.noctus.dev.deploy_pull import deploy_pull
        r = deploy_pull(
            target=args.deploy_target,
            ssh_host=args.deploy_host,
            confirm=bool(getattr(args, "deploy_confirm", False)),
        )
        print(json.dumps(r, indent=2, default=str))
        sys.exit(int(r.get("exit_code", 0)))

    elif args.deploy_image:
        from tools.noctus.dev.deploy_image import deploy_image
        r = deploy_image(
            args.deploy_image,
            ssh_host=args.deploy_host,
            tag=getattr(args, "deploy_image_tag", "latest"),
            source=getattr(args, "deploy_image_source", "pull"),
            confirm=bool(getattr(args, "deploy_image_confirm", False)),
            skip_ancestry_check=bool(getattr(args, "deploy_image_skip_ancestry_check", False)),
            skip_compose_drift_check=bool(getattr(args, "deploy_image_skip_compose_drift_check", False)),
            skip_boot_smoke=bool(getattr(args, "deploy_image_skip_boot_smoke", False)),
            allow_inactive=bool(getattr(args, "deploy_image_allow_inactive", False)),
            redis_auth=getattr(args, "deploy_image_redis_auth", "auto"),
            allow_stale_toolkit=bool(getattr(args, "deploy_image_allow_stale_toolkit", False)),
        )
        print(json.dumps(r, indent=2, default=str))
        sys.exit(int(r.get("exit_code", 0)))

    elif args.projection_reconcile:
        from tools.noctus.dev.projection_reconcile import projection_reconcile
        raw = getattr(args, "projection_reconcile_pairs", None)
        r = projection_reconcile(
            pairs=[p.strip() for p in raw.split(",") if p.strip()] if raw else None,
            product=args.projection_reconcile_product,
            sample=args.projection_reconcile_sample,
        )
        print(json.dumps(r, indent=2, default=str))
        sys.exit(int(r.get("exit_code", 1)))

    elif args.verify_db_guards:
        from tools.noctus.dev.verify_db_guards import verify_db_guards
        raw = getattr(args, "verify_db_guards_probe_ids", None)
        kw = {"probe_ids": [p.strip() for p in raw.split(",") if p.strip()]} if raw else {}
        if getattr(args, "verify_db_guards_project_ref", None):
            kw["project_ref"] = args.verify_db_guards_project_ref
        r = verify_db_guards(**kw)
        print(json.dumps(r, indent=2, default=str))
        if r.get("status") == "unverified_transient":  # an outage, not a refusal: still exit 1, logged as warn
            from tools.noctus.dev.gate_alignment import mark_environment_failure
            mark_environment_failure("unverified_transient")
        sys.exit(0 if r.get("ok") else 1)

    elif args.finance_params_staleness:
        from tools.noctus.dev.finance_params_staleness import finance_params_staleness
        r = finance_params_staleness(log=bool(args.finance_params_log), today=args.finance_params_today)
        print(json.dumps(r, indent=2, default=str))
        sys.exit(0 if r.get("ok") else 1)

    elif args.check_finance_params_schema:
        from tools.noctus.dev.compliance import check_finance_params_schema
        issues = check_finance_params_schema()
        if not issues:
            print(f"  {GREEN}\u2713 finance-params-schema: clean.{RESET}"); sys.exit(0)
        print(f"  {RED}\u2717 {len(issues)} finance-params-schema issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} \u2014 {i['issue']}")
        sys.exit(1)

    elif args.check_tax_canon_no_inline_params:
        from tools.noctus.dev.compliance import check_tax_canon_no_inline_params, write_tax_canon_baseline
        if args.tax_canon_baseline:
            _r = write_tax_canon_baseline(args.tax_canon_baseline)
            print(f"  tax-canon baseline {args.tax_canon_baseline}: {_r}"); sys.exit(0 if _r.get("ok") else 1)
        issues = check_tax_canon_no_inline_params()
        if not issues:
            print(f"  {GREEN}\u2713 tax-canon-no-inline-params: clean.{RESET}"); sys.exit(0)
        print(f"  {RED}\u2717 {len(issues)} tax-canon-no-inline-params issue(s):{RESET}")
        for i in issues:
            print(f"    {RED}[{i['severity']}]{RESET} {i['file']} \u2014 {i['issue']}")
        sys.exit(1)

    elif args.deploy_verify:
        from tools.noctus.dev.deploy_verify import deploy_verify
        raw = getattr(args, "deploy_verify_products", None)
        products = [p.strip() for p in raw.split(",") if p.strip()] if raw else None
        r = deploy_verify(products=products, ssh_host=args.deploy_host)
        print(json.dumps(r, indent=2, default=str))
        sys.exit(int(r.get("exit_code", 0)))

    elif args.cloudflare_dns is not None:
        from tools.noctus.dev.cloudflare_dns import cloudflare_dns
        raw = getattr(args, "cloudflare_dns_hosts", None)
        r = cloudflare_dns(
            action=args.cloudflare_dns or "check",
            hosts=[h.strip() for h in raw.split(",") if h.strip()] if raw else None,
            all_missing=bool(args.cloudflare_dns_all_missing),
            confirm=bool(args.cloudflare_dns_confirm),
            ssh_host=args.deploy_host,
        )
        print(json.dumps(r, indent=2, default=str))
        sys.exit(0 if r.get("ok") else 1)

    # R4 (release-no-freeze, 2026-09-24): the fresh-subprocess re-exec target
    # for a stale primary MCP server's confirm=True gated write — see
    # `tools.noctus.dev.toolkit_freshness.refuse_gate`'s subprocess fallback.
    # Each of these three flags is ALSO a real, documented standalone CLI
    # entry point (the pattern every other flag in this file already follows)
    # — the fresh-subprocess mechanism just happens to be their newest caller.
    elif args.release:
        from tools.noctus.dev.release import release
        r = release(
            stage=args.release,
            confirm=bool(getattr(args, "release_confirm", False)),
            sha=getattr(args, "release_sha", None),
            mode=getattr(args, "release_mode", "ff") or "ff",
            release_branch=getattr(args, "release_branch", None),
            allow_stale_toolkit=bool(getattr(args, "release_allow_stale_toolkit", False)),
        )
        print(json.dumps(r, indent=2, default=str))
        sys.exit(int(r.get("exit_code", 0)))

    elif args.migration_replay is not None:
        from tools.noctus.dev.migration_replay import changed_migration_paths, format_report, migration_replay
        from tools.noctus.dev.product_scope import read_active_scope
        from settings import REPO_ROOT as _MR_ROOT
        paths = list(args.migration_replay)
        if args.migration_replay_base:
            paths += changed_migration_paths(Path(_MR_ROOT), args.migration_replay_base)
        slugs = [s for s in (args.migration_replay_products or "").split(",") if s] or None
        if slugs is None and not paths and not args.migration_replay_base:
            slugs = read_active_scope(Path(_MR_ROOT))
        r = migration_replay(slugs, paths, source=args.migration_replay_source)
        print(format_report(r))
        # the verdict again as the LAST line: gate runners summarise by last line
        print(f"migration_replay: {r['status'].upper()} ({len(r['products'])} product chain(s))")
        sys.exit({"green": 0, "red": 1}.get(r["status"], 2))

    elif args.migrate_product:
        from tools.noctus.dev.migrate_product import migrate_product
        r = migrate_product(
            args.migrate_product,
            confirm=bool(getattr(args, "migrate_product_confirm", False)),
            target=getattr(args, "migrate_product_target", None),
            upto=getattr(args, "migrate_product_upto", None),
            allow_out_of_order=getattr(args, "migrate_product_allow_out_of_order", False),
            sha=getattr(args, "migrate_product_sha", None),
            project_ref=getattr(args, "migrate_product_project_ref", "nyplttplcoyiiqjrvtiw"),
            schema=getattr(args, "migrate_product_schema", None),
            worktree_path=getattr(args, "migrate_product_worktree_path", None),
            allow_stale_tree=bool(getattr(args, "migrate_product_allow_stale_tree", False)),
            allow_inactive=bool(getattr(args, "migrate_product_allow_inactive", False)),
            allow_stale_toolkit=bool(getattr(args, "migrate_product_allow_stale_toolkit", False)),
        )
        print(json.dumps(r, indent=2, default=str))
        sys.exit(int(r.get("exit_code", 0)))

    elif getattr(args, "redis_acl", None):
        from tools.noctus.dev.redis_acl import redis_acl as _redis_acl
        r = _redis_acl(args.redis_acl, write=bool(args.redis_acl_write), services=args.redis_acl_services,
                       worktree_path=args.worktree_path)
        print(json.dumps(r, indent=2, default=str))
        sys.exit(0 if r.get("ok") else 1)

    elif getattr(args, "ghcr_access", None):
        from tools.noctus.dev.ghcr_access import ghcr_access as _ghcr_access
        _tok = (sys.stdin.readline().strip() or None) if args.ghcr_access_token_stdin else None
        r = _ghcr_access(args.ghcr_access, confirm=bool(args.ghcr_access_confirm), worktree_path=args.worktree_path, token=_tok)
        print(json.dumps(r, indent=2, default=str))
        sys.exit(0 if r.get("ok") else 1)

    elif getattr(args, "image_pin", None):
        from tools.noctus.dev.image_pin import image_pin as _image_pin
        r = _image_pin(args.image_pin, write=bool(args.image_pin_write), image=args.image_pin_image,
                       tag=args.image_pin_tag, worktree_path=args.worktree_path)
        print(json.dumps(r, indent=2, default=str))
        sys.exit(0 if r.get("ok") else 1)

    elif getattr(args, "tunnel_config", None):
        from tools.noctus.dev.tunnel_config import tunnel_config as _tunnel_config
        r = _tunnel_config(action=args.tunnel_config, worktree_path=args.worktree_path,
                           confirm=bool(args.tunnel_config_confirm))
        print(json.dumps(r, indent=2, default=str))
        sys.exit(0 if r.get("ok", r.get("status") != "error") else 1)

    elif getattr(args, "steward_feed", None):
        from tools.noctus.dev import steward_feed as _sf
        _reg = _sf.HandedRuns(_sf.default_registry())
        if args.steward_feed == "register":
            if not (args.feed_slug and args.feed_run and args.feed_sha):
                print(json.dumps({"status": "error", "error": "register needs --feed-slug --feed-run --feed-sha"}))
                sys.exit(1)
            _r = _reg.register(args.feed_slug, args.feed_run, args.feed_sha, args.feed_after)
            print(f"REGISTERED {_r['slug']} run={_r['run']} sha={_r['sha'][:9]}" + (f" after={_r['after']}" if _r.get("after") else ""))
        elif args.steward_feed == "autodrain":
            from tools.noctus.dev import steward_autodrain as _sad
            _ad = _sad.real_autodrain(str(Path.cwd()))
            _r = _ad() if args.feed_confirm else _ad.plan()
            print(json.dumps(_r, indent=2, default=str))
            sys.exit(0 if _r.get("ok") else 1)
        else:
            for _p in _reg.pending():
                print(f"PENDING {_p['slug']} run={_p['run']} sha={_p['sha'][:9]}" + (f" after={_p['after']}" if _p.get("after") else ""))
        sys.exit(0)

    elif getattr(args, "merge_queue", None):
        from tools.noctus.dev import merge_queue as _mq
        if args.merge_queue == "watch":
            try:
                _mq.watch_live(args.merge_queue_interval, idle_exit=args.merge_queue_idle_exit)
            except KeyboardInterrupt:
                sys.exit(0)
            sys.exit(0)
        try:
            if args.merge_queue == "status":
                r = _mq.read_status(_mq._repo_from_remote(_mq._default_run, str(Path.cwd())), args.merge_queue_sha or "")
            else:
                r = _mq.queue_report()
        except Exception as _exc:  # noqa: BLE001 - never a bare traceback: always a JSON object
            r = _mq.error_report(_exc)
        print(json.dumps(r, indent=2, default=str))
        sys.exit(1 if r.get("status") == "error" else 0)

    elif args.release_steward:
        import os
        from tools.noctus.dev import release_steward as _rs
        _sid = args.steward_session_id or os.environ.get(_rs.SESSION_ENV)
        _pid = os.environ.get("CLAUDE_PID")
        r = _rs.run_action(
            args.release_steward, _sid, claude_pid=int(_pid) if _pid and _pid.isdigit() else None,
            child_session=os.environ.get("CLAUDE_CODE_CHILD_SESSION") == "1",
            name=args.steward_name, reason=args.steward_reason, ttl_s=args.steward_ttl_s,
            to_session_id=args.steward_to_session_id, to_name=args.steward_to_name, slug=args.steward_slug,
            branch=args.steward_branch, head_sha=args.steward_head_sha,
            products=[x.strip() for x in (args.steward_products or "").split(",") if x.strip()] or None,
            migrations=args.steward_migrations, notes=args.steward_notes, outcome=args.steward_outcome,
            dev_sha=args.steward_dev_sha, prod_sha=args.steward_prod_sha, include_done=args.steward_include_done,
            inline_reason=args.steward_inline_reason, inline_note=args.steward_inline_note,
            branches=[x.strip() for x in (args.steward_branches or "").split(",") if x.strip()] or None,
            role=args.steward_role, op=args.steward_role_op, confirm=args.steward_confirm,
            question=args.steward_question, addressed_to=args.steward_addressed_to,
            deadline_min=args.steward_deadline_min, ref=args.steward_ref,
            verdict_ref=args.steward_verdict_ref, run_scoped=args.steward_run_scoped, since=args.steward_since,
            score=_task_branch_score_arg(getattr(args, "steward_score", None), "--steward-score"),
            supersedes=args.steward_supersedes)
        print(json.dumps(r, indent=2, default=str))
        sys.exit(_rs.cli_exit_code(r))

    elif args.slice_score_auto:
        from tools.noctus.dev.slice_score_gate import score_unscored
        res = score_unscored(branch=args.slice_score_auto_branch, transcript=args.slice_score_auto_transcript,
                             agent=args.slice_score_auto_agent, source=args.slice_score_auto_source,
                             confirm=args.slice_score_auto_confirm)
        print(json.dumps(res, indent=2, default=str))
        sys.exit(0 if res.get("ok") or res.get("status") == "no_branch" else 1)

    elif args.task_branch_post_integrate:
        from tools.noctus.dev.task_branch import run_post_integrate
        res = run_post_integrate(dev_branch=args.task_branch_post_dev_branch,
                                 remote=args.task_branch_post_remote)
        print(json.dumps(res, indent=2, default=str))
        sys.exit(0)

    elif args.task_branch:
        from tools.noctus.dev.task_branch import task_branch
        raw_paths = getattr(args, "task_branch_paths", None)
        paths = [p.strip() for p in raw_paths.split(",") if p.strip()] if raw_paths else None
        raw_wp = getattr(args, "task_branch_wire_products", None)
        wire_products = [p.strip() for p in raw_wp.split(",") if p.strip()] if raw_wp is not None else None
        raw_au = getattr(args, "task_branch_accept_unmeasured", None)
        accept_unmeasured = [g.strip() for g in raw_au.split(",") if g.strip()] if raw_au else None
        r = task_branch(
            action=args.task_branch,
            accept_unmeasured=accept_unmeasured,
            accept_unmeasured_reason=getattr(args, "task_branch_accept_unmeasured_reason", None),
            accept_unscored=getattr(args, "task_branch_accept_unscored", None),
            score=_task_branch_score_arg(getattr(args, "task_branch_score", None)),
            slug=getattr(args, "task_branch_slug", None),
            branch=getattr(args, "task_branch_branch", None),
            verdict_ref=getattr(args, "task_branch_verdict_ref", None),
            slugs=([x.strip() for x in args.task_branch_slugs.split(",") if x.strip()]
                   if getattr(args, "task_branch_slugs", None) else None),
            order=getattr(args, "task_branch_train_order", "given"),
            confirm=bool(getattr(args, "task_branch_confirm", False)),
            wire_env=not bool(getattr(args, "task_branch_no_wire_env", False)),
            keep_worktree=bool(getattr(args, "task_branch_keep_worktree", False)),
            verbose=bool(getattr(args, "task_branch_verbose", False)),
            allow_stale_toolkit=bool(getattr(args, "task_branch_allow_stale_toolkit", False)),
            project=getattr(args, "task_branch_project", None),
            brief=getattr(args, "task_branch_brief", None),
            paths=paths,
            wire_products=wire_products,
            agent=getattr(args, "task_branch_agent", None),
            role=getattr(args, "task_branch_role", None),
            parent=getattr(args, "task_branch_parent", None),
            spike_exit=getattr(args, "task_branch_spike_exit", None),
            spike_record=_task_branch_score_arg(getattr(args, "task_branch_spike_record", None), "--task-branch-spike-record"),
        )
        print(json.dumps(r, indent=2, default=str))
        sys.exit(int(r.get("exit_code", 0)))

    elif getattr(args, "compose_brief", False):
        if not getattr(args, "files", None) or not getattr(args, "description", None):
            print(f"  {RED}Error:{RESET} --compose-brief requires both --files and --description.")
            sys.exit(2)
        from tools.noctus.dev.engineer_brief_compose import compose_brief
        target_files = [f.strip() for f in args.files.split(",") if f.strip()]
        result = compose_brief(
            target_files=target_files,
            description=args.description,
            agent=getattr(args, "agent", None),
        )
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print(f"  {BOLD}Suggested agent:{RESET} {result['suggested_agent']}")
            print(f"  {BOLD}KB references:{RESET} {len(result['kb_references'])}")
            print(f"  {BOLD}Auto-improvement context:{RESET} {len(result['auto_improvement_context'])} entry(ies)\n")
            print(result["brief"])
        sys.exit(0)
    elif args.mq_watchdog:
        from tools.noctus.dev.mq_watchdog import main as _mq_watchdog_main
        _mqw_argv = []
        if args.watchdog_state:
            _mqw_argv += ["--state", args.watchdog_state]
        if args.send:
            _mqw_argv.append("--send")
        sys.exit(_mq_watchdog_main(_mqw_argv))
    elif args.prod_watchdog:
        from tools.noctus.dev.prod_watchdog import main as _prod_watchdog_main
        _pw_argv = []
        if args.watchdog_state:
            _pw_argv += ["--state", args.watchdog_state]
        if args.send:
            _pw_argv.append("--send")
        if args.watchdog_test_alert:
            _pw_argv.append("--test-alert")
        if args.json:
            _pw_argv.append("--json")
        sys.exit(_prod_watchdog_main(_pw_argv))

    elif args.perf_probe:
        from tools.noctus.dev.perf_probe import perf_probe as _pp
        result = _pp(args.perf_probe, scope=args.pp_scope, label=args.pp_label, capture=args.pp_capture,
                     before=args.pp_before, after=args.pp_after, store=args.pp_store, overwrite=args.pp_overwrite,
                     pages=args.pp_pages, endpoints=args.pp_endpoints, kind=args.pp_kind or "append",
                     offset=args.pp_offset, size=args.pp_size)
        if args.perf_probe == "snippet" and result.get("ok") and not args.json:
            print(result["js"])
            sys.exit(0)
        print(json.dumps(result, indent=1))
        sys.exit(result.get("exit_code", 0))

    elif args.latency_report:
        from tools.noctus.dev.latency_report import latency_report as _lat
        result = _lat(args.latency_report)
        if result.get("status") == "error" or result.get("error"):
            print(f"  {RED}\u2717 latency-report: {result.get('error')}{RESET}")
            sys.exit(1)
        for r in result.get("routes", []):
            flag = f"{RED}OVER{RESET}" if r.get("over_budget") else ("thin" if r.get("thin") else f"{GREEN}ok{RESET}")
            print(f"  {flag:<6} {r['method']:<6} {r['route']:<48} n={r['count']:<4} p50={r['p50_ms']:<7} p95={r['p95_ms']:<7} budget={r['budget_p95_ms']}")
        print(f"  verdict: {result['status']} ({result.get('samples', 0)} samples)")
        if result.get("hint"):
            print(f"  {result['hint']}")
        sys.exit(result.get("exit_code", 1))

    elif args.spa_smoke:
        from tools.noctus.dev.spa_smoke import spa_smoke as _spa
        result = _spa()
        if not result.get("ok") and result.get("status") == "error":
            print(f"  {RED}\u2717 spa-smoke: {result.get('error')}{RESET}")
            sys.exit(1)
        for r in result.get("results", []):
            mark = f"{GREEN}\u2713{RESET}" if r["ok"] else f"{RED}\u2717{RESET}"
            print(f"  {mark} {r['slug']:<18} {r['url']}")
            for f in r.get("failures", []):
                print(f"      {RED}{f}{RESET}")
        print(f"  {result.get('summary','')}")
        sys.exit(0 if result.get("ok") else 1)

    elif args.product_scope_report:
        from tools.noctus.dev.product_scope import product_scope_report as _psr
        slug = None if args.product_scope_report == "__all__" else args.product_scope_report
        rep = _psr(slug=slug)
        if rep.get("catalog_error"):
            print(f"  {RED}✗ live catalog unreadable — STALE check skipped: {rep['catalog_error']}{RESET}")
        for s_, r in rep["products"].items():
            colour = GREEN if r["verdict"] in ("awake", "asleep") else RED
            cat = "" if "catalog_ativo" not in r else f" catalog_ativo={r['catalog_ativo']}"
            print(f"  {colour}{r['verdict']:<7}{RESET} {s_:<24} in_active_scope={r['in_active_scope']}{cat}")
            for surf, v in r["surfaces"].items():
                print(f"             {surf:<38} {v}")
        if rep["github_error"]:
            print(f"  {RED}✗ GitHub unreadable, real jobs NOT checked: {rep['github_error']}{RESET}")
        elif rep["github_asleep_jobs"]:
            print(f"  {RED}✗ the last dev run started jobs for asleep products: {', '.join(rep['github_asleep_jobs'])}{RESET}")
        else:
            print(f"  {GREEN}✓ the last dev run started no job for an asleep product{RESET}")
        print("  always global (by design): " + "; ".join(rep["always_global"]))
        sys.exit(0 if rep["ok"] else 1)

    elif args.refresh_build_scope:
        from tools.noctus.dev.scope_settle import settle_scope_artifacts as _settle
        res = _settle()
        if not res.get("ok"):
            print(f"  {RED}✗ scope settle FAILED at {res.get('failed')}: {res.get('error')}{RESET}")
            sys.exit(1)
        bs, act = res["steps"]["build_scope"], res["steps"]["active_scope"]
        print(f"  {GREEN}✓ build-scope {bs['status']}: {' '.join(bs['slugs'])}{RESET}")
        print(f"    excluded (inactive): {', '.join(bs.get('excluded', [])) or 'none'}")
        print(f"  {GREEN}✓ active-scope {act['status']}: {' '.join(act['slugs'])}{RESET}")
        print(f"    asleep (skipped by every gate): {', '.join(act['dormant']) or 'none'}")
        for name in ("dependabot", "ci_matrix", "composes", "dockerfiles"):
            print(f"  {GREEN}✓ derived {name}: {res['steps'][name].get('status')}{RESET}")
        sys.exit(0)

    elif args.refresh_dependabot_coverage:
        from tools.noctus.dev.dependabot_sync import sync_dependabot_coverage as _rdc
        result = _rdc(write=not args.dry)
        if not result.get("ok"):
            print(f"  {RED}✗ dependabot-coverage refresh FAILED: {result.get('error')}{RESET}")
            sys.exit(1)
        status = result["status"]
        added = result.get("added", [])
        guard_fixed = result.get("guard_fixed", {})
        stale = result.get("stale", [])
        if status == "in-sync":
            print(f"  {GREEN}✓ dependabot coverage already in-sync.{RESET}")
        elif status == "would-write":
            print(f"  {YELLOW}would add {len(added)} product block(s), fix {len(guard_fixed)} guard(s) — dry-run, nothing written.{RESET}")
        else:
            print(f"  {GREEN}✓ dependabot.yml repaired — added {len(added)} block(s), fixed {len(guard_fixed)} guard(s).{RESET}")
        if added:
            print(f"    added: {', '.join(added)}")
        if guard_fixed:
            for directory, gap in guard_fixed.items():
                print(f"    guard fixed: {directory} — added {', '.join(gap)}")
        if stale:
            print(f"  {YELLOW}stale (reported, not removed): {', '.join(stale)}{RESET}")
        sys.exit(0)

    elif args.refresh_ci_matrix_coverage:
        from tools.noctus.dev.ci_matrix_sync import sync_ci_matrix_coverage as _rcmc
        result = _rcmc(write=not args.dry)
        if not result.get("ok"):
            print(f"  {RED}✗ ci-matrix-coverage refresh FAILED: {result.get('error')}{RESET}")
            sys.exit(1)
        status = result["status"]
        added = result.get("added", {})
        stale = result.get("stale", {})
        if status == "in-sync":
            print(f"  {GREEN}✓ CI test-matrix coverage already in-sync.{RESET}")
        elif status == "would-write":
            print(f"  {YELLOW}would add entries to {len(added)} job(s) — dry-run, nothing written.{RESET}")
        else:
            print(f"  {GREEN}✓ test.yml repaired — added entries to {len(added)} job(s).{RESET}")
        for job, slugs in added.items():
            print(f"    added to {job}: {', '.join(slugs)}")
        for job, slugs in stale.items():
            print(f"  {YELLOW}stale in {job} (reported, not removed): {', '.join(slugs)}{RESET}")
        sys.exit(0)

    elif args.vector_costs_drain_spool:
        from tools.noctus.dev.vector_costs import drain_spool as _vc_drain
        result = _vc_drain()
        if not result.get("ok"):
            # Surface, never block: this runs inside pre-commit.
            print(f"  {YELLOW}⚠ cost-spool drain failed: {result.get('error')}{RESET}")
            sys.exit(0)
        if result.get("drained"):
            print(f"  {GREEN}✓ folded {result['drained']} spooled cost row(s) into the ledger{RESET}")
        sys.exit(0)

    elif args.vector_costs_report:
        from tools.noctus.dev.vector_costs import report as _vc_report
        rows = _vc_report(
            namespace=getattr(args, "namespace", None),
            since=getattr(args, "since", None),
            group_by=getattr(args, "group_by", "day"),
        )
        if not rows:
            print(f"  {YELLOW}(no vector cost rows — ledger empty or no match for given filters){RESET}")
            sys.exit(0)
        print(f"  {GREEN}✓ Vector cost report ({len(rows)} period(s)):{RESET}")
        print(json.dumps(rows, indent=2, default=str))
        sys.exit(0)

    elif args.vector_costs_total:
        from tools.noctus.dev.vector_costs import total as _vc_total
        result = _vc_total(
            namespace=getattr(args, "namespace", None),
            since=getattr(args, "since", None),
        )
        print(f"  {GREEN}✓ Vector cost total:{RESET}")
        print(json.dumps(result, indent=2, default=str))
        sys.exit(0)

    elif args.usage_sync_deliveries:
        from tools.noctus.dev.usage_eval import DeliveriesSchemaError, parse_ts as _pts, sync_deliveries as _sd
        try:
            res = _sd(_pts(args.since), _pts(args.usage_until), dry_run=bool(args.dry))
        except DeliveriesSchemaError as exc:
            print(f"  {RED}✗ {exc}{RESET}")
            sys.exit(1)
        print(json.dumps(res, indent=2, default=str))
        sys.exit(0)

    elif args.dispatch_budget_log:
        from tools.noctus.dev.dispatch_budget import log_dispatch as _db_log
        agent = getattr(args, "agent", None)
        slug = getattr(args, "budget_slug", None)
        input_tokens = getattr(args, "input_tokens", None)
        output_tokens = getattr(args, "output_tokens", None)
        model = getattr(args, "budget_model", None)
        missing = [f for f, v in [("--agent", agent), ("--budget-slug", slug),
                                   ("--input-tokens", input_tokens),
                                   ("--output-tokens", output_tokens),
                                   ("--budget-model", model)] if v is None]
        if missing:
            print(f"  {RED}Error:{RESET} --dispatch-budget-log requires: {', '.join(missing)}")
            sys.exit(2)
        result = _db_log(
            agent=agent,
            slug=slug,
            input_tokens=int(input_tokens),
            output_tokens=int(output_tokens),
            model=model,
            source_ref=getattr(args, "source_ref", None),
        )
        if result["ok"]:
            print(f"  {GREEN}✓ Dispatch budget row logged:{RESET}")
            print(json.dumps(result["row"], indent=2, default=str))
        else:
            print(f"  {RED}✗ Failed to log dispatch budget row: {result.get('error')}{RESET}")
            sys.exit(1)
        sys.exit(0)

    elif args.dispatch_budget_report:
        from tools.noctus.dev.dispatch_budget import report as _db_report
        rows = _db_report(
            agent=getattr(args, "agent", None),
            model=getattr(args, "budget_model", None),
            window_days=getattr(args, "window_days", 7) or 7,
        )
        if not rows:
            print(f"  {YELLOW}(no dispatch budget rows — ledger empty or no match for given filters){RESET}")
            sys.exit(0)
        print(f"  {GREEN}✓ Dispatch budget report ({len(rows)} group(s)):{RESET}")
        print(json.dumps(rows, indent=2, default=str))
        sys.exit(0)

    elif args.dispatch_budget_summary:
        from tools.noctus.dev.dispatch_budget import summary as _db_summary
        result = _db_summary(
            agent=getattr(args, "agent", None),
            model=getattr(args, "budget_model", None),
            window_days=getattr(args, "window_days", 0),
        )
        count = result["dispatch_count"]
        if count == 0:
            print(f"  {YELLOW}(0 entries — dispatch-budget ledger empty){RESET}")
        else:
            print(f"  {GREEN}✓ Dispatch budget summary ({count} dispatch(es)):{RESET}")
        print(json.dumps(result, indent=2, default=str))
        sys.exit(0)

    elif args.surface_to_tech_lead:
        from tools.noctus.dev.surface_to_tech_lead import surface_to_tech_lead as _stl
        reason = getattr(args, "surface_reason", None) or ""
        proposal = getattr(args, "surface_proposal", None) or ""
        state = getattr(args, "surface_state", None) or ""
        attempted = getattr(args, "surface_attempted", None) or ""
        if not reason:
            print(f"  {RED}Error:{RESET} --surface-reason is required with --surface-to-tech-lead")
            sys.exit(2)
        result = _stl(
            reason=reason,
            proposal_md=proposal,
            current_state_md=state,
            attempted_resolution_md=attempted,
            worktree_path=getattr(args, "worktree_path", None),
        )
        if result.get("ok"):
            print(f"  {GREEN}Surface filed:{RESET} {result['surface_id']}")
            print(f"  Path: {result['surface_path']}")
            print(f"  Exit marker: {result['exit_marker_msg']}")
        else:
            print(f"  {RED}Error:{RESET} {result.get('error')}")
            sys.exit(1)
        sys.exit(0)

    elif (args.transcription_submit or args.transcription_get or args.transcription_transcribe
          or args.transcription_batch):
        from tools.noctus.transcription import client as _tx
        if args.transcription_batch:
            _src, _out = args.transcription_batch
            _r = _tx.batch(_src, _out, idioma=args.transcription_idioma,
                           timeout_s=args.transcription_timeout,
                           segmentos=args.transcription_segmentos)
        elif args.transcription_submit:
            _r = _tx.submit(args.transcription_submit, idioma=args.transcription_idioma,
                            rotulo=args.transcription_rotulo, segmentos=args.transcription_segmentos)
        elif args.transcription_get:
            _r = _tx.get(args.transcription_get)
        else:
            _r = _tx.transcribe(args.transcription_transcribe, idioma=args.transcription_idioma,
                                rotulo=args.transcription_rotulo, timeout_s=args.transcription_timeout)
        print(json.dumps(_r, default=str, ensure_ascii=False))
        sys.exit(1 if "codigo" in _r else 0)

    elif args.list_pending_surfaces:
        from tools.noctus.dev.list_pending_surfaces import list_pending_surfaces as _lps
        include = getattr(args, "include_responded", False)
        surfaces = _lps(include_responded=include)
        if not surfaces:
            print(f"  {YELLOW}(0 pending surfaces){RESET}")
        else:
            print(f"  {GREEN}{len(surfaces)} surface(s):{RESET}")
            print(json.dumps(surfaces, indent=2, default=str))
        sys.exit(0)

    elif getattr(args, "respond_and_resume_id", None):
        from tools.noctus.dev.respond_and_resume import respond_and_resume as _rar
        surface_id = args.respond_and_resume_id
        decision = getattr(args, "surface_decision", None)
        rationale = getattr(args, "surface_rationale", None) or ""
        updated_brief = getattr(args, "surface_updated_brief", None)
        if not decision:
            print(f"  {RED}Error:{RESET} --surface-decision (approve|reject|adapt) is required")
            sys.exit(2)
        if not rationale:
            print(f"  {RED}Error:{RESET} --surface-rationale is required")
            sys.exit(2)
        result = _rar(
            surface_id=surface_id,
            decision=decision,
            rationale_md=rationale,
            updated_brief_md=updated_brief,
        )
        if result.get("ok"):
            print(f"  {GREEN}Responded to surface:{RESET} {surface_id}")
            print(f"  Decision: {result['decision']}")
            print(f"  Response at: {result['response_path']}")
            print(f"  Next: --dispatch-resume-brief {surface_id}")
        else:
            print(f"  {RED}Error:{RESET} {result.get('error')}")
            sys.exit(1)
        sys.exit(0)

    elif getattr(args, "dispatch_resume_brief_id", None):
        from tools.noctus.dev.dispatch_resume import dispatch_resume_brief as _drb
        surface_id = args.dispatch_resume_brief_id
        result = _drb(surface_id=surface_id)
        if result.get("ok"):
            print(f"  {GREEN}Resume brief composed:{RESET} surface_id={surface_id}")
            print(f"  Worktree: {result['worktree_path']}")
            print(f"  Decision: {result['decision']}")
            print(f"\n--- BRIEF TEXT (pass verbatim to Agent() dispatch) ---")
            print(result["brief_text"])
        else:
            print(f"  {RED}Error:{RESET} {result.get('error')}")
            sys.exit(1)
        sys.exit(0)

    elif getattr(args, "branch_pointer_append", False):
        from tools.noctus.dev.branch_pointer import append as _bp_append
        missing = [f for f, v in [
            ("--bp-branch", getattr(args, "bp_branch", None)),
            ("--bp-base", getattr(args, "bp_base", None)),
            ("--bp-commit", getattr(args, "bp_commit", None)),
            ("--bp-role", getattr(args, "bp_role", None)),
            ("--bp-agent", getattr(args, "bp_agent", None)),
            ("--bp-parent", getattr(args, "bp_parent", None)),
            ("--bp-paths", getattr(args, "bp_paths", None)),
            ("--bp-status", getattr(args, "bp_status", None)),
            ("--bp-brief", getattr(args, "bp_brief", None)),
        ] if v is None]
        if missing:
            print(f"  {RED}Error:{RESET} --branch-pointer-append requires: {', '.join(missing)}")
            sys.exit(2)
        result = _bp_append(
            branch=args.bp_branch, base=args.bp_base, commit=args.bp_commit,
            role=args.bp_role, agent=args.bp_agent, parent=args.bp_parent,
            paths=args.bp_paths, status=args.bp_status, brief=args.bp_brief,
            notes=getattr(args, "bp_notes", None) or "",
            worktree=getattr(args, "bp_worktree", None),
            session=getattr(args, "bp_session", None),
            push_dev=not getattr(args, "bp_no_push", False),
        )
        if result.get("ok"):
            print(f"  {GREEN}✓ branch-pointer appended:{RESET} {args.bp_branch}")
            print(json.dumps(result["row"], indent=2, default=str))
        else:
            print(f"  {RED}✗ Failed: {result.get('error')}{RESET}")
            sys.exit(1)
        sys.exit(0)

    elif getattr(args, "branch_pointer_update", False):
        from tools.noctus.dev.branch_pointer import update as _bp_update
        if not getattr(args, "bp_branch", None):
            print(f"  {RED}Error:{RESET} --branch-pointer-update requires --bp-branch")
            sys.exit(2)
        # Refuse append-only flags instead of silently ignoring them (an
        # ignored flag reads as a successful change that never happened).
        from tools.noctus.dev.branch_pointer import APPEND_ONLY_FIELDS as _bp_append_only
        _bp_refused = [f"--bp-{f}" for f in _bp_append_only if getattr(args, f"bp_{f}", None)]
        if _bp_refused:
            print(f"  {RED}Error:{RESET} --branch-pointer-update cannot change "
                  f"{', '.join(_bp_refused)} (append-only); refused rather than ignored")
            sys.exit(2)
        result = _bp_update(
            branch=args.bp_branch,
            status=getattr(args, "bp_status", None),
            base=getattr(args, "bp_base", None),
            commit=getattr(args, "bp_commit", None),
            paths=getattr(args, "bp_paths", None),
            brief=getattr(args, "bp_brief", None),
            notes=getattr(args, "bp_notes", None),
            inline_reason=getattr(args, "bp_inline_reason", None),
            inline_note=getattr(args, "bp_inline_note", None),
            push_dev=not getattr(args, "bp_no_push", False),
            from_dev=not getattr(args, "bp_local", False),
        )
        if result.get("ok"):
            print(f"  {GREEN}✓ branch-pointer updated:{RESET} {args.bp_branch}")
            print(json.dumps(result["row"], indent=2, default=str))
        else:
            print(f"  {RED}✗ Failed: {result.get('error')}{RESET}")
            sys.exit(1)
        sys.exit(0)

    elif getattr(args, "branch_pointer_query", False):
        from tools.noctus.dev.branch_pointer import query as _bp_query
        rows = _bp_query(
            from_dev=not getattr(args, "bp_local", False),
            status=getattr(args, "bp_status", None),
            branch=getattr(args, "bp_branch", None),
            agent=getattr(args, "bp_agent", None),
            paths_overlap=getattr(args, "bp_paths", None),
        )
        if not rows:
            print(f"  {YELLOW}(no pointers match the given filters){RESET}")
        else:
            print(f"  {GREEN}✓ {len(rows)} branch pointer(s):{RESET}")
            print(json.dumps(rows, indent=2, default=str))
        sys.exit(0)

    elif getattr(args, "branch_pointer_list", False):
        from tools.noctus.dev.branch_pointer import list_pointers as _bp_list
        rows = _bp_list(
            from_dev=not getattr(args, "bp_local", False),
            include_terminal=getattr(args, "bp_terminal", False),
        )
        if not rows:
            print(f"  {YELLOW}(no active pointers in branch-tree.ndjson){RESET}")
        else:
            print(f"  {GREEN}✓ Live branch map ({len(rows)} pointer(s)):{RESET}")
            print(json.dumps(rows, indent=2, default=str))
        sys.exit(0)

    elif getattr(args, "council_ledger", None):
        from tools.noctus.dev.council_ledger import run as _cl_run
        try:
            _cl_kw = json.loads(args.cl_args) if args.cl_args else {}
            if not isinstance(_cl_kw, dict):
                raise ValueError("--cl-args must be a JSON object")
        except ValueError as e:
            print(f"  {RED}Error:{RESET} bad --cl-args: {e}")
            sys.exit(2)
        _cl_kw.setdefault("worktree_path", getattr(args, "worktree_path", None))
        result = _cl_run(args.council_ledger, **_cl_kw)
        print(json.dumps(result, indent=2, default=str, ensure_ascii=False))
        sys.exit(0 if result.get("ok") else 1)

    elif getattr(args, "decision_log", None):
        from tools.noctus.dev.decision_log import run as _dl_run
        try:
            _dl_kw = json.loads(args.dl_args) if args.dl_args else {}
            if not isinstance(_dl_kw, dict):
                raise ValueError("--dl-args must be a JSON object")
        except ValueError as e:
            print(f"  {RED}Error:{RESET} bad --dl-args: {e}")
            sys.exit(2)
        _dl_kw.setdefault("worktree_path", getattr(args, "worktree_path", None))
        result = _dl_run(args.decision_log, **_dl_kw)
        print(json.dumps(result, indent=2, default=str, ensure_ascii=False))
        sys.exit(0 if result.get("ok") else 1)

    elif getattr(args, "method_trial", None):
        from tools.noctus.dev.method_trial import run as _mt_run
        try:
            _mt_kw = json.loads(args.mt_args) if args.mt_args else {}
            if not isinstance(_mt_kw, dict):
                raise ValueError("--mt-args must be a JSON object")
        except ValueError as e:
            print(f"  {RED}Error:{RESET} bad --mt-args: {e}")
            sys.exit(2)
        result = _mt_run(args.method_trial, **_mt_kw)
        print(json.dumps(result, indent=2, default=str, ensure_ascii=False))
        sys.exit(0 if result.get("ok") else 1)

    elif getattr(args, "branch_pointer_cache_exempt", False):
        from tools.noctus.dev.refresh_all_caches import should_skip_cache_refresh as _bpce
        paths = getattr(args, "bp_paths", None) or []
        exempt = _bpce(paths)
        if exempt:
            print("[branch-pointer] all changed paths are cache-exempt — skip cache refresh")
            sys.exit(0)
        else:
            print("[branch-pointer] non-exempt paths present — cache refresh applies")
            sys.exit(1)

    elif args.waha_instance_owner_hand:
        from settings import REPO_ROOT as _oh_root
        from tools.noctus.dev.waha_owner_hand import owner_hand as _owner_hand
        _oh_action, _oh_line = args.waha_instance_owner_hand
        r = _owner_hand(_oh_action, _oh_line, ssh_host=args.waha_owner_hand_host, repo_root=str(_oh_root))
        print(json.dumps(r, indent=2, default=str))
        sys.exit(0 if r.get("ok") else 1)

    elif args.source_register:
        from tools.noctus.dev.source_register import source_register as _source_register
        _sr_kw = {k: getattr(args, f"source_register_{k}") for k in ("query", "tier_filter", "limit", "source", "outcome", "tier", "label", "claim", "evidence", "question", "note", "by", "events")}
        r = _source_register(args.source_register_action, **_sr_kw, confirm=bool(getattr(args, "source_register_confirm", False)), allow_stale_toolkit=bool(getattr(args, "source_register_allow_stale_toolkit", False)))
        print(json.dumps(r, indent=2, default=str))
        sys.exit(0 if r.get("ok") else 1)

    elif args.supabase_breaker:
        from tools.noctus.dev.supabase_breaker import supabase_breaker as _supabase_breaker
        r = _supabase_breaker(args.supabase_breaker_action, source=args.supabase_breaker_source, product=args.supabase_breaker_product, reason=args.supabase_breaker_reason, by=args.supabase_breaker_by, ssh_host=args.supabase_breaker_ssh_host, confirm=bool(getattr(args, "supabase_breaker_confirm", False)), allow_stale_toolkit=bool(getattr(args, "supabase_breaker_allow_stale_toolkit", False)))
        print(json.dumps(r, indent=2, default=str))
        sys.exit(0 if r.get("ok") else 1)

    elif args.supabase_request_budget:
        from tools.noctus.dev.supabase_request_budget import supabase_request_budget as _supabase_request_budget
        r = _supabase_request_budget(window_hours=args.srb_window_hours, start=args.srb_start, end=args.srb_end)
        print(json.dumps(r, indent=2, default=str))
        sys.exit(0 if r.get("ok") else 1)

    elif args.photo_label_dataset:
        from tools.noctus.dev.photo_label_dataset import photo_label_dataset as _photo_label_dataset
        _g = lambda k: getattr(args, f"photo_label_dataset_{k}", None)  # noqa: E731
        if not _g("out_csv"):
            print(json.dumps({"ok": False, "status": "error", "error": "--photo-label-dataset-out-csv is required"}))
            sys.exit(1)
        r = _photo_label_dataset(
            out_csv=_g("out_csv"), csv_in=_g("csv_in"), photos_dir=_g("photos_dir"), base_dir=_g("base_dir") or ".",
            concurrency=int(_g("concurrency") or 3),
            limit=int(_g("limit")) if _g("limit") else None,
            dry_run=not _g("run"), confirm=bool(_g("confirm")),
            allow_stale_toolkit=bool(_g("allow_stale_toolkit")))
        print(json.dumps(r, indent=2, default=str))
        sys.exit(0 if r.get("ok") else 1)
    elif args.bg_process:
        from tools.noctus.dev.bg_process import bg_process as _bg_process
        r = _bg_process(
            action=args.bg_process_action, pid=args.bg_process_pid, purpose=args.bg_process_purpose,
            reason=args.bg_process_reason, learnings=args.bg_process_learnings,
            term_grace_s=args.bg_process_term_grace_s, session_id=args.bg_process_session_id,
            confirm=bool(args.bg_process_confirm), allow_stale_toolkit=bool(args.bg_process_allow_stale_toolkit))
        print(json.dumps(r, indent=2, default=str))
        sys.exit(0 if r.get("ok") else 1)

    elif args.platform_service_key:
        from tools.noctus.dev.platform_service_key import platform_service_key as _platform_service_key
        r = _platform_service_key(
            args.platform_service_key_action, org_id=args.platform_service_key_org_id, label=args.platform_service_key_label,
            token_id=args.platform_service_key_token_id,
            scopes=[x.strip() for x in args.platform_service_key_scopes.split(",") if x.strip()] or None,
            expires_in_days=args.platform_service_key_expires_in_days, product=args.platform_service_key_product,
            confirm=bool(args.platform_service_key_confirm), allow_stale_toolkit=bool(args.platform_service_key_allow_stale_toolkit))
        print(json.dumps(r, indent=2, default=str))
        sys.exit(0 if r.get("ok") else 1)

    elif args.agent_watch:
        from tools.noctus.dev.agent_watch import agent_watch as _agent_watch
        r = _agent_watch(
            session_id=args.agent_watch_session_id,
            agent_ids=[i.strip() for i in args.agent_watch_ids.split(",") if i.strip()] or None,
            poll_s=args.agent_watch_poll_s,
            max_runtime_s=args.agent_watch_max_runtime_s,
            stall_s=args.agent_watch_stall_s,
            once=args.agent_watch_once,
        )
        if r.get("report"):
            print(r["report"])
        print(json.dumps(r, indent=2, default=str))
        sys.exit(0 if r.get("ok") else 1)

    elif args.skill_vet_scan:
        from tools.noctus.dev.skill_vet_scan import skill_vet_scan as _skill_vet_scan
        r = _skill_vet_scan(args.skill_vet_scan)
        print(json.dumps(r, indent=2, default=str))
        sys.exit(0 if r.get("ok") else 1)

    elif args.ac_matrix:
        from tools.noctus.dev.ac_matrix import ac_matrix as _ac_matrix
        r = _ac_matrix(args.ac_matrix, range=args.ac_matrix_range, worktree_path=args.worktree_path)
        print(json.dumps(r, indent=2, default=str))
        sys.exit(0)  # a report, not a gate
    elif args.process_cost:
        from tools.noctus.dev.process_cost import process_cost as _process_cost
        print(json.dumps(_process_cost(), indent=2, default=str, ensure_ascii=False))
        sys.exit(0)  # a report, not a gate
    elif args.release_risk:
        import subprocess as _sp
        from tools.noctus.dev.release_risk import classify_range as _classify_range

        def _g(*a, env_extra=None, stdin=None):
            _r = _sp.run(["git", *a], capture_output=True, text=True, check=False)  # noqa: S603
            return _r.returncode, _r.stdout, _r.stderr
        r = _classify_range(_g, args.release_risk_base, args.release_risk_tip)
        print(json.dumps(r, indent=2, default=str, ensure_ascii=False))
        sys.exit(0)  # a report: the tier is the answer, not an exit code
    elif args.auto_cut:
        from tools.noctus.dev import auto_cut as _auto_cut
        _ac = _auto_cut.real_autocut()
        if args.auto_cut == "status":
            r = {"ok": True, "state": _auto_cut.State(_auto_cut.steward_dir() / _auto_cut.STATE_FILE).load(), "disabled": _ac.disabled()}
        elif args.auto_cut == "resume":
            r = _ac.resume()
        else:
            r = {"ok": True, **_ac.tick(confirm=args.auto_cut_confirm)}
        print(json.dumps(r, indent=2, default=str, ensure_ascii=False))
        sys.exit(0 if r.get("ok") else 1)
    elif args.release_escalation:
        from tools.noctus.dev import release_escalations as _re
        if args.release_escalation == "record":
            r = _re.record(args.escalation_kind, args.escalation_category, args.escalation_summary, slug=args.escalation_slug)
        else:
            r = _re.report()
        print(json.dumps(r, indent=2, default=str, ensure_ascii=False))
        sys.exit(0 if r.get("ok") else 1)
    elif args.owner_digest:
        from tools.noctus.dev.owner_digest import owner_digest as _owner_digest
        from tools.noctus.dev.auto_cut import held_state as _held_state
        r = _owner_digest(hours=args.owner_digest_hours, held=_held_state)
        print(json.dumps(r, indent=2, default=str, ensure_ascii=False))
        sys.exit(0 if r.get("ok") else 1)
    elif args.deploy_dora:
        from tools.noctus.dev.deploy_dora import deploy_dora as _deploy_dora
        r = _deploy_dora(weeks=args.deploy_dora_weeks, product=args.deploy_dora_product)
        print(json.dumps(r, indent=2, default=str))
        sys.exit(0 if r.get("ok") else 1)

    elif args.fold_eval:
        from tools.noctus.dev.fold_eval import fold_eval as _fold_eval
        _csv = lambda v: [x.strip() for x in v.split(",") if x.strip()] if v else None  # noqa: E731
        r = _fold_eval(
            action=args.fold_eval_action, task=args.fold_eval_task, tasks=_csv(args.fold_eval_tasks),
            config=args.fold_eval_config, configs=_csv(args.fold_eval_configs), repeat=args.fold_eval_repeat,
            repeats=args.fold_eval_repeats, trial_slug=args.fold_eval_trial_slug, model=args.fold_eval_model,
            max_budget_usd=args.fold_eval_max_budget_usd, timeout_s=args.fold_eval_timeout_s,
            judge=not args.fold_eval_no_judge, keep_worktree=args.fold_eval_keep_worktree,
            max_runs=args.fold_eval_max_runs, rerun=bool(args.fold_eval_rerun), confirm=bool(args.fold_eval_confirm),
            allow_stale_toolkit=bool(args.fold_eval_allow_stale_toolkit), worktree_path=args.worktree_path)
        print(json.dumps(r, indent=2, default=str))
        sys.exit(0 if r.get("ok") else 1)

    else:
        # Default: validate + analyze
        from tools.noctus.dev.compliance import check_all_products
        from tools.noctus.dev.analyzers import run_all_analyzers
        score, issues = check_all_products()
        color = GREEN if score == 100 else RED
        print(f"  {BOLD}Compliance: {color}{score}/100{RESET}")
        results = run_all_analyzers()
        print(f"  Patterns: {len(results['duplicated_functions'])} duplicates, {len(results['inline_hooks'])} inline hooks")
        print(f"  Deps: {len(results['python_dep_mismatches'])} mismatches")
        tc = results['test_coverage']
        print(f"  Tests: {len(tc['issues'])} gaps")

    print()


def _record_gate_exit(code) -> None:
    try:
        from tools.noctus.dev.gate_alignment import record_cli_exit
        record_cli_exit(sys.argv[1:], code)
    except Exception as exc:  # telemetry never changes a verdict
        print(f"gate telemetry skipped: {exc}", file=sys.stderr)


_main_untimed = main


def main():  # noqa: F811 - gate telemetry (build triad, leg c): every --check-*/--verify-* run is one event
    try:
        from tools.noctus.dev.gate_alignment import capture_first_finding
        capture_first_finding()
    except Exception:  # telemetry never changes a verdict
        pass
    try:
        _main_untimed()
    except SystemExit as _exit:
        _record_gate_exit(_exit.code)
        raise
    _record_gate_exit(0)


if __name__ == "__main__":
    # Structural backstop, NOT a diagnosis: a crash under a bare (non-venv)
    # interpreter was observed ONCE to print a traceback and still exit 0
    # (`--auto-improvement-query` -> ModuleNotFoundError). The root cause was
    # investigated and NOT reproduced — a targeted AST sweep of every
    # `except` inside `main()` found only two `sqlite3.Error` handlers
    # (neither matching), no bare `except`/`except BaseException`, no
    # `sys.excepthook` override, and no `atexit` handler anywhere in this
    # tree; reproducing the exact failure (bare `/usr/bin/python3`, no
    # `mcp/noctusai/.venv`) correctly raised the traceback AND exited 1.
    # Ship the backstop regardless: it is now load-bearing for
    # `_refresh_via_cli_subprocess` (`tools/noctus/dev/noc_graph_cache.py`),
    # which raises on `proc.returncode != 0` — a CLI that returns 0 on a
    # crash would silently defeat that check. `SystemExit` passes through
    # untouched so every existing `sys.exit(N)` call site keeps its code.
    try:
        main()
    except SystemExit:
        raise
    except BaseException:
        traceback.print_exc()
        sys.exit(1)
