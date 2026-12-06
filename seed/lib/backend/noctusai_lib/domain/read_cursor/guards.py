"""Behaviour probes for the guards `read_cursor_migration` emits (see `noctusai_lib.domain._organ_common.guards`).

Registered on the organ (`noctusai_seed.organs.ORGAN_REGISTRY["read_cursor"].guard_probes`), so
`noctus.dev.verify_db_guards` derives them for every product that rendered the organ. Each probe fabricates its own row
under a fresh `v_org`, then attempts the one operation the guard exists to refuse.
"""
from __future__ import annotations

from noctusai_lib.domain._organ_common.guards import OrganGuardProbe

from .config import ReadCursorConfig


def read_cursor_guard_probes(schema: str) -> tuple[OrganGuardProbe, ...]:
    cfg = ReadCursorConfig(schema)
    a = f"{schema}.{cfg.advances_table}"
    req = (cfg.advances_table,)
    seed = (f"INSERT INTO {a} (org_id, user_id, stream_type, stream_id, de_versao, para_versao) "
            f"VALUES (v_org, gen_random_uuid(), 'noc_probe', gen_random_uuid(), 0, 1);\n")
    msg = f"{cfg.advances_table} is append-only"
    fn = f"{cfg.advances_table}_refuse_mutation"
    return (
        OrganGuardProbe(guard_name=fn, variant="update", kind="trigger", requires=req, fragment=msg,
                        body=seed + f"UPDATE {a} SET para_versao = 9 WHERE org_id = v_org;",
                        permitted="an UPDATE of a read-cursor advance row",
                        rationale="The advances are the measurement of time-until-seen: an edit would falsify it."),
        OrganGuardProbe(guard_name=fn, variant="delete", kind="trigger", requires=req, fragment=msg,
                        body=seed + f"DELETE FROM {a} WHERE org_id = v_org;",
                        permitted="a DELETE of a read-cursor advance row",
                        rationale="An advance is history; the cursor row itself is the mutable state."),
        OrganGuardProbe(guard_name=f"{cfg.advances_table}_refuse_truncate", kind="trigger", requires=req, fragment=msg,
                        body=f"TRUNCATE {a};", permitted="a TRUNCATE of the advances log",
                        rationale="A TRUNCATE skips row triggers; the statement trigger closes that hole."),
    )


__all__ = ["read_cursor_guard_probes"]
