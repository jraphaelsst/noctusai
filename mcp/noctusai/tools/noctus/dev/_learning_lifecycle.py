"""Learning lifecycle for the auto-improvement ledger — confidence, decay, expiry, revival.

Pure functions, no I/O: ``auto_improvement`` owns reading/appending the ledger.

Why
    The s1 backlog only grew (2026-11-28: 3326 open rows, oldest 179 days; 98%
    of recurrence groups never recurred). A learning with no exit path buries
    the signal. Adapted from the ECC study (confidence + decay + prune) with
    the three ECC weaknesses removed:
      * confidence is NEVER self-reported — it is derived from real
        recurrences (a later ledger row of the same recurrence group, a class
        row's ``last_seen``, an explicit ``confirmed`` event);
      * nothing is deleted — expiry is an APPENDED, intent-named
        ``learning-event`` row carrying a reason, the original rows stay;
      * grouping is exact (class_key, else target + normalized description),
        never keyword clustering.

Event model (append-only, EOA)
    kind='learning-event', status='closed', payload under ``learning_event``:
    ``{event: expired|revived|confirmed, group_key, reason, confidence,
    last_confirmed, confirmations, age_days, rows}``. State is DERIVED by
    folding the stream: the latest expired/revived event wins, and any
    recurrence row newer than an ``expired`` event revives the group by itself
    (``revived`` is persisted by the sweep so history shows the reversal).

Defaults (measured on the 2026-11-28 ledger, 2262 groups, 98% singletons)
    BASE 0.50 · CONFIRM_STEP 0.10 (a recurrence is rare, so strong evidence) ·
    CAP 0.95 · DECAY 0.02/week since last_confirmed (ECC's rate) · FLOOR 0.40
    (owner decision 2026-12-02: an unconfirmed singleton expires after ~5 weeks, ~30-35 days) ·
    MAX_AGE 90 days since last_confirmed regardless of confidence.

KB § PATTERNS/common/methodology-codification-pipeline.md (Stage 2 lifecycle).
"""
from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone

LIFECYCLE_KIND = "learning-event"
EVENT_EXPIRED, EVENT_REVIVED, EVENT_CONFIRMED = "expired", "revived", "confirmed"
EVENTS = frozenset({EVENT_EXPIRED, EVENT_REVIVED, EVENT_CONFIRMED})

BASE = 0.50
CONFIRM_STEP = 0.10
CONFIRM_CAP = 5            # confirmations beyond this add nothing
CAP = 0.95
DECAY_PER_WEEK = 0.02
FLOOR = 0.40
MAX_AGE_DAYS = 90

# Rows that carry a learning (trial rows close by verdict; events are not learnings).
SUBJECT_KINDS = frozenset({"drift", "improvement", "phase-learning", "finding"})

_HEX = re.compile(r"[0-9a-f]{7,40}")
_NUM = re.compile(r"\d+")
_WORD = re.compile(r"\W+")


def parse_ts(ts) -> datetime | None:
    try:
        d = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def _norm(text: str) -> str:
    s = _NUM.sub("N", _HEX.sub("H", (text or "").lower()))
    return _WORD.sub(" ", s).strip()[:90]


def group_key(e: dict) -> str:
    """Recurrence-group identity: ``class_key`` when present, else target +
    normalized description (hex/digits masked so a sha or count never splits
    a class)."""
    raw = f"class:{e['class_key']}" if e.get("class_key") else f"{e.get('target', '')}|{_norm(e.get('description', ''))}"
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


def _machine_resolvable(e: dict) -> bool:
    """A machine `resolve_when` predicate means reconcile owns closure."""
    w = e.get("resolve_when")
    if not w:
        return False
    preds = [w] if isinstance(w, str) else list(w)
    return not all(str(p).startswith("manual:") for p in preds)


def confidence(confirmations: int, last_confirmed: datetime, now: datetime) -> float:
    weeks = max(0.0, (now - last_confirmed).total_seconds() / 604800.0)
    c = BASE + CONFIRM_STEP * min(confirmations, CONFIRM_CAP) - DECAY_PER_WEEK * weeks
    return round(max(0.0, min(CAP, c)), 3)


