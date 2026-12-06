"""The org roles the real ONE org stores must resolve to a processos role (2026-12-06: every broker is stored as `corretor`)."""
from __future__ import annotations

import pytest

from app.modules.processos.identidade import papel_do_org_role


@pytest.mark.parametrize("org_role, papel", [("owner", "dono"), ("admin", "admin"), ("member", "corretor"), ("corretor", "corretor")])
def test_role_resolves(org_role, papel):
    assert papel_do_org_role(org_role) == papel


@pytest.mark.parametrize("org_role", ["viewer", "dev", "test", "", None])
def test_other_roles_stay_outside(org_role):
    assert papel_do_org_role(org_role) is None
