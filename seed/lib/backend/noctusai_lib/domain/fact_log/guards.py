"""Behaviour probes for the guards one fact-log render emits (see `noctusai_lib.domain._organ_common.guards`).

`noctus.dev.verify_db_guards` derives them for EVERY fact table rendered into a product (it re-reads the config
from the render's `-- fact-log-config:` marker), so a product never hand-writes a probe for them. The probe row
is the config's `probe_row` plus a fresh org and fresh subject values -- never production data, inside a
rolled-back transaction. The erasure function's positive half (it DOES delete under its flag) is an
inverse-polarity `write_allowed` probe: `erasure_probe_parts` hands `verify_db_guards` its pieces.
"""
from __future__ import annotations

from noctusai_lib.domain._organ_common.guards import OrganGuardProbe
from noctusai_lib.domain.transition_log.sql import ERASURES_TABLE

from .config import FactLogConfig

_VALUE = {
    "uuid": "gen_random_uuid()",
    "text": "'noc-probe-' || gen_random_uuid()::text",
    "bigint": "-(floor(random() * 1000000000))::bigint - 1",
    "integer": "-(floor(random() * 1000000))::integer - 1",
}


def probe_declare(cfg: FactLogConfig) -> str:
    return " ".join(f"v_s_{s.name} {s.type};" for s in cfg.subject)


def probe_setup(cfg: FactLogConfig) -> str:
    return "\n".join(f"v_s_{s.name} := {_VALUE[s.type]};" for s in cfg.subject) + "\n"


def probe_insert(cfg: FactLogConfig) -> str:
    cols = [cfg.org_column, *cfg.subject_names, *(c for c, _ in cfg.probe_row)]
    vals = ["v_org", *(f"v_s_{n}" for n in cfg.subject_names), *(e for _, e in cfg.probe_row)]
    return f"INSERT INTO {cfg.schema}.{cfg.table} ({', '.join(cols)}) VALUES ({', '.join(vals)})"


def _match(cfg: FactLogConfig, alias: str = "") -> str:
    a = f"{alias}." if alias else ""
    return " AND ".join([f"{a}{cfg.org_column} = v_org", *(f"{a}{n} = v_s_{n}" for n in cfg.subject_names)])


def erasure_probe_parts(cfg: FactLogConfig) -> dict[str, str]:
    """`declare` / `setup` (one row of a fresh subject) / `erase` (the RPC into `v_res jsonb`) / `remaining`."""
    subject = ", ".join(f"'{n}', v_s_{n}" for n in cfg.subject_names)
    return {
        "declare": probe_declare(cfg) + " v_res jsonb; v_left integer;",
        "setup": probe_setup(cfg) + probe_insert(cfg) + ";\n",
        "erase": (f"v_res := {cfg.schema}.{cfg.erase_function}(v_org, jsonb_build_object({subject}), "
                  f"'noc probe: erasure path', NULL);"),
        "remaining": f"(SELECT count(*)::integer FROM {cfg.schema}.{cfg.table} e WHERE {_match(cfg, 'e')})",
    }


def fact_log_guard_probes(cfg: FactLogConfig) -> tuple[OrganGuardProbe, ...]:
    s, t = cfg.schema, cfg.table
    req = (t, ERASURES_TABLE)
    decl = probe_declare(cfg)
    first = probe_setup(cfg) + probe_insert(cfg) + ";\n"
    append_only = f"{t} is append-only"
    return (
        OrganGuardProbe(
            guard_name=cfg.guard_function, variant="update", kind="trigger", requires=req, declare=decl,
            fragment=append_only,
            body=first + f"UPDATE {s}.{t} SET {cfg.org_column} = {cfg.org_column} WHERE {_match(cfg)};",
            permitted=f"an UPDATE of a {t} row",
            rationale="A fact is about the past: a correction is a NEW row, never an edit of an old one (service_role included).",
        ),
        OrganGuardProbe(
            guard_name=cfg.guard_function, variant="delete", kind="trigger", requires=req, declare=decl,
            fragment=append_only, body=first + f"DELETE FROM {s}.{t} WHERE {_match(cfg)};",
            permitted=f"a DELETE of a {t} row without the erasure flag",
            rationale=(f"Facts are deleted only through {cfg.erase_function} (LGPD erasure), which sets the "
                       "transaction-local flag and logs the erasure."),
        ),
        OrganGuardProbe(
            guard_name=f"{t}_refuse_truncate", kind="trigger", requires=req, fragment=append_only,
            body=f"TRUNCATE {s}.{t};", permitted=f"a TRUNCATE of {t}",
            rationale="A TRUNCATE skips row triggers; the statement trigger closes that hole.",
        ),
        OrganGuardProbe(
            guard_name=f"{ERASURES_TABLE}_append_only", kind="trigger", requires=req,
            fragment=f"{ERASURES_TABLE} is append-only",
            body=(f"INSERT INTO {s}.{ERASURES_TABLE} (org_id, aggregate, subject, events_deleted, reason) "
                  f"VALUES (v_org, 'noc_probe', '{{}}'::jsonb, 0, 'noc probe');\n"
                  f"UPDATE {s}.{ERASURES_TABLE} SET reason = 'edited' WHERE org_id = v_org;"),
            permitted="an UPDATE of the erasure log",
            rationale="The erasure log is the evidence an erasure happened lawfully; it is never edited.",
        ),
        OrganGuardProbe(
            guard_name=f"{ERASURES_TABLE}_reason_present", kind="check", requires=req,
            body=(f"INSERT INTO {s}.{ERASURES_TABLE} (org_id, aggregate, subject, events_deleted, reason) "
                  f"VALUES (v_org, 'noc_probe', '{{}}'::jsonb, 0, '  ');"),
            permitted="an erasure logged without a reason",
            rationale="Every erasure names why it happened (the LGPD request it answers).",
        ),
    )


__all__ = ["erasure_probe_parts", "fact_log_guard_probes", "probe_declare", "probe_insert", "probe_setup"]
