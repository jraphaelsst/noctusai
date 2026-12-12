"""noctus.dev.task_branch — the self-branching-mode per-task lifecycle as a tool.

Self-branching mode (KB § PATTERNS/self-branching-mode.md): in a multi-terminal
world there is no single architect on top — every terminal-agent is a *peer*,
and a peer can't cheaply know whether a sibling is active in the SAME checkout.
So the safe default for any **writing** task is to self-isolate: do the work in
a per-task `git worktree` off `origin/dev`, then integrate straight to
`origin/dev` — NEVER switching the shared primary checkout's branch out from
under a sibling (the §9a "2-days-of-chaos" failure mode). This tool runs that
lifecycle so it is one call, not a hand-typed ritual:

  • start     : fetch → `git worktree add <wt> -b feat/<slug> origin/dev`.
  • integrate : (in the worktree) fetch → rebase onto origin/dev → FF-push
                HEAD → origin/dev, with fetch-rebase-RETRY on the concurrent-
                push race. A rebase conflict is ABORTED (worktree restored
                clean) and surfaced loudly — never auto-resolved, never left
                half-rebased. This is KB § branching-and-merging § 10.2 Option A
                with `dev` substituted for the integration ref.
                After a successful rebase, if this branch introduces a
                migration file, `check_migration_number_collision` re-runs
                against the (now fresh-onto-dev) worktree and BLOCKS the push
                on any finding — the SECOND backstop for the migration-
                numbering hazard pre-commit only warns about (Leg B) or only
                catches once staged (Leg A). See § Migration-number collision
                safety in KB § PATTERNS/backend/database-rls.md.
                Known-benign refresh artifacts (cache refresh files that the
                pre-commit hook writes as side-effects: KNOWLEDGE-BASE/
                AGENT-CONTEXT.md, KNOWLEDGE-BASE/CONTEXT/06-AGENTS.md,
                project-history/vector-costs.ndjson, project-history/
                auto-improvement.ndjson, project-history/worktree-salvage.ndjson,
                project-history/branch-tree.ndjson, .claude/cache/*) are
                auto-stashed before the rebase and restored after, so a clean
                FF rebase is never blocked by them. Only real
                conflicts surface. A rebase REFUSED before starting (hook chatter
                re-dirties after stash) is surfaced as status=dirty_blocked
                (not status=conflict) so the caller sees dirty files, not phantom
                merge-conflict markers.
  • cleanup   : SALVAGE-before-delete (KB § PATTERNS/storage-hygiene.md § 2.3 —
                the worktree analogue of archive's learn-before-archive) THEN
                `git worktree remove <wt>` (refuses if dirty — no --force) →
                prune → `git branch -d feat/<slug>` (refuses if unmerged — `-d`
                not `-D`). The salvage ritual: (1) LEARNINGS — extract durable
                knowledge → KB/memory (surfaced as a checkpoint; discipline leg);
                (2) RECOVERY POINTER — none needed: cleanup refuses unless the
                branch is merged into origin/dev, so origin/dev itself recovers
                it and a salvage row would be pure noise (2026-09-24, KB §
                PATTERNS/common/ledger-store.md — this row alone was 373
                `chore(salvage)` dev commits); (3) STORAGE HYGIENE — run a mole
                worktree-sweep before the delete. A precise teardown of ONE named task
                worktree; the heuristic bulk-sweep of stale agent worktrees is
                the sibling noctus.dev.cleanup_stale_worktrees.
  • status    : read-only — list the active self-branch worktrees + each one's
                ahead/behind vs origin/dev.

Safety model (mirrors release / deploy_pull):
  • INSPECT (always, read-only first): fetch refs, resolve origin/dev, compute
    ff-ability + the commit lists each hop would move.
  • confirm-GATE (412 pattern): every WRITE action returns the PLAN only
    without `confirm`; `confirm=True` executes. `status` never writes.
  • BY CONSTRUCTION it only runs a safe git allowlist and carries NO banned
    token (reset / checkout / switch / restore / clean / merge / --force /
    --force-with-lease / -f / -D). It can create a worktree+branch and delete a
    *merged* branch (`-d`), but can never force, reset, or rewrite history.
  • DEV-ONLY PUSH BOUNDARY (this tool's defining guard): every push destination
    MUST be `dev`. A refspec targeting main/prod (or anything else) is REFUSED,
    structurally — the tool can never touch the sacred release/prod lines, and
    never sets NOCTUS_ALLOW_MAIN_PUSH (a colocated test asserts both). Engineers
    and peer-agents land on `dev`; main/prod move only via noctus.dev.release.

IO is injectable (`run`) so the colocated test drives every path with zero real
git and asserts the allowlist, the dev-only-push boundary, and the rebase-retry.
"""
from __future__ import annotations

import json
import logging
import os
import re
import subprocess
import sys
import time
import datetime as _dt
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from tools.noctus.dev._benign_stash import (
    BENIGN_REFRESH_PATTERNS,
    classify_dirty as _shared_classify_dirty,
    commit_ledger_rows as _shared_commit_ledger_rows,
    discard_derived as _shared_discard_derived,
    partition_ledger as _shared_partition_ledger,
    pop_stash as _shared_pop_stash,
    stash_benign as _shared_stash_benign,
    # Reused by `_dirty_ledger_rel_paths`: porcelain lines must be parsed by the
    # ONE parser that already handles the rename form and the malformed-line
    # fallback — a second local parser is how a path gets silently truncated
    # into a different path.
    strip_status_code as _strip_status_code,
)
from node_env import is_transient_node_modules_entry as _is_transient_nm_entry
import node_toolchain
from tools.noctus.dev import toolkit_freshness as _toolkit_freshness
from tools.noctus.dev import release_steward as _steward
from tools.noctus.dev import gate_budget as _gate_budget
from tools.noctus.dev import task_branch_train as _train
from tools.noctus.dev import spec_trace as _spec_trace

logger = logging.getLogger(__name__)

# git subcommands the tool may run. `worktree` (add/remove/list/prune) + `branch`
# (only `-d`, the merged-only delete) + `rebase` are what distinguish this from
# release's read-mostly set; force/reset/checkout stay OFF the list so a
# history-rewriting or branch-switching action is structurally impossible.
_ALLOWED_GIT = frozenset(
    {"fetch", "rev-parse", "merge-base", "rev-list", "log", "diff", "status",
     "worktree", "rebase", "push", "branch", "for-each-ref",
     # read-only content-equivalence proof for a queue-rebased landing
     "cherry", "merge-tree",
     # integrate-time mechanisms (migration renumber, KB-count regen) commit
     # on the branch itself; path-scoped add/mv/commit rewrite no history.
     "mv", "add", "commit"}
)
_BANNED_TOKENS = (
    "reset", "checkout", "switch", "restore", "clean", "merge", "cherry-pick",
    "--hard", "--force", "--force-with-lease", "-f", "-D",
)
# The ONE explicit carve-out (2026-10-09): after a successful integrate push,
# `primary_ff.ff_primary_to_dev` runs `git merge --ff-only --quiet
# <remote>/<dev>` in the PRIMARY checkout — a fixed argv, never via `_git`,
# so `merge` stays banned for everything else here. ff-only cannot create a
# commit or rewrite history, and the helper refuses a non-dev branch, a
# detached HEAD, tracked modifications and a diverged dev. Without it the
# primary's cli.py (fresh-subprocess fallback, SessionStart sweep, merged-tip
# gates) kept running pre-integrate code until someone fast-forwarded by hand.

# Known-benign refresh artifacts — files the pre-commit / cache-refresh hooks
# write as side-effects inside the worktree. These appear in `git status
# --porcelain` and cause `git rebase` to refuse with a non-clean-worktree error,
# producing an empty `conflicted_files` + `status=conflict` even though the
# rebase would be a clean FF. The integrate precheck auto-stashes these before
# the rebase and pops the stash after. Patterns are fnmatch-style relative paths
# (as printed by `git status --porcelain`, XY-code stripped).
#
# All four project-history/*.ndjson ledger files are gitattributes merge=union
# append-only logs churned by post-checkout/post-merge cache-settle hooks
# (noc-graph/auto-improvement/worktree-salvage/branch-tree). They are
# reconstructable and never contain task work — so they are benign for the
# purpose of the rebase pre-check and should be auto-stashed rather than
# blocking integrate.
# Canonical home is now ``_benign_stash`` — the SAME patterns and the SAME
# stash/pop mechanism are used by ``_ledger_push``'s rebase leg, which had the
# identical bug and never got this fix. Re-exported here under the historical
# private name so this module's public surface is unchanged.
_BENIGN_REFRESH_PATTERNS = BENIGN_REFRESH_PATTERNS
# The KB-count docs integrate regenerates on every rebased tip (derived ⇒ safe
# to discard before a retried rebase; see `_shared_discard_derived`).
from tools.noctus.dev._benign_stash import _kb_counts_regenerated_rel_paths as _kbc_paths  # noqa: E402
_KB_COUNTS_DERIVED = frozenset(_kbc_paths())


def _default_run_local(cmd: list[str], cwd: str | None = None) -> tuple[int, str, str]:
    """Run `cmd`; (rc, stdout, stderr). `cwd` targets a worktree for the
    worktree-local ops (rebase / push / status); None ⇒ repo root for the
    repo-global ops (fetch / worktree add|remove|list|prune / branch -d).
    REPO_ROOT is imported lazily so module import stays light and the test
    (which injects `run`) never pays the settings import cost."""
    # LEDGER_ROOT (never REPO_ROOT): repo-global ops must run against the
    # PRIMARY checkout even when the MCP server booted with cwd inside a
    # worktree. See workspace.get_ledger_root() docstring.
    from settings import LEDGER_ROOT  # lazy: avoids import-time noctusai_lib cost

    r = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd or str(LEDGER_ROOT))
    return r.returncode, (r.stdout or ""), (r.stderr or "")


# The merge queue (2026-11-05, KB § PATTERNS/devops/merge-queue.md): `enqueue`
# pushes the rebased branch to `mq/<slug>--<sha7>`; the CI-side drain
# (`merge_queue.py`) is then the ONLY thing that moves dev for it. A queue ref
# is the one non-dev destination this tool may push to — never main/prod.
MQ_PREFIX = "mq/"
_ENQUEUE_SLUG_RE = re.compile(r"(?!/)(?!.*(?:^|/)\.\.(?:/|$))[A-Za-z0-9._/-]+")


def _assert_push_targets_dev(args: tuple[str, ...], dev_branch: str) -> None:
    """A push refspec's DESTINATION must be `dev` — the tool's defining safety
    boundary. Refuses main/prod/any-other dst, structurally."""
    if not args or args[0] != "push":
        return
    for tok in args:
        if ":refs/heads/" in tok:
            dst = tok.split(":refs/heads/", 1)[1]
            if dst != dev_branch and not dst.startswith(MQ_PREFIX):
                raise ValueError(
                    f"task_branch: push destination '{dst}' is not '{dev_branch}'. "
                    "This tool integrates ONLY to dev; main/prod move via noctus.dev.release."
                )


def _git(runner, *args, cwd: str | None = None, dev_branch: str = "dev") -> tuple[int, str, str]:
    """Run a git subcommand — ONLY if on the safe allowlist AND carrying no
    banned token AND (for a push) targeting `dev`. The structural guarantee the
    tool can never force/rewrite/switch, and can never push off `dev`."""
    sub = args[0] if args else ""
    if sub not in _ALLOWED_GIT:
        raise ValueError(
            f"task_branch: git '{sub}' is not on the safe allowlist {sorted(_ALLOWED_GIT)}"
        )
    for tok in args:
        if tok in _BANNED_TOKENS:
            raise ValueError(f"task_branch: banned token '{tok}' in git {list(args)}")
    _assert_push_targets_dev(args, dev_branch)
    return runner(["git", *args], cwd=cwd)


from tools.noctus.dev._push_verdict import classify_push_failure as _classify_push_failure  # noqa: E402

_PUSH_FAILURE_WHY = {
    "hook_rejected": "by the pre-push hook",
    "remote_error": ("by the REMOTE (server/transport error; our hooks passed). Transient: "
                     "re-run integrate"),
}


def _resolve(git, ref: str) -> str | None:
    rc, out, _e = git("rev-parse", ref)
    return out.strip() if rc == 0 and out.strip() else None


def _dev_ref(remote: str, dev_branch: str) -> str:
    """Fully qualified remote-tracking ref. A bare `origin/dev` resolves LOCAL branches and TAGS first, so a
    branch or tag named like it silently becomes 'dev' (adversarial review N-1)."""
    return f"refs/remotes/{remote}/{dev_branch}"


def _head_ref(branch: str) -> str:
    """Fully qualified local branch ref: a TAG named `feat/x` otherwise wins `git rev-parse feat/x`, so the
    merged-check read the tag's commit and `branch -D` removed unmerged work (N-7)."""
    return branch if branch.startswith("refs/") else f"refs/heads/{branch}"


def _is_ancestor(git, a: str, b: str) -> bool:
    """True iff commit `a` is an ancestor of (or equal to) `b`."""
    rc, _o, _e = git("merge-base", "--is-ancestor", a, b)
    return rc == 0


def _trial_merge_tree(git, *args: str) -> tuple[int, str, str]:
    """`git merge-tree --write-tree <args>` with cwd INSIDE the git dir (see `release_steward.trial_merge_tree`).

    NOTE what that means for attributes: in that bare context nothing reads `.gitattributes`, so `merge=union`
    files and the custom merge drivers do NOT apply - a branch and dev that both touched such a file report a
    conflict here. The landed/equivalence PROOFS below are conservative by design (a conflict only means 'not
    proven', the caller then refuses), so they keep that behaviour; the delivery contract's item 2 passes
    `attr_tree=<dev tip>` to `release_steward.trial_merge_tree` instead, because there a false conflict is a livelock."""
    return _steward.trial_merge_tree(git, *args)


def _content_on_dev(git, branch: str, dev_ref: str) -> tuple[bool, list[str]]:
    """Is `branch`'s CONTENT already on `dev_ref` even though its shas are not
    ancestors (the merge queue rebased the entry before landing it)?

    Proof 1: `git cherry` — every branch commit's patch-id is on dev (no `+`).
    Proof 2: a trial merge of the branch into dev yields dev's own tree (the
    branch adds nothing; covers conflict-resolved / squashed replays).
    Proof 3: a trial merge changes nothing on dev except the derived KB-count
    docs (`_post_images_on_dev`). Covers the two shapes proofs 1–2 miss
    (2026-11-09, five false refusals in one drain): the queue's kb-counts merge
    driver re-renders the entry's `chore(kb-counts) … [auto]` commit, so that
    patch never matches and the derived docs conflict in a trial merge; and a
    batch-mate that edits nearby lines shifts the patch-id CONTEXT of a
    byte-identical change. Any non-derived line the merge would add still
    refuses.
    Proof 4: every missing commit has a rebased twin on dev, or is derived-only
    (`_rebased_twins_on_dev`). Covers a branch that landed long ago, after which
    dev edited the same files again.
    Returns (equivalent, commits_missing_from_dev)."""
    rc, out, _e = git("cherry", dev_ref, branch)
    missing = [ln[2:].strip() for ln in out.splitlines() if ln.startswith("+")] if rc == 0 else []
    if rc == 0 and not missing:
        return True, []
    rc1, tree, _e1 = _trial_merge_tree(git, dev_ref, branch)
    rc2, devtree, _e2 = git("rev-parse", f"{dev_ref}^{{tree}}")
    if rc1 == 0 and rc2 == 0 and tree.strip().splitlines()[:1] == [devtree.strip()]:
        return True, []
    if _post_images_on_dev(git, branch, dev_ref):
        return True, []
    if missing and _rebased_twins_on_dev(git, missing, dev_ref):
        return True, []
    return False, missing


def _rebased_twins_on_dev(git, missing: list[str], dev_ref: str) -> bool:
    """Proof 4 of `_content_on_dev`: every commit `cherry` calls missing is
    either derived-only (touches nothing but the KB-count docs) or has a TWIN on
    dev — same author email, same author timestamp, same subject, same file set.
    A rebase or cherry-pick (the queue's replay) preserves all four and changes
    only the sha + patch context.

    Covers the shape proofs 1–3 miss (2026-11-09, 11 false refusals while
    cleaning one session's landed worktrees): a branch that landed days ago,
    after which dev edited the SAME files again. The patch-id context has
    drifted and a trial merge of the stale tip conflicts on those later edits,
    yet every commit is on dev. A commit with no twin still refuses."""
    rc, log, _e = git("log", dev_ref, "--no-merges", "--since=60 days ago",
                      "--format=%H%x1f%ae%x1f%at%x1f%s")
    if rc != 0:
        return False
    on_dev: dict[tuple[str, str, str], list[str]] = {}
    for ln in log.splitlines():
        parts = ln.split("\x1f", 3)
        if len(parts) == 4:
            on_dev.setdefault((parts[1], parts[2], parts[3]), []).append(parts[0])
    for sha in missing:
        files = _commit_files(git, sha)
        if files is None:
            return False
        if files and files <= _KB_COUNTS_DERIVED:
            continue
        rc, meta, _e = git("log", "-1", "--format=%ae%x1f%at%x1f%s", sha)
        key = tuple(meta.strip().split("\x1f", 2)) if rc == 0 else ()
        if len(key) != 3 or not any(_commit_files(git, t) == files for t in on_dev.get(key, [])):
            return False
    return True


def _commit_files(git, sha: str) -> frozenset[str] | None:
    """The paths one commit touches (None when git cannot answer)."""
    rc, out, _e = git("log", "-1", "--no-renames", "--name-only", "--format=", sha)
    return frozenset(p.strip() for p in out.splitlines() if p.strip()) if rc == 0 else None


def _post_images_on_dev(git, branch: str, dev_ref: str) -> bool:
    """Proof 3 of `_content_on_dev`: a trial merge of the branch into dev
    changes NOTHING but the derived KB-count docs. Unlike proof 2 it tolerates
    a conflict confined to those docs (merge-tree still writes the tree, rc 1),
    and unlike a byte-compare it tolerates hot files later peers edited."""
    rc, out, _e = _trial_merge_tree(git, "--no-messages", dev_ref, branch)
    lines = out.strip().splitlines()
    if rc not in (0, 1) or not lines:
        return False
    rc, names, _e = git("diff", "--name-only", "--no-renames", dev_ref, lines[0].strip())
    if rc != 0:
        return False
    return all(p.strip() in _KB_COUNTS_DERIVED for p in names.splitlines() if p.strip())


def _commits(git, a: str, b: str, cwd: str | None = None) -> list[str]:
    rc, out, _e = git("log", "--oneline", f"{a}..{b}", cwd=cwd)
    return [ln for ln in out.splitlines() if ln.strip()] if rc == 0 else []


def _parse_worktrees(porcelain: str) -> list[dict[str, str]]:
    """Parse `git worktree list --porcelain` into [{path, head, branch}]."""
    blocks: list[dict[str, str]] = []
    cur: dict[str, str] = {}
    for line in porcelain.splitlines():
        if not line.strip():
            if cur:
                blocks.append(cur)
                cur = {}
            continue
        if line.startswith("worktree "):
            cur = {"path": line[len("worktree "):].strip()}
        elif line.startswith("HEAD "):
            cur["head"] = line[len("HEAD "):].strip()
        elif line.startswith("branch "):
            cur["branch"] = line[len("branch "):].strip()
        elif line == "locked" or line.startswith("locked "):
            cur["locked"] = line[len("locked"):].strip() or "(no reason given)"
    if cur:
        blocks.append(cur)
    return blocks


# Claude Code's Agent tool (`isolation: worktree`) creates + locks `.claude/worktrees/agent-<id>`; its lock reason is
# `claude agent agent-<id> (pid N ...)`. That lock (and only that shape) is the harness's own: safe to lift once the
# tree is clean and its content landed. Any other lock belongs to someone else and is refused.
_CLAUDE_AGENT_LOCK = re.compile(r"^claude agent agent-[0-9A-Za-z]+\b")


def _lock_reason_for_path(porcelain: str, abs_wt: str) -> str | None:
    """The git lock reason of the worktree at `abs_wt` (None when not locked / not listed)."""
    real = os.path.realpath(abs_wt)
    for wt in _parse_worktrees(porcelain):
        if wt.get("path") and os.path.realpath(wt["path"]) == real:
            return wt.get("locked")
    return None


def _branch_for_path(porcelain: str, wt_path: str) -> str | None:
    """Resolve the ACTUAL branch checked out at `wt_path` from `git worktree list
    --porcelain`, keyed by the dir (the stable identity). Robust to a reused /
    renamed worktree whose branch ≠ feat/<slug> — without this the cleanup slug→
    branch assumption resolves a nonexistent branch, so the recovery-pointer leg
    silently no-ops and `branch -d` fails (the 2026-05-25 dogfood gap). Returns the
    short branch name (refs/heads/ stripped) or None (detached HEAD / not found)."""
    base = os.path.basename(wt_path.rstrip("/"))
    for wt in _parse_worktrees(porcelain):
        p = wt.get("path", "")
        if p == wt_path or p.endswith("/" + wt_path) or os.path.basename(p.rstrip("/")) == base:
            br = wt.get("branch", "")
            return br[len("refs/heads/"):] if br.startswith("refs/heads/") else None
    return None


def _resolve_worktree_for_branch(
    porcelain: str, branch: str, canonical_rel: str,
) -> tuple[str, str, str | None]:
    """THE single worktree-path resolver for a slug's branch (root-cause fix for
    the 2026-11-07 N=3 ENOENT: an engineer worked in an Agent-tool isolation
    worktree `.claude/worktrees/agent-<id>` holding `feat/<slug>`, but every
    action assumed `.claude/worktrees/<slug>`).

    Returns `(path, resolved_from, found_elsewhere)`:
      * branch checked out at the canonical path -> canonical (relative) path,
        `'canonical'`.
      * checked out at some other path -> that ABSOLUTE path,
        `'git_worktree_list'`.
      * checked out nowhere -> the canonical path unchanged, `'canonical'`
        (callers keep their existing error/creation behaviour).
    Matching is by `branch refs/heads/<branch>` from `git worktree list
    --porcelain`, never by directory name."""
    want = f"refs/heads/{branch}"
    hits = [wt.get("path", "") for wt in _parse_worktrees(porcelain)
            if wt.get("branch") == want and wt.get("path")]
    if not hits:
        return canonical_rel, "canonical", None
    for h in hits:
        if h == canonical_rel or h.rstrip("/").endswith("/" + canonical_rel.strip("/")):
            return canonical_rel, "canonical", None
    return hits[0], "git_worktree_list", hits[0]


def _is_dirty_excluding_gitignored(runner, wt_path: str) -> bool:
    """True iff the worktree has uncommitted changes that are NOT gitignored.

    ``git status --porcelain`` (without ``--ignored``) lists only tracked-modified
    + untracked non-ignored files. Gitignored files (e.g. ``.claude/cache/*.sqlite``)
    are never shown ⇒ a worktree that is "dirty" only because of gitignored files
    is clean by this predicate. Pure git plumbing, no banned tokens.
    """
    try:
        rc, out, _e = runner(["git", "status", "--porcelain"], cwd=wt_path)
    except FileNotFoundError:
        # the worktree folder is gone: nothing there can be dirty (it is "already removed")
        return False
    if rc != 0:
        # If git status itself fails, conservatively report dirty.
        return True
    lines = [ln for ln in out.splitlines() if ln.strip()]
    return bool(lines)


def _classify_dirty_files(
    runner, wt_path: str
) -> tuple[list[str], list[str]]:
    """Classify dirty files in the worktree into (benign, real).

    `benign` = files matching ``_BENIGN_REFRESH_PATTERNS`` (known pre-commit /
    cache-refresh side-effects that block rebase but carry no task work).
    `real`   = everything else (actual conflicts, task-in-progress changes).

    Returns two lists of relative paths (as `git status --porcelain` reports them,
    XY-code stripped). A git-status failure → ([], ["<git-status-failed>"]) so the
    caller treats it conservatively as a real conflict.
    """
    return _shared_classify_dirty(lambda *a: runner(["git", *a], cwd=wt_path))


def _rebase_in_progress(runner, wt_path: str) -> bool:
    """True iff a rebase is currently in-progress in the worktree.

    git creates ``rebase-merge/`` (interactive/merge rebase) or ``rebase-apply/``
    (apply-based rebase) inside the worktree's git directory as soon as the
    rebase begins applying patches. If NEITHER exists after a ``git rebase``
    rc≠0, the rebase was REFUSED before it started (e.g. "error: cannot rebase:
    You have unstaged changes") — hook chatter re-dirtied the worktree after our
    auto-stash. Distinguishing "refused" from "conflicted" is Bug B's fix: a
    refused rebase must NOT produce ``status=conflict`` with empty
    ``conflicted_files`` (the phantom conflict).

    Uses ``git rev-parse --git-dir`` (allowlisted) to resolve the git dir path,
    then checks the filesystem. Falls back to True (conservative — treat as
    in-progress) if rev-parse fails.
    """
    rc, out, _e = runner(["git", "rev-parse", "--git-dir"], cwd=wt_path)
    if rc != 0:
        # Cannot determine git dir — be conservative (caller will abort + surface).
        return True
    git_dir = out.strip()
    # git-dir may be relative to wt_path
    if not os.path.isabs(git_dir):
        git_dir = os.path.join(wt_path, git_dir)
    return (
        os.path.isdir(os.path.join(git_dir, "rebase-merge"))
        or os.path.isdir(os.path.join(git_dir, "rebase-apply"))
    )


def _rebase_state_left(runner, wt_path: str) -> bool | None:
    """True when `.git/rebase-merge|rebase-apply` still exists in the worktree's git dir, False when
    gone, None when the git dir cannot be resolved (unverifiable - never read as 'gone')."""
    rc, out, _e = runner(["git", "rev-parse", "--git-dir"], cwd=wt_path)
    if rc != 0 or not out.strip():
        return None
    git_dir = out.strip()
    if not os.path.isabs(git_dir):
        git_dir = os.path.join(wt_path, git_dir)
    return (os.path.isdir(os.path.join(git_dir, "rebase-merge"))
            or os.path.isdir(os.path.join(git_dir, "rebase-apply")))


def _abort_rebase_verified(runner, wt_path: str) -> dict[str, Any]:
    """`git rebase --abort`, then PROVE the state is gone (one retry). A reported "aborted" that left
    `rebase-merge/` behind is how a conflicted enqueue stranded a branch steward's worktree
    (2026-11-10, D1). Returns {aborted: bool|None, state_left: bool|None}; `aborted` is None when the
    git dir could not be resolved to verify."""
    for _ in range(2):
        runner(["git", "rebase", "--abort"], cwd=wt_path)
        left = _rebase_state_left(runner, wt_path)
        if left is not True:
            return {"aborted": None if left is None else True, "state_left": left}
    return {"aborted": False, "state_left": True}


def _absolute_wt_path(wt_path: str, root: str) -> str:
    """Worktree path resolved against the repo root (never the process cwd)."""
    return wt_path if os.path.isabs(wt_path) else os.path.join(str(root), wt_path)


def _cwd_to_primary_if_gone(primary_root: str | None) -> None:
    """chdir to the primary checkout when the current directory no longer exists.

    A teardown that removes the worktree the process is standing in leaves a
    dangling cwd; any later subprocess then fails before it starts."""
    try:
        if os.path.isdir(os.getcwd()):
            return
    except FileNotFoundError:
        pass
    os.chdir(_resolve_primary_root(primary_root))


def _resolve_primary_root(primary_root: str | None) -> str:
    """The PRIMARY checkout root — injected in tests, `REPO_ROOT` in production.

    Extracted because THREE call sites needed it and two of them had a subtly
    different guard: `cleanup` resolved it only inside `if head:`, so a
    head-less teardown left it `None`, and `integrate` never bound it at all.
    A `None` reaching `str()` becomes the literal path "None", which git then
    reports as a missing directory rather than as the programming error it is.
    """
    if primary_root is not None:
        return primary_root
    # LEDGER_ROOT (never REPO_ROOT): must resolve to the PRIMARY checkout
    # even when the MCP server booted with cwd inside a worktree. See
    # workspace.get_ledger_root() docstring.
    from settings import LEDGER_ROOT  # lazy: keeps the injected test path settings-free
    return str(LEDGER_ROOT)


def _dirty_ledger_rel_paths(runner, root: str) -> list[str]:
    """Every DIRTY append-only ledger under ``project-history/``, derived.

    🔴 DERIVED FROM GIT + THE GLOB, NEVER A HAND-KEPT FILENAME LIST. The whole
    class of bug this function closes is "a new ledger was added and nobody
    updated the list" — the exact anti-pattern CLAUDE.md §1 names for
    hand-maintained coverage. ``project-history/*.ndjson`` is already the
    invariant (``.gitattributes`` carries `merge=union` for the same glob,
    because every ledger there is an append-only structured log written by an
    MCP tool and never hand-edited), so asking git which of them are dirty
    covers a ledger added tomorrow with no edit here.
    """
    rc, out, _err = runner(
        ["git", "-C", root, "status", "--porcelain", "--", "project-history"]
    )
    if rc != 0:
        return []
    paths: list[str] = []
    for raw in (out or "").splitlines():
        if not raw.strip():
            continue
        path = _strip_status_code(raw)
        if path.startswith("project-history/") and path.endswith(".ndjson"):
            paths.append(path)
    return sorted(set(paths))


def _drain_ledgers_from_primary(
    runner,
    *,
    root: str,
    dev_branch: str,
    remote: str = "origin",
    verbose: bool = False,
) -> dict[str, Any]:
    """Ship every dirty ``project-history/*.ndjson`` from the PRIMARY checkout.

    🔴 WHY THIS EXISTS — THE RECURRENCE THIS CLOSES (4+ incidents, ~4 months).
    Two append-only ledgers are written to the primary tree by tooling, and
    until now only ONE of them had a way to reach the repo:

        worktree-salvage.ndjson  cleanup Leg 2b commits + FF-pushes it
        auto-improvement.ndjson  `log()` appends … and NOTHING ever commits it

    `auto_improvement.refresh()` only READS the ndjson into its sqlite mirror,
    so every `auto_improvement_log` call left permanent dirt in the primary
    checkout until a human noticed and hand-drained it (see
    `a615d761 chore(ledger): drain the rows stranded on the primary checkout`,
    which diagnosed this correctly on 2026-08-22 and shipped a drain rather
    than the fix). Every previous attempt looked for an ORDERING bug; there was
    none to find, because the stage was missing entirely.

    🔴 AND IT RUNS **AFTER** ``cache_settle``, WHICH IS THE OTHER HALF.
    `_settle_structural_caches` is the LAST thing both integrate and cleanup
    do — after their only commit. Today its two legs only read, so nothing
    leaks; but any future leg that writes would be dirt by construction with no
    stage left behind it. Draining after the settle removes that trap instead
    of leaving it armed for the next person.

    Best-effort by construction: a failure NEVER fails a completed
    integrate/cleanup — the rows are on disk, append-only and idempotent, so
    the next run ships them. `status` says which outcome happened rather than
    collapsing to a silent bool (no-silent-errors).
    """
    from tools.noctus.dev._ledger_push import commit_and_ff_push_ledger  # lazy
    from tools.noctus.dev._ledger_store import flush_pending  # lazy

    # 2026-09-24: the moved ledgers live on origin/ledgers; publish whatever
    # this clone has spooled (e.g. the pre-commit cost drain's publish=False
    # rows). The dev-copy drain below stays until S4 of
    # project-history/roadmaps/ledgers-off-dev-2026-09.md — it ships rows a
    # peer's stale-code writer still leaves in the primary checkout.
    try:
        store_flush = flush_pending(Path(root))
    except Exception as e:  # noqa: BLE001 — best-effort, reported
        store_flush = {"ok": False, "status": "error", "error": str(e)[:200]}

    rel_paths = _dirty_ledger_rel_paths(runner, root)
    if not rel_paths:
        return {"ok": True, "status": "already_clean", "pushed": False, "ledgers": [],
                "ledger_store_flush": store_flush}

    if verbose:
        logger.debug("task_branch: draining %d dirty ledger(s) from primary %s: %s",
                     len(rel_paths), root, rel_paths)

    msg = (
        "chore(ledger): ship the append-only ledger rows written this run\n\n"
        + "\n".join(f"  {p}" for p in rel_paths)
        + "\n\nDrained from the PRIMARY checkout after the structural-cache "
        "settle, so rows the settle itself writes are shipped too. Derived from "
        "`git status -- project-history` + the *.ndjson glob, never a "
        "hand-kept filename list — a ledger added later is covered on arrival."
    )
    result = commit_and_ff_push_ledger(
        runner=runner,
        root=root,
        rel_paths=rel_paths,
        dev_branch=dev_branch,
        remote=remote,
        commit_msg=msg,
        already_committed=False,
        _log_prefix="task_branch.drain",
    )
    result["ledgers"] = rel_paths
    result["ledger_store_flush"] = store_flush
    # 🔴 NORMALISE `pushed` — `commit_and_ff_push_ledger` sets it on the success
    # and already_clean paths but OMITS it on every failure path (see its own
    # result table), so a caller doing `result["pushed"]` KeyErrors exactly when
    # something went wrong. This helper guarantees the key is always present and
    # boolean, so "did the rows ship?" is answerable without knowing which
    # internal branch produced the dict.
    result["pushed"] = bool(result.get("pushed"))
    if not result["pushed"]:
        logger.warning(
            "task_branch.drain: ledger rows NOT pushed (%s) — they stay on disk "
            "and ship next run: %s",
            result.get("error") or result.get("status"), rel_paths)
    return result


