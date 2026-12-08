"""SW 407 (pre_venda) on the REAL social-wiring chain, on PGlite (real Postgres 16 / WASM).

1. 407 applies as a whole file, twice, on top of the replayed chain (core first, then every social-wiring migration).
2. The recorded scenario (`fixtures/pre_venda_replay_scenario.json`, written by the social-wiring backend test
   `test_cenario_replay.py` from one real journey through the service) is fed to `es_append` -- the SQL handlers
   `pre_venda_casos_apply` / `pre_venda_leads_apply` run for real. Every append must answer the status the Python Fake answered
   (ok / replayed / refused), and the resulting rows must equal the rows the Python twins ended with. The row diff runs INSIDE Postgres
   (the harness truncates long error text), so only a short verdict comes back.
3. The two UNIQUE guards of 407 are executed through their registered GuardProbes (`verify_db_guards`); each must come back `refused`.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from settings import REPO_ROOT
from tools.noctus.dev import migration_replay as mr
from tools.noctus.dev import verify_db_guards as vdg

SQL_407 = "products/social-wiring/backend/migrations/407_pre_venda.sql"
ESCOPO = Path(__file__).parent / "fixtures" / "pre_venda_replay_scenario.json"
_SENT = re.compile(r"NOC_PROBE:(\w+):")
_PROBES = [p for p in vdg.DEFAULT_REGISTRY if p.migrations in (("407_pre_venda.sql",), ("411_pre_venda_credito.sql",))]
_TEMPO = ("entrou_em", "topo_em", "situacao_desde", "atualizado_em", "criado_em")


def _script(cenario: dict) -> str:
    tempo = ",".join(f"'{c}'" for c in _TEMPO)
    return f"""
DO $noc$
DECLARE
  v_sc jsonb := $noc_json${json.dumps(cenario["appends"])}$noc_json$::jsonb;
  v_casos jsonb := $noc_json${json.dumps(cenario["casos"])}$noc_json$::jsonb;
  v_leads jsonb := $noc_json${json.dumps(cenario["leads"])}$noc_json$::jsonb;
  v_a jsonb; v_r jsonb; v_st text[] := '{{}}'; v_cd text[] := '{{}}';
  v_e jsonb; v_row jsonb; v_k text; v_v jsonb; v_bad text[] := '{{}}'; v_n int;
BEGIN
  FOR v_a IN SELECT * FROM jsonb_array_elements(v_sc) LOOP
    v_r := social_wiring.es_append((v_a->>'org')::uuid, v_a->>'stream_type', (v_a->>'stream_id')::uuid, (v_a->>'expected_version')::int, v_a->'events');
    v_st := v_st || (v_r->>'status'); v_cd := v_cd || coalesce(v_r->>'code', '');
  END LOOP;
  FOR v_e IN SELECT * FROM jsonb_array_elements(v_casos) LOOP
    SELECT to_jsonb(c) INTO v_row FROM social_wiring.pre_venda_casos c WHERE c.caso_id = (v_e->>'caso_id')::uuid;
    IF v_row IS NULL THEN v_bad := v_bad || ('missing caso ' || (v_e->>'caso_id')); CONTINUE; END IF;
    FOR v_k, v_v IN SELECT * FROM jsonb_each(v_e) LOOP
      IF v_k = ANY (ARRAY[{tempo}]) AND jsonb_typeof(v_v) = 'string' THEN
        IF (v_v #>> '{{}}')::timestamptz IS DISTINCT FROM (v_row->>v_k)::timestamptz THEN v_bad := v_bad || ('caso.' || v_k); END IF;
      ELSIF v_v IS DISTINCT FROM (v_row->v_k) THEN
        v_bad := v_bad || ('caso.' || v_k || '=' || coalesce(v_row->>v_k, 'null') || ' want ' || v_v::text);
      END IF;
    END LOOP;
  END LOOP;
  FOR v_e IN SELECT * FROM jsonb_array_elements(v_leads) LOOP
    SELECT to_jsonb(l) INTO v_row FROM social_wiring.pre_venda_leads l WHERE l.lead_id = (v_e->>'lead_id')::uuid;
    IF v_row IS NULL THEN v_bad := v_bad || ('missing lead ' || (v_e->>'lead_id')); CONTINUE; END IF;
    IF v_row->>'caso_id' IS DISTINCT FROM v_e->>'caso_id' THEN v_bad := v_bad || 'lead.caso_id'; END IF;
  END LOOP;
  SELECT count(*) INTO v_n FROM social_wiring.pre_venda_casos;
  RAISE EXCEPTION 'NOC_OUT:%', jsonb_build_object('statuses', array_to_string(v_st, ','), 'codes', array_to_string(v_cd, ','), 'bad', to_jsonb(v_bad),
    'casos', v_n, 'leads', (SELECT count(*) FROM social_wiring.pre_venda_leads),
    'config_vigente', (SELECT count(*) FROM social_wiring.pre_venda_config_vigente()))::text;
END
$noc$;
"""


def _rodar(pglite):
    cenario = json.loads(ESCOPO.read_text())
    root = Path(REPO_ROOT)
    steps = mr._steps_for(root, "social-wiring", {SQL_407}, "worktree", {})
    steps.append({"product": "social-wiring", "file": "scenario", "sql": _script(cenario), "mode": "file", "twice": False})
    for p in _PROBES:
        steps.append({"product": "social-wiring", "file": p.id, "sql": vdg.wrap_rollback_only(p.sql), "mode": "file", "twice": False})
    res = mr._run_harness(steps, 1800, None)
    assert res.get("ok"), res
    return cenario, {st["file"]: st for st in res["steps"]}


def test_407_is_applied_twice_and_the_handlers_match_the_python_twins(pglite):
    cenario, por_arquivo = _rodar(pglite)
    chain = por_arquivo["407_pre_venda.sql"]
    assert not chain["failures"], chain["failures"]
    erro = por_arquivo["scenario"]["failures"][0]["error"]
    assert "NOC_OUT:" in erro, erro
    saida = json.loads(erro.split("NOC_OUT:", 1)[1].strip().rstrip('"'))
    esperados = [a["status"] for a in cenario["appends"]]
    # the harness cuts an error message short, so the script sends the lists as comma-joined strings (a scenario of dozens of appends fit as arrays no more)
    statuses, codes = saida["statuses"].split(","), saida["codes"].split(",")
    assert statuses == esperados, (statuses, esperados)
    assert "replayed" in esperados and "refused" in esperados
    assert [c for c, a in zip(codes, cenario["appends"]) if a["status"] == "refused"] == [a["code"] for a in cenario["appends"] if a["status"] == "refused"]
    assert saida["bad"] == [], saida["bad"]
    assert saida["casos"] == len(cenario["casos"]) and saida["leads"] == len(cenario["leads"])
    assert saida["config_vigente"] == 0                                        # 407 applied, no configuration row: the job has nothing to do


def test_the_two_unique_guards_refuse_for_real(pglite):
    assert {p.guard_name for p in _PROBES} == {"uq_pre_venda_casos_aberto_por_pessoa", "uq_pre_venda_papeis_ativo", "pre_venda_casos_situacao_check", "pre_venda_casos_credito_origem_check"}
    _cenario, por_arquivo = _rodar(pglite)
    resultado = {}
    for p in _PROBES:
        st = por_arquivo[p.id]
        err = st["failures"][0]["error"] if st["failures"] else ""
        m = _SENT.search(err)
        resultado[p.id] = m.group(1) if m else f"UNCLASSIFIED: {err}"
    assert resultado == {p.id: "refused" for p in _PROBES}, resultado
