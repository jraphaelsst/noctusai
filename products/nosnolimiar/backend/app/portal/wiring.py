"""Everything the patient app and the staff routes of Entre Sessões share, in ONE object.

`PortalWiring` holds the collaborators; `production_wiring()` builds the live ones. Both apps take a wiring, so a test
hands them in-memory stores instead of patching anything.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from noctusai_lib.api.auth import make_get_current_user_ungated
from noctusai_lib.domain.client_portal import (
    ClientPortalConfig, ClientPortalService, PatientGates, build_portal_auth_admin, build_portal_store, make_require_patient,
)

from app.config import settings
from app.dependencies import _db, get_admin_client
from app.portal.terms import TERMS
from app.services.clients_service import build_service

#: the company, as shown to a patient (the app itself is "Entre Sessões")
CLINIC_NAME = "Nós no Limiar"
PORTAL_APP_NAME = "Entre Sessões"
PORTAL_CONFIG = ClientPortalConfig()


@dataclass(frozen=True)
class PortalWiring:
    service_factory: Callable[[], ClientPortalService]
    gates: PatientGates
    portal_url: str
    config: ClientPortalConfig = PORTAL_CONFIG
    #: drops the validator's cached verdict of a token whose session just ended
    forget_token: Callable[[str], Any] = lambda token: None


def _service() -> ClientPortalService:
    auth = build_portal_auth_admin(lambda: _db.get_core_client(), get_admin_client)
    return ClientPortalService(build_portal_store(get_admin_client()), build_service(), PORTAL_CONFIG, TERMS, auth)


def production_wiring() -> PortalWiring:
    validate = make_get_current_user_ungated(lambda: _db.get_client())
    return PortalWiring(
        service_factory=_service, gates=make_require_patient(validate, _service), portal_url=settings.nosnolimiar_portal_url,
        forget_token=validate.token_cache.discard,
    )


__all__ = ["CLINIC_NAME", "PORTAL_APP_NAME", "PORTAL_CONFIG", "PortalWiring", "production_wiring"]
