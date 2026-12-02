"""Local SQLite cache of scoped-auto-improvement findings — third-in-family
keeper-mirror (after keeper_pattern_cache + agent_context_cache).

Why this exists
    Every dispatch is a scoped auto-improvement pass — engineers surface
    slip/drift observations to the tech-lead, who codifies via the
    pipeline (memory → KB → keeper). Without a durable, queryable store
    the findings live only in chat text and get lost between sessions.
    Per the user mandate (2026-05-26 Phase B): *"the improvement should
    be made following the pattern of the wiring the agents pointer
    system has — a keeper drift detector pattern, and it should be
    cached for consultation in cached memory not the actual file for
    patterns before editing docs/agents."*

Source of truth (durable, append-only)
    `auto-improvement.ndjson` on the orphan `origin/ledgers` branch, written
    through `_ledger_store` (git plumbing — never a commit on dev; owner
    decision 2026-09-24). Until S4 of
    `project-history/roadmaps/ledgers-off-dev-2026-09.md` every read is a
    DUAL-READ: the legacy `project-history/auto-improvement.ndjson` dev copy
    merged with the branch by entry key, the branch's version winning (so a
    status promotion is never undone by a stale dev row). One JSON object per
    line. Schema:
      ts          ISO-8601 UTC timestamp
      agent       who surfaced (engineer name | 'tech-lead' | 'architect' …)
      scope       'scoped' (engineer-slice) | 'broad' (tech-lead cross-cutting)
      kind        'drift' | 'improvement'
      target      doc/file/agent path the surface is ABOUT (e.g.
                  '.claude/agents/backend-engineer.md', 'KB § PATTERNS/x.md',
                  'mcp/noctusai/...py'; '*' = cross-cutting / not file-specific)
      description verbatim engineer surface text
      status      's1-emergent' (just surfaced) | 's2-memory' (in memory)
                  | 's3-kb' (in KB) | 's4-keeper' (keeper exists) | 'closed'
      source_ref  commit SHA / session ID / project slug — optional provenance

Cache (gitignored, derived — `.claude/cache/auto-improvement.sqlite`)
    Mirror of the ndjson. Per-source-sha guard. The cache is what gets
    queried before editing a doc/agent (the **consult-before-editing**
    discipline — sibling of keeper-check-before-doc'ing).

Mirror contract (3 legs — same shape as the family)
    (a) Eager pre-commit refresh when the ndjson is staged.
    (b) Lazy query-time source_sha mismatch rebuild.
    (c) `check_auto_improvement_cache_freshness` keeper (severity high).

KB § PATTERNS/scoped-auto-improvement.md.
"""
from __future__ import annotations

import hashlib
import json
import logging
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from settings import LEDGER_ROOT, REPO_ROOT
from workspace import resolve_caller_root


# ── Paths ────────────────────────────────────────────────────────────────────
from .cache_backend import (
    apply_locking_pragmas,
    cache_dir as _cache_dir,
    cache_path as _cache_path,
)
from ._ledger_store import Ledger, merge_ndjson_text, open_ledger, read_dual
from . import _learning_lifecycle as _ll

CACHE_DIR = _cache_dir()
CACHE_PATH = _cache_path("auto-improvement")
# LEDGER_ROOT (never REPO_ROOT): repo-global append-only ledger — must land
# in the PRIMARY checkout even when the MCP server booted with cwd inside
# a worktree. See workspace.get_ledger_root() docstring.
LEDGER_PATH = LEDGER_ROOT / "project-history" / "auto-improvement.ndjson"
LEDGER_NAME = "auto-improvement.ndjson"

# Allowed enums (defensive; loud-fail on unknown values so typos don't grow stalely).
SCOPES = frozenset({"scoped", "broad"})
# Methodology-trial rows (`noctus.dev.method_trial`) share this ledger ("extend
# before spawn"): `trial` = the head (hypothesis + metrics), `trial-obs` = an
# observation, `trial-verdict` = the closing verdict. Obs/verdict rows are
# written `closed` so they never pollute the open/radar views; the head stays
# `s1-emergent` and is dropped from `open_only` once a verdict row exists.
TRIAL_KINDS = frozenset({"trial", "trial-obs", "trial-verdict"})
# `phase-learning` (project phase enrichment) and `finding` (project findings.md)
# rows follow the same precedent: they carry an optional `source={tool, ref}`
# link back to where the learning came from.
LEARNING_KINDS = frozenset({"phase-learning", "finding"})
# `learning-event` rows (confidence lifecycle: expired/revived/confirmed) are
# append-only intent-named events written by the sweep — never workable.
KINDS = frozenset({"drift", "improvement", _ll.LIFECYCLE_KIND}) | TRIAL_KINDS | LEARNING_KINDS
# Aging: an s1 row older than this that sits in no radar cluster is `stale-s1`
# (decide: promote, close or keep). Advisory only — never fails a gate.
STALE_S1_DAYS = 14
MANUAL_PREFIX = "manual:"


def is_workable(row: dict, *, verdicted_refs=frozenset(), include_trial_heads: bool = True) -> bool:
    """THE single predicate for "does this row represent open work?" beyond status.

    Obs/verdict rows are never work. A `trial` head is work only while its
    `source_ref` is not in `verdicted_refs`; callers that must never act on
    trials at all (radar clustering, reconcile) pass ``include_trial_heads=False``.
    """
    kind = row.get("kind")
    if kind in ("trial-obs", "trial-verdict", _ll.LIFECYCLE_KIND):
        return False
    if kind == "trial":
        return include_trial_heads and row.get("source_ref") not in verdicted_refs
    return True
# `s3-codified` is the canonical s3 name (matches `check_codification_pipeline_health` +
# CLAUDE.md §1 + user-facing terminology). `s3-kb` is the LEGACY alias from the
# first implementation (one historical entry uses it; new writes should prefer
# `s3-codified`). The codify_log helper standardizes on `s3-codified`.
STATUSES = frozenset({"s1-emergent", "s2-memory", "s3-kb", "s3-codified", "s4-keeper", "closed"})


# ── Helpers ──────────────────────────────────────────────────────────────────
def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _ledger() -> Ledger:
    """The auto-improvement ledger on the store (origin/ledgers; the Fake is
    the legacy local file at ``LEDGER_PATH``). Resolved per call so a patched
    ``LEDGER_PATH`` is honoured."""
    return open_ledger(LEDGER_NAME, LEDGER_PATH)


def _merge_key(e: dict):
    """Dual-read identity: the rewrite key, but only for rows that carry one —
    a row without ts+target merges by exact line instead of collapsing."""
    k = _entry_key(e)
    return k if (k[0] and k[1]) else None


def merged_text(ledger_path: Path | None = None) -> tuple[str, str | None]:
    """S2 dual-read: the dev copy at ``ledger_path`` (default the primary's)
    merged with origin/ledgers by entry key, the branch winning. Returns
    ``(text, store_error)`` — a store read failure is surfaced, never hidden."""
    p = ledger_path if ledger_path is not None else LEDGER_PATH
    dev = p.read_text(encoding="utf-8") if p.exists() else ""
    return read_dual(_ledger(), dev, key=_merge_key)


def _source_sha(ledger_path: Path | None = None) -> str:
    text, _err = merged_text(ledger_path)
    if not text:
        return ""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def source_sha_for_root(root: Path) -> str:
    """The freshness sha the cache for ``root``'s tree must carry — shared with
    ``check_auto_improvement_cache_freshness`` so the keeper and ``refresh``
    can never disagree about what "fresh" means."""
    return _source_sha(Path(root) / "project-history" / "auto-improvement.ndjson")


