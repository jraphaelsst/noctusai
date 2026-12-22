"""Client portal -- the door a client (patient, trainee, student) of the clients organ opens with her own login.

The staff send a single-use invite; claiming it links ONE login to ONE client, and nothing opens until the staff confirm
the login is hers. From then on every portal route takes the client from that link and from nowhere else
(`require_patient`). The organ holds accounts, invites, consents, the clinicians allowed to read, the event log and the
notice outbox; what a product adds (a diary, its texts, who is told about what) stays in the product, on the same store
and gates.

Mount the client's routers on an app of their OWN (`create_product_app(..., platform_routers=False)` +
`assert_exact_routes`), never beside the staff's: see `products/nosnolimiar/backend/app/portal_main.py`.
"""
from .admin_router import PORTAL_ADMIN_PREFIX, create_portal_access_admin_router, staff_of
from .auth_admin import FakePortalAuthAdmin, PortalAuthAdmin, SupabasePortalAuthAdmin, build_portal_auth_admin
from .calendar import CalendarService
from .calendar_router import create_portal_calendar_admin_router
from .config import ClientPortalConfig, Terms
from .deps import (
    PatientGates, PortalHeadersMiddleware, assert_exact_routes, make_own_org_admin, make_require_clinician, make_require_patient,
)
from .errors import ClientPortalError
from .guards import client_portal_guard_probes
from .notices import NoticeUndeliverable, deliver_notices
from .photos import PhotoBox
from .reschedule import RescheduleService
from .router import (
    IDENTITY_ROUTES, PORTAL_PREFIX, PROFILE_BODY_LIMITS, PROFILE_ROUTES, SESSION_ROUTES, create_portal_identity_routers,
    create_portal_profile_router, create_portal_sessions_router, present_me,
)
from .sealer import ClientSealer
from .service import ClientPortalService, PatientContext, PortalIdentity
from .sql import (
    CLIENT_PORTAL_MIGRATION_HEADER, PORTAL_TABLES, client_portal_ddl, client_portal_migration, photo_bucket, portal_apply_sql,
    portal_erase_sql, portal_table_acl,
)
from .store import FakePortalStore, Op, PortalConflict, PortalLimit, PortalStore, SupabasePortalStore, build_portal_store

__all__ = [
    "CalendarService", "ClientSealer", "RescheduleService", "SESSION_ROUTES", "create_portal_calendar_admin_router",
    "create_portal_sessions_router",
    "CLIENT_PORTAL_MIGRATION_HEADER", "ClientPortalConfig", "ClientPortalError", "ClientPortalService", "FakePortalAuthAdmin",
    "FakePortalStore", "IDENTITY_ROUTES", "NoticeUndeliverable", "Op", "PORTAL_ADMIN_PREFIX", "PORTAL_PREFIX", "PORTAL_TABLES", "PROFILE_BODY_LIMITS", "PROFILE_ROUTES",
    "PatientContext",
    "PatientGates", "PhotoBox", "PortalAuthAdmin", "PortalConflict", "PortalHeadersMiddleware", "PortalIdentity", "PortalLimit", "PortalStore",
    "SupabasePortalAuthAdmin", "SupabasePortalStore", "Terms", "assert_exact_routes", "build_portal_auth_admin", "build_portal_store",
    "deliver_notices",
    "client_portal_ddl", "client_portal_guard_probes", "client_portal_migration", "create_portal_access_admin_router",
    "create_portal_identity_routers", "create_portal_profile_router", "make_own_org_admin", "make_require_clinician", "make_require_patient", "photo_bucket", "portal_apply_sql",
    "portal_erase_sql", "portal_table_acl", "present_me", "staff_of",
]
