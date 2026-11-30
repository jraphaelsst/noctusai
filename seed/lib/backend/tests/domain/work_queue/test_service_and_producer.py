"""Service seams over the Fake: principal validation, the assignment resolver, the `on_event` hook, the producer hook
`criar_demanda` (idempotent per `chave_origem`) and the level-4 periodic emitter; plus the pure projection fold."""
from __future__ import annotations

import logging
from datetime import datetime, timezone

import pytest

from noctusai_lib.domain.work_queue import (
    AssignmentResponsavelResolver,
    PeriodicDemand,
    Principal,
    WorkQueueError,
    WorkQueueService,
    criar_demanda,
    emitir_periodica,
    reconcile,
)

from .conftest import CFG, GHOST, JULIA, ORG, USER, valid_principal


def _new(service, **over) -> dict:
    return criar_demanda(service, ORG, **{"origem": "whatsapp", "solicitante_tipo": "cliente", "descricao": "Pedido",
                                          "frente": "juridico", "nivel": 2, "ator": JULIA, **over})


def test_producer_creates_and_is_idempotent_on_its_key(service, fake_store):
    a = _new(service, chave_origem="waha:1")
    b = _new(service, chave_origem="waha:1", descricao="retry")
    assert a["id"] == b["id"] and b["descricao"] == "Pedido"
    assert a["criado_por_kind"] == "agent" and a["criado_por_id"] == "julia"
    assert len(fake_store.tables.select("events", ORG)) == 1


def test_producer_with_an_owner_assigns_in_its_own_event(service, fake_store):
    d = _new(service, responsavel=USER)
    assert (d["responsavel_kind"], d["responsavel_id"]) == ("user", USER.id)
    evs = fake_store.tables.select("events", ORG, order=[("seq", False)])
    assert [e["evento"] for e in evs] == ["criada", "atribuida"] and evs[1]["dados"]["criterio"] == "manual"


def test_an_unknown_responsavel_is_refused_before_anything_is_written(service, fake_store):
    with pytest.raises(WorkQueueError) as exc:
        _new(service, responsavel=GHOST)
    assert exc.value.code == "responsavel_invalido" and exc.value.status_code == 422
    assert fake_store.tables.select("demandas", ORG) == []
    d = _new(service)
    with pytest.raises(WorkQueueError):
        service.atribuir(ORG, d["id"], GHOST, ator=USER)


class _Assign:
    def __init__(self, out):
        self.out, self.calls = out, []

    def assign(self, org_id, **kw):
        self.calls.append((org_id, kw))
        return self.out


def test_assignment_resolver_picks_the_owner_and_runs_once(fake_store):
    assign = _Assign({"assigned": True, "user_id": "u-rr", "strategy": "round_robin"})
    svc = WorkQueueService(fake_store, CFG, principal_validator=valid_principal, resolver=AssignmentResponsavelResolver(assign))
    d = criar_demanda(svc, ORG, origem="email", solicitante_tipo="corretor", descricao="x", frente="juridico", nivel=3,
                      ator=JULIA, chave_origem="k1")
    assert (d["responsavel_kind"], d["responsavel_id"]) == ("user", "u-rr")
    assert assign.calls == [(ORG, {"subject_kind": "demanda", "subject_id": d["id"], "source": "juridico"})]
    criar_demanda(svc, ORG, origem="email", solicitante_tipo="corretor", descricao="x", frente="juridico", nivel=3,
                  ator=JULIA, chave_origem="k1")
    assert len(assign.calls) == 1  # a replayed producer key never re-runs the assignment
    ev = fake_store.tables.select("events", ORG, eq={"evento": "atribuida"})[0]
    assert ev["dados"]["criterio"] == "round_robin"


def test_no_candidate_leaves_the_demand_unassigned(fake_store):
    svc = WorkQueueService(fake_store, CFG, principal_validator=valid_principal,
                           resolver=AssignmentResponsavelResolver(_Assign({"assigned": False})))
    assert _new(svc)["responsavel_id"] is None


