"""Mechanism-case import guard (no real data, Meta 4.7), suite separation, run recording, service."""
from __future__ import annotations

from uuid import uuid4

import pytest

from app.stores.studio_eval_mecanismo import AgenteFlags, FakeMecanismoStore
from app.stores.studio_evals import EvalCaseInput, FakeEvalStore
from app.studio.eval_driver import Estado, FakeEvalTurnDriver, ToolCall, TurnOutcome
from app.studio.eval_mecanismo import decidir_portao
from app.studio.eval_mecanismo_service import DriverSemTipo, SuiteVazia, rodar_suite_mecanismo
from app.studio.eval_pii import EvalFixtureComPii, achar_pii

ORG, AGENT, VERSION = uuid4(), uuid4(), uuid4()
ROTEIRO = {"turnos": [{"lead": "quero comprar um apartamento"}], "catalogo": [{"codigo": "AP-SINT-1"}]}
ASSERTS = {"estagio_final": "visita", "sem_violacoes": True}


def _mec(slug="m1", **kw) -> EvalCaseInput:
    base = dict(
        slug=slug, titulo="Fluxo feliz", entrada="cenário sintético", criterios={}, suite="mecanismo", k=2,
        roteiro=ROTEIRO, asserts=ASSERTS,
    )
    base.update(kw)
    return EvalCaseInput(**base)


# ── PII guard ─────────────────────────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("texto", "tipo"),
    [
        ("meu zap é (11) 98765-4321", "telefone"),
        ("fale em +55 11 98765-4321", "telefone"),
        ("joao.silva@gmail.com", "email"),
        ("cpf 529.982.247-25", "cpf"),
        ("cnpj 11.222.333/0001-81", "cnpj"),
    ],
)
def test_pii_detected(texto, tipo):
    assert tipo in achar_pii(texto)


@pytest.mark.parametrize("texto", ["cpf 111.111.111-11", "123.456.789-00", "quero 3 quartos até 800 mil", "AP-SINT-1 ref 2026"])
def test_synthetic_text_and_invalid_check_digits_are_not_flagged(texto):
    assert achar_pii(texto) == []


@pytest.mark.parametrize(
    "campo",
    [
        {"roteiro": {"turnos": [{"lead": "me liga (11) 98765-4321"}]}},
        {"roteiro": {"turnos": [{"lead": "oi"}], "catalogo": [{"contato": "corretor@imob.com.br"}]}},
        {"roteiro": {"turnos": [{"lead": "meu cpf 529.982.247-25"}]}},
        {"titulo": "caso do cliente maria@x.org"},
        {"entrada": "tel 11987654321"},
    ],
)
@pytest.mark.parametrize("store_cls", [FakeEvalStore])
def test_case_import_refuses_rows_carrying_pii(store_cls, campo):
    store = store_cls()
    with pytest.raises(EvalFixtureComPii) as exc:
        store.create_case(ORG, AGENT, _mec(**campo))
    assert exc.value.tipo in {"telefone", "email", "cpf"}
    assert "98765" not in str(exc.value) and "@" not in str(exc.value)  # the value is never echoed
    assert store.list_cases(ORG, AGENT) == []


def test_update_revalidates_the_merged_mecanismo_case():
    store = FakeEvalStore()
    c = store.create_case(ORG, AGENT, _mec())
    with pytest.raises(EvalFixtureComPii):
        store.update_case(ORG, AGENT, c.id, roteiro={"turnos": [{"lead": "meu email a@b.co"}]})
    with pytest.raises(EvalFixtureComPii):
        store.update_case(ORG, AGENT, c.id, titulo="ligue 11987654321")
    with pytest.raises(ValueError):
        store.update_case(ORG, AGENT, c.id, asserts={"inexistente": True})
    ok = store.update_case(ORG, AGENT, c.id, k=5)
    assert ok.k == 5 and ok.roteiro == ROTEIRO