def decide_expiry(conf: float, last_confirmed: datetime, now: datetime) -> str | None:
    """Reason the group should expire, else None."""
    if (now - last_confirmed).days > MAX_AGE_DAYS:
        return "max_age"
    if conf < FLOOR:
        return "below_confidence_floor"
    return None


def fold(entries: list[dict], now: datetime) -> dict[str, dict]:
    """Per recurrence group: confirmations, last_confirmed, confidence, state.

    Returns ``{group_key: {rows, confirmations, last_confirmed, confidence,
    state: live|expired|exempt, expirable, expire_reason, revive, target,
    expired_at}}``. ``revive`` is True when the latest persisted event is
    ``expired`` but a recurrence is newer (read-time revival)."""
    groups: dict[str, dict] = {}
    events: list[dict] = []
    for e in entries:
        if e.get("kind") == LIFECYCLE_KIND:
            events.append(e)
            continue
        if e.get("kind") not in SUBJECT_KINDS:
            continue
        t = parse_ts(e.get("ts", ""))
        if t is None:
            continue
        g = groups.setdefault(group_key(e), {
            "rows": 0, "recurrences": 0, "last_row_ts": t, "latest": e, "target": e.get("target"),
            "last_confirmed": t, "extra_conf": 0, "first_ts": t,
        })
        g["rows"] += 1
        if g["rows"] > 1:
            g["recurrences"] += 1
        if t >= g["last_row_ts"]:
            g["last_row_ts"], g["latest"] = t, e
        g["first_ts"] = min(g["first_ts"], t)
        seen = parse_ts(e.get("last_seen", "")) if e.get("last_seen") else None
        if seen and seen > g["last_confirmed"]:
            g["last_confirmed"] = seen
        if e.get("class_key") and isinstance(e.get("count"), int):
            g["extra_conf"] = max(g["extra_conf"], max(0, e["count"] - 1))
        if t > g["last_confirmed"]:
            g["last_confirmed"] = t
    last_evt: dict[str, tuple[datetime, str]] = {}
    for ev in sorted(events, key=lambda x: x.get("ts", "")):
        p = ev.get("learning_event") or {}
        gk, name, et = p.get("group_key"), p.get("event"), parse_ts(ev.get("ts", ""))
        if not gk or name not in EVENTS or et is None or gk not in groups:
            continue
        g = groups[gk]
        if name == EVENT_CONFIRMED:
            # a class-row confirmation carries the ABSOLUTE count (it replaces the old in-place
            # count bump); a plain confirmation (no count) is one more recurrence.
            if isinstance(p.get("count"), int):
                g["extra_conf"] = max(g["extra_conf"], max(0, p["count"] - 1))
            else:
                g["extra_conf"] += 1
            if et > g["last_confirmed"]:
                g["last_confirmed"] = et
        else:
            last_evt[gk] = (et, name)
            if name == EVENT_REVIVED and et > g["last_confirmed"]:
                g["last_confirmed"] = et
    for gk, g in groups.items():
        latest = g["latest"]
        g["confirmations"] = g["recurrences"] + g["extra_conf"]
        g["confidence"] = confidence(g["confirmations"], g["last_confirmed"], now)
        g["expirable"] = (latest.get("status") == "s1-emergent" and latest.get("kind") in SUBJECT_KINDS
                          and not _machine_resolvable(latest))
        evt = last_evt.get(gk)
        g["expired_at"] = evt[0] if evt and evt[1] == EVENT_EXPIRED else None
        # a recurrence row (or confirmation) strictly newer than the expiry revives the group
        g["revive"] = bool(g["expired_at"] and g["last_confirmed"] > g["expired_at"])
        if g["expired_at"] and not g["revive"]:
            g["state"] = "expired"
            g["expire_reason"] = None
        elif not g["expirable"]:
            g["state"] = "exempt"
            g["expire_reason"] = None
        else:
            g["state"] = "live"
            g["expire_reason"] = decide_expiry(g["confidence"], g["last_confirmed"], now)
    return groups


