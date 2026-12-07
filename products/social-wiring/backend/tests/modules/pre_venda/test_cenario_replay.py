"""The scenario the SQL handlers of migration 407 are replayed against on real Postgres (PGlite).

The Python twins (`projecoes.apply_*`) are what every other test here exercises. The SQL handlers (`pre_venda_casos_apply`,
`pre_venda_leads_apply`) are a second implementation of the same rules, so this test records one real journey through the service
(every append: stream, expected version, events, and the status the Fake answered), plus the rows the twins ended with, into
`mcp/noctusai/tests/fixtures/pre_venda_replay_scenario.json`. The toolkit test `test_sw_pre_venda_on_replay.py` feeds the same appends to
`es_append` on the replayed chain and requires the same statuses and the same rows. This suite FAILS when the fixture is stale:
regenerate with `NOC_UPDATE_GOLDENS=1 pytest tests/modules/pre_venda/test_cenario_replay.py` and commit it.
Ids are remapped to ordinals (the lead ids are random); instants come from the fixed test clock."""
from __future__ import annotations

import json
import os
import re
import uuid
from pathlib import Path
from typing import Any

from noctusai_lib.domain.event_store import ANY_VERSION, FakeEventStore

from app.modules.pre_venda import catalogo as cat

from .conftest import CORRETOR_A, COORD, ORG, PC, Mundo

RAIZ = Path(__file__).resolve().parents[6]
ARQUIVO = RAIZ / "mcp" / "noctusai" / "tests" / "fixtures" / "pre_venda_replay_scenario.json"
_UUID = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")


class GravadorDeAppends(FakeEventStore):
    """The Fake, remembering every append it was asked for and what it answered."""

    def __init__(self) -> None:
        super().__init__()
        self.gravado: list[dict[str, Any]] = []

    def append(self, org_id, stream_type, stream_id, events, *, expected_version=ANY_VERSION):
        events = [e.with_id() for e in events]
        out = super().append(org_id, stream_type, stream_id, events, expected_version=expected_version)
        self.gravado.append({"org": str(org_id), "stream_type": stream_type, "stream_id": str(stream_id), "expected_version": int(expected_version),
                             "events": [e.to_payload() for e in events], "status": out.status, "code": out.code})
        return out


def _linhas(tabela: dict) -> list[dict[str, Any]]:
    return sorted(({k: (v if v is None or isinstance(v, (bool, int, str)) else str(v)) for k, v in row.items()} for row in tabela.values()),
                  key=lambda r: json.dumps(r, sort_keys=True))


def construir() -> dict[str, Any]:
    es = GravadorDeAppends()
    m = Mundo(es)
    m.configurar()
    pessoa = str(uuid.uuid4())
    cid = m.caso(cliente=pessoa)
    jornada = [("registrar_contato", {"canal": "whatsapp", "resultado": "respondeu"}, PC), ("classificar_contato", {"tipo_contato": "comprador"}, PC),
               ("encaminhar", {"proximo_passo": "x", "temperatura": "quente"}, PC), ("registrar_cobranca", {}, COORD),
               ("designar", {"user_id": CORRETOR_A}, COORD), ("aceitar", {}, CORRETOR_A), ("agendar_visita", {"data": "2026-12-20"}, CORRETOR_A),
               ("registrar_proposta", {"processo_id": str(uuid.uuid4())}, CORRETOR_A)]
    for cmd, corpo, quem in jornada:
        m.ok(cid, cmd, corpo, quem)
        m.relogio.avancar(minutes=3)
    m.lead(cliente=pessoa)                                                   # re-entry onto the open case
    m.intake.rodar(reconciliar=False)
    outro = m.caso()                                                         # a second person, closed as not-a-lead
    m.ok(outro, "classificar_contato", {"tipo_contato": "fornecedor"}, PC)
    m.ok(outro, "sugerir_descarte", {"motivo": "x", "desfecho": "nao_e_lead"}, PC)
    m.ok(outro, "confirmar_descarte", {}, COORD)
    m.ok(outro, "reabrir", {"motivo": "x"}, COORD)
    # redelivery: the very same append again must answer `replayed` and change nothing
    primeiro = es.gravado[0]
    # a second OPEN case for a person who already has one: the unique index must refuse the whole append
    duplicada = json.loads(json.dumps(primeiro))
    duplicada["stream_id"] = str(uuid.uuid5(uuid.UUID(ORG), "duplicada"))
    for i, ev in enumerate(duplicada["events"]):
        ev["event_id"] = str(uuid.uuid5(uuid.UUID(ORG), f"duplicada-{i}"))
        ev["data"] = {**ev["data"], "cliente_id": pessoa}
    from noctusai_lib.domain.event_store import NewEvent
    for rep in (primeiro, duplicada):
        out = es.append(rep["org"], rep["stream_type"], rep["stream_id"],
                        [NewEvent(e["event_type"], e["data"], e["event_id"], e.get("schema_version", 1), e.get("metadata", {}), e.get("occurred_at")) for e in rep["events"]],
                        expected_version=rep["expected_version"] if rep is primeiro else 0)
        assert out is not None
    cenario = {"org": ORG, "appends": es.gravado, "casos": _linhas(es.tables[cat.TABELA_CASOS]), "leads": _linhas(es.tables[cat.TABELA_LEADS])}
    ids: dict[str, str] = {}

    def remap(txt: str) -> str:
        return _UUID.sub(lambda mt: ids.setdefault(mt.group(0).lower(), f"00000000-0000-4000-8000-{len(ids) + 1:012d}"), txt)

    remap(json.dumps(cenario["appends"]))                                  # ordinals follow the (deterministic) order of the appends
    out = json.loads(remap(json.dumps(cenario, sort_keys=True)))
    for chave in ("casos", "leads"):
        out[chave].sort(key=lambda r: json.dumps(r, sort_keys=True))
    return out


def test_cenario_em_dia():
    atual = construir()
    statuses = [a["status"] for a in atual["appends"]]
    assert "replayed" in statuses and "refused" in statuses and statuses.count("ok") >= 10, statuses
    if os.environ.get("NOC_UPDATE_GOLDENS") == "1":
        ARQUIVO.parent.mkdir(parents=True, exist_ok=True)
        ARQUIVO.write_text(json.dumps(atual, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
    assert ARQUIVO.exists(), "run once with NOC_UPDATE_GOLDENS=1"
    assert json.loads(ARQUIVO.read_text()) == atual, "the replay scenario is stale (NOC_UPDATE_GOLDENS=1)"


def test_cenario_deterministico():
    assert construir() == construir()
