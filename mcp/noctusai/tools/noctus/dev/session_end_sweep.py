"""session_end_sweep — manual session-close cleanup orchestration.

Why this exists
    The original diagnostic asked for an "auto-salvage at session close":
    sweep all worktrees, salvage-and-cleanup the integrated ones, append
    ledger entries. The harness does NOT expose a session-close hook, so
    we ship this as a USER-INVOKED orchestration that does the same
    sweep on-demand.

What it does
    1. Detect every `.claude/worktrees/<slug>/` on disk.
    2. For each: check if its branch is integrated into origin/dev (0
       commits ahead).
    3. For integrated worktrees: surface as safe-to-cleanup. Caller can
       run `noctus.dev.task_branch action=cleanup slug=<slug>` to remove.
    4. For non-integrated worktrees: surface with reason ("3 commits
       ahead — finish or salvage").
    5. Also detect orphan branches (no worktree, no project artifacts)
       via `orphan_branch_sweeper.scan`.
    6. Auto-heal stale branch-tree pointers: flip any `on_going` pointer
       whose branch is already integrated into origin/dev → `shipped`
       (the backstop for the "flip before merge" discipline; see
       `_autoheal_branch_pointers`).
    7. Combine the views + log a summary entry to
       `project-history/worktree-salvage.ndjson`.

Why not auto-delete
    Worktrees can carry uncommitted work even when their branch is
    integrated (architect made tweaks but didn't commit). Auto-delete
    would silently lose work. The tool SURFACES + suggests; the user
    confirms.

Composes with
    - `task_branch` (the actual cleanup primitive)
    - `orphan_branch_sweeper` (the local-branch view)
    - `mole` (custodial scanner)

KB § CONTEXT/PATTERNS/common/session-end-sweep.md.
"""
from __future__ import annotations

import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# Append-only, union-merge, cache-EXEMPT ledgers — the only paths safe to
# auto-commit + FF-push at session close (a push touching only these never
# triggers a cache/embedding refresh, so it can never spawn NEW churn).
_LEDGER_PATHS = [
    "project-history/vector-costs.ndjson",
    "project-history/auto-improvement.ndjson",
    "project-history/ledger.ndjson",
    "project-history/worktree-salvage.ndjson",
    "project-history/branch-tree.ndjson",
    # The branch-tree MIRROR was DELETED 2026-09-24 and nothing current writes
    # it (pointers go to origin/ledgers). Listed ONLY so a stale-code peer that
    # still recreates it in the primary checkout gets delivered, not left dirty.
    # Goes with this whole drain at S4 of
    # project-history/roadmaps/ledgers-off-dev-2026-09.md.
    "project-history/branch-tree.mirror.ndjson",
]


def _ledger_git_runner(cmd: list[str]) -> tuple[int, str, str]:
    """git runner for `commit_and_ff_push_ledger`. `cmd` already starts with
    'git' (the helper builds the full `git -C <root> …`). Runs with the embedding
    refresh SKIPPED, so the FF-push it issues canNOT trigger a refresh → canNOT
    append a fresh cost row → the delivery converges in ONE push (this is what
    makes 'session ends local==remote' hold).

    NOTE (2026-08-11): the companion `NOCTUS_SKIP_COSTLOG_COMMIT=1` was dropped
    here because the pre-push cost-log auto-commit it disabled no longer exists —
    cost rows spool untracked and are folded in at pre-commit, so a push can no
    longer spawn a ledger commit at all. Setting a flag nothing reads is dead
    routing. KB § PATTERNS/common/vector-cost-tracking.md § Fold-into-commit.
    """
    env = {**os.environ, "NOCTUS_SKIP_EMBED_REFRESH": "1"}
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60, env=env)
        return r.returncode, r.stdout, r.stderr
    except (subprocess.TimeoutExpired, FileNotFoundError) as e:
        return 1, "", str(e)


