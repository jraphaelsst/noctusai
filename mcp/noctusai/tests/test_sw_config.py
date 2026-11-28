"""tools.noctus.sw._config - the ONE reader of the noctus.sw.* URL + credential (env via monkeypatch.setenv: config input,
not our code)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.sw import _config as cfg  # noqa: E402

KEY = "noc_" + "k" * 64
SESSION = "eyJ.session.token"


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setenv("NOCTUS_SW_URL", "https://sw.test/")
    monkeypatch.delenv("NOCTUS_SW_SERVICE_KEY", raising=False)
    monkeypatch.delenv("NOCTUS_SW_TOKEN", raising=False)


def test_a_platform_tool_prefers_the_service_key(monkeypatch):
    monkeypatch.setenv("NOCTUS_SW_SERVICE_KEY", KEY)
    monkeypatch.setenv("NOCTUS_SW_TOKEN", SESSION)
    assert cfg.sw_config("admin da plataforma", servico=True) == ("https://sw.test", KEY)


def test_a_platform_tool_falls_back_to_the_session_token(monkeypatch):
    monkeypatch.setenv("NOCTUS_SW_TOKEN", SESSION)
    assert cfg.sw_config("admin da plataforma", servico=True) == ("https://sw.test", SESSION)


def test_an_org_tool_never_sends_the_service_key(monkeypatch):
    monkeypatch.setenv("NOCTUS_SW_SERVICE_KEY", KEY)
    out = cfg.sw_config()
    assert out["error"]["codigo"] == "nao_configurado" and KEY not in str(out)
    monkeypatch.setenv("NOCTUS_SW_TOKEN", SESSION)
    assert cfg.sw_config() == ("https://sw.test", SESSION)


def test_nothing_configured_is_a_typed_error_naming_both_vars():
    out = cfg.sw_config("admin da plataforma", servico=True)
    assert out["error"]["codigo"] == "nao_configurado"
    assert "NOCTUS_SW_SERVICE_KEY" in out["error"]["mensagem"] and "NOCTUS_SW_TOKEN" in out["error"]["mensagem"]


@pytest.mark.parametrize("url", ["http://sw.test", "https://u:p@sw.test", "sw.test"])
def test_an_insecure_url_is_refused_and_the_secret_is_not_echoed(monkeypatch, url):
    monkeypatch.setenv("NOCTUS_SW_URL", url)
    monkeypatch.setenv("NOCTUS_SW_SERVICE_KEY", KEY)
    out = cfg.sw_config(servico=True)
    assert out["error"]["codigo"] == "url_insegura" and KEY not in str(out)
