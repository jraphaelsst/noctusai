"""A mechanism run never stays ``executando`` behind a runner that can no longer finish it (prod 2026-12-03, run 8b5b28d0:
20+ min at 0/75 with the process alive, nothing logged, no restart for the startup sweep to catch).

The suite awaited ``driver.executar_turno`` with NO deadline (the judge runner and the conversation turn both have one), and a
failure storing the result or a cancelled task left the booked row ``executando``."""
from __future__ import annotations

import asyncio
from uuid import uuid4

import pytest

from app.stores.studio_eval_mecanismo import FakeMecanismoStore
from app.stores.studio_evals import EvalCaseInput, FakeEvalStore
from app.studio.eval_driver import Estado, FakeEvalTurnDriver, TurnOutcome
from app.studio.eval_mecanismo import executar_suite
from app.studio.eval_mecanismo_service import (
    FALHA_INTERNA_ERRO,
    concluir_suite_mecanismo,
    iniciar_suite_mecanismo,
    rodar_suite_mecanismo,
)

ORG, AGENT, VERSION = uuid4(), uuid4(), uuid4()


def _store() -> FakeMecanismoStore:
    evals = FakeEvalStore()
    evals.create_case(ORG, AGENT, EvalCaseInput(
        slug="m1", titulo="Fluxo", entrada="x", criterios={}, suite="mecanismo", k=2,
        roteiro={"turnos": [{"lead": "quero comprar"}], "catalogo": [{"codigo": "AP-SINT-1"}]},
        asserts={"estagio_final": "visita", "sem_violacoes": True}))
    return FakeMecanismoStore(evals)


class _Pendurado(FakeEvalTurnDriver):
    """A provider call that never returns."""

    tipo = "live"

    async def executar_turno(self, thread, mensagem_lead):
        await asyncio.Event().wait()


class _Ok(FakeEvalTurnDriver):
    tipo = "live"


def _ok():
    return TurnOutcome(bolhas=("Qual o prazo?",), estado=Estado(estagio="visita"))


def _iniciar(store, driver):
    return iniciar_suite_mecanismo(
        store, driver, org_id=ORG, agent_id=AGENT, version_id=VERSION, compiled_hash="h1", started_by=uuid4(),
        limite_usd=None)


@pytest.mark.asyncio
async def test_a_turn_that_never_returns_ends_its_execution_as_an_erro_with_a_reason():
    casos = _store().list_active_cases(ORG, AGENT)
    res = await asyncio.wait_for(executar_suite(casos, _Pendurado([]), turno_timeout_s=0.05), timeout=5)
    exec_ = res.casos[0].execucoes[0]
    assert exec_.status == "erro"
    assert [(f.assert_nome, f.codigo) for f in exec_.falhas] == [("driver", "erro_turno1:turno_timeout")]


@pytest.mark.asyncio
async def test_a_suite_whose_every_turn_hangs_fails_the_run_with_the_reason_instead_of_staying_executando():
    store = _store()
    run_id, res = await asyncio.wait_for(rodar_suite_mecanismo(
        store, _Pendurado([]), org_id=ORG, agent_id=AGENT, version_id=VERSION, compiled_hash="h1",
        started_by=uuid4(), limite_usd=None, turno_timeout_s=0.05), timeout=5)
    row = store.runs[run_id]
    assert row["status"] == "falhou" and row["erro"] == "erro_de_harness: erro_turno1:turno_timeout"
    assert res.erro_de_harness


@pytest.mark.asyncio
async def test_a_failure_storing_the_result_fails_the_run_instead_of_leaving_it_executando():
    store = _store()

    def _quebra(*a, **k):
        raise RuntimeError("PostgREST 502")

    store.finish_run = _quebra  # the Supabase write of the executions failing (the store IS the seam)
    driver = _Ok([_ok(), _ok()])
    run_id, casos = _iniciar(store, driver)
    with pytest.raises(RuntimeError):
        await concluir_suite_mecanismo(store, driver, casos, org_id=ORG, run_id=run_id, limite_usd=None)
    assert store.runs[run_id]["status"] == "falhou" and store.runs[run_id]["erro"] == FALHA_INTERNA_ERRO


@pytest.mark.asyncio
async def test_a_cancelled_runner_fails_the_run():
    store = _store()
    driver = _Pendurado([])
    run_id, casos = _iniciar(store, driver)
    task = asyncio.create_task(concluir_suite_mecanismo(store, driver, casos, org_id=ORG, run_id=run_id, limite_usd=None))
    await asyncio.sleep(0.05)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert store.runs[run_id]["status"] == "falhou"


@pytest.mark.asyncio
async def test_failing_a_run_never_rewrites_one_that_already_finished():
    store = _store()
    run_id, _ = await rodar_suite_mecanismo(
        store, _Ok([_ok(), _ok()]), org_id=ORG, agent_id=AGENT, version_id=VERSION, compiled_hash="h1",
        started_by=uuid4(), limite_usd=None)
    assert store.runs[run_id]["status"] == "concluida"
    store.fail_run(ORG, run_id, erro="tardio")
    assert store.runs[run_id]["status"] == "concluida" and store.runs[run_id].get("erro") is None
