"""DI seams of the agenda module (tests override these with ``app.dependency_overrides``)."""
from __future__ import annotations

import logging
from typing import Any, Optional

from fastapi import HTTPException, Request

from app.modules.agenda.lembretes import make_notification_scheduler
from app.modules.agenda.repo import SupabaseAgendaRepo
from app.modules.agenda.service import AgendaService, Ator


def get_agenda_service() -> AgendaService:
    from app.dependencies import get_scoped_admin_client

    return AgendaService(SupabaseAgendaRepo(get_scoped_admin_client()), make_notification_scheduler())


logger = logging.getLogger(__name__)


def get_credential_store() -> Any:
    from app.dependencies import get_admin_client
    from app.services.credential_vault import EncryptionNotConfigured, build_credential_store

    try:
        return build_credential_store(get_admin_client())
    except EncryptionNotConfigured as exc:
        logger.error("agenda: credential vault unavailable: %s", exc)
        raise HTTPException(status_code=503, detail="cofre de credenciais não configurado") from exc


def get_sync_client_factory() -> Any:
    from app.config import settings
    from app.modules.agenda.conexoes import fabrica_cliente

    if not settings.google_oauth_client_id or not settings.google_oauth_client_secret:
        raise HTTPException(status_code=503, detail="GOOGLE_OAUTH_CLIENT_ID / GOOGLE_OAUTH_CLIENT_SECRET não configurados.")
    return fabrica_cliente(get_credential_store(), client_id=settings.google_oauth_client_id,
                           client_secret=settings.google_oauth_client_secret)


def get_admin_check() -> Any:
    """``(auth, request) -> bool``: admin-equivalent role in the SELECTED org (trusted noctus_users row)."""
    from noctusai_lib.api.auth.session import is_org_admin_for

    from app.dependencies import get_core_client

    def _check(auth: Any, request: Optional[Request]) -> bool:
        return is_org_admin_for(get_core_client(), auth, request)

    return _check


def ator_de(auth: Any) -> Ator:
    user = auth[0]
    uid = getattr(user, "id", None) or (user.get("id") if isinstance(user, dict) else None)
    if not uid:
        raise HTTPException(status_code=401, detail="Não autenticado")
    return Ator("usuario", str(uid))


__all__ = ["ator_de", "get_admin_check", "get_agenda_service", "get_credential_store", "get_sync_client_factory"]
