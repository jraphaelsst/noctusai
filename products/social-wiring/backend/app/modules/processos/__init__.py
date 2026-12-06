"""`processos` -- the processo_venda aggregate of the ONE sales processes (SPEC D1-D37) behind `/api/assistant/processos`.

The assistant BFF (hop 1: platform `noc_` token, hop 2: signed user assertion) drives it; SW owns the aggregate: stream
`processo_venda/<id>` on the seed event store, the real-estate pack (`noctusai_lib.domain.real_estate.processo_venda`) as DATA,
`record_access` for who sees a case, `read_cursor` for "não visto", and the OWNER-ONLY financeiro. Contract:
`products/social-wiring/projects/processos-venda-CONTRACT.md`. Seam contract: `app/main.py` iterates `MODULES`: :func:`register`.
"""
from __future__ import annotations

from typing import Any


def register() -> Any:
    """Return this module's :class:`~app.main.ModuleRegistration` (also schedules the notice outbox consumer)."""
    from app.main import ModuleRegistration
    from app.modules.processos.router import router
    from app.modules.processos.scheduler import configure as _configure_scheduler

    _configure_scheduler()
    return ModuleRegistration(routers=[router])
