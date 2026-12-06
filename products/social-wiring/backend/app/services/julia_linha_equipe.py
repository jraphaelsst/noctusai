"""The Julia STAFF LINE as a public seam (SPEC §8, contract § 9): one place other SW modules send an internal notice from.

`julia_relatorio_service._enviar_texto` is the one staff send (outbound gate flow `interno`, the org's own line, one WhatsApp message
per paragraph, 10 s pacing, hourly team cap). Its public wrapper `enviar_aviso_interno` resolves the org's line too; this module is the
named seam a consumer imports (the processo_venda notices today) so nobody copies the sender and nobody reaches into a private name.
Internal recipients ONLY (a team member's own phone): never a lead, a buyer or a seller.
"""
from __future__ import annotations

from typing import Any, Optional
from uuid import UUID

from app.services import julia_relatorio_service


async def enviar_aviso(servicos: Any, org_id: UUID | str, numero: str, texto: str) -> Optional[str]:
    """Send `texto` to the staff member's `numero` (E.164) from the org's Julia line. None on success, else the error label."""
    return await julia_relatorio_service.enviar_aviso_interno(servicos, org_id, numero, texto)


def construir_servicos() -> julia_relatorio_service.ServicosInternos:
    """The collaborators of a staff send, built the same way the Julia settings API builds them (one construction, no copy)."""
    from app.dependencies import get_settings
    from app.routers.julia_relatorio_destino_router import get_servicos_internos

    return get_servicos_internos(get_settings())
