"""noctus.dev.absorb_check - two read-only checks for a product we absorb or an app we study.

contradictions  Every checkable claim its documents make in backticks (a path, a file name, an environment variable, an npm
                script, a route) is looked up in its CODE. A miss is a contradiction CANDIDATE: read both sides, and the code
                wins until the owner says otherwise.
marks           The claims a spec or study is not sure about (yellow / red circles, letters I / U), to recheck against the
                code; plus a `Confidence:` line that no longer adds up, evidence (`file:line`) that no longer exists, and
                confirmed claims with no evidence. Circles count only in a file that carries a `Confidence:` line
                (elsewhere they mean severity, KB § PATTERNS/common/doc-symbology.md).

Nothing to check is `unmeasured`, never clear. Idea absorbed from sandeco/reversa @ 0d4e01d (MIT), no code copied.
KB § PATTERNS/common/reverse-engineering-craft.md § 3b.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
from collections.abc import Iterator
from pathlib import Path
from typing import Any

SKIP_DIRS = frozenset({"node_modules", ".git", ".venv", "venv", "dist", "build", "__pycache__", ".next", "worktrees"})
DOC_SUFFIXES = frozenset({".md", ".mdx", ".rst"})
MAX_BYTES = 1_000_000
LIMIT = 200
_SPAN_RE = re.compile(r"`([^`\n]+)`")
#: a folder (trailing slash) or a file with an extension; a first part with a dot is a host, with an @ an npm scope
_PATH_RE = re.compile(r"(?:\.{1,2}/)*\.?[\w-]+/(?:[\w.-]+/)*(?:[\w.-]*\.\w+)?")
_FILE_RE = re.compile(r"[\w-]+\.(?:py|sql|tsx?|jsx?|ya?ml|toml|sh|json|html|css)")
_ENV_RE = re.compile(r"[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+")
_SCRIPT_RE = re.compile(r"(?:npm|pnpm|yarn) run ([\w:.-]+)")
_ROUTE_RE = re.compile(r"(?:GET|POST|PUT|PATCH|DELETE) (/\S*)")
_EVIDENCE_RE = re.compile(r"([\w./@-]+\.\w+):(\d+)")
_COUNT_RE = re.compile(r"^\W*Confidence:.*🟢\s*(\d+).*🟡\s*(\d+).*🔴\s*(\d+)", re.MULTILINE)
_LETTER_RE = re.compile(r"\[([IU])\]|x-evidence:\s*[\"']?([IU])\b")
_PROOF_RE = re.compile(r"owner said|\bquery\b", re.IGNORECASE)


def _files(root: Path) -> Iterator[Path]:
    for base, dirs, names in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for n in sorted(names):
            p = Path(base) / n
            if not p.is_symlink():
                yield p


def _text(p: Path) -> str:
    try:
        return "" if p.stat().st_size > MAX_BYTES else p.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):  # binary or unreadable: proves nothing
        return ""


def _enclosing_repo(root: Path) -> Path | None:
    """The repository `root` sits inside, when it is not its top: shared code around a product proves its claims too."""
    return next((p for p in root.resolve().parents if (p / ".git").exists()), None) if not (root / ".git").exists() else None


def _in_repo(repo: Path, word: str) -> bool:
    r = subprocess.run(["git", "-C", str(repo), "grep", "-qiwF", "-e", word, "--", ".",
                        *(f":(exclude)*{s}" for s in sorted(DOC_SUFFIXES))], capture_output=True, check=False, timeout=60)
    return r.returncode == 0


def _classify(span: str) -> tuple[str, str] | None:
    """`(kind, what to look for)` of one backtick span, or None when it claims nothing checkable."""
    for kind, rx in (("script", _SCRIPT_RE), ("route", _ROUTE_RE)):
        if m := rx.fullmatch(span):
            return kind, m.group(1)
    for kind, rx in (("env", _ENV_RE), ("file", _FILE_RE), ("path", _PATH_RE)):
        if rx.fullmatch(span):
            return kind, span
    return None


def contradictions(root: Path) -> dict[str, Any]:
    root = Path(root)
    if not root.is_dir():
        return {"ok": False, "status": "error", "error": f"not a folder: {root}"}
    repo = _enclosing_repo(root)
    files = list(_files(root))
    rels = [p.relative_to(root).as_posix() for p in files]
    paths = set(rels) | {parent for r in rels for parent in (a.as_posix() for a in Path(r).parents)}
    names = {p.name for p in files}
    code = "\n".join(_text(p) for p in files if p.suffix.lower() not in DOC_SUFFIXES)
    scripts: set[str] = set()
    for p in (f for f in files if f.name == "package.json"):
        try:
            scripts |= set((json.loads(_text(p) or "{}").get("scripts") or {}))
        except (json.JSONDecodeError, AttributeError):
            continue

    def holds(kind: str, what: str, doc: str) -> bool:
        if kind == "script":
            return what in scripts
        if kind == "env":
            # case-insensitive: settings classes declare the variable in lower case
            return bool(re.search(rf"\b{re.escape(what)}\b", code, re.IGNORECASE)) or bool(repo and _in_repo(repo, what))
        if kind == "file":
            return what in names
        if kind == "route":
            fixed = [s for s in re.split(r"[?\[]\??", what)[0].split("/") if s and not re.match(r"[:{<\[]", s)]
            return all(re.search(rf"/{re.escape(s)}(?![\w-])", code) for s in fixed)
        rel = what.removeprefix("./").rstrip("/")
        if repo and (repo / rel).exists():
            return True
        local = os.path.normpath(os.path.join(os.path.dirname(doc), what)).replace(os.sep, "/")
        return rel in paths or local in paths or any(p.endswith("/" + rel) for p in paths)

    docs = checked = 0
    found: list[dict[str, Any]] = []
    for p, rel in zip(files, rels):
        if p.suffix.lower() not in DOC_SUFFIXES:
            continue
        docs += 1
        for n, line in enumerate(_text(p).splitlines(), 1):
            for span in _SPAN_RE.findall(line):
                claim = _classify(span.strip())
                if claim is None:
                    continue
                checked += 1
                if not holds(*claim, rel):
                    found.append({"doc": rel, "line": n, "kind": claim[0], "claim": span.strip(), "text": line.strip()[:200]})
    status = "unmeasured" if not checked else ("found" if found else "clear")
    return {"ok": True, "status": status, "documents": docs, "checked": checked, "count": len(found),
            "contradictions": found[:LIMIT], "truncated": len(found) > LIMIT,
            "next": "Candidates: read both sides of each. The code wins; fix the document, or ask the owner when the "
                    "document looks like the intent. What no backtick names is NOT checked here: read it."}


def marks(path: Path, *, code_root: Path | None = None) -> dict[str, Any]:
    path = Path(path)
    if not path.exists():
        return {"ok": False, "status": "error", "error": f"not found: {path}"}
    base = path if path.is_dir() else path.parent
    code_root = Path(code_root) if code_root else base
    targets = [p for p in _files(path) if p.suffix.lower() in DOC_SUFFIXES | {".yaml", ".yml", ".json"}] if path.is_dir() else [path]
    uncertain: list[dict] = []
    mismatch: list[dict] = []
    stale: list[dict] = []
    unproven: list[dict] = []
    seen = 0
    for p in targets:
        text, rel = _text(p), p.relative_to(base).as_posix()
        count = _COUNT_RE.search(text)
        tally = {"🟢": 0, "🟡": 0, "🔴": 0}
        for n, line in enumerate(text.splitlines(), 1):
            if count and not re.match(r"^\W*Confidence:", line):
                for mark in tally:
                    if mark not in line:
                        continue
                    tally[mark] += line.count(mark)
                    where = {"file": rel, "line": n, "text": line.strip()[:200]}
                    if mark != "🟢":
                        uncertain.append({**where, "mark": mark})
                        continue
                    cites = _EVIDENCE_RE.findall(line)
                    for f, ln in cites:
                        target = code_root / f
                        if not target.is_file() or int(ln) > len(_text(target).splitlines()):
                            stale.append({**where, "evidence": f"{f}:{ln}"})
                    if not cites and not _PROOF_RE.search(line):
                        unproven.append(where)
            for a, b in _LETTER_RE.findall(line):
                seen += 1
                uncertain.append({"file": rel, "line": n, "text": line.strip()[:200], "mark": a or b})
        if count:
            seen += sum(tally.values())
            declared = dict(zip(tally, map(int, count.groups())))
            if declared != tally:
                mismatch.append({"file": rel, "declared": declared, "counted": tally})
    issues = uncertain or mismatch or stale or unproven
    return {"ok": True, "status": "unmeasured" if not seen else ("recheck" if issues else "clear"), "uncertain": uncertain,
            "count_mismatch": mismatch, "stale_evidence": stale, "unproven": unproven,
            "next": "For each: look in the code. Found it => confirmed, with file:line. The code says otherwise => correct the "
                    "claim. Cannot be known from the code => a question for the owner. Then recount the Confidence line."}


def absorb_check(action: str, path: str, code_root: str | None = None) -> dict[str, Any]:
    if action == "contradictions":
        return contradictions(Path(path).expanduser())
    if action == "marks":
        return marks(Path(path).expanduser(), code_root=Path(code_root).expanduser() if code_root else None)
    return {"ok": False, "status": "error", "error": f"action must be contradictions|marks; got {action!r}"}


def register(server) -> None:
    @server.tool(
        name="noctus.dev.absorb_check",
        description=(
            "Two READ-ONLY checks for a product being absorbed or an app being studied. action=contradictions "
            "path=<product folder>: every path, file, environment variable, npm script or route its documents name in "
            "backticks is looked up in its code; misses are contradiction candidates (doc, line, claim). action=marks "
            "path=<spec or folder> [code_root=]: the claims marked uncertain (yellow/red circles, I/U) to recheck against "
            "the code, plus a Confidence line that does not add up, dead file:line evidence and unproven confirmations. "
            "status: found|recheck|clear|unmeasured (nothing to check, never a pass)|error. CLI: --absorb-check. "
            "KB § PATTERNS/common/reverse-engineering-craft.md"
        ),
    )
    def _absorb_check(action: str, path: str, code_root: str | None = None) -> dict:
        return absorb_check(action, path, code_root)


__all__ = ["absorb_check", "contradictions", "marks", "register"]
