"""Migration 441 (leads born in Vista) GuardProbes executed against the REAL social-wiring chain on PGlite: the three guards refuse, and the
real card trigger opens no card for a Vista lead while any other lead still gets one."""
from __future__ import annotations

import re
from pathlib import Path

from settings import REPO_ROOT
from tools.noctus.dev import migration_replay as mr
from tools.noctus.dev import verify_db_guards as vdg

_SENT = re.compile(r"NOC_PROBE:(\w+):")
_ESPERADO = {"write_refusal": "refused", "write_allowed": "allowed"}


def test_every_probe_of_the_reading_holds_on_the_real_chain(pglite):
    probes = {p.id: p for p in vdg.DEFAULT_REGISTRY if p in vdg._SW_441_PROBES}
    assert len(probes) == len(vdg._SW_441_PROBES)
    steps = mr._steps_for(Path(REPO_ROOT), "social-wiring", set(), "worktree", {})
    steps += [{"product": "social-wiring", "file": p.id, "sql": vdg.wrap_rollback_only(p.sql), "mode": "file", "twice": False} for p in probes.values()]
    res = mr._run_harness(steps, 900, None)
    assert res.get("ok"), res
    saida = {}
    for st in res["steps"]:
        if st["file"] in probes:
            erro = st["failures"][0]["error"] if st["failures"] else ""
            achado = _SENT.search(erro)
            saida[st["file"]] = achado.group(1) if achado else f"UNCLASSIFIED: {erro}"
    assert saida == {i: _ESPERADO[p.kind] for i, p in probes.items()}
