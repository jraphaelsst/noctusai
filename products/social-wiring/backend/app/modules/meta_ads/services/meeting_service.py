"""The weekly One x Senseys meeting -- write side + exports (roadmap meta-ads-intelligence, F1-C2).

A meeting is a seed ``decisions`` SESSION (``dec_sessions``) plus the brief AS SEEN when it was opened (``ads_meeting_snapshots``,
ADR-1: stored, never recomputed). A decision is a seed decision whose trigger snapshot is captured SERVER-SIDE from that stored
brief (the client names the property and the metric, never the number). Everything that happens to a decision is the organ's
append-only event; this service adds nothing to that ledger but vocabulary and the trigger capture.

Grading reads STORED metrics only: ``BriefMetricsPort`` answers the organ's ``AfterSnapshotPort`` from a brief (the meeting being
opened grades the previous meetings' decisions with the week it just saw). Opening a meeting also flags every open decision whose
due date passed ("sem acompanhamento"). The brief ENDPOINT never writes; a decision shown as due for review carries a read-only
grade preview.

Quality feedback (One fills it in): enum only (``bom|misto|ruim`` + a reason enum), append-only, a correction is a new row with
``supersedes_id``. No lead data, no broker names anywhere here (LGPD; leads per broker is F3).
"""
from __future__ import annotations

import logging
from datetime import date, datetime, timedelta, timezone
from typing import Any, Callable, Mapping, Sequence
from uuid import UUID

from noctusai_lib.domain._organ_common import OrganError, not_found
from noctusai_lib.domain.decisions import (
    DecisionService,
    DecisionState,
    Snapshot,
    build_decisions_store,
    grade_change,
)
from noctusai_lib.domain.decisions.errors import invalid
from noctusai_lib.domain.decisions.types import STATUS_DONE, STATUS_OPEN

from app.modules.meta_ads.services.meeting_brief_service import MeetingBriefService
from app.modules.meta_ads.services.meeting_vocab import (
    DEFAULT_TRIGGER_BY_REASON,
    METRICS,
    PARTICIPANT_ROLES,
    QUALITY_REASONS,
    QUALITY_VALUES,
    SCOPE_KIND,
    SESSION_KIND,
    decisions_config,
)

logger = logging.getLogger(__name__)

_SNAPSHOTS, _FEEDBACK, _EVENTS = "ads_meeting_snapshots", "ads_meeting_feedback", "ads_meeting_events"
STATUS_OPEN_MEETING, STATUS_CLOSED_MEETING = "aberta", "encerrada"
_SNAP_COLS = "id,session_id,week_start,week_end,timezone_name,config_version,config_fingerprint,brief,captured_at"
DEFINITION_VERSION = "meeting-brief/v1"
OUTCOMES = {"done": "mark_done", "not_done": "mark_not_done", "cancelled": "cancel"}
NOTE_MAX = 500


def _err(code: str, message: str, status: int = 422, **details: Any) -> OrganError:
    return OrganError(code, message, status, details=details or None)


def _subject_ref(subject: Mapping[str, Any], kind: str) -> str | None:
    """The ref of the ``kind`` subject, whether the row is a stored subject or a request one."""
    if (subject.get("subject_kind") or subject.get("kind")) != kind:
        return None
    return subject.get("subject_ref") or subject.get("ref")


class BriefMetricsPort:
    """``AfterSnapshotPort`` over a brief dict: the decision's trigger metric NOW = that metric of the same property (and group)
    in the brief. No row / no value = ``None`` (the organ grades ``insufficient_data``)."""

    def __init__(self, brief: Mapping[str, Any], *, captured_at: str | None = None) -> None:
        self._brief = brief
        self._captured_at = captured_at or str((brief.get("source") or {}).get("generated_at") or "")

    def snapshot_for(self, org_id: str, decision: Mapping[str, Any]) -> Snapshot | None:
        metric = decision.get("trigger_metric")
        subjects = decision.get("subjects") or []
        code = next((r for r in (_subject_ref(s, "imovel") for s in subjects) if r), None)
        group = next((r for r in (_subject_ref(s, "grupo") for s in subjects) if r), None)
        if not metric or not code:
            return None
        rows = [p for p in self._brief.get("properties", []) if p["property_code"] == code]
        if group:
            rows = [p for p in rows if p["group"]["adset_id"] == group]
        if len(rows) != 1:
            return None
        value = (rows[0].get("metrics") or {}).get(metric)
        week = self._brief["week"]
        return Snapshot(metric, None if value is None else float(value), f"week:{week['start']}..{week['end']}",
                        "meeting_brief", self._captured_at, DEFINITION_VERSION)


