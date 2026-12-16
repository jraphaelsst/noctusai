"""``noctus.sw.imovel_video_youtube_reenviar`` — injected httpx.MockTransport, no network."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import httpx
import pytest

MCP_ROOT = Path(__file__).resolve().parents[1]
if str(MCP_ROOT) not in sys.path:
    sys.path.insert(0, str(MCP_ROOT))

from tools.noctus.sw import imovel_video_youtube_reenviar as tool  # noqa: E402

TOKEN = "platform_admin_session_token_value"
ORG = "00000000-0000-4000-8000-000000000002"


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setenv("NOCTUS_SW_TOKEN", TOKEN)
    monkeypatch.delenv("NOCTUS_SW_SERVICE_KEY", raising=False)
    monkeypatch.setenv("NOCTUS_SW_URL", "https://sw.test/")


def _t(seen, status=200, corpo=None):
    def handler(req):
        seen.append(req)
        return httpx.Response(status, json=corpo if corpo is not None else {"data": {"codigo": "ONE8048", "status": "enviaria", "dry_run": True}})
    return httpx.MockTransport(handler)


def test_dry_run_is_the_default_and_posts_dry_run_true_with_the_bearer():
    seen = []
    out = tool.imovel_video_youtube_reenviar("ONE8048", _transport=_t(seen))
    assert out["status"] == "dry_run" and out["resultado"]["status"] == "enviaria"
    [req] = seen
    assert req.method == "POST" and req.url.path == "/api/imoveis/videos-youtube/reenviar-vista"
    assert json.loads(req.content) == {"codigo": "ONE8048", "dry_run": True}
    assert req.headers["authorization"] == f"Bearer {TOKEN}" and TOKEN not in json.dumps(out)


def test_only_confirm_sends():
    seen = []
    out = tool.imovel_video_youtube_reenviar("ONE8048", confirm=False, _transport=_t(seen))
    assert out["status"] == "dry_run" and json.loads(seen[0].content)["dry_run"] is True
    out = tool.imovel_video_youtube_reenviar("ONE8048", confirm=True, org_id=ORG, _transport=_t(seen, corpo={"data": {"status": "enviado"}}))
    assert out["status"] == "sent" and out["resultado"]["status"] == "enviado"
    assert json.loads(seen[1].content) == {"codigo": "ONE8048", "dry_run": False, "org_id": ORG}


@pytest.mark.parametrize("kw,codigo", [({}, ""), ({"org_id": "x"}, "ONE8048")])
def test_bad_arguments_never_reach_the_network(kw, codigo):
    seen = []
    out = tool.imovel_video_youtube_reenviar(codigo, _transport=_t(seen), **kw)
    assert "error" in out and seen == []


def test_http_errors_surface_with_a_code_and_the_network_error_never_leaks_the_bearer():
    out = tool.imovel_video_youtube_reenviar("ZZ1", _transport=_t([], 404, {"error": {"code": "imovel_nao_encontrado", "message": "x"}}))
    assert out["error"]["codigo"] == "imovel_nao_encontrado" and out["error"]["http_status"] == 404

    def boom(_req):
        raise httpx.ConnectError("down", request=_req)
    out = tool.imovel_video_youtube_reenviar("ONE8048", _transport=httpx.MockTransport(boom))
    assert out["error"]["codigo"] == "erro_de_rede" and TOKEN not in json.dumps(out)


def test_dry_run_surfaces_the_differences_vista_reported():
    """2026-12-16 (ONE8048): the product reads Vista; the dry run returns what is out of step, passed through untouched."""
    dif = ["lista de vídeos: vídeo antigo https://www.youtube.com/watch?v=kgRwdAQrer8 visível no site (VideoCodigo 1; será ocultado)"]
    corpo = {"data": {"codigo": "ONE8048", "status": "enviaria", "dry_run": True, "diferencas": dif, "leitura_vista": None}}
    out = tool.imovel_video_youtube_reenviar("ONE8048", _transport=_t([], corpo=corpo))
    assert out["resultado"]["diferencas"] == dif and out["resultado"]["leitura_vista"] is None
