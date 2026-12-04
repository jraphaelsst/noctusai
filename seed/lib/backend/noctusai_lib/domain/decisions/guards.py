"""Behaviour probes of the decisions organ's guards (see `_organ_common.guards`)."""
from __future__ import annotations

from noctusai_lib.domain._organ_common.guards import OrganGuardProbe

from .sql import (
    CK_EVENTS_GRADE, CK_EVENTS_KIND, CK_REVIEW, CK_TRIGGER, DECISIONS_TABLES, GUARD_FN, GUARD_MESSAGE, UQ_GRADED, UQ_OPENED,
    UQ_OUTCOME, UQ_OVERDUE, UQ_SUBJECTS,
)


def decisions_guard_probes(schema: str, *, prefix: str = "dec_") -> tuple[OrganGuardProbe, ...]:
    p = prefix
    t = {name: f"{schema}.{p}{name}" for name in DECISIONS_TABLES}
    declare = "v_sess uuid := gen_random_uuid(); v_dec uuid := gen_random_uuid();"

    session = (f"INSERT INTO {t['sessions']} (id, org_id, scope_kind, scope_ref, held_at, kind) "
               "VALUES (v_sess, v_org, 'scope', 'ref', now(), 'weekly');")

    def decision(extra_cols: str = "", extra_vals: str = "") -> str:
        return (f"INSERT INTO {t['decisions']} (id, org_id, session_id, kind, reason_code, owner_party{extra_cols}) "
                f"VALUES (v_dec, v_org, v_sess, 'k', 'r', 'o'{extra_vals});")

    def event(name: str, cols: str = "", vals: str = "") -> str:
        return f"INSERT INTO {t['events']} (org_id, decision_id, event{cols}) VALUES (v_org, v_dec, '{name}'{vals});"

    base = session + "\n" + decision()
    rows = {
        "sessions": session,
        "participants": session + f"\nINSERT INTO {t['participants']} (org_id, session_id, role) VALUES (v_org, v_sess, 'analyst');",
        "decisions": base,
        "subjects": base + f"\nINSERT INTO {t['subjects']} (org_id, decision_id, subject_kind, subject_ref) VALUES (v_org, v_dec, 'a', 'b');",
        "events": base + "\n" + event("opened"),
    }
    requires = {"sessions": ("sessions",), "participants": ("participants",), "decisions": ("decisions",), "subjects": ("subjects",),
                "events": ("events",)}

    probes = [
        OrganGuardProbe(
            guard_name=UQ_SUBJECTS.format(p=p), kind="unique", requires=(f"{p}subjects",), declare=declare,
            body=base + f"\nINSERT INTO {t['subjects']} (org_id, decision_id, subject_kind, subject_ref) VALUES (v_org, v_dec, 'a', 'b'), (v_org, v_dec, 'a', 'b');",
            permitted="the same subject twice on one decision",
            rationale="A decision is about each subject once: a duplicate would double-count it in every per-subject measure.",
        ),
        OrganGuardProbe(
            guard_name=UQ_OPENED.format(p=p), kind="unique", requires=(f"{p}events",), declare=declare,
            body=base + "\n" + event("opened") + "\n" + event("opened"),
            permitted="a decision opened twice",
            rationale="A decision is born once: a second `opened` would make its start ambiguous.",
        ),
        OrganGuardProbe(
            guard_name=UQ_OUTCOME.format(p=p), kind="unique", requires=(f"{p}events",), declare=declare,
            body=base + "\n" + event("marked_done") + "\n" + event("marked_not_done"),
            permitted="two outcomes on one decision",
            rationale="A decision is done, not done or cancelled -- once: contradictory outcomes would corrupt the follow-up rate.",
        ),
        OrganGuardProbe(
            guard_name=UQ_GRADED.format(p=p), kind="unique", requires=(f"{p}events",), declare=declare,
            body=base + "\n" + event("graded", ", grade", ", 'improved'") + "\n" + event("graded", ", grade", ", 'worsened'"),
            permitted="a decision graded twice",
            rationale="A decision has one grade: two would let the same intervention be scored both ways.",
        ),
        OrganGuardProbe(
            guard_name=UQ_OVERDUE.format(p=p), kind="unique", requires=(f"{p}events",), declare=declare,
            body=base + "\n" + event("follow_up_overdue") + "\n" + event("follow_up_overdue"),
            permitted="the overdue flag recorded twice",
            rationale="The overdue flag is raised once: repeats would inflate the 'never followed up' measure.",
        ),
        OrganGuardProbe(
            guard_name=CK_EVENTS_KIND.format(p=p), kind="check", requires=(f"{p}events",), declare=declare,
            body=base + "\n" + event("noc_bogus"),
            permitted="an event of an unknown kind",
            rationale="The event vocabulary is closed: a measure over `event` must never meet a value it does not know.",
        ),
        OrganGuardProbe(
            guard_name=CK_EVENTS_GRADE.format(p=p), kind="check", requires=(f"{p}events",), declare=declare,
            body=base + "\n" + event("graded", ", grade", ", 'bogus'"),
            permitted="a graded event with a grade outside the closed set",
            rationale="Grades are an enum so improvement rates can be counted; `grade` is set exactly when the event is `graded`.",
        ),
        OrganGuardProbe(
            guard_name=CK_TRIGGER.format(p=p), kind="check", requires=(f"{p}decisions",), declare=declare,
            body=session + "\n" + decision(", trigger_metric", ", 'cpl'"),
            permitted="a trigger metric without its value and capture time",
            rationale="A trigger is stored as seen: a metric with no value or no capture date cannot be graded or audited.",
        ),
        OrganGuardProbe(
            guard_name=CK_REVIEW.format(p=p), kind="check", requires=(f"{p}decisions",), declare=declare,
            body=session + "\n" + decision(", review_after_days", ", 0"),
            permitted="a review delay below one day",
            rationale="A review is scheduled for the future: zero or negative days is a bug in the host's configuration.",
        ),
    ]
    for name in DECISIONS_TABLES:
        fn = GUARD_FN.format(p=p, t=name)
        msg = GUARD_MESSAGE.format(p=p, t=name)
        for variant, stmt in (("update", f"UPDATE {t[name]} SET created_at = now() WHERE org_id = v_org;"),
                              ("delete", f"DELETE FROM {t[name]} WHERE org_id = v_org;")):
            probes.append(OrganGuardProbe(
                guard_name=fn, kind="trigger", variant=variant, requires=requires[name], declare=declare, fragment=msg,
                body=rows[name] + "\n" + stmt,
                permitted=f"a {variant.upper()} of a decisions row ({name})",
                rationale="Sessions, decisions and their events are the audit trail of what was decided and what became of it: appended, never rewritten.",
            ))
    return tuple(probes)


__all__ = ["decisions_guard_probes"]
