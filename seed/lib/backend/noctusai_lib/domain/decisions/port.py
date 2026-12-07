"""The after-snapshot port: how the host tells the organ what a decision's metric looks like NOW. The seed never reads a metrics source."""
from __future__ import annotations

from typing import Callable, Mapping, Optional, Protocol, Union, runtime_checkable

from .grading import Snapshot


@runtime_checkable
class AfterSnapshotPort(Protocol):
    """`snapshot_for(org_id, decision)` -> the current `Snapshot` of the decision's trigger metric, or None when unavailable.

    `decision` is the decision row (kind, `trigger_metric`, `trigger_window`, `review_on`, ...) plus its `subjects`."""

    def snapshot_for(self, org_id: str, decision: Mapping) -> Optional[Snapshot]: ...


class FakeAfterSnapshotPort:
    """In-memory port: answers from `{decision_id: Snapshot}` or a callable `(org_id, decision) -> Snapshot | None`."""

    def __init__(self, answers: Union[Mapping[str, Snapshot], Callable[[str, Mapping], Optional[Snapshot]], None] = None) -> None:
        self._answers = answers or {}
        self.calls: list[str] = []

    def snapshot_for(self, org_id: str, decision: Mapping) -> Optional[Snapshot]:
        self.calls.append(str(decision["id"]))
        if callable(self._answers):
            return self._answers(org_id, decision)
        return self._answers.get(str(decision["id"]))


__all__ = ["AfterSnapshotPort", "FakeAfterSnapshotPort"]
