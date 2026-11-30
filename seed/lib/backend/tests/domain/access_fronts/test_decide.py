"""The decision table -- ONE pure function the Fake runs and the SQL `af_decidir` mirrors (replayed in `test_sql.py`)."""
from __future__ import annotations

import pytest

from noctusai_lib.domain.access_fronts import FrontSpec, decide, validate_catalog
from noctusai_lib.domain.access_fronts.types import (
    MODOS,
    MOTIVO_ADMIN,
    MOTIVO_CONCEDIDO,
    MOTIVO_MODO_DESLIGADO,
    MOTIVO_NEGADO,
    MOTIVO_OBSERVADO,
    MOTIVO_SEM_PRINCIPAL,
)


@pytest.mark.parametrize("modo", MODOS)
def test_agents_are_deny_by_default_in_every_mode(modo):
    d = decide(modo=modo, kind="agent", principal_id="julia", is_admin=False, concedido=None, nivel="read")
    assert (d.permitido, d.motivo, d.negacao_observada) == (False, MOTIVO_NEGADO, False)


@pytest.mark.parametrize("modo", MODOS)
def test_an_agent_is_never_an_admin_even_if_the_caller_claims_it(modo):
    d = decide(modo=modo, kind="agent", principal_id="julia", is_admin=True, concedido=None, nivel="read")
    assert d.permitido is False


@pytest.mark.parametrize("modo", MODOS)
def test_a_granted_agent_passes_and_write_needs_write(modo):
    assert decide(modo=modo, kind="agent", principal_id="julia", is_admin=False, concedido="read", nivel="read").permitido
    assert not decide(modo=modo, kind="agent", principal_id="julia", is_admin=False, concedido="read", nivel="write").permitido
    assert decide(modo=modo, kind="agent", principal_id="julia", is_admin=False, concedido="write", nivel="write").permitido


@pytest.mark.parametrize("modo", MODOS)
def test_owner_admin_always_pass(modo):
    d = decide(modo=modo, kind="user", principal_id="u", is_admin=True, concedido=None, nivel="write")
    assert (d.permitido, d.motivo) == (True, MOTIVO_ADMIN)


def test_desligado_keeps_todays_behaviour_for_users():
    d = decide(modo="desligado", kind="user", principal_id="u", is_admin=False, concedido=None, nivel="write")
    assert (d.permitido, d.motivo, d.negacao_observada) == (True, MOTIVO_MODO_DESLIGADO, False)


def test_observar_lets_the_user_through_and_flags_the_would_deny():
    d = decide(modo="observar", kind="user", principal_id="u", is_admin=False, concedido=None, nivel="read")
    assert (d.permitido, d.motivo, d.negacao_observada) == (True, MOTIVO_OBSERVADO, True)
    granted = decide(modo="observar", kind="user", principal_id="u", is_admin=False, concedido="read", nivel="read")
    assert (granted.motivo, granted.negacao_observada) == (MOTIVO_CONCEDIDO, False)


def test_aplicar_enforces_the_grant_for_users():
    assert not decide(modo="aplicar", kind="user", principal_id="u", is_admin=False, concedido=None, nivel="read").permitido
    assert not decide(modo="aplicar", kind="user", principal_id="u", is_admin=False, concedido="read", nivel="write").permitido
    assert decide(modo="aplicar", kind="user", principal_id="u", is_admin=False, concedido="write", nivel="read").permitido


@pytest.mark.parametrize("modo", MODOS)
@pytest.mark.parametrize("kind,pid", [("user", None), ("user", "  "), ("agent", None), ("robot", "x")])
def test_an_unidentified_principal_is_always_refused(modo, kind, pid):
    d = decide(modo=modo, kind=kind, principal_id=pid, is_admin=True, concedido="write", nivel="read")
    assert (d.permitido, d.motivo) == (False, MOTIVO_SEM_PRINCIPAL)


def test_bad_inputs_are_loud():
    with pytest.raises(ValueError):
        decide(modo="desligado", kind="user", principal_id="u", is_admin=False, concedido=None, nivel="admin")
    with pytest.raises(ValueError):
        decide(modo="ligado", kind="user", principal_id="u", is_admin=False, concedido=None, nivel="read")


def test_front_spec_and_catalog_validation():
    with pytest.raises(ValueError):
        FrontSpec("Bad-Key", "x")
    with pytest.raises(ValueError):
        FrontSpec("ok", "   ")
    with pytest.raises(ValueError, match="duplicate"):
        validate_catalog([FrontSpec("a", "A"), FrontSpec("a", "B")])
    assert validate_catalog([FrontSpec("a", "A")]) == (FrontSpec("a", "A"),)
