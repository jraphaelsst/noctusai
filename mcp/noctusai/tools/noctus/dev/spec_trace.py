"""Spec traceability gates on the merge path (Sandeco agentic-coding review, proposals 2, 3 and 5).

1. AC <-> test trace (SHADOW). A branch whose commits carry ``Spec: <path>`` gets the spec's acceptance-criterion ids
   parsed by ``decision_log.spec_criteria`` (the parser ``decision_log action=audit`` uses; no second parser). Every id
   must appear in a test file the branch changes, matched by ``ac_test_pattern`` (the regex of the KB grep in
   ``KB § PATTERNS/architect/fe-be-contract-first-dispatch.md`` § AC <-> test <-> commit). Scope = the branch's changed
   test files, not the whole tree: an old test that happens to say ``ac1`` proves nothing about this slice's AC 1.
   Legs: construction = the test naming convention + ``decision_log action=ac_trace`` (the agent asks before pushing);
   backstop = ``task_branch enqueue`` reports it in the plan + keeper ``--check-ac-test-trace`` (pre-push, WARN);
   telemetry = one gate event per measured run (``keeper:check-ac-test-trace``). ``AC_TEST_MODE`` is 'warn' since
   ``SHADOW_SINCE``; it hardens to 'block' at enqueue only after >= 7 days of shadow with the false-alarm classes
   (split-spec deliveries, criteria met by configuration alone) researched and given a sanctioned exit.

2. Spike track (HARD). A ``spike/<slug>`` branch is a sanctioned throwaway exploration: ``task_branch`` refuses to
   enqueue, integrate or train it and ``release_steward request`` refuses to file it. Exits: a learning note, a spec
   draft carried by a normal branch, or "dropped because". Methodology: KNOWLEDGE-BASE/CONTEXT/PATTERNS/common/
   spike-track.md (written in branch feat/metodologia-sandeco). Construction: ``task_branch action=start slug=<x>
   branch=spike/<x>``. Telemetry: a ``deny`` gate event (``merge-path:spike-track``), an intended refusal class.
"""
from __future__ import annotations

import fnmatch
import re
import subprocess
from pathlib import Path
from typing import Any, Callable

from .decision_log import SPEC_TRAILER_RE, spec_criteria

GitFn = Callable[..., tuple[int, str, str]]

GATE_AC = "keeper:check-ac-test-trace"
GATE_SPIKE = "merge-path:spike-track"
SHADOW_SINCE = "2026-12-04"
AC_TEST_MODE = "warn"  # 'warn' = reported, never refused. Hardening criterion: module docstring.
TEST_PATHSPECS = ("*test*", "*spec.ts")  # the KB grep's pathspecs, matched case-sensitively on the full path
MAX_TEST_FILES = 400
SPIKE_PREFIX = "spike/"


def ac_test_pattern(ac_id: str) -> str:
    """The KB grep's regex for one criterion id (matched case-insensitively): ``ac[-_ ]?0*<id>([^0-9]|$)``."""
    return rf"ac[-_ ]?0*{re.escape(ac_id)}([^0-9]|$)"


def subprocess_git(root: Path | str) -> GitFn:
    """A read-only git runner rooted at ``root`` (argv list, never a shell)."""
    def git(*args: str) -> tuple[int, str, str]:
        p = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=False)
        return p.returncode, p.stdout, p.stderr
    return git


def _is_test_path(rel: str) -> bool:
    return any(fnmatch.fnmatchcase(rel, pat) for pat in TEST_PATHSPECS)


def trace(git: GitFn, *, base: str, head: str = "HEAD", spec: str | None = None) -> dict[str, Any]:
    """The AC <-> test trace of ``base..head``. Enumerated ``status``: clear | missing | inconclusive | n/a.
    Pure read; never raises (an unmeasurable trace is ``inconclusive``, never clear)."""
    out: dict[str, Any] = {"mode": AC_TEST_MODE, "blocking": False, "base": base, "head": head,
                           "scope": "test files the branch changes (" + " ".join(TEST_PATHSPECS) + ")"}
    rc, log, err = git("log", "--format=%x1e%B", f"{base}..{head}")
    if rc != 0:
        return {**out, "status": "inconclusive", "error": f"git log {base}..{head} failed: {(err or '').strip()[:160]}"}
    specs = [spec] if spec else list(dict.fromkeys(m.group(1) for m in SPEC_TRAILER_RE.finditer(log)))
    if not specs:
        return {**out, "status": "n/a", "message": "no `Spec: <path>` trailer on the branch: nothing to trace."}
    rc, names, err = git("diff", "--name-only", "--diff-filter=AMR", f"{base}...{head}")
    if rc != 0:
        return {**out, "status": "inconclusive", "error": f"git diff {base}...{head} failed: {(err or '').strip()[:160]}"}
    tests = [n for n in names.splitlines() if n.strip() and _is_test_path(n.strip())][:MAX_TEST_FILES]
    texts: dict[str, str] = {}
    for rel in tests:
        rc_t, txt, _e = git("show", f"{head}:{rel}")
        if rc_t == 0:
            texts[rel] = txt
    per: list[dict[str, Any]] = []
    for sp in specs:
        rc_s, text, _e = git("show", f"{head}:{sp}")
        crits = spec_criteria(text) if rc_s == 0 else {}
        if not crits:
            per.append({"spec": sp, "status": "inconclusive",
                        "error": f"spec {sp!r} is missing at {head} or has no numbered acceptance criteria"})
            continue
        traced = {cid: sorted(f for f, t in texts.items() if re.search(ac_test_pattern(cid), t, re.IGNORECASE))
                  for cid in crits}
        missing = [cid for cid, files in traced.items() if not files]
        per.append({"spec": sp, "status": "missing" if missing else "clear", "criteria": len(crits),
                    "missing": missing, "traced": {k: v[:3] for k, v in traced.items() if v}})
    st = {p["status"] for p in per}
    status = "missing" if "missing" in st else ("inconclusive" if "inconclusive" in st else "clear")
    res = {**out, "status": status, "specs": per, "test_files_scanned": len(texts)}
    if status == "missing":
        ids = [f"{p['spec']}: AC {', '.join(p['missing'])}" for p in per if p.get("missing")]
        first = next(p["missing"][0] for p in per if p.get("missing"))
        res["fix"] = (f"no changed test names {'; '.join(ids)}. Write the test for each (its id in the name or a comment "
                      f"on it, e.g. `def test_ac{first}_<behaviour>` / `# AC-{first}`), see it red, then implement. "
                      f"Shadow since {SHADOW_SINCE}: reported, not refused.")
    return res


