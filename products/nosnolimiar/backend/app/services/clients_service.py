"""The clients organ's service over this product's live tables -- the one place it is composed outside a request."""
from __future__ import annotations

from noctusai_lib.domain.clients import ClientsService, build_clients_store
from noctusai_lib.domain.finance import FinanceConfig, NoopFinanceBooking, SupabaseFinanceBooking

from app.crm import CLIENTS_CONFIG
from app.dependencies import get_admin_client

SCHEMA = "nosnolimiar"


def build_service() -> ClientsService:
    admin = get_admin_client()
    booking = SupabaseFinanceBooking(admin, FinanceConfig(schema=SCHEMA)) if CLIENTS_CONFIG.finance_enabled else NoopFinanceBooking()
    return ClientsService(build_clients_store(admin, CLIENTS_CONFIG), CLIENTS_CONFIG, booking)


__all__ = ["SCHEMA", "build_service"]
