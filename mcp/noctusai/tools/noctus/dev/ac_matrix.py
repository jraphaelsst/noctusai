"""noctus.dev.ac_matrix - the acceptance-criterion <-> test <-> commit matrix for one spec.

Per AC id of the spec: the tests citing it (``file::test``) and the commits whose ``AC:`` / ``AC-Ref:`` trailer
names it (sha + subject). Also ``untested`` (AC with no test), ``uncommitted`` (AC with no commit) and ``orphans``
(an ``AC:`` trailer or a test that names an id the spec lacks).

Read-only report, never a gate: ``ok`` is False only when the spec cannot be read. The AC/trailer parsing is
``decision_log``'s (``spec_criteria`` / ``TRAILER_RE``), not a second parser. git and the file read are injected
(``git`` / ``read``) so tests drive the core with fakes.

Orphan tests are scoped to test files that cite at least one id of THIS spec (any repo test may say "ac9" for an
unrelated reason; a file that already cites the spec is evidently about it).

KB § PATTERNS/architect/fe-be-contract-first-dispatch.md § AC <-> test <-> commit
"""
from __future__ import annotations

import re
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .decision_log import TRAILER_RE, _norm_token, _tokens, spec_criteria

GitRunner = Callable[[list[str]], tuple[int, str]]
Reader = Callable[[str], str | None]

DEFAULT_BASE = "origin/dev"
TEST_GLOBS = ("*test*", "*spec.ts", "*spec.tsx")
_CITE_RE = re.compile(r"(?<![A-Za-z])ac[-_ ]?([0-9]+|[A-Za-z][0-9]+)(?![0-9])", re.IGNORECASE)
_PY_DEF_RE = re.compile(r"^\s*(?:async\s+)?def\s+(test\w*)\s*\(")
_TS_IT_RE = re.compile(r"""^\s*(?:it|test)(?:\.\w+)?\(\s*(['"`])(.+?)\1""")
_COMMENT_RE = re.compile(r"^\s*(#|//|\*|/\*)")


def _cites(text: str) -> set[str]:
    return {_norm_token(m) for m in _CITE_RE.findall(text)}


def _tests_in(rel: str, text: str) -> list[tuple[str, set[str]]]:
    """[(``file::name``, ids cited)] per test: its name/title, the <=2 comment lines above it and a docstring below."""
    lines = text.splitlines()
    out: list[tuple[str, set[str]]] = []
    for i, ln in enumerate(lines):
        py, ts = _PY_DEF_RE.match(ln), _TS_IT_RE.match(ln)
        if not (py or ts):
            continue
        name = py.group(1) if py else ts.group(2)
        ctx = [name]
        j = i - 1
        while j >= 0 and i - j <= 2 and _COMMENT_RE.match(lines[j]):
            ctx.append(lines[j])
            j -= 1
        if py and i + 1 < len(lines) and lines[i + 1].lstrip().startswith(('"""', "'''")):
            ctx.append(lines[i + 1])
        out.append((f"{rel}::{name}", _cites(" ".join(ctx))))
    return out


def _parse_commits(log: str) -> list[dict[str, str]]:
    out = []
    for blk in log.split("\x1e")[1:]:
        sha, _, rest = blk.partition("\x1f")
        subject, _, msg = rest.partition("\x1f")
        out.append({"sha": sha.strip(), "subject": subject.strip(), "msg": msg})
    return out


