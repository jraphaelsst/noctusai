"""The mechanism-suite cost cap is platform-admin CONFIG, derived from model prices (owner 2026-12-03).

Prod evidence: a full suite on claude-sonnet-5-5 (75 cases x k=2 = 150 executions at ~US$ 0.0418) costs ~US$ 6.3, above the old fixed
US$ 5 cap, so the run was cut at case 60 and no Sonnet version could pass the publish gate. These pin: a Sonnet-priced suite completes
under the config cap, the cap is frozen on each run, and a suite whose ESTIMATE exceeds the cap is refused up front, never mid-run."""
from __future__ import annotations

import importlib
from uuid import UUID

import pytest

from app.routers.studio_agents_router import get_eval_loop_config_store_dep
from app.stores.eval_loop_config import FakeEvalLoopConfigStore, get_eval_loop_config_store
from app.stores.studio_evals import EvalCaseInput
from app.studio.eval_driver import Estado, TurnOutcome
from app.studio.eval_loop_config import MECANISMO_ORCAMENTO_PADRAO_USD, EvalLoopConfig
from app.studio.eval_mecanismo_orcamento import (
    custo_por_execucao_referencia, fator_preco, orcamento_padrao_usd, usd_br,
)
from app.studio.eval_mecanismo_service import OrcamentoInsuficiente, conferir_orcamento

_base = importlib.import_module("tests.studio.def.test_mecanismo_runs_endpoint")  # `def` is a keyword: no plain import
BASE, URL, _Live, _poll, _setup = _base.BASE, _base.URL, _base._Live, _base._poll, _base._setup

SONNET_POR_EXECUCAO = 0.0418


def _caro(custo=SONNET_POR_EXECUCAO):
    return [TurnOutcome(bolhas=("ok",), estado=Estado(estagio="visita"), custo_usd=custo)]


def _setup_sonnet(studio, *, driver, cases):
    """The agent's draft runs claude-sonnet-5-5 (the model the prod evidence is about; the draft default is claude-opus-5)."""
    store = _setup(studio, driver=driver, cases=cases)
    assert studio.patch(f"{BASE}/isa/draft", json={"model": "claude-sonnet-5-5"}).status_code == 200
    return store


def _com_config(studio, cap):
    cfg = FakeEvalLoopConfigStore(EvalLoopConfig(mecanismo_orcamento_usd=cap))
    studio.raw.app.dependency_overrides[get_eval_loop_config_store_dep] = lambda: cfg
    return cfg


def test_the_default_is_derived_from_the_price_table_not_a_magic_number():
    # 150 executions x 0.0418 (measured Sonnet 5.5) x 2.5 (claude-opus-5 / sonnet 5.5 price ratio) x 1.25 head-room, rounded up to 5
    assert fator_preco("anthropic", "claude-opus-5") == pytest.approx(2.5)
    assert orcamento_padrao_usd() == MECANISMO_ORCAMENTO_PADRAO_USD == 20.0
    assert orcamento_padrao_usd() > 150 * SONNET_POR_EXECUCAO  # a full Sonnet suite fits with room to spare
    # the price ratio reproduces the measured Haiku 5.5 run (US$ 0.0020 / execution)
    assert custo_por_execucao_referencia("anthropic", "claude-haiku-5-5") == pytest.approx(0.0021, abs=2e-4)


def test_the_env_value_only_seeds_the_default():
    class _S:
        supabase_service_role_key = None

    s = _S()
    s.studio_mecanismo_run_budget_usd = None
    assert get_eval_loop_config_store(s).get().config.mecanismo_orcamento_usd == 20.0
    s.studio_mecanismo_run_budget_usd = 7.5
    assert get_eval_loop_config_store(s).get().config.mecanismo_orcamento_usd == 7.5


def test_a_sonnet_priced_suite_above_the_old_cap_completes_under_the_config_cap(studio):
    store = _setup_sonnet(studio, driver=_Live(_caro()), cases=75)
    _com_config(studio, 20.0)
    resp = studio.post(URL)
    assert resp.status_code == 202, resp.text
    body = _poll(studio, resp.json()["run_id"], timeout=60.0)
    run = store.runs[UUID(body["run_id"])]
    assert body["status"] == "concluida" and body["completo"] and body["aprovado"] and not body["orcamento_excedido"]
    assert run["limite_usd"] == 20.0
    assert run["custo_usd"] == pytest.approx(150 * SONNET_POR_EXECUCAO, rel=1e-3) and run["custo_usd"] > 5.0  # beyond the OLD cap


def test_a_suite_whose_estimate_exceeds_the_cap_is_refused_up_front_with_a_clear_message(studio):
    store = _setup_sonnet(studio, driver=_Live(_caro()), cases=75)
    _com_config(studio, 5.0)  # the old fixed cap
    resp = studio.post(URL)
    assert resp.status_code == 409, resp.text
    body = resp.json()
    assert body["code"] == "orcamento_mecanismo_insuficiente"
    assert "US$ 6,27" in body["detail"] and "US$ 5,00" in body["detail"] and "150 execuções" in body["detail"]
    assert "Nenhuma execução foi iniciada" in body["detail"]
    assert body["estimativa_usd"] == pytest.approx(6.27, abs=0.01) and body["teto_usd"] == 5.0
    assert store.runs == {}  # nothing booked: the cap was not burned


