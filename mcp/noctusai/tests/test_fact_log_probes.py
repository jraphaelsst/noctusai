"""Fact-log guard probes -- derived from the render's config marker, proven on PGlite (real PG16).

Pins the gate<->methodology contract for the seed append-only fact table (`noctusai_lib.domain.fact_log`): every
guard object the render emits has a declared behaviour probe (and no probe outlives its guard); `verify_db_guards`
derives the probes per rendered table (the shared erasure log under the transition log's ids, so a schema with both
probes it once); on a real Postgres every refusal probe reports `refused`, the erasure probe `allowed`, a dropped
guard `permitted` and a broken erasure function `blocked`; and the migration-guard keeper accepts a render with no
allowlist entry while still flagging a hand-added guard.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
REPO_ROOT = Path(__file__).resolve().parents[3]
for sub in ("seed/lib/backend", "seed/framework/backend"):
    sys.path.insert(0, str(REPO_ROOT / sub))

from noctusai_lib.domain.fact_log import (  # noqa: E402
    FactLogConfig,
    SubjectColumn,
    fact_log_guard_probes,
    fact_log_migration,
)
from noctusai_lib.domain.transition_log import TransitionLogConfig, transition_log_migration  # noqa: E402
from tools.noctus.dev import migration_replay as mr  # noqa: E402
from tools.noctus.dev import verify_db_guards as vdg  # noqa: E402
from tools.noctus.dev.compliance import _detect_guard_objects  # noqa: E402

SCHEMA = "fl_probe"
_SENT = re.compile(r"NOC_PROBE:(\w+):")

VALOR = FactLogConfig(
    schema=SCHEMA, table="valor_eventos",
    subject=(SubjectColumn("contato_id"), SubjectColumn("lead_id")),
    probe_row=(("tipo", "'qualificado'"), ("ocorrido_em", "now()"), ("chave", "'noc-probe-' || gen_random_uuid()::text")),
)
SINK = FactLogConfig(schema=SCHEMA, table="linha_eventos", subject=(SubjectColumn("linha", "text"),), tier="service")
COLUMNS = {
    "valor_eventos": ("tipo text NOT NULL CHECK (tipo IN ('qualificado', 'visita'))", "contato_id uuid", "lead_id uuid",
                      "ocorrido_em timestamptz NOT NULL", "chave text NOT NULL"),
    "linha_eventos": ("linha text NOT NULL", "motivo text"),
}
CONFIGS = (VALOR, SINK)
PRELUDE = f"""
CREATE SCHEMA IF NOT EXISTS {SCHEMA};
CREATE OR REPLACE FUNCTION public.current_org_id_for(text) RETURNS uuid LANGUAGE sql STABLE AS $$ SELECT NULL::uuid $$;
"""


def _one(cfg: FactLogConfig, header: bool = True) -> str:
    return fact_log_migration(cfg, columns=COLUMNS[cfg.table], header=header)


def _render() -> str:
    return "".join(_one(c, header=i == 0) for i, c in enumerate(CONFIGS))


def test_every_guard_the_render_emits_has_a_probe_and_vice_versa():
    for cfg in CONFIGS:
        emitted = {g["guard_name"] for g in _detect_guard_objects(_one(cfg))}
        declared = {p.guard_name for p in fact_log_guard_probes(cfg)}
        assert emitted == declared, (cfg.table, emitted ^ declared)


def _product(root: Path, slug: str, files: dict[str, str]) -> None:
    mig = root / slug / "backend" / "migrations"
    mig.mkdir(parents=True)
    for name, sql in files.items():
        (mig / name).write_text(sql, encoding="utf-8")


def test_probes_are_derived_per_rendered_table(tmp_path):
    _product(tmp_path, "alpha", {"001_base.sql": "SELECT 1;\n", "002_facts.sql": _render()})
    _product(tmp_path, "beta", {"001_base.sql": "SELECT 1;\n"})
    probes = vdg.derive_fact_log_probes(products_dir=tmp_path)
    assert {p.product for p in probes} == {"alpha"}
    assert len({p.id for p in probes}) == len(probes)
    erasers = sorted(p.guard_name for p in probes if p.kind == "write_allowed")
    assert erasers == sorted(c.erase_function for c in CONFIGS)
    shared = [p for p in probes if p.guard_name.startswith("transition_log_erasures")]
    assert len(shared) == 2 and all(p.id.startswith("transition_log.alpha.") for p in shared)
    assert all(p.migrations == ("002_facts.sql",) for p in probes)


def test_a_schema_with_both_primitives_probes_the_erasure_log_once(tmp_path):
    tl = TransitionLogConfig(schema=SCHEMA, aggregate="card", state_table="cards", state_column="stage")
    _product(tmp_path, "alpha", {"001_cards.sql": transition_log_migration(tl), "002_facts.sql": _render()})
    ids = [p.id for p in vdg.full_registry(products_dir=tmp_path, registry={}) if p.product == "alpha"]
    assert len(ids) == len(set(ids))
    assert sum("transition_log_erasures_append_only" in i for i in ids) == 1


def test_an_unparseable_marker_is_a_failing_probe_not_silence(tmp_path):
    _product(tmp_path, "alpha", {"002_facts.sql": "-- fact-log-config: {not json\nSELECT 1;\n"})
    (probe,) = vdg.derive_fact_log_probes(products_dir=tmp_path)
    assert probe.id.endswith(".marker") and "no_fixture" in probe.sql


def _outcomes(res: dict, prefix: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for st in res["steps"]:
        if st["file"].startswith(prefix + ":"):
            err = st["failures"][0]["error"] if st["failures"] else ""
            m = _SENT.search(err)
            out[st["file"][len(prefix) + 1:]] = m.group(1) if m else f"UNCLASSIFIED: {err or 'no error'}"
    return out


def _step(name: str, sql: str) -> dict:
    return {"product": "fl-probes", "file": name, "sql": sql, "mode": "file", "twice": False}


def test_probes_behave_on_pglite(pglite, tmp_path):
    _product(tmp_path, "alpha", {"002_facts.sql": _render()})
    probes = vdg.derive_fact_log_probes(products_dir=tmp_path)

    def run(prefix: str, only=None) -> list[dict]:
        return [_step(f"{prefix}:{p.id}", vdg.wrap_rollback_only(p.sql)) for p in probes if only is None or only(p)]

    steps = [_step("setup", PRELUDE), *run("pending"), _step("install", _render()), _step("reinstall", _render()), *run("live")]
    steps.append(_step("break", (
        f"DROP TRIGGER guard_valor_eventos_append_only ON {SCHEMA}.valor_eventos;\n"
        f"CREATE OR REPLACE FUNCTION {SCHEMA}.linha_eventos_erase_subject(p_org uuid, p_subject jsonb, p_reason text, "
        "p_actor_id uuid DEFAULT NULL) RETURNS jsonb LANGUAGE sql AS $$ SELECT jsonb_build_object('status', 'ok', 'deleted', 0) $$;"
    )))
    steps += run("broken", lambda p: p.id.endswith(("valor_eventos.guard_valor_eventos_append_only.update",
                                                     "valor_eventos.guard_valor_eventos_append_only.delete",
                                                     "linha_eventos.erase_subject")))
    res = mr._run_harness(steps, 600, None)
    assert res.get("ok"), res
    for st in res["steps"]:
        if st["file"] in ("setup", "install", "reinstall", "break"):
            assert not st["failures"], (st["file"], st["failures"])

    ids = {p.id for p in probes}
    pending = _outcomes(res, "pending")
    assert set(pending) == ids and set(pending.values()) == {"pending"}, pending
    live = _outcomes(res, "live")
    want = {p.id: ("allowed" if p.kind == "write_allowed" else "refused") for p in probes}
    assert live == want, {k: v for k, v in live.items() if want.get(k) != v}
    broken = _outcomes(res, "broken")
    assert broken == {
        "fact_log.alpha.valor_eventos.guard_valor_eventos_append_only.update": "permitted",
        "fact_log.alpha.valor_eventos.guard_valor_eventos_append_only.delete": "permitted",
        "fact_log.alpha.linha_eventos.erase_subject": "blocked",
    }, broken


def _write_mig(root: Path, product: str, filename: str, sql: str) -> str:
    d = root / "products" / product / "backend" / "migrations"
    d.mkdir(parents=True, exist_ok=True)
    (d / filename).write_text(sql, encoding="utf-8")
    return f"products/{product}/backend/migrations/{filename}"


def test_guard_keeper_accepts_a_render_and_still_flags_a_hand_added_guard(tmp_path):
    from tools.noctus.dev import compliance as C

    rel = _write_mig(tmp_path, "demo", "002_facts.sql", _render())
    assert C.check_migration_guard_has_probe(repo_root=tmp_path, paths=[rel]) == []
    rel2 = _write_mig(tmp_path, "demo", "003_more.sql", _render() + (
        f"\nALTER TABLE {SCHEMA}.valor_eventos ADD CONSTRAINT valor_eventos_zz_hand CHECK (chave <> '');\n"))
    (finding,) = C.check_migration_guard_has_probe(repo_root=tmp_path, paths=[rel2])
    assert "valor_eventos_zz_hand" in finding["issue"]