def test_mecanismo_case_does_not_need_judge_criteria_but_comportamento_still_does():
    store = FakeEvalStore()
    store.create_case(ORG, AGENT, _mec())
    with pytest.raises(ValueError):
        store.create_case(ORG, AGENT, EvalCaseInput(slug="c1", titulo="t", entrada="e", criterios={}))
    with pytest.raises(ValueError):
        store.create_case(ORG, AGENT, _mec(slug="m2", suite="inexistente"))
    with pytest.raises(ValueError):
        store.create_case(ORG, AGENT, _mec(slug="m3", k=0))
    with pytest.raises(Exception):
        store.create_case(ORG, AGENT, _mec(slug="m4", asserts={}))


def test_judge_run_never_resolves_a_mecanismo_case():
    store = FakeEvalStore()
    mec = store.create_case(ORG, AGENT, _mec())
    with pytest.raises(ValueError):  # only a mecanismo case exists -> nothing for the judge to run
        store.create_run(ORG, AGENT, VERSION, compiled_hash="h", limiar=0.8, case_ids=None, started_by=uuid4())
    judge = store.create_case(ORG, AGENT, EvalCaseInput(slug="j1", titulo="t", entrada="e", criterios={"deve": ["x"]}))
    run = store.create_run(ORG, AGENT, VERSION, compiled_hash="h", limiar=0.8, case_ids=None, started_by=uuid4())
    assert run.total == 1
    results = store.list_results_with_cases(ORG, AGENT, run.id)
    assert [r.result.case_id for r in results] == [judge.id]
    from app.stores.errors import NotFound

    with pytest.raises(NotFound):
        store.create_run(ORG, AGENT, uuid4(), compiled_hash="h", limiar=0.8, case_ids=[mec.id], started_by=uuid4())


# ── run recording + service ───────────────────────────────────────────────────────────────────────────────


def _store_with_case():
    evals = FakeEvalStore()
    evals.create_case(ORG, AGENT, _mec())
    return FakeMecanismoStore(evals)


def _ok_turn():
    return TurnOutcome(bolhas=("Qual o prazo?",), ferramentas=(ToolCall("registrar_perfil"),), estado=Estado(estagio="visita"))


class _LiveFake(FakeEvalTurnDriver):
    tipo = "live"


@pytest.mark.asyncio
async def test_live_green_run_is_recorded_and_opens_the_gate_for_its_hash():
    store = _store_with_case()
    run_id, res = await rodar_suite_mecanismo(
        store, _LiveFake([_ok_turn()]), org_id=ORG, agent_id=AGENT, version_id=VERSION, compiled_hash="h1",
        started_by=uuid4(), limite_usd=5.0,
    )
    assert res.aprovado
    row = store.runs[run_id]
    assert row["status"] == "concluida" and row["aprovado"] and row["driver"] == "live" and row["completa"]
    assert [e["status"] for e in store.execucoes[run_id]] == ["aprovado", "aprovado"]
    req = store.requisito(ORG, AGENT, VERSION)
    assert req.exigido and req.casos_ativos == 1
    assert decidir_portao(req, "h1").liberado and not decidir_portao(req, "h2").liberado


@pytest.mark.asyncio
async def test_a_fake_driver_run_is_recorded_but_never_opens_the_gate():
    store = _store_with_case()
    run_id, res = await rodar_suite_mecanismo(
        store, FakeEvalTurnDriver([_ok_turn()]), org_id=ORG, agent_id=AGENT, version_id=VERSION, compiled_hash="h1",
        started_by=uuid4(), limite_usd=None,
    )
    assert res.aprovado and store.runs[run_id]["driver"] == "fake"
    assert store.latest_live_run(ORG, VERSION) is None
    assert decidir_portao(store.requisito(ORG, AGENT, VERSION), "h1").codigo == "sem_execucao"


class _Quebrado(FakeEvalTurnDriver):
    tipo = "live"

    async def executar_turno(self, thread, mensagem_lead):
        raise TypeError("driver quebrado")


@pytest.mark.asyncio
async def test_a_driver_that_crashes_on_every_case_fails_the_run_as_a_harness_error_not_as_a_score():
    store = _store_with_case()
    run_id, res = await rodar_suite_mecanismo(
        store, _Quebrado([]), org_id=ORG, agent_id=AGENT, version_id=VERSION, compiled_hash="h1",
        started_by=uuid4(), limite_usd=None,
    )
    row = store.runs[run_id]
    assert row["status"] == "falhou" and row["erro"] == "erro_de_harness: erro_turno1:TypeError"
    assert res.erro_de_harness and not decidir_portao(store.requisito(ORG, AGENT, VERSION), "h1").liberado
    assert store.latest_live_run(ORG, VERSION) is None  # a harness error never counts as a finished live run


