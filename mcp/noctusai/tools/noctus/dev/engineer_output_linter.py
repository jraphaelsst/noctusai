"""engineer_output_linter — mechanize the dispatched-engineer two-leg footer rule.

Why this exists
    Per `KB § CONTEXT/PATTERNS/common/scoped-auto-improvement.md`, every
    dispatched engineer's return text MUST carry the two-leg footer:

      drift-found:
        - <leftover OUTSIDE the slice brief, surfaced not resolved>
        - ...

      scoped-improvement:
        - <slip / improvement IN-slice, applied if cheap, surfaced if expanded scope>
        - ...

    Today the rule is enforced by SOCIAL contract — architect eyeballs the
    return + complains if the footer is missing. This module makes it
    MECHANICAL: pass the engineer's return text to `lint_return(text)`;
    it surfaces missing sections + heuristically-empty sections + format drift.

How it composes
    `engineer_brief_compose` (W1-E2) auto-authors the brief that mentions
    the two-leg footer requirement. This linter is the receive-side: when
    the architect pastes an engineer return into a scratchpad (or pipes it
    through CI), this module flags compliance gaps before the architect
    integrates.

Public API
    lint_return(text: str) -> dict
        Returns `{ok, missing: [...], empty: [...], warnings: [...]}`.
        ok=True ⇔ both legs present AND non-empty AND format-clean.

MCP tools
    noctus.dev.engineer_output_lint — surface compliance check.

KB § CONTEXT/PATTERNS/common/engineer-output-linter.md.
"""
from __future__ import annotations

import re
from typing import Any


# Pattern that captures a section header — case-insensitive at start of line.
# Tolerates `drift-found:` / `Drift-found:` / `DRIFT-FOUND:` / surrounding bold.
# A leg may carry its body inline (`scoped-improvement: (none surfaced)` is the
# product-engineer §4 template form); group 2 is that inline remainder.
_HEADER_PATTERN = re.compile(
    r"^\**[ \t]*(drift-found|scoped-improvement|red-evidence)[ \t]*:[ \t]*\**[ \t]*(.*)$",
    re.IGNORECASE | re.MULTILINE,
)

# Bullet/list markers we treat as "this section has content." Tolerant of
# `-`, `*`, `1.`, and minor indentation.
_BULLET_PATTERN = re.compile(r"^\s*([-*]|[0-9]+\.)\s+\S+", re.MULTILINE)

# Sentinel phrases that mean "this section is intentionally empty." These
# count as content (a deliberate "nothing to surface") rather than a gap.
_EMPTY_SENTINELS = (
    "none",
    "n/a",
    "(none)",
    "no drift",
    "no drift found",
    "no improvements",
    "nothing",
)


def _extract_section(text: str, header_name: str) -> str | None:
    """Return the body of `<header_name>:` section, or None if header missing.

    Body = everything from after the header line up to the NEXT recognized
    section header OR end of text. Empty body returns ''.
    """
    headers = list(_HEADER_PATTERN.finditer(text))
    target_idx = None
    for i, match in enumerate(headers):
        if match.group(1).lower() == header_name.lower():
            target_idx = i
            break
    if target_idx is None:
        return None
    m = headers[target_idx]
    inline = m.group(2).strip().rstrip("*").strip()
    end = headers[target_idx + 1].start() if target_idx + 1 < len(headers) else len(text)
    rest = text[m.end():end]
    return (inline + "\n" + rest).strip() if inline else rest.strip()


# ── outcome tags (owner rule 2026-11-05: errors are FIXED on contact) ─────────
# Every `drift-found:` bullet carries exactly one tag, at its END or at its START
# (2026-11-11: a leading `[fixed <sha>] text` was refused three times while the
# error only showed the tag shape, never where it goes - both ends now count):
#   [fixed <sha>] | [fixing → feat/<slug>] | [deferred → <destination> because <reason>]
# destination ∈ NOC-REMEDIATE[<class>] marker path · roadmap path
# (project-history/roadmaps/…) · owner reminder (MEMORY-reminders) · owner-decision ask.
_TAG_TAIL = re.compile(r"\[((?:fixed|fixing|deferred)\b(?:[^\[\]]|\[[^\[\]]*\])*)\]\s*$", re.IGNORECASE)
_TAG_HEAD = re.compile(r"^\[((?:fixed|fixing|deferred)\b(?:[^\[\]]|\[[^\[\]]*\])*)\]", re.IGNORECASE)
_FIXED_RE = re.compile(r"^fixed\s+([0-9a-f]{7,40})$", re.IGNORECASE)
_FIXING_RE = re.compile(r"^fixing\s*(?:→|->)\s*(feat/[\w./-]+)$")
_DEFERRED_RE = re.compile(r"^deferred\s*(?:→|->)\s*(.+?)\s+because\s+(.+)$", re.IGNORECASE | re.DOTALL)
_DEST_RES = (
    re.compile(r"NOC-REMEDIATE\[[\w.-]+\]"),
    re.compile(r"project-history/roadmaps/\S+"),
    re.compile(r"MEMORY-reminders", re.IGNORECASE),
    re.compile(r"owner[- ]decision", re.IGNORECASE),
)
MIN_DEFER_REASON = 10
TAG_SHAPE = (
    "one tag at the END (or start) of the bullet: [fixed <sha>] | [fixing → feat/<slug>] | "
    "[deferred → <NOC-REMEDIATE[class] | project-history/roadmaps/… | "
    "MEMORY-reminders | owner-decision> because <reason ≥10 chars>]"
)