def sweep_plan(entries: list[dict], now: datetime) -> dict:
    """What a sweep would append. Pure — no writes."""
    groups = fold(entries, now)
    expire = [(gk, g) for gk, g in groups.items() if g["state"] == "live" and g["expire_reason"]]
    revive = [(gk, g) for gk, g in groups.items() if g["revive"]]
    live = [g for g in groups.values() if g["state"] == "live"]
    decayed = [g for g in live if g["confidence"] < BASE + CONFIRM_STEP * min(g["confirmations"], CONFIRM_CAP)]
    return {"groups": groups, "expire": expire, "revive": revive,
            "live": len(live), "decayed": len(decayed),
            "exempt": sum(1 for g in groups.values() if g["state"] == "exempt"),
            "expired_standing": sum(1 for g in groups.values() if g["state"] == "expired")}


def event_row(event: str, gk: str, g: dict, reason: str, now: datetime) -> dict:
    """One append-only lifecycle row (never edits the learning rows)."""
    return {
        "ts": now.isoformat(), "agent": "learning-lifecycle", "scope": "broad", "kind": LIFECYCLE_KIND,
        "target": g.get("target") or "*",
        "description": f"{event} {gk}: {reason}",
        "status": "closed", "source_ref": "auto_improvement_sweep",
        "learning_event": {
            "event": event, "group_key": gk, "reason": reason,
            "confidence": g["confidence"], "last_confirmed": g["last_confirmed"].isoformat(),
            "confirmations": g["confirmations"], "rows": g["rows"],
            "age_days": (now - g["first_ts"]).days,
        },
    }


def row_state(e: dict, groups: dict[str, dict]) -> dict | None:
    """Annotation for one ledger row (None for non-learning rows)."""
    if e.get("kind") not in SUBJECT_KINDS:
        return None
    g = groups.get(group_key(e))
    if g is None:
        return None
    return {"confidence": g["confidence"], "last_confirmed": g["last_confirmed"].isoformat(),
            "confirmations": g["confirmations"], "lifecycle": g["state"], "group_key": group_key(e)}


def confirmed_row(gk: str, target: str, *, class_key: str | None, count: int, sessions: int,
                  now: datetime, reason: str = "class_recurrence") -> dict:
    """Append-only confirmation of a class row (EOA: replaces the in-place count/last_seen bump).
    ``count``/``sessions`` are absolute values as of ``now``; the learning row itself is untouched."""
    return {
        "ts": now.isoformat(), "agent": "learning-lifecycle", "scope": "broad", "kind": LIFECYCLE_KIND,
        "target": target or "*", "description": f"confirmed {gk}: {reason}",
        "status": "closed", "source_ref": "upsert_class_row",
        "learning_event": {"event": EVENT_CONFIRMED, "group_key": gk, "reason": reason,
                           "class_key": class_key, "count": int(count), "sessions": int(sessions)},
    }


def class_state(row: dict, entries: list[dict]) -> dict:
    """Effective ``{count, sessions, last_seen}`` of a class row: the row's own values (legacy
    in-place updates stay valid) overlaid by the latest ``confirmed`` event of its group."""
    gk = group_key(row)
    out = {"count": int(row.get("count", 1) or 1), "sessions": int(row.get("sessions", 0) or 0),
           "last_seen": row.get("last_seen") or row.get("ts")}
    best = None
    for e in entries:
        if e.get("kind") != LIFECYCLE_KIND:
            continue
        p = e.get("learning_event") or {}
        if p.get("event") == EVENT_CONFIRMED and p.get("group_key") == gk and isinstance(p.get("count"), int):
            if best is None or e.get("ts", "") >= best.get("ts", ""):
                best = e
    if best is not None:
        p = best["learning_event"]
        out["count"] = p["count"]
        out["sessions"] = max(out["sessions"], int(p.get("sessions", 0) or 0))
        out["last_seen"] = max(str(out["last_seen"] or ""), best["ts"])
    return out
