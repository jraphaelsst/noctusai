"""`pre_venda` -- lead-to-proposal cases (screen label "Atendimentos") behind `/api/assistant/pre-venda`.

A case is a stream `pre_venda_caso/<id>` on the seed event store (the truth); `pre_venda_casos` / `pre_venda_leads` are sync projections; text
bodies live in `pre_venda_dossie`; the behaviour that is DATA (scripts, deadlines, reasons, intake switch) lives in the append-only
`pre_venda_config`. Ships OFF: no configuration row means off. Contract: `products/social-wiring/projects/pre-venda-CONTRACT.md`.
Seam contract: `app/main.py` iterates `MODULES`: :func:`register`. This module never imports `julia_*` (a test forbids it).
"""
from __future__ import annotations

from typing import Any


def register() -> Any:
    """Return this module's :class:`~app.main.ModuleRegistration` (also schedules the intake job)."""
    from app.main import ModuleRegistration
    from app.modules.pre_venda.router import router
    from app.modules.pre_venda.scheduler import configure as _configure_scheduler

    _configure_scheduler()
    return ModuleRegistration(routers=[router])