def parse_outcome_tag(bullet: str) -> dict[str, Any] | None:
    """Parse the outcome tag of a footer bullet (trailing, else leading).

    Returns {outcome: fixed|fixing|deferred, ref, reason?} or None when the
    bullet carries no valid tag (bare, garbled, destination-less deferral,
    reason < MIN_DEFER_REASON chars).
    """
    text = bullet.strip()
    m = _TAG_TAIL.search(text) or _TAG_HEAD.match(text)
    if not m:
        return None
    body = m.group(1).strip()
    if (f := _FIXED_RE.match(body)):
        return {"outcome": "fixed", "ref": f.group(1)}
    if (f := _FIXING_RE.match(body)):
        return {"outcome": "fixing", "ref": f.group(1)}
    if (f := _DEFERRED_RE.match(body)):
        dest, reason = f.group(1).strip(), f.group(2).strip()
        if len(reason) < MIN_DEFER_REASON or not any(r.search(dest) for r in _DEST_RES):
            return None
        return {"outcome": "deferred", "ref": dest, "reason": reason}
    return None


def untagged_drift_bullets(body: str) -> list[str]:
    """Bullets of a drift-found body lacking a valid outcome tag (sentinels skipped)."""
    bad: list[str] = []
    for ln in body.splitlines():
        m = re.match(r"^\s*(?:[-*]|[0-9]+\.)\s+(.*\S)\s*$", ln)
        if not m:
            continue
        t = m.group(1).strip()
        if t.lower().strip(".").strip("()") in _EMPTY_SENTINELS or t.lower() in _EMPTY_SENTINELS:
            continue
        if parse_outcome_tag(t) is None:
            bad.append(t)
    return bad


def _looks_empty(body: str) -> bool:
    """True if section body is empty OR matches a sentinel ('none', 'n/a', ...).

    Bullets / structured content ⇒ False (not empty). Free-text shorter than
    a sentinel + no bullets ⇒ might be empty; we check the sentinels.
    """
    if not body:
        return True
    if _BULLET_PATTERN.search(body):
        return False
    # No bullets — check sentinel match.
    normalized = body.lower().strip().strip(".").strip()
    return normalized in _EMPTY_SENTINELS or len(normalized) < 4


def _source_reference_warnings(text: str, sources: dict[str, str] | None) -> list[str]:
    """F4 lint (warn-only): the return cites a frozen absorption SOURCE outside an absorption slice."""
    from . import absorption_sources as _abs
    sources_in = sources
    if sources is None:
        try:
            from settings import LEDGER_ROOT
            sources, _err = _abs.load_sources(LEDGER_ROOT)
        except Exception:  # noqa: BLE001 - advisory lint; an unreadable registry yields no warning, never a failure
            return []
    live = sources_in is None
    warns = _abs.lint_text_for_source_reference(text, sources)
    if warns and live:  # F6: a live fire is a gate-fire row (injected sources = a test, never telemetry)
        from .gate_alignment import record_event
        for w in warns:
            record_event("lint:absorption-source-reference", "warn", kind="lint", target=w["source"],
                         reason=w["message"], source="engineer_output_linter")
    return [f"{w['source']}: {w['message']}" for w in warns]


