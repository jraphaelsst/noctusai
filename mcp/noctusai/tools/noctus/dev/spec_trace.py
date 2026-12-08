"""Spec traceability gates on the merge path (Sandeco agentic-coding review, proposals 2, 3 and 5).

1. AC <-> test trace (shadow 2026-12-04, BLOCKS at enqueue from 2026-12-11). A branch whose commits carry ``Spec: <path>`` gets the spec's acceptance-criterion ids
   parsed by ``decision_log.spec_criteria`` (the parser ``decision_log action=audit`` uses; no second parser). Every id
   must appear in a test file the branch changes, matched by ``ac_test_pattern`` (the regex of the KB grep in
   ``KB § PATTERNS/architect/fe-be-contract-first-dispatch.md`` § AC <-> test <-> commit). Scope = the branch's changed
   test files, not the whole tree: an old test that happens to say ``ac1`` proves nothing about this slice's AC 1.
   Legs: construction = the test naming convention + ``decision_log action=ac_trace`` (the agent asks before pushing);
   backstop = ``task_branch enqueue`` reports it in the plan + keeper ``--check-ac-test-trace`` (pre-push, WARN);
   telemetry = one gate event per measured run (``keeper:check-ac-test-trace``). ``ac_test_mode`` is 'warn'
   from ``SHADOW_SINCE`` and 'block' from ``AC_ENFORCE_FROM`` (>= 7 shadow days). Only ``missing`` blocks; an unmeasurable
   trace is reported. The two known false alarms have a declared exit, a commit trailer that is CHECKED:
   ``AC-Elsewhere: <ids> <branch|sha>`` (a spec split across branches: the other branch must exist) and
   ``AC-Config: <ids> <path>`` (met by configuration alone: the branch must change that configuration file).

2. Spike track (HARD). A ``spike/<slug>`` branch is a sanctioned throwaway exploration: ``task_branch`` refuses to
   enqueue, integrate or train it and ``release_steward request`` refuses to file it. Exits: a learning note, a spec
   draft carried by a normal branch, or "dropped because". Methodology: KNOWLEDGE-BASE/CONTEXT/PATTERNS/common/
   spike-track.md (written in branch feat/metodologia-sandeco). Construction: ``task_branch action=start slug=<x>
   branch=spike/<x>``. Telemetry: a ``deny`` gate event (``merge-path:spike-track``), an intended refusal class.
"""
from __future__ import annotations

import datetime as _dt
import fnmatch
import json
import re
import subprocess
from pathlib import Path
from typing import Any, Callable

from .decision_log import SPEC_TRAILER_RE, _norm_token, spec_criteria

GitFn = Callable[..., tuple[int, str, str]]

GATE_AC = "keeper:check-ac-test-trace"
GATE_SPIKE = "merge-path:spike-track"
SHADOW_SINCE = "2026-12-04"
AC_ENFORCE_FROM = _dt.date(2026, 12, 11)  # 'warn' before, 'block' from this day on (module docstring)
EXIT_HELP = ("If a criterion is delivered by another branch, add the commit trailer `AC-Elsewhere: <ids> <branch>`; if "
             "configuration alone meets it, `AC-Config: <ids> <changed config file>` (an empty commit may carry it).")
CONFIG_SUFFIXES = frozenset({".yml", ".yaml", ".toml", ".json", ".ini", ".cfg", ".conf", ".env", ".example"})
_EXEMPT_RE = re.compile(r"^AC-(Elsewhere|Config):[ \t]*(.+?)[ \t]+(\S+)[ \t]*$", re.MULTILINE)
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


def ac_test_mode(today: _dt.date | None = None) -> str:
    return "block" if (today or _dt.date.today()) >= AC_ENFORCE_FROM else "warn"


