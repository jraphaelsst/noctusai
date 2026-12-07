"""No registered guard probe tests a constraint a later migration DROPPED for good.

Why: SW migration 331 deliberately dropped `cliente_imovel_interesses_lead_unico`
(an interesse may now carry lead_id AND meta_ads_lead_id), but its probe stayed
in the registry. With no CHECK left to refuse the write, the probe's insert ran
on into the lead_id FOREIGN KEY, and predeploy_check's db_guards leg BLOCKED the
social-wiring cut on 2026-12-06 for a harness defect, not a product one.

Same class as the 258 `whatsapp_connections_agente_exige_autorizados` probe that
SW 318 retired, and as `uq_agents_conversations_channel_ref`. This was the third
time, so the check is now registry-wide instead of a by-hand comment per probe.

Rule: walk the product's migrations in number order, and within a file in text
order. The guard's LAST event must be a create (ADD CONSTRAINT / CREATE INDEX /
a `CONSTRAINT <name>` clause), not a `DROP CONSTRAINT|INDEX`. Idempotent
re-creates (`DROP ... IF EXISTS x; ADD CONSTRAINT x`) end on the create, so they pass.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev import verify_db_guards as vdg  # noqa: E402

_REPO = Path(__file__).resolve().parents[3]
_NUM = re.compile(r"^(\d+)")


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


def _events(sql: str, name: str) -> list[tuple[int, str]]:
    """(position, 'drop'|'create') for every statement in `sql` touching guard `name`."""
    n = re.escape(name)
    drop = re.compile(rf"DROP\s+(?:CONSTRAINT|INDEX)\s+(?:IF\s+EXISTS\s+)?(?:[\w\"]+\.)?\"?{n}\"?\b", re.I)
    create = re.compile(
        rf"(?:CONSTRAINT\s+\"?{n}\"?\b(?!\s*;))|(?:CREATE\s+(?:UNIQUE\s+)?INDEX\s+(?:CONCURRENTLY\s+)?(?:IF\s+NOT\s+EXISTS\s+)?\"?{n}\"?\b)",
        re.I,
    )
    out = [(m.start(), "drop") for m in drop.finditer(sql)]
    drop_spans = {m.start() for m in drop.finditer(sql)}
    for m in create.finditer(sql):
        # `DROP CONSTRAINT x` also matches `CONSTRAINT x`; skip the inner hit of a drop.
        if not any(0 <= m.start() - d <= 40 for d in drop_spans):
            out.append((m.start(), "create"))
    return sorted(out)


def _last_event(product: str, name: str) -> tuple[str, str] | None:
    mig_dir = _REPO / "products" / product / "backend" / "migrations"
    if not mig_dir.is_dir():
        return None
    files = sorted(
        (p for p in mig_dir.glob("*.sql") if _NUM.match(p.name)),
        key=lambda p: (int(_NUM.match(p.name).group(1)), p.name),
    )
    last: tuple[str, str] | None = None
    for f in files:
        for _pos, kind in _events(f.read_text(encoding="utf-8", errors="replace"), name):
            last = (kind, f.name)
    return last


# Probes whose guard was dropped AND replaced by a successor the probe also accepts
# (its fragments name both). The behaviour is still probed, so the probe stays.
_SUCCESSOR_ACCEPTED = {
    "conversations.thread_is_a_channel_row": "agents 035 replaced it with conversations_thread_lead_check",
}


def test_the_registry_is_found():
    assert len(_all_probes()) > 50


def test_no_probe_targets_a_guard_its_product_later_dropped():
    retired = []
    for probe in _all_probes():
        if not probe.guard_name or probe.kind != "write_refusal" or probe.id in _SUCCESSOR_ACCEPTED:
            continue
        last = _last_event(probe.product, probe.guard_name)
        if last and last[0] == "drop":
            retired.append(f"{probe.id}: {probe.guard_name} dropped by {last[1]}")
    assert not retired, (
        "probe(s) test a guard a later migration dropped -- delete the probe and leave a NOTE "
        "naming the retiring migration (see the 318 note in verify_db_guards.py):\n  " + "\n  ".join(retired)
    )


def test_detector_sees_a_drop_after_a_create():
    sql_a = "ALTER TABLE t ADD CONSTRAINT g_x CHECK (a);"
    sql_b = "ALTER TABLE t DROP CONSTRAINT IF EXISTS g_x;"
    assert [k for _, k in _events(sql_a, "g_x")] == ["create"]
    assert [k for _, k in _events(sql_b, "g_x")] == ["drop"]


def test_detector_passes_an_idempotent_recreate():
    sql = "ALTER TABLE t DROP CONSTRAINT IF EXISTS g_x;\nALTER TABLE t ADD CONSTRAINT g_x CHECK (a);"
    assert [k for _, k in _events(sql, "g_x")] == ["drop", "create"]


def test_successor_allowlist_stays_honest():
    """Each allowlisted probe must still exist and still name a dropped guard; else drop the entry."""
    by_id = {p.id: p for p in _all_probes()}
    for pid in _SUCCESSOR_ACCEPTED:
        assert pid in by_id, f"{pid} is gone; remove it from _SUCCESSOR_ACCEPTED"
        last = _last_event(by_id[pid].product, by_id[pid].guard_name)
        assert last and last[0] == "drop", f"{pid}'s guard is live again; remove it from _SUCCESSOR_ACCEPTED"
