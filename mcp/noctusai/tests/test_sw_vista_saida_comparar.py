"""``noctus.sw.vista_saida_comparar`` — injected httpx.MockTransport, no network."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import httpx
import pytest

MCP_ROOT = Path(__file__).resolve().parents[1]
if str(MCP_ROOT) not in sys.path:
    sys.path.insert(0, str(MCP_ROOT))

from tools.noctus.sw import vista_saida_comparar as tool  # noqa: E402

TOKEN = "owner_session_token_value"


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setenv("NOCTUS_SW_TOKEN", TOKEN)
    monkeypatch.setenv("NOCTUS_SW_URL", "https://sw.test/")


def _servidor(restantes: list[int], vistos: list):
    def handler(req):
        vistos.append((req.method, req.url.path, json.loads(req.content) if req.content else None))
        if req.method == "POST":
            return httpx.Response(200, json={"data": {"comparados": 20, "restantes": restantes.pop(0)}})
        return httpx.Response(200, json={"data": {"modo": "desligada", "comparacao": {"encontrados": 14}, "verificacoes": {}}})

    return httpx.MockTransport(handler)


def test_status_only_reads():
    vistos: list = []
    out = tool.vista_saida_comparar(_transport=_servidor([], vistos))
    assert vistos == [("GET", "/api/vista-saida", None)] and (out["modo"], out["comparacao"]) == ("desligada", {"encontrados": 14})


def test_it_stops_at_max_lotes_or_when_nothing_is_left_and_never_touches_the_switch():
    vistos: list = []
    out = tool.vista_saida_comparar("comparar", dias=7, limite=20, max_lotes=5, _transport=_servidor([20, 0], vistos))
    assert len(out["lotes"]) == 2 and vistos[0] == ("POST", "/api/vista-saida/comparacao", {"dias": 7, "limite": 20})
    assert not [v for v in vistos if v[1].endswith("/modo")]
    vistos = []
    tool.vista_saida_comparar("comparar", max_lotes=2, _transport=_servidor([90, 70, 50], vistos))
    assert [v[0] for v in vistos] == ["POST", "POST", "GET"]


def test_bad_input_and_refusals_are_typed_and_the_token_never_leaks():
    assert tool.vista_saida_comparar("ligar")["error"]["codigo"] == "acao_invalida"
    assert tool.vista_saida_comparar("comparar", limite=500)["error"]["codigo"] == "parametro_invalido"
    out = tool.vista_saida_comparar(_transport=httpx.MockTransport(lambda r: httpx.Response(403, json={"error": {"code": "exclusivo_proprietario", "message": "x"}})))
    assert out["error"]["codigo"] == "exclusivo_proprietario" and TOKEN not in str(out)
