"""``parceiros`` -- partner corretores as their own Social Wiring object (migration 432, owner 2026-12-16).

A partner corretor (from another agency) is registered ONCE here and referenced by id by every module that needs
one: today the chaveiro (who took a key), later others. Fields: nome, CPF (seed check-digit rule, unique per org),
RG, e-mail, telefone, CRECI, the agency they represent -- the existing partner-agency object
(`imobiliaria_parceira`, migration 420, through `processos.parceiras`), never a copy -- and its declared CNPJ.
CPF / RG never leave the API unmasked. Archiving keeps the row (history keeps naming them) but takes the partner
out of every picker.

Routes (tier:org, router-level `get_current_user_org`):

    GET    /api/parceiros                     list (?arquivados=true includes archived), CPF / RG masked
    POST   /api/parceiros                     register (409 PESSOA_JA_CADASTRADA when the CPF is someone's)
    GET    /api/parceiros/{id}                one partner (masked)
    PATCH  /api/parceiros/{id}                edit (a blank CPF / RG keeps the stored one)
    POST   /api/parceiros/{id}/arquivar       admin: archive
    POST   /api/parceiros/{id}/reativar       admin: bring back

Unique literal prefix.
"""
from __future__ import annotations

from typing import Any


def register() -> Any:
    """Return this module's :class:`~app.main.ModuleRegistration`."""
    from app.main import ModuleRegistration
    from app.modules.parceiros.router import router

    return ModuleRegistration(routers=[router], standard_routers=())


__all__ = ["register"]