def _exemptions(git: GitFn, log: str, *, head: str, specs: list[str],
                changed: list[str]) -> tuple[dict[tuple[str, str], str], list[str]]:
    """The valid ``AC-Elsewhere`` / ``AC-Config`` trailers as {(spec, id): why}, and why each other one is refused."""
    ok: dict[tuple[str, str], str] = {}
    bad: list[str] = []
    head_sha = git("rev-parse", "--verify", "--quiet", f"{head}^{{commit}}")[1].strip()
    for kind, raw_ids, target in _EXEMPT_RE.findall(log):
        if kind == "Elsewhere":
            shas = [o.strip() for rc, o, _e in (git("rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
                                                for ref in (f"origin/{target}", target)) if rc == 0]
            why = ("is not a branch or commit here" if not shas else
                   "is this branch itself" if head_sha in shas else "")
        else:
            why = ("is not changed by this branch" if target not in changed else
                   "is a test or not a configuration file"
                   if _is_test_path(target) or Path(target).suffix not in CONFIG_SUFFIXES else "")
        for token in (t for t in re.split(r"[,\s]+", raw_ids) if t):
            named, _, cid = token.rpartition("#")
            spec = named or (specs[0] if len(specs) == 1 else "")
            if why:
                bad.append(f"AC-{kind} {token}: {target} {why}")
            elif not spec:
                bad.append(f"AC-{kind} {token}: the branch cites {len(specs)} specs, name one: "
                           + " or ".join(f"{s}#{cid}" for s in specs))
            else:
                ok[(spec, _norm_token(cid))] = f"{kind.lower()}: {target}"
    return ok, bad


def _is_test_path(rel: str) -> bool:
    return any(fnmatch.fnmatchcase(rel, pat) for pat in TEST_PATHSPECS)


def trace(git: GitFn, *, base: str, head: str = "HEAD", spec: str | None = None,
          today: _dt.date | None = None) -> dict[str, Any]:
    """The AC <-> test trace of ``base..head``. Enumerated ``status``: clear | missing | inconclusive | n/a.
    Pure read; never raises (an unmeasurable trace is ``inconclusive``, never clear)."""
    mode = ac_test_mode(today)
    out: dict[str, Any] = {"mode": mode, "blocking": False, "base": base, "head": head,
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
    changed = [n.strip() for n in names.splitlines() if n.strip()]
    tests = [n for n in changed if _is_test_path(n)][:MAX_TEST_FILES]
    exempt, refused_exits = _exemptions(git, log, head=head, specs=specs, changed=changed)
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
        untested = [cid for cid, files in traced.items() if not files]
        exits = {cid: exempt[(sp, cid)] for cid in untested if (sp, cid) in exempt}
        if len(exits) == len(crits):  # nothing of this spec is delivered here: the `Spec:` trailer is the mistake
            refused_exits.append(f"{sp}: every criterion is exempted; this branch then delivers none of it, "
                                 "so it must not cite the spec")
            exits = {}
        missing = [cid for cid in untested if cid not in exits]
        per.append({"spec": sp, "status": "missing" if missing else "clear", "criteria": len(crits),
                    "missing": missing, "exempt": exits, "traced": {k: v[:3] for k, v in traced.items() if v}})
    st = {p["status"] for p in per}
    status = "missing" if "missing" in st else ("inconclusive" if "inconclusive" in st else "clear")
    res = {**out, "status": status, "specs": per, "test_files_scanned": len(texts),
           "blocking": status == "missing" and mode == "block"}
    if status == "missing":
        ids = [f"{p['spec']}: AC {', '.join(p['missing'])}" for p in per if p.get("missing")]
        first = next(p["missing"][0] for p in per if p.get("missing"))
        res["fix"] = (f"no changed test names {'; '.join(ids)}. Write the test for each (its id in the name or a comment "
                      f"on it, e.g. `def test_ac{first}_<behaviour>` / `# AC-{first}`), see it red, then implement. "
                      + EXIT_HELP
                      + (f" Refused exit(s): {'; '.join(refused_exits)}." if refused_exits else "")
                      + (f" Enqueue refuses until then (since {AC_ENFORCE_FROM})." if mode == "block"
                         else f" Warning only until {AC_ENFORCE_FROM}; from that day enqueue refuses."))
    return res


def record(result: dict[str, Any], *, source: str) -> None:
    """Telemetry leg: one gate event per MEASURED trace (n/a writes nothing). Never raises."""
    status = result.get("status")
    if status not in ("clear", "missing", "inconclusive"):
        return
    try:
        from tools.noctus.dev.gate_alignment import record_event
        miss = ";".join(f"{p['spec']}:{','.join(p['missing'])}" for p in result.get("specs", []) if p.get("missing"))
        blocked = bool(result.get("blocking"))
        record_event(GATE_AC, "pass" if status == "clear" else ("deny" if blocked else "warn"),
                     class_key=f"{GATE_AC}:missing" if blocked else "", kind=source, source=source,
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
            "exit and discard it in one call: task_branch action=cleanup spike_exit='learning|spec|dropped: ...' spike_record={...}.")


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


SPIKE_LEDGER = "spike-experiments.ndjson"
SPIKE_RECORD_FIELDS = ("question", "hypothesis", "setup", "result", "conclusion")
SPIKE_RECORD_MAX = 32_000
#: Credential shapes refused in a record: it is published on a public repository and never deleted.
_CREDENTIAL_RE = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY|\beyJ[\w-]{10,}\.[\w-]{10,}\.|\b(?:sk|pk|rk)[-_][\w-]{16,}|\bgh[pousr]_\w{20,}"
    r"|\bgithub_pat_\w{20,}|\bAKIA[0-9A-Z]{16}|\bAIza[\w-]{30,}|\bsb_secret_\w{10,}|\bxox[abprs]-[\w-]{10,}"
    r"|://[^/\s:@]+:[^/\s:@$<{]{6,}@|\bBearer\s+[\w.-]{20,}"
    r"|(?:key|token|secret|password|senha)[\"']?\s*[:=]\s*[\"']?(?![$<{])[A-Za-z0-9_\-]{20,}", re.IGNORECASE)


def spike_record_problem(record: Any, *, branch: str, files: list[str]) -> str | None:
    """``None`` when ``record`` lets somebody repeat the experiment after its code is gone; else what is missing.
    ``files`` = the paths the spike added or changed: a step that uses one must carry its content in ``code``."""
    how = ("pass spike_record={question, hypothesis, setup (versions, inputs, accounts, anything outside the repo), "
           "steps: [exact commands/actions], result (what was observed), conclusion (why), code?: {path: content}, "
           "replicates?: <experiment id>}.")
    if not isinstance(record, dict):
        return f"a spike's code is deleted only once the experiment can be repeated: {how}"
    unknown = set(record) - {*SPIKE_RECORD_FIELDS, "steps", "code", "replicates"}
    if unknown:
        return f"unknown spike_record field(s) {sorted(unknown)}: {how}"
    short = [f for f in SPIKE_RECORD_FIELDS if not isinstance(record.get(f), str) or len(record[f].strip()) < 10]
    if short:
        return f"spike_record needs {', '.join(short)} (10+ characters each): {how}"
    steps, code = record.get("steps"), record.get("code") or {}
    if not isinstance(steps, list) or not steps or not all(isinstance(s, str) and s.strip() for s in steps):
        return f"spike_record.steps must be a non-empty list of exact commands or actions: {how}"
    if not isinstance(code, dict) or not all(isinstance(k, str) and isinstance(v, str) and v.strip() for k, v in code.items()):
        return f"spike_record.code must map a path to its content: {how}"
    text = "\n".join([*steps, record["setup"]])
    if branch in text:
        return f"the steps depend on {branch}, which is about to be deleted: put what they need in spike_record.code."
    lost = [f for f in files if f not in code and (f in text or re.search(rf"(?<![\w.-]){re.escape(Path(f).name)}(?![\w-])", text))]
    if lost:
        return f"the steps use {', '.join(lost)}, which will be deleted: put the content in spike_record.code."
    if any(_CREDENTIAL_RE.search(t) for t in (*[record[f] for f in SPIKE_RECORD_FIELDS], *steps, *code, *code.values())):
        return "spike_record seems to contain a credential, and it is published: name the environment variable instead."
    if len(json.dumps(record, ensure_ascii=False)) > SPIKE_RECORD_MAX:
        return f"spike_record is over {SPIKE_RECORD_MAX} characters: keep only what is needed to repeat the experiment."
    return None


def save_spike_record(record: dict[str, Any], *, branch: str, exit_note: str, base_sha: str, head_sha: str,
                      ts: str, ledger: Any) -> dict[str, Any]:
    """Append the experiment to the ledger. ``ok`` only when the row is durable, never when merely spooled."""
    row = {"id": f"{branch}@{head_sha[:9]}", "ts": ts, "exit": exit_note, "base_sha": base_sha, **record}
    try:
        res = ledger.append([json.dumps(row, ensure_ascii=False)], message=f"spike experiment: {branch}")
    except Exception as exc:  # noqa: BLE001 - the caller deletes nothing when this is not ok
        return {"ok": False, "id": row["id"], "error": f"{type(exc).__name__}: {exc}"[:400]}
    ok = isinstance(res, dict) and res.get("status") in ("pushed", "written", "unchanged")
    return {"ok": ok, "id": row["id"], **({} if ok else {"error": f"not durable yet: {res}"[:400]})}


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


__all__ = ["SPIKE_LEDGER", "spike_record_problem", "save_spike_record", "SPIKE_TIMEBOX_DAYS", "spike_exit_problem", "expired_spikes", "trace", "record", "ac_test_pattern", "subprocess_git", "is_spike", "spike_refusal", "spike_message",
           "GATE_AC", "GATE_SPIKE", "AC_TEST_MODE", "SHADOW_SINCE", "SPIKE_PREFIX"]
