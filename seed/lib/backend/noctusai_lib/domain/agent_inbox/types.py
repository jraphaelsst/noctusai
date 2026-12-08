"""Agent-inbox vocabulary: closed sets (mirrored by CHECK constraints), lifecycle event names and the send idempotency key."""
from __future__ import annotations

KIND_MESSAGE, KIND_TIMER, KIND_ALERT, KIND_APPROVAL = "message", "timer", "alert", "approval"
EVENT_KINDS = (KIND_MESSAGE, KIND_TIMER, KIND_ALERT, KIND_APPROVAL)

EV_PENDING, EV_CLAIMED, EV_DONE, EV_DEAD, EV_REFUSED = "pending", "claimed", "done", "dead", "refused"
#: an event that had not been settled when its subject asked to be erased: terminal, never claimable, never requeueable
EV_ERASED = "erased"
INBOX_EVENT_STATUSES = (EV_PENDING, EV_CLAIMED, EV_DONE, EV_DEAD, EV_REFUSED, EV_ERASED)

#: personal-data erasure (only when the person asks; there is no time-based deletion): the stand-in for an erased subject key
#: (random per inbox, never derived from the subject, so it cannot be reversed; no caller may use the prefix) and the closed
#: set of system reasons the lifecycle log keeps (every other reason is free text and is dropped for an erased subject)
ERASED_PREFIX = "erased:"
ERASURE_DEFAULT_REASON = "data_subject_request"
KEPT_LOG_REASONS = (
    "attempts_exhausted", "event_too_old", "switch_off", "run_did_not_finish", "lease_expired", "hop_limit", "daily_run_cap", "expired",
    "send_too_old",
)
#: system failure codes that carry only an exception class name (`handler_error:ValueError`): kept like the closed set above
KEPT_REASON_PATTERN = "^(handler_error|finish_error|claim_error):[A-Za-z0-9_]+$"

RUN_RUNNING, RUN_FINISHED, RUN_FAILED, RUN_EXPIRED = "running", "finished", "failed", "expired"
RUN_STATUSES = (RUN_RUNNING, RUN_FINISHED, RUN_FAILED, RUN_EXPIRED)

OUTCOME_SEND, OUTCOME_QUIET, OUTCOME_NEEDS_APPROVAL, OUTCOME_FAILED = "send", "quiet", "needs_approval", "failed"
OUTCOMES = (OUTCOME_SEND, OUTCOME_QUIET, OUTCOME_NEEDS_APPROVAL, OUTCOME_FAILED)
#: what a finishing run may record (a failed run goes through `fail`)
FINISH_OUTCOMES = (OUTCOME_SEND, OUTCOME_QUIET, OUTCOME_NEEDS_APPROVAL)

SEND_QUIET, SEND_APPROVAL, SEND_AUTO = "quiet", "approval", "auto"
#: what an agent may do at the end of a run: quiet = nothing but stay quiet; approval = send only what an approved decision released; auto = send
SEND_MODES = (SEND_QUIET, SEND_APPROVAL, SEND_AUTO)

#: kinds and sources only the organ itself writes (a due timer, a decision): `receive` refuses them from any caller
RESERVED_KINDS = ("timer", "approval")
RESERVED_SOURCES = ("timer", "approval")

TIMER_ACTIVE, TIMER_FIRED, TIMER_CANCELLED = "active", "fired", "cancelled"
TIMER_STATUSES = (TIMER_ACTIVE, TIMER_FIRED, TIMER_CANCELLED)

APPROVAL_PENDING, APPROVAL_DECIDED, APPROVAL_EXPIRED = "pending", "decided", "expired"
APPROVAL_STATUSES = (APPROVAL_PENDING, APPROVAL_DECIDED, APPROVAL_EXPIRED)
DECISION_APPROVED, DECISION_REJECTED = "approved", "rejected"
DECISIONS = (DECISION_APPROVED, DECISION_REJECTED)

