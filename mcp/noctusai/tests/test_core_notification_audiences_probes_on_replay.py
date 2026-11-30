"""Core notification_audiences_channels ( audiences + per-audience channels) GuardProbes on the REAL core chain on PGlite.

Each probe's exact SQL runs (through `wrap_rollback_only`) on the replayed chain, so a probe that cannot work fails here,
not as a surprise gate-red in prod. Every one must come back `refused` - including the owner rule that an internal
(NoctusAI) notice can never be chosen for WhatsApp.
"""
from __future__ import annotations

import re
from pathlib import Path

from noctusai_lib.testing.migrations import migration_path
from settings import REPO_ROOT
from tools.noctus.dev import migration_replay as mr
from tools.noctus.dev import verify_db_guards as vdg

_SENT = re.compile(r"NOC_PROBE:(\w+):")


_FILE = migration_path(Path(REPO_ROOT) / "products/core/backend/migrations", "notification_audiences_channels").name


def _probes():
    return [p for p in vdg.DEFAULT_REGISTRY if _FILE in p.migrations]


def test_every_audience_guard_has_a_probe():
    assert {p.guard_name for p in _probes()} == {
        "notification_kinds_audiencia_check", "notification_owner_recipients_email_check",
        "notification_owner_recipients_contato_check", "notification_owner_recipients_canais_cliente_check",
        "notification_owner_recipients_canais_interno_check", "notification_owner_recipients_email_key",
        "notification_owner_recipient_events_evento_check", "notification_owner_recipient_events_audiencia_check",
        "notification_owner_recipient_events_tipo_check", "notification_recipient_kind_canais_guard",
        "notification_recipient_kind_canais_record_event", "notification_recipient_kind_canais_canais_check",
        "notification_recipient_kind_canais_key",
    }


def test_probes_refuse_on_the_real_chain(pglite):
    root = Path(REPO_ROOT)
    steps = mr._steps_for(root, "core", set(), "worktree", {})
    probes = _probes()
    for p in probes:
        steps.append({"product": "core", "file": p.id, "sql": vdg.wrap_rollback_only(p.sql), "mode": "file",
                      "twice": False})
    res = mr._run_harness(steps, 1800, None)
    assert res.get("ok"), res
    by_file = {st["file"]: st for st in res["steps"]}
    outcomes: dict[str, str] = {}
    for p in probes:
        st = by_file[p.id]
        err = st["failures"][0]["error"] if st["failures"] else ""
        m = _SENT.search(err)
        outcomes[p.id] = m.group(1) if m else f"UNCLASSIFIED: {err}"
    assert outcomes == {p.id: "refused" for p in probes}, outcomes
