"""Decisions -- a generic meeting / decision ledger: sessions, decisions with a reason, owner and due date, follow-up and a grade.
An L0 seed organ (no UI, no router: the host exposes endpoints). Nothing here knows what a decision is about: kinds, reasons,
parties and metrics are the HOST's vocabulary (`DecisionsConfig`); subjects are `(subject_kind, subject_ref)`.

A session is a meeting (scope kind+ref, when, participants by ROLE only). A decision belongs to a session, is about one or more
subjects, carries a reason code, an owner party, a due date, a review date and the trigger metric AS SEEN when it was made
(stored, never recomputed). Everything that happens to it is an immutable intent-named event in `dec_events` (`opened` /
`marked_done` / `marked_not_done` / `cancelled` / `graded` / `follow_up_overdue`) written atomically by the `dec_record` RPC; the
status is a projection of those events. `grade_change` is a pure function: trigger snapshot vs the after-snapshot the host supplies
through an `AfterSnapshotPort` -> improved / worsened / unchanged / insufficient_data, with the numbers.

    cfg = DecisionsConfig(schema="social_wiring", kinds=("keep", "swap"), reasons=("cost", "sold"), parties=("agency", "client"),
                          metrics={"cpl": "lower"})
    sql = decisions_migration(cfg, "social_wiring")                  # -> migrations/0NN_decisions.sql (noctus.dev.render_organ_migration)
    svc = DecisionService(build_decisions_store(cfg, supabase_client=admin_client), cfg)
    session = svc.open_session(org, scope_kind="ad_account", scope_ref="act_1", held_at=now, kind="weekly",
                               participants=[{"role": "analyst", "party": "agency"}])
    d = svc.open_decision(org, session["id"], kind="swap", subjects=[{"kind": "item", "ref": "X1"}], reason_code="cost",
                          owner_party="agency", due_on="2026-12-10", trigger=Snapshot("cpl", 42.0, "7d", "ads_api", "2026-12-03T10:00:00Z"))
    svc.mark_done(org, d.id); svc.due_for_review(org, today); svc.grade_due(org, today, my_port)
"""
from .config import DecisionsConfig
from .errors import AlreadyGraded, DecisionError, DecisionNotFound, NotDone, NotOpen
from .grading import GradeResult, Snapshot, grade_change
from .guards import decisions_guard_probes
from .port import AfterSnapshotPort, FakeAfterSnapshotPort
from .service import DecisionService, DecisionState, project_status
from .sql import APPEND_ONLY_TABLES, DECISIONS_MIGRATION_HEADER, DECISIONS_TABLES, decisions_migration
from .store import (
    DecisionLedger,
    DecisionStore,
    FakeDecisionLedger,
    SupabaseDecisionLedger,
    build_decisions_store,
    table_specs,
)
from .types import EVENT_KINDS, GRADES, OUTCOME_EVENTS, STATUSES

__all__ = [
    "APPEND_ONLY_TABLES", "AfterSnapshotPort", "AlreadyGraded", "DECISIONS_MIGRATION_HEADER", "DECISIONS_TABLES", "DecisionError",
    "DecisionLedger", "DecisionNotFound", "DecisionService", "DecisionState", "DecisionStore", "DecisionsConfig", "EVENT_KINDS",
    "FakeAfterSnapshotPort", "FakeDecisionLedger", "GRADES", "GradeResult", "NotDone", "NotOpen", "OUTCOME_EVENTS", "STATUSES", "Snapshot",
    "SupabaseDecisionLedger", "build_decisions_store", "decisions_guard_probes", "decisions_migration", "grade_change", "project_status",
    "table_specs",
]