class MeetingService:
    def __init__(self, *, admin_supabase: Any, decisions: DecisionService | None = None,
                 brief: MeetingBriefService | None = None, now: Callable[[], datetime] | None = None) -> None:
        self._now = now or (lambda: datetime.now(timezone.utc))
        self.brief_service = brief or MeetingBriefService(admin_supabase=admin_supabase, now=self._now)
        self._sw = self.brief_service._sw
        self._cfg = decisions_config()
        self._decisions = decisions or DecisionService(build_decisions_store(self._cfg, supabase_client=self._sw), self._cfg)

    # ─── snapshots ───────────────────────────────────────────────────────

    def _snapshot_for_week(self, org_id: UUID, week_start: date) -> dict[str, Any] | None:
        rows = (self._sw.table(_SNAPSHOTS).select(_SNAP_COLS).eq("org_id", str(org_id))
                .eq("week_start", week_start.isoformat()).execute().data)
        return rows[0] if rows else None

    def _snapshot_for_session(self, org_id: UUID, session_id: str) -> dict[str, Any]:
        rows = (self._sw.table(_SNAPSHOTS).select(_SNAP_COLS).eq("org_id", str(org_id))
                .eq("session_id", str(session_id)).execute().data)
        if not rows:
            raise not_found("Reunião")
        return rows[0]

    def _scope_ref(self, org_id: UUID) -> str:
        rows = self._sw.table("ads_accounts").select("act_id").eq("org_id", str(org_id)).execute().data
        acts = sorted({r["act_id"] for r in rows if r.get("act_id")})
        return acts[0] if acts else "account"

    # ─── brief (read) ────────────────────────────────────────────────────

    def brief(self, *, org_id: UUID, week_start: date) -> dict[str, Any]:
        """The week's brief + its decisions. A meeting already opened for the week returns ITS frozen numbers
        (``meeting.snapshot``), else the numbers are built from storage now. Never writes, never calls Meta."""
        snap = self._snapshot_for_week(org_id, week_start)
        metrics = snap["brief"] if snap else self.brief_service.build(org_id=org_id, week_start=week_start)
        port = BriefMetricsPort(metrics, captured_at=snap["captured_at"] if snap else None)
        out = {**metrics, "meeting": None if snap is None else {
            "id": snap["session_id"], "week_start": str(snap["week_start"])[:10], "captured_at": snap["captured_at"],
            "snapshot": True, **self._state(org_id, snap["session_id"])}}
        out["decisions"] = self._decisions_section(org_id, self._now().date(), port,
                                                   metrics["config"]["thresholds"]["decisions_lookback_days"])
        return out

    def _decisions_section(self, org_id: UUID, today: date, port: BriefMetricsPort, lookback_days: int) -> dict[str, Any]:
        cutoff = (self._now() - timedelta(days=lookback_days)).isoformat()
        rows = self._decisions._s.tables.select("decisions", str(org_id), gte={"created_at": cutoff}, order=[("created_at", True)])
        items = [self._item(org_id, self._decisions.state(str(org_id), r["id"]), today, port) for r in rows]
        return {
            "as_of": today.isoformat(), "items": items,
            "open": sum(1 for i in items if i["status"] == STATUS_OPEN),
            "overdue": [i["id"] for i in items if i["overdue"]],
            "due_for_review": [i["id"] for i in items if i["due_for_review"]],
        }

    def _item(self, org_id: UUID, st: DecisionState, today: date, port: BriefMetricsPort) -> dict[str, Any]:
        d = st.decision
        due, review = _day(d.get("due_on")), _day(d.get("review_on"))
        item = {
            "id": d["id"], "session_id": d["session_id"], "kind": d["kind"], "reason_code": d["reason_code"],
            "text": d.get("reason_note"), "owner_party": d["owner_party"], "owner_role": d.get("owner_role"),
            "due_on": due.isoformat() if due else None, "review_on": review.isoformat() if review else None,
            "status": st.status, "created_at": d.get("created_at"),
            "subjects": [{"kind": s["subject_kind"], "ref": s["subject_ref"]} for s in st.subjects],
            "trigger": None if not d.get("trigger_metric") else {
                "metric": d["trigger_metric"], "value": _num(d.get("trigger_value")), "window": d.get("trigger_window"),
                "source": d.get("trigger_source"), "captured_at": d.get("trigger_captured_at"),
                "definition_version": d.get("trigger_definition_version")},
            "overdue": st.status == STATUS_OPEN and due is not None and due < today,
            "follow_up_flagged": st.follow_up_flagged,
            "due_for_review": st.status == STATUS_DONE and review is not None and review <= today,
            "grade": None, "grade_preview": None,
        }
        graded = st.graded
        if graded:
            item["grade"] = {"grade": graded["grade"], "delta": _num(graded.get("delta")), "delta_pct": _num(graded.get("delta_pct")),
                             "after_value": _num(graded.get("after_value")), "after_window": graded.get("after_window"),
                             "reason": graded.get("note")}
        elif item["due_for_review"] and d.get("trigger_metric"):
            before = Snapshot(d["trigger_metric"], _num(d.get("trigger_value")), d.get("trigger_window"))
            after = port.snapshot_for(str(org_id), {**d, "subjects": [dict(s) for s in st.subjects]})
            r = grade_change(before, after, METRICS[d["trigger_metric"]], tolerance_pct=self._cfg.tolerance_pct)
            item["grade_preview"] = {"grade": r.grade, "before": r.before, "after": r.after, "delta": r.delta,
                                     "delta_pct": r.delta_pct, "reason": r.reason}
        return item

    # ─── meetings (write) ────────────────────────────────────────────────

    def open_meeting(self, *, org_id: UUID, week_start: date, participants: Sequence[Mapping[str, Any]] = (),
                     actor_id: UUID | None = None) -> dict[str, Any]:
        """Open the week's meeting: freeze the brief, hold the session, grade the previous decisions that are due and flag the
        overdue ones. One meeting per (org, week); a second open is a 409."""
        if self._snapshot_for_week(org_id, week_start) is not None:
            raise _err("reuniao_ja_aberta", "A reunião desta semana já foi aberta.", 409, week_start=week_start.isoformat())
        for p in participants:
            if p.get("role") not in PARTICIPANT_ROLES:
                raise invalid("participants.role", "Papel de participante fora do vocabulário.")
        metrics = self.brief_service.build(org_id=org_id, week_start=week_start)
        now = self._now()
        session = self._decisions.open_session(
            str(org_id), scope_kind=SCOPE_KIND, scope_ref=self._scope_ref(org_id), held_at=now.isoformat(), kind=SESSION_KIND,
            participants=list(participants), actor_id=str(actor_id) if actor_id else None)
        week = metrics["week"]
        self._sw.table(_SNAPSHOTS).insert({
            "org_id": str(org_id), "session_id": session["id"], "week_start": week["start"], "week_end": week["end"],
            "timezone_name": week["timezone"] or "unknown", "config_version": metrics["config"]["version"],
            "config_fingerprint": metrics["config"]["fingerprint"], "brief": metrics, "captured_at": now.isoformat(),
        }).execute()
        port = BriefMetricsPort(metrics, captured_at=now.isoformat())
        graded = self._decisions.grade_due(str(org_id), now.date(), port)
        flagged = self._decisions.flag_overdue_all(str(org_id), now.date())
        return {
            "meeting": {"id": session["id"], "week_start": week["start"], "week_end": week["end"], "held_at": now.isoformat(),
                        "config_version": metrics["config"]["version"], "config_fingerprint": metrics["config"]["fingerprint"]},
            "housekeeping": {"graded": [s.id for s in graded], "flagged_overdue": [s.id for s in flagged]},
        }

    # ─── lifecycle: close / reopen (append-only events; the state is the LATEST one) ──

    def _state(self, org_id: UUID, session_id: str) -> dict[str, Any]:
        """``aberta`` until a ``closed`` event is the latest; ``closed_at`` / ``closed_by`` come from that event."""
        rows = (self._sw.table(_EVENTS).select("id,event_type,actor_id,created_at").eq("org_id", str(org_id))
                .eq("session_id", str(session_id)).order("created_at").execute().data)
        last = rows[-1] if rows else None  # the sort is stable: simultaneous events keep their insertion order
        if last is None or last["event_type"] != "closed":
            return {"status": STATUS_OPEN_MEETING, "closed_at": None, "closed_by": None}
        return {"status": STATUS_CLOSED_MEETING, "closed_at": last["created_at"], "closed_by": last.get("actor_id")}

    def _append_event(self, org_id: UUID, session_id: str, event_type: str, actor_id: UUID | None) -> None:
        self._sw.table(_EVENTS).insert({
            "org_id": str(org_id), "session_id": str(session_id), "event_type": event_type,
            "actor_id": str(actor_id) if actor_id else None, "created_at": self._now().isoformat()}).execute()

    def _require_open(self, org_id: UUID, meeting_id: str) -> None:
        if self._state(org_id, meeting_id)["status"] == STATUS_CLOSED_MEETING:
            raise _err("reuniao_encerrada", "A reunião está encerrada. Reabra a reunião para registrar.", 409, meeting_id=str(meeting_id))

    def close_meeting(self, *, org_id: UUID, meeting_id: str, actor_id: UUID | None = None) -> dict[str, Any]:
        """Close the meeting (who + when stay in the history). New decisions / feedback are refused until it is reopened."""
        self._snapshot_for_session(org_id, meeting_id)
        if self._state(org_id, meeting_id)["status"] == STATUS_CLOSED_MEETING:
            raise _err("reuniao_ja_encerrada", "Esta reunião já foi encerrada.", 409, meeting_id=str(meeting_id))
        self._append_event(org_id, meeting_id, "closed", actor_id)
        return {"id": str(meeting_id), **self._state(org_id, meeting_id)}

    def reopen_meeting(self, *, org_id: UUID, meeting_id: str, actor_id: UUID | None = None) -> dict[str, Any]:
        """Undo a close (e.g. closed by mistake). Both events stay in the history."""
        self._snapshot_for_session(org_id, meeting_id)
        if self._state(org_id, meeting_id)["status"] != STATUS_CLOSED_MEETING:
            raise _err("reuniao_nao_encerrada", "Esta reunião não está encerrada.", 409, meeting_id=str(meeting_id))
        self._append_event(org_id, meeting_id, "reopened", actor_id)
        return {"id": str(meeting_id), **self._state(org_id, meeting_id)}

    def list_meetings(self, *, org_id: UUID, limit: int = 30) -> list[dict[str, Any]]:
        rows = (self._sw.table(_SNAPSHOTS).select("session_id,week_start,week_end,captured_at,config_version,config_fingerprint")
                .eq("org_id", str(org_id)).order("week_start", desc=True).range(0, max(1, min(limit, 100)) - 1).execute().data)
        return [{"id": r["session_id"], "week_start": str(r["week_start"])[:10], "week_end": str(r["week_end"])[:10],
                 "captured_at": r["captured_at"], "config_version": r["config_version"],
                 "config_fingerprint": r["config_fingerprint"]} for r in rows]

    def meeting(self, *, org_id: UUID, meeting_id: str) -> dict[str, Any]:
        snap = self._snapshot_for_session(org_id, meeting_id)
        port = BriefMetricsPort(snap["brief"], captured_at=snap["captured_at"])
        today = self._now().date()
        rows = self._decisions._s.tables.select("decisions", str(org_id), eq={"session_id": str(meeting_id)},
                                                order=[("created_at", False)])
        return {
            "meeting": {"id": snap["session_id"], "week_start": str(snap["week_start"])[:10], "week_end": str(snap["week_end"])[:10],
                        "captured_at": snap["captured_at"], "config_version": snap["config_version"],
                        "config_fingerprint": snap["config_fingerprint"], **self._state(org_id, str(meeting_id))},
            "decisions": [self._item(org_id, self._decisions.state(str(org_id), r["id"]), today, port) for r in rows],
            "feedback": self._feedback_latest(org_id, str(meeting_id)),
        }

    # ─── decisions ───────────────────────────────────────────────────────

    def record_decision(self, *, org_id: UUID, meeting_id: str, kind: str, reason_code: str, owner_party: str,
                        owner_role: str | None = None, property_code: str | None = None, group_id: str | None = None,
                        due_on: date | None = None, text: str | None = None, trigger_metric: str | None = None,
                        actor_id: UUID | None = None) -> dict[str, Any]:
        """Record a decision of ``meeting_id``. Subjects: the property (``imovel``) and its group (``grupo`` = ad set id) when named;
        a decision with neither is about the account (``conta``). The trigger is captured from the meeting's STORED brief."""
        snap = self._snapshot_for_session(org_id, meeting_id)
        self._require_open(org_id, meeting_id)
        if text is not None and len(text) > NOTE_MAX:
            raise invalid("text", f"O texto da decisão tem no máximo {NOTE_MAX} caracteres.")
        brief = snap["brief"]
        subjects: list[dict[str, str]] = []
        row: dict[str, Any] | None = None
        code = property_code.strip().upper() if property_code else None
        if code:
            rows = [p for p in brief["properties"] if p["property_code"] == code]
            if group_id:
                rows = [p for p in rows if p["group"]["adset_id"] == group_id]
            if len(rows) > 1:
                raise _err("grupo_obrigatorio", "O imóvel está em mais de um grupo nesta semana: informe o grupo.", 422,
                           groups=[p["group"]["adset_id"] for p in rows])
            row = rows[0] if rows else None
            subjects.append({"kind": "imovel", "ref": code})
            gid = group_id or (row["group"]["adset_id"] if row else None)
            if gid:
                subjects.append({"kind": "grupo", "ref": str(gid)})
        elif group_id:
            subjects.append({"kind": "grupo", "ref": str(group_id)})
        if not subjects:
            subjects.append({"kind": "conta", "ref": self._scope_ref(org_id)})
        trigger = self._trigger(snap, row, trigger_metric, reason_code)
        state = self._decisions.open_decision(
            str(org_id), str(meeting_id), kind=kind, subjects=subjects, reason_code=reason_code, owner_party=owner_party,
            owner_role=owner_role, due_on=due_on, reason_note=text, trigger=trigger, actor_id=str(actor_id) if actor_id else None)
        return self._item(org_id, state, self._now().date(), BriefMetricsPort(brief, captured_at=snap["captured_at"]))

    def _trigger(self, snap: Mapping[str, Any], row: Mapping[str, Any] | None, requested: str | None, reason: str) -> Snapshot | None:
        metric = requested or DEFAULT_TRIGGER_BY_REASON.get(reason)
        if metric is None:
            return None
        if metric not in METRICS:
            raise invalid("trigger_metric", "Métrica fora do vocabulário configurado.", "vocabulario_invalido")
        value = None if row is None else (row.get("metrics") or {}).get(metric)
        if value is None:
            if requested:
                raise _err("gatilho_indisponivel", "A métrica pedida não tem valor para este imóvel nesta semana.", 422,
                           metric=metric, property_code=None if row is None else row["property_code"])
            return None
        week = snap["brief"]["week"]
        return Snapshot(metric, float(value), f"week:{week['start']}..{week['end']}", "meeting_brief", str(snap["captured_at"]),
                        f"{DEFINITION_VERSION};cfg:{snap['config_fingerprint'][:12]}")

    def decision_outcome(self, *, org_id: UUID, decision_id: str, outcome: str, note: str | None = None,
                         actor_id: UUID | None = None) -> dict[str, Any]:
        if outcome not in OUTCOMES:
            raise invalid("outcome", "Resultado inválido.")
        if note is not None and len(note) > NOTE_MAX:
            raise invalid("note", f"A nota tem no máximo {NOTE_MAX} caracteres.")
        state = getattr(self._decisions, OUTCOMES[outcome])(
            str(org_id), str(decision_id), actor_id=str(actor_id) if actor_id else None, note=note)
        snap = self._snapshot_for_session(org_id, state.decision["session_id"])
        return self._item(org_id, state, self._now().date(), BriefMetricsPort(snap["brief"], captured_at=snap["captured_at"]))

    # ─── quality feedback ────────────────────────────────────────────────

    def record_feedback(self, *, org_id: UUID, meeting_id: str, property_code: str, quality: str, reason: str,
                        actor_id: UUID | None = None) -> dict[str, Any]:
        """One's verdict on the leads a property brought that week. Only for a property with >= 1 lead in the meeting's brief.
        Append-only: a repeat supersedes the previous row (``supersedes_id``), nothing is updated."""
        if quality not in QUALITY_VALUES:
            raise invalid("quality", "Qualidade fora do vocabulário (bom, misto, ruim).", "vocabulario_invalido")
        if reason not in QUALITY_REASONS:
            raise invalid("reason", "Motivo fora do vocabulário.", "vocabulario_invalido")
        snap = self._snapshot_for_session(org_id, meeting_id)
        self._require_open(org_id, meeting_id)
        code = property_code.strip().upper()
        leads = sum(p["week"]["leads"] for p in snap["brief"]["properties"] if p["property_code"] == code)
        if leads < 1:
            raise _err("sem_leads", "Só é possível avaliar a qualidade de um imóvel com ao menos 1 lead na semana.", 422,
                       property_code=code)
        previous = self._feedback_latest(org_id, str(meeting_id)).get(code)
        row = {
            "org_id": str(org_id), "session_id": str(meeting_id), "week_start": str(snap["week_start"])[:10],
            "imovel_code": code, "quality": quality, "reason": reason, "supersedes_id": previous["id"] if previous else None,
            "actor_id": str(actor_id) if actor_id else None,
        }
        self._sw.table(_FEEDBACK).insert(row).execute()
        return {k: row[k] for k in ("session_id", "week_start", "imovel_code", "quality", "reason", "supersedes_id")}

    def _feedback_latest(self, org_id: UUID, session_id: str) -> dict[str, dict[str, Any]]:
        rows = (self._sw.table(_FEEDBACK).select("id,imovel_code,quality,reason,supersedes_id,created_at")
                .eq("org_id", str(org_id)).eq("session_id", session_id).execute().data)
        superseded = {r["supersedes_id"] for r in rows if r.get("supersedes_id")}
        return {r["imovel_code"]: {"id": r["id"], "quality": r["quality"], "reason": r["reason"], "created_at": r.get("created_at")}
                for r in rows if r["id"] not in superseded}

    # ─── text exports ────────────────────────────────────────────────────

    def recap_text(self, *, org_id: UUID, meeting_id: str) -> str:
        """The "pingos nos is": the composition of every group (who is where, with what share) and the decisions of the meeting."""
        data = self.meeting(org_id=org_id, meeting_id=meeting_id)
        brief = self._snapshot_for_session(org_id, meeting_id)["brief"]
        text = render_recap(brief, data["decisions"], data["feedback"])
        state = data["meeting"]
        if state["status"] != STATUS_CLOSED_MEETING:
            return text
        return f"REUNIÃO ENCERRADA em {_br_moment(state['closed_at'])} (final)\n" + text

    def agenda_text(self, *, org_id: UUID, week_start: date) -> str:
        return render_agenda(self.brief(org_id=org_id, week_start=week_start))