def _stash_benign_artifacts(
    runner, wt_path: str, benign: list[str], verbose: bool = False
) -> str | None:
    """Stash the known-benign refresh artifacts before a rebase so the worktree
    is clean. Uses ``git stash push -- <paths>`` (bypasses ``_git()`` since stash
    is not on the safe allowlist — this is an intentional, controlled carve-out
    for known-safe paths only, mirroring the force-remove carve-out in cleanup).

    Returns the stash entry's COMMIT SHA, or None if there was nothing to stash
    or the stash failed (caller falls back to surfacing the files as blocking).
    The SHA — not a flag — because `.git/refs/stash` is one stack shared by every
    worktree, so `stash@{0}` at restore time may be a PEER's entry (see
    `_benign_stash.stash_benign`; it cost a cross-session near-loss on 2026-09-09).

    `label_hint=wt_path` folds THIS worktree's path into the stash message
    (alongside a content fingerprint) so a shared stack carrying 10+ of these
    entries reads as distinguishable per-worktree in `git stash list` — a
    purely cosmetic/operator-legibility improvement; restore/drop stay
    SHA-addressed regardless (see `_benign_stash.stash_message`).
    """
    return _shared_stash_benign(
        lambda *a: runner(["git", "-C", wt_path, *a]),
        benign,
        log_prefix="task_branch.integrate",
        label_hint=wt_path,
    )


def _flip_landed_findings(root: str) -> dict[str, Any]:
    """At landing: every findings-ledger row written `in-progress` for a fix sha that is now on origin/dev becomes
    `fixed` (the construction leg of "fixed means on dev"). Best-effort and loud: a failure is reported, never raised."""
    try:
        from tools.noctus.dev import findings_ledger  # noqa: PLC0415
        return findings_ledger.flip_landed(None, Path(root))
    except Exception as exc:  # noqa: BLE001 - the landing tail must finish; the next sweep/reconcile retries
        return {"ok": False, "flipped": [], "errors": [f"{type(exc).__name__}: {exc}"]}


def _ff_primary_after_integrate(runner, root: str, dev_branch: str, remote: str) -> dict[str, Any]:
    """Fast-forward the primary checkout via `primary_ff` (best-effort: a
    refusal or error is reported in the result, never fails the integrate)."""
    from primary_ff import ff_primary_to_dev  # lazy: mcp/noctusai is on sys.path

    def git(*args: str, timeout: float = 120) -> tuple[int, str, str]:
        rc, out, err = runner(["git", "-C", root, *args])
        return rc, (out or "").strip(), (err or "").strip()

    try:
        return ff_primary_to_dev(root, dev_branch=dev_branch, remote=remote, git=git)
    except Exception as e:  # noqa: BLE001 — never fail a completed integrate
        return {"status": "error", "reason": f"{type(e).__name__}: {e}"}


def _primary_ff_summary(result: dict[str, Any]) -> str:
    from primary_ff import summary_line  # lazy
    return summary_line(result)


def _pop_stash(runner, wt_path: str, ref: str | None, verbose: bool = False) -> None:
    """Restore the auto-stash created by ``_stash_benign_artifacts``, BY SHA.
    Best-effort: a failure is logged but never raises (the integrate already
    completed). A falsy ``ref`` restores nothing — deliberately: a positional
    pop here is the cross-worktree swap this contract exists to prevent."""
    _shared_pop_stash(
        lambda *a: runner(["git", "-C", wt_path, *a]),
        ref,
        log_prefix="task_branch.integrate",
    )


def _commit_ledger_rows_in_worktree(
    runner, wt_path: str, ledger: list[str], verbose: bool = False
) -> str | None:
    """Commit — never stash — dirty ``project-history/*.ndjson`` rows before the
    rebase. The shared stash stack (`.git/refs/stash`, one stack across every
    worktree of this repo) is loss-shaped for append-only ledger data — see
    ``_benign_stash.is_ledger_ndjson``'s docstring for the 2026-09-16 near-loss
    this closes. A ledger row is `is_benign()` too, so without this split it
    silently rode along in the SAME stash as `.claude/cache/*` — safe for a
    cache file (a rebuild), not for the only copy of an append-only fact."""
    return _shared_commit_ledger_rows(
        lambda *a: runner(["git", "-C", wt_path, *a]),
        ledger,
        log_prefix="task_branch.integrate",
    )

# ── env auto-wire (the §5a verification-env recipe, mechanized) ──────────────
# A fresh worktree is a clean git checkout: node_modules/ is gitignored ⇒ ABSENT,
# so a vite build / vitest run inside the worktree fails for want of deps. The
# §5a recipe mirrors the PRIMARY tree's per-package node_modules INTO the
# worktree, then re-points the `@noctusai/{lib,seed}` file:-deps at the WORKTREE's
# own seed copies (the crux — else worktree lib edits are invisible to the build).
# These are all gitignored paths ⇒ the symlinks never get staged (intended).
#
# PRIMARY-CONTAMINATION FIX (2026-07-16 bug, closed 2026-07-20): seed-frontend
# node_modules (nothing ever nests inside them) stay a whole-dir symlink to
# primary — safe. Per-PRODUCT node_modules do NOT: the old scheme whole-dir
# symlinked `wt/products/<slug>/frontend/node_modules` → primary's real
# directory, then created `@noctusai/{lib,seed}` *inside* that path — which,
# because the path resolves THROUGH the symlink, physically wrote the entry
# into the PRIMARY's shared node_modules, re-pointing EVERY worktree fleet-wide
# at whichever worktree wired last. Fix: a product's `node_modules` is now a
# REAL directory *in the worktree*, populated with one symlink per top-level
# primary package (cheap — a symlink, not a copy) EXCEPT the `@noctusai` scope,
# which is always worktree-owned and points at the worktree's own seed copies.
# All writes land inside `wt_root`; the primary directory is read-only input,
# never a write target. A pre-existing STALE whole-dir symlink at the product's
# node_modules path (left over from a worktree wired before this fix, or a
# not-yet-wired peer) is converted to a real directory first (`ensure_real_dir`)
# so nothing lands through it.
#
# The filesystem ops are injected (`FsOps`) so the colocated test drives the
# planner over a tmp_path fixture tree with zero real node_modules. Planning is
# pure (read-only); application happens ONLY under `confirm` and is best-effort —
# every skip is REPORTED (never silent), and a real (non-symlink) node_modules
# already in the worktree is left untouched (never nested, never clobbered).

# FALLBACK ONLY — today's known seed-frontend / @noctusai-repoint pair. The
# live source of truth is DERIVED per product from its own `package.json`
# (`_derive_product_repoints` below): a `file:../../../seed/X/frontend`
# dependency IS the declaration of "this product needs X's node_modules
# mirrored + re-pointed". Hardcoding this list and applying it to every
# product blindly is exactly the "hand-maintained lists drift" anti-pattern
# (§1) — a product that adds a THIRD seed frontend dependency, or one that
# genuinely doesn't need one of the two, would silently mis-wire. These two
# tuples are used ONLY when a product's `package.json` is absent/unreadable/
# malformed (a fixture tree without one, or a product mid-migration) so
# behavior degrades gracefully instead of wiring nothing.
_SEED_FRONTENDS = ("seed/lib/frontend", "seed/framework/frontend")
_NOCTUSAI_REPOINTS = (
    ("@noctusai/lib", "seed/lib/frontend"),
    ("@noctusai/seed", "seed/framework/frontend"),
)


def _derive_product_repoints(primary_root: str, rel_fe: str, fs: "FsOps") -> list[tuple[str, str]]:
    """This product's `@noctusai/*` seed re-points, DERIVED from its OWN
    `package.json` `file:` dependencies — never assumed. A dependency value
    of `file:../../../seed/X/frontend` resolves (relative to `rel_fe`) to
    the repo-relative target `seed/X/frontend`; only deps landing under the
    top-level `seed/` tree are re-pointed (a product's other `file:` deps,
    if any, are none of wire_env's business).

    Falls back to the static `_NOCTUSAI_REPOINTS` default when the
    `package.json` is absent/unreadable/malformed, or declares no seed
    `file:` dep at all — see the module-level comment above these
    constants. `noctus.dev.task_branch`'s own colocated test
    (`test_derive_product_repoints_matches_real_products`) runs THIS
    function against the real repo tree so a future drift between the
    convention and the fallback is caught by CI, not discovered by hand.
    """
    raw = fs.read_text(os.path.join(primary_root, rel_fe, "package.json"))
    if raw is None:
        return list(_NOCTUSAI_REPOINTS)
    try:
        manifest = json.loads(raw)
    except (json.JSONDecodeError, TypeError, ValueError):
        return list(_NOCTUSAI_REPOINTS)
    deps: dict[str, Any] = {}
    for section in ("dependencies", "devDependencies"):
        section_val = manifest.get(section) if isinstance(manifest, dict) else None
        if isinstance(section_val, dict):
            deps.update(section_val)
    out: list[tuple[str, str]] = []
    for name, value in sorted(deps.items()):
        if not isinstance(value, str) or not value.startswith("file:"):
            continue
        target = os.path.normpath(os.path.join(rel_fe, value[len("file:"):]))
        if target.split(os.sep)[0] != "seed":
            continue  # a file:-dep outside seed/ is not wire_env's concern
        out.append((name, target))
    return out or list(_NOCTUSAI_REPOINTS)


def _derive_seed_frontends(primary_root: str, fs: "FsOps") -> list[str]:
    """The set of seed-frontend packages whose `node_modules` gets whole-dir
    mirrored into the worktree — DERIVED as the union of every product's
    `_derive_product_repoints` targets, never a hand-maintained slug list.
    Falls back to the static `_SEED_FRONTENDS` default when no product
    yields any (an empty/product-less tree has nothing to derive FROM)."""
    found: set[str] = set()
    for slug in fs.list_product_frontends(primary_root):
        rel_fe = f"products/{slug}/frontend"
        for _dep, seed_rel in _derive_product_repoints(primary_root, rel_fe, fs):
            found.add(seed_rel)
    return sorted(found) if found else list(_SEED_FRONTENDS)


WIRE_ALL_PRODUCTS = "*"


def _derive_wire_scope(paths: list[str] | None,
                       wire_products: list[str] | None) -> set[str] | None:
    """Which products' `node_modules` a fresh worktree gets overlaid with.
    `None` = every product; a set (possibly empty) = only those slugs.

    WHY A SCOPE (2026-10-09). The per-entry overlay is one symlink per
    top-level package, and wiring EVERY product cost ~5,865 links per
    worktree (8 live worktrees = 46,920) for slices that touched one product
    or none. The slice already declares what it touches — its pointer
    `paths` — so the scope is DERIVED from those, never a second list to keep
    in sync: a path under `products/<slug>/` puts `<slug>` in scope.

    `wire_products` overrides the derivation outright: an explicit slug list,
    or `["*"]` for the old wire-everything behavior (a seed-frontend slice
    that wants to build every consumer). No product paths and no override ⇒
    the empty set: `.env`, the toolkit and seed node_modules are still wired
    (a handful of links); product node_modules are not, and every product
    left out is REPORTED in `skipped` with the exact opt-in — never silent."""
    if wire_products is not None:
        cleaned = {p.strip() for p in wire_products if p and p.strip()}
        return None if WIRE_ALL_PRODUCTS in cleaned else cleaned
    scope: set[str] = set()
    for raw in paths or []:
        parts = Path(str(raw).strip().lstrip("./")).parts
        if len(parts) >= 2 and parts[0] == "products":
            scope.add(parts[1])
    return scope


class FsOps:
    """Filesystem seam for env-wiring — real `os`/`pathlib` by default; the test
    injects a fixture-backed instance so the planner runs over a tmp tree."""

    def exists(self, p: str) -> bool:
        return os.path.lexists(p)

    def is_dir(self, p: str) -> bool:
        return os.path.isdir(p) and not os.path.islink(p)

    def is_symlink(self, p: str) -> bool:
        return os.path.islink(p)

    def list_product_frontends(self, primary_root: str) -> list[str]:
        """slugs of products/<slug>/frontend that exist on the PRIMARY tree."""
        products = os.path.join(primary_root, "products")
        if not os.path.isdir(products):
            return []
        out = []
        for name in sorted(os.listdir(products)):
            if os.path.isdir(os.path.join(products, name, "frontend")):
                out.append(name)
        return out

    def list_dir(self, p: str) -> list[str]:
        """Top-level entry names under `p` (sorted). Used to enumerate a
        primary `node_modules` for the per-entry overlay — see module doc."""
        return sorted(os.listdir(p))

    def symlink(self, target: str, link: str) -> None:
        os.symlink(target, link)

    def read_text(self, p: str) -> str | None:
        """`p`'s text content, or `None` if it does not exist / cannot be
        read — used to derive a product's `@noctusai/*` seed re-points from
        its OWN `package.json` (see `_derive_product_repoints`) instead of
        assuming every product wants the same hand-maintained pair."""
        try:
            return Path(p).read_text(encoding="utf-8")
        except OSError:
            return None

    def write_text(self, p: str, content: str) -> None:
        """Overwrite `p` with `content` — used by the migration-renumber
        mechanism (`_rewrite_migration_self_references`) to update a
        renamed migration's own in-file header self-citation."""
        Path(p).write_text(content, encoding="utf-8")


def _toolkit_lock_mismatch(primary_root: str, wt_root: str) -> str:
    """"" unless BOTH trees carry `mcp/noctusai/node/package-lock.json` and they differ (the shared
    `node_toolchain.lockfile_verdict` rule; an absent lockfile on either side is not a verdict here)."""
    a = Path(wt_root, "mcp", "noctusai", "node")
    b = Path(primary_root, "mcp", "noctusai", "node")
    if not (a / "package-lock.json").is_file() or not (b / "package-lock.json").is_file():
        return ""
    return node_toolchain.lockfile_verdict(a, b)


def _plan_env_wiring(primary_root: str, wt_root: str, fs: FsOps,
                     products: set[str] | None = None) -> tuple[list[dict], list[dict]]:
    """Pure (read-only) planner. Returns (wire, skipped): `wire` = symlink/dir
    specs {link, target, kind} the recipe WOULD create; `skipped` = {link,
    reason} for anything best-effort skipped (absent primary source / a real
    dir already in the worktree / a product outside `products`). Order is
    deterministic: seed node_modules (whole-dir symlink — safe, see module
    doc), then per-product node_modules (per-entry overlay — the
    primary-contamination fix, see module doc) + the two @noctusai
    re-points. The repo-root `.env` is planned FIRST — see
    `_plan_scrubbed_dotenv`. `products` scopes the per-product overlay (`None` =
    every product) — see `_derive_wire_scope`."""
    wire: list[dict] = []
    skipped: list[dict] = []

    def _plan_scrubbed_dotenv() -> None:
        """The repo-root `.env`, which every product frontend AND backend reads.

        WHY THIS IS PART OF wire_env. `.env` is gitignored, so a fresh worktree
        never has one. `createViteConfig` sets `envDir` to the TREE ROOT
        (`seed/framework/frontend/vite.config.factory.ts`), so a product SPA
        started from an unwired worktree gets no `VITE_SUPABASE_*` and
        `createProductSupabase` THROWS INSIDE A MODULE — before React mounts.
        The result is a blank white page with nothing in the console, which
        reads as "the app is broken" rather than "the env is missing". Cost
        ~15 min to diagnose during the igig e2e sweep (2026-09-01).

        🔴 SCRUBBED, NOT SYMLINKED (2026-10-10). It used to be a symlink to
        the primary `.env` — production service-role key included — and on
        2026-10-09 a social-wiring test run from a worktree read those real
        credentials through the seed's `ProductSettings.env_file` and wrote
        into production. The worktree now gets a GENERATED `.env`
        (`env_bootstrap.render_scrubbed_dotenv`): `VITE_*` (public, shipped in
        every bundle) plus every non-secret key, so the SPA still boots. The
        toolkit keeps reading the primary `.env` by path. An existing symlink
        is replaced; a real file without the scrub marker is someone's own
        and is left alone (reported). Gitignored ⇒ it can never be staged."""
        src = os.path.join(primary_root, ".env")
        link = os.path.join(wt_root, ".env")
        if not fs.exists(src):
            skipped.append({"link": link, "reason": f"primary .env absent: {src}"})
            return
        if fs.is_dir(link):
            skipped.append({"link": link, "reason": "real directory at .env path"})
            return
        wire.append({"link": link, "target": src, "kind": "dotenv_scrubbed"})

    def _link_toolkit_node_modules() -> None:
        """`mcp/noctusai/node/node_modules` — the ts-morph runtime the
        lying-loading-state detector's Mode-B AST scan shells out to.

        Same class as `.env`: gitignored, so absent from every fresh worktree,
        and its absence degrades to a WARNING finding rather than an error —
        `test_negative_correct_gate_not_flagged` fails with
        `ts_morph_not_installed` and reads like a detector regression. Nothing
        nests inside it, so a whole-dir symlink is safe.
        """
        rel = os.path.join("mcp", "noctusai", "node", "node_modules")
        src = os.path.join(primary_root, rel)
        link = os.path.join(wt_root, rel)
        node_dir = os.path.join(wt_root, "mcp", "noctusai", "node")
        if fs.is_dir(link) and not fs.is_symlink(link):
            skipped.append({"link": link, "reason": "real node_modules already present in worktree"})
            return
        # By construction (NOC-REMEDIATE[worktree-pglite-node-modules], closed 2026-11-15): a lockfile-identical link
        # when the primary has one, else a LOUD `npm ci --prefix` into the worktree (`node_toolchain.provision`).
        # Never a silent skip, and never a borrowed install that is not what CI's `npm ci` would give this tree.
        if not fs.exists(src):
            wire.append({"link": link, "target": node_dir, "kind": "node_install", "why": (
                f"primary toolkit node_modules absent ({src}) - installing into the worktree instead")})
            return
        mismatch = _toolkit_lock_mismatch(primary_root, wt_root)
        if mismatch:
            wire.append({"link": link, "target": node_dir, "kind": "node_install", "why": mismatch})
            return
        wire.append({"link": link, "target": src, "kind": "node_modules"})

    def _link_toolkit_venv() -> None:
        """`mcp/noctusai/.venv` - the toolkit interpreter `scripts/hooks/pre-push` runs its keepers with.

        Same class as `.env` / node_modules (gitignored, so absent from every fresh worktree; the 3fc8271ae class, 2nd
        instance): without it every pre-push keeper prints 'SKIPPED - no toolkit venv at <wt>/mcp/noctusai/.venv
        (unmeasurable, not a pass)' and the hook that judges the push judges nothing. A venv's scripts carry the PRIMARY's
        absolute paths, so it is symlinked whole (never copied); a real .venv in the worktree is the caller's own."""
        rel = os.path.join("mcp", "noctusai", ".venv")
        src = os.path.join(primary_root, rel)
        link = os.path.join(wt_root, rel)
        if not fs.exists(src):
            skipped.append({"link": link, "reason": (
                f"primary toolkit .venv absent: {src} - the PRIMARY checkout itself was never provisioned; run "
                f"`cd {os.path.join(primary_root, 'mcp', 'noctusai')} && python3 -m venv .venv && "
                f".venv/bin/pip install -r requirements.txt` first")})
            return
        if fs.is_dir(link) and not fs.is_symlink(link):
            skipped.append({"link": link, "reason": "real .venv already present in worktree"})
            return
        wire.append({"link": link, "target": src, "kind": "venv"})

    _plan_scrubbed_dotenv()
    _link_toolkit_node_modules()
    _link_toolkit_venv()

    def _link_whole_node_modules(rel_pkg: str) -> None:
        """Seed-frontend node_modules ONLY. Nothing ever nests inside these
        (unlike products, no `@noctusai` re-point targets them) so a whole-dir
        symlink to primary carries no write-through hazard."""
        src = os.path.join(primary_root, rel_pkg, "node_modules")
        link = os.path.join(wt_root, rel_pkg, "node_modules")
        if not fs.exists(src):
            skipped.append({"link": link, "reason": (
                f"primary node_modules absent: {src} — the PRIMARY checkout "
                f"itself was never provisioned; run `npm install` in "
                f"{os.path.join(primary_root, rel_pkg)} first")})
            return
        if fs.is_dir(link):  # a REAL node_modules already in the worktree — never clobber/nest
            skipped.append({"link": link, "reason": "real node_modules already present in worktree"})
            return
        wire.append({"link": link, "target": src, "kind": "node_modules"})

    def _link_product_node_modules(rel_fe: str) -> bool:
        """Per-entry overlay (the primary-contamination fix). `link_dir`
        becomes a REAL directory in the worktree; every primary top-level
        package gets its own symlink EXCEPT `@noctusai`, wired separately
        below (always worktree-owned) — so no write ever lands through a
        shared symlink into the primary tree.

        Returns whether the worktree will end up with a REAL, populated
        `node_modules` for this product — either overlaid here, or already
        present. `False` means nothing is installed anywhere, and the
        caller must NOT then wire the `@noctusai` re-points (see there)."""
        src = os.path.join(primary_root, rel_fe, "node_modules")
        link_dir = os.path.join(wt_root, rel_fe, "node_modules")
        if not fs.exists(src):
            skipped.append({"link": link_dir, "reason": (
                f"primary node_modules absent: {src} — the PRIMARY checkout "
                f"itself was never provisioned; run `npm install` in "
                f"{os.path.join(primary_root, rel_fe)} first")})
            return False
        if fs.is_dir(link_dir):  # a REAL node_modules already in the worktree
            # (genuine local install, OR an already-overlaid worktree) — never
            # clobber/nest/re-sync.
            skipped.append({"link": link_dir, "reason": "real node_modules already present in worktree"})
            return True
        if fs.is_symlink(link_dir):
            # A stale whole-dir symlink — either left over from the pre-fix
            # scheme, or from a not-yet-re-wired worktree. Convert to a REAL
            # directory FIRST (planned before any entry below, so applied
            # first) so the per-entry links land in the WORKTREE, never
            # write-through into whatever the symlink currently targets.
            wire.append({"link": link_dir, "target": None, "kind": "ensure_real_dir"})
        for entry in fs.list_dir(src):
            if entry == "@noctusai":
                continue  # worktree-owned; wired below via the derived repoints
            if _is_transient_nm_entry(entry):
                continue  # tool scratch (.vite-temp/.cache…): deleted by tooling ⇒ would dangle
            wire.append({"link": os.path.join(link_dir, entry),
                        "target": os.path.join(src, entry), "kind": "node_modules_entry"})
        return True

    # seed packages first (the @noctusai re-points below point INTO the WORKTREE's
    # own copies of these, never through the product node_modules symlink).
    # DERIVED from what products actually declare (`_derive_seed_frontends`),
    # not a hand-maintained slug list.
    for rel_pkg in _derive_seed_frontends(primary_root, fs):
        _link_whole_node_modules(rel_pkg)

    # every product/<slug>/frontend with a primary node_modules → overlay + re-point,
    # each product's OWN `package.json` deciding which seed package(s) it re-points
    # (`_derive_product_repoints`) — never a single fleet-wide assumption.
    for slug in fs.list_product_frontends(primary_root):
        rel_fe = f"products/{slug}/frontend"
        if products is not None and slug not in products:
            skipped.append({"link": os.path.join(wt_root, rel_fe, "node_modules"), "reason": (
                f"outside this slice's wire scope — pass wire_products=['{slug}'] "
                f"(or a path under products/{slug}/) to overlay its node_modules")})
            continue
        has_node_modules = _link_product_node_modules(rel_fe)
        nm = os.path.join(wt_root, rel_fe, "node_modules")
        if not has_node_modules:
            # 🔴 Do NOT wire the @noctusai re-points into a node_modules that
            # does not exist. `_apply_env_wiring` does `os.makedirs` on each
            # link's parent, so planning them here CREATES
            # `node_modules/@noctusai/{lib,seed}` and nothing else — a
            # directory that LOOKS installed while holding two symlinks and
            # zero packages. Measured 2026-09-20: that partial dir satisfied
            # gate_sweep's `node_modules` precondition, so
            # `vite_build:academia-de-reciclagem` ran and failed on
            # `Cannot find module 'tailwindcss'` — a red about the wiring
            # wearing the clothes of a red about the code. Manufacturing a
            # half-state that reads as a whole one is the silent-error shape;
            # skipping loudly is the honest half.
            for dep, _seed_rel in _derive_product_repoints(primary_root, rel_fe, fs):
                skipped.append({"link": os.path.join(nm, dep), "reason": (
                    f"no node_modules to re-point into for {rel_fe} — wiring "
                    f"{dep} alone would manufacture a partial node_modules "
                    f"that reads as installed; run `npm ci` in "
                    f"{os.path.join(primary_root, rel_fe)} first")})
            continue
        for dep, seed_rel in _derive_product_repoints(primary_root, rel_fe, fs):
            link = os.path.join(nm, dep)
            target = os.path.join(wt_root, seed_rel)
            if not fs.exists(target):
                skipped.append({"link": link, "reason": f"worktree seed pkg absent: {target}"})
                continue
            wire.append({"link": link, "target": target, "kind": "@noctusai"})

    return wire, skipped


def _write_scrubbed_dotenv(spec: dict, fs: FsOps) -> dict:
    """Write the worktree's scrubbed `.env` (`env_bootstrap.
    render_scrubbed_dotenv`): replaces a symlink (the old wiring — this is the
    migration), overwrites a previously generated file, refuses a real file
    without the scrub marker (someone's own). Returns the spec, with
    `dropped` key names, or with a `reason` when it refused."""
    from env_bootstrap import SCRUBBED_DOTENV_MARKER, render_scrubbed_dotenv

    link = spec["link"]
    if fs.exists(link) and not fs.is_symlink(link):
        with open(link, encoding="utf-8", errors="replace") as fh:
            if not fh.readline().startswith(SCRUBBED_DOTENV_MARKER):
                return {**spec, "reason": "a real .env without the scrub marker — left alone"}
    content, dropped = render_scrubbed_dotenv(Path(spec["target"]))
    if fs.is_symlink(link):
        os.unlink(link)
    fs.write_text(link, content)
    return {**spec, "dropped": dropped}


def scrub_worktree_dotenvs(primary_root: str, fs: FsOps | None = None) -> dict[str, Any]:
    """Convert every worktree whose `.env` is still a SYMLINK (the pre-
    2026-10-10 wiring — the primary's production secrets) into the scrubbed
    file. Run by the SessionStart sweep, so worktrees created before the fix
    stop carrying production credentials without anyone remembering to
    re-wire them. Only symlinks are touched: a generated file is already
    scrubbed, and a real file without the marker is someone's own.

    Returns `{converted: [paths], failed: [{link, reason}]}` — names and
    paths only, never values."""
    fs = fs or FsOps()
    src = os.path.join(primary_root, ".env")
    wt_dir = os.path.join(primary_root, ".claude", "worktrees")
    out: dict[str, Any] = {"converted": [], "failed": []}
    if not fs.exists(src) or not os.path.isdir(wt_dir):
        return out
    for name in sorted(os.listdir(wt_dir)):
        link = os.path.join(wt_dir, name, ".env")
        if not fs.is_symlink(link):
            continue
        result = _write_scrubbed_dotenv({"link": link, "target": src, "kind": "dotenv_scrubbed"}, fs)
        if "reason" in result:
            out["failed"].append({"link": link, "reason": result["reason"]})
        else:
            out["converted"].append(link)
    return out


def _apply_env_wiring(wire: list[dict], fs: FsOps) -> tuple[list[dict], list[dict]]:
    """`ln -sfn` semantics, best-effort: create each planned symlink; if the link
    path is an existing symlink, replace it (force); if it is a real dir, SKIP
    (never clobber — should already be filtered by the planner, defensive here);
    any OS error is captured into `failed`, never raised. Returns (created, failed).
    `ensure_real_dir` specs (a stale whole-dir symlink being converted to a real
    worktree-owned directory — see `_plan_env_wiring`) are applied in list order
    BEFORE the entry/@noctusai symlinks planned to land under them, so every
    subsequent write lands in a REAL worktree directory — never written through
    a symlink into a shared target (the primary-contamination bug this fixes)."""
    created: list[dict] = []
    failed: list[dict] = []
    for spec in wire:
        link = spec["link"]
        try:
            if spec.get("kind") == "dotenv_scrubbed":
                created_or_failed = _write_scrubbed_dotenv(spec, fs)
                (created if "reason" not in created_or_failed else failed).append(created_or_failed)
                continue
            if spec.get("kind") == "node_install":
                tc = node_toolchain.provision(Path(spec["target"]).parents[2])
                (created if tc.ok else failed).append({**spec, "source": tc.source, **({} if tc.ok else {"reason": tc.reason})})
                continue
            if spec.get("kind") == "ensure_real_dir":
                if fs.is_symlink(link):
                    os.unlink(link)
                os.makedirs(link, exist_ok=True)
                created.append(spec)
                continue
            if fs.is_dir(link):
                failed.append({**spec, "reason": "real directory at link path — skipped"})
                continue
            if fs.is_symlink(link):
                os.unlink(link)  # `ln -sfn`: replace an existing symlink
            os.makedirs(os.path.dirname(link), exist_ok=True)
            fs.symlink(spec["target"], link)
            created.append(spec)
        except OSError as e:
            failed.append({**spec, "reason": f"{type(e).__name__}: {e}"})
    return created, failed


def wire_harness_worktree_frontend_env(
    primary_root: str, wt_root: str, fs: "FsOps | None" = None,
) -> dict[str, Any]:
    """Frontend env for a worktree the HARNESS created (Agent-tool isolation) -
    one that never went through `action='start'`, so nothing wired it.

    Measured 2026-11-17: in such a tree `vite build` for a product failed with
    `Could not resolve '@vitejs/plugin-react-swc'` / `[postcss] ENOENT:
    tailwindcss`. The vite config factory + postcss config live in the
    WORKTREE's `seed/framework/frontend/`, which had no `node_modules`, and the
    engineer's hand-made whole-dir symlink of the product's `node_modules`
    cannot help it (Node resolves a config's imports from the config's own
    directory). Fix by construction: link the seed frontends' `node_modules`
    (whole-dir, safe - nothing nests inside) and convert any hand-made
    whole-dir PRODUCT symlink into the per-entry overlay (so `@noctusai/*` is
    worktree-owned and no write lands in the primary). A product with no
    hand-made link stays unwired (scope = a slice's own paths, `_derive_wire_scope`);
    `task_branch action='start' paths=[products/<slug>/..]` wires it.
    Idempotent, best-effort, never raises. Returns {wired, skipped, failed}."""
    fs = fs or FsOps()
    stale = {
        slug for slug in fs.list_product_frontends(primary_root)
        if fs.is_symlink(os.path.join(wt_root, "products", slug, "frontend", "node_modules"))
    }
    plan, skipped = _plan_env_wiring(primary_root, wt_root, fs, stale)
    # only the frontend pieces: the hook must not rewrite .env / venv / toolkit here
    plan = [w for w in plan if w.get("kind") not in ("dotenv_scrubbed", "venv", "node_install")
            and "node_modules" in str(w.get("link", ""))]
    created, failed = _apply_env_wiring(plan, fs)
    return {"wired": created, "skipped": skipped, "failed": failed, "products": sorted(stale)}


def _compact_wire_list(items: list[dict], *, sample_n: int = 5) -> dict[str, Any]:
    """Compact a `would_wire`/`wired`/`skipped` list to `{count, sample}`.

    A real repo's `wire_env` run enumerates every top-level package in every
    product frontend's `node_modules` — ~18,840 entries / ~1.2MB on the
    live fleet — which overflows the caller's tool-result budget on EVERY
    `action='start' wire_env=True` call, dry-run or not. The full list
    survives on disk (see `_write_wire_env_report`) so nothing is actually
    lost; pass `verbose=True` on the tool to get the full lists back inline
    instead of this compact form."""
    return {"count": len(items), "sample": items[:sample_n]}


def _write_wire_env_report(primary_root: str, slug: str, report: dict[str, Any]) -> str:
    """Persist the FULL wire_env plan/result to a gitignored per-repo file —
    `.claude/cache/wire-env-reports/<slug>.json` (the same `.claude/cache/`
    gitignore leg the keeper-mirror caches already use) — so the compact
    tool-result stays small without losing the detail. Overwritten on each
    call for that slug (last-run-only; the point is recoverability, not
    history). Returns the absolute path written."""
    out_dir = os.path.join(primary_root, ".claude", "cache", "wire-env-reports")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"{slug}.json")
    payload = {**report, "written_at": datetime.now(timezone.utc).isoformat()}
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)
    return out_path