@pytest.mark.asyncio
async def test_failed_failures_are_stored_as_codes_only():
    store = _store_with_case()
    bad = TurnOutcome(bolhas=("segredo do prompt",), estado=Estado(estagio="novo"))
    run_id, res = await rodar_suite_mecanismo(
        store, _LiveFake([bad]), org_id=ORG, agent_id=AGENT, version_id=VERSION, compiled_hash="h1",
        started_by=uuid4(), limite_usd=None,
    )
    assert not res.aprovado and not store.runs[run_id]["aprovado"]
    stored = str([{k: v for k, v in e.items() if k != "transcricao"} for e in store.execucoes[run_id]])
    assert "segredo" not in stored and "esperado:visita|obtido:novo" in stored  # falhas stay codes-only
    assert store.execucoes[run_id][0]["transcricao"][0]["bolhas"] == ["segredo do prompt"]  # the transcript is explicit (084)
    assert not decidir_portao(store.requisito(ORG, AGENT, VERSION), "h1").liberado


@pytest.mark.asyncio
async def test_newest_live_run_wins_so_a_later_red_run_blocks():
    store = _store_with_case()
    kw = dict(org_id=ORG, agent_id=AGENT, version_id=VERSION, compiled_hash="h1", started_by=uuid4(), limite_usd=None)
    await rodar_suite_mecanismo(store, _LiveFake([_ok_turn()]), **kw)
    await rodar_suite_mecanismo(store, _LiveFake([TurnOutcome(estado=Estado(estagio="novo"))]), **kw)
    assert not decidir_portao(store.requisito(ORG, AGENT, VERSION), "h1").liberado


@pytest.mark.asyncio
async def test_service_refuses_a_driver_without_tipo_and_an_empty_suite():
    store = _store_with_case()

    class Sem:
        async def executar_turno(self, thread, mensagem):  # pragma: no cover
            raise AssertionError

    kw = dict(org_id=ORG, agent_id=AGENT, version_id=VERSION, compiled_hash="h1", started_by=uuid4(), limite_usd=None)
    with pytest.raises(DriverSemTipo):
        await rodar_suite_mecanismo(store, Sem(), **kw)
    with pytest.raises(SuiteVazia):
        await rodar_suite_mecanismo(FakeMecanismoStore(FakeEvalStore()), FakeEvalTurnDriver([_ok_turn()]), **kw)


def test_several_runs_of_one_version_may_execute_at_once():
    # 071: no one-in-flight slot per version; each run is its own row.
    store = _store_with_case()
    a = store.start_run(ORG, AGENT, VERSION, compiled_hash="h", driver="live", limite_usd=None, started_by=uuid4(), total_casos=1)
    b = store.start_run(ORG, AGENT, VERSION, compiled_hash="h", driver="live", limite_usd=None, started_by=uuid4(), total_casos=1)
    assert a != b and store.get_run(ORG, a)["status"] == store.get_run(ORG, b)["status"] == "executando"


def test_agent_flag_makes_an_empty_suite_required():
    store = FakeMecanismoStore(FakeEvalStore())
    store.flags[AGENT] = AgenteFlags(exige_mecanismo=True)
    req = store.requisito(ORG, AGENT, VERSION)
    assert req.exigido and req.casos_ativos == 0 and decidir_portao(req, "h").codigo == "sem_casos"


@pytest.mark.asyncio
async def test_fake_store_persists_the_transcript_on_the_execution_row():
    from app.studio.eval_mecanismo import Caso, executar_suite

    store = FakeMecanismoStore(FakeEvalStore())
    org = uuid4()
    run = store.start_run(org, uuid4(), uuid4(), compiled_hash="h", driver="fake", limite_usd=None,
                          started_by=uuid4(), total_casos=1)
    caso = Caso(id=uuid4(), slug="c", k=1, roteiro={"turnos": [{"lead": "oi"}]}, asserts={"sem_violacoes": True})
    res = await executar_suite([caso], FakeEvalTurnDriver([_ok_turn()]))
    store.finish_run(org, run, res, driver="fake")
    row = store.list_execucoes(org, run)[0]
    assert row["transcricao"][0]["lead"] == "oi" and row["transcricao"][0]["bolhas"]


