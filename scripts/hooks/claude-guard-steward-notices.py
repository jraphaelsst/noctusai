#!/usr/bin/env python3
"""Stop + SessionStart + UserPromptSubmit hook - the delivery leg of the release steward's outcome notices.

WHY (2026-12-09). A requester only learned its delivery landed / was deployed / failed if the steward remembered to message it:
session 865d53be had 24 requests `landed` and none `deployed`, several already live in prod, and nobody told it. The outcome
tools now queue a notice per outcome (`release_notices.py`); this hook is how it gets DELIVERED, because no Python in this
harness can message another session (SendMessage is a model tool, there is no socket to write to).

TWO PULLS, one script, told apart by `hook_event_name`:
  * Stop (the STEWARD side): the lease holder may not end its turn while a notice is unsent, NOR while a filed request
    has sat `queued_for_steward` past the stale threshold (release_notices.flag_stale, 2026-12-12: 18 requests from 4
    sessions sat un-enqueued for hours behind a filtered inbox view). Each stale slug is named with its one fix call. The block names the requester's
    session and the exact one-line message; sending it and `release_steward action=notices op=sent slug=<slug>` clears it.
    Bounded: at most MAX_NAGS blocks per notice, then the steward is let go (and `latency_report` shows it as never told);
    a notice older than 48 h stops blocking; a notice whose requester IS the steward is marked seen (nobody to tell).
  * SessionStart / UserPromptSubmit (the REQUESTER side): a session is told, as injected context, its own new outcomes it has not
    seen, then they are marked seen. This covers an idle or offline requester the steward could not reach.

Never a gate on anything but the steward's Stop: always exits 0, fails OPEN on any error (loudly on stderr + a telemetry row), has a
2 s self-deadline. Stdlib-only; it loads `release_notices.py` by path. KB § PATTERNS/devops/release-steward.md § 7c.
"""
from __future__ import annotations

import importlib.util
import json
import os
import signal
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

REPO_ROOT = Path(__file__).resolve().parents[2]
NOTICES = REPO_ROOT / "mcp" / "noctusai" / "tools" / "noctus" / "dev" / "release_notices.py"
STEWARD = REPO_ROOT / "mcp" / "noctusai" / "tools" / "noctus" / "dev" / "release_steward.py"
DEADLINE_S = 2
GUARD = "steward-notices"


def _root() -> Path:
    """Mirrors `release_steward.default_root` (NOCTUS_STEWARD_DIR, else ~/.noctus) without importing it; a test pins the parity."""
    return Path(os.environ.get("NOCTUS_STEWARD_DIR") or Path.home() / ".noctus")


def _load_notices():
    spec = importlib.util.spec_from_file_location("noc_release_notices_hook", NOTICES)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def _load_steward():
    spec = importlib.util.spec_from_file_location("noc_release_steward_hook", STEWARD)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def stale_rows(base: Path, session_id: str, mod, clock=None, steward=None) -> tuple[list[dict], float]:
    """The STALE FILING leg (2026-12-12): requests the steward has not enqueued past the threshold. Read through the
    steward's own fold (release_steward.StewardStore.requests, no git) so the hook and `inbox` agree by construction.
    An error here fails OPEN for this leg only, loudly (stderr + a telemetry row): the notices leg still runs."""
    try:
        rs = steward or _load_steward()
        store = rs.StewardStore(base, clock=clock) if clock else rs.StewardStore(base)
        after_s = mod.stale_filing_after_s()
        rows = mod.flag_stale(store, steward_session=session_id, after_s=after_s,
                              telemetry=lambda r: _telemetry("warn", f"stale-filing: {r['slug']} {r['age_min']} min",
                                                             session_id))
        return rows, after_s
    except Exception as exc:  # noqa: BLE001 - never wedge the steward on a broken read; never pass silently either
        sys.stderr.write(f"[noc-guard:{GUARD}] stale-filing check failed open: {type(exc).__name__}: {exc}\n")
        _telemetry("error", f"stale-filing check: {type(exc).__name__}: {exc}", session_id)
        return [], 0.0


def _telemetry(outcome: str, reason: str, session_id: str | None) -> None:
    try:
        from _guard_failclosed import log_event
        log_event(GUARD, outcome, reason, {"session_id": session_id},
                  extra={"kind": "hook", "owner": "tooling-engineer", "source": "hook"})
    except Exception:  # noqa: BLE001 - telemetry never changes the outcome
        pass