def _settle_structural_caches(verbose: bool = False) -> dict[str, Any]:
    """Settle the Tier-1 SHARED structural caches against the at-rest primary
    tree at the end of a cross-tree integrate/cleanup.

    ``noc-graph`` lives in the worktree-shared ``.git/noctusai/cache/``
    (cache-portable-architecture); ``auto-improvement`` is per-tree since
    2026-09-22 (Tier 1a), so settling it here only refreshes the PRIMARY's
    own slot and can no longer flip a worktree's. During the
    worktree↔primary handoff the SAME shared cache is written from two working
    trees, so its stored ``aggregate_source_sha`` can briefly reflect a
    transient tree-state the at-rest primary tree does not match — surfacing as
    a noc-graph-stale warning right after a clean integrate. Both refreshes are
    ONLY-STALE (source-sha guarded ⇒ a no-op when already coherent) and
    BEST-EFFORT (a failure NEVER fails the integrate/cleanup; the
    ``check_all_cache_freshness`` keeper stays the net). Returns a small report
    for observability. See the s1 surface "noc-graph Tier-1 shared-cache
    coherence after cross-tree integrate/cleanup" (2026-05-30).
    """
    report: dict[str, Any] = {}
    try:
        from tools.noctus.dev import noc_graph_cache as _ng
        r = _ng.refresh(force=False)
        report["noc_graph"] = {"ok": True, "status": r.get("status"),
                               "source_sha": r.get("source_sha") or r.get("aggregate_source_sha")}
    except Exception as e:  # best-effort: never block teardown on a cache refresh
        if verbose:
            logger.debug("task_branch settle: noc-graph refresh skipped: %s", e)
        report["noc_graph"] = {"ok": False, "error": str(e)}
    try:
        from tools.noctus.dev import auto_improvement as _ai
        r = _ai.refresh(force=False)
        report["auto_improvement"] = {"ok": True, "status": r.get("status"),
                                      "source_sha": r.get("source_sha")}
    except Exception as e:
        if verbose:
            logger.debug("task_branch settle: auto-improvement refresh skipped: %s", e)
        report["auto_improvement"] = {"ok": False, "error": str(e)}
    return report


def _default_migration_collision_check(abs_wt_path: str) -> list[dict]:
    """Production default for the `action='integrate'` migration-collision
    gate — the REAL, unmodified keeper, scoped to the worktree that just
    rebased. Lazy import (mirrors `_settle_structural_caches` / the
    `REPO_ROOT` import elsewhere in this file) so a plain `status`/`start`
    call never pays the compliance-module import cost."""
    from .compliance import check_migration_number_collision
    return check_migration_number_collision(repo_root=Path(abs_wt_path))


# ── Migration-number-collision RENUMBER (mechanism, not a wall) ──────────────
#
# THE PRINCIPLE (owner, 2026-09-23): gates are safety nets behind a mechanism,
# never a wall an agent steers by. Before this, a post-rebase collision
# BLOCKED integrate outright — six hand-done "renumber NNN→MMM" commits
# (46e19ef79, 31f3dad23, 16fefbc8e, 9c4210eed, a8fe01f44, 4b8ba18fc) are the
# evidence the block was routine, not exceptional: concurrent worktrees pick
# the same next number, the block fires, a human renumbers by hand, re-runs.
# This automates exactly that hand-done shape for the one case that is safe
# to automate — see `_migration_collision_candidates`'s docstring for why the
# scope stops there.
#
# WHY BLOCKING STAYS THE FLOOR. Three shapes are deliberately left to the
# existing block rather than guessed at:
#   1. Ambiguous on-disk collisions (0, or 2+, non-ours siblings for the same
#      number) — no principled default for "which file wins".
#   2. A Leg B (cross-branch, not-yet-merged) finding with no on-disk sibling
#      in THIS worktree — nothing to renumber against yet; renumbering
#      preemptively against an unmerged sibling could race that sibling's own
#      renumber and produce a NEW collision.
#   3. Applied-ness that cannot be established (no Supabase credentials, a
#      network failure, or the product is out of `migrate_product`'s catalog
#      scope) — renumbering a migration already applied to a live DB would
#      orphan its `schema_migrations` row silently; "cannot tell" must never
#      collapse to "assume safe".
_MIGRATION_NUM_RE = re.compile(r"^(\d{3,4})_")


def _migration_slug_from_directory(directory: str) -> str | None:
    """``products/<slug>/backend/migrations`` -> ``<slug>``; `None` for
    anything else (e.g. a dialect-mirror subdirectory like `migrations/
    sqlite/`) — no renumber is attempted for those, they fall through to the
    existing block."""
    parts = directory.split("/")
    if len(parts) == 4 and parts[0] == "products" and parts[2:] == ["backend", "migrations"]:
        return parts[1]
    return None


def _migration_collision_candidates(
    fs: "FsOps", abs_wt_path: str, introduced_migrations: list[str], relevant: list[dict],
) -> list[dict]:
    """Renumberable collisions among THIS branch's own introduced migrations.

    Re-derives from what is ACTUALLY on disk in this worktree (post-rebase)
    rather than parsing the gate finding's prose `issue` string — the finding
    is a directory-scoped SIGNAL that something collides; this narrows it to
    the deterministic single-file case: exactly one on-disk sibling, claiming
    the same number, that THIS branch did NOT introduce. Zero or 2+ such
    siblings is ambiguous and is left unresolved (see the module comment
    above `_MIGRATION_NUM_RE`)."""
    flagged_dirs = {str(f.get("file", "")).rstrip("/") for f in relevant}
    introduced_set = set(introduced_migrations)
    candidates: list[dict] = []
    for rel in introduced_migrations:
        directory, _, basename = rel.rpartition("/")
        if directory not in flagged_dirs:
            continue
        m = _MIGRATION_NUM_RE.match(basename)
        if not m:
            continue
        number = m.group(1)
        abs_dir = os.path.join(abs_wt_path, directory)
        if not fs.is_dir(abs_dir):
            continue
        try:
            entries = fs.list_dir(abs_dir)
        except OSError:
            continue
        siblings = [
            e for e in entries
            if e != basename and e.endswith(".sql")
            and _MIGRATION_NUM_RE.match(e)
            and _MIGRATION_NUM_RE.match(e).group(1) == number
            and f"{directory}/{e}" not in introduced_set
        ]
        if len(siblings) == 1:
            candidates.append({
                "directory": directory, "old_name": basename,
                "old_number": number, "colliding_with": siblings[0],
                "all_entries": entries,
            })
    return candidates


def migration_number_collisions(listing: dict[str, list[str]], introduced: list[str]) -> list[dict]:
    """PURE tree-based sibling of `check_migration_number_collision` Leg A (the on-disk duplicate scan),
    for a tree that is NOT checked out (`release_steward.deliverable` item 3 reads the composed tree via
    `git ls-tree`). `listing` = {migrations dir: [file names in that tree]}; `introduced` = the repo-relative
    `.sql` paths the branch adds. A collision = one number claimed by 2+ DIFFERENT names in a directory
    where at least one claimant is introduced (a pair of OTHER branches' files is theirs to resolve - the
    2026-09-28 scoping). Honors the keeper's `_ACCEPTED_MIGRATION_DUPLICATES`. Uses `_MIGRATION_NUM_RE`."""
    from .compliance import _ACCEPTED_MIGRATION_DUPLICATES
    by_dir: dict[str, set[str]] = {}
    for rel in introduced:
        directory, _, name = rel.rpartition("/")
        by_dir.setdefault(directory, set()).add(name)
    clashes: list[dict] = []
    for directory, mine in sorted(by_dir.items()):
        by_number: dict[str, list[str]] = {}
        for name in sorted(set(listing.get(directory, [])) | mine):
            m = _MIGRATION_NUM_RE.match(name)
            if m and name.endswith(".sql"):
                by_number.setdefault(m.group(1), []).append(name)
        parts = directory.split("/")
        product = parts[1] if len(parts) > 1 and parts[0] == "products" else ""
        for number, names in sorted(by_number.items()):
            if len(names) > 1 and set(names) & mine and (product, number) not in _ACCEPTED_MIGRATION_DUPLICATES:
                clashes.append({"directory": directory, "number": number, "names": names})
    return clashes


def _next_free_migration_number(entries: list[str], width: int) -> str:
    """`max(NN) + 1` over what is ACTUALLY on disk in this one directory
    right now (post-rebase == the authoritative merged state for THIS
    source) — zero-padded to match the existing file-name width. Does not
    consult unmerged sibling branches (see module comment, shape 2) —
    the same residual race `noctus.dev.next_migration_number`'s own
    docstring names for its "local branches" source, inherent to any
    number picked before a push actually lands."""
    numbers = [int(mm.group(1)) for e in entries if (mm := _MIGRATION_NUM_RE.match(e))]
    nxt = (max(numbers) + 1) if numbers else 1
    return str(nxt).zfill(width)


def _rewrite_migration_self_references(
    fs: "FsOps", abs_path: str, old_stem: str, new_stem: str,
    old_number: str, new_number: str,
) -> None:
    """Best-effort in-file rename: swap the file's OWN old filename-stem and
    bare number for the new ones, wherever they appear as a whole word inside
    ITS OWN content (header comments like `-- Migration 057 --` / inline
    self-citations like `` `057` ``). Scoped to THIS FILE ONLY — cross-file
    references (service docstrings, tests, LGPD-WARNINGS.md entries, as the
    historical hand-done renumbers show) are a human follow-up this
    mechanism deliberately does not attempt; see the module comment above
    `_MIGRATION_NUM_RE`."""
    content = fs.read_text(abs_path)
    if content is None:
        return
    new_content = re.sub(rf"\b{re.escape(old_stem)}\b", new_stem, content)
    new_content = re.sub(rf"\b{re.escape(old_number)}\b", new_number, new_content)
    if new_content != content:
        fs.write_text(abs_path, new_content)


_BRANCH_REF_TEXT_SUFFIXES = (".py", ".ts", ".tsx", ".js", ".sql", ".md", ".json",
                             ".yaml", ".yml", ".toml", ".txt", ".ini", ".cfg")


def _rewrite_branch_references(
    fs: "FsOps", abs_wt_path: str, branch_files: list[str], skip_rel: str,
    old_stem: str, new_stem: str,
) -> list[str]:
    """Rewrite the renumbered migration's OLD filename stem (`217_x`) to the
    new one (`218_x`) — whole-word, exact — in the text files THIS BRANCH
    changed (its own tests, verify_db_guards entries, docs). 2026-10-09: the
    renumber left a branch's own test still naming `217_x.sql`, so the slice
    went red right after a "successful" auto-renumber (N≥3 in one day).
    Only the stem (never the bare number — too ambiguous across files), only
    files in this branch's own diff (never another slice's code). Returns the
    rewritten repo-relative paths."""
    pat = re.compile(rf"\b{re.escape(old_stem)}\b")
    touched: list[str] = []
    for rel in branch_files:
        if rel == skip_rel or not rel.endswith(_BRANCH_REF_TEXT_SUFFIXES):
            continue
        abs_path = os.path.join(abs_wt_path, rel)
        content = fs.read_text(abs_path)
        if content is None or not pat.search(content):
            continue
        fs.write_text(abs_path, pat.sub(new_stem, content))
        touched.append(rel)
    return touched


def _renumber_one_migration(
    runner, fs: "FsOps", wt_path: str, abs_wt_path: str, directory: str,
    old_name: str, new_number: str, verbose: bool,
    branch_files: list[str] | None = None,
) -> dict[str, Any]:
    """`git mv` + in-file self-reference rewrite + a scoped commit — the
    mechanical half of one renumber. `_git(runner, ..., cwd=wt_path)` is
    called directly (bypassing `_git()`'s allowlist deliberately), the same
    idiom `_benign_stash.commit_ledger_rows` already uses for `add`/`commit`
    — `mv`/`add`/`commit` are not on `_ALLOWED_GIT` (push/rebase/worktree
    stay the only high-level surface); this is the SAME narrow, path-scoped
    escape hatch, not a widening of what `task_branch` can push or rewrite."""
    old_rel = f"{directory}/{old_name}"
    old_stem = old_name[:-4] if old_name.endswith(".sql") else old_name
    old_number = old_stem.split("_", 1)[0]
    rest = old_stem[len(old_number) + 1:]
    new_stem = f"{new_number}_{rest}"
    new_name = f"{new_stem}.sql"
    new_rel = f"{directory}/{new_name}"
    rc, out, err = _git(runner, "mv", old_rel, new_rel, cwd=wt_path)
    if rc != 0:
        return {"ok": False, "old": old_rel, "new": new_rel,
                "error": f"git mv failed: {(err or out).strip()}"}
    _rewrite_migration_self_references(
        fs, os.path.join(abs_wt_path, new_rel), old_stem, new_stem, old_number, new_number)
    refs = _rewrite_branch_references(
        fs, abs_wt_path, branch_files or [], old_rel, old_stem, new_stem)
    rc, out, err = _git(runner, "add", "--", new_rel, *refs, cwd=wt_path)
    if rc != 0:
        return {"ok": False, "old": old_rel, "new": new_rel,
                "error": f"git add failed: {(err or out).strip()}"}
    msg = f"chore(migration): renumber {old_number}→{new_number} after rebase [auto]"
    # `old_rel` MUST be in the pathspec: `git mv` staged its deletion, and a
    # pathspec-limited commit naming only `new_rel` leaves that deletion staged
    # but uncommitted — the pushed branch then carries BOTH numbers.
    rc, out, err = _git(runner, "commit", "-m", msg, "--", old_rel, new_rel, *refs, cwd=wt_path)
    if rc != 0:
        return {"ok": False, "old": old_rel, "new": new_rel,
                "error": f"git commit failed: {(err or out).strip()}"}
    if verbose:
        logger.debug("task_branch.integrate: renumbered %s -> %s (auto)", old_rel, new_rel)
    return {"ok": True, "old": old_rel, "new": new_rel,
            "old_number": old_number, "new_number": new_number,
            "references_rewritten": refs}


def _default_migration_applied_check(product: str, filename: str, abs_wt_path: str) -> str:
    """Production default for the renumber gate's applied-ness question —
    reuses `migrate_product`'s own dry-run listing (`confirm=False`, never
    applies anything) scoped to exactly this one filename, rather than
    hand-rolling a second `schema_migrations` query path. Returns
    `'applied' | 'pending' | 'unknown'` — `'unknown'` for anything that is
    not a clean `dry_run` result (missing credentials, a stale/dirty tree,
    the product out of catalog scope, a query error): the caller treats
    `'unknown'` exactly like `'applied'` for safety (never renumber on an
    unverifiable answer), but reports the distinct reason."""
    from .migrate_product import migrate_product
    try:
        result = migrate_product(
            product, confirm=False, target=filename, worktree_path=abs_wt_path,
        )
    except Exception:
        return "unknown"
    if result.get("status") != "dry_run":
        return "unknown"
    if filename in (result.get("skipped_already_applied") or []):
        return "applied"
    if filename in (result.get("pending") or []):
        return "pending"
    return "unknown"


def _attempt_migration_renumber(
    *, runner, fs: "FsOps", wt_path: str, abs_wt_path: str,
    introduced_migrations: list[str], relevant: list[dict],
    applied_check_fn: "Callable[[str, str, str], str] | None", verbose: bool,
    branch_files: list[str] | None = None,
) -> dict[str, Any]:
    """Best-effort collision resolver for `action='integrate'`. For each
    deterministic renumberable collision (`_migration_collision_candidates`)
    whose file is confirmed NOT YET applied to any DB, `git mv`s it to the
    next free number in its own directory and commits. Ambiguous shapes and
    unverifiable applied-ness land in `unresolved` (never guessed at) so the
    caller keeps blocking with a message naming the exact reason — never a
    silent renumber-or-not coin flip."""
    candidates = _migration_collision_candidates(fs, abs_wt_path, introduced_migrations, relevant)
    renumbered: list[dict] = []
    unresolved: list[dict] = []
    if not candidates:
        # The gate fired but no candidate matched the deterministic shape —
        # e.g. a Leg B cross-branch warning with nothing on disk to renumber
        # against, or 2+ competing on-disk siblings (module comment, shapes
        # 1/2 above `_MIGRATION_NUM_RE`).
        return {"renumbered": renumbered, "unresolved": [{
            "reason": "no deterministic one-ours/one-theirs on-disk collision "
                      "found among this branch's introduced migrations — see "
                      "migration_collision_findings for the raw gate output.",
        }]}
    for cand in candidates:
        product = _migration_slug_from_directory(cand["directory"])
        old_full = f"{cand['directory']}/{cand['old_name']}"
        if not product:
            unresolved.append({**cand, "reason": f"could not derive a product slug from "
                                                    f"{cand['directory']!r}"})
            continue
        verdict = "unknown"
        if applied_check_fn is not None:
            try:
                verdict = applied_check_fn(product, cand["old_name"], abs_wt_path)
            except Exception as exc:
                verdict = "unknown"
                if verbose:
                    logger.debug("task_branch.integrate: applied_check_fn raised for %s: %s",
                                 old_full, exc)
        if verdict == "applied":
            unresolved.append({**cand, "reason": (
                f"{old_full} is already applied to a live DB — renumbering it "
                "would orphan its schema_migrations row. Renumber the OTHER "
                f"(colliding) file, {cand['colliding_with']!r}, by hand instead.")})
            continue
        if verdict != "pending":
            unresolved.append({**cand, "reason": (
                f"applied-ness of {old_full} could not be established (no "
                "Supabase credentials resolved, a network failure, or the "
                "product is out of migrate_product's catalog scope). One-call "
                f"fix: run `noctus.dev.migrate_product(product={product!r}, "
                "confirm=False)` yourself to see the dry-run verdict, then "
                "re-run integrate.")})
            continue
        width = len(cand["old_number"])
        new_number = _next_free_migration_number(cand["all_entries"], width)
        result = _renumber_one_migration(
            runner, fs, wt_path, abs_wt_path, cand["directory"], cand["old_name"],
            new_number, verbose, branch_files=branch_files)
        if result["ok"]:
            renumbered.append({**cand, **result})
        else:
            unresolved.append({**cand, "reason": result["error"]})
    return {"renumbered": renumbered, "unresolved": unresolved}


# ── Merged-tip verification (mechanism 2) ─────────────────────────────────
#
# THE PRINCIPLE (same owner directive as the renumber mechanism above): per-
# branch green is not integration green. Fifteen `fix(ci): green the merged
# tip` commits are the evidence — a branch that was green on ITS OWN base
# still broke CI once rebased onto what everyone else had landed meanwhile.
#
# Reuses `noctus.dev.gate_sweep` UNCHANGED — it already derives the right
# gate SET from a diff against `base_ref`, runs each gate as its own
# subprocess, and classifies harness-invalid/harness-suspect failures. This
# mechanism adds exactly two things gate_sweep itself does not: an OVERALL
# wall-clock time-box (gate_sweep's own `timeout=` is PER-GATE), and the
# "is this red actually caused by THIS branch, or merely something its own
# `seed/` change fanned out to on a product it never touched" distinction —
# see `_merged_tip_red_is_new`.
def _merged_tip_red_is_new(gate_name: str, scope: dict | None) -> bool:
    """True iff `gate_name`'s failure is plausibly caused by THIS branch's
    own diff — never a pre-existing (or fleet-wide-fanout-only) red.

    `scope` is `gate_sweep`'s own returned scope dict (`products` = directly
    diffed `products/<slug>/...` paths; `seed_fleet_wide` = this branch
    touched `seed/`, which fans a product's gate out to EVERY active
    product regardless of whether THIS branch touched it). A product gate
    born ONLY from that fan-out — not itself in `scope['products']` — is
    presumptively unrelated to this branch, the same "the collision belongs
    to whoever merges second, not whoever committed first" reasoning
    `check_migration_number_collision`'s Leg A/B split already applies one
    layer up. `mcp_toolkit_tests` / `kb_sync_verify` / `claude_md_router`
    only ever appear in `gate_sweep`'s scope when THIS branch's own diff
    touched `mcp/` or the doc surface directly, so those are always "new"
    when present. Missing/malformed `scope` degrades conservatively to
    "new" — an unverifiable relationship must never silently un-block."""
    if not scope:
        return True
    if gate_name.startswith("vitest:") and "/" in gate_name:
        return True  # a seed vitest root: directly in scope of a seed diff
    if gate_name.startswith(("pytest:", "vite_build:", "e2e:", "vitest:")):
        slug = gate_name.split(":", 1)[1]
        if slug in (scope.get("products") or []):
            return True
        if scope.get("seed_fleet_wide"):
            return False  # pulled in ONLY by this branch's own seed/ fan-out
        return True  # neither directly touched nor fanned-out — conservative
    return True


def ensure_merged_tip_frontend_env(
    primary_root: str, wt_root: str, products: set[str], fs: "FsOps | None" = None,
) -> dict[str, Any]:
    """Make the vitest/vite gates of the TOUCHED products measurable in the
    merged-tip worktree instead of reported UNMEASURED (2026-10-24: a worktree
    has no node_modules, so `vitest:<slug>` was harness-invalid, the integrate
    went through, and CI went red on a page harness the branch had outgrown).

    Idempotent per-entry overlay from the PRIMARY checkout's installed
    `node_modules` - tops up a missing OR partial (only wire_env's `@noctusai`
    links) directory, never replacing a real entry; `@noctusai/*` always points
    at the WORKTREE's seed copy so the branch's own seed change is what is
    tested. Seed frontends touched via `seed/` get their whole-dir link when
    absent. Nothing here is tracked (node_modules is gitignored); a product
    whose primary has no install is reported in `skipped` with the remedy."""
    fs = fs or FsOps()
    linked: list[str] = []
    skipped: list[dict[str, str]] = []
    for slug in sorted(products):
        rel_fe = f"products/{slug}/frontend"
        src = os.path.join(primary_root, rel_fe, "node_modules")
        dst = os.path.join(wt_root, rel_fe, "node_modules")
        if not fs.exists(os.path.join(wt_root, rel_fe, "package.json")):
            continue
        if not fs.exists(src):
            skipped.append({"product": slug, "reason": (
                f"primary has no node_modules at {src} - run `npm ci` there")})
            continue
        if fs.is_symlink(dst):
            os.unlink(dst)
        os.makedirs(dst, exist_ok=True)
        for entry in fs.list_dir(src):
            if entry == "@noctusai" or _is_transient_nm_entry(entry):
                continue
            link = os.path.join(dst, entry)
            if fs.exists(link):
                continue
            fs.symlink(os.path.join(src, entry), link)
            linked.append(link)
        for dep, seed_rel in _derive_product_repoints(primary_root, rel_fe, fs):
            link = os.path.join(dst, dep)
            target = os.path.join(wt_root, seed_rel)
            if fs.exists(target) and not fs.exists(link):
                os.makedirs(os.path.dirname(link), exist_ok=True)
                fs.symlink(target, link)
                linked.append(link)
    for rel_pkg in _derive_seed_frontends(primary_root, fs):
        src = os.path.join(primary_root, rel_pkg, "node_modules")
        link = os.path.join(wt_root, rel_pkg, "node_modules")
        if fs.exists(src) and fs.is_dir(os.path.join(wt_root, rel_pkg)) and not fs.exists(link):
            fs.symlink(src, link)
            linked.append(link)
    return {"linked_count": len(linked), "skipped": skipped}


def _frontend_env_preparer(primary_root: str | None, fs: "FsOps | None" = None):
    """The ONE definition of the `prepare_gates` seam: top up the frontend env
    of exactly the products owning a frontend gate in the spec list about to
    run. Used by the merged-tip sweep AND the dev baseline run, so the two
    trees can never be measured under different harnesses (2026-10-24: the
    baseline had none, so every FE red was `inconclusive` and un-classifiable
    as pre-existing)."""
    from .gate_sweep import frontend_gate_products  # lazy import

    def _prepare(root: Path, specs: list) -> dict[str, Any]:
        try:
            return ensure_merged_tip_frontend_env(
                _resolve_primary_root(primary_root), str(root),
                frontend_gate_products(specs, root), fs)
        except OSError as exc:  # never crash integrate; gates then report harness_invalid honestly
            return {"error": f"{type(exc).__name__}: {exc}"}

    return _prepare


def _default_merged_tip_check(abs_wt_path: str, dev_ref: str,
                              timeout: int = _gate_budget.DEFAULT_OVERALL_CEILING_S,
                              runner=None, fs: "FsOps | None" = None,
                              primary_root: str | None = None) -> dict[str, Any]:
    """Production default for the `action='integrate'` merged-tip gate —
    the REAL, unmodified `noctus.dev.gate_sweep`, scoped to `dev_ref` (the
    ref THIS worktree just rebased onto) and run against the just-rebased
    worktree. Lazy import (mirrors `_default_migration_collision_check`).

    Each gate gets its OWN declared budget (`gate_budget.resolve_gate_budget`,
    sized from observed durations: SW 1100s, seed/lib 700s, mcp full 900s...; one retry on timeout),
    and gates run in parallel, so wall-clock ~ the largest budget. `timeout`
    is only the runaway CEILING over the whole phase (the pre-2026-10-19
    flat 90s shared deadline timed out every big suite and integrated them
    as "unmeasured"). A gate that would start after the ceiling is reported
    `ran=False` ("time-box exceeded") and, if in scope, blocks like a timeout
    (`_timed_out_in_scope_gates`)."""
    from .gate_sweep import gate_sweep  # lazy import

    _prepare = _frontend_env_preparer(primary_root, fs)

    attempts: dict[str, dict[str, Any]] = {}
    # The deadline-boxed runner is a REAL subprocess runner: admit it through
    # the machine-wide heavy slot explicitly (an injected runner is otherwise
    # ungated — the 2026-11-04 bypass). KB § PATTERNS/devops/hardware-admission-budget.md
    from . import hw_admission as _hw
    res = gate_sweep(base_ref=dev_ref, repo_root=abs_wt_path, prepare_gates=_prepare,
                     run_gate=_deadline_boxed_run_gate(timeout, attempts_log=attempts),
                     admit=_hw.shared_deadline_admit(integrate_slot_wait_s()),
                     verdict_cache=True)
    if isinstance(res, dict):
        # per-gate attempt counts + durations/budgets, so wall-clock is visible
        res["gate_attempts"] = attempts
        res["frontend_env"] = res.get("env_prepared")
    return res


#: How long an integrate's merged-tip gates may QUEUE for the machine-wide heavy
#: slot, shared by all of them (2026-11-04, noctusai-04 integrate 6: each gate
#: gave up after heavy_slot's own 1800 s while another session's 9 predeploys
#: took turns, and the integrate ended `waiting_for_slot` for a human to
#: relaunch). One generous wall-clock, FIFO by ticket: a sweep waits its turn
#: instead of re-rolling. Override: NOCTUS_INTEGRATE_SLOT_WAIT_S.
INTEGRATE_SLOT_WAIT_S_DEFAULT = 4 * 3600


def integrate_slot_wait_s() -> float:
    raw = os.environ.get("NOCTUS_INTEGRATE_SLOT_WAIT_S")
    if raw is None or not raw.strip():
        return float(INTEGRATE_SLOT_WAIT_S_DEFAULT)
    try:
        v = float(raw)
    except ValueError as exc:
        raise ValueError(f"NOCTUS_INTEGRATE_SLOT_WAIT_S={raw!r} is not a number of seconds") from exc
    if v <= 0:
        raise ValueError(f"NOCTUS_INTEGRATE_SLOT_WAIT_S={raw!r} must be > 0")
    return v


class _ActiveClock:
    """Seconds during which at least one of this sweep's gates was RUNNING.

    2026-11-04 (noctusai-04, a fleet-wide train integrate came back
    gate_timeout with 6 gates never run): the overall ceiling was a plain
    wall-clock deadline set when the runner was built. Since 3685d3126 every
    gate waits for the machine-wide heavy slot BEFORE this runner is called,
    so slot-WAIT time was charged to the ceiling. At max_heavy=1 a
    ~25-gate integrate could not fit in 3600 s, and admission turned the
    ceiling into a guaranteed timeout. The ceiling exists to stop RUNAWAY
    work, so it counts only running time. Slot waiting is bounded by
    heavy_slot's own wait_s, and a gate never admitted reports
    waiting_for_slot (inconclusive), never "time-box exceeded"."""

    def __init__(self, now=None):
        import threading
        import time as _time
        self._now = now or _time.monotonic
        self._lock = threading.Lock()
        self._running = 0
        self._since = 0.0
        self._acc = 0.0

    def elapsed(self) -> float:
        with self._lock:
            return self._acc + ((self._now() - self._since) if self._running else 0.0)

    def start(self) -> None:
        with self._lock:
            if self._running == 0:
                self._since = self._now()
            self._running += 1

    def stop(self) -> None:
        with self._lock:
            self._running -= 1
            if self._running == 0:
                self._acc += self._now() - self._since


def _deadline_boxed_run_gate(timeout: int, budgets: dict[str, int] | None = None,
                             attempts_log: dict[str, dict[str, Any]] | None = None,
                             clock: "_ActiveClock | None" = None):
    """gate_sweep `run_gate` seam: per-gate budget (`resolve_gate_budget`,
    capped by what is left of the overall ceiling `timeout`). A gate that
    would start after the ceiling reports `exit_code=None` (never ran)
    instead of silently blowing the time-box.

    A gate that TIMED OUT (no verdict) is retried ONCE with the extended limit
    (`gate_budget.retry_budget`, still capped by the remaining ceiling); a gate
    that FAILED (non-zero exit) is never retried. Two timeouts stay a timeout
    (`exit_code=None`) - never green. Per-gate attempts are recorded in
    `attempts_log[gate] = {attempts, durations_s, budgets_s, timed_out_final}`.

    The ceiling runs on an `_ActiveClock`: it only advances while ≥1 gate of
    this sweep is running, never while gates wait for the hardware slot."""
    from .gate_sweep import _default_run_gate  # lazy import

    active = clock or _ActiveClock()
    ceiling = max(1, timeout)

    def _boxed_run_gate(spec):
        rec = {"attempts": 0, "durations_s": [], "budgets_s": []}
        if attempts_log is not None:
            attempts_log[spec.gate] = rec
        remaining = ceiling - active.elapsed()
        if remaining <= 0:
            return (None, "merged-tip verification time-box exceeded before this gate ran", 0.0)
        budget = _gate_budget.resolve_gate_budget(spec.gate, budgets, files=_gate_budget.test_files(list(getattr(spec, "argv", None) or [])))
        res = None
        for attempt in (1, 2):
            if attempt == 2:
                remaining = ceiling - active.elapsed()
                if remaining < 1:
                    break
                budget = _gate_budget.retry_budget(budget)
            limit = max(1, int(min(budget, remaining)))
            active.start()
            try:
                res = _default_run_gate(spec, timeout=limit)
            finally:
                active.stop()
            rec["attempts"] += 1
            rec["durations_s"].append(round(float(res[2]), 2))
            rec["budgets_s"].append(limit)
            if not (res[0] is None and _gate_budget.is_timeout_summary(res[1])):
                break  # a verdict (pass OR fail), or a non-timeout harness fault: no retry
        rec["timed_out_final"] = bool(res and res[0] is None and _gate_budget.is_timeout_summary(res[1]))
        return res

    return _boxed_run_gate


# ── Dev baseline for a red merged tip (2026-10-09, verdict-channel integrity) ──
# A directly-touched product's red always reads "new" (`_merged_tip_red_is_new`
# has no baseline). noc-4 measured the failure mode: e2e:social-wiring blocked
# a branch while plain origin/dev failed the SAME specs (10 vs 5), all
# `page.goto` load timeouts at load 36-40. Before blocking, the red gates are
# re-run ONCE against a detached origin/dev checkout. Gate-level granularity:
# a gate is rerun whole (gate_sweep exposes no failing-test ids to narrow by).
def _timed_out_in_scope_gates(merged_tip_result: dict[str, Any] | None) -> list[dict[str, str]]:
    """In-scope merged-tip gates that produced NO verdict because time ran out
    (own timeout, or the overall ceiling hit before they started). "Silence is
    not a pass": these BLOCK the integrate unless explicitly accepted.

    Out of scope (keep the old non-blocking UNMEASURED handling): harness-invalid
    / harness-suspect gates, synthetic never-runnable entries (unmapped_diff,
    mcp_untested_change), and a product gate pulled in ONLY by this branch's
    own `seed/` fan-out (`_merged_tip_red_is_new` False). Seed test roots
    (`pytest:seed/...`) are directly in scope of a seed diff."""
    scope = (merged_tip_result or {}).get("scope")
    out = []
    for g in (merged_tip_result or {}).get("gates", []) or []:
        if g.get("exit_code") is not None or g.get("harness_suspect") or g.get("harness_invalid"):
            continue
        if not _gate_budget.is_timeout_summary(g.get("summary")):
            continue
        name = str(g.get("gate", ""))
        prefix, _, rest = name.partition(":")
        seed_root = prefix in ("pytest", "vitest") and "/" in rest
        if not seed_root and not _merged_tip_red_is_new(name, scope):
            continue
        out.append({"gate": name, "why": str(g.get("summary"))[:80]})
    return out


