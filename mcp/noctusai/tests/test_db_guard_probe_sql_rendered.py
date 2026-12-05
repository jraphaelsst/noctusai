"""Every registered guard probe ships RENDERED SQL — no unfilled Python template.

Why: two assistant probes were written as plain strings instead of f-strings,
so the literal text `{_probe_own_org_sql('v_org_id')}` reached Postgres
(42601 syntax error at "{"). predeploy_check's db_guards leg then BLOCKED the
assistant cut on 2026-12-05 for a harness defect, not a product one.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev import verify_db_guards as vdg  # noqa: E402

# A Python template placeholder: `{` followed by an identifier and `(`/`}`/`[`/`.`.
# Real SQL in a probe never has that shape (JSON literals are `'{}'` or `'{"k": ...}'`).
_UNRENDERED = re.compile(r"\{_?[A-Za-z][A-Za-z0-9_]*\s*[(}\[.]")


def _all_probes() -> list[vdg.GuardProbe]:
    seen: dict[str, vdg.GuardProbe] = {}
    for value in vars(vdg).values():
        if isinstance(value, vdg.GuardProbe):
            seen[value.id] = value
        elif isinstance(value, (tuple, list)):
            for item in value:
                if isinstance(item, vdg.GuardProbe):
                    seen[item.id] = item
    return list(seen.values())


def test_the_registry_is_found():
    assert len(_all_probes()) > 50


@pytest.mark.parametrize("probe", _all_probes(), ids=lambda p: p.id)
def test_probe_sql_has_no_unrendered_template(probe: vdg.GuardProbe):
    hits = _UNRENDERED.findall(probe.sql)
    assert hits == [], f"{probe.id}: unrendered template text {hits!r} in probe SQL"


def test_scope_kind_probe_uses_a_kind_migration_386_did_not_legalise():
    """386 widened ads_report_runs_scope_kind_valido to property|campaign|account;
    a probe that inserts 'account' is accepted by a CORRECT database and reports a
    false VIOLATED (blocked the social-wiring cut, 2026-12-05)."""
    probe = next(p for p in _all_probes() if p.id.endswith("ads_report_runs.scope_kind.allowed_values"))
    values = set(re.findall(r"'(property|campaign|account|[a-z-]+)'", probe.sql))
    assert "'account'" not in probe.sql, "probe inserts a value 386 made legal"
    assert values - {"property", "campaign", "account"}, values