# ── red-evidence leg (SHADOW gate, 2026-12-04, decision D50) ─────────────────
# methodology-execution-discipline.md §4: every acceptance criterion, bug fix and
# guard gets a test seen red BEFORE the implementation, its red output quoted in
# the return. The leg is `red-evidence:` + per AC/fix a test id and its FAILED /
# assert line, or `n/a — <reason>` (doc-only, pure refactor, configuration only).
# Shadow: a gap is a warning + a `warn` gate event, never a change to `ok`.
# Promotion criterion lives in that §4 (>= 7 days, >= 10 fires, effective FP <= 10%).
RED_EVIDENCE_GATE = "lint:engineer-red-evidence"
RED_EVIDENCE_SHAPE = (
    "red-evidence: per AC / fix / guard, the test id + the FAILED/assert line seen "
    "BEFORE the implementation (e.g. `- AC1 FAILED tests/test_x.py::test_y - assert None == 'a'`), "
    "or `n/a — <reason ≥10 chars>` (doc-only, pure refactor with no behaviour change)"
)
_DOC_SUFFIXES = (".md", ".mdx", ".rst", ".txt")
_SCRATCH_PREFIXES = ("/tmp/", "/private/", "/var/")
# Text signals that the return touches tests or behaviour (used when no changed_files).
_CODE_PATH_RE = re.compile(r"[\w./-]+\.(?:py|pyi|ts|tsx|js|jsx|mjs|cjs|sql|sh|go|rs|vue|svelte)\b")
_TEST_RUN_RE = re.compile(r"\b\d+\s+(?:passed|failed)\b|\bpytest\b|\bvitest\b|\bnpm (?:run )?test\b",
                          re.IGNORECASE)
_BEHAVIOUR_COMMIT_RE = re.compile(r"\b(?:feat|fix|test|tests|perf|refactor)(?:\([^)\n]*\))?!?:\s")
# Failure line: pytest summary / long form, AssertionError, vitest/jest cross marks.
_FAIL_LINE_RE = re.compile(
    r"\bFAILED\b|\bFAIL\b|AssertionError|^\s*E\s{2,}\S|\bassert\b.+(?:==|!=|\bis\b|\bin\b)|"
    r"[×✗✕]\s+\S|\bexpected\b.+\b(?:to|received|got)\b|\b\w*Error:",
    re.MULTILINE,
)
_TEST_ID_RE = re.compile(
    r"::|\btest_\w+|\.(?:test|spec)\.[cm]?[jt]sx?\b|\btests?/[\w/.-]+|[×✗✕]\s+\S|\bit\(['\"]"
)
_NA_RE = re.compile(r"^\s*[-*]?\s*n\s*/\s*a\b\s*[—–:\-,]*\s*(.*)$", re.IGNORECASE | re.DOTALL)
# Lines that end the red-evidence body (the other return legs, at column 0).
_RE_STOP = re.compile(
    r"^\**(?:status|worktree|commits?|tests|interpretation|decisions|tradeoffs[^:\n]*|"
    r"codification-events|delivery-note|drift-found|scoped-improvement)\s*:",
    re.IGNORECASE | re.MULTILINE,
)


def _red_evidence_body(text: str) -> str | None:
    m = re.search(r"^\**[ \t]*red-evidence[ \t]*:[ \t]*\**[ \t]*(.*)$", text, re.IGNORECASE | re.MULTILINE)
    if not m:
        return None
    rest = text[m.end():]
    stop = _RE_STOP.search(rest)
    if stop:
        rest = rest[:stop.start()]
    inline = m.group(1).strip().rstrip("*").strip()
    return (inline + "\n" + rest).strip()


def red_evidence_required(text: str, changed_files: list[str] | None = None) -> tuple[bool, str]:
    """(required, because). The changed files decide when given; else the return's own claims."""
    if changed_files is not None:
        code = [f for f in changed_files if f and not f.lower().endswith(_DOC_SUFFIXES)]
        return (bool(code), f"changed non-doc file {code[0]}" if code else "changed files are docs only")
    for rx, why in ((_BEHAVIOUR_COMMIT_RE, "a feat/fix/test/perf/refactor commit"),
                    (_CODE_PATH_RE, "a code path"), (_TEST_RUN_RE, "a test run")):
        for hit in rx.finditer(text):
            # A scratch file outside the repo (/tmp, /private, /var) is ops work, not
            # repo behaviour (calibration FP 2026-12-04: a VPS bring-up delivery).
            if rx is _CODE_PATH_RE and hit.group(0).startswith(_SCRATCH_PREFIXES):
                continue
            return True, f"the return cites {why} ({hit.group(0).strip()[:60]})"
    return False, "the return cites no code path, test run or behaviour commit"


def check_red_evidence(text: str, changed_files: list[str] | None = None) -> dict[str, Any]:
    """The `red-evidence:` leg verdict: {required, required_because, status, message}.

    status in present | n/a | missing | empty | n/a-without-reason | unquoted | not-required.
    """
    required, because = red_evidence_required(text, changed_files)
    body = _red_evidence_body(text)
    if body is None:
        status = "missing"
    elif not body.strip():
        status = "empty"
    elif (na := _NA_RE.match(body)) is not None:
        status = "n/a" if len(na.group(1).strip()) >= MIN_DEFER_REASON else "n/a-without-reason"
    elif _FAIL_LINE_RE.search(body) and _TEST_ID_RE.search(body):
        status = "present"
    else:
        status = "unquoted"
    if not required and status in ("missing", "empty"):
        status = "not-required"
    bad = required and status in ("missing", "empty", "n/a-without-reason", "unquoted")
    msg = (f"red-evidence leg {status} on a return that touches tests or behaviour ({because}). "
           f"Expected {RED_EVIDENCE_SHAPE}. Shadow gate: warning only "
           "(KB § PATTERNS/common/methodology-execution-discipline.md §4)") if bad else ""
    return {"required": required, "required_because": because, "status": status, "message": msg}


