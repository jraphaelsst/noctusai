"""noctus.dev.owner_digest - what landed on dev and why, grouped by area, one line per change. READ-ONLY.

Leg 2 of KB § PATTERNS/common/cognitive-debt.md. Sources: the landed commits (subject, first body paragraph, `Noc-Branch`,
`Spec:`, `AC:`, `Decisions:`), the decision log, and the `how-it-works-now:` line of each slice's return (kept on its
slice-score row). One change = one `Noc-Branch` inside one area. The text is a DRAFT: the agent rewrites it in the owner's
plain language before sending.

"Landed" is read from dev's own line of history, not from commit dates: work written days ago lands today with its old date.
"""
from __future__ import annotations

import re
import subprocess
from collections import Counter
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from .decision_log import DECISIONS_TRAILER_RE, SPEC_TRAILER_RE, TRAILER_RE

SCAN = 3000  # dev commits walked back to find where the window starts
_BRANCH_RE = re.compile(r"^Noc-Branch:\s*(\S+)\s*$", re.MULTILINE)
_TRAILER_LINE_RE = re.compile(r"^[A-Z][\w-]*: \S")
_SUBJECT_RE = re.compile(r"^(\w+)(?:\([^)]*\))?!?:\s*(.+)$")
_HOUSEKEEPING_RE = re.compile(r"^(chore\(kb-counts\)|chore\([^)]*\): record applied|merge\b|mq: )", re.IGNORECASE)
_RANK = {"feat": 0, "fix": 1, "perf": 2, "refactor": 3, "docs": 4}
_PLATFORM = (("seed/", "Platform base"), ("templates/", "Platform base"), ("mcp/", "Tools and process"),
             ("scripts/", "Tools and process"), (".github/", "Tools and process"), (".claude/", "Tools and process"),
             ("deploy/", "Infrastructure"), ("KNOWLEDGE-BASE/", "Documentation"), ("CLAUDE", "Documentation"),
             ("project-history/", "Records"))


def area_of(path: str) -> str:
    parts = path.split("/")
    if parts[0] == "products" and len(parts) > 2:
        return parts[1]
    return next((name for prefix, name in _PLATFORM if path.startswith(prefix)), "Other")


def _git(root: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=60, check=False)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip()[:200] or f"git {args[0]} failed")
    return r.stdout


def _window_base(root: Path, ref: str, since: datetime) -> str | None:
    """The last commit of dev's own line BEFORE the window; None = the window covers everything."""
    chain = [ln.split() for ln in _git(root, "log", "--first-parent", f"-{SCAN}", "--format=%H %ct", ref).splitlines()]
    deepest = max((i for i, (_s, ct) in enumerate(chain) if int(ct) >= since.timestamp()), default=-1)
    if deepest + 1 < len(chain):
        return chain[deepest + 1][0]
    return None


def _body(message: str) -> str:
    """The first paragraph after the subject that is not a trailer block, on one line."""
    for para in message.split("\n\n")[1:]:
        lines = [ln for ln in para.splitlines() if ln.strip() and not _TRAILER_LINE_RE.match(ln)]
        if lines:
            return " ".join(" ".join(lines).split())
    return ""


def _short(text: str, limit: int = 180) -> str:
    """The first sentence, cut at a word: the digest is one line per change."""
    first = re.split(r"(?<=[.!?])\s", text.strip(), maxsplit=1)[0]
    return first if len(first) <= limit else first[:limit].rsplit(" ", 1)[0] + "…"


def _default_notes() -> dict[str, str]:
    """{branch: how-it-works-now} from the slice-score rows (latest wins)."""
    import json

    from . import dispatch_token_log as dtl
    from ._ledger_store import read_ledger_text
    path = dtl._slice_scores_path()
    out: dict[str, str] = {}
    text, error = read_ledger_text(path.name, path)
    if error:
        raise OSError(error)
    for line in text.splitlines():
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict) and row.get("how_it_works_now"):
            out[row.get("branch") or f"feat/{row.get('slug')}"] = row["how_it_works_now"]
    return out


