"""``chaveiro`` -- custody of the keys owners leave with the office (migration 432).

One row per physical key (`chaves`, label id CH-000123), its custody state moved ONLY through intent-named events
of the seed transition log (`chave_events`). A holder is a reference: a house corretor (`lead_corretores`), a
partner corretor (`chave_corretores_parceiros`, personal data erasable) or an owner / new owner (a SW `cliente`). A withdrawal or a handover to the owner is signed on screen; the termo PDF is
stored with the event.

Routes (tier:org, router-level `get_current_user_org`):

    GET    /api/chaveiro                               list (status / imóvel / text / holder filters) + counts
    POST   /api/chaveiro                               register key(s) of an imóvel
    GET    /api/chaveiro/buscar?q=                     a label scan / search: key reference or imóvel code
    GET    /api/chaveiro/parceiros                     partner corretores (CPF masked)
    GET    /api/chaveiro/etiquetas.pdf                 printable labels (ids= or codigo_imovel=; a4 | rolo)
    GET    /api/chaveiro/{ref}                         one key + history + legal actions
    PATCH  /api/chaveiro/{ref}                         edit tipo / descrição
    POST   /api/chaveiro/{ref}/termo/previa            the termo's words before signing
    POST   /api/chaveiro/{ref}/retirar                 signed withdrawal (termo stored)
    POST   /api/chaveiro/{ref}/entregar-proprietario   signed handover to the owner (termo stored)
    POST   /api/chaveiro/{ref}/devolver|receber|perder|encontrar
    POST   /api/chaveiro/{ref}/baixar                  admin: write the key off
    GET    /api/chaveiro/{ref}/termos/{event_id}.pdf   the stored signed termo

`{ref}` is the key id or its reference (CH-000123). Unique literal prefix.
"""
from __future__ import annotations

from typing import Any


def register() -> Any:
    """Return this module's :class:`~app.main.ModuleRegistration`."""
    from app.main import ModuleRegistration
    from app.modules.chaveiro.router import router

    return ModuleRegistration(routers=[router], standard_routers=())


__all__ = ["register"]