def _unmeasured_gates(merged_tip_result: dict[str, Any] | None) -> list[dict[str, str]]:
    """Merged-tip gates this integrate did NOT judge: never ran (time-box spent,
    harness preflight failed) or ran without a verdict (timeout) or on a suspect
    harness. They don't block — but a bare "integrated" read as "verified"
    (2026-10-10: every social-wiring change integrated with its 191s suite
    unmeasured in the 90s box, and the message never said so). Named in the
    result + message so the reader knows CI is their verdict."""
    out = []
    for g in (merged_tip_result or {}).get("gates", []) or []:
        if g.get("ran") and g.get("exit_code") is not None and not g.get("harness_suspect"):
            continue
        why = str(g.get("summary") or ("harness suspect" if g.get("harness_suspect") else "did not run"))
        out.append({"gate": str(g.get("gate", "?")), "why": why[:80]})
    return out


def _baseline_outcome(entry: dict[str, Any] | None) -> tuple[str, str]:
    """(outcome, why) for one gate entry from `run_gates_named`:
    green | red | inconclusive. Only a gate that RAN on a valid harness and
    exited non-zero without a harness_suspect is a trustworthy `red`."""
    if not entry:
        return "inconclusive", "gate has no spec in the baseline tree"
    if not entry.get("ran"):
        return "inconclusive", str(entry.get("summary") or "gate did not run")
    if entry.get("exit_code") == 0:
        return "green", ""
    if entry.get("harness_suspect"):
        return "inconclusive", "harness suspect: " + str(entry["harness_suspect"].get("signature"))
    return "red", str(entry.get("summary") or "")


def _gate_product_slugs(gate_names: list[str]) -> set[str]:
    return {n.split(":", 1)[1] for n in gate_names
            if n.startswith(("pytest:", "vite_build:", "e2e:")) and "/" not in n.split(":", 1)[1]}


def _failing_tests_note(gates: list[dict[str, Any]]) -> str:
    """Name the failing vitest tests of red gates (the engineer's next action)."""
    parts = [f"{g.get('gate')}: " + "; ".join(g["failing_tests"][:12])
             for g in gates if g.get("failing_tests")]
    return (" Failing tests - " + " | ".join(parts)) if parts else ""


def _default_doc_staleness_check(abs_wt_path: str, rev_range: str) -> list[dict]:
    """The SAME keeper the pre-push hook runs (`doc_staleness.check_range`)."""
    from .doc_staleness import check_range  # lazy import
    return check_range(Path(abs_wt_path), rev_range)


def _default_decision_audit(abs_wt_path: str, base: str, slice_id: str) -> dict:
    """Executor decision-rights audit on the merge path (contract decision-log §10): WARN-only, with telemetry."""
    from tools.noctus.dev.decision_log import merge_path_audit  # lazy import
    return merge_path_audit(Path(abs_wt_path), slice_id=slice_id, base=base)


def format_doc_staleness_block(issues: list[dict], rev_range: str) -> str:
    """Fast-fail text: the exact docs + the trailer template, like the hook prints."""
    docs = sorted({str(i.get("doc", "?")) for i in issues})
    lines = [f"DOC-STALENESS - code changed under docs that were not updated ({rev_range}):"]
    lines += [f"  - {i.get('issue', i)}" for i in issues]
    lines.append("Update the listed docs, or amend a commit with a trailer per doc that is still accurate:")
    lines += [f"  Docs-Reviewed: {d} - <why it is still accurate>" for d in docs]
    return "\n".join(lines)


def _default_merged_tip_baseline(
    gate_names: list[str], dev_ref: str, *, run, fs: "FsOps", primary_root: str,
    worktrees_dir: str = ".claude/worktrees", timeout: int = _gate_budget.DEFAULT_OVERALL_CEILING_S,
    run_gates=None,
) -> dict[str, Any]:
    """Re-run ONLY `gate_names` against `dev_ref` in ONE ephemeral detached
    worktree (shared by all gates), env-wired with the scoped wiring
    (exactly the products of the failing gates — never the fleet), removed in
    a `finally`. Never raises; `{status, dev_sha, gates{name:{outcome,why}},
    worktree, worktree_removed, error?}`."""
    from . import _worktree_staleness as _wts

    out: dict[str, Any] = {"status": "error", "dev_ref": dev_ref, "gates": {},
                           "worktree": None, "worktree_removed": None}

    def git(*a, cwd=None):
        return _git(run, *a, cwd=cwd)

    dev_sha = _resolve(git, dev_ref)
    if not dev_sha:
        out["error"] = f"cannot resolve {dev_ref}"
        return out
    out["dev_sha"] = dev_sha
    wt = os.path.join(primary_root, worktrees_dir, f"{_wts.BASELINE_WORKTREE_PREFIX}{dev_sha[:9]}")
    rc, o, e = git("worktree", "add", "--detach", wt, dev_sha)
    if rc != 0:
        out["error"] = f"baseline worktree add failed: {(e or o).strip()}"
        return out
    out["worktree"] = wt
    try:
        would, skipped = _plan_env_wiring(primary_root, wt, fs, _gate_product_slugs(gate_names))
        created, failed = _apply_env_wiring(would, fs)
        out["wired"] = len(created)
        out["wire_skipped"] = len(skipped) + len(failed)
        admit_kw: dict[str, Any] = {}
        if run_gates is None:
            from .gate_sweep import run_gates_named as run_gates  # lazy import
            from . import hw_admission as _hw
            admit_kw["admit"] = _hw.shared_deadline_admit(integrate_slot_wait_s())  # real runner => queued heavy slot
        attempts: dict[str, dict[str, Any]] = {}
        res = run_gates(wt, list(gate_names),
                        run_gate=_deadline_boxed_run_gate(timeout, attempts_log=attempts),
                        prepare_gates=_frontend_env_preparer(primary_root, fs),
                        **admit_kw, **({"verdict_cache": True} if "admit" in admit_kw else {}))
        out["frontend_env"] = res.get("env_prepared")
        out["gate_attempts"] = attempts
        by_name = {g["gate"]: g for g in res.get("gates", [])}
        for n in gate_names:
            outcome, why = _baseline_outcome(by_name.get(n))
            out["gates"][n] = {"outcome": outcome, "why": why}
        out["status"] = "ok"
    except Exception as exc:  # never crash integrate; the caller keeps blocking
        out["error"] = f"{type(exc).__name__}: {exc}"
    finally:
        rrc, ro, re_ = git("worktree", "remove", wt)
        out["worktree_removed"] = rrc == 0
        if rrc != 0:
            out["remove_error"] = (
                f"baseline worktree NOT removed ({(re_ or ro).strip()}); "
                f"`git worktree remove {wt}` — the SessionStart sweep also reclaims it")
            logger.warning("task_branch baseline: %s", out["remove_error"])
    return out


# ── KB-counts regeneration at integrate (mechanism 3) ─────────────────────
#
# THE PRINCIPLE (same owner directive): `scripts/hooks/pre-commit` step 2
# used to mutate + auto-stage the KB derived-count blocks (02-LANDSCAPE.md's
# product/schema/tool counts, etc.) on EVERY commit to a feature branch. Two
# parallel worktrees that never touch the same PROSE still wrote DIFFERENT
# snapshots of the SAME derived numbers into their own history, colliding at
# merge time (auto-improvement 2026-09-14; the merge-driver patch at
# 0d95a7250 papered over the conflict shape rather than the cause). The
# pre-commit hook now regenerates the mutating way ONLY on `dev` itself
# (`--check`-only elsewhere, see the hook's own § 2 comment); THIS is the
# other half — `integrate` regenerates once, on the REBASED tip, and commits
# the result as its OWN scoped commit before push, mirroring the migration-
# renumber commit's `add`/`commit`-via-`runner` idiom above.
def _default_regenerate_kb_counts(abs_wt_path: str) -> dict[str, Any]:
    """Production default: shells out to the WORKTREE's OWN `cli.py
    --update-kb-counts --worktree-path <abs_wt_path>` — the SAME subprocess
    idiom `scripts/hooks/pre-commit` step 2 already uses — rather than
    calling `tools.kb_sync.update_kb_counts()` in-process, which reads the
    module-level `settings.REPO_ROOT` this long-running MCP server process
    is fixed at (the primary checkout); mutating that global in place to
    point at a worktree, from inside a live server, would leak across every
    OTHER concurrent call this process ever serves."""
    import subprocess

    from settings import resolve_test_python

    py = resolve_test_python()
    cli = os.path.join(abs_wt_path, "mcp", "noctusai", "cli.py")
    try:
        proc = subprocess.run(
            [py, cli, "--update-kb-counts", "--worktree-path", abs_wt_path],
            capture_output=True, text=True, timeout=120,
        )
    except (subprocess.SubprocessError, OSError) as exc:
        return {"ok": False, "error": str(exc)}
    return {"ok": proc.returncode == 0, "exit_code": proc.returncode,
            "stdout": proc.stdout, "stderr": proc.stderr}


def _regenerate_and_commit_kb_counts(
    runner, wt_path: str, abs_wt_path: str,
    regenerate_fn: "Callable[[str], dict[str, Any]]", verbose: bool,
) -> dict[str, Any]:
    """Regenerate KB derived counts on the rebased tip and commit them as
    ONE clean, path-scoped commit before push. Best-effort by construction —
    a regen or commit failure is REPORTED (`ok=False`), never raised; the
    caller treats it exactly like `settle_fn` (never blocks a clean
    integrate on a side-channel failure)."""
    try:
        regen = regenerate_fn(abs_wt_path)
    except Exception as exc:  # never let the regenerator crash integrate
        return {"ok": False, "error": str(exc), "committed": False}
    rc, out, err = _git(runner, "status", "--porcelain", "--",
                            "KNOWLEDGE-BASE/", "CLAUDE.md", cwd=wt_path)
    if rc != 0:
        return {"ok": False, "error": f"git status failed: {(err or out).strip()}",
                "committed": False, "regenerate": regen}
    paths: list[str] = []
    for line in (out or "").splitlines():
        if not line.strip():
            continue
        path = line[3:].strip() if len(line) > 3 and line[2] == " " else line.strip()
        paths.append(path)
    if not paths:
        return {"ok": True, "committed": False, "paths": [], "regenerate": regen}
    def _discard() -> dict[str, Any]:
        # 2026-10-09: a failed add/commit used to leave these DERIVED paths
        # staged, so the next retry's rebase was refused ("Your index contains
        # uncommitted changes") — they are regenerated on the rebased tip anyway.
        return _shared_discard_derived(
            lambda *a: runner(["git", *a], cwd=wt_path), paths,
            log_prefix="task_branch.integrate")

    rc, out, err = _git(runner, "add", "--", *paths, cwd=wt_path)
    if rc != 0:
        return {"ok": False, "error": f"git add failed: {(err or out).strip()}",
                "committed": False, "paths": paths, "regenerate": regen,
                "discard": _discard()}
    msg = "chore(kb-counts): regenerate derived counts at integrate [auto]"
    rc, out, err = _git(runner, "commit", "-m", msg, "--", *paths, cwd=wt_path)
    if rc != 0:
        return {"ok": False, "error": f"git commit failed: {(err or out).strip()}",
                "committed": False, "paths": paths, "regenerate": regen,
                "discard": _discard()}
    if verbose:
        logger.debug("task_branch.integrate: committed KB-counts regen (%d file(s)): %s",
                     len(paths), paths)
    return {"ok": True, "committed": True, "paths": paths, "regenerate": regen}


class PointerOps:
    """The branch-tree pointer lifecycle, owned by the git lifecycle.

    `task_branch` is the one tool that KNOWS when a branch is forked, landed on
    dev, and torn down, so it writes the pointer transitions itself:

        start     → append `on_going` (the collision-zone claim)
        integrate → update `integrated-worktree-live` + the POST-REBASE commit
        cleanup   → update `shipped`

    Before 2026-09-23 none of these ran: every session appended and closed
    pointers by hand, forgot, and `check_branch_tree_mirror` (pre-push) or the
    ship-consent manifest caught it later: a gate standing in for a missing
    mechanism. Worse, `integrate` rebases, so a hand-recorded `commit` never
    lands on dev, and `session_end_sweep`'s healer could never prove the branch
    integrated. Pointers stayed `on_going` for months.

    Best-effort by construction: a pointer failure is REPORTED in the result
    (`pointer` key), never raised. The git lifecycle succeeding is the primary
    outcome, and the keeper `check_stale_branch_pointers` is the safety net if
    this mechanism ever misses. Writes use push_dev=False except `start`: the
    trailing `_drain_ledgers_from_primary` ships integrate/cleanup rows, while
    a claim must be visible on dev immediately.
    """

    def latest(self, branch: str) -> dict | None:
        from tools.noctus.dev import branch_pointer as bp
        return bp._latest_per_branch(bp._read_dev_ledger()).get(branch)

    def latest_checked(self, branch: str) -> "tuple[dict | None, dict]":
        """`latest` plus how the ledger was read (`store_ok` False = origin/ledgers unreadable, dev copy only)."""
        from tools.noctus.dev import branch_pointer as bp
        rows, status = bp.read_dev_ledger_status()
        return bp._latest_per_branch(rows).get(branch), status

    def append(self, **kw: Any) -> dict[str, Any]:
        from tools.noctus.dev import branch_pointer as bp
        return bp.append(**kw)

    def update(self, **kw: Any) -> dict[str, Any]:
        from tools.noctus.dev import branch_pointer as bp
        return bp.update(**kw)


_TERMINAL_POINTER_STATUSES = frozenset({"shipped", "canceled", "stale"})


def _pointer_transition(
    ops: "PointerOps | None", *, branch: str, status: str,
    commit: str | None = None, notes: str, publish: bool = False,
) -> dict[str, Any]:
    """Move an existing non-terminal pointer to `status`. Never raises.

    `publish=True` pushes the row to origin/ledgers AT ONCE instead of spooling
    it for a later drain. The TERMINAL `shipped` transition must publish: the
    spool is flushed by a detached best-effort job, and a row that never gets
    flushed leaves the pointer `integrated-worktree-live` with its worktree
    gone, which the pre-push stale-pointer gate then (correctly) refuses."""
    if ops is None:
        return {"status": "skipped", "reason": "no pointer ops (test/custom runner)"}
    try:
        prev = ops.latest(branch)
        if prev is None:
            return {"status": "no_pointer",
                    "reason": f"{branch} has no branch-tree pointer to transition"}
        if prev.get("status") in _TERMINAL_POINTER_STATUSES:
            return {"status": "already_terminal", "pointer_status": prev.get("status")}
        res = ops.update(branch=branch, status=status, commit=commit,
                         notes=notes, push_dev=publish)
        if res.get("ok"):
            out = {"status": "updated", "pointer_status": status,
                   "commit": (res.get("row") or {}).get("commit")}
            push = res.get("push")
            if publish and isinstance(push, dict) and not push.get("ok", True):
                # Spooled locally but NOT on origin/ledgers: say so loudly.
                out["published"] = False
                out["publish_error"] = str(push.get("error", "publish failed"))[:200]
            elif publish:
                out["published"] = True
            return out
        return {"status": "error", "error": res.get("error", "update failed")}
    except Exception as e:  # noqa: BLE001 — reported, never blocks the git lifecycle
        logger.warning("task_branch: pointer transition for %s failed: %s", branch, e)
        return {"status": "error", "error": str(e)[:300]}


def _pointer_claim(
    ops: "PointerOps | None", *, branch: str, base_ref: str, commit: str,
    wt_path: str, slug: str, project: str | None, brief: str | None,
    paths: list[str] | None, agent: str | None, role: str | None, parent: str | None,
) -> dict[str, Any]:
    """Append the `on_going` claim for a fresh branch unless one is already live."""
    if ops is None:
        return {"status": "skipped", "reason": "no pointer ops (test/custom runner)"}
    try:
        prev = ops.latest(branch)
        if prev is not None and prev.get("status") not in _TERMINAL_POINTER_STATUSES:
            return {"status": "already_claimed", "pointer_status": prev.get("status")}
        res = ops.append(
            branch=branch, base=base_ref, commit=commit, worktree=wt_path,
            role=role or "orchestrator", agent=agent or "self-branch",
            parent=parent or "dev", paths=list(paths or []), status="on_going",
            brief=brief or f"self-branch {slug}", project=project, push_dev=True,
        )
        if res.get("ok"):
            row = res.get("row") or {}
            return {"status": "claimed", "project": row.get("project"),
                    "pushed": bool((res.get("push") or {}).get("ok"))}
        return {"status": "error", "error": res.get("error", "append failed")}
    except Exception as e:  # noqa: BLE001 — reported, never blocks the fork
        logger.warning("task_branch: pointer claim for %s failed: %s", branch, e)
        return {"status": "error", "error": str(e)[:300]}


POST_INTEGRATE_LOG = "noc-post-integrate.log"


POST_INTEGRATE_LOCK = "noc-post-integrate.lock"
POST_INTEGRATE_RERUN = "noc-post-integrate.rerun"
_POST_INTEGRATE_MAX_PASSES = 3


def run_post_integrate(primary_root: str | None = None, dev_branch: str = "dev",
                       remote: str = "origin", tail: Callable[[], dict[str, Any]] | None = None,
                       ) -> dict[str, Any]:
    """COALESCED post-integrate tail (2026-10-09): at most ONE runs at a time.

    Six sessions integrating concurrently each spawned a settle; they thrashed
    (one noc-graph build took 198 s under contention vs 25 s alone, a whole
    settle 1026–2202 s). The settle is only-stale + source_sha-guarded, so a
    single pass AFTER the latest integrate covers every earlier one: a job that
    finds the lock held drops a "rerun requested" marker and exits
    (`coalesced`); the holder loops while the marker reappears (bounded), and
    re-checks it after releasing the lock so a late request is never lost.
    `tail` is the test seam (default: settle then ledger drain)."""
    import fcntl

    root = Path(_resolve_primary_root(primary_root))
    git_dir = root / ".git" if (root / ".git").is_dir() else root
    rerun = git_dir / POST_INTEGRATE_RERUN
    run_tail = tail or (lambda: _post_integrate_tail(str(root), dev_branch, remote))
    passes: list[dict[str, Any]] = []
    while True:
        lock = open(git_dir / POST_INTEGRATE_LOCK, "w")
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            lock.close()
            rerun.touch()
            return {"status": "coalesced", "passes": passes,
                    "reason": "a post-integrate job is already running; it will re-run once"}
        try:
            for _ in range(_POST_INTEGRATE_MAX_PASSES):
                rerun.unlink(missing_ok=True)
                passes.append(run_tail())
                if not rerun.exists():
                    break
        finally:
            lock.close()
        # A request that landed between our last check and the unlock.
        if not rerun.exists() or len(passes) >= _POST_INTEGRATE_MAX_PASSES:
            return {"status": "done", "passes": passes, **(passes[-1] if passes else {})}


def _post_integrate_tail(primary_root: str, dev_branch: str, remote: str) -> dict[str, Any]:
    """One pass, in its required order: structural cache settle, THEN the
    primary-checkout ledger drain (see `_drain_ledgers_from_primary` — a drain
    before the settle could not ship what the settle writes). Never raises."""
    out: dict[str, Any] = {}
    try:
        out["cache_settle"] = _settle_structural_caches()
    except Exception as e:  # noqa: BLE001
        out["cache_settle"] = {"ok": False, "error": f"{type(e).__name__}: {e}"}
    try:
        out["ledger_drain"] = _drain_ledgers_from_primary(
            _default_run_local, root=_resolve_primary_root(primary_root),
            dev_branch=dev_branch, remote=remote)
    except Exception as e:  # noqa: BLE001
        out["ledger_drain"] = {"ok": False, "error": f"{type(e).__name__}: {e}"}
    try:
        out["worktree_sweep"] = _sweep_merged_worktrees(_resolve_primary_root(primary_root))
    except Exception as e:  # noqa: BLE001
        out["worktree_sweep"] = {"ok": False, "error": f"{type(e).__name__}: {e}"}
    return out


def _sweep_merged_worktrees(primary_root: str) -> dict[str, Any]:
    """Reclaim merged worktrees after every integrate, not only at session
    start (2026-10-10: long-lived sessions dispatching agents for hours piled
    up 25 merged worktrees between starts). Reuses the SessionStart hook's
    `sweep` (same flock, same min-age/lock/dirty/mtime guards) by path."""
    import importlib.util
    root = Path(primary_root)
    hook = root / "scripts" / "hooks" / "claude-session-start-worktree-sweep.py"
    if not hook.exists():
        return {"ok": False, "skipped": "sweep hook not found", "path": str(hook)}
    spec = importlib.util.spec_from_file_location("_noc_worktree_sweep", hook)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return {"ok": True, "summary": mod.sweep(root) or "nothing to reclaim"}


def _spawn_post_integrate(primary_root: str, dev_branch: str, remote: str) -> dict[str, Any]:
    """Start `run_post_integrate` DETACHED (own session; stdout/stderr to
    `<primary>/.git/noc-post-integrate.log`) and return at once — the caller's
    result says `scheduled` + the log path, never a silent drop."""
    import sys
    cli = Path(__file__).resolve().parents[3] / "cli.py"
    git_dir = Path(primary_root) / ".git"
    log_path = (git_dir if git_dir.is_dir() else Path(primary_root)) / POST_INTEGRATE_LOG
    with open(log_path, "a", encoding="utf-8") as log:
        log.write(f"\n=== post-integrate {datetime.now(timezone.utc).isoformat()} "
                  f"dev={dev_branch} remote={remote}\n")
        log.flush()
        proc = subprocess.Popen(
            [sys.executable, str(cli), "--task-branch-post-integrate",
             "--task-branch-post-dev-branch", dev_branch,
             "--task-branch-post-remote", remote],
            cwd=primary_root, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
            start_new_session=True, close_fds=True)
    return {"status": "scheduled", "pid": proc.pid, "log": str(log_path)}


def _ownership_skip(*, abs_wt: str, branch: str, primary_root: str, pointer_fn, caller: str | None,
                    auto: bool, session_state: "Callable[[str], str] | None") -> dict[str, Any] | None:
    """Why this teardown must NOT happen, or None when it is the caller's to do.

    A worktree is not the caller's to remove when
      (1) another session that is not dead claims it (`primary_write_guard` claims, written by
          `harness_claim_worktree`; liveness from the steward registry, `unknown` counts as live) - and an
          unreadable/corrupt claims file counts as OWNED, never as "no claims";
      (2) its branch is a declared long-lived steward branch (branch-tree pointer role 'steward');
      (3) its branch pointer belongs to ANOTHER session that is not dead - on the AUTO path always, and on a DIRECT
          cleanup whenever the caller is not that pointer's session (the pointer's own session keeps the old,
          explicit behaviour);
      (4) AUTO only, fail closed: the pointer store was not fully readable, or there is neither a pointer (with a
          session) nor a claim by the caller to say whose it is.
    2026-11-10: the guardian's `landed slug=agents` removed another session's integration worktree and local ref
    while that session still worked there. A DIRECT cleanup with an unreadable pointer store still proceeds (an
    explicit act; the lifecycle verdict is never failed over a pointer failure)."""
    from tools.noctus.dev import primary_write_guard as _pwg
    here = os.path.realpath(abs_wt)
    state_of = session_state or (lambda _s: "unknown")
    claims, claims_status = _pwg.read_claims_status(primary_root)
    if claims_status == "unreadable":
        return {"status": "skipped_owned", "cwd_removed": False,
                "owner": {"session_id": None, "source": "claims_unreadable"},
                "reason": (f"the worktree claims file is unreadable or corrupt, so ownership of {abs_wt} cannot be ruled out: "
                           "left alone (fix .claude/cache/session-worktrees.json or release the claim)")}
    caller_claims_it = False
    for sid, claim in sorted(claims.items()):
        if os.path.realpath(str(claim.get("worktree", ""))) != here:
            continue
        if sid == caller:
            caller_claims_it = True
            continue
        state = state_of(sid)
        if state != "dead":
            return {"status": "skipped_owned", "cwd_removed": False,
                    "owner": {"session_id": sid, "source": "worktree_claim", "state": state,
                              "claimed_at": claim.get("claimed_at")},
                    "reason": (f"worktree {abs_wt} is claimed by session {sid[:12]} ({state}) - not the caller's to "
                               "remove; the owner tears it down, or releases the claim (harness_claim_worktree release)")}
    if pointer_fn is None:
        return None
    unreadable: str | None = None
    ptr = None
    try:
        checked = getattr(pointer_fn, "latest_checked", None)
        if checked is not None:
            ptr, status = checked(branch)
            if not status.get("store_ok", True):
                unreadable = str(status.get("error") or "origin/ledgers unreadable; answered from the dev copy")
        else:
            ptr = pointer_fn.latest(branch)
    except Exception as e:  # noqa: BLE001
        ptr, unreadable = None, f"{type(e).__name__}: {e}"
    if unreadable and auto:
        # Fail CLOSED on the auto path: a steward branch is exactly what a stale/failed read hides. Only the DELETION is
        # skipped; the git lifecycle verdict (landed/integrated) is unaffected.
        return {"status": "skipped_owned", "cwd_removed": False,
                "owner": {"session_id": None, "source": "pointer_store_unreadable", "branch": branch},
                "reason": (f"cannot prove {branch} is not a long-lived steward branch: the branch-tree pointer store was "
                           f"not fully readable ({unreadable[:120]}); worktree and ref left alone - re-run cleanup once it is")}
    if unreadable:
        logger.warning("task_branch: pointer store unreadable for a direct cleanup of %s (proceeding): %s", branch, unreadable)
        ptr = None
    if ptr and ptr.get("role") == "steward":
        owner = ptr.get("session")
        if auto or owner != caller:
            return {"status": "skipped_owned", "cwd_removed": False,
                    "owner": {"session_id": owner, "source": "steward_branch", "branch": branch},
                    "reason": (f"{branch} is a long-lived STEWARD branch (branch-tree pointer role 'steward'): its "
                               "worktree and ref outlive any single landing" +
                               ("" if auto else " - only the owning session may clean it up"))}
    pointer_session = (ptr or {}).get("session")
    if (ptr and pointer_session and pointer_session != caller
            and ptr.get("status") not in _TERMINAL_POINTER_STATUSES):
        pstate = state_of(pointer_session)
        if pstate != "dead":
            return {"status": "skipped_owned", "cwd_removed": False,
                    "owner": {"session_id": pointer_session, "source": "pointer_session", "state": pstate, "branch": branch},
                    "reason": (f"{branch}'s branch-tree pointer belongs to session {str(pointer_session)[:12]} ({pstate}), "
                               "not the caller: the owner cleans its own worktree (explicit cleanup), or the "
                               "SessionStart sweep reclaims it once idle")}
    if auto and not unreadable and not caller_claims_it and not pointer_session:
        # nothing says whose this is (no pointer carrying a session, no claim by the caller): undeterminable -> not ours
        return {"status": "skipped_owned", "cwd_removed": False,
                "owner": {"session_id": None, "source": "no_pointer", "branch": branch},
                "reason": (f"cannot determine who owns {branch}: no branch-tree pointer with a session and no claim by the "
                           "caller; left alone (an explicit cleanup by the owner, or the SessionStart sweep, reclaims it)")}
    return None


def _auto_cleanup_after_integrate(
    runner, wt_path: str, slug: str, task_branch_fn, kwargs: dict[str, Any], *,
    branch: str | None = None, pointer_fn=None, caller: str | None = None,
    session_state: "Callable[[str], str] | None" = None,
) -> dict[str, Any]:
    """Run `cleanup` for a just-integrated worktree iff it is clean.

    Dirty (real, non-gitignored) work => SKIP with the reason: cleanup would
    refuse anyway; checking first keeps the integrate result honest and spares
    the pointer a pointless transition. Never raises, never fails the integrate.
    """
    try:
        abs_wt = _absolute_wt_path(wt_path, _resolve_primary_root(kwargs.get("primary_root")))
        owned = _ownership_skip(
            abs_wt=abs_wt, branch=branch or f"{kwargs.get('branch_prefix', 'feat/')}{slug}",
            primary_root=_resolve_primary_root(kwargs.get("primary_root")), pointer_fn=pointer_fn,
            caller=caller or os.environ.get(_steward.SESSION_ENV), auto=True, session_state=session_state)
        if owned:
            return owned
        if _is_dirty_excluding_gitignored(runner, abs_wt):
            return {"status": "skipped", "cwd_removed": False,
                    "reason": "worktree has uncommitted changes - left in place; the "
                              "SessionStart sweep reclaims it once clean and idle"}
        # the nested cleanup gets the EXACT branch and the worktree that was just checked: it never re-resolves
        # the slug (a collision could point it at a different worktree) and refuses on any mismatch
        res = task_branch_fn(action="cleanup", slug=slug, confirm=True, branch=branch, checked_worktree=abs_wt, **kwargs)
    except Exception as e:  # best-effort: a landed integrate must still report success
        return {"status": "error", "cwd_removed": False, "reason": f"{type(e).__name__}: {e}"}
    ok = res.get("status") == "cleaned"
    pointer = res.get("pointer")
    pointer_closed = (isinstance(pointer, dict) and (
        pointer.get("status") in {"already_terminal", "skipped"}
        or (pointer.get("status") == "updated" and pointer.get("published") is not False)))
    out = {"status": res.get("status"), "cwd_removed": ok, "pointer": pointer,
           "pointer_closed": pointer_closed if ok else None,
           "worktree_removed": bool(res.get("worktree_removed")),
           "branch_deleted": bool(res.get("branch_deleted")),
           "reason": res.get("error") or res.get("reason") or res.get("message", "")}
    if ok and not pointer_closed:
        out["reason"] = ("POINTER NOT CLOSED: worktree+branch are gone but the branch-tree "
                         f"pointer did not reach shipped ({pointer}); it stays "
                         "integrated-worktree-live and the pre-push gate will refuse - run "
                         "noctus.dev.session_end_sweep")
    return out


# Pointer agents that mean "no dispatched engineer" (tech-lead inline work):
# `_pointer_claim` defaults agent to "self-branch"; the orchestrator/tech-lead
# claim under their own names. Any other pointer agent (backend-engineer, ...)
# is a dispatched engineer and its slice MUST be scored before it lands.
_INLINE_POINTER_AGENTS = frozenset({"self-branch", "tech-lead", "orchestrator", "orchestrator-operator"})


def _default_slice_scores_reader() -> list[dict]:
    """Rows of slice-scores.ndjson (dev copy U origin/ledgers). Raises on a
    store error so an unreadable ledger is never read as 'nothing scored'."""
    from tools.noctus.dev._ledger_store import read_ledger_text
    from tools.noctus.dev.dispatch_token_log import _slice_scores_path
    path = _slice_scores_path()
    text, err = read_ledger_text(path.name, path)
    if err:
        raise RuntimeError(f"slice-scores ledger unreadable: {err}")
    rows: list[dict] = []
    for ln in text.splitlines():
        ln = ln.strip()
        if ln:
            try:
                rows.append(json.loads(ln))
            except json.JSONDecodeError:
                continue
    return rows


def slice_unscored_riders(
    slugs: list[str], *, ops: "PointerOps | None", branch_prefix: str,
    reader: "Callable[[], list[dict]] | None" = None,
) -> list[dict[str, str]]:
    """Slugs that are engineer slices (pointer agent is not inline) with no
    slice-scores row. Refuse-not-null: no pointer or an unreadable pointer
    store is NOT an exemption - an unknown author is treated as an engineer.
    `ops is None` means an injected test/custom runner (no pointer store at all,
    same convention as `_pointer_transition`): the gate is skipped there."""
    if ops is None:
        return []
    scored: set[str] | None = None
    missing: list[dict[str, str]] = []
    for s in slugs:
        agent = None
        try:
            ptr = ops.latest(f"{branch_prefix}{s}") if ops is not None else None
            agent = (ptr or {}).get("agent")
        except Exception as e:  # noqa: BLE001 - unknown => not exempt
            logger.warning("slice-score gate: pointer read for %s failed: %s", s, e)
        if agent in _INLINE_POINTER_AGENTS:
            continue
        if scored is None:
            rows = (reader or _default_slice_scores_reader)()
            scored = {str(r.get("slug")) for r in rows} | {
                str(r.get("branch", "")).removeprefix(branch_prefix) for r in rows if r.get("branch")}
        if s not in scored:
            missing.append({"slug": s, "agent": str(agent or "unknown")})
    return missing


