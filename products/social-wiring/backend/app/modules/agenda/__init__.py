"""``agenda`` — Agenda (Google-Calendar-shaped events) + Tarefas (Google-Tasks-shaped tasks), 2-way Google sync.

Project one-agentic-ops, frente ``agenda``. The platform is the source of truth (Vista has no agenda write API);
the org's Google account AND each user's own Google account mirror it both ways.

- schema: migration ``agenda_tarefas`` (calendars, events + RRULE/EXDATE/overrides, guests/RSVP, lists, tasks,
  append-only intent log ``agenda_eventos``, Google connections/mirrors/mapping, push outbox, ``agenda_aplicar``);
- domain: :mod:`.service` (one intent = one transaction; task ⇄ event link), :mod:`.recorrencia`;
- Google: seed ``noctusai_lib.integrations.google_calendar`` sync surface (Protocol + Fake + Real),
  :mod:`.google_sync`, :mod:`.conexoes`;
- reminders: :mod:`.lembretes` → ``NotificationScheduler`` seam (dispatcher = a parallel slice);
- HTTP: :mod:`.router` (``/api/agenda``); jobs: :mod:`.scheduler`.

Scoped improvement: the agenda domain is product-agnostic — lift it to a seed organ when a second active
product needs a calendar (recurrence rule N=2).
"""
from __future__ import annotations

from typing import Any


def register() -> Any:
    from app.main import ModuleRegistration
    from app.modules.agenda.router import router
    from app.modules.agenda.scheduler import configure as _configure_scheduler

    _configure_scheduler()
    return ModuleRegistration(routers=[router], standard_routers=())


__all__ = ["register"]
