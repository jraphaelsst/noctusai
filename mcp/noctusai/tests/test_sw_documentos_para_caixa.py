"""``noctus.sw.documentos_para_caixa`` — injected httpx.MockTransport, no network."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import httpx
import pytest

MCP_ROOT = Path(__file__).resolve().parents[1]
if str(MCP_ROOT) not in sys.path:
    sys.path.insert(0, str(MCP_ROOT))

from tools.noctus.sw import documentos_para_caixa as tool  # noqa: E402

TOKEN = "platform_admin_session_token_value"
PESSOA = "00000000-0000-4000-8000-0000000000c1"


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setenv("NOCTUS_SW_TOKEN", TOKEN)
    monkeypatch.delenv("NOCTUS_SW_SERVICE_KEY", raising=False)
    monkeypatch.setenv("NOCTUS_SW_URL", "https://sw.test/")


def _t(seen, status=200, corpo=None):
    def handler(req):
        seen.append(req)
        return httpx.Response(status, json=corpo if corpo is not None else {"data": {
            "contagens": {"documentos": 2, "novos": 1, "duplicados": 1, "pessoas": 1, "imoveis": 0, "movidos": 0,
                          "sem_imovel": 1},
            "cliente_ids": [PESSOA], "imovel_codigos": [], "linhas": [], "lote_id": None,
            "sem_imovel": [{"tipo_documento": "foto_imovel", "motivo": "varios_imoveis"}]}})
    return httpx.MockTransport(handler)


def test_dry_run_is_the_default_and_returns_counts_and_people():
    seen = []
    out = tool.documentos_para_caixa(cliente_ids=[PESSOA], _transport=_t(seen))
    assert out["status"] == "dry_run" and out["contagens"]["duplicados"] == 1 and out["cliente_ids"] == [PESSOA]
    assert out["sem_imovel"] == [{"tipo_documento": "foto_imovel", "motivo": "varios_imoveis"}] and "etapa" not in out
    [req] = seen
    assert req.method == "POST" and req.url.path == "/api/documentos/caixas/mover"
    assert json.loads(req.content) == {"cliente_ids": [PESSOA], "imovel_codigos": [], "todos": False, "dry_run": True}
    assert req.headers["authorization"] == f"Bearer {TOKEN}" and TOKEN not in json.dumps(out)


def test_only_confirm_moves():
    seen = []
    out = tool.documentos_para_caixa(all=True, confirm=True, _transport=_t(seen))
    assert out["status"] == "moved" and json.loads(seen[0].content)["dry_run"] is False
    assert json.loads(seen[0].content)["todos"] is True


def test_a_server_refusal_comes_back_as_an_error_with_its_message():
    seen = []
    out = tool.documentos_para_caixa(all=True, confirm=True,
                                     _transport=_t(seen, 400, {"detail": "use `todos` OU `cliente_ids`/`imovel_codigos`"}))
    assert out["error"]["http_status"] == 400 and "todos" in out["error"]["mensagem"]


@pytest.mark.parametrize("kw,codigo", [
    ({}, "escopo_obrigatorio"),
    ({"all": True, "cliente_ids": [PESSOA]}, "escopo_ambiguo"),
    ({"cliente_ids": ["nope"]}, "cliente_id_invalido"),
    ({"cliente_ids": [PESSOA], "org_id": "x"}, "org_id_invalido"),
])
def test_bad_scope_is_refused_before_any_call(kw, codigo):
    seen = []
    out = tool.documentos_para_caixa(**kw, _transport=_t(seen))
    assert out["error"]["codigo"] == codigo and seen == []
