"""SW 435 (document boxes) and 438 (the sale checklist's files in them) GuardProbes executed against the REAL social-wiring chain on PGlite.

The probes in `verify_db_guards.DEFAULT_REGISTRY` normally only run against prod; this runs their exact SQL (through
`wrap_rollback_only`) on the replayed chain, so a probe that cannot work (wrong column, wrong guard name) fails HERE.
The two fixture-dependent probes (a moved person row / any deal document) report `no_fixture` on the empty chain:
that is the honest answer there, never a false refusal.
"""
from __future__ import annotations

import re
from pathlib import Path

from settings import REPO_ROOT
from tools.noctus.dev import migration_replay as mr
from tools.noctus.dev import verify_db_guards as vdg

_SENT = re.compile(r"NOC_PROBE:(\w+):")
_SEM_FIXTURE = {"cliente_documentos.documento_origem_unico", "atendimento_documentos.movido_para_fk",
                "cliente_documentos.origem_entrada_check", "imovel_documentos.documento_origem_unico",
                "cliente_documentos.movido_para_imovel_fk", "atendimento_documentos.movido_para_imovel_fk",
                "empresa_documentos.documento_origem_unico"}
_MIGRACOES = {("435_documentos_caixa.sql",): 12, ("438_documentos_da_venda_caixas.sql",): 4}


def test_document_box_probes_refuse_on_the_real_chain(pglite):
    probes = {p.id: p for p in vdg.DEFAULT_REGISTRY if p.migrations in _MIGRACOES}
    assert {m: sum(p.migrations == m for p in probes.values()) for m in _MIGRACOES} == _MIGRACOES
    steps = mr._steps_for(Path(REPO_ROOT), "social-wiring", set(), "worktree", {})
    for pid, p in probes.items():
        steps.append({"product": "social-wiring", "file": pid, "sql": vdg.wrap_rollback_only(p.sql),
                      "mode": "file", "twice": False})
    res = mr._run_harness(steps, 900, None)
    assert res.get("ok"), res
    out = {}
    for st in res["steps"]:
        if st["file"] in probes:
            err = st["failures"][0]["error"] if st["failures"] else ""
            m = _SENT.search(err)
            out[st["file"]] = m.group(1) if m else f"UNCLASSIFIED: {err}"
    assert out == {pid: ("no_fixture" if pid in _SEM_FIXTURE else "refused") for pid in probes}, out