def record(result: dict[str, Any], *, source: str) -> None:
    """Telemetry leg: one gate event per MEASURED trace (n/a writes nothing). Never raises."""
    status = result.get("status")
    if status not in ("clear", "missing", "inconclusive"):
        return
    try:
        from tools.noctus.dev.gate_alignment import record_event
        miss = ";".join(f"{p['spec']}:{','.join(p['missing'])}" for p in result.get("specs", []) if p.get("missing"))
        record_event(GATE_AC, "pass" if status == "clear" else "warn", kind=source, source=source,
                     target=str(result.get("head", ""))[:200], reason=f"status={status} {miss}"[:300])
    except Exception:  # noqa: BLE001 - telemetry never changes a verdict
        pass


# ── spike track ──────────────────────────────────────────────────────────────

def is_spike(branch: str | None) -> bool:
    b = (branch or "").removeprefix("refs/heads/").removeprefix("refs/remotes/").removeprefix("origin/")
    return b.startswith(SPIKE_PREFIX)


def spike_message(branch: str, action: str) -> str:
    return (f"{branch} is a spike (a sanctioned throwaway exploration): it is never enqueued, integrated or trained, "
            f"so `{action}` is refused. Its exits: (1) a learning note (learning ledger / findings row), (2) a spec "
            "draft carried by a normal branch (task_branch action=start slug=<slug> -> feat/<slug>; spike code is "
            "rewritten there test-first, never cherry-picked), or (3) dropped, with one line saying why. Record the "
            "exit and discard it in one call: task_branch action=cleanup spike_exit='learning|spec|dropped: ...'.")


def spike_refusal(branch: str | None, action: str) -> dict[str, Any] | None:
    """``None`` for a normal branch; for ``spike/*`` the refusal (and a ``deny`` gate event)."""
    if not is_spike(branch):
        return None
    msg = spike_message(str(branch), action)
    try:
        from tools.noctus.dev.gate_alignment import record_event
        record_event(GATE_SPIKE, "deny", kind=f"task_branch:{action}", source="spike_track", target=str(branch)[:200],
                     reason=f"action={action}", class_key=f"{GATE_SPIKE}:refused")
    except Exception:  # noqa: BLE001 - telemetry never changes a verdict
        pass
    return {"status": "refused", "exit_code": 1, "refused": "spike_track", "error": msg}


SPIKE_TIMEBOX_DAYS = 2
_SPIKE_EXIT_RE = re.compile(r"^(learning|spec|dropped):\s*(\S.{9,})$", re.IGNORECASE | re.DOTALL)


def spike_exit_problem(exit_note: str | None) -> str | None:
    """``None`` when the note is a usable exit; else what to pass. The note is all that survives a spike."""
    if exit_note and _SPIKE_EXIT_RE.match(exit_note.strip()):
        return None
    return ("a spike is discarded only after its exit is recorded (the learning is all that is kept): pass spike_exit="
            "'learning: <what we learned + where it is written>' | 'spec: <path + why>' | 'dropped: <why>' "
            "(10+ characters after the colon).")


def expired_spikes(git: GitFn, *, dev: str, remote: str = "origin", now: float) -> list[dict[str, Any]]:
    """Local and remote spikes older than the timebox, oldest first. Age = the first commit that is not on ``dev``
    (a spike with no commit yet is dated by the dev commit it sits on). Raises ValueError when unmeasurable."""
    rc, out, err = git("for-each-ref", "--format=%(refname)", f"refs/heads/{SPIKE_PREFIX}",
                       f"refs/remotes/{remote}/{SPIKE_PREFIX}")
    if rc != 0:
        raise ValueError(f"git for-each-ref failed: {(err or '').strip()[:160]}")
    found: dict[str, dict[str, Any]] = {}
    for ref in out.split():
        name = ref.removeprefix("refs/heads/").removeprefix(f"refs/remotes/{remote}/")
        rc, times, _e = git("log", "--format=%ct", f"{dev}..{ref}")
        if rc == 0 and not times.strip():
            rc, times, _e = git("log", "-1", "--format=%ct", ref)
        if rc != 0 or not times.split():
            raise ValueError(f"cannot date {name}")
        age = (now - int(times.split()[-1])) / 86400
        if age > SPIKE_TIMEBOX_DAYS:
            found[name] = {"branch": name, "age_days": max(round(age, 1), found.get(name, {}).get("age_days", 0))}
    return sorted(found.values(), key=lambda r: -r["age_days"])


__all__ = ["SPIKE_TIMEBOX_DAYS", "spike_exit_problem", "expired_spikes", "trace", "record", "ac_test_pattern", "subprocess_git", "is_spike", "spike_refusal", "spike_message",
           "GATE_AC", "GATE_SPIKE", "AC_TEST_MODE", "SHADOW_SINCE", "SPIKE_PREFIX"]