def _slice_unscored_refusal(missing: list[dict[str, str]]) -> dict[str, Any]:
    calls = [
        f"noctus.dev.dispatch_log_completion(slug={m['slug']!r}, agent={m['agent']!r}, "
        f"duration_minutes=<n>, outcome='landed', score={{model, q:{{Q1..Q7}}, branch, sha, "
        f"first_pass, ...}}, engineer_return=<return text>)" for m in missing]
    return {"status": "blocked", "exit_code": 1, "refused": "slice_unscored",
            "unscored": missing, "log_completion_calls": calls,
            "error": ("engineer slice(s) have no row in slice-scores.ndjson: "
                      f"{[m['slug'] for m in missing]}. Score them via log_completion(score=...) "
                      "(see log_completion_calls), or pass accept_unscored='<reason>'.")}


def _train_riders_after_integrate(
    git, task_branch_fn, dev_before: str | None, new_head: str | None,
    auto_cleanup: bool, kwargs: dict[str, Any],
) -> list[dict[str, Any]]:
    """Ride-along teardown for a landed TRAIN: each rider's worktree+branch is
    cleaned through the ordinary `cleanup` action (same merged check, refuse-if-
    dirty, pointer -> shipped) -- never a parallel implementation. Riders are
    derived from the train's own merge-commit subjects. Never raises."""
    try:
        rc, out, _e = git("log", "--merges", "--format=%s", f"{dev_before}..{new_head}")
        riders = _train.parse_train_riders(out.splitlines() if rc == 0 else [])
    except Exception as e:  # noqa: BLE001
        return [{"slug": "<derive>", "status": "error", "reason": f"{type(e).__name__}: {e}"}]
    res: list[dict[str, Any]] = []
    for s in riders:
        if not auto_cleanup:
            res.append({"slug": s, "status": "kept", "reason": "keep_worktree"})
            continue
        try:
            r = task_branch_fn(action="cleanup", slug=s, confirm=True, **kwargs)
            res.append({"slug": s, "status": r.get("status"), "pointer": r.get("pointer"),
                        "reason": r.get("error") or r.get("reason") or ""})
        except Exception as e:  # noqa: BLE001 -- a landed train must still report success
            res.append({"slug": s, "status": "error", "reason": f"{type(e).__name__}: {e}"})
    return res


def _record_score_now(missing: list[dict[str, str]], score: dict[str, Any],
                      writer) -> dict[str, Any]:
    """Write the slice-scores row for the ONE unscored slice from the caller's `score=`
    (the same payload `dispatch_log_completion` takes) instead of refusing and asking for a
    separate call. Returns {ok, ...}; never raises."""
    if len(missing) != 1:
        return {"ok": False, "error": ("score= carries one slice's score; "
                                       f"{[m['slug'] for m in missing]} are unscored - log each via "
                                       "dispatch_log_completion(score=...)")}
    m = missing[0]
    payload = dict(score)
    duration = payload.pop("duration_minutes", 0)
    agent = payload.pop("agent", None) or (m["agent"] if m["agent"] != "unknown" else "engineer")
    ret = payload.pop("engineer_return", None)
    notes = payload.pop("notes", None)
    try:
        if writer is None:
            from .dispatch_token_log import log_completion as writer  # noqa: PLC0415
        res = writer(m["slug"], agent, duration, outcome="landed", notes=notes,
                     score=payload, engineer_return=ret)
    except Exception as e:  # noqa: BLE001 - reported as a refusal, never a crash
        return {"ok": False, "error": f"{type(e).__name__}: {e}"[:300]}
    if not res.get("ok"):
        return {"ok": False, "error": str(res.get("error", "score write failed"))[:300]}
    return {"ok": True, "slug": m["slug"], "agent": agent}


def _slice_score_gate(git, *, slug: str, branch: str, branch_prefix: str, dev: str, head: str,
                      pointer_fn, accept_unscored: str | None,
                      slice_scores_reader, score: dict[str, Any] | None = None,
                      score_writer=None, confirm: bool = False,
                      ) -> tuple[dict[str, Any] | None, dict[str, Any] | None, dict[str, Any] | None]:
    """Engineer slices must be measured before they land (train: each rider). Returns
    (refusal | None, accepted-override | None, scored-now | None). With `score=` the row is
    WRITTEN here (confirm=True) instead of refusing; a plan (confirm=False) reports `would_score`
    and writes nothing. Otherwise READ-ONLY - shared by `integrate` and `enqueue`."""
    _rc_m, _m_out, _e = git("log", "--merges", "--format=%s", f"{dev}..{head}")
    _riders = _train.parse_train_riders(_m_out.splitlines() if _rc_m == 0 else []) if slug.startswith("train-") else []
    # The pointer is keyed by the REAL branch name (docs/x, fix/x ...), not feat/<slug>.
    prefix = branch[:-len(slug)] if branch.endswith(slug) else branch_prefix
    try:
        unscored = slice_unscored_riders(_riders or [slug], ops=pointer_fn, branch_prefix=prefix,
                                         reader=slice_scores_reader)
    except Exception as e:  # noqa: BLE001 - unreadable ledger must not pass
        return ({"status": "blocked", "exit_code": 1, "refused": "slice_scores_unreadable",
                 "error": f"cannot verify slice scores: {type(e).__name__}: {e}"}, None, None)
    if not unscored:
        return None, None, None
    if score is not None:
        if not confirm:
            return None, None, {"would_score": [m["slug"] for m in unscored]}
        done = _record_score_now(unscored, score, score_writer)
        if done["ok"]:
            return None, None, {"scored": done["slug"], "agent": done["agent"]}
        return ({**_slice_unscored_refusal(unscored), "dev_sha": dev,
                 "score_error": done["error"]}, None, None)
    why = (accept_unscored or "").strip()
    if len(why) < 10:
        return {**_slice_unscored_refusal(unscored), "dev_sha": dev}, None, None
    return None, {"reason": why, "slugs": [m["slug"] for m in unscored]}, None


# -- enqueue-time refusals and their filing-time twins (2026-12-12) -----------------------------------------------------
# The owner (2026-12-11): "most of these questions the queue stopped for could have being answered without me". Requests
# that passed the filing's `deliverable` verdict were refused at ENQUEUE hours later for things knowable at filing (no
# slice-scores row; a spec with an untested acceptance criterion). Every class `_enqueue` refuses with carries `refused=`
# and is listed here with how a FILING covers it: FILING = `release_steward.request` runs the SAME check through
# `enqueue_prechecks` below (one function: the two cannot drift); `exempt: <why>` = not knowable at filing.
# tests/test_steward_auto_drain.py parses `_enqueue` (and the module helpers it calls) and fails on a class missing here.
FILING = "filing"
ENQUEUE_REFUSALS: dict[str, str] = {
    "deliverable": FILING,              # release_steward.deliverable: the filing runs the very same function
    "slice_unscored": FILING,           # enqueue_prechecks item 6 (slice_scored)
    "slice_scores_unreadable": FILING,  # enqueue_prechecks item 6, unmeasured = fail
    "ac_test_trace": FILING,            # enqueue_prechecks item 7 (ac_traced)
    "pending_ci": ("exempt: not a refusal - item 5 waits on a GitHub run that is still going; the filing files it as "
                   "pending_ci and the drain retries next round"),
    "refusal_recurrence": ("exempt: the steward-side andon is about the SYSTEM (a refusal class nobody owns), not this "
                           "delivery; requesters are never blocked by it"),
    "request_head_unresolved": ("exempt: the filed head must exist in the steward's clone; the filing resolves it in the "
                                "requester's clone and item 1 proves it is pushed, so this only fires on a missing fetch"),
    "refs_unresolved": "exempt: the steward's clone cannot resolve origin/dev or the branch - an infrastructure fault",
    "attestation_unwritable": "exempt: the steward's own git-common-dir is not writable - an infrastructure fault",
    "push_rejected": ("exempt: the pre-push hook already ran on the requester's own push of this head; a rejection of "
                      "the queue push is the remote's (or the hook's queue-path) answer, read only at push time"),
}

#: The delivery-contract items `enqueue_prechecks` adds after `release_steward.DELIVERABLE_ITEMS` (items 1-5).
PRECHECK_ITEMS = ("slice_scored", "ac_traced")


def enqueue_prechecks(git, *, slug: str, branch: str, branch_prefix: str, dev: str, head: str, pointer_fn,
                      slice_scores_reader=None, today: _dt.date | None = None, accept_unscored: str | None = None,
                      score: dict[str, Any] | None = None, score_writer=None, confirm: bool = False,
                      trace_git=None) -> dict[str, Any]:
    """The enqueue-time checks a FILING can run too, as ONE function shared by `_enqueue` and
    `release_steward.request` (via `filing_prechecks`). READ-ONLY unless `score=` + `confirm=True` (enqueue's own
    write-the-score path). Returns {slice_refusal, accepted_unscored, scored_now, ac_test_trace, items}: `items` are
    delivery-contract rows (n 6 slice_scored, n 7 ac_traced) naming the `refused` class `_enqueue` would refuse with."""
    refusal, accepted, scored_now = _slice_score_gate(
        git, slug=slug, branch=branch, branch_prefix=branch_prefix, dev=dev, head=head, pointer_fn=pointer_fn,
        accept_unscored=accept_unscored, slice_scores_reader=slice_scores_reader, score=score,
        score_writer=score_writer, confirm=confirm)
    try:
        trace = _spec_trace.trace(trace_git or git, base=dev, head=head, today=today)
    except Exception as exc:  # noqa: BLE001 - unmeasurable is reported, never a pass
        trace = {"mode": _spec_trace.ac_test_mode(today), "status": "inconclusive", "error": str(exc)[:200]}
    if refusal:
        item6: dict[str, Any] = {"n": 6, "name": PRECHECK_ITEMS[0], "ok": False,
                                 "detail": str(refusal.get("error") or refusal.get("refused")),
                                 "refused": refusal.get("refused")}
        if refusal.get("log_completion_calls"):
            item6["log_completion_calls"] = refusal["log_completion_calls"]
    else:
        why6 = ("accepted unscored: " + accepted["reason"]) if accepted else (
            "would score now" if scored_now else "every engineer slice has a slice-scores row (or is inline)")
        item6 = {"n": 6, "name": PRECHECK_ITEMS[0], "ok": True, "detail": why6}
    blocking = bool(trace.get("blocking"))
    item7: dict[str, Any] = {"n": 7, "name": PRECHECK_ITEMS[1], "ok": not blocking,
                             "detail": (str(trace.get("fix") or "untested acceptance criterion") if blocking
                                        else f"ac_test_trace {trace.get('status')} ({trace.get('mode')})")}
    if blocking:
        item7["refused"] = "ac_test_trace"
    return {"slice_refusal": refusal, "accepted_unscored": accepted, "scored_now": scored_now,
            "ac_test_trace": trace, "items": [item6, item7]}


def filing_prechecks(slug: str, branch: str, head: str, dev: str, *, cwd: str | None = None,
                     branch_prefix: str = "feat/", pointer_fn=None, slice_scores_reader=None,
                     today: _dt.date | None = None, git=None) -> list[dict[str, Any]]:
    """Real seam for `release_steward.request`: `enqueue_prechecks` against the requester's clone, read-only (no
    score is written, no override is honoured - a filing cannot accept_unscored), with the production pointer store."""
    if git is None:
        def git(*args: str, cwd: str | None = cwd):  # the (rc, out, err) seam both checks read
            r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=False)  # noqa: S603
            return r.returncode, r.stdout, r.stderr
    pre = enqueue_prechecks(git, slug=slug, branch=branch, branch_prefix=branch_prefix, dev=dev, head=head,
                            pointer_fn=pointer_fn if pointer_fn is not None else PointerOps(),
                            slice_scores_reader=slice_scores_reader, today=today)
    _spec_trace.record(pre["ac_test_trace"], source="request")
    return pre["items"]


