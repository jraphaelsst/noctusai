"""PostgREST hands every timestamptz as an ISO string; the Fake stores hold datetimes. A Real row mapper that passes the
string through makes Fake and Real disagree, and the first subtraction / .isoformat() in prod raises -- the
2026-12-01 Julia go-live: her first turn 502'd ('str' object has no attribute 'isoformat' in the history) and the
controls read 503'd (datetime - str in the drain progress). Third occurrence of the class (2026-11-03, 2026-11-18),
so it is formalized: the turn-path mappers are proven below, and a ratchet keeps every OTHER store mapper from adding
a raw timestamp (the baseline only shrinks: parse through app.stores._util.db_ts)."""
from __future__ import annotations

import ast
import re
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from app.channels.thread_service import progresso_dreno
from app.stores.conversations import SupabaseConversationStore
from app.stores.messages import SupabaseMessageStore
from app.stores.threads import HistoricoItem, SupabaseThreadStore, rotular_historico

_TS = "2026-12-01T20:42:36.123456+00:00"
STORES = Path(__file__).resolve().parents[2] / "app" / "stores"


def _aware(v: object) -> bool:
    return isinstance(v, datetime) and v.tzinfo is not None


def test_message_record_parses_string_timestamps():
    rec = SupabaseMessageStore._record({
        "id": str(uuid4()), "org_id": str(uuid4()), "conversation_id": str(uuid4()), "role": "user",
        "texto": "oi", "created_at": _TS, "updated_at": "2026-12-01T20:42:36Z",
    })
    assert _aware(rec.created_at) and _aware(rec.updated_at)
    # the history line that 502'd the first turn
    linhas = rotular_historico([HistoricoItem("lead", rec.texto, rec.created_at)], tag="t")
    assert linhas and linhas[0][0] == "user"


def test_open_threads_parse_and_the_drain_progress_does_not_raise():
    class _T:
        def __init__(self, rows):
            self.rows = rows

        def __getattr__(self, _name):
            return lambda *a, **k: self

        @property
        def data(self):
            out, self.rows = self.rows, []
            return out

    rows = [{"thread_id": str(uuid4()), "agent_id": str(uuid4()), "entrou_em": _TS,
             "conversations": {"ultima_mensagem_lead_em": "2026-12-01T20:42:36Z"}}]
    store = SupabaseThreadStore.__new__(SupabaseThreadStore)
    store._t = lambda _name: _T(rows)
    abertos = store.list_abertos(uuid4(), uuid4())
    assert _aware(abertos[0].entrou_em) and _aware(abertos[0].ultima_mensagem_lead_em)
    out = progresso_dreno(abertos, 7, datetime(2026, 12, 1, 21, 0, tzinfo=timezone.utc))
    assert out["abertas"] == 1 and out["efetivas"] == 1


def test_conversation_and_inbound_records_parse_string_timestamps():
    conv = SupabaseConversationStore._record({
        "id": str(uuid4()), "org_id": str(uuid4()), "agent_id": str(uuid4()), "titulo": None,
        "created_at": _TS, "updated_at": _TS, "last_message_at": None, "ultima_mensagem_lead_em": _TS,
    })
    assert _aware(conv.created_at) and _aware(conv.ultima_mensagem_lead_em) and conv.last_message_at is None


# ── the ratchet ────────────────────────────────────────────────────────────────────────────────────────────────────
_TS_KW = re.compile(r"(^created_at$|^updated_at$|_at$|_em$|^ate$|_ate$)")

