"""Delivering the outbox (`portal_notices`): the client's app only ever writes a row, this runs in the STAFF's app.

Each channel is delivered and recorded on its own. A channel raises `NoticeUndeliverable(code)` when trying again cannot
help (nobody to tell, the line is not connected): the row becomes `falhou` with that code at once. Any other error is
retried with a growing wait, at most `MAX_ATTEMPTS` times. What is recorded is a code or an exception's class name, never
its text. A run takes a notice with a compare-and-set, so two workers never deliver the same one; a run that dies midway
is picked up again after `_LEASE` (a notice can therefore arrive twice, never not at all).
"""
from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any, Callable, Mapping, Optional

from .store import PortalConflict, PortalStore, update

logger = logging.getLogger(__name__)

PENDENTE, ENVIADO, FALHOU = "pendente", "enviado", "falhou"
MAX_ATTEMPTS = 5
_LEASE = timedelta(minutes=5)
_BATCH = 50
#: `(notice row) -> None`; returning means delivered
Channel = Callable[[Mapping[str, Any]], None]


class NoticeUndeliverable(Exception):
    """This notice cannot reach anybody through this channel, now or on a retry."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def deliver_notices(store: PortalStore, *, bell: Channel, whatsapp: Channel, clock: Callable[[], Any]) -> dict[str, int]:
    """One sweep over what is due; returns how many channel deliveries ended `enviado` / `falhou` / `pendente` (to retry)."""
    done = {ENVIADO: 0, FALHOU: 0, PENDENTE: 0}
    for row in store.due_notices(clock().isoformat(), _BATCH):
        now, attempt = clock(), int(row["attempts"]) + 1
        mine = {"org_id": str(row["org_id"]), "id": str(row["id"])}
        try:
            store.apply([update("portal_notices", {**mine, "attempts": row["attempts"]},
                                {"attempts": attempt, "next_attempt_at": (now + _LEASE).isoformat()})])
        except PortalConflict:  # another worker has it, or the client was erased
            continue
        result: dict[str, Any] = {}
        reasons: list[str] = []
        for name, channel in (("bell", bell), ("whatsapp", whatsapp)):
            if row[f"{name}_status"] != PENDENTE:
                continue
            status, reason = _try(name, channel, row, attempt)
            result[f"{name}_status"] = status
            done[status] += 1
            if reason:
                reasons.append(f"{name}:{reason}")
        # a reason already recorded by a channel that gave up on an earlier attempt stays
        kept = [r for r in str(row.get("reason") or "").split(";") if r and r.split(":")[0] not in {x.split(":")[0] for x in reasons}
                and row.get(f"{r.split(':')[0]}_status") == FALHOU]
        try:
            store.apply([update("portal_notices", {**mine, "attempts": attempt}, {
                **result, "reason": ";".join([*kept, *reasons]) or None, "next_attempt_at": (now + timedelta(minutes=2 ** attempt)).isoformat()})])
        except PortalConflict:
            logger.info("portal notice %s was erased while it was being delivered", mine["id"])
    return done


def _try(name: str, channel: Channel, row: Mapping[str, Any], attempt: int) -> tuple[str, Optional[str]]:
    try:
        channel(row)
        return ENVIADO, None
    except NoticeUndeliverable as exc:
        logger.warning("portal notice %s kind=%s: %s not delivered (%s)", row["id"], row["kind"], name, exc.code)
        return FALHOU, exc.code
    except Exception as exc:  # noqa: BLE001 -- one channel failing never stops the other, or the next notice; it is recorded on the row
        last = attempt >= MAX_ATTEMPTS
        # the class only: a transport error can carry a phone number or an address in its text
        (logger.error if last else logger.warning)("portal notice %s kind=%s: %s failed on attempt %d (%s)", row["id"], row["kind"], name, attempt, type(exc).__name__)
        return (FALHOU if last else PENDENTE), type(exc).__name__


__all__ = ["Channel", "MAX_ATTEMPTS", "NoticeUndeliverable", "deliver_notices"]