def deliver_trailing_ledgers(
    repo_root: Path,
    *,
    dev_branch: str = "dev",
    remote: str = "origin",
    _runner: Callable[[list[str]], tuple[int, str, str]] | None = None,
) -> dict[str, Any]:
    """Auto-deliver any trailing append-only ledger churn (the recurring
    `chore(cost-log)` commit + any dirty ledger row) from the PRIMARY dev checkout
    to `origin/dev`, so a session ends `local==remote` with nothing that looks
    like stale/pending work.

    Safe by construction: reuses `commit_and_ff_push_ledger` (fetch → divergence-
    guard that REFUSES if any NON-ledger commit is ahead → rebase → FF-push, never
    force), runs the push with refresh SKIPPED so it can't spawn new churn, and
    never raises. Returns a structured `{status, pushed, detail}`.
    """
    runner = _runner or _ledger_git_runner
    root = str(repo_root)
    dev_ref = f"{remote}/{dev_branch}"
    try:
        from ._ledger_push import commit_and_ff_push_ledger  # lazy — avoid import cycle
    except Exception as e:  # noqa: BLE001
        return {"status": "error", "pushed": False, "error": f"ledger-push helper unavailable: {e}"}

    # SAFETY: the push helper does `rebase origin/dev` + `push HEAD:dev`, so the
    # primary checkout MUST be on `dev` — otherwise we'd rebase/push the wrong
    # branch. If it isn't, skip cleanly (the churn ships on the next on-dev sweep).
    rc_b, cur_branch, _ = runner(["git", "-C", root, "symbolic-ref", "--quiet", "--short", "HEAD"])
    if rc_b != 0 or (cur_branch or "").strip() != dev_branch:
        return {"status": "skipped", "pushed": False,
                "reason": f"primary checkout not on '{dev_branch}' (on '{(cur_branch or '').strip() or 'detached'}')"}

    # Is any ledger path dirty (uncommitted), or is there a trailing committed row?
    rc_s, out_s, _ = runner(["git", "-C", root, "status", "--porcelain", "--", *_LEDGER_PATHS])
    dirty = bool((out_s or "").strip())
    rc_a, out_a, _ = runner(["git", "-C", root, "rev-list", f"{dev_ref}..{dev_branch}"])
    ahead = [s for s in (out_a or "").splitlines() if s.strip()]
    if not dirty and not ahead:
        return {"status": "clean", "pushed": False, "reason": "no trailing ledger churn"}

    result = commit_and_ff_push_ledger(
        runner=runner,
        rel_paths=_LEDGER_PATHS,
        dev_branch=dev_branch,
        remote=remote,
        root=root,
        already_committed=not dirty,  # dirty → commit+push; clean-but-ahead → push existing
        commit_msg=(
            "chore(cost-log): deliver session ledger churn [auto]\n\n"
            "Session-end auto-delivery (session_end_sweep) so dev ends local==remote "
            "and the append-only ledger churn never lingers as apparent stale work.\n\n"
            "Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>"
        ) if dirty else None,
    )
    return {
        "status": result.get("status", "error" if not result.get("ok") else "?"),
        "pushed": bool(result.get("pushed", False)),
        "detail": result,
    }


def _run_git(args: list[str], cwd: Path | None = None) -> tuple[int, str, str]:
    try:
        r = subprocess.run(["git", *args], cwd=str(cwd) if cwd else None,
                           capture_output=True, text=True, timeout=30)
        return r.returncode, r.stdout, r.stderr
    except (subprocess.TimeoutExpired, FileNotFoundError) as e:
        return 1, "", str(e)


def _worktree_branches(repo_root: Path) -> list[tuple[str, str, Path]]:
    """Return [(slug, branch, worktree_path)] for every .claude/worktrees entry."""
    out: list[tuple[str, str, Path]] = []
    wt_dir = repo_root / ".claude" / "worktrees"
    if not wt_dir.is_dir():
        return out
    rc, plist, _ = _run_git(["worktree", "list", "--porcelain"], cwd=repo_root)
    if rc != 0:
        return out
    # Parse porcelain output into (path, branch) pairs.
    current_path = None
    for line in plist.splitlines():
        if line.startswith("worktree "):
            current_path = Path(line[len("worktree "):])
        elif line.startswith("branch "):
            branch_ref = line[len("branch "):]
            if branch_ref.startswith("refs/heads/"):
                branch = branch_ref[len("refs/heads/"):]
                if current_path and ".claude/worktrees" in str(current_path):
                    slug = current_path.name
                    out.append((slug, branch, current_path))
            current_path = None
    return out


