"""Behaviour probes of the agent-inbox organ's guards (see `_organ_common.guards`)."""
from __future__ import annotations

from noctusai_lib.domain._organ_common.guards import OrganGuardProbe

from .sql import (
    CK_EVENTS_PAYLOAD, CK_INBOX_EVENTS_REFUSED, CK_LOG_EVENT, CK_LOG_RATING, CK_RUNS_OUTCOME_SHAPE, CK_RUNS_SEND_SHAPE, CK_TIMERS_PAYLOAD, LOG_ERASE_COLUMNS_FN, LOG_GUARD_FN, LOG_GUARD_MESSAGE, UQ_APPROVALS_RUN,
    UQ_EVENTS_SOURCE, UQ_INBOXES_KEY, UQ_RUNS_GENERATION, UQ_RUNS_IDEM, UQ_RUNS_LIVE, UQ_TIMERS_ACTIVE, log_erase_guc,
)


def agent_inbox_guard_probes(schema: str, *, prefix: str = "ain_") -> tuple[OrganGuardProbe, ...]:
    p = prefix
    inboxes, events, runs, approvals = (f"{schema}.{p}{n}" for n in ("inboxes", "inbox_events", "runs", "approvals"))
    log = f"{schema}.{p}events"
    timers = f"{schema}.{p}timers"
    guc = log_erase_guc(p)
    declare = "v_inbox uuid := gen_random_uuid(); v_run uuid := gen_random_uuid();"

    def inbox(agent: str = "watch", subject: str = "s1") -> str:
        return f"INSERT INTO {inboxes} (id, org_id, agent_key, subject_key) VALUES (v_inbox, v_org, '{agent}', '{subject}');"

    def event(source_id: str = "e1", kind: str = "message", status: str = "pending", refused: str = "NULL", source: str = "src") -> str:
        return (f"INSERT INTO {events} (org_id, inbox_id, agent_key, subject_key, kind, source, source_id, status, refused_reason) "
                f"VALUES (v_org, v_inbox, 'watch', 's1', '{kind}', '{source}', '{source_id}', '{status}', {refused});")

    def run(generation: int = 1, status: str = "running", outcome: str = "NULL", reason: str = "NULL", draft: str = "NULL",
            idem: str = "NULL") -> str:
        out = "NULL" if outcome == "NULL" else f"'{outcome}'"
        return (f"INSERT INTO {runs} (org_id, inbox_id, agent_key, subject_key, generation, worker_id, status, outcome, reason, draft, "
                f"idem_key, lease_expires_at) VALUES (v_org, v_inbox, 'watch', 's1', {generation}, 'w', '{status}', {out}, {reason}, "
                f"{draft}, {idem}, now());")

    def approval(run_expr: str = "v_run") -> str:
        return (f"INSERT INTO {approvals} (org_id, inbox_id, run_id, agent_key, subject_key, expires_at) "
                f"VALUES (v_org, v_inbox, {run_expr}, 'watch', 's1', now());")

    def timer() -> str:
        return (f"INSERT INTO {timers} (org_id, inbox_id, agent_key, subject_key, label, due_at) "
                f"VALUES (v_org, v_inbox, 'watch', 's1', 'remind', '2030-01-01T00:00:00Z');")

    def log_row(event_name: str = "run_started", rating: str = "NULL") -> str:
        return f"INSERT INTO {log} (org_id, event, rating) VALUES (v_org, '{event_name}', {rating});"

    return (
        OrganGuardProbe(
            guard_name=UQ_INBOXES_KEY.format(p=p), kind="unique", requires=(f"{p}inboxes",), declare=declare,
            body=inbox() + "\n" + inbox().replace("v_inbox, v_org", "gen_random_uuid(), v_org"),
            permitted="two inboxes for the same (org, agent, subject)",
            rationale="An inbox is one (org, agent, subject): two of them would give one subject two concurrent runs.",
        ),
        OrganGuardProbe(
            guard_name=UQ_EVENTS_SOURCE.format(p=p), kind="unique", requires=(f"{p}inboxes", f"{p}inbox_events"), declare=declare,
            body=inbox() + "\n" + event() + "\n" + event(),
            permitted="the same source event stored twice",
            rationale="The inbox is idempotent on (agent, source, source_id): a redelivery must never become a second run.",
        ),
        OrganGuardProbe(
            guard_name=UQ_RUNS_LIVE.format(p=p), kind="unique", requires=(f"{p}inboxes", f"{p}runs"), declare=declare,
            body=inbox() + "\n" + run(1) + "\n" + run(2),
            permitted="two live runs on one inbox",
            rationale="At most one live run per inbox: the structural form of 'one agent turn at a time per subject'.",
        ),
        OrganGuardProbe(
            guard_name=UQ_RUNS_GENERATION.format(p=p), kind="unique", requires=(f"{p}inboxes", f"{p}runs"), declare=declare,
            body=inbox() + "\n" + run(1, status="failed", outcome="failed", reason="'x'") + "\n" + run(1, status="failed", outcome="failed", reason="'y'"),
            permitted="a fencing generation used twice",
            rationale="A generation names exactly one claim; reusing it would let a stale worker pass the fence.",
        ),
        OrganGuardProbe(
            guard_name=UQ_RUNS_IDEM.format(p=p), kind="unique", requires=(f"{p}inboxes", f"{p}runs"), declare=declare,
            body=(inbox() + "\n"
                  + run(1, status="finished", outcome="send", reason="'x'", draft="'{}'::jsonb", idem="'k'") + "\n"
                  + run(2, status="finished", outcome="send", reason="'y'", draft="'{}'::jsonb", idem="'k'")),
            permitted="two runs sharing one send idempotency key",
            rationale="One idempotency key names one send; two runs with the same key would be the same message sent twice.",
        ),
        OrganGuardProbe(
            guard_name=UQ_APPROVALS_RUN.format(p=p), kind="unique", requires=(f"{p}approvals",), declare=declare,
            body=approval() + "\n" + approval(),
            permitted="two pending approvals for one run",
            rationale="A run asks for approval once; a second request would split the decision of one draft.",
        ),
        OrganGuardProbe(
            guard_name=UQ_TIMERS_ACTIVE.format(p=p), kind="unique", requires=(f"{p}timers",), declare=declare,
            body=timer() + "\n" + timer(),
            permitted="the same active timer (inbox, label, due time) stored twice",
            rationale="Setting a reminder twice is one reminder: a duplicate would wake the agent twice for one intent.",
        ),
        OrganGuardProbe(
            guard_name=CK_INBOX_EVENTS_REFUSED.format(p=p), kind="check", requires=(f"{p}inboxes", f"{p}inbox_events"), declare=declare,
            body=inbox() + "\n" + event(status="refused"),
            permitted="a refused event with no reason",
            rationale="A refusal nobody can explain is noise: the stored reason is what makes the stop visible.",
        ),
        OrganGuardProbe(
            guard_name=CK_EVENTS_PAYLOAD.format(p=p), kind="check", requires=(f"{p}inboxes", f"{p}inbox_events"), declare=declare,
            body=inbox() + "\n" + event().replace("refused_reason)", "refused_reason, payload)").replace(
                "NULL);", "NULL, jsonb_build_object('b', repeat('x', 1000000)));"),
            permitted="an event whose payload is far beyond the size limit",
            rationale="The size limit is enforced by the table too, so no writer can park an unbounded blob in the inbox.",
        ),
        OrganGuardProbe(
            guard_name=CK_TIMERS_PAYLOAD.format(p=p), kind="check", requires=(f"{p}inboxes", f"{p}timers"), declare=declare,
            body=inbox() + "\n" + timer().replace("due_at)", "due_at, payload)").replace(
                "'2030-01-01T00:00:00Z');", "'2030-01-01T00:00:00Z', jsonb_build_object('b', repeat('x', 1000000)));"),
            permitted="a timer whose payload is far beyond the size limit",
            rationale="A timer's payload is copied into an event when it fires: it is bounded like the event's.",
        ),
        OrganGuardProbe(
            guard_name=CK_RUNS_OUTCOME_SHAPE.format(p=p), kind="check", requires=(f"{p}inboxes", f"{p}runs"), declare=declare,
            body=inbox() + "\n" + run(1, status="finished", outcome="quiet"),
            permitted="a finished run with no reason",
            rationale="Every finished run records exactly one outcome AND why; a bare outcome cannot be audited.",
        ),
        OrganGuardProbe(
            guard_name=CK_RUNS_SEND_SHAPE.format(p=p), kind="check", requires=(f"{p}inboxes", f"{p}runs"), declare=declare,
            body=inbox() + "\n" + run(1, status="finished", outcome="send", reason="'x'"),
            permitted="a send with no draft and no idempotency key",
            rationale="A send without its key could be repeated; without its draft there is nothing to deliver.",
        ),
        OrganGuardProbe(
            guard_name=CK_LOG_EVENT.format(p=p), kind="check", requires=(f"{p}events",), declare=declare,
            body=log_row("noc_bogus"),
            permitted="a lifecycle event of an unknown kind",
            rationale="The lifecycle vocabulary is closed: a measure over `event` must never meet a value it does not know.",
        ),
        OrganGuardProbe(
            guard_name=CK_LOG_RATING.format(p=p), kind="check", requires=(f"{p}events",), declare=declare,
            body=log_row("run_feedback", "'meh'"),
            permitted="a run feedback with a rating outside useful / not_useful / edited",
            rationale="Feedback is what lets the pilots be judged: a rating outside the closed set cannot be counted.",
        ),
        OrganGuardProbe(
            guard_name=LOG_GUARD_FN.format(p=p), kind="trigger", variant="update", requires=(f"{p}events",), declare=declare,
            fragment=LOG_GUARD_MESSAGE.format(p=p),
            body=log_row() + f"\nUPDATE {log} SET reason = 'x' WHERE org_id = v_org;",
            permitted="an UPDATE of an agent-inbox lifecycle event",
            rationale="The log is the audit trail of what an always-on agent did and why: appended, never rewritten.",
        ),
        OrganGuardProbe(
            guard_name=LOG_GUARD_FN.format(p=p), kind="trigger", variant="delete", requires=(f"{p}events",), declare=declare,
            fragment=LOG_GUARD_MESSAGE.format(p=p),
            body=log_row() + f"\nDELETE FROM {log} WHERE org_id = v_org;",
            permitted="a DELETE of an agent-inbox lifecycle event",
            rationale="An erased event rewrites history (why an agent sent or stayed quiet): events are never deleted.",
        ),
        OrganGuardProbe(
            guard_name=LOG_ERASE_COLUMNS_FN.format(p=p), kind="trigger", requires=(f"{p}events",), declare=declare,
            fragment=LOG_GUARD_MESSAGE.format(p=p),
            body=(log_row() + f"\nPERFORM set_config('{guc}', 'on', true);"
                  + f"\nUPDATE {log} SET event = 'run_quiet' WHERE org_id = v_org;"),
            permitted="an UPDATE of what a lifecycle event says happened, even with the erasure flag on",
            rationale="The erasure path may empty the personal columns of the log (subject, reason, detail) and nothing else: the event, its actor and its date stay.",
        ),
    )


__all__ = ["agent_inbox_guard_probes"]