#: the immutable, intent-named lifecycle log (`ain_events`)
LC_EVENT_RECEIVED = "event_received"
LC_EVENT_REFUSED = "event_refused"
LC_EVENT_DEAD = "event_dead"
LC_EVENTS_RELEASED = "events_released"
LC_RUN_STARTED = "run_started"
LC_RUN_SENT = "run_sent"
LC_RUN_QUIET = "run_quiet"
LC_RUN_NEEDS_APPROVAL = "run_needs_approval"
LC_RUN_FAILED = "run_failed"
LC_RUN_EXPIRED = "run_expired"
LC_SEND_ENQUEUED = "send_enqueued"
LC_TIMER_SET = "timer_set"
LC_TIMER_CANCELLED = "timer_cancelled"
LC_TIMER_FIRED = "timer_fired"
LC_APPROVAL_REQUESTED = "approval_requested"
LC_APPROVAL_DECIDED = "approval_decided"
LC_APPROVAL_EXPIRED = "approval_expired"
LC_APPROVAL_LATE_IGNORED = "approval_late_ignored"
LC_SWITCH_CHANGED = "switch_changed"
LC_DAILY_CAP_REACHED = "daily_cap_reached"
LC_EVENT_REQUEUED = "event_requeued"
LC_RUN_FEEDBACK = "run_feedback"
LC_SEND_EXPIRED = "send_expired"
LC_SUBJECT_ERASED = "subject_erased"
LC_SEND_RESOLVED = "send_resolved"
LC_EVENT_DROPPED_ERASED = "event_dropped_erased"  # a redelivery of an erased source id was not stored: counted per agent, naming no one
#: what the `source` of an event looks like: a short code (it stays on the kept rows and in the log), never a name or a number
SOURCE_PATTERN = "^[a-z][a-z0-9_.-]{0,39}$"
TOMBSTONE_PEPPER_MIN = 16
LIFECYCLE_EVENTS = (
    LC_EVENT_RECEIVED, LC_EVENT_REFUSED, LC_EVENT_DEAD, LC_EVENTS_RELEASED, LC_RUN_STARTED, LC_RUN_SENT, LC_RUN_QUIET,
    LC_RUN_NEEDS_APPROVAL, LC_RUN_FAILED, LC_RUN_EXPIRED, LC_SEND_ENQUEUED, LC_TIMER_SET, LC_TIMER_CANCELLED, LC_TIMER_FIRED,
    LC_APPROVAL_REQUESTED, LC_APPROVAL_DECIDED, LC_APPROVAL_EXPIRED, LC_APPROVAL_LATE_IGNORED, LC_SWITCH_CHANGED,
    LC_DAILY_CAP_REACHED, LC_EVENT_REQUEUED, LC_RUN_FEEDBACK, LC_SEND_EXPIRED, LC_SUBJECT_ERASED, LC_SEND_RESOLVED, LC_EVENT_DROPPED_ERASED,
)

#: how useful a run's outcome was, as judged by a person afterwards (also for `quiet`: "you should have told me")
RATING_USEFUL, RATING_NOT_USEFUL, RATING_EDITED = "useful", "not_useful", "edited"
RATINGS = (RATING_USEFUL, RATING_NOT_USEFUL, RATING_EDITED)

#: the approvals-organ subject every needs_approval run is filed under (`subject_id` = the pending approval id, versao 1)
APPROVAL_SUBJECT_KIND = "agent_inbox"


def send_idem_key(run_id: str) -> str:
    """The outbox idempotency key of a run's send: derived from the run, so finishing the same run twice sends once."""
    return f"ain:{run_id}"


def timer_source_id(timer_id: str, due_at_utc_iso: str) -> str:
    """`timer_id@due_time` -- the dedupe key of the inbox event a due timer becomes."""
    return f"{timer_id}@{due_at_utc_iso}"