# ─── text rendering (pure) ──────────────────────────────────────────────────


def _day(value: Any) -> date | None:
    return None if not value else date.fromisoformat(str(value)[:10])


def _num(value: Any) -> float | None:
    return None if value is None else float(value)


def _br_moment(iso: str | None) -> str:
    return "—" if not iso else f"{iso[8:10]}/{iso[5:7]}/{iso[:4]} {iso[11:16]}"


def _brl(cents: int | None) -> str:
    if cents is None:
        return "—"
    whole, frac = divmod(int(cents), 100)
    return f"R$ {whole:,}".replace(",", ".") + f",{frac:02d}"


def _br_date(iso: str | None) -> str:
    return "—" if not iso else f"{iso[8:10]}/{iso[5:7]}"


def _groups(brief: Mapping[str, Any]) -> list[tuple[dict[str, Any], list[dict[str, Any]]]]:
    by: dict[str | None, tuple[dict[str, Any], list[dict[str, Any]]]] = {}
    for p in brief["properties"]:
        by.setdefault(p["group"]["adset_id"], (p["group"], []))[1].append(p)
    return sorted(by.values(), key=lambda g: -sum(p["week"]["spend_cents"] for p in g[1]))


def _subjects(item: Mapping[str, Any]) -> str:
    return ", ".join(s["ref"] for s in item["subjects"] if s["kind"] == "imovel") or "conta"