def test_the_cap_is_frozen_on_each_run_at_start(studio):
    store = _setup_sonnet(studio, driver=_Live(_caro(0.001)), cases=1)
    cfg = _com_config(studio, 7.0)
    first = studio.post(URL)
    assert first.status_code == 202, first.text
    _poll(studio, first.json()["run_id"])
    cfg.set(EvalLoopConfig(mecanismo_orcamento_usd=9.0), actor=None)  # a later edit never moves a run that already started
    second = studio.post(URL)
    assert second.status_code == 202, second.text
    _poll(studio, second.json()["run_id"])
    assert store.runs[UUID(first.json()["run_id"])]["limite_usd"] == 7.0
    assert store.runs[UUID(second.json()["run_id"])]["limite_usd"] == 9.0


def test_the_estimate_uses_the_last_measured_run_of_the_same_agent_and_model(studio):
    store = _setup_sonnet(studio, driver=_Live(_caro(0.5)), cases=1)  # US$ 0.5 / execution measured
    _com_config(studio, 15.0)
    first = studio.post(URL)
    assert first.status_code == 202, first.text
    _poll(studio, first.json()["run_id"])
    agent_id = UUID(studio.get(f"{BASE}/isa").json()["id"])
    for i in range(1, 30):  # 30 cases x k=2 = 60 executions x 0.5 = US$ 30 > 15 (the price-scaled reference would say ~2.5)
        store._evals.create_case(studio.org_id, agent_id, EvalCaseInput(
            slug=f"extra{i}", titulo="t", entrada="cenário sintético", criterios={}, suite="mecanismo", k=2,
            roteiro={"turnos": [{"lead": "quero comprar"}]}, asserts={"estagio_final": "visita"}))
    resp = studio.post(URL + "?rodar_tudo=true")
    assert resp.status_code == 409 and resp.json()["code"] == "orcamento_mecanismo_insuficiente"
    assert "medido na última execução" in resp.json()["detail"] and "US$ 0,50 por execução" in resp.json()["detail"]


class _Caso:
    def __init__(self, k):
        self.k = k


def test_conferir_orcamento_unpriced_unmeasured_model_is_not_blocked_but_cap_still_applies():
    assert conferir_orcamento([_Caso(2)] * 3, provider="anthropic", modelo="modelo-sem-preco", custo_medido=None, limite=1.0,
                              nome_teto="teto") is None
    assert conferir_orcamento([_Caso(2)] * 3, provider="anthropic", modelo="claude-haiku-5-5", custo_medido=None, limite=1.0,
                              nome_teto="teto") == pytest.approx(6 * 0.0418 * 0.05, abs=1e-3)
    with pytest.raises(OrcamentoInsuficiente) as exc:
        conferir_orcamento([_Caso(2)] * 3, provider="anthropic", modelo="claude-opus-5", custo_medido=None, limite=0.5,
                           nome_teto="limite diário de custo das execuções por token")
    assert "limite diário de custo das execuções por token" in exc.value.mensagem and exc.value.teto == 0.5


def test_usd_br_formats_with_a_decimal_comma():
    assert usd_br(6.27) == "US$ 6,27" and usd_br(1234.5) == "US$ 1.234,50"


class TestTokenCallerAndTheDailyCeiling:
    """A token-started run reserves its cap under the shared rolling-24h ceiling (default US$ 10): a config cap above it is clamped to it
    (never unreservable), and a suite whose estimate exceeds it is refused up front naming the daily limit."""

    _t = staticmethod(_base.TestSharedDailyCeiling._token)
    _c = staticmethod(_base.TestSharedDailyCeiling._ceiling)

    def test_the_run_cap_is_clamped_to_the_daily_ceiling(self, studio):
        store = _setup_sonnet(studio, driver=_Live(_caro(0.001)), cases=1)
        _com_config(studio, 20.0)
        self._c(studio)
        self._t(studio)
        resp = studio.raw.post(URL)
        assert resp.status_code == 202, resp.text
        _poll(studio, resp.json()["run_id"])
        assert store.runs[UUID(resp.json()["run_id"])]["limite_usd"] == 10.0

    def test_a_suite_estimated_above_the_ceiling_is_refused_naming_the_daily_limit(self, studio):
        store = _setup(studio, driver=_Live(_caro()), cases=75)  # the draft default claude-opus-5: ~US$ 15.7 estimated
        _com_config(studio, 20.0)
        self._c(studio)
        self._t(studio)
        resp = studio.raw.post(URL)
        assert resp.status_code == 409 and resp.json()["code"] == "orcamento_mecanismo_insuficiente"
        assert "limite diário de custo" in resp.json()["detail"] and "US$ 10,00" in resp.json()["detail"]
        assert store.runs == {}
