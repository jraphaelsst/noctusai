"""The field_crypto DDL on real Postgres: every guard refuses what its probe tries."""
from __future__ import annotations

import re

import pytest

from noctusai_lib.security.field_crypto import field_crypto_migration
from noctusai_lib.security.field_crypto.guards import field_crypto_guard_probes
from noctusai_lib.testing.pglite import PgliteClient, PgliteError, pglite_available

SCHEMA = "cryptox"


@pytest.fixture(scope="module")
def pg():
    if not pglite_available():
        pytest.skip("PGlite unavailable (npm ci in mcp/noctusai/node)")
    with PgliteClient(SCHEMA) as db:
        db.exec(f"CREATE SCHEMA {SCHEMA};")
        for _ in range(2):
            db.exec(field_crypto_migration(SCHEMA))
        yield db


@pytest.mark.parametrize("probe", field_crypto_guard_probes(SCHEMA), ids=lambda p: p.probe_key)
def test_every_guard_refuses_what_its_probe_tries(pg, probe):
    with pytest.raises(PgliteError, match=re.escape(probe.refusal_fragment)):
        pg.exec(f"DO $p$ DECLARE v_org uuid := gen_random_uuid(); {probe.declare} BEGIN {probe.body} END $p$;")