# ── per-case persistence (the run is observable while it executes) ────────────────────────────────────────


def _casos(n):
    from app.studio.eval_mecanismo import Caso

    return [Caso(id=uuid4(), slug=f"c{i}", k=1, roteiro={"turnos": [{"lead": "oi"}]}, asserts={"sem_violacoes": True})
            for i in range(n)]


@pytest.mark.asyncio
async def test_each_case_is_stored_as_it_finishes_and_finish_does_not_duplicate():
    from app.studio.eval_mecanismo import executar_suite
    from app.studio.eval_progresso import progresso_mecanismo

    store = FakeMecanismoStore(FakeEvalStore())
    org = uuid4()
    casos = _casos(3)
    run = store.start_run(org, uuid4(), uuid4(), compiled_hash="h", driver="fake", limite_usd=None,
                          started_by=uuid4(), total_casos=3)
    vistos = []

    def sink(cr, aprovados, custo):
        store.registrar_caso(org, run, cr, casos_aprovados=aprovados, custo_usd=custo)
        vistos.append((len(store.list_execucoes(org, run)), store.get_run(org, run)["casos_aprovados"],
                       progresso_mecanismo(store.get_run(org, run), run, store.list_execucoes(org, run))))

    res = await executar_suite(casos, FakeEvalTurnDriver([_ok_turn()]), ao_terminar_caso=sink)
    assert [v[0] for v in vistos] == [1, 2, 3]  # k=1: one execution per case, stored the moment the case ends
    assert [v[1] for v in vistos] == [1, 2, 3]
    mid = vistos[0][2]
    assert (mid["concluidos"], mid["total"], mid["aprovados"], mid["indeterminado"], mid["ativo"]) == (1, 3, 1, False, True)
    assert mid["eta_s"] is None or mid["eta_s"] >= 0
    store.finish_run(org, run, res, driver="fake")
    assert len(store.list_execucoes(org, run)) == 3  # no duplicates
    final = progresso_mecanismo(store.get_run(org, run), run, store.list_execucoes(org, run))
    assert (final["concluidos"], final["aprovados"], final["ativo"]) == (3, 3, False)


@pytest.mark.asyncio
async def test_a_failed_run_keeps_partial_executions_but_is_no_evidence():
    from app.studio.eval_mecanismo import executar_suite

    store = FakeMecanismoStore(FakeEvalStore())
    org, agent, version = uuid4(), uuid4(), uuid4()
    run = store.start_run(org, agent, version, compiled_hash="h", driver="live", limite_usd=None,
                          started_by=uuid4(), total_casos=3)
    n = []

    def sink(cr, aprovados, custo):
        store.registrar_caso(org, run, cr, casos_aprovados=aprovados, custo_usd=custo)
        n.append(1)
        if len(n) == 2:
            raise RuntimeError("boom")

    with pytest.raises(RuntimeError):
        await executar_suite(_casos(3), FakeEvalTurnDriver([_ok_turn()]), ao_terminar_caso=sink)
    store.fail_run(org, run, erro="x")
    assert len(store.list_execucoes(org, run)) == 2  # real measurements are kept
    row = store.get_run(org, run)
    assert row["status"] == "falhou"
    # ...but neither the gate reads nor the registrar of a late case treat it as a measurement
    assert store.latest_live_run(org, version) is None and store.latest_run(org, version, "h") is None
    store.registrar_caso(org, run, (await executar_suite(_casos(1), FakeEvalTurnDriver([_ok_turn()]))).casos[0],
                         casos_aprovados=9, custo_usd=1.0)
    assert len(store.list_execucoes(org, run)) == 2


def test_consolidation_history_reads_only_concluded_live_runs():
    import inspect

    from app.stores.studio_eval_consolidacao import SupabaseConsolidacaoStore

    src = inspect.getsource(SupabaseConsolidacaoStore.historico_mecanismo)
    assert '.eq("status", "concluida")' in src and '.eq("driver", "live")' in src
