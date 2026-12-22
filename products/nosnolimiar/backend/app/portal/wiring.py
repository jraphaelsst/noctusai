"""Everything the patient app and the staff routes of Entre Sessões share, in ONE object.

`PortalWiring` holds the collaborators; `production_wiring()` builds the live ones. Both apps take a wiring, so a test
hands them in-memory stores instead of patching anything.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable

from noctusai_lib.api.auth import make_get_current_user_ungated
from noctusai_lib.domain.client_portal import (
    CalendarService, ClientPortalConfig, ClientPortalService, ClientSealer, PatientGates, PhotoBox, PortalStore, RescheduleService,
    build_portal_auth_admin, build_portal_store, make_require_patient, photo_bucket,
)
from noctusai_lib.integrations.storage import make_storage_backend
from noctusai_lib.security.field_crypto import FieldCrypto, carregar_chaves_mestras, carregar_registro, make_key_store

from app.config import settings
from app.dependencies import _db, get_admin_client
from app.portal.diary import DiaryService
from app.portal.diary_sql import APPLY, ERASE
from app.portal.terms import TERMS
from app.services.clients_service import SCHEMA, build_service

#: the company, as shown to a patient (the app itself is "Entre Sessões")
CLINIC_NAME = "Nós no Limiar"
PORTAL_APP_NAME = "Entre Sessões"
PORTAL_CONFIG = ClientPortalConfig()
#: the columns that hold what a patient writes; the engine refuses any other
SENSITIVE_COLUMNS = Path(__file__).resolve().parents[2] / "campos_sensiveis.json"


@dataclass(frozen=True)
class PortalWiring:
    service_factory: Callable[[], ClientPortalService]
    gates: PatientGates
    reschedule_factory: Callable[[], RescheduleService]
    diary_factory: Callable[[], DiaryService]
    sealer: ClientSealer
    portal_url: str
    config: ClientPortalConfig = PORTAL_CONFIG
    #: drops the validator's cached verdict of a token whose session just ended
    forget_token: Callable[[str], Any] = lambda token: None


def portal_store(client: Any) -> PortalStore:
    """The write and erase functions rendered for this product (`diary_sql.py`): the organ's own do not know the diary."""
    return build_portal_store(client, rpc=APPLY, erase_rpc=ERASE)


def _service() -> ClientPortalService:
    auth = build_portal_auth_admin(lambda: _db.get_core_client(), get_admin_client)
    admin = get_admin_client()
    photos = PhotoBox(make_storage_backend(kind="supabase", client=admin), photo_bucket(SCHEMA))
    return ClientPortalService(portal_store(admin), build_service(), PORTAL_CONFIG, TERMS, auth, photos=photos)


@lru_cache(maxsize=1)
def _field_crypto() -> FieldCrypto:
    """One engine per process (its key cache). A missing key file raises on every use and is retried on the next one."""
    return FieldCrypto(make_key_store(client=get_admin_client()), carregar_chaves_mestras(), registro=carregar_registro(SENSITIVE_COLUMNS))


SEALER = ClientSealer(_field_crypto, SCHEMA, key_store=lambda: make_key_store(client=get_admin_client()))


def _reschedule() -> RescheduleService:
    return RescheduleService(CalendarService(_service()), SEALER)


def _diary() -> DiaryService:
    return DiaryService(_service(), SEALER)


def production_wiring() -> PortalWiring:
    validate = make_get_current_user_ungated(lambda: _db.get_client())
    return PortalWiring(
        service_factory=_service, gates=make_require_patient(validate, _service), portal_url=settings.nosnolimiar_portal_url,
        reschedule_factory=_reschedule, diary_factory=_diary, sealer=SEALER,
        forget_token=validate.token_cache.discard,
    )


__all__ = ["CLINIC_NAME", "PORTAL_APP_NAME", "PORTAL_CONFIG", "PortalWiring", "portal_store", "production_wiring"]