def lease_holder(root: Path) -> str | None:
    try:
        lease = json.loads((root / "release-steward.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return lease.get("session_id") if isinstance(lease, dict) and not lease.get("corrupt") else None


def stop_block_reason(owed: list[dict]) -> str:
    """ONE message per requester (all its lines together), never one send per line."""
    by: dict[str, list[dict]] = {}
    for n in owed:
        by.setdefault(n["requester"].get("session_id") or "?", []).append(n)
    blocks = []
    for sid, rows in by.items():
        name = rows[0]["requester"].get("name") or "unnamed"
        blocks.append(f"- to session {sid} ({name}), one message:\n"
                      + "\n".join(f"    {n['text']}  [{n['slug']}]" for n in rows))
    return ("[noc-guard:steward-notices] You are the release steward and these outcome notices are not sent. A requester must "
            "never learn of its landing/deploy by asking. Per requester: ListAgents to find the live peer for that session id, "
            "SendMessage it its lines in ONE message, then run release_steward action=notices op=sent slug=<slug> (slug='*' clears "
            "all). Marking `sent` only clears YOUR obligation: a requester that is offline still sees its outcomes from its own "
            "hook when it comes back. Outcomes of requests filed over 48 h ago are backlog and never listed here.\n"
            + "\n".join(blocks))


def requester_context(owed: list[dict]) -> str:
    return ("Release steward outcomes for your deliveries (you were not told yet):\n"
            + "\n".join(f"- {n['text']}" for n in owed))


def decide(payload: dict, *, root: Path | None = None, notices=None, clock=None, steward=None) -> dict | None:
    """The whole job. Returns the hook's JSON output, or None for 'say nothing'."""
    mod = notices or _load_notices()
    base = root if root is not None else _root()
    q = mod.NoticeQueue(base, clock) if clock else mod.NoticeQueue(base)
    session_id = payload.get("session_id")
    event = payload.get("hook_event_name")
    if not isinstance(session_id, str) or not session_id:
        return None
    if event == "Stop":
        if lease_holder(base) != session_id:
            return None
        mine = [n for n in q.unsent() if n["requester"].get("session_id") == session_id]
        if mine:
            q.mark("seen", [n["id"] for n in mine], by="steward-is-requester")
        owed = [n for n in q.unsent() if n["nags"] < mod.MAX_NAGS]
        # Not bounded by MAX_NAGS: every stale row has an exit that is always available to the steward (ask/decision).
        stale, after_s = stale_rows(base, session_id, mod, clock=clock, steward=steward)
        if not owed and not stale:
            return None
        parts = []
        if stale:
            _telemetry("block", f"stale-filing: {len(stale)} request(s) not enqueued", session_id)
            parts.append(mod.stale_block_reason(stale, after_s))
        if owed:
            q.nag([n["id"] for n in owed])
            _telemetry("block", f"{len(owed)} unsent notice(s)", session_id)
            parts.append(stop_block_reason(owed))
        return {"decision": "block", "reason": "\n\n".join(parts)}
    if event in ("SessionStart", "UserPromptSubmit"):
        owed = q.for_requester(session_id)
        if not owed:
            return None
        q.mark("seen", [n["id"] for n in owed], by=session_id)
        _telemetry("inject", f"{len(owed)} outcome(s) shown to the requester", session_id)
        return {"hookSpecificOutput": {"hookEventName": event, "additionalContext": requester_context(owed)}}
    return None


def main() -> int:
    try:
        def _on_alarm(_s, _f):
            raise TimeoutError(f"deadline {DEADLINE_S}s")
        signal.signal(signal.SIGALRM, _on_alarm)
        signal.alarm(DEADLINE_S)
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
        out = decide(payload if isinstance(payload, dict) else {})
        if out is not None:
            sys.stdout.write(json.dumps(out))
    except Exception as exc:  # noqa: BLE001 - fail OPEN, loudly: this hook must never wedge a session
        sys.stderr.write(f"[noc-guard:{GUARD}] failed open: {type(exc).__name__}: {exc}\n")
        _telemetry("error", f"{type(exc).__name__}: {exc}", None)
    finally:
        signal.alarm(0)
    return 0


if __name__ == "__main__":
    sys.exit(main())