def test_on_event_hook_runs_for_written_events_only_and_never_undoes_one(fake_store, caplog):
    seen = []
    svc = WorkQueueService(fake_store, CFG, principal_validator=valid_principal,
                           on_event=lambda org, ev, d: seen.append(ev["evento"]))
    d = _new(svc)
    svc.concluir(ORG, d["id"], ator=USER)
    svc.concluir(ORG, d["id"], ator=USER)  # replayed: no event, no hook
    assert seen == ["criada", "concluida"]

    def boom(*_a):
        raise RuntimeError("downstream down")

    svc2 = WorkQueueService(fake_store, CFG, principal_validator=valid_principal, on_event=boom)
    with caplog.at_level(logging.ERROR):
        d2 = _new(svc2)
    assert fake_store.tables.get("demandas", ORG, d2["id"]) is not None
    assert "on_event hook failed" in caplog.text


def test_periodic_demand_is_one_per_period():
    from noctusai_lib.domain.work_queue import build_work_queue_store

    store = build_work_queue_store(CFG, use_fake=True)
    svc = WorkQueueService(store, CFG, principal_validator=valid_principal)
    spec = PeriodicDemand(chave="conferir_repasses", descricao="Conferir repasses do mês", frente="financeiro")
    when = datetime(2026, 12, 1, 2, 30, tzinfo=timezone.utc)  # 23:30 on Nov 30 in Sao Paulo
    a = emitir_periodica(svc, ORG, spec, quando=when)
    b = emitir_periodica(svc, ORG, spec, quando=when)
    assert a["id"] == b["id"] and a["nivel"] == 4 and a["chave_origem"] == "periodico:conferir_repasses:2026-11-30"
    assert a["criado_por_kind"] == "sistema"
    c = emitir_periodica(svc, ORG, spec, periodo="2026-12")
    assert c["id"] != a["id"]
    with pytest.raises(ValueError):
        PeriodicDemand(chave="Not Slug", descricao="x", frente="financeiro")


def test_ensure_niveis_seeds_once_and_keeps_org_edits(service):
    assert [n["nivel"] for n in service.list_niveis(ORG)] == [1, 2, 3, 4]
    service.definir_nivel(ORG, 2, prazo_padrao_segundos=None)
    service.ensure_niveis(ORG)
    assert {n["nivel"]: n["prazo_padrao_segundos"] for n in service.list_niveis(ORG)}[2] is None
    assert _new(service, nivel=2)["prazo"] is None


def test_reconcile_detects_drift_and_a_demand_without_events():
    demandas = [{"id": "a", "situacao": "concluido"}, {"id": "b", "situacao": "aberto"}, {"id": "c", "situacao": "aberto"}]
    eventos = [{"demanda_id": "a", "seq": 1, "situacao_para": "aberto"}, {"demanda_id": "a", "seq": 3, "situacao_para": "concluido"},
               {"demanda_id": "b", "seq": 2, "situacao_para": "aberto"}, {"demanda_id": "b", "seq": 4, "situacao_para": "cancelado"}]
    drift = reconcile(demandas, eventos)
    assert [(d.demanda_id, d.situacao, d.situacao_evento) for d in drift] == [("b", "aberto", "cancelado"), ("c", "aberto", None)]


def test_reconcile_holds_over_a_whole_fake_lifecycle(service, fake_store):
    d = _new(service, responsavel=USER)
    service.aguardar_terceiro(ORG, d["id"], ator=USER)
    service.registrar_retorno(ORG, d["id"], "ok", ator=USER)
    service.cancelar(ORG, d["id"], ator=USER)
    assert reconcile(fake_store.tables.select("demandas", ORG), fake_store.tables.select("events", ORG)) == []


def test_unknown_intent_is_a_programming_error(service):
    with pytest.raises(ValueError):
        service.aplicar(ORG, "explodida", "x", ator=USER)