def _write_enqueue_attestation(runner, *, head: str, slug: str, branch: str, contract: dict[str, Any],
                               ref: str, ok: bool | None = None, only_if_exists: bool = False) -> dict[str, Any]:
    """Record the deliverable() verdict at `<git-common-dir>/noc-enqueue/<full sha>.json`, scoped to the ONE queue ref
    it authorises (`ref`, fully qualified). The pre-push queue path refuses an mq push without a fresh ok attestation
    for exactly that sha AND ref, so the delivery contract cannot be skipped by typing the refspec.
    `ok=False` + `only_if_exists=True` REVOKES: a needs_resync re-check or a rejected push must not leave an earlier ok
    behind for a raw push to ride. The git dir is shared plumbing, not a work tree."""
    rc, out, err = runner(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"])
    gitdir = out.strip().splitlines()[0] if rc == 0 and out.strip() else ""
    if not gitdir or not os.path.isabs(gitdir):
        return {"error": f"git common dir unresolved ({(err or '').strip()[:100]})"}
    try:
        d = Path(gitdir) / "noc-enqueue"
        target = d / f"{head}.json"
        if only_if_exists and not target.exists():
            return {"skipped": "no attestation to revoke"}
        d.mkdir(parents=True, exist_ok=True)
        rec = {"sha": head, "ref": ref, "ok": bool(contract.get("ok") if ok is None else ok),
               "verdict": contract.get("verdict"), "ts": time.time(), "slug": slug, "branch": branch,
               "failing": contract.get("failing") or [],
               "items": [{k: i[k] for k in ("n", "name", "ok")} for i in contract.get("items", [])]}
        tmp = d / f".{head}.{os.getpid()}.tmp"
        tmp.write_text(json.dumps(rec), encoding="utf-8")
        os.replace(tmp, target)
    except OSError as exc:
        return {"error": f"{type(exc).__name__}: {exc}"}
    return {"path": str(target)}


def _default_event_fn(*a, **kw) -> None:
    from tools.noctus.dev import gate_alignment
    gate_alignment.record_event(*a, **kw)


def _isolated_agent_worktree(git, worktree_path: str | None) -> dict[str, Any] | None:
    """`{path, branch}` when `worktree_path` is a harness-isolated AGENT worktree (`.claude/worktrees/agent-*`, or
    HEAD on `worktree-agent-*`), else None. Decided from `git worktree list`, never from the cwd of the MCP server."""
    if not worktree_path:
        return None
    rc, out, _e = git("worktree", "list", "--porcelain")
    want = os.path.realpath(worktree_path)
    for wt in _parse_worktrees(out if rc == 0 else ""):
        if os.path.realpath(wt.get("path", "")) != want:
            continue
        br = wt.get("branch", "")
        br = br[len("refs/heads/"):] if br.startswith("refs/heads/") else None
        name = os.path.basename(want)
        if name.startswith("agent-") or (br or "").startswith("worktree-agent-"):
            return {"path": want, "branch": br}
    return None


def _start_in_isolated_agent(git, *, base: dict[str, Any], iso: dict[str, Any], slug: str, branch: str, confirm: bool,
                             remote: str, dev_branch: str, pointer_fn, project, brief, paths, agent, role, parent,
                             event_fn) -> dict[str, Any]:
    """`start` from INSIDE an isolated agent worktree: rename its own branch to `feat/<slug>` in place - never a
    second worktree (which left the local `feat/<slug>` parked at the base, 2026-12-05)."""
    cur = iso["branch"]
    plan = {**base, "worktree": iso["path"], "renamed_in_place": True, "previous_branch": cur,
            "would_create": f"rename {cur} -> {branch} in {iso['path']} (no second worktree)"}
    if cur != branch and _resolve(git, _head_ref(branch)):
        return {**plan, "status": "error", "exit_code": 1,
                "error": f"{branch} already exists locally (held elsewhere); pick another slug or delete the stale ref."}
    if not confirm:
        return {**plan, "status": "planned", "exit_code": 0,
                "message": f"will rename {cur} to {branch} in the caller's isolated worktree {iso['path']}. Pass confirm=True."}
    if cur != branch:
        rc, out, err = git("branch", "-m", branch, cwd=iso["path"])
        if rc != 0:
            return {**plan, "status": "error", "exit_code": 1, "error": f"branch rename failed: {(err or out).strip()}"}
    rc, head, _e = git("rev-parse", "HEAD", cwd=iso["path"])
    head = head.strip() if rc == 0 else ""
    pointer = _pointer_claim(pointer_fn, branch=branch, base_ref=f"{remote}/{dev_branch}", commit=head[:9] or "HEAD",
                             wt_path=iso["path"], slug=slug, project=project, brief=brief, paths=paths,
                             agent=agent, role=role, parent=parent)
    try:
        if event_fn is not None:
            event_fn("task-branch-isolated-start", "warn", kind="task_branch_start", target=slug,
                     reason=f"start from isolated agent worktree: renamed {cur} -> {branch} in place (no second worktree)",
                     source="task_branch")
    except Exception:  # noqa: BLE001 - telemetry never changes the verdict
        pass
    return {**plan, "status": "started", "exit_code": 0, "already_existed": False, "pointer": pointer,
            "message": (f"renamed {cur} -> {branch} in your own isolated worktree {iso['path']} (no second worktree: "
                        f"the harness-isolated agent worktree IS the self-branch). Commit and push HEAD:{branch} from here; "
                        "release_steward action=request files the delivery.")}


def _request_evidence(slug: str, store=None) -> dict[str, Any]:
    """The branch + head_sha the branch steward FILED for this slug (empty when none/unreadable). Enqueue judges
    THAT delivery, never whatever the slug's local branch ref happens to hold (a stale ref parked at the dev
    tip made enqueue answer `up_to_date` for 3 real deliveries, 2026-12-05)."""
    try:
        req = (store or _steward.StewardStore()).requests().get(slug) or {}
    except Exception:  # noqa: BLE001 - unreadable outbox = no evidence; the local-ref path then applies
        return {}
    if req.get("status") in ("withdrawn", "deployed"):
        return {}
    return {"branch": req.get("branch") or None, "head_sha": req.get("head_sha") or None}


def _request_verdict_ref(slug: str, branch: str | None = None, store=None) -> str | None:
    """The `verdict_ref` the branch steward filed with its request (delivery-contract item 5) - only when that request
    is for THIS branch: a request filed under the same slug for a different branch is not this branch's verdict."""
    try:
        req = (store or _steward.StewardStore()).requests().get(slug) or {}
        if branch and req.get("branch") != branch:
            return None
        return req.get("verdict_ref")
    except Exception:  # noqa: BLE001 - an unreadable outbox is "no pointer", which the contract then fails loudly
        return None


# -- recurrence andon (steward enqueue) -------------------------------------------------
# A refusal class that keeps recurring with nobody owning a fix is the signal the system
# itself is wrong. The steward's enqueue WARNS first (until ANDON_ENFORCE_FROM), then refuses.
# One findings_ledger update (in-progress <branch> | accepted <rationale>) or a NOC-REMEDIATE
# marker names an owner and clears it; an owner branch with no commits for 72h lapses.
# Requesters are never blocked: only the steward's enqueue calls this (request never does).
ANDON_MIN_RECURRENCES = 3
ANDON_ENFORCE_FROM = _dt.date(2026, 11, 21)
ANDON_OWNERSHIP_LAPSE_S = 72 * 3600


def _owner_branch_idle(git, open_fix: str, now: float) -> bool:
    """True when `open_fix` names a branch (local or remote) whose tip is older than 72h.
    A fix that is not a resolvable branch (an `accepted` rationale, a marker) never lapses."""
    for ref in (open_fix, f"origin/{open_fix}"):
        rc, out, _e = git("log", "-1", "--format=%ct", ref)
        if rc == 0 and out.strip().isdigit():
            return now - int(out.strip()) > ANDON_OWNERSHIP_LAPSE_S
    return False


def _recurrence_andon(git, *, recurrence_fn=None, today: _dt.date | None = None,
                      now: float | None = None) -> dict[str, Any] | None:
    """Classes recurring >= N times in 14d with no live owner. None when quiet or when the
    recurrence machinery is not shipped (guarded getattr: slice C builds it in parallel).
    Keys are every class that refused in the window (`gate_alignment.all_classes`).
    Never raises: an unreadable ledger is not a refusal."""
    keys: list[str] = []
    if recurrence_fn is None:
        try:
            from . import gate_alignment as _ga  # noqa: PLC0415
            recurrence_fn = getattr(_ga, "refusal_recurrence", None)
            all_classes = getattr(_ga, "all_classes", None)
            keys = list(all_classes(window_days=14)) if all_classes else []
        except Exception:  # noqa: BLE001
            recurrence_fn = None
    if recurrence_fn is None:
        return None
    try:
        rows = recurrence_fn(keys, window_days=14) or []
    except Exception as e:  # noqa: BLE001 - advisory read, never a refusal by itself
        logger.warning("recurrence andon: read failed: %s", e)
        return None
    t = now if now is not None else time.time()
    unowned = []
    for r in rows:
        if int(r.get("n_14d", 0)) < ANDON_MIN_RECURRENCES:
            continue
        fix = r.get("open_fix")
        if fix and not _owner_branch_idle(git, str(fix), t):
            continue
        unowned.append({"class": r.get("class"), "n_14d": r.get("n_14d"),
                        "sessions": r.get("sessions"), "lapsed_owner": fix or None})
    if not unowned:
        return None
    mode = "refuse" if (today or _dt.date.today()) >= ANDON_ENFORCE_FROM else "warn"
    names = ", ".join(str(u["class"]) for u in unowned)
    return {"mode": mode, "classes": unowned,
            "message": (f"refusal class(es) recurring >={ANDON_MIN_RECURRENCES}x in 14d with no open fix: {names}. "
                        "Clear with ONE findings_ledger update (new_status='in-progress <branch>' or "
                        "'accepted <rationale>') or a NOC-REMEDIATE[<class>] marker. "
                        + (f"This is a warning until {ANDON_ENFORCE_FROM}; after that enqueue refuses."
                           if mode == "warn" else "Enqueue refuses until an owner is named."))}


def _enqueue(git, runner, *, base: dict[str, Any], slug: str, branch: str, confirm: bool, remote: str,
             dev_branch: str, branch_prefix: str, pointer_fn, accept_unscored: str | None,
             slice_scores_reader, verdict_ref: str | None,
             deliverable_kwargs: dict[str, Any] | None, score: dict[str, Any] | None = None,
             score_writer=None, recurrence_fn=None, today: _dt.date | None = None,
             request_head: str | None = None) -> dict[str, Any]:
    """`action='enqueue'` - a PURE PUSH (guardian spec, 2026-11-10).

    Verifies the delivery contract READ-ONLY (`release_steward.deliverable`), then pushes the exact
    sha: `git push origin <sha>:refs/heads/mq/<slug>--<sha7>`. No checkout, no merge, no rebase, no
    commit, no stash and no file write in ANY worktree - the guardian never mutates a branch it does
    not own. A branch that fails the contract comes back `needs_resync` (exit 1) naming the failing
    items; the BRANCH STEWARD fixes it (merge dev in, renumber, regenerate derived files), pushes and
    re-requests. (Before this, enqueue ran `merge` + `rebase --rebase-merges` + a kb-counts COMMIT inside
    the requester's worktree and left rebase state behind on a conflict - the D1 stuck rebase.)
    Pushes from the caller's repo cwd (never the branch's worktree); the pre-push hook still applies."""
    # remote-tracking refs may move (release-steward.md G1); FETCH_HEAD is not written
    git("fetch", remote, "--quiet", "--no-write-fetch-head")
    dev = _resolve(git, _dev_ref(remote, dev_branch))
    local_head = _resolve(git, _head_ref(branch))
    head = local_head
    if request_head:   # the filed evidence wins over the (shared, possibly stale) local ref
        head = _resolve(git, f"{request_head}^{{commit}}")
        if not head:
            return {**base, "status": "error", "exit_code": 1, "refused": "request_head_unresolved",
                    "error": (f"the steward request's head_sha {request_head[:12]} does not resolve here "
                              f"(fetch it); refusing to judge {branch}'s local ref instead.")}
    if not dev or not head:
        return {**base, "status": "error", "exit_code": 1, "refused": "refs_unresolved",
                "error": f"cannot resolve {remote}/{dev_branch} or {branch}."}
    if local_head and local_head != head:
        base = {**base, "stale_local_ref": {"local": local_head, "judged": head}}
    ahead = _commits(git, dev, head)
    if not ahead and _is_ancestor(git, head, dev):
        return {**base, "status": "up_to_date", "exit_code": 0, "dev_sha": dev,
                "message": f"{branch} has nothing {remote}/{dev_branch} lacks - nothing to enqueue."}
    def ro_git(*args: str, cwd: str | None = None):  # deliverable carries its own read-only allowlist
        return runner(["git", *args], cwd=cwd)

    pre = enqueue_prechecks(
        git, slug=slug, branch=branch, branch_prefix=branch_prefix, dev=dev, head=head,
        pointer_fn=pointer_fn, accept_unscored=accept_unscored, slice_scores_reader=slice_scores_reader,
        score=score, score_writer=score_writer, confirm=confirm, today=today, trace_git=ro_git)
    refusal, accepted, scored_now = pre["slice_refusal"], pre["accepted_unscored"], pre["scored_now"]
    if refusal:
        return {**base, **refusal}
    andon = _recurrence_andon(git, recurrence_fn=recurrence_fn, today=today)
    if andon and andon["mode"] == "refuse":
        return {**base, "status": "blocked", "exit_code": 1, "refused": "refusal_recurrence",
                "recurrence_andon": andon, "error": andon["message"]}
    behind = _commits(git, head, dev)
    plan = {**base, "dev_sha": dev, "branch_sha": head, "ahead": len(ahead), "behind": len(behind),
            "incoming_commits": ahead[:20], **({"accepted_unscored": accepted} if accepted else {}),
            **({"slice_score": scored_now} if scored_now else {}),
            **({"recurrence_andon": andon} if andon else {})}

    contract = _steward.deliverable(branch, git=ro_git, remote=remote, dev_branch=dev_branch,
                                    head_sha=head, verdict_ref=verdict_ref, fetch=False,
                                    **(deliverable_kwargs or {}))
    plan["deliverable"] = contract
    plan["introduced_migrations"] = contract.get("introduced_migrations", [])
    # AC <-> test trace (spec_trace, computed in enqueue_prechecks): in every plan; refuses from spec_trace.AC_ENFORCE_FROM.
    plan["ac_test_trace"] = pre["ac_test_trace"]
    _spec_trace.record(plan["ac_test_trace"], source="enqueue")
    qref = f"{MQ_PREFIX}{slug}--{head[:7]}"
    if contract.get("verdict") == "pending_ci":  # item 5 = a GitHub test.yml run still going: stay queued, retry next round
        return {**plan, "status": "pending_ci", "exit_code": 1, "refused": "pending_ci", "failing": contract["failing"],
                "message": (f"{branch}: item 5 waits on its GitHub CI run - NOT pushed, NOT a resync. "
                            f"{_steward.deliverable_refusal(contract)}. Leave it queued; the next drain round re-checks.")}
    if not contract["ok"]:
        _write_enqueue_attestation(runner, head=head, slug=slug, branch=branch, contract=contract,
                                   ref=f"refs/heads/{qref}", ok=False, only_if_exists=True)
        return {**plan, "status": "needs_resync", "exit_code": 1, "refused": "deliverable", "failing": contract["failing"],
                "message": (f"{branch} does not meet the delivery contract - NOT pushed, nothing in its worktree touched. "
                            f"{_steward.deliverable_refusal(contract)}. The branch steward fixes the item(s) on the branch, "
                            "pushes, re-requests; the guardian never edits, rebases or renumbers a delivery.")}
    if plan["ac_test_trace"].get("blocking"):
        return {**plan, "status": "needs_resync", "exit_code": 1, "refused": "ac_test_trace", "failing": ["ac_test_trace"],
                "message": (f"{branch} cites a spec with an untested acceptance criterion - NOT pushed. "
                            f"{plan['ac_test_trace']['fix']} The branch steward fixes it, pushes, re-requests.")}
    if not confirm:
        return {**plan, "status": "planned", "exit_code": 0, "queue_ref": qref,
                "message": (f"{branch} meets the delivery contract; will push {head[:9]} -> {qref} "
                            f"(pure push: no checkout/merge/rebase/commit). Pass confirm=True.")}
    attestation = _write_enqueue_attestation(runner, head=head, slug=slug, branch=branch, contract=contract,
                                             ref=f"refs/heads/{qref}")
    if attestation.get("error"):
        return {**plan, "status": "error", "exit_code": 1, "queue_ref": qref, "refused": "attestation_unwritable",
                "error": f"cannot write the enqueue attestation the pre-push queue path requires: {attestation['error']}"}
    rc, out, err = git("push", remote, f"{head}:refs/heads/{qref}")
    if rc != 0:
        _write_enqueue_attestation(runner, head=head, slug=slug, branch=branch, contract=contract,
                                   ref=f"refs/heads/{qref}", ok=False, only_if_exists=True)
        tail = "\n".join((err or out or "").strip().splitlines()[-25:])
        return {**plan, "status": "blocked", "exit_code": 1, "queue_ref": qref, "refused": "push_rejected",
                "hook_output": tail,
                "message": f"enqueue push of {branch} to {qref} was rejected; fix what it names, re-enqueue.\n{tail}"}
    return {**plan, "status": "queued", "exit_code": 0, "queue_ref": qref, "enqueued_sha": head,
            "message": (f"queued {branch} as {qref} ({head[:9]}) by a pure push. The CI merge queue tests it on top of "
                        f"dev (+ anything queued ahead) and lands it. Check: task_branch action='landed' slug='{slug}' "
                        "confirm=True - it finishes the post-landing tail (pointer, primary FF, worktree cleanup) "
                        "once landed.")}


def _repo_slug(runner) -> str:
    rc, out, _ = runner(["git", "remote", "get-url", "origin"])
    m = re.search(r"github\.com[:/]([^/]+/[^/.]+?)(?:\.git)?\s*$", out or "")
    return m.group(1) if (rc == 0 and m) else ""


def _default_queue_status_reader(runner):
    from tools.noctus.dev import merge_queue as _mq
    repo = _repo_slug(runner)
    return lambda sha: _mq.read_status(repo, sha, run=lambda cmd, cwd=None: runner(cmd))


def _landed(git, runner, *, base: dict[str, Any], slug: str, branch: str, wt_path: str,
            confirm: bool, remote: str, dev_branch: str, primary_root: str | None,
            pointer_fn, auto_cleanup: bool, post_integrate_fn, task_branch_fn,
            cleanup_kwargs: dict[str, Any], status_reader) -> dict[str, Any]:
    """Read the queue's verdict for this branch and, once LANDED, run the same
    post-landing tail `integrate` runs after its own push: pointer ->
    integrated-worktree-live, FF the primary, auto-cleanup, detached settle+drain.

    The enqueued sha is the local branch tip (enqueue pushes HEAD after the local
    rebase). The queue may have replayed it onto a newer dev, so the worktree is
    first rebased onto origin/dev — git drops the already-applied patches and the
    branch becomes merged, which `cleanup`'s merged check then accepts."""
    git("fetch", remote, "--quiet")
    head = _resolve(git, _head_ref(branch))
    if not head:
        return {**base, "status": "error", "exit_code": 1, "error": f"cannot resolve {branch}"}
    reader = status_reader or _default_queue_status_reader(runner)
    st = reader(head)
    out = {**base, "enqueued_sha": head, "queue": st}
    state = st.get("state")
    if state in ("queued", "pending", "unavailable"):
        return {**out, "status": state, "exit_code": 0,
                "message": f"{branch} not landed yet ({state}: {st.get('description') or st.get('detail', '')})."}
    if state == "ejected":
        return {**out, "status": "ejected", "exit_code": 1,
                "message": (f"{branch} was EJECTED by the merge queue: {st.get('description')} "
                            f"({st.get('url', '')}). Fix it on the branch, then enqueue again.")}
    dev = _resolve(git, _dev_ref(remote, dev_branch))
    if not confirm:
        return {**out, "status": "landed", "exit_code": 0, "dev_sha": dev,
                "message": f"{branch} LANDED ({st.get('description')}). Pass confirm=True to run the post-landing tail."}
    abs_wt = _absolute_wt_path(wt_path, _resolve_primary_root(primary_root))
    if not _is_ancestor(git, head, dev):
        # The queue may have REBASED the entry (new shas, same content): decide
        # "merged" by content, never by ancestry, and never touch the worktree.
        equivalent, missing = _content_on_dev(git, _head_ref(branch), _dev_ref(remote, dev_branch))
        if not equivalent:
            return {**out, "status": "error", "exit_code": 1, "missing_commits": missing,
                    "error": (f"{branch} reported landed but {len(missing)} commit(s) are NOT on "
                              f"{remote}/{dev_branch} by content: {', '.join(missing[:8]) or '(diff non-empty)'}. "
                              "Worktree left untouched; re-enqueue or integrate the missing work.")}
        out["content_equivalent"] = True
    new_head = _resolve(git, _head_ref(branch))
    result = {**out, "status": "integrated", "exit_code": 0, "dev_sha": dev,
              "message": f"{branch} landed via the merge queue ({st.get('description')})."}
    # The pointer is flipped HERE, at the moment of landing, and published at once (a spooled row is flushed by a
    # detached best-effort job and may never be). A worktree already gone (removed by its steward or the harness before
    # the queue landed) has no teardown left to close the lifecycle, so the branch is `shipped` now; with the worktree
    # still on disk it stays `integrated-worktree-live` until cleanup closes it.
    worktree_gone = not os.path.isdir(abs_wt)
    result["pointer"] = _pointer_transition(
        pointer_fn, branch=branch, status="shipped" if worktree_gone else "integrated-worktree-live",
        commit=(new_head or "")[:9] or None, publish=True,
        notes=(f"merge-queue landed → {dev_branch}@{(dev or '')[:9]} (enqueued {head[:9]})"
               + ("; worktree already gone" if worktree_gone else "")))
    result["primary_ff"] = _ff_primary_after_integrate(
        runner, _resolve_primary_root(primary_root), dev_branch, remote)
    result["findings_flip"] = _flip_landed_findings(_resolve_primary_root(primary_root))
    if auto_cleanup:
        result["auto_cleanup"] = result["cleanup"] = _auto_cleanup_after_integrate(
            runner, wt_path, slug, task_branch_fn, cleanup_kwargs, branch=branch, pointer_fn=pointer_fn,
            caller=cleanup_kwargs.get("caller_session"), session_state=cleanup_kwargs.get("session_state"))
        result["message"] += f" Auto-cleanup: {result['auto_cleanup']['status']}."
    if post_integrate_fn is not None:
        try:
            result["post_integrate"] = post_integrate_fn(
                _resolve_primary_root(primary_root), dev_branch, remote)
        except Exception as e:  # noqa: BLE001 - a landed branch must still report success
            result["post_integrate"] = {"status": "error", "error": f"{type(e).__name__}: {e}"}
    return result


def _task_branch_is_write(bound_args: dict) -> bool:
    """`task_branch`'s REFUSE predicate (2026-09-18, the incident tool
    itself): only the MUTATING actions — `start` / `integrate` / `cleanup`
    — with `confirm=True` are a write. `action='status'` is always a read
    regardless of `confirm` (it never inspects the flag)."""
    return (
        bound_args.get("action") in {"start", "integrate", "enqueue", "landed", "cleanup", "train"}
        and bool(bound_args.get("confirm", False))
    )


def _discard_spike(git, runner, *, base: dict[str, Any], branch: str, wt_path: str, remote: str, confirm: bool,
                   spike_exit: str | None, pointer_fn, primary_root: str | None,
                   record: dict[str, Any] | None, ledger, dev: str, real: bool) -> dict[str, Any]:
    """Cleanup of a `spike/*` branch: keep the learning, throw the code away (owner, 2026-12-07).

    The experiment record (everything needed to repeat it without the code) is appended to the durable ledger and the
    exit note published on the branch pointer FIRST; if either fails nothing is deleted. Then the worktree
    (uncommitted files included), the local branch and the remote branch go. The force deletes are fixed argv outside
    `_git` (which bans them) and run only for a `spike/` name."""
    if not _spec_trace.is_spike(branch):
        raise ValueError(f"_discard_spike called for {branch!r}")
    problem = _spec_trace.spike_exit_problem(spike_exit)
    if problem:
        return {**base, "status": "blocked", "exit_code": 1, "refused": "spike_exit", "reason": problem}
    root = _resolve_primary_root(primary_root)
    rc, listing, err = git("worktree", "list", "--porcelain")
    if rc != 0:
        return {**base, "status": "error", "exit_code": 1, "error": f"git worktree list failed: {err.strip()}"}
    # Keyed by BRANCH, exact path: the only directory this may force-remove is the one holding this spike.
    held = next((w.get("path") for w in _parse_worktrees(listing) if w.get("branch") == f"refs/heads/{branch}"), None)
    has_wt = held is not None
    abs_wt = held or _absolute_wt_path(wt_path, root)
    if has_wt and (os.path.realpath(held) == os.path.realpath(root)
                   or os.path.realpath(held) != os.path.realpath(_absolute_wt_path(wt_path, root))):
        return {**base, "status": "error", "exit_code": 1,
                "error": f"{branch} is checked out at {held}, not in its own worktree {wt_path}: nothing deleted."}
    has_local = git("rev-parse", "--verify", "--quiet", f"refs/heads/{branch}")[0] == 0
    has_remote = git("rev-parse", "--verify", "--quiet", f"refs/remotes/{remote}/{branch}")[0] == 0
    if not (has_wt or has_local or has_remote):
        return {**base, "status": "error", "exit_code": 1, "error": f"no branch or worktree named {branch}."}
    tip = f"refs/heads/{branch}" if has_local else f"refs/remotes/{remote}/{branch}"
    rc_h, head_sha, _e = git("rev-parse", tip)
    rc_b, base_sha, _e = git("merge-base", dev, tip)
    rc_d, names, _e = git("diff", "--name-only", "--no-renames", f"{dev}...{tip}")
    if rc_h or rc_b or rc_d:
        return {**base, "status": "error", "exit_code": 1, "error": f"cannot read what {branch} changed: nothing deleted."}
    files = names.splitlines()
    if has_wt:
        rc_s, dirty, _e = runner(["git", "status", "--porcelain", "-uall", "--no-renames"], cwd=abs_wt)
        if rc_s:
            return {**base, "status": "error", "exit_code": 1, "error": f"cannot read {abs_wt}: nothing deleted."}
        files += [ln[3:].strip('"') for ln in dirty.splitlines()]
    problem = _spec_trace.spike_record_problem(record, branch=branch, files=sorted(set(files)))
    if problem:
        return {**base, "status": "blocked", "exit_code": 1, "refused": "spike_record", "reason": problem}
    plan = {**base, "spike_exit": spike_exit, "will_discard": {
        "worktree": abs_wt if has_wt else None, "local_branch": has_local, "remote_branch": has_remote}}
    if has_wt:
        plan["uncommitted_discarded"] = runner(["git", "status", "--short"], cwd=abs_wt)[1].splitlines()[:50]
    if not confirm:
        return {**plan, "status": "planned", "exit_code": 0,
                "message": f"will record the exit, then permanently discard {branch} (worktree, local and remote). "
                           "Pass confirm=True."}
    if ledger is None and real:
        from settings import LEDGER_ROOT  # lazy
        from tools.noctus.dev._ledger_store import open_ledger
        ledger = open_ledger(_spec_trace.SPIKE_LEDGER, Path(LEDGER_ROOT) / "project-history" / _spec_trace.SPIKE_LEDGER)
    plan["experiment"] = saved_rec = _spec_trace.save_spike_record(
        record, branch=branch, exit_note=spike_exit, base_sha=base_sha.strip(), head_sha=head_sha.strip(),
        ts=datetime.now(timezone.utc).isoformat(), ledger=ledger)
    if not saved_rec["ok"]:
        return {**plan, "status": "blocked", "exit_code": 1, "refused": "spike_record_not_saved",
                "reason": f"the experiment record was not saved, so nothing was deleted: {saved_rec['error']}"}
    ptr = _pointer_transition(pointer_fn, branch=branch, status="canceled", publish=True,
                              notes=f"spike exit: {spike_exit} (experiment {saved_rec['id']})")
    plan["pointer"] = ptr
    saved = ptr.get("status") == "updated" and ptr.get("published") is not False
    if not saved and not (ptr.get("status") == "already_terminal") and pointer_fn is not None:
        return {**plan, "status": "blocked", "exit_code": 1, "refused": "spike_exit_not_saved",
                "reason": f"the exit was not saved on {branch}'s pointer ({ptr}), so nothing was deleted."}
    steps = []
    if has_wt:
        steps.append(["git", "worktree", "remove", "--force", abs_wt])
    if has_local:
        steps.append(["git", "branch", "-D", branch])
    if has_remote:
        steps.append(["git", "push", remote, "--delete", f"refs/heads/{branch}"])
    _cwd_to_primary = str(root)
    for cmd in steps:
        rc, out, err = runner(cmd, cwd=_cwd_to_primary)
        if rc != 0:
            return {**plan, "status": "partial", "exit_code": 1,
                    "error": f"`{' '.join(cmd)}` failed (the exit is saved; re-run cleanup): {(err or out).strip()[:300]}"}
    _cwd_to_primary_if_gone(primary_root)
    try:
        from tools.noctus.dev.primary_write_guard import release_claims_for
        plan["released_claims"] = release_claims_for(str(root), abs_wt)
    except Exception as e:  # best-effort, reported
        plan["released_claims_error"] = f"{type(e).__name__}: {e}"
    return {**plan, "status": "cleaned", "exit_code": 0, "worktree_removed": has_wt, "branch_deleted": True,
            "message": f"discarded {branch}; kept the experiment {saved_rec['id']}: {spike_exit}"}


@_toolkit_freshness.refuse_gate("task_branch", write_predicate=_task_branch_is_write)
def task_branch(
    action: str = "status",
    slug: str | None = None,
    confirm: bool = False,
    remote: str = "origin",
    dev_branch: str = "dev",
    worktrees_dir: str = ".claude/worktrees",
    branch_prefix: str = "feat/",
    max_retries: int = 5,
    wire_env: bool = True,
    primary_root: str | None = None,
    run: Callable[..., tuple[int, str, str]] | None = None,
    fs: FsOps | None = None,
    settle: Callable[..., dict[str, Any]] | None = None,
    post_integrate: Callable[[str, str, str], dict[str, Any]] | None = None,
    settle_and_drain: bool = True,
    migration_check: Callable[[str], list[dict]] | None = None,
    migration_applied_check: Callable[[str, str, str], str] | None = None,
    verify_merged_tip: bool = True,
    keep_worktree: bool | None = None,
    merged_tip_check: Callable[[str, str], dict[str, Any]] | None = None,
    merged_tip_timeout: int = _gate_budget.DEFAULT_OVERALL_CEILING_S,
    accept_unmeasured: list[str] | None = None,
    accept_unmeasured_reason: str | None = None,
    accept_unscored: str | None = None,
    score: dict[str, Any] | None = None,
    score_writer: "Callable[..., dict] | None" = None,
    recurrence_fn: "Callable[..., list[dict]] | None" = None,
    andon_today: "_dt.date | None" = None,
    slice_scores_reader: "Callable[[], list[dict]] | None" = None,
    merged_tip_baseline: Callable[[list[str], str], dict[str, Any]] | None = None,
    doc_staleness_check: Callable[[str, str], list[dict]] | None = None,
    decision_audit_check: Callable[[str, str, str], dict] | None = None,
    regenerate_kb_counts_at_integrate: bool = True,
    kb_counts_regenerate: "Callable[[str], dict[str, Any]] | None" = None,
    pointer_ops: "PointerOps | None" = None,
    project: str | None = None,
    brief: str | None = None,
    paths: list[str] | None = None,
    agent: str | None = None,
    role: str | None = None,
    parent: str | None = None,
    verbose: bool = False,
    wire_products: list[str] | None = None,
    slugs: list[str] | None = None,
    order: str = "given",
    queue_status_reader: "Callable[[str], dict[str, Any]] | None" = None,
    branch: str | None = None,
    verdict_ref: str | None = None,
    deliverable_kwargs: "dict[str, Any] | None" = None,
    caller_session: str | None = None,
    session_state: "Callable[[str], str] | None" = None,
    checked_worktree: str | None = None,
    spike_exit: str | None = None,
    spike_record: dict[str, Any] | None = None,
    spike_ledger: Any = None,
    worktree_path: str | None = None,
    steward_store: Any = None,
    event_fn: "Callable[..., None] | None" = None,
) -> dict[str, Any]:
    """`action` ∈ {status, start, enqueue, landed, integrate, cleanup, train, sync_primary}.

    `worktree_path` (the caller's own worktree, like every tree-dependent tool): when `action='start'` is
    called from inside a harness-isolated AGENT worktree (`.claude/worktrees/agent-*`, or HEAD on
    `worktree-agent-*`) NO second worktree is created - the caller's own branch is renamed to `feat/<slug>`
    in place and the pointer is claimed for it. A second worktree left the local `feat/<slug>` parked at the
    base while the agent pushed from its own (the stale-local-ref class behind 4 false `landed` acks,
    2026-12-05). Each in-place start is recorded as a gate event (`event_fn`, default gate_alignment).

    `enqueue` is a PURE PUSH (guardian spec, 2026-11-10): `git push origin
    <sha>:refs/heads/mq/<slug>--<sha7>` after the read-only delivery-contract
    preflight (`release_steward.deliverable`) passes. NO checkout, merge, rebase,
    commit, stash or file write in ANY worktree - a branch that needs any of that
    comes back `needs_resync` (status, exit 1, failing items named) for its branch
    steward to fix. `branch=` names the real branch when it is not feat/<slug>
    (docs/ fix/ ...; otherwise resolved among the conventional prefixes);
    `verdict_ref` is delivery-contract item 5 (default: the filed request's).
    `deliverable_kwargs` is the test seam for `deliverable`'s own seams.

    OWNERSHIP (2026-11-10): `cleanup` - and every post-landing auto-cleanup, `landed` and
    `integrate` alike - never removes a worktree or deletes a branch that is not the caller's to
    remove: it reports `skipped_owned` (owner, reason) when (1) another session that is not
    dead holds a worktree claim (`harness_claim_worktree`), or (2) the branch is a long-lived
    STEWARD branch (its branch-tree pointer has role 'steward'; the auto path always skips
    those, a direct `cleanup` by the pointer's own session is allowed). `caller_session`
    (default $CLAUDE_CODE_SESSION_ID) and `session_state` (default: the steward registry's
    process ids; unknown is treated as live) are the test seams. Never fails a landed verdict.
    `cleanup` named with `branch=` (and the nested cleanup of `landed`/`integrate`, which also passes
    `checked_worktree`) REFUSES (`refused_branch_mismatch`) when the worktree it resolves holds a different
    branch than the one named / checked, instead of adopting whatever the worktree holds.

    `train` (merge-all-before-integrating, owner rule 2026-10-24): `slugs=[...]`
    merges each ready `feat/<slug>` --no-ff into ONE `train-<slug|date>` task
    branch (`order='given'` or `'auto'` = least path-overlap first), refusing a
    dirty rider, stopping at the first conflict WITHOUT resolving or aborting it
    (status 'conflict' + files). No `slugs` => dry-run candidate listing. Then
    ONE `integrate` of the train lands everything and flips each rider's pointer
    + cleans its worktree. See `task_branch_train.py`.

    Branch-tree pointer lifecycle (see `PointerOps`): `start` claims an
    `on_going` pointer (`project`/`brief`/`paths`/`agent`/`role`/`parent` fill
    it; `project` omitted ⇒ inherited from `parent`'s pointer), `integrate`
    records the post-rebase commit as `integrated-worktree-live`, `cleanup`
    closes it `shipped`. `pointer_ops` is the test seam; the production default
    runs only on the real runner (same rule as `settle`). Writes are dry-run unless
    `confirm`. Returns a structured plan/result; never raises on a refusal — it
    returns it (the refusal IS the safety net).

    `verbose=True` emits debug-level logging for each step of integrate/cleanup
    so future debugging is one re-run away (no code changes needed).

    `migration_check` (test seam; production default is the real
    `check_migration_number_collision`, scoped to the just-rebased worktree)
    — the `action='integrate'` migration-number-collision gate: a SECOND
    backstop, additional to pre-commit, that BLOCKS (not warns) when this
    branch's own migration collides with something the fresh rebase onto
    `origin/dev` just revealed. See the gate's inline comment in the
    `integrate` branch below for why blocking here is safe (no legitimate
    first-mover casualty, unlike pre-commit Leg B).

    `keep_worktree` (only meaningful on `action='integrate'`): by DEFAULT a
    successful integrate AUTO-RUNS `cleanup` for the worktree it just landed
    (compliance by construction — the manual cleanup ritual was skipped by
    every session that ended/crashed after integrate: 37 worktrees / 9.9 GB,
    2026-10-09). The teardown runs from the PRIMARY checkout (`git worktree
    remove <relative path>`), so the caller's own cwd — usually the worktree
    — is GONE afterwards (`result['auto_cleanup']['cwd_removed']`). It is
    skipped, loudly and without failing the integrate, when the worktree has
    real uncommitted work. `keep_worktree=True` opts out (keep working in the
    worktree after landing); `cleanup_stale_worktrees` (run at SessionStart)
    reclaims a kept/crashed one once it is idle. Default `None` = on for the
    real runner, off under an injected `run` (same "production default ONLY
    on the real runner" rule as `settle`); pass `keep_worktree=False`
    explicitly to exercise the auto-cleanup leg under a fake runner.

    `wire_env` (only meaningful on `action='start'`; DEFAULTS TO TRUE — a
    fresh worktree must come ready to run gates, `KB § PATTERNS/common/
    self-branching-mode.md § 5a`) auto-wires the §5a verification-env recipe
    into the fresh worktree AFTER it exists: symlink the PRIMARY tree's
    per-package `node_modules` into the worktree + re-point each product
    frontend's `@noctusai/*` file:-deps (DERIVED from that product's own
    `package.json`, never a hardcoded pair — see `_derive_product_repoints`)
    at the WORKTREE's own seed copies, so a vite build / vitest run inside
    the worktree sees the worktree's edits — and so `noctus.dev.
    predeploy_check` / the MCP toolkit's own pytest suite don't false-red on
    a missing local install (the 2026-09-17 four-incidents-one-session
    recurrence this formalizes). Pass `wire_env=False` to skip it (e.g. a
    doc-only slice on a large repo where the symlink pass is pure overhead).
    The per-product overlay is SCOPED by `paths` (a path under
    `products/<slug>/` puts `<slug>` in scope); `wire_products` overrides
    (`["*"]` = every product) — see `_derive_wire_scope`.
    All target paths are gitignored ⇒ never staged. Honors dry-run: without
    `confirm` it REPORTS the plan (the symlinks it WOULD create) without
    touching the filesystem. Best-effort: missing primary node_modules (the
    reason names the exact `npm install` to run) / a real node_modules
    already in the worktree are REPORTED in `skipped`, never silent, never
    clobbered."""
    runner = run or _default_run_local
    fsops = fs or FsOps()
    # End-of-integrate/cleanup structural-cache settle (see _settle_structural_caches).
    # Explicit `settle` wins (test seam); otherwise run the real settle ONLY in the
    # production path (default runner) — an injected `run` means a test/custom context
    # that must not touch the real shared caches.
    settle_fn = settle if settle is not None else (
        _settle_structural_caches if run is None else None)
    # 2026-10-09: on the REAL runner the slow best-effort tail (structural settle
    # ~80 s+ incl. a noc-graph rebuild, then the ledger drain) runs DETACHED after
    # the critical path, so push + pointer + primary_ff + cleanup always come back
    # to the caller (two integrates hit the 1800 s fresh-subprocess timeout and
    # returned `outcome_unknown`). Injected `run`/`settle` (tests) keep the inline
    # tail; an explicit `post_integrate` is the seam for the detached one.
    post_integrate_fn = post_integrate if post_integrate is not None else (
        _spawn_post_integrate if (run is None and settle is None) else None)
    # Same "production default ONLY on the real runner" rule as settle_fn —
    # an injected `run` means a test/custom context that must not shell out
    # to a real `check_migration_number_collision` filesystem scan.
    migration_check_fn = migration_check if migration_check is not None else (
        _default_migration_collision_check if run is None else None)
    # Same production-only rule — the applied-ness check for the renumber
    # mechanism calls `migrate_product` (real credentials + network) and must
    # never fire under an injected `run`.
    migration_applied_check_fn = migration_applied_check if migration_applied_check is not None else (
        _default_migration_applied_check if run is None else None)
    # Same production-only rule — the real default shells out to
    # `noctus.dev.gate_sweep` (real subprocesses) and must never fire under
    # an injected `run`.
    merged_tip_check_fn = merged_tip_check if merged_tip_check is not None else (
        (lambda p, d: _default_merged_tip_check(p, d, timeout=merged_tip_timeout))
        if run is None else None)
    # Doc-staleness pre-flight (same keeper as the pre-push hook) - production only.
    doc_staleness_fn = doc_staleness_check if doc_staleness_check is not None else (
        _default_doc_staleness_check if run is None else None)
    # Decision-rights audit (warn-only, contract decision-log §10) - production only, like doc-staleness.
    decision_audit_fn = decision_audit_check if decision_audit_check is not None else (
        _default_decision_audit if run is None else None)
    # Dev baseline for red merged-tip gates — same production-only rule: it
    # creates a real worktree and runs real gates, never under an injected `run`.
    merged_tip_baseline_fn = merged_tip_baseline if merged_tip_baseline is not None else (
        (lambda names, ref: _default_merged_tip_baseline(
            names, ref, run=runner, fs=fsops,
            primary_root=_resolve_primary_root(primary_root),
            worktrees_dir=worktrees_dir, timeout=merged_tip_timeout))
        if run is None else None)
    # Same production-only rule — the real default shells out to the
    # worktree's own `cli.py` and must never fire under an injected `run`.
    kb_counts_regenerate_fn = kb_counts_regenerate if kb_counts_regenerate is not None else (
        _default_regenerate_kb_counts if run is None else None)
    # wire_env defaults True (KB § self-branching-mode.md § 5a — "a fresh
    # worktree must come ready to run gates"), but ONLY in the real
    # production path OR when the caller supplies an explicit primary_root.
    # Same "production-only" rule as settle_fn/migration_check_fn just
    # above: an injected `run` (a test/custom context) with no explicit
    # primary_root means the "worktree" this call reasons about doesn't
    # physically exist on disk — silently falling back to the REAL repo
    # tree here would write REAL symlinks into the caller's actual
    # `.claude/worktrees/<slug>` as a side effect of running a unit test.
    wire_env = wire_env and (primary_root is not None or run is None)
    # Which products get a node_modules overlay — DERIVED from the slice's
    # own `paths` unless `wire_products` overrides (see `_derive_wire_scope`).
    wire_scope = _derive_wire_scope(paths, wire_products)
    scope_label: Any = WIRE_ALL_PRODUCTS if wire_scope is None else sorted(wire_scope)
    auto_cleanup = (not keep_worktree) if keep_worktree is not None else (run is None)
    # Same production-only rule: an injected `run` must never write the REAL
    # branch-tree ledger as a side effect of a unit test.
    pointer_fn = pointer_ops if pointer_ops is not None else (
        PointerOps() if run is None else None)
    # Ownership (see `_ownership_skip`): who is calling, and whether a claiming session is still alive.
    # Production reads the steward registry's process ids; an injected runner gets `unknown` (= live).
    session_state_fn = session_state if session_state is not None else (
        _steward.StewardStore().session_state if run is None else None)

    def git(*args, cwd: str | None = None):
        return _git(runner, *args, cwd=cwd, dev_branch=dev_branch)

    if action not in {"status", "start", "integrate", "enqueue", "landed", "cleanup", "train", "sync_primary"}:
        return {"ok": False, "status": "error", "exit_code": 1,
                "error": (f"unknown action '{action}' (expected status|start|enqueue|landed|"
                          "integrate|cleanup|train|sync_primary)")}
    # ── ENQUEUE ── the default landing path (2026-11-05), a PURE PUSH since
    # 2026-11-10 (guardian spec): the branch steward makes the branch meet the
    # delivery contract; enqueue verifies it read-only and pushes the exact sha
    # to a merge-queue ref. The CI drain composes it on dev and lands it. See
    # `_enqueue` below - it never touches a worktree.

    # ── TRAIN ── merge every ready feat/<slug> into one train branch (see module doc).
    if action == "train":
        root = _resolve_primary_root(primary_root)

        def _start_train(tslug: str) -> dict[str, Any]:
            return task_branch(
                action="start", slug=tslug, confirm=True, remote=remote, dev_branch=dev_branch,
                worktrees_dir=worktrees_dir, branch_prefix=branch_prefix, wire_env=wire_env,
                primary_root=primary_root, run=run, fs=fs, pointer_ops=pointer_ops,
                project=project, paths=paths, agent=agent, role=role, parent=parent,
                brief=brief or f"integration train {tslug}", wire_products=wire_products,
                allow_stale_toolkit=True)

        return _train.run_train(
            tb=sys.modules[__name__], git=git, runner=runner, remote=remote,
            dev_branch=dev_branch, branch_prefix=branch_prefix, worktrees_dir=worktrees_dir,
            primary_root=root, slugs=slugs, name=slug, order=order, confirm=confirm,
            today=datetime.now(timezone.utc).strftime("%Y%m%d"), start_fn=_start_train,
            exists=lambda rel: os.path.exists(os.path.join(root, rel)))

    # ── SYNC_PRIMARY ── one-shot repair: fetch, then the same ff-only primary
    # fast-forward integrate ends with (removes byte-identical untracked
    # collisions; anything else refuses). Dry-run unless confirm.
    if action == "sync_primary":
        root = _resolve_primary_root(primary_root)
        if not confirm:
            return {"ok": True, "action": action, "status": "planned", "exit_code": 0,
                    "message": f"would fetch {remote} and fast-forward {root} to "
                               f"{remote}/{dev_branch} (identical untracked collisions removed)."}
        rc, _o, err = runner(["git", "-C", root, "fetch", remote, "--quiet"])
        if rc != 0:
            return {"ok": False, "action": action, "status": "error", "exit_code": 1,
                    "error": f"fetch failed: {(err or '')[:200]}"}
        res = _ff_primary_after_integrate(runner, root, dev_branch, remote)
        ok = res.get("status") in ("fast_forwarded", "up_to_date")
        return {"ok": ok, "action": action, "status": "synced" if ok else "blocked",
                "exit_code": 0 if ok else 1, "primary_ff": res,
                "message": _primary_ff_summary(res) or "primary already up to date."}

    if action == "enqueue" and slug and not _ENQUEUE_SLUG_RE.fullmatch(slug):
        # the SAME rule release_steward.request files under: it becomes a ref name and a worktree path
        return {"ok": False, "action": action, "slug": slug, "status": "error", "exit_code": 1,
                "error": (f"invalid slug {slug!r}: a slug is letters, digits and . _ / - ([A-Za-z0-9._/-]+), with no "
                          "'..' segment and no leading '/'")}
    wt_path = f"{worktrees_dir}/{slug}" if slug else None
    explicit_branch = branch
    request_head: str | None = None
    if slug and action == "enqueue" and (run is None or steward_store is not None):
        _ev = _request_evidence(slug, steward_store)
        request_head = _ev.get("head_sha")
        if not explicit_branch and _ev.get("branch"):
            explicit_branch = _ev["branch"]   # the request names its branch (e.g. feat/x-impl), not feat/<slug>
    branch = f"{branch_prefix}{slug}" if slug else None
    if action == "start" and slug and explicit_branch == f"{_spec_trace.SPIKE_PREFIX}{slug}":
        branch = explicit_branch  # spike track construction leg: start spike/<slug> (never enqueued, see spec_trace)
    branch_note: dict[str, Any] = {}
    if slug and action in {"integrate", "enqueue", "landed", "cleanup"}:
        # The branch a slug names is NOT always feat/<slug> (docs/ fix/ ... branches
        # could not be delivered, 2026-11-10): explicit branch= wins, else resolve among
        # the conventional prefixes; an ambiguous slug refuses rather than guesses.
        _res = _steward.resolve_branch_name(slug, git=git, explicit=explicit_branch, default_prefix=branch_prefix)
        if _res.get("error"):
            return {"ok": False, "action": action, "slug": slug, "status": "error", "exit_code": 1,
                    "error": _res["error"], "candidates": _res.get("candidates")}
        branch = _res["branch"]
        if _res["source"] != "default":
            branch_note = {"branch_resolved_from": _res["source"]}
    wt_resolved_from = "canonical"
    if slug and action in {"integrate", "enqueue", "landed", "cleanup"}:
        _rc_wl0, _wl0, _e0 = git("worktree", "list", "--porcelain")
        wt_path, wt_resolved_from, _elsewhere = _resolve_worktree_for_branch(
            _wl0 if _rc_wl0 == 0 else "", branch, wt_path)
    base: dict[str, Any] = {"ok": True, "action": action, "remote": remote,
                            "slug": slug, "branch": branch, "worktree": wt_path,
                            "worktree_resolved_from": wt_resolved_from, **branch_note}
    if slug and action in {"enqueue", "integrate"}:
        _spike = _spec_trace.spike_refusal(branch, action)
        if _spike:
            return {**base, **_spike}
    if action == "start" and _spec_trace.is_spike(branch):
        base["spike_track"] = _spec_trace.spike_message(str(branch), "enqueue/integrate/train")
    if slug and action == "enqueue":
        return _enqueue(
            git, runner, base=base, slug=slug, branch=branch, confirm=confirm, remote=remote,
            dev_branch=dev_branch, branch_prefix=branch_prefix, pointer_fn=pointer_fn,
            accept_unscored=accept_unscored, slice_scores_reader=slice_scores_reader,
            score=score, score_writer=score_writer, recurrence_fn=recurrence_fn, today=andon_today,
            verdict_ref=verdict_ref if verdict_ref is not None else (
                _request_verdict_ref(slug, branch) if run is None else None),
            deliverable_kwargs=deliverable_kwargs, request_head=request_head)
    if slug and action == "integrate" and wt_resolved_from == "canonical":
        _listed = [w.get("path", "") for w in _parse_worktrees(_wl0 if _rc_wl0 == 0 else "")]
        if _listed and not any(q == wt_path or q.rstrip("/").endswith("/" + wt_path.strip("/"))
                               for q in _listed):
            return {**base, "status": "error", "exit_code": 1,
                    "error": (f"no worktree has {branch} checked out, and the canonical path "
                              f"{wt_path} is not a registered worktree. Expected {branch} at "
                              f"{wt_path} (or any worktree holding it, e.g. an agent-<id> "
                              f"isolation dir) - run action='start' slug='{slug}' or "
                              f"`git worktree add {wt_path} {branch}`.")}

    # ── STATUS ── read-only: list active self-branch worktrees + ahead/behind
    if action == "status":
        git("fetch", remote, "--quiet")
        dev = _resolve(git, f"{remote}/{dev_branch}")
        rc, out, _e = git("worktree", "list", "--porcelain")
        mine: list[dict[str, Any]] = []
        for wt in _parse_worktrees(out if rc == 0 else ""):
            br = wt.get("branch", "")
            if worktrees_dir not in wt.get("path", ""):
                continue
            if not br.startswith(f"refs/heads/{branch_prefix}"):
                continue
            head = wt.get("head")
            ahead = len(_commits(git, dev, head)) if (dev and head) else None
            behind = len(_commits(git, head, dev)) if (dev and head) else None
            mine.append({
                "slug": br[len(f"refs/heads/{branch_prefix}"):],
                "branch": br[len("refs/heads/"):], "path": wt.get("path"),
                "head": head, "ahead": ahead, "behind": behind,
            })
        return {**base, "status": "status", "exit_code": 0, "dev_sha": dev,
                "active": mine,
                "message": f"{len(mine)} active self-branch worktree(s) vs {remote}/{dev_branch}."}

    if not slug:
        return {**base, "status": "error", "exit_code": 1,
                "error": f"action '{action}' requires slug=."}

    # ── START ── fetch → worktree add -b feat/<slug> origin/dev [→ wire_env]
    if action == "start":
        # A slug is ONE path segment. `workspace._detect_worktree_root` (and
        # every REPO_ROOT / LEDGER_ROOT built on it) treats the directory
        # directly under `.claude/worktrees/` as the worktree root, so
        # slug="fix/x" made every keeper run from that worktree resolve
        # REPO_ROOT to `.claude/worktrees/fix` — the pre-push ledger-drain
        # keeper then HARD-BLOCKED with "task_branch.py not found", which
        # integrate reported as "persistent concurrent pushes" (2026-10-13).
        # Refused at start only, so a pre-existing nested worktree can still
        # be integrated/cleaned.
        if "/" in slug or "\\" in slug:
            return {**base, "status": "error", "exit_code": 1,
                    "error": (f"slug {slug!r} contains a path separator — a slug is one "
                              f"segment (the branch is already namespaced feat/<slug>). "
                              f"Use e.g. {slug.replace('/', '-').replace(chr(92), '-')!r}.")}
        git("fetch", remote, "--quiet")
        dev = _resolve(git, f"{remote}/{dev_branch}")
        if not dev:
            return {**base, "status": "error", "exit_code": 1,
                    "error": f"cannot resolve {remote}/{dev_branch} (fetch failed?)."}
        if _spec_trace.is_spike(branch):
            # Spikes never pile up: no new one while another is past its timebox.
            try:
                _old = _spec_trace.expired_spikes(git, dev=dev, remote=remote, now=time.time())
            except ValueError as exc:
                return {**base, "status": "error", "exit_code": 1, "error": f"cannot check open spikes: {exc}"}
            if _old:
                return {**base, "status": "blocked", "exit_code": 1, "expired_spikes": _old,
                        "reason": (f"spike(s) past the {_spec_trace.SPIKE_TIMEBOX_DAYS}-day timebox: "
                                   f"{', '.join(r['branch'] for r in _old)}. Discard them first: task_branch "
                                   "action=cleanup branch=<spike> spike_exit='learning|spec|dropped: ...'.")}
        _iso = _isolated_agent_worktree(git, worktree_path)
        if _iso is not None:
            _evt = event_fn if event_fn is not None else (_default_event_fn if run is None else None)
            return _start_in_isolated_agent(
                git, base=base, iso=_iso, slug=slug, branch=branch, confirm=confirm, remote=remote,
                dev_branch=dev_branch, pointer_fn=pointer_fn, project=project, brief=brief, paths=paths,
                agent=agent, role=role, parent=parent, event_fn=_evt)
        plan = {**base, "base_sha": dev, "would_create": f"worktree {wt_path} on {branch} @ {dev[:9]}"}

        # resolve absolute PRIMARY tree + worktree roots for env-wiring (lazy:
        # only import settings when we actually need REPO_ROOT — keeps the
        # test path, which always injects primary_root, settings-free).
        def _roots() -> tuple[str, str]:
            root = primary_root
            if root is None:
                # LEDGER_ROOT (never REPO_ROOT): must be the PRIMARY checkout.
                # See workspace.get_ledger_root() docstring.
                from settings import LEDGER_ROOT  # lazy: avoids import cost otherwise
                root = str(LEDGER_ROOT)
            return root, _absolute_wt_path(wt_path, root)

        if not confirm:
            plan_extra: dict[str, Any] = {}
            if wire_env:
                proot, wt_root = _roots()
                would, skipped = _plan_env_wiring(proot, wt_root, fsops, wire_scope)
                if verbose:
                    plan_extra = {"wire_env": True, "wire_scope": scope_label, "would_wire": would, "skipped": skipped}
                else:
                    report_path = _write_wire_env_report(
                        proot, slug, {"wire_env": True, "wire_scope": scope_label, "would_wire": would, "skipped": skipped})
                    plan_extra = {
                        "wire_env": True, "wire_scope": scope_label,
                        "would_wire": _compact_wire_list(would),
                        "skipped": _compact_wire_list(skipped),
                        "full_report": report_path,
                    }
            return {**plan, **plan_extra, "status": "planned", "exit_code": 0,
                    "message": f"will fork {branch} off {remote}/{dev_branch} ({dev[:9]}) at "
                               f"{wt_path}{' + auto-wire the §5a verification env' if wire_env else ''}. "
                               "Pass confirm=True. Then work THERE + commit; "
                               "land it with action='enqueue' (the CI merge queue), then action='landed'."}
        rc, out, err = git("worktree", "add", wt_path, "-b", branch, f"{remote}/{dev_branch}")
        already_existed = False
        if rc != 0:
            # Idempotent retrofit (the "worktree created outside task_branch"
            # edge case): a worktree that ALREADY EXISTS on exactly THIS
            # branch — forked by a bare `git worktree add`, or `start` being
            # re-run after `wire_env` shipped — is not a failure to surface;
            # `start` becomes "ensure this worktree exists + is wired", so
            # the retrofit path is a real re-runnable command, not a dead
            # end that sends the caller to a manual symlink recipe. Any
            # OTHER failure (path exists on a DIFFERENT branch, a genuine
            # git error) still surfaces as an error, unchanged.
            _rc_list, list_out, _e = git("worktree", "list", "--porcelain")
            existing_branch = _branch_for_path(list_out if _rc_list == 0 else "", wt_path)
            _adopt, _adopt_from, _elsewhere = _resolve_worktree_for_branch(
                list_out if _rc_list == 0 else "", branch, wt_path)
            if existing_branch == branch:
                already_existed = True
            elif _elsewhere:
                # The branch is already checked out in another worktree (e.g. an
                # Agent-tool isolation dir): adopt it instead of failing.
                already_existed = True
                wt_path = _adopt
                plan = {**plan, "worktree": wt_path, "worktree_resolved_from": _adopt_from}
            else:
                return {**plan, "status": "error", "exit_code": 1,
                        "error": f"worktree add failed: {err.strip() or out.strip()}"}
        wired_extra: dict[str, Any] = {}
        wired_count = 0
        if wire_env:
            proot, wt_root = _roots()
            would, skipped = _plan_env_wiring(proot, wt_root, fsops, wire_scope)
            created, failed = _apply_env_wiring(would, fsops)
            wired_count = len(created)
            all_skipped = skipped + failed
            wire_warnings = [f"LOUD: {f['reason']}" for f in failed if f.get("kind") == "node_install"]
            if verbose:
                wired_extra = {"wire_env": True, "wire_scope": scope_label, "wired": created, "skipped": all_skipped}
            else:
                report_path = _write_wire_env_report(
                    proot, slug, {"wire_env": True, "wire_scope": scope_label, "wired": created, "skipped": all_skipped})
                wired_extra = {
                    "wire_env": True, "wire_scope": scope_label,
                    "wired": _compact_wire_list(created),
                    "skipped": _compact_wire_list(all_skipped),
                    "full_report": report_path,
                }
            if wire_warnings:
                wired_extra["wire_warnings"] = wire_warnings
        pointer_result = _pointer_claim(
            pointer_fn, branch=branch, base_ref=f"{remote}/{dev_branch}@{dev[:9]}",
            commit=dev[:9], wt_path=wt_path, slug=slug, project=project, brief=brief,
            paths=paths, agent=agent, role=role, parent=parent)
        return {**plan, **wired_extra, "status": "started", "exit_code": 0,
                "already_existed": already_existed, "pointer": pointer_result,
                "message": f"{'reused already-existing' if already_existed else 'created'} "
                           f"{wt_path} on {branch}"
                           f"{' + wired %d env symlink(s)' % wired_count if wire_env else ''}. "
                           f"Work there (cd {wt_path}), commit on {branch}, then "
                           f"noctus.dev.task_branch action='enqueue' slug='{slug}' (the CI merge queue; "
                           f"then action='landed'). 'integrate' is the fallback for when Actions is down."}

    # ── INTEGRATE ── rebase onto origin/dev → FF-push HEAD→dev (retry on race)
    if action == "landed":
        return _landed(git, runner, base=base, slug=slug, branch=branch, wt_path=wt_path,
                       confirm=confirm, remote=remote, dev_branch=dev_branch,
                       primary_root=primary_root, pointer_fn=pointer_fn,
                       auto_cleanup=auto_cleanup, post_integrate_fn=post_integrate_fn,
                       task_branch_fn=task_branch,
                       cleanup_kwargs=dict(remote=remote, dev_branch=dev_branch,
                                           worktrees_dir=worktrees_dir, branch_prefix=branch_prefix,
                                           primary_root=primary_root, run=run, fs=fs, settle=settle,
                                           pointer_ops=pointer_ops, verbose=verbose,
                                           caller_session=caller_session, session_state=session_state_fn,
                                           settle_and_drain=post_integrate_fn is None,
                                           allow_stale_toolkit=True),
                       status_reader=queue_status_reader)

    if action == "integrate":
        git("fetch", remote, "--quiet")
        dev = _resolve(git, f"{remote}/{dev_branch}")
        head = _resolve(git, branch)
        if not dev or not head:
            return {**base, "status": "error", "exit_code": 1,
                    "error": f"cannot resolve {remote}/{dev_branch} or {branch}."}
        # Migration files THIS branch introduces relative to dev, BEFORE the
        # rebase moves anything — used below to scope the post-rebase
        # collision gate to directories this integrate actually touches (so
        # an unrelated product's migration collision elsewhere in the repo
        # never false-blocks an integrate that has nothing to do with it).
        _rc_mig, _mig_diff_out, _mig_diff_err = git("diff", "--name-only", f"{dev}...{head}")
        introduced_migrations = sorted({
            ln.strip() for ln in _mig_diff_out.splitlines()
            if ln.strip().endswith(".sql") and "/backend/migrations/" in ln.strip()
        })
        introduced_migration_dirs = {
            p.rsplit("/", 1)[0] for p in introduced_migrations
        }
        ahead = _commits(git, dev, head)
        if not ahead and _is_ancestor(git, head, dev):
            return {**base, "status": "up_to_date", "exit_code": 0, "dev_sha": dev,
                    "message": f"{branch} has nothing {remote}/{dev_branch} lacks — nothing to integrate."}
        # Slice-score gate (engineer slices must be measured before they land).
        # Train: each rider is checked, not just the train branch.
        _gate_refusal, _unscored_accept, _scored_now = _slice_score_gate(
            git, slug=slug, branch=branch, branch_prefix=branch_prefix, dev=dev, head=head,
            pointer_fn=pointer_fn, accept_unscored=accept_unscored,
            slice_scores_reader=slice_scores_reader, score=score, score_writer=score_writer,
            confirm=confirm)
        if _gate_refusal:
            return {**base, **_gate_refusal}
        behind = _commits(git, head, dev)
        plan = {**base, "dev_sha": dev, "branch_sha": head,
                "ahead": len(ahead), "behind": len(behind), "incoming_commits": ahead[:20],
                **({"accepted_unscored": _unscored_accept} if _unscored_accept else {}),
                **({"slice_score": _scored_now} if _scored_now else {})}
        if not confirm:
            return {**plan, "status": "planned", "exit_code": 0,
                    "message": (f"will rebase {branch} onto {remote}/{dev_branch} "
                                f"(behind {len(behind)}) then FF-push {len(ahead)} commit(s) → "
                                f"{dev_branch} (retry on concurrent-push race). Pass confirm=True.")}
        # ACT — auto-stash known-benign refresh artifacts, then rebase-then-push
        # loop; fetch fresh each iteration (the race).
        #
        # ROOT-CAUSE FIX (2026-05-28, N=5+ observed): pre-commit / cache-refresh
        # hooks write side-effect files into the worktree (KNOWLEDGE-BASE/
        # AGENT-CONTEXT.md, project-history/vector-costs.ndjson, etc.). These
        # appear in `git status --porcelain` ⇒ `git rebase` refuses ("error:
        # cannot rebase: You have unstaged changes") ⇒ tool returns rc≠0 ⇒ tool
        # surfaces status=conflict with empty conflicted_files. The actual rebase
        # would be a clean FF — there are no real conflicts. Fix: classify dirty
        # files into benign (the known patterns) vs real (actual task work);
        # auto-stash benign files before the rebase, pop stash after success.
        # Only if REAL dirty files exist (not just benign ones) do we block.
        # wt_path is repo-relative; every `cwd=`/`-C` use below needs an ABSOLUTE
        # path — the fresh-subprocess fallback's cwd is not the repo root, so a
        # relative cwd raised FileNotFoundError (2026-10-02).
        wt_path = _absolute_wt_path(wt_path, _resolve_primary_root(primary_root))
        benign_stashed = False
        if verbose:
            logger.debug("task_branch.integrate: classifying dirty files in %s", wt_path)
        benign_files, real_files = _classify_dirty_files(runner, wt_path)
        # `project-history/*.ndjson` ledger rows are benign but must NEVER be
        # stashed — the stash stack is shared with every other worktree of
        # this repo (see `_benign_stash.is_ledger_ndjson`; 2026-09-16 near-loss,
        # recovered by hand at `3789fefc`). Commit them instead; only the
        # genuinely-derived remainder (`.claude/cache/*`, KB-count docs) is
        # still stash-and-popped below.
        ledger_files, stash_files = _shared_partition_ledger(benign_files)
        if ledger_files:
            if verbose:
                logger.debug("task_branch.integrate: committing %d ledger row(s) "
                             "instead of stashing: %s", len(ledger_files), ledger_files)
            if _commit_ledger_rows_in_worktree(runner, wt_path, ledger_files, verbose) is None:
                # Best-effort fell through (e.g. a pre-commit hook already staged
                # the identical content moments earlier, leaving a git index
                # quirk with nothing real left to commit) — fall back to the
                # historically-safe stash rather than leaving these paths
                # unresolved and blocking the rebase.
                stash_files = ledger_files + stash_files
        if real_files and not stash_files:
            # Real dirty files with no stashable benign files — block before even
            # trying to rebase (saves one rebase attempt + abort cycle).
            if verbose:
                logger.debug("task_branch.integrate: real dirty files block rebase: %s",
                             real_files)
        elif stash_files:
            if verbose:
                logger.debug("task_branch.integrate: found %d benign artifact(s) to stash: %s",
                             len(stash_files), stash_files)
            benign_stashed = _stash_benign_artifacts(runner, wt_path, stash_files, verbose)
            if benign_stashed and verbose:
                logger.debug("task_branch.integrate: benign artifacts stashed; "
                             "proceeding with rebase")

        push_failures: list[dict[str, Any]] = []
        all_renumbered: list[dict] = []  # accumulates across retry attempts (rare — see the loop body)
        kb_counts_result: dict[str, Any] | None = None  # last attempt's regen result
        for attempt in range(1, max_retries + 1):
            if verbose:
                logger.debug("task_branch.integrate: attempt %d/%d — fetch + rebase",
                             attempt, max_retries)
            git("fetch", remote, "--quiet")
            if attempt == 1 and doc_staleness_fn is not None:
                # Fast fail BEFORE rebase/gates/push: the pre-push hook would
                # bounce this later, after the engineer already returned.
                _mrc, _mb, _ = git("merge-base", f"{remote}/{dev_branch}", branch, cwd=wt_path)
                if _mrc == 0 and _mb.strip():
                    ds_range = f"{_mb.strip()}..{branch}"
                    try:
                        ds_issues = doc_staleness_fn(wt_path, ds_range)
                    except Exception as exc:  # unmeasurable is surfaced, never a silent pass
                        ds_issues = [{"doc": "<keeper>", "issue": f"doc-staleness check errored: {exc}"}]
                    if ds_issues:
                        if benign_stashed:
                            _pop_stash(runner, wt_path, benign_stashed, verbose)
                            benign_stashed = False
                        block = format_doc_staleness_block(ds_issues, ds_range)
                        return {**plan, "status": "doc_staleness", "exit_code": 1,
                                "doc_staleness": ds_issues,
                                "reason": block, "message": block + " Not rebased, not pushed."}
                    if decision_audit_fn is not None:
                        try:  # warn-only: never blocks the merge path; the summary rides on every result
                            plan = {**plan, "decision_audit": decision_audit_fn(wt_path, _mb.strip(), slug)}
                        except Exception as exc:  # unmeasurable is surfaced, never a silent pass
                            plan = {**plan, "decision_audit": {"mode": "warn", "status": "inconclusive",
                                                                "error": f"decision audit errored: {exc}"}}
            if attempt > 1:
                # Safety net: a previous attempt's KB-count regen may have left
                # its DERIVED docs dirty/staged; they are regenerated after this
                # rebase anyway, so never let them refuse it.
                _b, _r = _classify_dirty_files(runner, wt_path)
                _derived = [f for f in _b if f in _KB_COUNTS_DERIVED]
                if _derived:
                    _shared_discard_derived(
                        lambda *a: runner(["git", *a], cwd=wt_path), _derived,
                        log_prefix="task_branch.integrate")
            # A train carries merge commits: --rebase-merges replays them as merges
            # (rider tips stay ancestors, resolutions kept) instead of flattening.
            # 2026-11-05: ANY branch carrying a merge commit gets the same
            # treatment, not only `train-*` slugs. A combining branch (e.g.
            # feat/julia-golive = dev + merge --no-ff of a feature line, with
            # hand-resolved conflicts) was flattened by a plain rebase, which
            # replayed the merged line's commits one by one and re-hit the very
            # conflicts its merge commit had already resolved.
            _mrc_m, _merges, _ = git("rev-list", "--merges", f"{remote}/{dev_branch}..HEAD", cwd=wt_path)
            _carries_merge = _mrc_m == 0 and bool(_merges.strip())
            _rb = (("--rebase-merges",) if (_train.is_train_slug(slug) or _carries_merge) else ())
            if _rb:
                # Merge dev in first so --rebase-merges keeps the train's resolutions
                # (task_branch_train.sync_with_dev); a real dev-vs-train conflict stops here.
                mconf = _train.sync_with_dev(runner, wt_path, f"{remote}/{dev_branch}")
                if mconf:
                    if benign_stashed:
                        _pop_stash(runner, wt_path, benign_stashed, verbose)
                        benign_stashed = False
                    return {**plan, "status": "conflict", "exit_code": 1,
                            "conflicted_files": mconf, "blocked_by_dirty": [],
                            "message": (f"merging {remote}/{dev_branch} into train {branch} hit conflicts in "
                                        f"{mconf}; aborted. Merge {remote}/{dev_branch} into the train "
                                        "worktree, resolve, commit (plain `git commit`), then re-run integrate.")}
            rc, out, err = git("rebase", *_rb, f"{remote}/{dev_branch}", cwd=wt_path)
            if rc != 0:
                # Rebase failed — distinguish "refused" (worktree still dirty after
                # stash, rebase never started) from "conflicted" (rebase started and
                # hit content conflicts). The discriminator is the presence of the
                # `.git/rebase-merge` (or `.git/rebase-apply`) directory: git creates
                # this directory as soon as the rebase begins applying patches; if it
                # is ABSENT after a rc≠0, the rebase was REFUSED before it started
                # (e.g. "error: cannot rebase: You have unstaged changes") — likely
                # hook chatter re-dirtying the worktree after our stash. A "refused"
                # rebase has no `--abort` state and `diff --diff-filter=U` returns
                # nothing, producing the phantom status=conflict with empty
                # conflicted_files. In that case surface as dirty-block, not conflict.
                rebase_in_progress = _rebase_in_progress(runner, wt_path)
                _rc2, cout, _ce = git("diff", "--name-only", "--diff-filter=U", cwd=wt_path)
                conflicted = [ln.strip() for ln in cout.splitlines() if ln.strip()]
                abort_state: dict[str, Any] | None = None
                if rebase_in_progress:
                    abort_state = _abort_rebase_verified(runner, wt_path)
                # Restore the stash even on failure so the worktree is clean.
                if benign_stashed:
                    _pop_stash(runner, wt_path, benign_stashed, verbose)
                    benign_stashed = False
                # Re-classify after the abort (or refused) to give accurate diagnostics.
                benign_after, real_after = _classify_dirty_files(runner, wt_path)
                _rc3, staged_out, _e3 = git("diff", "--cached", "--name-only", cwd=wt_path)
                staged_after = [ln.strip() for ln in (staged_out or "").splitlines() if ln.strip()]
                if not rebase_in_progress and not conflicted:
                    # Rebase was REFUSED (never started) — hook chatter re-dirtied the
                    # worktree after we stashed. Surface as a dirty-block, not a conflict,
                    # so the caller knows to inspect the worktree's dirty files rather
                    # than looking for merge conflicts. This is Bug B's phantom conflict.
                    refused_msg = (err or out or "").strip()
                    if verbose:
                        logger.debug(
                            "task_branch.integrate: rebase was REFUSED (no rebase-merge dir), "
                            "not conflicted. stderr: %s", refused_msg)
                    return {**plan, "status": "dirty_blocked", "exit_code": 1,
                            "conflicted_files": [],
                            "blocked_by_dirty": real_after,
                            "dirty_benign": benign_after,
                            "staged": staged_after,
                            "rebase_refused": True,
                            "message": (
                                f"rebase of {branch} onto {remote}/{dev_branch} was REFUSED "
                                f"(the worktree is dirty after auto-stash — likely post-checkout "
                                f"hook chatter re-dirtied files). No conflict markers present. "
                                f"Dirty files: real={real_after} benign={benign_after} "
                                f"staged={staged_after}. "
                                f"git output: {refused_msg or '(none)'}. "
                                f"Run `git status` in the worktree, resolve the dirty files "
                                f"(commit or stash), then re-run integrate.").strip()}
                detail = (f"Dirty files present before rebase: benign={benign_files} "
                          f"real={real_files}; conflicted after rebase: {conflicted}. "
                          f"If conflicted_files is empty, check for uncommitted "
                          f"non-benign files in the worktree."
                          if not conflicted else "")
                return {**plan, "status": "conflict", "exit_code": 1,
                        "conflicted_files": conflicted,
                        "blocked_by_dirty": real_after,
                        **({"rebase_abort": abort_state} if abort_state else {}),
                        "message": (f"rebase of {branch} onto {remote}/{dev_branch} hit conflicts "
                                    f"in {conflicted or 'unknown files'}; "
                                    + ("STUCK: `git rebase --abort` did NOT clear the rebase state in "
                                       f"{wt_path} - run it by hand there. " if abort_state and abort_state["state_left"]
                                       else "aborted to keep the worktree clean. ")
                                    + "Resolve manually in the worktree, then re-run "
                                    f"integrate. {detail}").strip()}
            if verbose:
                logger.debug("task_branch.integrate: rebase succeeded; pushing to %s", dev_branch)
            # LEDGER_ROOT (never REPO_ROOT): must be the PRIMARY checkout. See
            # workspace.get_ledger_root() docstring. Computed unconditionally
            # (not just when migrations were touched) — the merged-tip check
            # below needs it too.
            from settings import LEDGER_ROOT as _LEDGER_ROOT  # lazy, mirrors _default_run_local
            abs_wt_path = str((_LEDGER_ROOT / wt_path).resolve())
            # ── Migration-number collision gate — the SECOND backstop ──
            #
            # Reuses `check_migration_number_collision` UNCHANGED (Leg A
            # stays high/blocking, Leg B stays warning at pre-commit — this
            # does NOT touch that). The worktree just rebased onto FRESH
            # origin/dev, so Leg A's plain directory scan now sees BOTH
            # origin/dev's migrations AND this branch's new one(s) together —
            # a real on-disk duplicate needs no new detection logic here.
            #
            # WHY block here when pre-commit Leg B only warns: at pre-commit
            # time neither of two parallel branches has "lost" yet, so
            # blocking would punish whichever happens to commit first for
            # something not their fault (see check_migration_number_collision's
            # own docstring). At INTEGRATE time that ambiguity is gone — by
            # definition, whoever calls integrate right now is the one about
            # to land on dev, i.e. always the "merges second" party relative
            # to any still-unmerged sibling. Blocking here has no legitimate-
            # first-mover casualty; it just moves today's incident's discovery
            # from "the tech-lead's eventual commit, after all the work is
            # done" to "the moment THIS branch tries to land."
            #
            # Scoped to directories THIS branch's own migrations touch, so an
            # unrelated collision elsewhere in the repo never false-blocks an
            # integrate that has nothing to do with it.
            if introduced_migration_dirs and migration_check_fn is not None:
                try:
                    mig_findings = migration_check_fn(abs_wt_path)
                except Exception as exc:  # never let the checker crash integrate
                    mig_findings = []
                    if verbose:
                        logger.debug("task_branch.integrate: migration_check_fn raised: %s", exc)
                # Scoped to the FILES this branch introduces, not merely their
                # directory: a collision between two OTHER branches in a
                # directory this branch also writes to is theirs to resolve
                # (2026-09-28: igig 032 on two sibling branches blocked an
                # integrate whose only igig file was 031). A finding without
                # structured `names` (older checker) keeps the directory scope.
                introduced_names = {p.rsplit("/", 1)[-1] for p in introduced_migrations}
                relevant = [
                    f for f in mig_findings
                    if str(f.get("file", "")).rstrip("/") in introduced_migration_dirs
                    and ("names" not in f or introduced_names & set(f["names"]))
                ]
                if relevant:
                    # ── RENUMBER, not block — the mechanism behind the wall ──
                    # (see the module comment above `_MIGRATION_NUM_RE`). Only
                    # the deterministic, verified-not-yet-applied shape is
                    # auto-resolved; everything else still blocks below,
                    # unchanged from before this existed.
                    _rc_bf, _bf_out, _bf_err = git(
                        "diff", "--name-only", f"{remote}/{dev_branch}...HEAD", cwd=wt_path)
                    branch_files = [ln.strip() for ln in (_bf_out or "").splitlines() if ln.strip()]
                    renumber_result = _attempt_migration_renumber(
                        runner=runner, fs=fsops, wt_path=wt_path, abs_wt_path=abs_wt_path,
                        introduced_migrations=introduced_migrations, relevant=relevant,
                        applied_check_fn=migration_applied_check_fn, verbose=verbose,
                        branch_files=branch_files)
                    for done in renumber_result["renumbered"]:
                        old_full = f"{done['directory']}/{done['old_name']}"
                        new_full = done["new"]
                        if old_full in introduced_migrations:
                            introduced_migrations = sorted(
                                [p for p in introduced_migrations if p != old_full] + [new_full])
                    all_renumbered.extend(renumber_result["renumbered"])
                    if renumber_result["unresolved"]:
                        if benign_stashed:
                            _pop_stash(runner, wt_path, benign_stashed, verbose)
                            benign_stashed = False
                        return {**plan, "status": "blocked", "exit_code": 1,
                                "introduced_migrations": introduced_migrations,
                                "migration_collision_findings": relevant,
                                "migration_renumber": renumber_result,
                                "reason": (
                                    f"{branch} introduces a migration-number collision "
                                    f"({len(relevant)} finding(s)) that could not be "
                                    "auto-renumbered — see migration_renumber.unresolved "
                                    "for the exact reason per file. This is the SAME "
                                    "check pre-commit runs "
                                    "(check_migration_number_collision); it fires here "
                                    "too because a rebase onto fresh origin/dev is "
                                    "exactly the moment a latent (pre-commit "
                                    "warning-only) collision becomes real."),
                                "message": (
                                    f"rebase of {branch} onto {remote}/{dev_branch} succeeded, "
                                    "but the resulting tree carries a migration-number "
                                    "collision this branch introduced that could not be "
                                    "safely auto-renumbered. Not pushed."
                                )}
                    if verbose:
                        logger.debug(
                            "task_branch.integrate: auto-renumbered %d migration(s): %s",
                            len(renumber_result["renumbered"]), renumber_result["renumbered"])
            # ── Merged-tip verification — fast, scoped, refuses only on a
            # MEASURED NEW red (see module comment above `_merged_tip_red_is_new`).
            merged_tip_result = None
            baseline_note = ""
            if verify_merged_tip and merged_tip_check_fn is not None:
                try:
                    merged_tip_result = merged_tip_check_fn(
                        abs_wt_path, f"{remote}/{dev_branch}")
                except Exception as exc:  # never let the checker crash integrate
                    merged_tip_result = {"status": "error", "error": str(exc)}
                    if verbose:
                        logger.debug("task_branch.integrate: merged_tip_check_fn raised: %s", exc)
                new_red_gates = [
                    g for g in (merged_tip_result or {}).get("gates", []) or []
                    if g.get("ran") and g.get("exit_code") not in (0, None)
                    and not g.get("harness_suspect")
                    and _merged_tip_red_is_new(g.get("gate", ""), merged_tip_result.get("scope"))
                ]
                if new_red_gates and merged_tip_baseline_fn is not None:
                    names = [g.get("gate", "") for g in new_red_gates]
                    try:
                        bl = merged_tip_baseline_fn(names, f"{remote}/{dev_branch}")
                    except Exception as exc:
                        bl = {"status": "error", "error": f"{type(exc).__name__}: {exc}", "gates": {}}
                    dev_gates = bl.get("gates") or {}
                    pre_existing = [n for n in names
                                    if (dev_gates.get(n) or {}).get("outcome") == "red"]
                    inconclusive = [n for n in names if n not in pre_existing
                                    and (dev_gates.get(n) or {}).get("outcome") != "green"]
                    bl["pre_existing_on_dev"] = pre_existing
                    bl["inconclusive"] = inconclusive
                    if isinstance(merged_tip_result, dict):
                        merged_tip_result["baseline"] = bl
                    new_red_gates = [g for g in new_red_gates if g.get("gate") not in pre_existing]
                    if pre_existing:
                        baseline_note += (f" pre_existing_on_dev (also red on {remote}/{dev_branch}, "
                                          f"not blocking): {pre_existing}.")
                    if inconclusive and new_red_gates:
                        baseline_note += (f" baseline inconclusive for {inconclusive} — cannot "
                                          "claim they are pre-existing, so they block.")
                if new_red_gates:
                    if benign_stashed:
                        _pop_stash(runner, wt_path, benign_stashed, verbose)
                        benign_stashed = False
                    return {**plan, "status": "blocked", "exit_code": 1,
                            "introduced_migrations": introduced_migrations,
                            "merged_tip_check": merged_tip_result,
                            "reason": (
                                f"{branch} rebased onto {remote}/{dev_branch} cleanly, but "
                                f"{len(new_red_gates)} gate(s) this branch's own diff plausibly "
                                "caused now fail on the merged tip — see merged_tip_check.gates "
                                "for the per-gate detail. A pre-existing red already on "
                                f"{dev_branch} (or a fleet-wide fan-out on a product this "
                                "branch never touched) would NOT have blocked here."),
                            "message": (
                                f"rebase of {branch} onto {remote}/{dev_branch} succeeded, but "
                                f"{len(new_red_gates)} gate(s) newly fail on the merged tip. "
                                "Not pushed." + baseline_note + _failing_tests_note(new_red_gates))}
                elif verbose:
                    logger.debug("task_branch.integrate: merged-tip check status=%s "
                                 "(pushing regardless — no NEW red found)",
                                 (merged_tip_result or {}).get("status"))
            # ── Silence is not a pass (2026-10-19): an IN-SCOPE gate that timed
            # out produced no verdict — block, unless the caller names it in
            # `accept_unmeasured` WITH a reason (audited in result + pointer).
            accepted_unmeasured = None
            if verify_merged_tip and merged_tip_result is not None:
                timed_out = _timed_out_in_scope_gates(merged_tip_result)
                if timed_out:
                    accepted = set(accept_unmeasured or [])
                    reason_txt = (accept_unmeasured_reason or "").strip()
                    unaccepted = [t for t in timed_out if t["gate"] not in accepted]
                    if unaccepted or len(reason_txt) < 10:
                        if benign_stashed:
                            _pop_stash(runner, wt_path, benign_stashed, verbose)
                            benign_stashed = False
                        names_ = ", ".join(t["gate"] for t in (unaccepted or timed_out))
                        return {**plan, "status": "gate_timeout", "exit_code": 1,
                                "introduced_migrations": introduced_migrations,
                                "merged_tip_check": merged_tip_result,
                                "merged_tip_timed_out": timed_out,
                                "reason": (
                                    f"{branch} rebased onto {remote}/{dev_branch} cleanly, but "
                                    f"{len(timed_out)} in-scope merged-tip gate(s) timed out with no "
                                    f"verdict: {names_}. Silence is not a pass. Re-run integrate "
                                    "(load may have starved them), run them by hand, or pass "
                                    "accept_unmeasured=[gate...] WITH accept_unmeasured_reason "
                                    "(>=10 chars; recorded in the result and the branch pointer)."),
                                "message": (
                                    f"integrate of {branch} blocked: gate_timeout on {names_}. "
                                    "Not pushed.")}
                    accepted_unmeasured = {
                        "gates": [t["gate"] for t in timed_out], "reason": reason_txt}
            # ── Hardware admission (2026-11-04): a merged-tip gate the machine-wide
            # admission gate never admitted was NOT RUN — the box was saturated.
            # That is no verdict; never integrate on it, and there is no
            # accept-anyway path (retry when a slot frees). KB § PATTERNS/devops/
            # hardware-admission-budget.md
            if verify_merged_tip and merged_tip_result is not None:
                waiting = [{"gate": str(g.get("gate", "?")),
                            "blocked_by": (g.get("waiting_for_slot") or {}).get("blocked_by", [])}
                           for g in (merged_tip_result.get("gates") or [])
                           if g.get("waiting_for_slot")]
                if waiting:
                    if benign_stashed:
                        _pop_stash(runner, wt_path, benign_stashed, verbose)
                        benign_stashed = False
                    names_ = ", ".join(w["gate"] for w in waiting)
                    return {**plan, "status": "waiting_for_slot", "exit_code": 1,
                            "introduced_migrations": introduced_migrations,
                            "merged_tip_check": merged_tip_result,
                            "merged_tip_waiting_for_slot": waiting,
                            "reason": (
                                f"{branch} rebased onto {remote}/{dev_branch} cleanly, but the "
                                f"hardware admission gate did not admit {len(waiting)} merged-tip "
                                f"gate(s): {names_} within the shared queue window "
                                f"({int(integrate_slot_wait_s())} s, FIFO; "
                                "NOCTUS_INTEGRATE_SLOT_WAIT_S). The machine stayed saturated — no "
                                "verdict was produced. Re-run integrate when "
                                "`noctus.dev.hw_admission` reports would_admit."),
                            "message": (
                                f"integrate of {branch} held: waiting_for_slot on {names_}. "
                                "Not pushed.")}
            # ── KB-counts regeneration — ONCE, here, not per feature commit
            # (see the module comment above `_default_regenerate_kb_counts`
            # and `scripts/hooks/pre-commit` § 2). Best-effort: a failure is
            # reported, never blocks a clean integrate.
            if regenerate_kb_counts_at_integrate and kb_counts_regenerate_fn is not None:
                kb_counts_result = _regenerate_and_commit_kb_counts(
                    runner, wt_path, abs_wt_path, kb_counts_regenerate_fn, verbose)
                if kb_counts_result.get("committed") and verbose:
                    logger.debug("task_branch.integrate: KB-counts regen committed: %s",
                                 kb_counts_result.get("paths"))
            remote_before_push = _resolve(git, f"{remote}/{dev_branch}")
            rc, out, err = git("push", remote, f"HEAD:refs/heads/{dev_branch}", cwd=wt_path)
            if rc != 0:
                push_failures.append(_classify_push_failure(
                    git, remote, dev_branch, remote_before_push, out, err))
                if push_failures[-1]["kind"] != "race":
                    # NOT a lost race: a pre-push hook (or other non-FF failure)
                    # said no. Retrying cannot help and relabelling the verdict
                    # as "concurrent pushes" hides the actionable reason.
                    if benign_stashed:
                        _pop_stash(runner, wt_path, benign_stashed, verbose)
                    pf = push_failures[-1]
                    return {**plan, "status": "blocked", "exit_code": 1,
                            "push_failure": pf["kind"],
                            "hook_output": pf["tail"],
                            "reason": (
                                f"push of {branch} to {remote}/{dev_branch} was rejected "
                                f"({_PUSH_FAILURE_WHY.get(pf['kind'], 'for a non-race reason')}); "
                                f"{remote}/{dev_branch} did not move, so this is not a "
                                f"concurrent-push race and was not retried. Output tail:\n{pf['tail']}"),
                            "message": (
                                f"push to {dev_branch} rejected ({pf['kind']}); not retried. "
                                "Fix what the hook/remote names, then re-run integrate.")}
            if rc == 0:
                # Pop stash AFTER the push so the worktree ends clean (the benign
                # files reappear but that's fine — they're tracked + committed elsewhere).
                if benign_stashed:
                    _pop_stash(runner, wt_path, benign_stashed, verbose)
                    benign_stashed = False
                new_dev = _resolve(git, f"{remote}/{dev_branch}")
                new_head = _resolve(git, branch)
                result = {**plan, "status": "integrated", "exit_code": 0, "attempts": attempt,
                          "new_dev_sha": new_dev, "verified": new_dev == new_head,
                          "introduced_migrations": introduced_migrations,
                          "message": (f"integrated {len(ahead)} commit(s) to {dev_branch} "
                                      f"(attempt {attempt}). Tear down: action='cleanup' slug='{slug}'.")}
                if all_renumbered:
                    result["migration_renumber"] = {"renumbered": all_renumbered}
                    result["message"] += (
                        f" Auto-renumbered {len(all_renumbered)} migration(s) on rebase — "
                        "see migration_renumber.")
                if accepted_unmeasured:
                    result["merged_tip_accepted_unmeasured"] = accepted_unmeasured
                    result["message"] += (
                        " ACCEPTED-UNMEASURED (timed out, audited): "
                        + ", ".join(accepted_unmeasured["gates"])
                        + f" — reason: {accepted_unmeasured['reason']}.")
                if merged_tip_result is not None:
                    result["merged_tip_check"] = merged_tip_result
                    defaulted = _gate_budget.budget_defaulted_warnings(
                        [str(g.get("gate", "")) for g in
                         (merged_tip_result.get("gates") or []) if g.get("ran") or
                         _gate_budget.is_timeout_summary(g.get("summary"))])
                    if defaulted:
                        result["budget_defaulted"] = defaulted
                        result["message"] += (
                            " budget_defaulted (no declared gate budget): "
                            + ", ".join(d["gate"] for d in defaulted) + ".")
                    if baseline_note:
                        result["message"] += baseline_note
                    unmeasured = _unmeasured_gates(merged_tip_result)
                    if unmeasured:
                        result["merged_tip_unmeasured"] = unmeasured
                        result["message"] += (
                            f" UNMEASURED on the merged tip ({len(unmeasured)}): "
                            + ", ".join(u["gate"] for u in unmeasured)
                            + " — not judged by this integrate; CI is their verdict "
                            "(see merged_tip_unmeasured).")
                if kb_counts_result is not None:
                    result["kb_counts_regenerate"] = kb_counts_result
                    if kb_counts_result.get("committed"):
                        result["message"] += " Regenerated + committed KB derived counts."
                # Record the POST-REBASE sha: the pre-rebase commit a hand
                # pointer carried is never on dev, which is why pointers could
                # not be proven integrated and stayed on_going for months.
                result["pointer"] = _pointer_transition(
                    pointer_fn, branch=branch, status="integrated-worktree-live",
                    commit=(new_head or "")[:9] or None,
                    notes=f"task_branch integrate → {dev_branch}@{(new_dev or '')[:9]}"
                          + (f" | accepted-unmeasured {accepted_unmeasured['gates']}: "
                             f"{accepted_unmeasured['reason']}" if accepted_unmeasured else ""))
                if post_integrate_fn is None:
                    # Inline tail (tests / injected runner): unchanged ordering.
                    if settle_fn is not None:
                        try:
                            result["cache_settle"] = settle_fn()
                        except Exception as e:  # best-effort — never fail a clean integrate
                            result["cache_settle"] = {"ok": False, "error": str(e)}
                    # 🔴 AFTER the settle AND the pointer write, deliberately — see
                    # `_drain_ledgers_from_primary`. Both dirty ledgers, so a drain
                    # placed before them could never ship what they write.
                    try:
                        result["ledger_drain"] = _drain_ledgers_from_primary(
                            runner, root=_resolve_primary_root(primary_root),
                            dev_branch=dev_branch, remote=remote, verbose=verbose)
                    except Exception as e:  # best-effort — never fail a clean integrate
                        result["ledger_drain"] = {"ok": False, "error": str(e)}
                # Move the primary checkout onto what was just pushed (ff-only;
                # see the carve-out note under `_BANNED_TOKENS`). AFTER the drain:
                # the drain may itself push from the primary.
                result["primary_ff"] = _ff_primary_after_integrate(
                    runner, _resolve_primary_root(primary_root), dev_branch, remote)
                ff_line = _primary_ff_summary(result["primary_ff"])
                if ff_line:
                    result["message"] += f" {ff_line}."
                # ── AUTO-CLEANUP — compliance by construction (2026-10-09).
                # Reuses the `cleanup` action below verbatim (same merged
                # check, refuse-if-dirty, pointer -> shipped, claim release);
                # never a parallel implementation. LAST on purpose: it runs
                # its own settle + drain, and removes the caller's cwd.
                if _train.is_train_slug(slug):
                    result["train_riders"] = _train_riders_after_integrate(
                        git, task_branch, dev, new_head, auto_cleanup,
                        dict(remote=remote, dev_branch=dev_branch, worktrees_dir=worktrees_dir,
                             branch_prefix=branch_prefix, primary_root=primary_root, run=run,
                             fs=fs, settle=settle, pointer_ops=pointer_ops, verbose=verbose,
                             settle_and_drain=post_integrate_fn is None,
                             allow_stale_toolkit=True))
                    result["message"] += (
                        f" Train riders: {[r['slug'] for r in result['train_riders']]}.")
                if auto_cleanup:
                    result["auto_cleanup"] = _auto_cleanup_after_integrate(
                        runner, wt_path, slug, task_branch, branch=branch, pointer_fn=pointer_fn,
                        caller=caller_session, session_state=session_state_fn, kwargs=dict(
                            remote=remote, dev_branch=dev_branch,
                            worktrees_dir=worktrees_dir, branch_prefix=branch_prefix,
                            primary_root=primary_root, run=run, fs=fs, settle=settle,
                            pointer_ops=pointer_ops, verbose=verbose,
                            caller_session=caller_session, session_state=session_state_fn,
                            # the detached post-integrate job settles + drains ONCE
                            settle_and_drain=post_integrate_fn is None,
                            allow_stale_toolkit=True))
                    ac = result["auto_cleanup"]
                    result["message"] += (
                        f" Auto-cleanup: {ac['status']}"
                        + (" - worktree removed; your cwd no longer exists, cd to the "
                           "primary checkout." if ac.get("cwd_removed") else
                           f" ({ac.get('reason', '')})."))
                    if ac.get("cwd_removed") and ac.get("pointer_closed") is False:
                        result["message"] += f" WARNING: {ac['reason']}"
                else:
                    result["message"] += " Worktree kept (keep_worktree)."
                # LAST: the slow best-effort tail, detached (settle → drain, in
                # that order, after primary_ff so they never race in the primary).
                if post_integrate_fn is not None:
                    try:
                        result["post_integrate"] = post_integrate_fn(
                            _resolve_primary_root(primary_root), dev_branch, remote)
                    except Exception as e:  # never fail a landed integrate
                        result["post_integrate"] = {"status": "error",
                                                    "error": f"{type(e).__name__}: {e}"}
                    pi = result["post_integrate"]
                    result["message"] += (
                        f" Cache settle + ledger drain {pi.get('status')}"
                        + (f" (log: {pi['log']})." if pi.get("log") else ".")
                        + ("" if pi.get("status") == "scheduled" else f" {pi.get('error', '')}"))
                return result
            # non-FF: a peer pushed between rebase and push → loop, re-fetch+rebase
            if verbose:
                logger.debug("task_branch.integrate: push rejected (concurrent peer push) "
                             "on attempt %d — re-fetching + rebasing", attempt)
        # All attempts exhausted — restore stash so we don't leave the worktree stashed.
        if benign_stashed:
            _pop_stash(runner, wt_path, benign_stashed, verbose)
        advanced = any(f.get("remote_advanced") for f in push_failures)
        return {**plan, "status": "error", "exit_code": 1,
                "error": (f"could not FF-push to {dev_branch} after {max_retries} attempts "
                          + ("(persistent concurrent pushes: the remote ref advanced). Retry integrate."
                             if advanced else
                             "(rejected as non-fast-forward but the remote ref never moved; "
                             "not a concurrent-push race). Last output: "
                             + (push_failures[-1]["tail"] if push_failures else "")))}

    # ── CLEANUP ── SALVAGE-before-delete → remove worktree (refuse-if-dirty) →
    #               prune → delete merged branch.
    # A worktree delete is the worktree analogue of archiving a project (KB §
    # PATTERNS/storage-hygiene.md § 2.3) ⇒ it mirrors archive's learn-before-
    # archive. THREE legs at this sanctioned single-worktree teardown — the bulk
    # sweeps (mole / cleanup_stale_worktrees) already carry leg 2; this path was
    # the gap (a precise teardown could silently skip salvage; a manual `git
    # worktree remove` skips all three — that's the 2026-05-25 drift):
    #   1 LEARNINGS  (discipline, surfaced as a checkpoint): extract durable
    #     knowledge → KB/memory before the lossy delete.
    #   2 RECOVERY POINTER (MECHANICAL, below): branch+SHA → the tracked ledger.
    #   3 STORAGE HYGIENE (sequenced): a mole worktree-sweep before the delete.
    if verbose:
        logger.debug("task_branch.cleanup: starting for slug=%s wt_path=%s", slug, wt_path)
    git("fetch", remote, "--quiet")
    # Resolve the worktree's ACTUAL branch from the worktree list (the dir is the
    # stable key) — robust to a reused/renamed worktree whose branch ≠ feat/<slug>.
    # Without this the slug→branch assumption resolves a nonexistent branch, so the
    # recovery-pointer leg silently no-ops + branch -d fails (2026-05-25 dogfood
    # gap, fixed on contact).
    rc_wl, wl_out, _wl = git("worktree", "list", "--porcelain")
    actual = _branch_for_path(wl_out if rc_wl == 0 else "", wt_path)
    if actual and actual != branch:
        if explicit_branch or checked_worktree:
            # the caller NAMED a branch (or the auto path already checked one): never adopt a different one
            return {**base, "status": "refused_branch_mismatch", "exit_code": 1,
                    "reason": (f"the worktree for slug {slug!r} ({wt_path}) holds {actual}, not the named {branch}: refusing to "
                               "clean a branch nobody asked for (slug collision) - name the right slug/branch")}
        branch = actual
        base["branch"] = branch
    if checked_worktree and os.path.realpath(_absolute_wt_path(wt_path, _resolve_primary_root(primary_root))) != os.path.realpath(checked_worktree):
        return {**base, "status": "refused_branch_mismatch", "exit_code": 1,
                "reason": f"cleanup resolved worktree {wt_path}, not the checked {checked_worktree}: refusing"}
    # Never tear down a worktree/branch that is not the caller's (a live foreign claim, a steward
    # branch): reported, not failed. The auto-cleanup after landed/integrate checks the same thing.
    _owned = _ownership_skip(
        abs_wt=_absolute_wt_path(wt_path, _resolve_primary_root(primary_root)), branch=branch,
        primary_root=_resolve_primary_root(primary_root), pointer_fn=pointer_fn,
        caller=caller_session or os.environ.get(_steward.SESSION_ENV), auto=False, session_state=session_state_fn)
    if _owned:
        return {**base, **_owned, "exit_code": 0}
    if _spec_trace.is_spike(branch):
        return _discard_spike(git, runner, base=base, branch=branch, wt_path=wt_path, remote=remote, confirm=confirm,
                              spike_exit=spike_exit, pointer_fn=pointer_fn, primary_root=primary_root,
                              record=spike_record, ledger=spike_ledger, dev=_dev_ref(remote, dev_branch),
                              real=run is None)
    dev = _resolve(git, _dev_ref(remote, dev_branch))
    head = _resolve(git, _head_ref(branch))
    merged = bool(dev and head and _is_ancestor(git, head, dev))
    content_merged = False
    if dev and head and not merged:
        content_merged, _missing = _content_on_dev(git, _head_ref(branch), _dev_ref(remote, dev_branch))
        merged = content_merged
    if head and not merged:
        return {**base, "status": "blocked", "exit_code": 1, "dev_sha": dev, "branch_sha": head,
                "reason": f"{branch} has commit(s) not on {remote}/{dev_branch} — integrate first "
                          "(refusing to delete unintegrated work)."}
    ritual = {
        "1_extract_learnings": (
            "BEFORE deleting, extract durable knowledge from this worktree → "
            "KB/memory (findings.md, return-notes, bugs found, follow-ups). The "
            "delete is LOSSY for anything not on dev or already in KB/memory "
            "(learnings leg — discipline; mirrors archive's learn-before-archive)."),
        "2_record_recovery_pointer": (
            f"none — {branch} is merged into {remote}/{dev_branch}, which recovers it; "
            "a salvage row for a merged branch is pure noise (not written since 2026-09-24)."),
        "3_mole_sweep_before_delete": (
            "Run noctus.dev.mole(mode='sweep', scope='worktrees') for storage "
            "hygiene BEFORE confirming the delete."),
        "4_remove": "git worktree remove (refuse-if-dirty) + branch -d (merged-only).",
    }
    plan = {**base, "branch_merged": merged, "cleanup_ritual": ritual,
            "learnings_checkpoint": ritual["1_extract_learnings"]}
    if not confirm:
        return {**plan, "status": "planned", "exit_code": 0,
                "message": (f"will remove worktree {wt_path} (refuses if dirty) + delete merged "
                            f"branch {branch} — {remote}/{dev_branch} already recovers it, so no "
                            "salvage row is written. Extract learnings + run a mole worktree-sweep "
                            "first. Pass confirm=True.")}
    # Leg 2 — recovery pointer: NOT written. Cleanup refused above unless the
    # branch is merged into origin/<dev>, so origin/<dev> itself recovers it; a
    # salvage row for it is pure noise (owner decision 2026-09-24 — these rows
    # were 373 `chore(salvage)` dev commits). The old Leg 2b that committed +
    # FF-pushed that row from the primary checkout is gone with it. A pointer
    # that recovers something dev does NOT have is still recorded by the bulk
    # sweeps / `salvage_before_delete`, on origin/ledgers (KB §
    # PATTERNS/common/ledger-store.md).
    salvage_ledger = None
    salvage_skipped = (f"{branch} is merged into {remote}/{dev_branch} — nothing to recover"
                       if head else "no branch resolved — nothing to recover")
    # Attempt the remove. If it fails, check whether the only "dirty" files
    # are gitignored (e.g. `.claude/cache/*.sqlite`). If so, the refusal is
    # spurious — git considers those files non-blocking. We force-remove via
    # a direct subprocess call (intentionally bypassing _git() whose banned-
    # token list guards history-rewriting ops, not clean-worktree teardown).
    abs_wt_now = _absolute_wt_path(wt_path, _resolve_primary_root(primary_root))
    rc, out, err = git("worktree", "remove", wt_path)
    if rc != 0 and not os.path.isdir(abs_wt_now) and re.search(
            r"not a working tree|does not exist|No such file", err + out):
        # folder already gone (removed by its steward / the harness): nothing to remove; go on to prune,
        # branch delete and pointer close
        rc = 0
        plan["worktree_already_gone"] = True
    if rc != 0:
        if _is_dirty_excluding_gitignored(runner, abs_wt_now):
            return {**plan, "status": "error", "exit_code": 1, "salvage_ledger": salvage_ledger,
                    "error": f"worktree remove refused (has real uncommitted changes — "
                             f"integrate or discard first): {err.strip() or out.strip()}"}
        # Only gitignored files present (or a lock) — safe to force-remove (verified clean).
        abs_wt = abs_wt_now
        # A git lock: only Claude Code's own agent lock is lifted (clean + merged are proven above).
        rc_wl2, wl2, _wl2e = git("worktree", "list", "--porcelain")
        lock = _lock_reason_for_path(wl2 if rc_wl2 == 0 else "", abs_wt)
        if lock is not None:
            if not _CLAUDE_AGENT_LOCK.match(lock):
                return {**plan, "status": "error", "exit_code": 1, "salvage_ledger": salvage_ledger,
                        "error": f"worktree is locked by someone else (lock reason: {lock!r}); not unlocking it. "
                                 "Ask the lock owner, or unlock it yourself."}
            rcu, ou, eu = runner(["git", "worktree", "unlock", abs_wt])
            if rcu != 0:
                return {**plan, "status": "error", "exit_code": 1, "salvage_ledger": salvage_ledger,
                        "error": f"could not unlock the claude agent worktree lock ({lock!r}): "
                                 f"{eu.strip() or ou.strip()}"}
            plan["unlocked_claude_agent_lock"] = lock
        rc2, _o2, err2 = runner(["git", "worktree", "remove", "--force", abs_wt])
        if rc2 != 0:
            return {**plan, "status": "error", "exit_code": 1, "salvage_ledger": salvage_ledger,
                    "error": f"worktree force-remove failed (gitignored-only path): "
                             f"{err2.strip() or _o2.strip()}"}
    git("worktree", "prune")
    # Content-merged (rebased by the queue): -d refuses on ancestry; the content
    # is proven on dev, so the force-delete is safe.
    if content_merged:
        # fixed argv, outside `_git` (which bans -D): reached ONLY after
        # `_content_on_dev` proved every change is on origin/<dev>.
        rc, out, err = runner(["git", "branch", "-D", branch])
    else:
        rc, out, err = git("branch", "-d", branch)
    if rc != 0:
        return {**plan, "status": "partial", "exit_code": 1, "worktree_removed": True,
                "salvage_ledger": salvage_ledger,
                "error": f"worktree removed but branch -d refused (unmerged?): "
                         f"{err.strip() or out.strip()}"}
    result = {**plan, "status": "cleaned", "exit_code": 0, "worktree_removed": True,
              "branch_deleted": True, "salvage_ledger": salvage_ledger,
              "salvage_skipped": salvage_skipped,
              "message": f"removed {wt_path} + deleted {branch} (merged — {remote}/"
                         f"{dev_branch} is the recovery pointer). Back on {dev_branch} baseline."}
    # A session that claimed this worktree for the primary-write REDIRECT loses
    # the claim with the worktree (a stale claim would never redirect anyway —
    # `claim_problem` rejects it — but it must not outlive what it names).
    try:
        from tools.noctus.dev.primary_write_guard import release_claims_for
        primary = _resolve_primary_root(primary_root)
        result["released_claims"] = release_claims_for(str(primary), _absolute_wt_path(wt_path, primary))
    except Exception as e:  # best-effort — never fail a completed teardown, but say so
        result["released_claims_error"] = f"{type(e).__name__}: {e}"
    # Merged (checked above) + worktree removed ⇒ the lifecycle is over.
    # The process cwd may be the worktree just removed (integrate runs from
    # inside it): every git call the pointer write makes would then fail with
    # "No such file or directory" and the terminal row would never land.
    _cwd_to_primary_if_gone(primary_root)
    result["pointer"] = _pointer_transition(
        pointer_fn, branch=branch, status="shipped", publish=True,
        notes=f"task_branch cleanup: merged into {dev_branch}, worktree removed")
    if not settle_and_drain:
        # Called from integrate's auto-cleanup: its detached post-integrate job
        # settles + drains once for both (never twice per integrate).
        result["cache_settle"] = {"status": "deferred_to_post_integrate"}
        result["ledger_drain"] = {"status": "deferred_to_post_integrate"}
        return result
    if post_integrate_fn is not None:
        # Standalone cleanup on the real runner: the same detached, coalesced
        # tail as integrate — a teardown never blocks on a noc-graph rebuild.
        try:
            result["post_integrate"] = post_integrate_fn(
                _resolve_primary_root(primary_root), dev_branch, remote)
        except Exception as e:  # never fail a completed teardown
            result["post_integrate"] = {"status": "error", "error": f"{type(e).__name__}: {e}"}
        return result
    if settle_fn is not None:
        try:
            result["cache_settle"] = settle_fn()
        except Exception as e:  # best-effort — never fail a completed teardown
            result["cache_settle"] = {"ok": False, "error": str(e)}
    # 🔴 AFTER the settle, deliberately — see `_drain_ledgers_from_primary`.
    # Ships any dev-copy ledger row a stale-code writer left dirty (until S4 of
    # the ledgers-off-dev roadmap) and publishes this clone's spooled
    # origin/ledgers rows.
    try:
        result["ledger_drain"] = _drain_ledgers_from_primary(
            runner, root=_resolve_primary_root(primary_root),
            dev_branch=dev_branch, remote=remote, verbose=verbose)
    except Exception as e:  # best-effort — never fail a completed teardown
        result["ledger_drain"] = {"ok": False, "error": str(e)}
    return result


def register(server) -> None:
    @server.tool(
        name="noctus.dev.task_branch",
        description=(
            "Run the self-branching-mode per-task git lifecycle (KB § PATTERNS/"
            "self-branching-mode.md): a peer terminal-agent self-isolates any "
            "WRITING task in a per-task worktree off origin/dev, then integrates "
            "straight to origin/dev — never switching the shared checkout under a "
            "sibling (§9a). action='status' (default) lists active self-branch "
            "worktrees + ahead/behind vs origin/dev (read-only); action='start' "
            "slug= forks a worktree on feat/<slug> off origin/dev (branch='spike/<slug>' "
            "starts a SPIKE instead: a throwaway exploration that enqueue/integrate/train "
            "always refuse; refused while another spike is >2 days old; cleanup with "
            "spike_exit='learning|spec|dropped: <note>' and spike_record={question, hypothesis, "
            "setup, steps[], result, conclusion, code?, replicates?} saves the repeatable "
            "experiment (ledger_store spike-experiments.ndjson), then "
            "DISCARDS the spike's worktree, local and remote branch); every enqueue plan also carries ac_test_trace (warn, refuses from 2026-12-11: each "
            "acceptance criterion of the `Spec:` spec named by a changed test); action="
            "'enqueue' slug= [branch=] [verdict_ref=] (THE DEFAULT LANDING PATH, "
            "2026-11-05; a PURE PUSH since 2026-11-10) verifies the delivery "
            "contract READ-ONLY (release_steward deliverable: head pushed + tree "
            "clean, merge-buildable, migration numbers free, derived files "
            "current, scoped green or verdict_ref) and pushes the exact sha to "
            "the CI merge queue ref mq/<slug>--<sha7> - NO checkout, merge, "
            "rebase, commit or file write in any worktree; a branch that fails "
            "comes back status 'needs_resync' naming the items for its branch "
            "steward to fix; GitHub runners test it composed on dev and land it (KB § PATTERNS/devops/"
            "merge-queue.md). action='landed' slug= reads the queue verdict "
            "(queued/pending/ejected/landed) and, once landed with confirm=True, "
            "runs the post-landing tail (pointer, primary FF, cleanup). action="
            "'integrate' slug= (legacy / queue-down fallback: runs the merged-tip "
            "gates on THIS machine) rebases onto origin/dev then FF-pushes to dev "
            "(retry on the concurrent-push race; a rebase conflict is aborted + "
            "surfaced, never auto-resolved; a migration file this branch "
            "introduces is re-checked for a number collision AFTER the rebase "
            "and BLOCKS the push if found); action='train' slugs=[...] (slug= "
            "names the train) merges every ready feat/<slug> --no-ff into ONE "
            "train-<name> branch (order='given'|'auto' least-overlap-first; dirty "
            "riders refused; a conflict is left in progress, never auto-resolved) "
            "and returns overlap_files + suggested_tests - then ONE integrate of "
            "the train lands all and cleans each rider (no slugs => dry-run "
            "candidates); action='cleanup' slug= (learn-"
            "before-delete, KB § storage-hygiene § 2.3) surfaces the learnings-"
            "extraction checkpoint + sequences a mole worktree-sweep, THEN "
            "removes the worktree (refuses if dirty) + deletes the MERGED branch "
            "(refuses unmerged; no salvage row — origin/dev already recovers a "
            "merged branch, 2026-09-24). Writes are "
            "DRY-RUN by default — pass confirm=True. Pushes ONLY to dev (main/"
            "prod move via noctus.dev.release); FF/rebase-only, never force/reset/"
            "switch. action='start' wire_env DEFAULTS TO TRUE — every fresh "
            "worktree auto-wires the §5a verification env by construction "
            "(symlink the PRIMARY tree's per-package node_modules in + re-point "
            "each product frontend's @noctusai/* deps, DERIVED from that "
            "product's own package.json, at the worktree's seed copies) so a "
            "vite build / vitest / noctus.dev.predeploy_check can run THERE "
            "without false-redding on a missing local install (pass "
            "wire_env=False to skip for a doc-only slice). The per-product "
            "node_modules overlay is SCOPED (2026-10-09): only products named "
            "by a `paths` entry under products/<slug>/ are overlaid (~200-490 "
            "links each, vs ~5,865 for the whole fleet); no product paths ⇒ "
            "none (.env/toolkit/seed still wired); wire_products=[slugs] "
            "overrides, ['*'] = every product; each left-out product is "
            "reported in skipped with the opt-in; all gitignored ⇒ "
            "never staged; best-effort (missing/real-dir paths reported in "
            "skipped — a missing PRIMARY node_modules names the exact `npm "
            "install` to run — never clobbered) and dry-run-honored (reports "
            "would_wire without confirm). wire_env's would_wire/wired/skipped "
            "default to a COMPACT {count, sample} shape + a full_report path (a "
            "real repo enumerates ~18,840 symlink entries there, which "
            "overflows the tool-result budget) — pass verbose=True for the "
            "full inline lists instead. TOOLKIT-STALENESS GUARD (2026-09-18, "
            "the incident this tool caused; R4 fresh-subprocess fallback "
            "2026-09-24): a confirm=True call on a MUTATING action (start/"
            "integrate/cleanup) on a STALE MCP server re-runs itself as a "
            "brand-new `python mcp/noctusai/cli.py --task-branch ...` "
            "subprocess against the current on-disk code (status carries "
            "executed_via='fresh_subprocess') instead of refusing outright "
            "— a stale task_branch once silently stopped provisioning "
            "worktrees while still reporting status='started', exit 0; the "
            "fix for that is fresh code, not a manual reconnect. It only "
            "REFUSES (status='refused_stale_toolkit', exit_code=1) when that "
            "fallback itself is impossible. action='status' and any "
            "confirm=False plan call are only warned (toolkit_stale + a "
            "warnings entry), never subprocessed. allow_stale_toolkit=True "
            "is the escape hatch (almost always wrong) that stays fully "
            "in-process. See noctus.dev.toolkit_freshness. "
            "BRANCH-TREE POINTER LIFECYCLE (2026-09-23, owned here so nobody closes pointers "
            "by hand): start claims an on_going pointer (project/brief/paths/agent/role/parent "
            "fill it; project omitted => inherited from parent's pointer), integrate records "
            "the POST-REBASE commit as integrated-worktree-live, cleanup closes it shipped; the "
            "outcome rides on result['pointer'] and never blocks the git lifecycle. "
            "AUTO-CLEANUP (2026-10-09): a successful integrate also tears down "
            "its worktree + merged branch (result['auto_cleanup']; skipped if "
            "dirty) - the caller's cwd is gone afterwards; keep_worktree=True "
            "opts out. MERGED-TIP GATES (2026-10-19): each gate has its own "
            "declared budget (gate_budget.py: SW 1100s, seed/lib 700s, mcp full "
            "900s; env-tunable, one retry of a TIMED-OUT gate at x1.5, "
            "result['merged_tip_check']['gate_attempts']), run in parallel; an IN-SCOPE gate that times out BLOCKS "
            "(status 'gate_timeout') unless accept_unmeasured=[gate...] plus "
            "accept_unmeasured_reason (>=10 chars) is passed - recorded in "
            "result['merged_tip_accepted_unmeasured'] and the branch pointer. "
            "HARDWARE ADMISSION (2026-11-04): every real merged-tip gate runs through the "
            "machine-wide heavy slot (noctus.dev.hw_admission); a gate not admitted is NOT run "
            "and the integrate returns status 'waiting_for_slot' (not pushed, no accept-anyway). "
            "status: status|planned|started|queued|needs_resync|integrated|conflict|up_to_date|"
            "cleaned|partial|blocked|gate_timeout|waiting_for_slot|refused_stale_toolkit|error. SLICE-SCORE GATE: integrate (and each train rider) of an engineer slice with no slice-scores.ndjson row is refused (blocked, refused='slice_unscored', with the exact log_completion call); accept_unscored='<reason>' (>=10 chars) overrides, recorded as accepted_unscored. score={model, q:{Q1..Q7}, duration_minutes?, agent?, engineer_return?, ...} (the dispatch_log_completion score payload) on integrate/enqueue confirm=True WRITES the slice-scores row itself instead of refusing (plan mode reports would_score). enqueue (the steward's) also reads gate_alignment.refusal_recurrence: a refusal class recurring >=3x/14d with no open fix WARNS (recurrence_andon) until 2026-11-21, then refuses (refused='refusal_recurrence'); one findings_ledger update or a NOC-REMEDIATE marker clears it; an owner branch idle >72h lapses; requesters are never blocked."
        ),
    )
    def _task_branch(
        action: str = "status",
        slug: str | None = None,
        confirm: bool = False,
        wire_env: bool = True,
        verbose: bool = False,
        allow_stale_toolkit: bool = False,
        keep_worktree: bool = False,
        project: str | None = None,
        brief: str | None = None,
        paths: list[str] | None = None,
        agent: str | None = None,
        role: str | None = None,
        parent: str | None = None,
        wire_products: list[str] | None = None,
        accept_unmeasured: list[str] | None = None,
        accept_unmeasured_reason: str | None = None,
        accept_unscored: str | None = None,
        score: dict | None = None,
        slugs: list[str] | None = None,
        order: str = "given",
        branch: str | None = None,
        verdict_ref: str | None = None,
        spike_exit: str | None = None,
        spike_record: dict | None = None,
    ) -> dict:
        refused = _steward.tool_refusal("noctus.dev.task_branch", {"action": action, "slug": slug, "confirm": confirm})
        if refused is not None:
            return refused
        return task_branch(accept_unmeasured=accept_unmeasured, slugs=slugs, order=order,
                           accept_unmeasured_reason=accept_unmeasured_reason, accept_unscored=accept_unscored, score=score, action=action, slug=slug, confirm=confirm,
                           keep_worktree=keep_worktree,
                           wire_env=wire_env, verbose=verbose,
                           wire_products=wire_products,
                           allow_stale_toolkit=allow_stale_toolkit,
                           project=project, brief=brief, paths=paths,
                           agent=agent, role=role, parent=parent, branch=branch, verdict_ref=verdict_ref,
                           spike_exit=spike_exit, spike_record=spike_record)


__all__ = ["task_branch", "_ALLOWED_GIT", "_BANNED_TOKENS", "_BENIGN_REFRESH_PATTERNS",
           "_assert_push_targets_dev", "_parse_worktrees", "_branch_for_path",
           "_is_dirty_excluding_gitignored", "_classify_dirty_files",
           "_rebase_in_progress", "_stash_benign_artifacts", "_pop_stash",
           "_commit_ledger_rows_in_worktree",
           "_plan_env_wiring", "_apply_env_wiring",
           "_compact_wire_list", "_write_wire_env_report",
           "FsOps", "register"]