def lint_return(text: str, sources: dict[str, str] | None = None, *,
                changed_files: list[str] | None = None, record: bool = True) -> dict[str, Any]:
    """Inspect a dispatched-engineer return text for the two-leg footer.

    Returns:
        {
          "ok": bool,                  # True iff both legs present + non-empty
          "missing": list[str],        # section headers absent entirely
          "empty": list[str],          # present but empty / sentinel-only
          "warnings": list[str],       # format drift (not blocking)
        }

    Empty `text` ⇒ `ok=False`, both legs missing.
    """
    if not text or not text.strip():
        return {
            "ok": False,
            "missing": ["drift-found", "scoped-improvement"],
            "empty": [],
            "untagged": [],
            "warnings": ["empty input text"],
            "red_evidence": {"required": False, "required_because": "empty input",
                             "status": "missing", "message": ""},
        }

    missing: list[str] = []
    empty: list[str] = []
    warnings: list[str] = []

    for header in ("drift-found", "scoped-improvement"):
        body = _extract_section(text, header)
        if body is None:
            missing.append(header)
            continue
        if _looks_empty(body):
            # Intent-empty (sentinel) is OK; force-empty (no bullets, no sentinel)
            # also lands here. We surface it as a warning when literally empty,
            # and as compliant when sentinel-acknowledged.
            normalized = body.lower().strip().strip(".").strip()
            if normalized in _EMPTY_SENTINELS:
                continue  # sentinel — acceptable empty
            empty.append(header)

    # Format-drift warnings (advisory, not blocking).
    if "Co-Authored-By" in text and "drift-found:" not in text.lower():
        warnings.append(
            "return text contains a Co-Authored-By trailer but no "
            "drift-found section — likely a commit message instead of an "
            "engineer return"
        )

    warnings.extend(_source_reference_warnings(text, sources))

    red = check_red_evidence(text, changed_files)
    if red["message"]:
        warnings.append(red["message"])
        if record:  # a live fire is a gate event (shadow: `warn`, never `deny`)
            from .gate_alignment import record_event
            record_event(RED_EVIDENCE_GATE, "warn", kind="lint", target=red["status"],
                         reason=red["required_because"], source="engineer_output_linter")

    untagged: list[str] = []
    drift_body = _extract_section(text, "drift-found")
    if drift_body:
        untagged = untagged_drift_bullets(drift_body)

    ok = not missing and not empty and not untagged
    result: dict[str, Any] = {
        "ok": ok,
        "missing": missing,
        "empty": empty,
        "untagged": untagged,
        "warnings": warnings,
        "red_evidence": red,
    }
    if untagged:
        result["expected_tag_shape"] = TAG_SHAPE
    return result


# ── MCP registration ─────────────────────────────────────────────────────────
def register(server) -> None:
    @server.tool(
        name="noctus.dev.engineer_output_lint",
        description=(
            "Check a dispatched-engineer return text for the mandatory "
            "two-leg footer (drift-found + scoped-improvement). Surfaces "
            "missing sections, empty sections, drift bullets lacking the outcome "
            "tag ([fixed <sha>] | [fixing → feat/<slug>] | [deferred → "
            "<destination> because <reason>]) and format-drift warnings. "
            "Use BEFORE integrating an engineer's work — catches "
            "compliance-gap returns mechanically instead of via social "
            "contract. Also checks the `red-evidence:` leg (SHADOW: warning only): "
            "a return touching tests or behaviour (pass changed_files=[...] from "
            "`git diff --name-only origin/dev...HEAD`, else judged from the text) "
            "must quote each AC/fix test's FAILED/assert line seen before the "
            "implementation, or `n/a — <reason>`. Returns "
            "{ok, missing, empty, untagged, warnings, red_evidence}. "
            "KB § CONTEXT/PATTERNS/common/engineer-output-linter.md."
        ),
    )
    def _lint(text: str, changed_files: list[str] | None = None) -> dict:
        return lint_return(text, changed_files=changed_files)


__all__ = ["RED_EVIDENCE_GATE", "check_red_evidence", "lint_return", "register"]