def render_recap(brief: Mapping[str, Any], decisions: Sequence[Mapping[str, Any]], feedback: Mapping[str, Any]) -> str:
    w = brief["week"]
    lines = [f"PINGOS NOS IS - semana {_br_date(w['start'])} a {_br_date(w['end'])}", "", "COMPOSIÇÃO DOS GRUPOS"]
    for group, props in _groups(brief):
        name = group.get("adset_name") or group.get("adset_id") or "sem grupo"
        camp = group.get("campaign_name")
        lines.append(f"- {name}" + (f" ({camp})" if camp else ""))
        for p in sorted(props, key=lambda p: -p["week"]["spend_cents"]):
            share, days = p["group_spend_share_pct"], p["days_in_group"]
            lines.append(f"    {p['property_code']}: {_brl(p['week']['spend_cents'])} na semana"
                         + (f" ({share:g}% do grupo)" if share is not None else "")
                         + (f", {days} dias no grupo" if days is not None else ""))
    lines += ["", "DECISÕES"]
    if not decisions:
        lines.append("- nenhuma decisão registrada")
    for d in decisions:
        owner = d["owner_party"] + (f"/{d['owner_role']}" if d.get("owner_role") else "")
        lines.append(f"- {d['kind']} | {_subjects(d)} | motivo: {d['reason_code']} | responsável: {owner}"
                     f" | prazo: {_br_date(d['due_on'])}" + (f" | {d['text']}" if d.get("text") else ""))
    if feedback:
        lines += ["", "QUALIDADE DOS LEADS (One)"]
        lines += [f"- {code}: {f['quality']} ({f['reason']})" for code, f in sorted(feedback.items())]
    return "\n".join(lines) + "\n"


def render_agenda(brief: Mapping[str, Any]) -> str:
    w = brief["week"]
    lines = [f"PAUTA - semana {_br_date(w['start'])} a {_br_date(w['end'])}", "", "ALERTAS"]
    alerts = [(p, a) for p in brief["properties"] for a in p["alerts"] if a["severity"] in ("warn", "red")]
    if not alerts:
        lines.append("- nenhum alerta")
    for p, a in alerts:
        nums = ", ".join(f"{k}={v}" for k, v in a["numbers"].items())
        lines.append(f"- {p['property_code']} [{a['severity']}] {a['code']}: {nums}")
    lines += ["", "DECISÕES ANTERIORES"]
    pending = [i for i in brief["decisions"]["items"] if i["status"] == "open" or i["due_for_review"]]
    if not pending:
        lines.append("- nenhuma pendente")
    for i in pending:
        flag = " (sem acompanhamento)" if i["overdue"] else ""
        lines.append(f"- {i['kind']} | {_subjects(i)} | {i['status']} | prazo {_br_date(i['due_on'])}{flag}")
    return "\n".join(lines) + "\n"


__all__ = ["BriefMetricsPort", "DEFINITION_VERSION", "MeetingService", "OUTCOMES", "render_agenda", "render_recap"]