def _ahead_behind(repo_root: Path, branch: str, base: str = "origin/dev") -> tuple[int, int] | None:
    rc, out, _ = _run_git(
        ["rev-list", "--left-right", "--count", f"{branch}...{base}"],
        cwd=repo_root,
    )
    if rc != 0:
        return None
    parts = out.strip().split()
    if len(parts) != 2:
        return None
    try:
        return int(parts[0]), int(parts[1])
    except ValueError:
        return None


def _has_uncommitted(repo_root: Path, worktree_path: Path) -> bool:
    """True if the worktree has uncommitted changes (any kind)."""
    rc, out, _ = _run_git(["status", "--porcelain"], cwd=worktree_path)
    if rc != 0:
        return True  # defensive — if we can't tell, assume dirty
    return bool(out.strip())


def _autoheal_branch_pointers(repo_root: Path) -> dict[str, Any]:
    """Flip stale `on_going` branch-tree pointers → `shipped` (or, when the
    worktree is still checked out, → `integrated-worktree-live`) when their
    branch is already integrated into origin/dev.

    The backstop for the "engineers must flip on_going→shipped BEFORE merging"
    discipline: when a slice lands but its pointer was never updated, the global
    branch-tree map keeps showing phantom in-flight work and mis-routes peers'
    collision decisions. This pass detects those already-integrated pointers and
    heals them.

    "Already integrated" = one of:
      • the branch still exists AND is merged into origin/dev (SHA-ancestry OR
        every commit cherry-picked/squashed in — `_worktree_staleness.is_merged`), OR
      • the branch no longer exists (cleaned up post-integrate) AND its recorded
        commit is an ancestor of origin/dev (the work demonstrably landed).
    A branch that's gone with an unreachable commit is left `on_going` (we can't
    prove it landed — never a silent false-heal).

    🔴 2026-09-17 incident fix — the ledger is a CLAIM, the filesystem is
    EVIDENCE. This pass used to flip straight to the terminal `shipped` the
    moment a branch was integrated, WITHOUT ever checking whether its
    `.claude/worktrees/<slug>` directory still existed. It flipped a peer
    session's live `ef-w8-models-worker` pointer to `shipped` while that
    worktree (and the session using it) still existed; `pointer_blocks_removal`
    then read a terminal status and waved a sweep through, destroying the
    session's disk state. Now: when the branch's worktree directory is STILL
    ON DISK (looked up via `_worktree_branches` — the same
    `git worktree list --porcelain` parse the rest of this module already
    does; no second resolver invented), the pointer is flipped to the
    distinct NON-terminal `integrated-worktree-live` status instead of
    `shipped` — `pointer_blocks_removal` keeps refusing removal for it
    exactly like `on_going`, never bypassed by `force=True`
    (`branch_pointer.TERMINAL_STATUSES` deliberately excludes it).
    `integrated-worktree-live` pointers are candidates too: once their
    worktree directory is gone they are promoted to `shipped` (2026-09-23;
    this was the `integrated-worktree-live-reconcile` remediation). The
    mechanism is now `task_branch` itself (integrate/cleanup write these
    transitions), so this pass only heals what slipped past it.

    Writes each flip with `push_dev=False`; the caller's `deliver_trailing_ledgers`
    step (which already lists `branch-tree.ndjson` + its mirror) delivers them in
    ONE push. Best-effort + never raises — returns `{healed, skipped_unproven, errors}`.
    """
    healed: list[dict[str, str]] = []
    skipped_unproven: list[str] = []
    errors: list[str] = []
    try:
        from . import _worktree_staleness as wts
        from . import branch_pointer as bp
    except Exception as e:  # noqa: BLE001
        return {"healed": [], "skipped_unproven": [], "errors": [f"import failed: {e}"[:200]]}

    try:
        run = wts.make_subprocess_runner(repo_root, timeout=30)
        base = wts.resolve_merged_base(run)
        # integrated-worktree-live too: once its worktree is gone it must
        # reach `shipped` (closes NOC-REMEDIATE[integrated-worktree-live-reconcile]).
        by_branch = {r.get("branch"): r for r in
                     bp.query(status="on_going") + bp.query(status="integrated-worktree-live")}
        candidates = [r for b, r in by_branch.items() if b]
    except Exception as e:  # noqa: BLE001
        return {"healed": [], "skipped_unproven": [], "errors": [f"query failed: {e}"[:200]]}

    # branch -> worktree path, from the SAME `.claude/worktrees` registration
    # `_worktree_branches` already parses elsewhere in this module — no second
    # `git worktree list --porcelain` parser invented here. Best-effort: a
    # resolution failure must never block the heal loop itself.
    try:
        branch_to_worktree = {
            branch: path for (_slug, branch, path) in _worktree_branches(repo_root)
        }
    except Exception:  # noqa: BLE001
        branch_to_worktree = {}

    for row in candidates:
        branch = row.get("branch", "")
        commit = (row.get("commit") or "").strip()
        if not branch:
            continue
        try:
            branch_exists = run(["git", "rev-parse", "--verify", "--quiet", branch])[0] == 0
            # Shared with the check_stale_branch_pointers keeper so healer and
            # safety net can never disagree. It also proves a REBASED branch via
            # its Noc-Branch trailer. Recorded-SHA ancestry alone never could,
            # and that left pointers on_going for months.
            integrated, reason = wts.pointer_branch_landed(
                run, branch, commit, base,
                fork_sha=wts.fork_sha_from_pointer_base(row.get("base", "")))
            if not integrated:
                if not branch_exists:
                    skipped_unproven.append(branch)
                continue

            wt_path = branch_to_worktree.get(branch)
            worktree_live = wt_path is not None and wt_path.is_dir()
            if worktree_live:
                new_status = "integrated-worktree-live"
                reason = (
                    f"{reason}; worktree directory {wt_path} still exists — "
                    "NOT flipped to a terminal status (2026-09-17 fix)"
                )
            else:
                new_status = "shipped"

            if row.get("status") == new_status:
                continue  # already correct; a same-status row is pure ledger churn
            res = bp.update(
                branch=branch,
                status=new_status,
                notes=f"auto-healed by session_end_sweep: {reason}",
                push_dev=False,
            )
            if res.get("ok"):
                healed.append({"branch": branch, "reason": reason, "status": new_status})
            else:
                errors.append(f"{branch}: {res.get('error', 'update failed')}"[:200])
        except Exception as e:  # noqa: BLE001
            errors.append(f"{branch}: {e}"[:200])

    return {"healed": healed, "skipped_unproven": skipped_unproven, "errors": errors}