#: Raw timestamps still passed through by a store mapper (file:function:field). SHRINK ONLY: fix one by wrapping it
#: in db_ts(...) (or the module's _dt) and delete its line. NOC-REMEDIATE[agents-store-raw-timestamps]
BASELINE = {
    "agent_packages.py:_learning:created_at",
    "agent_packages.py:_learning:reviewed_at",
    "agent_packages.py:_source:synced_at",
    "agents.py:_record:created_at",
    "agents.py:_record:updated_at",
    "approvals.py:_record:consumed_at",
    "approvals.py:_record:created_at",
    "approvals.py:_record:decided_at",
    "approvals.py:_record:updated_at",
    "conformidade.py:registrar_violacao:created_at",
    "personas.py:_record:created_at",
    "personas.py:_record:updated_at",
    "studio_definitions.py:_agent:created_at",
    "studio_definitions.py:_agent:updated_at",
    "studio_definitions.py:_client_rec:created_at",
    "studio_definitions.py:_client_rec:updated_at",
    "studio_definitions.py:_compiled:created_at",
    "studio_definitions.py:_entry:created_at",
    "studio_definitions.py:_entry:updated_at",
    "studio_definitions.py:_file:created_at",
    "studio_definitions.py:_file:updated_at",
    "studio_definitions.py:_section:created_at",
    "studio_definitions.py:_section:updated_at",
    "studio_definitions.py:_skill:created_at",
    "studio_definitions.py:_skill:updated_at",
    "studio_definitions.py:_version:created_at",
    "studio_definitions.py:_version:published_at",
    "studio_definitions.py:_version:updated_at",
    "studio_definitions.py:list_audit_log:created_at",
    "studio_definitions_conteudo.py:list_decisoes:created_at",
    "studio_definitions_conteudo.py:list_decisoes:updated_at",
    "studio_definitions_conteudo.py:list_ferramentas:created_at",
    "studio_definitions_conteudo.py:list_ferramentas:updated_at",
    "studio_definitions_conteudo.py:list_org_specs:created_at",
    "studio_definitions_conteudo.py:list_org_specs:updated_at",
    "studio_definitions_conteudo.py:list_spec_defs:created_at",
    "studio_definitions_conteudo.py:list_spec_defs:updated_at",
    "studio_definitions_conteudo.py:list_textos:created_at",
    "studio_definitions_conteudo.py:list_textos:updated_at",
    "studio_definitions_conteudo.py:list_textos_plataforma:updated_at",
    "studio_geracoes.py:_area:concluido_em",
    "studio_geracoes.py:_geracao:concluido_em",
    "studio_geracoes.py:_geracao:created_at",
    "studio_geracoes.py:_geracao:iniciado_em",
    "studio_geracoes.py:_geracao:updated_at",
    "studio_knowledge.py:_collection_record:created_at",
    "studio_knowledge.py:_collection_record:updated_at",
    "studio_knowledge.py:_document_record:created_at",
    "studio_knowledge.py:_document_record:updated_at",
    "studio_knowledge.py:_revision_record:created_at",
}


def _raw(v: ast.expr) -> bool:
    if isinstance(v, ast.BoolOp):
        return any(_raw(x) for x in v.values)
    if isinstance(v, ast.Subscript) and isinstance(v.slice, ast.Constant) and isinstance(v.slice.value, str):
        return True
    return (isinstance(v, ast.Call) and isinstance(v.func, ast.Attribute) and v.func.attr == "get" and bool(v.args)
            and isinstance(v.args[0], ast.Constant) and isinstance(v.args[0].value, str))


def _achados() -> set[str]:
    out: set[str] = set()
    for f in sorted(STORES.glob("*.py")):
        for fn in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for c in ast.walk(fn):
                if isinstance(c, ast.Call):
                    for k in c.keywords:
                        if k.arg and _TS_KW.search(k.arg) and _raw(k.value):
                            out.add(f"{f.name}:{fn.name}:{k.arg}")
    return out


def test_no_new_raw_timestamp_in_a_store_mapper():
    novos = sorted(_achados() - BASELINE)
    assert not novos, (
        "A store row mapper passes a PostgREST timestamp string through (Fake holds a datetime; prod raises on the "
        "first subtraction / .isoformat()). Wrap it in db_ts(...):\n  " + "\n  ".join(novos))


def test_the_baseline_only_shrinks():
    corrigidos = sorted(BASELINE - _achados())
    assert not corrigidos, "Fixed -- delete these lines from BASELINE:\n  " + "\n  ".join(corrigidos)
