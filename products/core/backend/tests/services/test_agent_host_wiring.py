"""The agent host (core): one fixed org per agent, the three organs wired on Fakes, an unknown agent refused, and the tombstone pepper
required to build a host (never to boot core)."""
from __future__ import annotations

from pathlib import Path

import pytest

from noctusai_lib.testing.organs import assert_organ_migration_current

from app.services.agent_host import registry, wiring
from app.services.platform_watch import spec as watch_spec
from app.services.platform_watch.sources import AGENT_KEY

PRODUCT_DIR = Path(__file__).resolve().parents[2]
PEPPER = "p" * 20  # a throwaway test value, not a secret


@pytest.fixture(autouse=True)
def _registered():
    watch_spec.ensure_registered()


def test_the_org_of_an_agent_is_a_fixed_uuid5():
    assert wiring.host_org_id(AGENT_KEY) == "0ed5a3f2-9c1b-5e67-8ac4-5249105aee67"
    assert wiring.host_org_id("another") != wiring.host_org_id(AGENT_KEY)


@pytest.mark.parametrize("organ", ["approvals", "outbox", "agent_inbox"])
def test_rendered_organ_migrations_are_the_generators_output(organ):
    assert_organ_migration_current(PRODUCT_DIR, organ, schema="public")


def test_an_unknown_agent_key_fails_loudly():
    with pytest.raises(registry.UnknownAgent):
        wiring.build_host("not_hosted", db=None, pepper=PEPPER, use_fake=True)


@pytest.mark.parametrize("bad", [None, "", "   ", "short-one"])
def test_a_missing_or_short_pepper_refuses_to_build_and_names_only_the_key(bad):
    with pytest.raises(wiring.PepperMissing) as err:
        wiring.build_host(AGENT_KEY, db=None, pepper=bad, use_fake=True)
    assert "AGENT_INBOX_TOMBSTONE_PEPPER" in str(err.value)
    if bad and bad.strip():
        assert bad not in str(err.value)  # the value never travels into a message


def test_core_boots_and_serves_with_no_pepper_configured(unauth_client):
    from app.config import settings

    assert settings.agent_inbox_tombstone_pepper == ""  # not set in the test environment ...
    assert unauth_client._tc.get("/api/health").status_code == 200  # ... and core is up all the same


def test_the_host_builds_on_fakes_and_ships_off():
    host = wiring.build_host(AGENT_KEY, db=None, pepper=PEPPER, use_fake=True)
    assert host.org_id == wiring.host_org_id(AGENT_KEY)
    assert host.inbox.is_enabled(host.org_id, AGENT_KEY) is False  # the organ's own default: no switch row exists
    assert host.send_mode() == "quiet"


def _outside_function_bodies(sql: str) -> str:
    """The SQL with every `$$ ... $$` / `$tag$ ... $tag$` body removed: what runs when the migration is applied."""
    import re

    return re.sub(r"(\$[A-Za-z_]*\$).*?\1", " ", sql, flags=re.S)


@pytest.mark.parametrize("name", ["approvals", "outbox", "agent_inbox", "platform_watch_routines_rpc"])
def test_no_migration_of_the_host_inserts_a_row_so_the_agent_ships_off(name):
    sql = _outside_function_bodies(next((PRODUCT_DIR / "migrations").glob(f"*_{name}.sql")).read_text())
    assert "insert into" not in sql.lower(), "a migration of the host must not seed rows (the switch row would turn the agent on)"
