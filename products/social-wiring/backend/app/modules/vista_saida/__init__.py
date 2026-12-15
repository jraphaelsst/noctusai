"""`vista_saida` -- what changes in social-wiring reaches Vista (owner 2026-12-14: assistant -> SW -> Vista; SW is where data lives).

People only: the contact and registration data of clients linked to Vista, and the leads a person typed here. Off by default, per org,
owner-only, three states (`registro.MODOS`). The two imóvel prices and the YouTube video keep their own direct write and their own switch
(`vista_divergencias_config.vista_escrita_ativa`): this module has no operation that touches an imóvel, so the two switches govern
different records and cannot contradict each other.

  clientes row changes (ANY screen) --trigger (migration 429)--> vista_saida_mudancas --\\
  lead typed by a person -----------registrar_lead_manual()----> vista_saida_mudancas ---+-- plano.py --> outbox (obx_mensagens)
  outbox --entrega.py (compare with Vista, then write)--> Vista

Seam contract: `app/main.py` iterates `MODULES`: :func:`register`.
"""
from __future__ import annotations

from typing import Any


def register() -> Any:
    """Return this module's :class:`~app.main.ModuleRegistration` (also schedules the worker)."""
    from app.main import ModuleRegistration
    from app.modules.vista_saida.router import router
    from app.modules.vista_saida.scheduler import configure as _configure_scheduler

    _configure_scheduler()
    return ModuleRegistration(routers=[router])