def owner_digest(*, hours: float = 24, ref: str = "origin/dev", root: Path | None = None, now: datetime | None = None,
                 notes: Callable[[], dict[str, str]] | None = None,
                 decisions: Callable[[], list[dict]] | None = None,
                 held: Callable[[], dict[str, Any] | None] | None = None) -> dict[str, Any]:
    if not isinstance(hours, (int, float)) or hours <= 0:
        return {"ok": False, "status": "error", "error": f"hours must be a positive number; got {hours!r}"}
    if ref.startswith("-"):
        return {"ok": False, "status": "error", "error": "ref must be a branch or commit"}
    if root is None:
        from settings import REPO_ROOT
        root = Path(REPO_ROOT)
    now = now or datetime.now(timezone.utc)
    since = now - timedelta(hours=hours)
    if decisions is None:
        from .decision_log import list_decisions

        def decisions() -> list[dict]:
            return list_decisions(root, limit=100_000)["decisions"]
    try:
        base = _window_base(root, ref, since)
        raw = _git(root, "log", "--no-merges", "--reverse", "--name-only", "--format=%x1e%h%x1f%B%x1f",
                   f"{base}..{ref}" if base else ref)
    except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
        return {"ok": False, "status": "error", "error": f"cannot read {ref}: {exc}"}
    warnings: list[str] = []

    def source(name: str, read: Callable[[], Any], empty: Any) -> Any:
        try:
            return read()
        except Exception as exc:  # noqa: BLE001 - the digest still goes out, and says what it lacks
            warnings.append(f"{name} unreadable: {type(exc).__name__}: {exc}"[:200])
            return empty
    explained = source("slice explanations", notes or _default_notes, {})
    decided = {d["id"]: d["decision"] for d in source("decision log", decisions, [])}

    housekeeping = 0
    groups: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for rec in raw.split("\x1e")[1:]:
        sha, message, files = (rec.split("\x1f") + ["", ""])[:3]
        subject = message.strip().split("\n", 1)[0]
        if _HOUSEKEEPING_RE.match(subject):
            housekeeping += 1
            continue
        areas = Counter(area_of(f) for f in files.split("\n") if f.strip())
        products = Counter({a: n for a, n in areas.items() if any(f.startswith(f"products/{a}/") for f in files.split("\n"))})
        area = (products or areas or Counter({"Other": 1})).most_common(1)[0][0]
        m = _BRANCH_RE.search(message)
        groups.setdefault((area, m.group(1) if m else sha), []).append({"sha": sha, "subject": subject, "message": message})

    by_area: dict[str, list[dict[str, Any]]] = {}
    for (area, key), commits in groups.items():
        def rank(c: dict[str, Any]) -> int:
            m = _SUBJECT_RE.match(c["subject"])
            return _RANK.get(m.group(1), 9) if m else 9
        head = min(commits, key=rank)
        m = _SUBJECT_RE.match(head["subject"])
        text = "\n".join(c["message"] for c in commits)
        refs = list(dict.fromkeys(SPEC_TRAILER_RE.findall(text)
                                  + [f"AC {ids.strip()}" for _k, ids in TRAILER_RE.findall(text)]))
        ids = [i for line in DECISIONS_TRAILER_RE.findall(text) for i in re.split(r"[,\s]+", line) if i]
        by_area.setdefault(area, []).append({
            "what": m.group(2) if m else head["subject"], "kind": m.group(1) if m else "", "why": _body(head["message"]),
            "how_it_works_now": explained.get(key), "refs": refs,
            "decisions": [decided[i] for i in dict.fromkeys(ids) if i in decided],
            "branch": key if "/" in key else None, "commits": len(commits), "sha": head["sha"]})

    platform = [name for _p, name in _PLATFORM] + ["Other"]
    order = sorted(by_area, key=lambda a: (a in platform, platform.index(a) if a in platform else 0, a))
    areas_out = [{"area": a, "changes": by_area[a]} for a in order]
    lines: list[str] = []
    for a in areas_out:
        lines.append(f"**{a['area']}**")
        for c in a["changes"]:
            why = c["how_it_works_now"] or _short(c["why"]) or "; ".join(c["decisions"]) or "; ".join(c["refs"])
            lines.append(f"- {c['what']}" + (f" → {why}" if why else ""))
        lines.append("")
    held_row = source("auto-cut hold", held, None) if held is not None else None
    if held_row:  # a range the risk-judged cut is HOLDING for the owner (release-steward.md § 10)
        lines.append(f"**Held for you**\n- {held_row['line']}\n")
    if not areas_out:
        lines.append(f"Nothing landed in the last {hours:g} hours" + (f" ({housekeeping} housekeeping commits)." if housekeeping else "."))
    return {"ok": True, "status": "ok" if areas_out else "empty", "since": since.isoformat(), "until": now.isoformat(),
            "areas": areas_out, "housekeeping": housekeeping, "warnings": warnings, "held": held_row,
            "markdown": "\n".join(lines).strip(),
            "next": "A draft: rewrite it in the owner's plain language (no file names or jargon) before sending it."}


def register(server) -> None:
    @server.tool(
        name="noctus.dev.owner_digest",
        description=(
            "The owner digest draft: what landed on origin/dev in the last `hours` (default 24) and why, grouped by "
            "product/area, one line per change. READ-ONLY. Built from commits (subject, body, Noc-Branch / Spec / AC / "
            "Decisions trailers), the decision log and each slice's `how-it-works-now:` line. Housekeeping commits are "
            "counted, not listed; an unreadable source is named in `warnings`. Rewrite `markdown` in plain language "
            "before sending. Used by noc-wrap-up and noc-daily-ops. CLI: --owner-digest [--owner-digest-hours N]. "
            "KB § PATTERNS/common/cognitive-debt.md"
        ),
    )
    def _owner_digest(hours: float = 24, ref: str = "origin/dev") -> dict:
        from .auto_cut import held_state
        return owner_digest(hours=hours, ref=ref, held=held_state)


__all__ = ["area_of", "owner_digest", "register"]