def _ledger_path_for(worktree_path: str | None) -> Path:
    """Resolve the ndjson SOURCE to read/hash for this call. `None` (the
    default) preserves the pre-existing module-level `LEDGER_PATH` — the
    primary tree, and what tests monkeypatch. An explicit `worktree_path`
    resolves the CALLER's own worktree copy instead: each git worktree
    carries its own working-tree copy of this tracked file (possibly with
    uncommitted appends), and the MCP server is a fixed-CWD process bound to
    the primary at startup — omitting `worktree_path` from inside an engineer
    worktree silently reads the PRIMARY's copy, which can report a false
    'in-sync' against staleness the worktree's own pre-commit hook correctly
    catches. Mirrors the `resolve_caller_root` convention used by
    `noctus.dev.mole` / `build_parallel` / `gen_promotions_index`. The CACHE
    ITSELF is unaffected — it lives at `<git-common-dir>/noctusai/cache/`
    (Tier-1, shared by every worktree of this repo); `worktree_path` only
    changes which file is hashed + read, never where the cache is written."""
    if worktree_path:
        return resolve_caller_root(worktree_path) / "project-history" / "auto-improvement.ndjson"
    return LEDGER_PATH


def invoking_tree(worktree_path: str | None = None) -> str | None:
    """The tree a CLI/hook refresh must read the ledger from — the SAME tree
    ``check_auto_improvement_cache_freshness`` hashes (``settings.REPO_ROOT``,
    which follows cwd/``--worktree-path``/``NOCTUSAI_HOME``).

    ``LEDGER_PATH`` is pinned to the PRIMARY (``LEDGER_ROOT`` unwraps the
    worktree boundary on purpose, for write durability), so a refresh that
    passes no ``worktree_path`` hashes the primary's ledger while the gate
    hashes the invoking tree's: a structurally unsatisfiable STALE whenever
    the primary lags origin/dev. An explicit ``worktree_path`` wins; else
    the invoking tree when it differs from the ledger root; else ``None``
    (primary — the module default, untouched)."""
    if worktree_path:
        return worktree_path
    import settings as _settings
    root = Path(_settings.REPO_ROOT)
    if root.resolve() != Path(LEDGER_ROOT).resolve():
        return str(root)
    return None


def _cache_file(worktree_path: str | None) -> Path:
    """The cache slot mirroring `worktree_path`'s ledger (default: this process's tree).

    auto-improvement is a per-tree cache (`cache_backend._PER_TREE_CACHES`): its
    freshness is ONE sha of ONE tree's ledger, so the slot a refresh writes must
    belong to the tree whose ledger it hashed — never a shared slot another
    tree's refresh can flip."""
    if worktree_path:
        return _cache_path("auto-improvement", resolve_caller_root(worktree_path))
    return CACHE_PATH


