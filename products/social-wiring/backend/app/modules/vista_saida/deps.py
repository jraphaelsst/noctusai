"""DI seams of `vista_saida` (tests override them with the Fake outbox store and the Fake Vista adapter)."""
from __future__ import annotations

from typing import Any

from app.dependencies import get_scoped_admin_client
from app.modules.vista_saida.registro import SCHEMA
from app.modules.vista_saida.servico import Ponte


def montar_ponte(client: Any) -> Ponte:
    return Ponte(client)


def get_ponte() -> Ponte:
    """Service-role client: the tables are service-only, and every read and write here filters by the session's org."""
    return montar_ponte(get_scoped_admin_client(SCHEMA))