def ac_matrix(
    spec: str,
    *,
    range: str | None = None,  # noqa: A002 - the CLI/MCP argument name
    worktree_path: str | None = None,
    git: GitRunner | None = None,
    read: Reader | None = None,
) -> dict[str, Any]:
    """Build the AC <-> test <-> commit matrix of ``spec`` (repo-relative path)."""
    root = Path(worktree_path or Path.cwd()).resolve()
    if git is None:
        def git(args: list[str]) -> tuple[int, str]:
            p = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=False)
            return p.returncode, p.stdout
    if read is None:
        def read(rel: str) -> str | None:
            f = (root / rel).resolve()
            return f.read_text(errors="replace") if root in f.parents and f.is_file() else None

    text = read(spec)
    if text is None:
        return {"ok": False, "status": "spec_not_found", "spec": spec, "error": f"spec {spec!r} not readable in the tree"}
    crits = spec_criteria(text)
    base: dict[str, Any] = {"ok": True, "status": "ok", "spec": spec,
                            "range": range or f"{DEFAULT_BASE} (commits carrying Spec: {spec})"}
    if not crits:
        return {**base, "rows": [], "untested": [], "uncommitted": [], "orphans": [],
                "note": "the spec has no acceptance criteria ids (a numbered '## Acceptance criteria' list or AC-<id> lines)"}

    # tests: files that mention any AC-looking token, then per-test attribution
    rc, listing = git(["grep", "-liE", r"ac[-_ ]?[a-z]?[0-9]+", "--", *TEST_GLOBS])
    tests: dict[str, list[str]] = {k: [] for k in crits}
    orphans: list[dict[str, str]] = []
    for rel in sorted(set(listing.split())) if rc == 0 else []:
        body = read(rel)
        if body is None:
            continue
        found = _tests_in(rel, body)
        if not any(ids & crits.keys() for _, ids in found):
            continue
        for ref, ids in found:
            for i in sorted(ids):
                if i in crits:
                    tests[i].append(ref)
                else:
                    orphans.append({"kind": "test", "ac": i, "ref": ref})

    # commits
    args = ["log", "--format=%x1e%H%x1f%s%x1f%B"]
    args += [range] if range else [DEFAULT_BASE, "--fixed-strings", f"--grep=Spec: {spec}"]
    rc, log = git(args)
    commits: dict[str, list[dict[str, str]]] = {k: [] for k in crits}
    for c in _parse_commits(log) if rc == 0 else []:
        sp = re.search(r"^Spec:\s*(\S+)", c["msg"], re.MULTILINE)
        if sp and sp.group(1) != spec:
            continue  # an explicit range spanning other specs: not this spec's trailer
        seen: set[str] = set()
        for m in TRAILER_RE.findall(c["msg"]):
            for tok in _tokens(m[1]):
                i = _norm_token(tok)
                if i in seen:
                    continue
                seen.add(i)
                row = {"sha": c["sha"][:9], "subject": c["subject"]}
                if i in crits:
                    commits[i].append(row)
                else:
                    orphans.append({"kind": "commit", "ac": i, "ref": f"{row['sha']} {row['subject']}"})

    rows = [{"ac": k, "text": v, "tests": tests[k], "commits": commits[k]} for k, v in crits.items()]
    return {**base, "rows": rows,
            "untested": [r["ac"] for r in rows if not r["tests"]],
            "uncommitted": [r["ac"] for r in rows if not r["commits"]],
            "orphans": orphans}


def register(server) -> None:
    @server.tool(
        name="noctus.dev.ac_matrix",
        description=(
            "Acceptance-criterion <-> test <-> commit matrix for one spec (spec = repo-relative path under "
            "projects/<slug>/spec/). One row per AC id: tests citing it (file::test) and commits whose AC:/AC-Ref: "
            "trailer names it (sha + subject); plus untested, uncommitted and orphans (an AC: trailer or a test naming "
            "an id the spec lacks). range = a git range; default = origin/dev commits carrying `Spec: <spec>`. "
            "READ-ONLY report, never a gate (ok False only when the spec is unreadable). Parsing is decision_log's. "
            "KB § PATTERNS/architect/fe-be-contract-first-dispatch.md"
        ),
    )
    def _ac_matrix(spec: str, range: str | None = None, worktree_path: str | None = None) -> dict:  # noqa: A002
        return ac_matrix(spec, range=range, worktree_path=worktree_path)


__all__ = ["ac_matrix", "register"]