def _connect(worktree_path: str | None = None) -> sqlite3.Connection:
    path = _cache_file(worktree_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    # WAL + busy_timeout — readers don't block writers AND a contending writer
    # waits instead of erroring (uniform locking discipline across keeper-mirror
    # caches).
    apply_locking_pragmas(conn)
    return conn


_SCHEMA = """
CREATE TABLE IF NOT EXISTS auto_improvement (
  rowid_alias INTEGER PRIMARY KEY AUTOINCREMENT,
  ts          TEXT NOT NULL,
  agent       TEXT,
  scope       TEXT NOT NULL,
  kind        TEXT NOT NULL,
  target      TEXT NOT NULL,
  description TEXT NOT NULL,
  status      TEXT NOT NULL,
  source_ref  TEXT,
  cached_at   TEXT NOT NULL,
  trial       TEXT,
  source      TEXT
);
CREATE INDEX IF NOT EXISTS idx_auto_target ON auto_improvement(target);
CREATE INDEX IF NOT EXISTS idx_auto_status ON auto_improvement(status);
CREATE INDEX IF NOT EXISTS idx_auto_kind ON auto_improvement(kind);
CREATE TABLE IF NOT EXISTS cache_meta (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL
);
"""


def _init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(_SCHEMA)
    # Pre-trial caches lack the `trial` JSON column: add it in place (the
    # cache is a rebuildable mirror, but ALTER keeps the stored source_sha
    # valid, so no forced rebuild is needed for old rows — they have trial=NULL).
    cols = {r[1] for r in conn.execute("PRAGMA table_info(auto_improvement)")}
    if "trial" not in cols:
        conn.execute("ALTER TABLE auto_improvement ADD COLUMN trial TEXT")
    if "source" not in cols:
        conn.execute("ALTER TABLE auto_improvement ADD COLUMN source TEXT")
    conn.commit()


def _validate(scope: str, kind: str, status: str) -> dict | None:
    if scope not in SCOPES:
        return {"ok": False, "error": f"scope must be one of {sorted(SCOPES)}; got {scope!r}"}
    if kind not in KINDS:
        return {"ok": False, "error": f"kind must be one of {sorted(KINDS)}; got {kind!r}"}
    if status not in STATUSES:
        return {"ok": False, "error": f"status must be one of {sorted(STATUSES)}; got {status!r}"}
    return None


def _check_drift_resolve_when(resolve_when) -> dict | None:
    """Refusal for a drift row with no usable closure predicate (None = ok)."""
    preds = [resolve_when] if isinstance(resolve_when, str) else list(resolve_when or [])
    preds = [p for p in preds if isinstance(p, str) and p.strip()]
    if not preds:
        return {
            "ok": False,
            "refused": "drift_requires_resolve_when",
            "error": (
                "kind='drift' requires resolve_when (a closure predicate: keeper:<name> · "
                "path_exists:<rel> · grep_present:<term>@<path> · grep_max:<n>:<term>@<path> · "
                "superseded_by:<target_substr>). If it genuinely cannot be machine-checked, "
                "pass resolve_when='manual:<reason>'."
            ),
        }
    for p in preds:
        if p.strip().startswith(MANUAL_PREFIX) and not p.strip()[len(MANUAL_PREFIX):].strip():
            return {"ok": False, "refused": "manual_requires_reason",
                    "error": "resolve_when='manual:' needs a reason: 'manual:<reason>'"}
    return None


# ── Public API: log (append to ndjson + refresh cache for that entry) ────────
def log_entry(
    *,
    scope: str,
    kind: str,
    target: str,
    description: str,
    agent: str | None = None,
    status: str = "s1-emergent",
    source_ref: str | None = None,
    resolve_when: str | list[str] | None = None,
    resolve_to: str | None = None,
    trial: dict | None = None,
    source: dict | None = None,
    extra: dict | None = None,
) -> dict:
    """Append one entry to the ndjson + invalidate the cache.

    Returns `{ok, entry, ledger_path}` on success, `{ok: False, error}` on
    invalid enum value. The tech-lead's typical call after an engineer
    surface; can also be called directly when the tech-lead observes
    something themselves.

    `resolve_when` is the **resolution handle** — a declarative predicate (or
    list, AND-combined) describing the real-world condition that means this
    drift is RESOLVED. `auto_improvement_reconcile` evaluates it against the
    live tree and auto-advances `status` to `resolve_to` (default `closed`)
    when satisfied — so a landed fix stops re-surfacing as "hot drift" next
    session WITHOUT anyone remembering to flip the status by hand. Predicate
    grammar lives in `_eval_predicate`. Optional but STRONGLY recommended for
    every `s2-memory`+ entry (enforced advisory by
    `check_s2_drift_has_resolution_handle`).

    **Closure predicate is REQUIRED for `kind="drift"`** — a drift row that can
    never self-close is how 849 open rows accumulated. The refusal is a
    structured result (`{ok: False, refused: "drift_requires_resolve_when"}`),
    never a silent default. Escape hatch: `resolve_when="manual:<reason>"`
    (closes only by an explicit promote/close; the reason is mandatory).

    `source={tool, ref}` is an optional provenance link (used by the
    `phase-learning` / `finding` kinds).
    """
    err = _validate(scope, kind, status)
    if err is not None:
        return err
    if kind == "drift":
        rw_err = _check_drift_resolve_when(resolve_when)
        if rw_err is not None:
            return rw_err
    if source is not None and not (isinstance(source, dict) and source.get("tool") and source.get("ref")):
        return {"ok": False, "error": "source must be {tool, ref} with both non-empty"}
    if resolve_to is not None and resolve_to not in STATUSES:
        return {"ok": False, "error": f"resolve_to must be one of {sorted(STATUSES)}; got {resolve_to!r}"}
    entry: dict = {
        "ts": _now_iso(),
        "agent": agent,
        "scope": scope,
        "kind": kind,
        "target": target,
        "description": description,
        "status": status,
        "source_ref": source_ref,
    }
    if resolve_when is not None:
        entry["resolve_when"] = resolve_when
    if resolve_to is not None:
        entry["resolve_to"] = resolve_to
    if trial is not None:
        entry["trial"] = trial
    if source is not None:
        entry["source"] = {"tool": source["tool"], "ref": source["ref"]}
    if extra:  # additive row fields (e.g. class_key/count for refusal classes); never overrides a core key
        entry.update({k: v for k, v in extra.items() if k not in entry})
    publish = _ledger().append(
        [json.dumps(entry, ensure_ascii=False)],
        message=f"auto-improvement {scope}/{kind} {status} — {target}"[:160],
    )
    if not publish.get("ok"):
        # The row is durably SPOOLED (read-your-writes holds; the next append
        # or `noctus.dev.ledger_store action='flush'` publishes it) — say so.
        logging.getLogger(__name__).warning(
            "auto_improvement.log_entry: row spooled, not yet on origin/ledgers: %s",
            publish.get("error"))
    # 3-leg keeper-mirror contract: EAGER-refresh the mirror cache at the
    # mutation point (zero-OpenAI, source_sha-guarded) so the cache stays
    # COMPLIANT by construction — the freshness check is then a true no-op,
    # instead of the cache sitting stale until a query()/8-way-check heals it
    # on contact (the 2026-06-01 trap: a codify_log append left the
    # auto-improvement cache stale → blocked an UNRELATED commit [high]). This
    # is the proactive mechanism the other mirrors already use (refresh-on-source-
    # mutate); heal-on-contact (settle_structural_caches) stays ONLY as the
    # FF-merge / cross-tree fallback. Best-effort: a refresh failure is LOGGED,
    # the lazy rebuild + heal-on-contact still cover it (no silent error).
    try:
        refresh()
    except Exception as exc:  # noqa: BLE001 — eager refresh is best-effort
        logging.getLogger(__name__).warning(
            "auto_improvement.log_entry: eager mirror refresh skipped (%s); "
            "lazy rebuild + heal-on-contact remain the fallback",
            exc,
        )
    # `relative_to` may fail when tests monkeypatch LEDGER_PATH out of REPO_ROOT;
    # fall back to the absolute path so the return shape stays stable.
    try:
        ledger_path = str(LEDGER_PATH.relative_to(LEDGER_ROOT))
    except ValueError:
        ledger_path = str(LEDGER_PATH)
    return {"ok": True, "entry": entry, "ledger_path": ledger_path, "publish": publish}


def upsert_class_row(*, key: str, count: int | None = None, sessions: int = 0, target: str,
                     description: str, agent: str | None = None, kind: str = "drift",
                     status: str = "s1-emergent", source_ref: str | None = None) -> dict:
    """ONE live row per refusal class `key`; a repeat appends a `confirmed` learning-event carrying the
    new absolute `count`/`sessions` (the row stays immutable; the 786 duplicate s1 rows stay folded). `count=None` increments. The row closes itself via
    `resolve_when: gate_quiet:<key>:7d` once the class has been quiet for 7 days.
    Returns `{ok, action: created|updated, count}`."""
    now = _now_iso()
    live = [e for e in _load_entries()
            if e.get("class_key") == key and e.get("status") not in TERMINAL_STATUSES]
    if live:
        # EOA: the confirmation is an APPENDED `confirmed` learning-event (absolute count/sessions as
        # of now); the class row is never edited. Readers overlay it via `_ll.class_state`.
        row = live[-1]
        cur = _ll.class_state(row, _load_entries())
        n = int(count) if count is not None else cur["count"] + 1
        ev = _ll.confirmed_row(_ll.group_key(row), row.get("target", ""), class_key=key, count=n,
                               sessions=max(cur["sessions"], int(sessions)), now=datetime.now(timezone.utc))
        pub = _ledger().append([json.dumps(ev, ensure_ascii=False)],
                               message=f"auto-improvement class confirmed {key}"[:160])
        if not pub.get("ok"):
            return {"ok": False, "error": f"confirmation not published (spooled): {pub.get('error')}", "publish": pub}
        try:
            refresh()
        except Exception as exc:  # noqa: BLE001 - lazy rebuild remains the fallback
            logging.getLogger(__name__).warning("upsert_class_row: eager refresh skipped (%s)", exc)
        return {"ok": True, "action": "updated", "count": n, "publish": pub}
    n = int(count) if count is not None else 1
    r = log_entry(scope="scoped", kind=kind, target=target, description=description, agent=agent,
                  status=status, source_ref=source_ref, resolve_when=f"gate_quiet:{key}:7d",
                  extra={"class_key": key, "count": n, "sessions": int(sessions), "last_seen": now})
    if not r.get("ok"):
        return r
    return {"ok": True, "action": "created", "count": n, "publish": r.get("publish") or {}}


def refresh(force: bool = False, worktree_path: str | None = None) -> dict:
    """Re-populate the cache from the ndjson. Idempotent (source_sha guard).

    `worktree_path`: read the SOURCE ndjson from the CALLER's worktree
    instead of the MCP server's primary-tree startup CWD — see
    `_ledger_path_for`. Omit when calling from the primary tree. The
    response always includes `resolved_ledger_path` so which file was
    actually hashed/read is never invisible (the fix's transparency leg —
    the false-'in-sync' bug this closes was dangerous BECAUSE the answer
    looked plausible with no way to tell it was about the wrong tree)."""
    ledger_path = _ledger_path_for(worktree_path)
    sha_now = _source_sha(ledger_path)
    conn = _connect(worktree_path)
    _init_schema(conn)
    if not force:
        cur = conn.execute("SELECT value FROM cache_meta WHERE key='source_sha'")
        row = cur.fetchone()
        if row and row["value"] == sha_now:
            conn.close()
            return {
                "ok": True,
                "status": "in-sync",
                "source_sha": sha_now,
                "rows_written": 0,
                "resolved_ledger_path": str(ledger_path),
            }
    conn.execute("DELETE FROM auto_improvement")
    rows: list[tuple] = []
    text, store_error = merged_text(ledger_path)
    if text:
        now = _now_iso()
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                continue  # skip malformed lines; the keeper surfaces them separately
            rows.append((
                e.get("ts", ""),
                e.get("agent"),
                e.get("scope", ""),
                e.get("kind", ""),
                e.get("target", ""),
                e.get("description", ""),
                e.get("status", ""),
                e.get("source_ref"),
                now,
                json.dumps(e["trial"], ensure_ascii=False) if e.get("trial") is not None else None,
                json.dumps(e["source"], ensure_ascii=False) if e.get("source") is not None else None,
            ))
    if rows:
        conn.executemany(
            "INSERT INTO auto_improvement(ts,agent,scope,kind,target,description,status,source_ref,cached_at,trial,source) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            rows,
        )
    conn.execute(
        "INSERT OR REPLACE INTO cache_meta(key,value) VALUES (?,?)",
        ("source_sha", sha_now),
    )
    conn.execute(
        "INSERT OR REPLACE INTO cache_meta(key,value) VALUES (?,?)",
        ("populated_at", _now_iso()),
    )
    conn.commit()
    conn.close()
    return {
        "ok": True,
        "status": "rebuilt",
        "source_sha": sha_now,
        "rows_written": len(rows),
        "resolved_ledger_path": str(ledger_path),
        "store_error": store_error,
    }


def query(
    *,
    target: str | None = None,
    agent: str | None = None,
    kind: str | None = None,
    status: str | None = None,
    open_only: bool = False,
    limit: int = 200,
    skip_reconcile: bool = False,
    worktree_path: str | None = None,
    include_expired: bool = False,
    now: datetime | None = None,
) -> list[dict]:
    """Consult the cache before editing a doc/agent.

    `target` accepts an exact path OR a substring (e.g.
    `.claude/agents/backend-engineer.md` for agent-specific surfaces,
    `KB § PATTERNS/` for all KB-pattern surfaces). `open_only=True`
    returns only entries that STILL NEED WORK — excludes the terminal
    statuses (`closed` ∪ `s4-keeper`; a keeper-guarded drift is done).
    Lazy rebuild on source_sha mismatch — `worktree_path` scopes that
    staleness check to the CALLER's own worktree copy of the ndjson
    instead of the primary's (see `refresh` / `_ledger_path_for`); omit
    when calling from the primary tree.

    **Auto-reconcile-filter (heal-on-contact at the READ path).** When
    `open_only=True`, the result EXCLUDES any entry whose `resolve_when`
    predicate already passes against the live tree — i.e. landed-but-not-yet-
    closed drift is never surfaced as open. This is the structural guarantee
    that a fresh environment cannot re-detect already-done work: it does not
    depend on anyone REMEMBERING to run `reconcile` first (the ledger row may
    still read `s2-memory` in git until an explicit `reconcile(dry_run=False)`
    + commit, but the surface is correct on every read). Set
    `skip_reconcile=True` to get the raw not-closed set (the ledger's literal
    state — used by the reconcile apply path + tests). Graceful: a reconcile
    failure logs a warning and falls back to the unfiltered set.

    **Learning lifecycle (open_only).** Each returned row carries `confidence`,
    `last_confirmed`, `confirmations`, `lifecycle` (live|expired|exempt) and
    `group_key`, derived from real recurrences (`_learning_lifecycle`). The
    result is ranked by confidence (then recency), an s1 row whose recurrence
    group is `expired` is excluded (`include_expired=True` keeps it), and
    duplicate rows of one recurrence group collapse to the latest row (which
    carries the group's `confirmations`)."""
    ledger_path = _ledger_path_for(worktree_path)
    sha_now = _source_sha(ledger_path)
    if not _cache_file(worktree_path).exists():
        refresh(worktree_path=worktree_path)
    conn = _connect(worktree_path)
    _init_schema(conn)
    cur = conn.execute("SELECT value FROM cache_meta WHERE key='source_sha'")
    row = cur.fetchone()
    if not row or row["value"] != sha_now:
        conn.close()
        refresh(worktree_path=worktree_path)
        conn = _connect(worktree_path)
        _init_schema(conn)
    sql = "SELECT * FROM auto_improvement WHERE 1=1"
    params: list = []
    if target:
        sql += " AND target LIKE ?"
        params.append(f"%{target}%")
    if agent:
        sql += " AND agent = ?"
        params.append(agent)
    if kind:
        sql += " AND kind = ?"
        params.append(kind)
    if status:
        sql += " AND status = ?"
        params.append(status)
    if open_only:
        # "open" = still needs work = NOT terminal. Terminal = `closed` ∪
        # `s4-keeper` (a keeper now permanently guards the drift — the strongest
        # codification, no further work). Mirrors reconcile's TERMINAL_STATUSES so
        # the read surface and the reconciler agree on what "done" means; aligns
        # the impl with the long-documented intent (kb_recurrence_radar:
        # "open_only: read only s1/s2/s3 entries; s4-keeper + closed excluded").
        _terminal = sorted(TERMINAL_STATUSES)
        sql += f" AND status NOT IN ({','.join('?' for _ in _terminal)})"
        params.extend(_terminal)
    # open_only: the work-predicate filters in Python, so LIMIT applies after it.
    sql += " ORDER BY ts DESC" + ("" if open_only else " LIMIT ?")
    if not open_only:
        params.append(limit)
    cur = conn.execute(sql, params)
    out = [dict(r) for r in cur.fetchall()]
    if open_only:
        verdicted = {r[0] for r in conn.execute(
            "SELECT source_ref FROM auto_improvement WHERE kind='trial-verdict'")}
        out = [r for r in out if is_workable(r, verdicted_refs=verdicted)]
    conn.close()
    for r in out:
        for col in ("trial", "source"):
            if isinstance(r.get(col), str):
                try:
                    r[col] = json.loads(r[col])
                except json.JSONDecodeError:
                    pass  # leave the raw text; never drop the row
    if open_only and not skip_reconcile and out:
        # Heal-on-contact: drop entries whose resolve_when already passes, so a
        # landed fix is never re-surfaced as open even before the ledger row is
        # closed. Best-effort — reconcile reads the tree only (no mutation here).
        try:
            rec = reconcile(dry_run=True)
            resolved = {(r["ts"], r["target"]) for r in rec.get("reconciled", [])}
            if resolved:
                out = [r for r in out if (r.get("ts"), r.get("target")) not in resolved]
        except Exception as e:  # noqa: BLE001 — never let the filter break the query
            logging.getLogger(__name__).warning(
                "auto_improvement.query open_only reconcile-filter skipped: %s", e
            )
    if open_only:
        out = _apply_lifecycle(out, ledger_path, include_expired=include_expired,
                               now=now or datetime.now(timezone.utc))[:limit]
    return out


def _apply_lifecycle(rows: list[dict], ledger_path: Path, *, include_expired: bool,
                     now: datetime) -> list[dict]:
    """Annotate open rows with confidence, drop expired s1 rows, fold duplicate
    recurrence rows to the latest, rank by confidence desc then ts desc."""
    text, _err = merged_text(ledger_path)
    entries = _parse_lines(text)
    groups = _ll.fold(entries, now)
    full = {_entry_key(e): e for e in entries}  # cache rows lack class_key/resolve_when
    kept: list[dict] = []
    latest: dict[str, dict] = {}
    for r in rows:
        st = _ll.row_state(full.get(_entry_key(r), r), groups)
        if st is None:
            kept.append(r)
            continue
        if st["lifecycle"] == "expired" and r.get("status") == "s1-emergent" and not include_expired:
            continue
        r.update(st)
        gk = st["group_key"]
        if r.get("status") == "s1-emergent":
            cur = latest.get(gk)
            if cur is None or r.get("ts", "") > cur.get("ts", ""):
                latest[gk] = r
        else:
            kept.append(r)
    kept.extend(latest.values())
    kept.sort(key=lambda r: (r.get("confidence") is not None, r.get("confidence") or 0.0, r.get("ts", "")),
              reverse=True)
    return kept


def list_targets() -> list[str]:
    """Distinct targets seen in the cache (rebuilds if missing)."""
    if not CACHE_PATH.exists():
        refresh()
    conn = _connect()
    _init_schema(conn)
    cur = conn.execute(
        "SELECT DISTINCT target FROM auto_improvement ORDER BY target"
    )
    out = [r["target"] for r in cur.fetchall()]
    conn.close()
    return out


# ── Reconciliation: self-close landed drift (heal-on-contact) ────────────────
# The problem this solves. The ledger is APPEND-ONLY. When a drift's fix lands,
# the resolving session typically APPENDS a fresh `closed`/`s4-keeper` row
# (a new ts+target+description) instead of promoting the ORIGINAL — so the
# original `s2-memory` row never dies and re-surfaces as "hot drift" every
# session (observed 2026-06-01: 4 entries resolved at 00:39 via appended rows,
# still surfaced by the 00:53 cache). `promote()` keys on the exact triple, which
# the resolving agent rarely has handy. Reconcile fixes this STRUCTURALLY: each
# entry carries a declarative `resolve_when` predicate; reconcile evaluates it
# against the live tree and auto-advances the ORIGINAL row's status. Run it
# heal-on-contact at every hot-drift surface (the /contextualize protocol).

# Statuses that are terminal — reconcile never re-touches them, and they never
# count as "open drift" for the resolution-handle discipline.
TERMINAL_STATUSES = frozenset({"s4-keeper", "closed"})

# Text-file suffixes reconcile's grep predicates scan (skips binaries).
_GREP_SUFFIXES = frozenset({".md", ".py", ".txt", ".json", ".yml", ".yaml", ".ndjson", ".toml", ".cfg", ".sh", ".ts", ".tsx"})
# Directories never walked (vendored / derived — false-positive sources).
_GREP_SKIP_DIRS = frozenset({".git", "node_modules", ".venv", "__pycache__", ".claude", "dist", "build", ".mypy_cache", ".pytest_cache"})


def _entry_key(e: dict) -> tuple[str, str, str]:
    """Composite identity used everywhere the ndjson is rewritten by-entry."""
    return (e.get("ts", ""), e.get("target", ""), e.get("description", ""))


def _load_entries() -> list[dict]:
    """Parse the (dual-read) ledger into valid entry dicts (malformed lines skipped)."""
    text, _err = merged_text()
    return _parse_lines(text)


def _parse_lines(text: str) -> list[dict]:
    out: list[dict] = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


# NOC-REMEDIATE[eoa-inplace-ledger]: _rewrite_ledger still edits rows in place for STATUS changes (reconcile
# closure + codification promote). Class-row confirmation (count/last_seen) is already an appended event; moving
# status to events means every status reader (query, radar, stale_s1_rows, reconcile) must fold a status stream, a
# multi-reader migration that is its own project. — 2026-12-02
def _rewrite_ledger(mutate) -> int:
    """By-entry rewrite of the ledger. `mutate(entry)` returns the (possibly
    modified) entry dict; an entry is counted changed when its dict differs.
    Malformed lines are preserved verbatim — never lost.

    Single source of truth for every status-mutating rewrite (reconcile +
    `codification_radar.promote` both route through this — DRY on the
    rewrite + malformed-preservation invariants).

    Since 2026-09-24 the rewrite is a `_ledger_store` ``update``: the transform
    runs against the fresh origin/ledgers tip (re-run on every race retry),
    merged with the dev copy first, so a row a stale peer appended to dev is
    promoted too and the branch ends up the superset.
    """
    dev = LEDGER_PATH.read_text(encoding="utf-8") if LEDGER_PATH.exists() else ""
    counter = {"changed": 0}

    def _transform(branch_text: str) -> str:
        base = merge_ndjson_text(dev, branch_text, key=_merge_key)
        new_lines: list[str] = []
        changed = 0
        for raw in base.splitlines():
            line = raw.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                new_lines.append(raw)  # preserve malformed verbatim
                continue
            before = json.dumps(entry, ensure_ascii=False, sort_keys=True)
            updated = mutate(dict(entry))
            after = json.dumps(updated, ensure_ascii=False, sort_keys=True)
            if after != before:
                changed += 1
                new_lines.append(json.dumps(updated, ensure_ascii=False))
            else:
                new_lines.append(raw)  # unchanged → preserve verbatim (no cosmetic churn)
        counter["changed"] = changed
        if not changed:
            return branch_text
        return "\n".join(new_lines) + ("\n" if new_lines else "")

    result = _ledger().update(_transform, message="auto-improvement status rewrite")
    if not result.get("ok"):
        raise RuntimeError(f"auto-improvement rewrite not published: {result.get('error')}")
    return counter["changed"]


def _grep_file_count(term: str, root: Path) -> int:
    """Number of distinct files under `root` containing `term`. `root` may be a
    file (checks that one) or a directory (rglob over text suffixes, skipping
    vendored/derived dirs)."""
    if not term:
        return 0
    if root.is_file():
        try:
            return 1 if term in root.read_text(encoding="utf-8", errors="ignore") else 0
        except OSError:
            return 0
    if not root.is_dir():
        return 0
    count = 0
    for p in root.rglob("*"):
        if not p.is_file() or p.suffix not in _GREP_SUFFIXES:
            continue
        if any(part in _GREP_SKIP_DIRS for part in p.parts):
            continue
        try:
            if term in p.read_text(encoding="utf-8", errors="ignore"):
                count += 1
        except OSError:
            continue
    return count


def _eval_predicate(pred: str, all_entries: list[dict], this_entry: dict, repo_root: Path) -> tuple[bool, str]:
    """Evaluate ONE resolution predicate against the live tree.

    Grammar (a satisfied predicate ⇒ this drift is resolved):
      · `keeper:<name>`                  keeper `def <name>(` exists in compliance.py
      · `path_exists:<relpath>`          file/dir exists under repo root
      · `grep_present:<term>@<path>`     ≥1 file under <path> contains <term>
      · `grep_max:<n>:<term>@<path>`     ≤ n files under <path> contain <term>
      · `superseded_by:<target_substr>`  a LATER entry (ts >) at a terminal status
                                          (s4-keeper|closed) has target ⊇ substr
      · `finance_param_fresh:<key>`      the tax-parameter registry no longer flags <key> as
                                          stale today (re-verified, or a successor row exists)
      · `llm_prompt_registry_clean:<relpath>` the file no longer exists or has no LLM call site outside
                                          the prompt registry (check_llm_prompt_from_registry)
      · `gate_quiet:<class>:<N>d`        no refusal of that class (gate_alignment.refusal_class) for N days
      · `inline_reason_recorded:<branch>` that branch's latest pointer carries a valid
                                          inline_reason + inline_note (orchestrator inline cutoff)

    Returns `(satisfied, human_detail)`. Unknown grammar ⇒ `(False, "unknown ...")`
    (loud, never silently True). KB § PATTERNS/common/scoped-auto-improvement.md.
    """
    pred = pred.strip()
    if pred.startswith("keeper:"):
        name = pred[len("keeper:"):].strip()
        comp = repo_root / "mcp" / "noctusai" / "tools" / "noctus" / "dev" / "compliance.py"
        ok = comp.is_file() and f"def {name}(" in comp.read_text(encoding="utf-8", errors="ignore")
        return ok, f"keeper {name} {'exists' if ok else 'absent'}"
    if pred.startswith("path_exists:"):
        rel = pred[len("path_exists:"):].strip()
        ok = (repo_root / rel).exists()
        return ok, f"path {rel} {'exists' if ok else 'missing'}"
    if pred.startswith("grep_present:"):
        body = pred[len("grep_present:"):]
        term, _, path = body.partition("@")
        n = _grep_file_count(term.strip(), repo_root / path.strip()) if path else 0
        return n >= 1, f"grep_present '{term.strip()}' in {path.strip()}: {n} file(s)"
    if pred.startswith("grep_max:"):
        body = pred[len("grep_max:"):]
        n_str, _, rest = body.partition(":")
        term, _, path = rest.partition("@")
        try:
            cap = int(n_str.strip())
        except ValueError:
            return False, f"grep_max: bad threshold {n_str!r}"
        n = _grep_file_count(term.strip(), repo_root / path.strip()) if path else 0
        return n <= cap, f"grep_max '{term.strip()}' in {path.strip()}: {n} ≤ {cap}? "
    if pred.startswith("superseded_by:"):
        substr = pred[len("superseded_by:"):].strip()
        my_ts = this_entry.get("ts", "")
        for e in all_entries:
            if (e.get("status") in TERMINAL_STATUSES
                    and e.get("ts", "") > my_ts
                    and substr in e.get("target", "")):
                return True, f"superseded by terminal entry target⊇'{substr}'"
        return False, f"no terminal superseding entry for '{substr}'"
    if pred.startswith("finance_param_fresh:"):
        key = pred[len("finance_param_fresh:"):].strip()
        try:
            from tools.noctus.dev import finance_params_staleness as fps
            rep = fps.report(root=repo_root)
        except Exception as exc:  # noqa: BLE001 - loud, never silently True
            return False, f"finance_param_fresh: registry unreadable ({exc})"
        if not rep.get("ok"):
            return False, f"finance_param_fresh: registry unreadable ({rep.get('error')})"
        stale = any(r["key"] == key for rows in rep["grouped"].values() for r in rows)
        return (not stale), f"finance param {key} {'still stale' if stale else 'fresh'}"
    if pred.startswith("gate_quiet:"):
        key, _, window = pred[len("gate_quiet:"):].strip().rpartition(":")
        m = re.fullmatch(r"(\d+)d", window)
        if not key or not m:
            return False, f"gate_quiet: bad grammar {pred!r} (want gate_quiet:<class>:<N>d)"
        try:
            from tools.noctus.dev import gate_alignment as ga
            days = int(m.group(1))
            eff = _ll.class_state(this_entry, all_entries) if this_entry.get("class_key") else this_entry
            last = ga._parse_ts(eff.get("last_seen") or this_entry.get("ts"))
            fresh_row = last is not None and (datetime.now(timezone.utc) - last).days < days
            quiet = ga.gate_quiet(key, days) and not fresh_row
        except Exception as exc:  # noqa: BLE001 - loud, never silently True
            return False, f"gate_quiet: event log unreadable ({exc})"
        return quiet, f"class {key} {'quiet' if quiet else 'still refusing'} for {days}d"
    if pred.startswith("inline_reason_recorded:"):
        branch = pred[len("inline_reason_recorded:"):].strip()
        try:
            from tools.noctus.dev import branch_pointer as bp
            from tools.noctus.dev import orchestrator_inline_cutoff as oic
            row = bp._latest_per_branch(bp._read_local_ledger()).get(branch) or {}
        except Exception as exc:  # noqa: BLE001 - loud, never silently True
            return False, f"inline_reason_recorded: pointer ledger unreadable ({exc})"
        ok = bool(row) and oic.validate_reason(row.get("inline_reason"), row.get("inline_note")) is None
        return ok, f"inline_reason {'recorded' if ok else 'still missing'} on {branch}"
    if pred.startswith("llm_prompt_registry_clean:"):
        rel = pred[len("llm_prompt_registry_clean:"):].strip()
        try:
            from tools.noctus.dev import llm_prompt_registry_scan as lps
            ok = lps.file_clean(repo_root, rel)
        except Exception as exc:  # noqa: BLE001 - loud, never silently True
            return False, f"llm_prompt_registry_clean: scan failed ({exc})"
        return ok, f"{rel} {'has no LLM site outside the registry' if ok else 'still has LLM sites not fed by the registry'}"
    if pred.startswith(MANUAL_PREFIX):
        return False, f"manual closure ({pred[len(MANUAL_PREFIX):].strip()}) — closes only by explicit promote/close"
    return False, f"unknown predicate grammar: {pred!r}"


def _parse_ts(ts: str) -> datetime | None:
    try:
        d = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def stale_s1_rows(
    entries: list[dict],
    *,
    now: datetime | None = None,
    clustered_keys: set | None = None,
    days: int = STALE_S1_DAYS,
) -> list[dict]:
    """Open `s1-emergent` rows older than ``days`` (strictly) that sit in no
    radar cluster — the "promote, close or keep — decide" queue. Derived on
    read, never persisted, never a gate failure. ``clustered_keys`` is a set of
    ``_entry_key`` tuples the radar placed in a cluster (None = radar not
    consulted: age-only candidates)."""
    now = now or datetime.now(timezone.utc)
    out: list[dict] = []
    groups = _ll.fold(entries, now)
    for e in entries:
        if e.get("status") != "s1-emergent" or not is_workable(e, include_trial_heads=False):
            continue
        st = _ll.row_state(e, groups)
        if st and st["lifecycle"] == "expired":
            continue  # already has an exit — not part of the "decide" queue
        d = _parse_ts(e.get("ts", ""))
        if d is None or (now - d).days <= days:
            continue
        if clustered_keys and _entry_key(e) in clustered_keys:
            continue
        out.append({"ts": e.get("ts"), "target": e.get("target"), "agent": e.get("agent"),
                    "age_days": (now - d).days, "decide": "promote, close or keep"})
    return out


def _radar_keys() -> set | None:
    """Entry keys the codification radar currently clusters (None = radar
    unavailable). Costs embeddings — only called on explicit request."""
    try:
        from tools.noctus.dev import codification_radar as cr  # noqa: PLC0415
        res = cr.cluster()
    except Exception:  # noqa: BLE001 — advisory
        return None
    if not res.get("ok"):
        return None
    return {_entry_key(m) for c in res.get("clusters", []) for m in c.get("entries", [])}


def summary(*, now: datetime | None = None, use_radar: bool = False) -> dict:
    """Ledger health counts for harness_status / the query surface:
    by-status, open, open-without-resolve_when, and `stale_s1`."""
    entries = _load_entries()
    open_rows = [e for e in entries
                 if e.get("status") not in TERMINAL_STATUSES and is_workable(e, include_trial_heads=False)]
    keys = _radar_keys() if use_radar else None
    stale = stale_s1_rows(entries, now=now, clustered_keys=keys)
    by_status: dict[str, int] = {}
    for e in entries:
        by_status[e.get("status", "?")] = by_status.get(e.get("status", "?"), 0) + 1
    groups = _ll.fold(entries, now or datetime.now(timezone.utc))
    open_rows = [e for e in open_rows
                 if not ((_ll.row_state(e, groups) or {}).get("lifecycle") == "expired"
                         and e.get("status") == "s1-emergent")]
    return {
        "total": len(entries),
        "by_status": by_status,
        "open": len(open_rows),
        "open_without_resolve_when": sum(1 for e in open_rows if not e.get("resolve_when")),
        "stale_s1": len(stale),
        "stale_s1_radar_checked": keys is not None,
        "lifecycle": lifecycle_counts(entries, now=now),
    }


def lifecycle_counts(entries: list[dict] | None = None, *, now: datetime | None = None) -> dict:
    """Telemetry: live/expired/exempt groups, decayed + would-expire counts and
    the standing expired/revived EVENT totals (for harness-status and /gc)."""
    entries = _load_entries() if entries is None else entries
    now = now or datetime.now(timezone.utc)
    plan = _ll.sweep_plan(entries, now)
    ev = {"expired": 0, "revived": 0, "confirmed": 0}
    for e in entries:
        if e.get("kind") == _ll.LIFECYCLE_KIND:
            n = (e.get("learning_event") or {}).get("event")
            if n in ev:
                ev[n] += 1
    return {"live_groups": plan["live"], "exempt_groups": plan["exempt"],
            "expired_groups": plan["expired_standing"], "decayed_groups": plan["decayed"],
            "pending_expire": len(plan["expire"]), "pending_revive": len(plan["revive"]),
            "events": ev}


def sweep_learnings(*, confirm: bool = False, now: datetime | None = None) -> dict:
    """Confidence-lifecycle sweep. DRY-RUN unless ``confirm``: appends one
    `expired` event (with reason) per recurrence group below the confidence
    floor / past the age limit, and one `revived` event per expired group that
    has recurred since. Learning rows are NEVER edited or deleted.

    Returns `{ok, dry_run, expired, revived, decayed, live, ...}` — the counts
    are the telemetry; `would_expire` lists the first 10 groups."""
    now = now or datetime.now(timezone.utc)
    entries = _load_entries()
    plan = _ll.sweep_plan(entries, now)
    by_reason: dict[str, int] = {}
    for _gk, g in plan["expire"]:
        by_reason[g["expire_reason"]] = by_reason.get(g["expire_reason"], 0) + 1
    rows = [_ll.event_row(_ll.EVENT_EXPIRED, gk, g, g["expire_reason"], now) for gk, g in plan["expire"]]
    rows += [_ll.event_row(_ll.EVENT_REVIVED, gk, g, "recurrence_after_expiry", now) for gk, g in plan["revive"]]
    out = {
        "ok": True, "dry_run": not confirm,
        "expired": len(plan["expire"]), "revived": len(plan["revive"]),
        "expired_by_reason": by_reason, "decayed": plan["decayed"], "live": plan["live"],
        "exempt": plan["exempt"], "already_expired": plan["expired_standing"],
        "rows_to_append": len(rows),
        "would_expire": [{"target": g["target"], "confidence": g["confidence"],
                          "last_confirmed": g["last_confirmed"].isoformat(), "reason": g["expire_reason"]}
                         for _gk, g in plan["expire"][:10]],
    }
    if not confirm or not rows:
        return out
    pub = _ledger().append([json.dumps(r, ensure_ascii=False) for r in rows],
                           message=f"auto-improvement learning sweep: {len(plan['expire'])} expired, "
                                   f"{len(plan['revive'])} revived"[:160])
    out["publish"] = pub
    if not pub.get("ok"):
        out["ok"] = False
        out["error"] = f"sweep rows not published (spooled for the next flush): {pub.get('error')}"
        return out
    try:
        refresh()
    except Exception as exc:  # noqa: BLE001 — lazy rebuild remains the fallback
        logging.getLogger(__name__).warning("sweep_learnings: eager refresh skipped (%s)", exc)
    return out


def revive_learning(*, group_key: str, reason: str, confirm: bool = False,
                    now: datetime | None = None) -> dict:
    """Manual reversal path: append a `revived` event for an expired group
    (reason required). Recurrence revives automatically; this is for a human
    who judges the learning still valid."""
    if not reason or len(reason.strip()) < 10:
        return {"ok": False, "refused": "reason_required", "error": "revive needs a reason of 10+ chars"}
    now = now or datetime.now(timezone.utc)
    groups = _ll.fold(_load_entries(), now)
    g = groups.get(group_key)
    if g is None:
        return {"ok": False, "error": f"unknown group_key {group_key!r}"}
    if g["state"] != "expired":
        return {"ok": False, "error": f"group is {g['state']}, not expired — nothing to revive"}
    row = _ll.event_row(_ll.EVENT_REVIVED, group_key, g, f"manual: {reason.strip()}", now)
    if not confirm:
        return {"ok": True, "dry_run": True, "would_append": row}
    pub = _ledger().append([json.dumps(row, ensure_ascii=False)], message=f"auto-improvement revive {group_key}")
    if pub.get("ok"):
        try:
            refresh()
        except Exception as exc:  # noqa: BLE001
            logging.getLogger(__name__).warning("revive_learning: eager refresh skipped (%s)", exc)
    return {"ok": bool(pub.get("ok")), "dry_run": False, "publish": pub, "entry": row}


def reconcile(dry_run: bool = True, repo_root: Path | None = None, *,
              now: datetime | None = None, use_radar: bool = False,
              clustered_keys: set | None = None) -> dict:
    """Heal-on-contact: auto-advance every OPEN entry whose `resolve_when`
    predicate(s) are now satisfied by the live tree.

    An entry resolves when ALL its `resolve_when` predicates pass (AND); status
    advances to `resolve_to` (default `closed`) and the entry is stamped with
    `resolved_ts` + `resolved_by` (the satisfied predicates) for audit. Entries
    already terminal (s4-keeper|closed) are skipped.

    Returns `{ok, dry_run, reconciled:[{ts,target,from,to,by}], still_open:[...],
    unhandled:[{ts,target,status}], counts}`. `unhandled` = open entries WITH NO
    `resolve_when` (they cannot self-close — the resolution-handle keeper flags
    the s2-memory ones). Idempotent: a second run reconciles nothing new.

    Also reports `stale_s1` (aging, advisory — never fails a gate): open s1 rows
    older than 14 days in no radar cluster. By default the radar is NOT consulted
    (it costs embeddings) so the list is age-only candidates; pass
    `use_radar=True` (or `clustered_keys`) to exclude clustered rows.
    """
    root = repo_root or REPO_ROOT
    entries = _load_entries()
    if clustered_keys is None and use_radar:
        clustered_keys = _radar_keys()
    stale_s1 = stale_s1_rows(entries, now=now, clustered_keys=clustered_keys)
    resolutions: dict[tuple, tuple[str, list[str]]] = {}
    reconciled: list[dict] = []
    still_open: list[dict] = []
    unhandled: list[dict] = []
    now = _now_iso()

    for e in entries:
        if e.get("status") in TERMINAL_STATUSES or not is_workable(e, include_trial_heads=False):
            continue  # trials close by verdict, never by a resolve_when predicate
        rw = e.get("resolve_when")
        if not rw:
            unhandled.append({"ts": e.get("ts"), "target": e.get("target"), "status": e.get("status")})
            continue
        preds = [rw] if isinstance(rw, str) else list(rw)
        verdicts = [(p, *_eval_predicate(p, entries, e, root)) for p in preds]
        if all(v[1] for v in verdicts):
            new_status = e.get("resolve_to") or "closed"
            # Idempotency guard: if the entry is ALREADY at its resolve_to, there
            # is nothing to advance — skip (else a non-terminal resolve_to like
            # `s3-codified` would re-stamp resolved_ts on every run → ndjson churn).
            if e.get("status") == new_status:
                continue
            satisfied = [v[0] for v in verdicts]
            resolutions[_entry_key(e)] = (new_status, satisfied)
            reconciled.append({
                "ts": e.get("ts"), "target": e.get("target"),
                "from": e.get("status"), "to": new_status, "by": satisfied,
            })
        else:
            still_open.append({
                "ts": e.get("ts"), "target": e.get("target"), "status": e.get("status"),
                "unmet": [v[2] for v in verdicts if not v[1]],
            })

    if not dry_run and resolutions:
        def _mutate(entry: dict) -> dict:
            res = resolutions.get(_entry_key(entry))
            if res is not None and entry.get("status") not in TERMINAL_STATUSES:
                new_status, satisfied = res
                entry["status"] = new_status
                entry["resolved_ts"] = now
                entry["resolved_by"] = satisfied
            return entry
        _rewrite_ledger(_mutate)
        refresh(force=True)  # keep the cache in lockstep with the ledger

    return {
        "ok": True,
        "dry_run": dry_run,
        "reconciled": reconciled,
        "still_open": still_open,
        "unhandled": unhandled,
        "stale_s1": stale_s1,
        "stale_s1_count": len(stale_s1),  # kept out of `counts` (exact-shape consumers)
        "counts": {
            "reconciled": len(reconciled),
            "still_open": len(still_open),
            "unhandled": len(unhandled),
        },
    }


def propose_resolve_when(*, apply: bool = False, repo_root: Path | None = None) -> dict:
    """One-off backfill: propose `resolve_when` for OPEN rows that have none,
    from signals already in the ledger/tree. DRY-RUN by default (the tech-lead
    runs it with ``apply=True``). Never overwrites an existing resolve_when.

    Signals:
      · `superseded_by:<target>` — a LATER terminal row has the same target.
      · `path_exists:<target>`   — target is a repo-relative path that does NOT
        exist yet and the description says it is missing/absent (closes when it
        is created).
    Rows with no signal are counted under `no_signal` (need a human `manual:`).
    """
    import re  # noqa: PLC0415
    root = repo_root or REPO_ROOT
    entries = _load_entries()
    missing_re = re.compile(r"\b(missing|absent|does not exist|doesn't exist|not found|no such)\b", re.I)
    proposals: dict[tuple, str] = {}
    out: list[dict] = []
    no_signal = 0
    for e in entries:
        if (e.get("status") in TERMINAL_STATUSES or e.get("resolve_when")
                or not is_workable(e, include_trial_heads=False)):
            continue
        tgt = e.get("target", "")
        pred = None
        if tgt and tgt != "*" and any(
                x.get("status") in TERMINAL_STATUSES and x.get("ts", "") > e.get("ts", "")
                and tgt in x.get("target", "") for x in entries):
            pred = f"superseded_by:{tgt}"
        elif (tgt and "/" in tgt and " " not in tgt and not tgt.startswith(("KB", "/"))
              and not (root / tgt).exists() and missing_re.search(e.get("description", ""))):
            pred = f"path_exists:{tgt}"
        if pred is None:
            no_signal += 1
            continue
        proposals[_entry_key(e)] = pred
        out.append({"ts": e.get("ts"), "target": tgt, "resolve_when": pred})
    applied = 0
    if apply and proposals:
        def _mutate(entry: dict) -> dict:
            p = proposals.get(_entry_key(entry))
            if p and not entry.get("resolve_when"):
                entry["resolve_when"] = p
            return entry
        applied = _rewrite_ledger(_mutate)
        refresh(force=True)
    return {"ok": True, "dry_run": not apply, "proposals": out, "no_signal": no_signal, "applied": applied}


# ── MCP registration (3 tools) ───────────────────────────────────────────────
def register(server) -> None:
    @server.tool(
        name="noctus.dev.auto_improvement_log",
        description=(
            "Append a scoped-auto-improvement entry to the durable ledger "
            "(`project-history/auto-improvement.ndjson`). `scope` ∈ "
            "{'scoped','broad'} · `kind` ∈ {'drift','improvement'} · "
            "`status` ∈ {'s1-emergent','s2-memory','s3-kb','s4-keeper','closed'}. "
            "kind='drift' REQUIRES resolve_when (escape: 'manual:<reason>'); "
            "also accepts kind 'phase-learning'/'finding' with optional "
            "source={tool, ref}. "
            "`target` is the doc/agent/file the surface is ABOUT (path or "
            "'*' for cross-cutting). The tech-lead's typical call after "
            "reading an engineer's `drift-found:` / `scoped-improvement:` "
            "footer; can also be called directly by the tech-lead. "
            "KB § PATTERNS/scoped-auto-improvement.md."
        ),
    )
    def _log(
        scope: str,
        kind: str,
        target: str,
        description: str,
        agent: str | None = None,
        status: str = "s1-emergent",
        source_ref: str | None = None,
        resolve_when: str | list[str] | None = None,
        resolve_to: str | None = None,
        source: dict | None = None,
    ) -> dict:
        return log_entry(
            scope=scope, kind=kind, target=target, description=description,
            agent=agent, status=status, source_ref=source_ref,
            resolve_when=resolve_when, resolve_to=resolve_to, source=source,
        )

    @server.tool(
        name="noctus.dev.auto_improvement_query",
        description=(
            "Consult the auto-improvement cache before editing a doc/agent. "
            "Filter by target (path substring), agent, kind, status, or "
            "open_only=True (returns only still-needs-work entries — excludes "
            "the terminal statuses 'closed' + 's4-keeper'). Most-recent-first. "
            "The **consult-before-editing** discipline — sibling of "
            "keeper-check-before-doc'ing. Lazy-rebuilds on source_sha "
            "mismatch (the cache self-heals on use). With open_only=True the "
            "result AUTO-EXCLUDES entries whose `resolve_when` already passes "
            "(heal-on-contact — landed-but-unclosed drift never surfaces); pass "
            "skip_reconcile=True for the raw not-closed set. Pass "
            "worktree_path when called from inside a git worktree so the "
            "staleness check reads THAT worktree's ndjson, not the primary's "
            "(a stale-primary read can report a false 'in-sync')."
        ),
    )
    def _query(
        target: str | None = None,
        agent: str | None = None,
        kind: str | None = None,
        status: str | None = None,
        open_only: bool = False,
        limit: int = 200,
        skip_reconcile: bool = False,
        worktree_path: str | None = None,
    ) -> list[dict]:
        return query(
            target=target, agent=agent, kind=kind, status=status,
            open_only=open_only, limit=limit, skip_reconcile=skip_reconcile,
            worktree_path=worktree_path,
        )

    @server.tool(
        name="noctus.dev.auto_improvement_refresh",
        description=(
            "Re-populate the auto-improvement cache from the ndjson. "
            "Idempotent — source_sha guard short-circuits when in-sync; "
            "force=True rebuilds anyway. Auto-run by pre-commit on "
            "`project-history/auto-improvement.ndjson` change. Pass "
            "worktree_path when called from inside a git worktree so the "
            "ndjson is hashed/read from THAT worktree's copy, not the "
            "primary's (MCP stdio is fixed-CWD at the primary; omitting "
            "worktree_path silently reports staleness against the wrong "
            "tree — a false 'in-sync'). The CACHE itself is unaffected — it "
            "lives in the shared Tier-1 git-common-dir. Response always "
            "includes resolved_ledger_path so the answer is never silently "
            "about the wrong tree."
        ),
    )
    def _refresh(force: bool = False, worktree_path: str | None = None) -> dict:
        return refresh(force=force, worktree_path=worktree_path)

    @server.tool(
        name="noctus.dev.auto_improvement_reconcile",
        description=(
            "Heal-on-contact: auto-advance every OPEN auto-improvement entry "
            "whose `resolve_when` predicate(s) are now satisfied by the live "
            "tree — so a landed fix stops re-surfacing as 'hot drift'. "
            "dry_run=True (default) previews; pass dry_run=False to rewrite the "
            "ndjson (atomic) + refresh the cache. Predicate grammar: "
            "`keeper:<name>` · `path_exists:<relpath>` · "
            "`grep_present:<term>@<path>` · `grep_max:<n>:<term>@<path>` · "
            "`superseded_by:<target_substr>` · `finance_param_fresh:<key>`. Returns reconciled / still_open / "
            "unhandled (open entries with NO resolve_when — they cannot self-"
            "close). Run it at every hot-drift surface (the /contextualize "
            "protocol). KB § PATTERNS/common/scoped-auto-improvement.md."
        ),
    )
    def _reconcile(dry_run: bool = True) -> dict:
        return reconcile(dry_run=dry_run)

    @server.tool(
        name="noctus.dev.auto_improvement_sweep",
        description=(
            "Learning-lifecycle sweep of the auto-improvement ledger (the exit path for s1 "
            "learnings). Confidence is derived from real recurrences (never self-rated), decays "
            "0.02/week since last_confirmed; an unpromoted s1 group below the 0.35 floor or "
            "unconfirmed >90 days is EXPIRED by appending a `learning-event` row with a reason "
            "(nothing is deleted; query open_only hides it, include_expired=True shows it). A "
            "recurrence after expiry revives the group (the sweep appends the `revived` event). "
            "action='sweep' (default) is a DRY-RUN returning expired/revived/decayed/live counts; "
            "confirm=True appends. action='revive' group_key=<gk> reason=<10+ chars> confirm=True "
            "is the manual reversal. action='status' returns the telemetry only. "
            "KB § PATTERNS/common/methodology-codification-pipeline.md (Stage 2 lifecycle)."
        ),
    )
    def _sweep(action: str = "sweep", confirm: bool = False, group_key: str | None = None,
               reason: str | None = None) -> dict:
        if action == "status":
            return {"ok": True, **lifecycle_counts()}
        if action == "revive":
            return revive_learning(group_key=group_key or "", reason=reason or "", confirm=confirm)
        if action != "sweep":
            return {"ok": False, "error": "action must be sweep|revive|status"}
        return sweep_learnings(confirm=confirm)


__all__ = [
    "CACHE_PATH",
    "LEDGER_PATH",
    "SCOPES",
    "KINDS",
    "TRIAL_KINDS",
    "is_workable",
    "STATUSES",
    "TERMINAL_STATUSES",
    "log_entry",
    "refresh",
    "query",
    "list_targets",
    "reconcile",
    "stale_s1_rows",
    "summary",
    "propose_resolve_when",
    "sweep_learnings",
    "revive_learning",
    "lifecycle_counts",
    "LEARNING_KINDS",
    "register",
]
