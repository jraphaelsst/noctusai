"""The always-on agent host (`noctusai_lib.domain.agent_inbox.host`): the registry, the fixed org, the pepper rule, the SWITCH-FIRST read,
the supported-modes refusal and the asleep-products helper. Product-neutral: the agent here is a toy that never runs."""
from __future__ import annotations

import pytest

from noctusai_lib.domain.agent_inbox import AgentInboxConfig, QuietSendDecider
from noctusai_lib.domain.agent_inbox.host import (
    PEPPER_ENV_KEY, AgentParts, AgentRegistry, AgentSpec, PepperMissing, UnknownAgent, UnsupportedSendMode, active_product_slugs,
    build_host, check_send_mode, host_org_id, open_host, read_switch, require_pepper,
)
from noctusai_lib.testing import MockSupabaseClient

KEY = "toy"
PEPPER = "p" * 20  # a throwaway test value, not a secret
MODES = ("quiet", "auto")
ACTOR = "11111111-1111-4111-8111-111111111111"


def _spec() -> AgentSpec:
    def build(deps):
        return AgentParts(handler=lambda *a, **k: None, decider=QuietSendDecider(), provider=lambda send, key: None)
    return AgentSpec(key=KEY, destino="dono", operacao="avisar", config=AgentInboxConfig(schema="public"), build=build)


@pytest.fixture
def registry() -> AgentRegistry:
    reg = AgentRegistry(host_name="toyland")
    reg.register(_spec())
    return reg


def _open(registry, db, pepper=PEPPER, **kw):
    return open_host(KEY, registry=registry, schema="public", db=db, pepper=pepper, supported_modes=MODES, agent_label="the toy", **kw)


def _db(*rows) -> MockSupabaseClient:
    db = MockSupabaseClient()
    db.set_table_data("ain_switches", list(rows))
    return db


def _switch(enabled: bool, mode: str = "quiet") -> dict:
    return {"org_id": host_org_id(KEY), "agent_key": KEY, "enabled": enabled, "send_mode": mode}


# -- the registry ----------------------------------------------------------------------------------------------------------
def test_an_unknown_agent_key_fails_loudly_and_names_the_host(registry):
    with pytest.raises(UnknownAgent) as err:
        registry.get("not_hosted")
    assert "toyland" in str(err.value) and "not_hosted" in str(err.value)


def test_an_agent_is_registered_once_and_listed(registry):
    with pytest.raises(ValueError):
        registry.register(_spec())
    assert registry.keys() == (KEY,) and registry.get(KEY).key == KEY


def test_the_registries_of_two_products_are_independent(registry):
    other = AgentRegistry(host_name="other")
    assert other.keys() == ()
    with pytest.raises(UnknownAgent):
        other.get(KEY)


def test_building_an_unknown_agent_fails_before_the_pepper_is_looked_at(registry):
    with pytest.raises(UnknownAgent):
        build_host("not_hosted", registry=registry, schema="public", db=None, pepper=None, use_fake=True)


# -- the org --------------------------------------------------------------------------------------------------------------
def test_the_org_of_an_agent_is_a_fixed_uuid5_and_a_real_org_can_replace_it(registry):
    assert host_org_id("platform_watch") == "0ed5a3f2-9c1b-5e67-8ac4-5249105aee67"  # the value core's pilot shipped with
    assert host_org_id("a") != host_org_id("b")
    assert build_host(KEY, registry=registry, schema="public", db=None, pepper=PEPPER, use_fake=True).org_id == host_org_id(KEY)
    real = "5b0e8f7a-1c2d-4e3f-9a8b-7c6d5e4f3a2b"
    assert build_host(KEY, registry=registry, schema="public", db=None, pepper=PEPPER, use_fake=True, org_id=real).org_id == real


# -- the pepper -----------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("bad", [None, "", "   ", "short-one"])
def test_a_missing_or_short_pepper_refuses_to_build_and_names_only_the_key(registry, bad):
    with pytest.raises(PepperMissing) as err:
        build_host(KEY, registry=registry, schema="public", db=None, pepper=bad, use_fake=True)
    assert PEPPER_ENV_KEY in str(err.value)
    if bad and bad.strip():
        assert bad not in str(err.value)  # the value never travels into a message


def test_a_long_enough_pepper_is_accepted_trimmed():
    assert require_pepper("  " + PEPPER + "  ") == PEPPER


# -- the switch is read FIRST ---------------------------------------------------------------------------------------------
def test_no_switch_row_means_off(registry):
    assert read_switch(build_host(KEY, registry=registry, schema="public", db=None, pepper=PEPPER, use_fake=True).store, host_org_id(KEY), KEY) == (False, "quiet")
    assert _open(registry, _db()) is None