def sweep(
    repo_root: Path | None = None,
    deliver_ledgers: bool = True,
    heal_pointers: bool = True,
    bg_report: Callable[[], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Survey all worktrees + orphan branches; classify each. Also lists THIS session's
    still-running background processes (`background_processes`): `clean_wrap` is False while
    any is neither salvaged+stopped nor declared long-lived (whoever ends the session owns its
    leftovers; None = unmeasured, never green).

    Returns:
      {
        ok: True,
        worktrees: [{slug, branch, path, classification, suggestion,
                     ahead, behind, uncommitted}],
        orphan_branches: <output from orphan_branch_sweeper.scan>,
        sweep_ts: ISO timestamp,
      }
    """
    if repo_root is None:
        # LEDGER_ROOT (never REPO_ROOT): this sweep is inherently repo-global
        # (it enumerates .claude/worktrees/ — which only physically exists
        # under the PRIMARY checkout — and appends a summary row to
        # project-history/worktree-salvage.ndjson). REPO_ROOT/get_noctusai_home()
        # deliberately STOPS at the worktree boundary, so if the MCP server
        # booted with cwd inside a worktree, REPO_ROOT resolves there too —
        # the fifth confirmed incident of the ledger-into-worktree family
        # (2026-09-17): two summary rows landed in a worktree's
        # project-history/worktree-salvage.ndjson AND deliver_trailing_ledgers
        # below skipped (that worktree's HEAD wasn't on `dev`), so nothing
        # pushed them either — recovered only by a human noticing. See
        # workspace.get_ledger_root() docstring.
        from settings import LEDGER_ROOT
        repo_root = LEDGER_ROOT
    repo_root = Path(repo_root)
    _run_git(["fetch", "origin", "--quiet"], cwd=repo_root)

    wt_findings: list[dict[str, Any]] = []
    for slug, branch, wt_path in _worktree_branches(repo_root):
        ab = _ahead_behind(repo_root, branch)
        ahead = ab[0] if ab else None
        behind = ab[1] if ab else None
        uncommitted = _has_uncommitted(repo_root, wt_path)
        if branch.startswith("spike/"):
            cls = "spike"
            sugg = (f"`noctus.dev.task_branch action=cleanup slug={slug} branch={branch} "
                    "spike_exit='learning|spec|dropped: ...'` - keep the learning, discard the code.")
        elif ahead == 0 and not uncommitted:
            cls = "safe-to-cleanup"
            sugg = (
                f"`noctus.dev.task_branch action=cleanup slug={slug}` — "
                f"integrated + clean."
            )
        elif uncommitted:
            cls = "uncommitted-work"
            sugg = (
                f"worktree has uncommitted changes — review + commit / salvage "
                f"before cleanup."
            )
        elif ahead and ahead > 0:
            cls = "ahead-of-dev"
            sugg = (
                f"{ahead} commit(s) not integrated to origin/dev — finish "
                f"the slice or use task_branch action=integrate."
            )
        else:
            cls = "unknown"
            sugg = "could not determine state — investigate manually"
        wt_findings.append({
            "slug": slug, "branch": branch, "path": str(wt_path),
            "ahead": ahead, "behind": behind,
            "uncommitted": uncommitted,
            "classification": cls, "suggestion": sugg,
        })

    # Also include orphan-branch findings (local branches).
    try:
        from . import orphan_branch_sweeper as obs
        orphan_result = obs.scan(repo_root=repo_root)
    except Exception as e:  # noqa: BLE001
        orphan_result = {"ok": False, "error": str(e)[:200], "branches": []}

    # Remote branch classification (P3.4 — remote-aware session-end sweep).
    # Read-only advisory — reports integrated vs unique-aged; never auto-deletes.
    remote_summary: dict = {"ok": False, "error": "not run"}
    try:
        from . import remote_branch_hygiene as rbh
        remote_branches = rbh.classify_remote_branches(repo_root=repo_root)
        integrated_remotes = [b["branch"] for b in remote_branches if b["verdict"] == "integrated"]
        unique_remotes = [b for b in remote_branches if b["verdict"] == "unique"]
        unique_aged = [
            b for b in unique_remotes
            if b.get("age_days") is not None and b["age_days"] > 7
        ]
        remote_summary = {
            "ok": True,
            "total": len(remote_branches),
            "protected": sum(1 for b in remote_branches if b["verdict"] == "protected"),
            "integrated_count": len(integrated_remotes),
            "integrated_suggest_delete": integrated_remotes,
            "unique_count": len(unique_remotes),
            "unique_aged_count": len(unique_aged),
            "unique_aged_suggest_salvage": [
                {
                    "branch": b["branch"],
                    "age_days": b["age_days"],
                    "subject": b["subject"],
                    "unique_commits": b["unique_commits"],
                }
                for b in unique_aged
            ],
        }
    except Exception as e:  # noqa: BLE001
        remote_summary = {"ok": False, "error": str(e)[:200]}

    # Auto-heal stale branch-tree pointers: flip any `on_going` pointer whose
    # branch is already integrated into origin/dev → `shipped` (the backstop for
    # the "flip before merge" discipline). Writes with push_dev=False so the
    # flipped rows ride out on the single ledger-delivery push below. Runs BEFORE
    # the summary append + delivery so the healed rows are part of this sweep's push.
    pointer_heal: dict[str, Any] = {"healed": [], "skipped_unproven": [], "errors": []}
    if heal_pointers:
        try:
            pointer_heal = _autoheal_branch_pointers(repo_root)
        except Exception as e:  # noqa: BLE001 — never fail the survey over the heal
            pointer_heal = {"healed": [], "skipped_unproven": [], "errors": [str(e)[:200]]}

    # Findings whose fix sha has landed since the row was written in-progress: flip them to `fixed` (findings_ledger
    # `_gate_fixed` writes `fixed` only for a sha on origin/dev). Best-effort; the flip is the same call the landing path makes.
    findings_flip: dict[str, Any] = {"flipped": []}
    try:
        from . import findings_ledger  # noqa: PLC0415
        findings_flip = findings_ledger.flip_landed(None, repo_root)
    except Exception as e:  # noqa: BLE001 - never fail the survey over the flip; say why
        findings_flip = {"ok": False, "flipped": [], "errors": [str(e)[:200]]}

    # Log sweep summary to the salvage ledger — on origin/ledgers via
    # `_ledger_store` since 2026-09-24 (never a commit on dev; KB §
    # PATTERNS/common/ledger-store.md).
    summary_log: dict[str, Any] = {"status": "skipped"}
    try:
        from ._ledger_store import append_rows, flush_pending  # noqa: PLC0415
        ledger = repo_root / "project-history" / "worktree-salvage.ndjson"
        entry = {
            "ts": _now_iso(),
            "kind": "session-end-sweep",
            "worktree_count": len(wt_findings),
            "safe_to_cleanup": [w["slug"] for w in wt_findings
                                if w["classification"] == "safe-to-cleanup"],
            "uncommitted": [w["slug"] for w in wt_findings
                            if w["classification"] == "uncommitted-work"],
            "ahead_of_dev": [w["slug"] for w in wt_findings
                             if w["classification"] == "ahead-of-dev"],
            "remote_integrated_count": remote_summary.get("integrated_count", 0),
            "remote_unique_aged_count": remote_summary.get("unique_aged_count", 0),
            "pointers_healed": [h["branch"] for h in pointer_heal.get("healed", [])],
        }
        summary_log = append_rows(ledger.name, ledger, [entry], message="session-end-sweep summary")
    except Exception as e:  # noqa: BLE001 — never fail the survey over the log; say why
        summary_log = {"ok": False, "status": "error", "error": str(e)[:200]}

    # Publish every row spooled on this clone (the pre-commit cost drain spools
    # with publish=False; an offline append leaves rows spooled) so the session
    # ends with nothing pending for origin/ledgers.
    try:
        ledger_store_flush = flush_pending(repo_root)
    except Exception as e:  # noqa: BLE001
        ledger_store_flush = {"ok": False, "status": "error", "error": str(e)[:200]}

    # AUTO-DELIVER trailing ledger churn (the recurring `chore(cost-log)` commit +
    # any dirty ledger row, incl. the sweep-summary row just appended above) →
    # origin/dev, so the session ends local==remote with nothing that looks like
    # stale/pending work. Best-effort, ledger-only, FF, refresh-skipped. Runs LAST
    # (after the summary append) so it also delivers that row.
    ledger_delivery: dict[str, Any] = {"status": "skipped", "reason": "deliver_ledgers=False"}
    if deliver_ledgers:
        try:
            ledger_delivery = deliver_trailing_ledgers(repo_root)
        except Exception as e:  # noqa: BLE001 — never fail the survey over delivery
            ledger_delivery = {"status": "error", "pushed": False, "error": str(e)[:200]}

    try:
        from .bg_process import session_report  # noqa: PLC0415
        background = (bg_report or session_report)()
    except Exception as e:  # noqa: BLE001 - say why, never claim clean
        background = {"status": "unmeasured", "reason": str(e)[:200], "clean_wrap": None, "processes": []}

    return {
        "ok": True,
        "clean_wrap": background.get("clean_wrap"),
        "wrap_blockers": ["background_processes"] if background.get("clean_wrap") is False else [],
        "background_processes": background,
        "sweep_ts": _now_iso(),
        "worktrees": wt_findings,
        "orphan_branches": orphan_result,
        "remote_branches": remote_summary,
        "pointer_heal": pointer_heal,
        "findings_flip": findings_flip,
        "ledger_delivery": ledger_delivery,
        "summary_log": summary_log,
        "ledger_store_flush": ledger_store_flush,
    }


_ATTENTION_CLASSES = ("uncommitted-work", "ahead-of-dev", "spike", "unknown")
_SAMPLE = 10


def compact_sweep(full: dict[str, Any], *, out_dir: Path | None = None) -> dict[str, Any]:
    """The decision data of a sweep (counts, what needs a human, small samples) + the path of the FULL JSON.

    The raw sweep lists every worktree, every local orphan branch and every integrated remote branch: ~150k chars on
    a busy clone, past the tool-result cap (NOC-REMEDIATE[tool-output-cap], 2026-11-14/15). Nothing is dropped - the
    full dict is written under ~/.noctus/tool-output and `full_report` names it."""
    from tool_output_cap import write_full_output  # noqa: PLC0415 - mcp/noctusai top level (on sys.path via cli/server)

    path, why = write_full_output("noctus.dev.session_end_sweep", full, out_dir)
    wts = full.get("worktrees") or []
    counts: dict[str, int] = {}
    for w in wts:
        counts[w.get("classification", "unknown")] = counts.get(w.get("classification", "unknown"), 0) + 1
    orphan = full.get("orphan_branches") or {}
    orphan_rows = orphan.get("branches") or []
    orphan_counts: dict[str, int] = {}
    for b in orphan_rows:
        orphan_counts[b.get("classification", "unknown")] = orphan_counts.get(b.get("classification", "unknown"), 0) + 1
    remote = dict(full.get("remote_branches") or {})
    for key in ("integrated_suggest_delete", "unique_aged_suggest_salvage"):
        if isinstance(remote.get(key), list):
            remote[key] = remote[key][:_SAMPLE]
    safe = [w["slug"] for w in wts if w.get("classification") == "safe-to-cleanup"]
    out: dict[str, Any] = {k: full[k] for k in ("ok", "clean_wrap", "wrap_blockers", "sweep_ts") if k in full}
    out.update({
        "compact": True,
        "full_report": str(path) if path else None,
        "worktree_counts": counts,
        "needs_attention": [{k: w.get(k) for k in ("slug", "branch", "classification", "ahead", "behind", "uncommitted", "suggestion")}
                            for w in wts if w.get("classification") in _ATTENTION_CLASSES][:50],
        "safe_to_cleanup_count": len(safe),
        "safe_to_cleanup_sample": safe[:_SAMPLE],
        "orphan_branches": {"ok": orphan.get("ok"), "total": len(orphan_rows), "by_classification": orphan_counts,
                            **({"error": orphan["error"]} if orphan.get("error") else {})},
        "remote_branches": remote,
        "pointer_heal": {"healed": len((full.get("pointer_heal") or {}).get("healed", [])),
                         "skipped_unproven": len((full.get("pointer_heal") or {}).get("skipped_unproven", [])),
                         "errors": (full.get("pointer_heal") or {}).get("errors", [])},
        "background_processes": {k: v for k, v in (full.get("background_processes") or {}).items() if k != "processes"}
                                | {"process_count": len((full.get("background_processes") or {}).get("processes", []) or [])},
        "ledger_delivery": full.get("ledger_delivery"),
        "summary_log": full.get("summary_log"),
        "ledger_store_flush": full.get("ledger_store_flush"),
        "how_to_read": "full_report is the complete sweep JSON (every worktree + orphan + remote branch); pass verbose=true for it inline",
    })
    if not path:
        out["full_report_error"] = f"the full sweep could not be saved ({why}); pass verbose=true for it inline"
    return out


# ── MCP registration ─────────────────────────────────────────────────────────
def register(server) -> None:
    @server.tool(
        name="noctus.dev.session_end_sweep",
        description=(
            "Surface every .claude/worktrees/*, every local branch diverged "
            "from origin/dev, AND every origin/* remote branch — with "
            "classification + suggestion. User-invoked end-of-session cleanup "
            "orchestration (the harness has no auto session-close hook). "
            "Worktree classifications: safe-to-cleanup / uncommitted-work / "
            "ahead-of-dev / unknown. Remote branch section: integrated "
            "(suggest delete-integrated via noctus.dev.delete_integrated_remote) / "
            "unique-aged (suggest salvage+triage). Squash-aware classification. "
            "Auto-heals stale branch-tree pointers (flips an `on_going` pointer "
            "whose branch already integrated into origin/dev → `shipped`; the "
            "backstop for the flip-before-merge discipline). "
            "Logs a sweep entry to project-history/worktree-salvage.ndjson. "
            "Never auto-deletes worktrees; always surfaces + suggests. "
            "Also lists this session's still-running background processes: clean_wrap is "
            "false (wrap_blockers=[background_processes]) until each is salvaged+stopped via "
            "noctus.dev.bg_process or declared long-lived. "
            "KB § CONTEXT/PATTERNS/common/session-end-sweep.md · "
            "KB § CONTEXT/PATTERNS/common/learn-before-archive.md."
        ),
    )
    def _sweep(verbose: bool = False) -> dict:
        full = sweep()
        return full if verbose else compact_sweep(full)


__all__ = ["sweep", "register"]
