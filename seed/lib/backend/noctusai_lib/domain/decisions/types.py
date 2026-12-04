"""Decisions vocabulary: the closed event set, the derived status, the grades. Kinds / reasons / parties are NOT here: the consumer declares them."""
from __future__ import annotations

EVENT_OPENED = "opened"
EVENT_MARKED_DONE = "marked_done"
EVENT_MARKED_NOT_DONE = "marked_not_done"
EVENT_CANCELLED = "cancelled"
EVENT_GRADED = "graded"
EVENT_FOLLOW_UP_OVERDUE = "follow_up_overdue"
EVENT_KINDS = (EVENT_OPENED, EVENT_MARKED_DONE, EVENT_MARKED_NOT_DONE, EVENT_CANCELLED, EVENT_GRADED, EVENT_FOLLOW_UP_OVERDUE)
#: the single outcome a decision gets (done / not done / cancelled), once
OUTCOME_EVENTS = (EVENT_MARKED_DONE, EVENT_MARKED_NOT_DONE, EVENT_CANCELLED)

STATUS_OPEN = "open"
STATUS_DONE = "done"
STATUS_NOT_DONE = "not_done"
STATUS_CANCELLED = "cancelled"
STATUS_GRADED = "graded"
STATUSES = (STATUS_OPEN, STATUS_DONE, STATUS_NOT_DONE, STATUS_CANCELLED, STATUS_GRADED)

GRADE_IMPROVED = "improved"
GRADE_WORSENED = "worsened"
GRADE_UNCHANGED = "unchanged"
GRADE_INSUFFICIENT = "insufficient_data"
GRADES = (GRADE_IMPROVED, GRADE_WORSENED, GRADE_UNCHANGED, GRADE_INSUFFICIENT)

BETTER_HIGHER = "higher"
BETTER_LOWER = "lower"
DIRECTIONS = (BETTER_HIGHER, BETTER_LOWER)