def test_a_switch_that_is_off_returns_no_host(registry):
    assert _open(registry, _db(_switch(False))) is None


def test_off_never_builds_the_host_so_no_pepper_is_needed_and_only_the_switch_is_read(registry):
    db = _db()
    reads: list[str] = []
    real = db.table
    db.table = lambda name: (reads.append(name), real(name))[1]
    assert _open(registry, db, pepper=None) is None  # off + no pepper: silent (building the host would raise PepperMissing)
    assert reads == ["ain_switches"]


def test_on_without_a_pepper_is_loud_naming_the_key(registry):
    with pytest.raises(PepperMissing) as err:
        _open(registry, _db(_switch(True)), pepper="")
    assert PEPPER_ENV_KEY in str(err.value)


def test_an_unknown_agent_is_loud_when_asked_to_open(registry):
    with pytest.raises(UnknownAgent):
        open_host("not_hosted", registry=registry, schema="public", db=_db(), pepper=PEPPER, supported_modes=MODES, agent_label="x")


def test_a_host_handed_in_is_judged_by_its_own_switch(registry):
    host = build_host(KEY, registry=registry, schema="public", db=None, pepper=PEPPER, use_fake=True)
    assert _open(registry, None, host=host) is None  # ships off: the organ's default, no row
    host.inbox.set_switch(host.org_id, KEY, True, actor=ACTOR, reason="test", send_mode="auto")
    assert _open(registry, None, host=host) is host
    assert host.send_mode() == "auto"


# -- the supported modes --------------------------------------------------------------------------------------------------
def test_an_unsupported_mode_is_refused_loudly_naming_what_is_supported():
    check_send_mode("quiet", MODES, "the toy")
    check_send_mode("auto", MODES, "the toy")
    with pytest.raises(UnsupportedSendMode) as err:
        check_send_mode("approval", MODES, "the toy")
    assert "approval" in str(err.value) and "the toy" in str(err.value) and "quiet, auto" in str(err.value)


def test_an_unsupported_mode_stops_the_open_before_the_host_is_returned(registry):
    with pytest.raises(UnsupportedSendMode):
        _open(registry, _db(_switch(True, "approval")))
    host = build_host(KEY, registry=registry, schema="public", db=None, pepper=PEPPER, use_fake=True)
    host.inbox.set_switch(host.org_id, KEY, True, actor=ACTOR, reason="test", send_mode="approval")
    with pytest.raises(UnsupportedSendMode):
        _open(registry, None, host=host)


# -- asleep products ------------------------------------------------------------------------------------------------------
class _PublicMock(MockSupabaseClient):
    """The mock's `.schema(x)` returns a NEW client that does not see the seeded rows; the catalog read addresses `public`, so here
    `.schema` hands back the seeded client itself."""

    def schema(self, name):
        assert name == "public"
        return self


def test_an_asleep_product_is_not_in_the_active_set_and_the_host_always_is():
    db = _PublicMock()
    db.set_table_data("products", [
        {"slug": "awake", "ativo": True}, {"slug": "asleep", "ativo": False}, {"slug": "off", "ativo": None}, {"slug": None, "ativo": True},
    ])
    assert active_product_slugs(db, host_slug="hosty") == {"awake", "hosty"}


def test_the_host_is_active_even_when_the_catalog_lists_it_asleep_or_is_empty():
    db = _PublicMock()
    db.set_table_data("products", [{"slug": "hosty", "ativo": False}])
    assert active_product_slugs(db, host_slug="hosty") == {"hosty"}
    db.set_table_data("products", [])
    assert active_product_slugs(db, host_slug="hosty") == {"hosty"}


class _PinnedDB:
    """A client pinned to the product's own schema, like a product's admin client: `.table()` there has no `products`; only
    `.schema("public")` reaches the catalog."""

    def __init__(self, catalog: MockSupabaseClient) -> None:
        self._catalog = catalog

    def table(self, name):
        raise AssertionError(f"read {name!r} on the product's own schema: the catalog is in public")

    def schema(self, name):
        assert name == "public"
        return self._catalog


def test_the_catalog_is_read_from_public_even_on_a_client_pinned_to_another_schema():
    catalog = _PublicMock()
    catalog.set_table_data("products", [{"slug": "awake", "ativo": True}, {"slug": "asleep", "ativo": False}])
    assert active_product_slugs(_PinnedDB(catalog), host_slug="hosty") == {"awake", "hosty"}
