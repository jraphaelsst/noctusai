"""AgendaService — link rules (task ⇄ event), EOA intent log, unit-of-work, recurrence edits, reminders, ownership."""
from __future__ import annotations

from datetime import datetime, timezone

import pytest

from app.modules.agenda.repo import ConflitoVersao
from app.modules.agenda.service import AgendaErro, Ator
from tests.modules.agenda.dados import JOAO, MARIA, ORG, cal_org, cal_pessoal, lista_pessoal

UTC = timezone.utc


def _evento(svc, ator, cal, **kw):
    dados = {"calendario_id": cal["id"], "titulo": "Visita", "inicio": "2026-12-03T13:00:00+00:00",
             "fim": "2026-12-03T14:00:00+00:00", **kw}
    return svc.criar_compromisso(ORG, ator, dados)


# ── defaults + ownership ─────────────────────────────────────────────────────
def test_first_touch_creates_org_and_personal_defaults(svc, repo, joao):
    cals = svc.listar_calendarios(ORG, joao)
    assert {(c["dono_tipo"], c["padrao"]) for c in cals} == {("org", True), ("usuario", True)}
    assert {x["dono_tipo"] for x in svc.listar_listas(ORG, joao)} == {"org", "usuario"}
    assert {e["intencao"] for e in repo.eventos()} == {"calendario_criado", "lista_criada"}
    svc.listar_calendarios(ORG, joao)  # idempotent
    assert len(repo.listar("agenda_calendarios", ORG)) == 2


def test_personal_calendar_is_invisible_to_another_user(svc, joao, maria):
    meu = cal_pessoal(svc, joao)
    assert meu["id"] not in {c["id"] for c in svc.listar_calendarios(ORG, maria)}
    with pytest.raises(AgendaErro) as e:
        _evento(svc, maria, meu)
    assert e.value.status == 404


def test_private_event_hidden_from_other_members_on_org_calendar(svc, joao, maria):
    cal = cal_org(svc, joao)
    c = _evento(svc, joao, cal, visibilidade="privado")
    ini, fim = datetime(2026, 12, 1, tzinfo=UTC), datetime(2026, 12, 8, tzinfo=UTC)
    assert c["id"] in {i["id"] for i in svc.janela(ORG, joao, ini, fim)["itens"]}
    assert c["id"] not in {i["id"] for i in svc.janela(ORG, maria, ini, fim)["itens"]}
    with pytest.raises(AgendaErro):
        svc.obter_compromisso(ORG, maria, c["id"])


# ── event → task link ────────────────────────────────────────────────────────
def test_event_creates_linked_task_in_one_transaction(svc, repo, joao):
    svc.listar_calendarios(ORG, joao)
    antes = repo.chamadas_aplicar
    c = _evento(svc, joao, cal_pessoal(svc, joao), descricao="levar chaves")
    assert repo.chamadas_aplicar == antes + 1
    t = svc.obter_tarefa(ORG, joao, c["tarefa_id"])
    assert (t["titulo"], t["notas"], t["data"], t["hora"], t["duracao_minutos"]) == ("Visita", "levar chaves", "2026-12-03", "10:00", 60)
    assert t["lista_id"] == lista_pessoal(svc, joao)["id"]
    assert [e["intencao"] for e in repo.eventos() if e["intencao"] in ("compromisso_criado", "tarefa_criada", "tarefa_vinculada")] == [
        "compromisso_criado", "tarefa_criada", "tarefa_vinculada"]
    assert all(e["ator_id"] == JOAO and e["origem"] == "plataforma" for e in repo.eventos("compromisso_criado"))


def test_calendar_without_criar_tarefas_creates_no_task(svc, joao):
    cal = svc.criar_calendario(ORG, joao, {"nome": "Só agenda", "criar_tarefas": False})
    assert _evento(svc, joao, cal)["tarefa_id"] is None


def test_editing_event_updates_task_and_moving_keeps_link(svc, joao):
    c = _evento(svc, joao, cal_pessoal(svc, joao))
    svc.atualizar_compromisso(ORG, joao, c["id"], {"titulo": "Visita 2", "inicio": "2026-12-04T15:00:00+00:00",
                                                    "fim": "2026-12-04T15:30:00+00:00"})
    t = svc.obter_tarefa(ORG, joao, c["tarefa_id"])
    assert (t["titulo"], t["data"], t["hora"], t["duracao_minutos"]) == ("Visita 2", "2026-12-04", "12:00", 30)


def test_deleting_event_deletes_task(svc, repo, joao):
    c = _evento(svc, joao, cal_pessoal(svc, joao))
    svc.excluir_compromisso(ORG, joao, c["id"])
    assert repo.obter("agenda_tarefas", ORG, c["tarefa_id"])["excluida_em"]
    with pytest.raises(AgendaErro):
        svc.obter_tarefa(ORG, joao, c["tarefa_id"])
    assert repo.eventos("compromisso_excluido") and repo.eventos("tarefa_excluida")


def test_all_day_event_gives_date_only_task(svc, joao):
    c = _evento(svc, joao, cal_pessoal(svc, joao), dia_inteiro=True, inicio="2026-12-05T10:00:00+00:00", fim="2026-12-05T10:00:00+00:00")
    assert (c["inicio"], c["fim"]) == ("2026-12-05T03:00:00+00:00", "2026-12-06T03:00:00+00:00")
    t = svc.obter_tarefa(ORG, joao, c["tarefa_id"])
    assert (t["data"], t["hora"]) == ("2026-12-05", None)


# ── task → event link ────────────────────────────────────────────────────────
def test_task_with_date_and_time_creates_event(svc, joao):
    t = svc.criar_tarefa(ORG, joao, {"lista_id": lista_pessoal(svc, joao)["id"], "titulo": "Ligar", "data": "2026-12-03",
                                     "hora": "09:30", "duracao_minutos": 15})
    c = svc.obter_compromisso(ORG, joao, t["compromisso_id"])
    assert (c["inicio"], c["fim"], c["dia_inteiro"], c["origem"]) == ("2026-12-03T12:30:00+00:00", "2026-12-03T12:45:00+00:00", False, "tarefa")
    assert c["calendario_id"] == cal_pessoal(svc, joao)["id"] and c["tarefa_id"] == t["id"]


def test_task_with_date_only_creates_all_day_free_event(svc, joao):
    t = svc.criar_tarefa(ORG, joao, {"lista_id": lista_pessoal(svc, joao)["id"], "titulo": "Pagar", "data": "2026-12-03"})
    c = svc.obter_compromisso(ORG, joao, t["compromisso_id"])
    assert c["dia_inteiro"] and c["disponibilidade"] == "livre"


def test_task_without_date_has_no_event_until_dated_and_clearing_date_removes_it(svc, repo, joao):
    t = svc.criar_tarefa(ORG, joao, {"lista_id": lista_pessoal(svc, joao)["id"], "titulo": "Algum dia"})
    assert t["compromisso_id"] is None
    t = svc.atualizar_tarefa(ORG, joao, t["id"], {"data": "2026-12-10", "hora": "14:00"})
    cid = t["compromisso_id"]
    assert svc.obter_compromisso(ORG, joao, cid)["inicio"] == "2026-12-10T17:00:00+00:00"
    t = svc.atualizar_tarefa(ORG, joao, t["id"], {"data": None, "hora": None})
    assert t["compromisso_id"] is None and repo.obter("agenda_compromissos", ORG, cid)["excluido_em"]
    assert repo.eventos("tarefa_desvinculada")


def test_completing_task_marks_event_and_subtasks(svc, repo, joao):
    lista = lista_pessoal(svc, joao)
    t = svc.criar_tarefa(ORG, joao, {"lista_id": lista["id"], "titulo": "Mãe", "data": "2026-12-03"})
    sub = svc.criar_tarefa(ORG, joao, {"lista_id": lista["id"], "titulo": "Filha", "pai_id": t["id"]})
    svc.concluir_tarefa(ORG, joao, t["id"], True)
    assert repo.obter("agenda_compromissos", ORG, t["compromisso_id"])["concluido_em"]
    assert repo.obter("agenda_tarefas", ORG, sub["id"])["concluida_em"]
    svc.concluir_tarefa(ORG, joao, t["id"], False)
    assert repo.obter("agenda_compromissos", ORG, t["compromisso_id"])["concluido_em"] is None
    assert [e["intencao"] for e in repo.eventos() if e["entidade_id"] == t["id"] and e["intencao"].startswith("tarefa_")][-2:] == [
        "tarefa_concluida", "tarefa_reaberta"]


def test_deleting_task_deletes_event(svc, repo, joao):
    t = svc.criar_tarefa(ORG, joao, {"lista_id": lista_pessoal(svc, joao)["id"], "titulo": "X", "data": "2026-12-03"})
    svc.excluir_tarefa(ORG, joao, t["id"])
    assert repo.obter("agenda_compromissos", ORG, t["compromisso_id"])["excluido_em"]


# ── tasks: ordering + grouping ───────────────────────────────────────────────
def test_reorder_uses_fractional_positions(svc, joao):
    lista = lista_pessoal(svc, joao)["id"]
    a, b, c = (svc.criar_tarefa(ORG, joao, {"lista_id": lista, "titulo": n}) for n in "abc")
    svc.reordenar_tarefa(ORG, joao, c["id"], depois_de=a["id"])
    assert [t["titulo"] for t in svc.listar_tarefas(ORG, joao, lista)] == ["a", "c", "b"]
    svc.reordenar_tarefa(ORG, joao, b["id"], depois_de=None)
    assert [t["titulo"] for t in svc.listar_tarefas(ORG, joao, lista)] == ["b", "a", "c"]


def test_tasks_grouped_by_day_ordered_by_time(svc, joao):
    lista = lista_pessoal(svc, joao)["id"]
    svc.criar_tarefa(ORG, joao, {"lista_id": lista, "titulo": "tarde", "data": "2026-12-03", "hora": "15:00"})
    svc.criar_tarefa(ORG, joao, {"lista_id": lista, "titulo": "dia", "data": "2026-12-03"})
    svc.criar_tarefa(ORG, joao, {"lista_id": lista, "titulo": "manhã", "data": "2026-12-03", "hora": "08:00"})
    svc.criar_tarefa(ORG, joao, {"lista_id": lista, "titulo": "outro", "data": "2026-12-04"})
    svc.criar_tarefa(ORG, joao, {"lista_id": lista, "titulo": "solta"})
    out = svc.tarefas_por_dia(ORG, joao, datetime(2026, 12, 1).date(), datetime(2026, 12, 7).date())
    assert [d["data"] for d in out["dias"]] == ["2026-12-03", "2026-12-04"]
    assert [t["titulo"] for t in out["dias"][0]["tarefas"]] == ["manhã", "tarde", "dia"]
    assert [t["titulo"] for t in out["sem_data"]] == ["solta"]


def test_hour_without_date_is_refused(svc, joao):
    with pytest.raises(AgendaErro) as e:
        svc.criar_tarefa(ORG, joao, {"lista_id": lista_pessoal(svc, joao)["id"], "titulo": "x", "hora": "10:00"})
    assert e.value.status == 422


# ── concurrency ──────────────────────────────────────────────────────────────
def test_stale_version_is_a_conflict(svc, joao):
    c = _evento(svc, joao, cal_pessoal(svc, joao))
    svc.atualizar_compromisso(ORG, joao, c["id"], {"titulo": "A"}, versao=c["versao"])
    with pytest.raises(ConflitoVersao):
        svc.atualizar_compromisso(ORG, joao, c["id"], {"titulo": "B"}, versao=c["versao"])


def test_failed_unit_of_work_writes_nothing(svc, repo, joao):
    c = _evento(svc, joao, cal_pessoal(svc, joao))
    n = len(repo.eventos())
    with pytest.raises(ConflitoVersao):
        svc.atualizar_compromisso(ORG, joao, c["id"], {"titulo": "B"}, versao=99)
    assert len(repo.eventos()) == n and repo.obter("agenda_compromissos", ORG, c["id"])["titulo"] == "Visita"


# ── recurrence ───────────────────────────────────────────────────────────────
def _serie(svc, joao):
    return _evento(svc, joao, cal_pessoal(svc, joao), titulo="Reunião", inicio="2026-12-07T12:00:00+00:00",
                   fim="2026-12-07T13:00:00+00:00", rrule="FREQ=WEEKLY;BYDAY=MO;COUNT=4")


def test_series_range_query_returns_occurrences(svc, joao):
    s = _serie(svc, joao)
    itens = svc.janela(ORG, joao, datetime(2026, 12, 1, tzinfo=UTC), datetime(2027, 1, 31, tzinfo=UTC))["itens"]
    assert [i["ocorrencia"] for i in itens if i["id"] == s["id"]] == [
        "2026-12-07T12:00:00+00:00", "2026-12-14T12:00:00+00:00", "2026-12-21T12:00:00+00:00", "2026-12-28T12:00:00+00:00"]
    assert s["termina_em"] == "2026-12-28T13:00:00+00:00"


def test_edit_this_occurrence_creates_override(svc, repo, joao):
    s = _serie(svc, joao)
    ov = svc.atualizar_compromisso(ORG, joao, s["id"], {"titulo": "Remarcada", "inicio": "2026-12-15T18:00:00+00:00",
                                                        "fim": "2026-12-15T19:00:00+00:00"},
                                   escopo="este", ocorrencia="2026-12-14T12:00:00+00:00")
    assert ov["serie_id"] == s["id"] and ov["original_inicio"] == "2026-12-14T12:00:00+00:00"
    itens = svc.janela(ORG, joao, datetime(2026, 12, 13, tzinfo=UTC), datetime(2026, 12, 20, tzinfo=UTC))["itens"]
    assert [(i["titulo"], i["inicio"]) for i in itens] == [("Remarcada", "2026-12-15T18:00:00+00:00")]
    assert repo.eventos("ocorrencia_alterada")


def test_delete_this_occurrence_adds_exdate(svc, joao):
    s = _serie(svc, joao)
    svc.excluir_compromisso(ORG, joao, s["id"], escopo="este", ocorrencia="2026-12-21T12:00:00+00:00")
    itens = svc.janela(ORG, joao, datetime(2026, 12, 1, tzinfo=UTC), datetime(2027, 1, 31, tzinfo=UTC))["itens"]
    assert "2026-12-21T12:00:00+00:00" not in {i["ocorrencia"] for i in itens}


def test_this_and_following_splits_the_series(svc, repo, joao):
    s = _serie(svc, joao)
    nova = svc.atualizar_compromisso(ORG, joao, s["id"], {"titulo": "Nova fase"}, escopo="seguintes",
                                     ocorrencia="2026-12-21T12:00:00+00:00")
    antiga = repo.obter("agenda_compromissos", ORG, s["id"])
    assert "UNTIL=20261221T115959Z" in antiga["rrule"] and nova["rrule"] == "RRULE:FREQ=WEEKLY;BYDAY=MO;COUNT=2"
    itens = svc.janela(ORG, joao, datetime(2026, 12, 1, tzinfo=UTC), datetime(2027, 1, 31, tzinfo=UTC))["itens"]
    assert [i["titulo"] for i in itens] == ["Reunião", "Reunião", "Nova fase", "Nova fase"]
    assert repo.eventos("serie_dividida")


def test_unknown_occurrence_is_refused(svc, joao):
    s = _serie(svc, joao)
    with pytest.raises(AgendaErro) as e:
        svc.atualizar_compromisso(ORG, joao, s["id"], {"titulo": "x"}, escopo="este", ocorrencia="2026-12-08T12:00:00+00:00")
    assert e.value.status == 422


# ── RSVP ─────────────────────────────────────────────────────────────────────
def test_rsvp_by_invited_user_only(svc, repo, joao, maria):
    c = _evento(svc, joao, cal_org(svc, joao), convidados=[{"email": "maria@x.com", "user_id": MARIA}])
    svc.responder_rsvp(ORG, maria, c["id"], "aceito")
    g = repo.listar("agenda_compromisso_convidados", ORG, {"compromisso_id": c["id"]})[0]
    assert g["resposta"] == "aceito" and g["respondido_em"]
    with pytest.raises(AgendaErro) as e:
        svc.responder_rsvp(ORG, Ator("usuario", "33333333-3333-4333-8333-333333333333"), c["id"], "aceito")
    assert e.value.status == 403


# ── reminders seam ───────────────────────────────────────────────────────────
def test_event_reminders_are_requested_through_the_seam(svc, sched, joao, maria):
    c = _evento(svc, joao, cal_org(svc, joao), lembretes=[{"metodo": "whatsapp", "minutos": 30}, {"metodo": "email", "minutos": 1440}],
                convidados=[{"email": "maria@x.com", "user_id": MARIA}])
    pedidos = sorted(sched.pedidos.values(), key=lambda p: (p.quando, p.principal.id))
    assert {(p.principal.id, p.canais, p.tipo) for p in pedidos} == {
        (JOAO, ("whatsapp",), "agenda.lembrete"), (MARIA, ("whatsapp",), "agenda.lembrete"),
        (JOAO, ("email",), "agenda.lembrete"), (MARIA, ("email",), "agenda.lembrete")}
    wa = next(p for p in pedidos if p.canais == ("whatsapp",))
    assert wa.quando == datetime(2026, 12, 3, 12, 30, tzinfo=UTC)
    assert wa.ref == f"agenda:compromisso:{c['id']}:2026-12-03T13:00:00+00:00:whatsapp:30"
    # maria declines → her reminders are dropped on the re-plan
    svc.responder_rsvp(ORG, maria, c["id"], "recusado")
    assert {p.principal.id for p in sched.pedidos.values()} == {JOAO}
    # deleting the event cancels everything of it
    svc.excluir_compromisso(ORG, joao, c["id"])
    assert not sched.pedidos and f"agenda:compromisso:{c['id']}:" in sched.cancelados


def test_task_reminder_date_only_fires_relative_to_9am_local(svc, sched, joao):
    t = svc.criar_tarefa(ORG, joao, {"lista_id": lista_pessoal(svc, joao)["id"], "titulo": "Pagar", "data": "2026-12-03",
                                     "lembretes": [{"metodo": "popup", "minutos": 60}]})
    (p,) = sched.pedidos.values()
    assert (p.tipo, p.canais, p.quando) == ("tarefa.lembrete", ("app",), datetime(2026, 12, 3, 11, 0, tzinfo=UTC))
    assert p.ref == f"agenda:tarefa:{t['id']}:popup:60"
    svc.concluir_tarefa(ORG, joao, t["id"], True)
    assert not sched.pedidos


def test_series_reminders_only_within_horizon(svc, sched, joao):
    _evento(svc, joao, cal_pessoal(svc, joao), inicio="2026-12-02T12:00:00+00:00", fim="2026-12-02T13:00:00+00:00",
            rrule="FREQ=DAILY", lembretes=[{"metodo": "popup", "minutos": 10}])
    assert len(sched.pedidos) == 14


def test_reminder_dispatch_failure_does_not_undo_the_write(svc, repo, joao, caplog):
    class Quebrado:
        def cancelar(self, prefixo):
            raise RuntimeError("dispatcher fora")

        def agendar(self, *a):
            raise AssertionError("unreachable")

    svc.scheduler = Quebrado()
    c = _evento(svc, joao, cal_pessoal(svc, joao), lembretes=[{"metodo": "popup", "minutos": 10}])
    assert repo.obter("agenda_compromissos", ORG, c["id"])
    assert "falha ao agendar lembretes" in caplog.text


def test_unconfigured_scheduler_warns_never_silent(caplog):
    from app.modules.agenda.lembretes import Principal, SchedulerSemDispatcher

    SchedulerSemDispatcher().agendar(Principal("usuario", JOAO), datetime(2026, 12, 3, tzinfo=UTC), "agenda.lembrete", "ref", ["email"])
    assert "NOC-REMEDIATE[agenda-notification-dispatcher]" in caplog.text


# ── outbox ───────────────────────────────────────────────────────────────────
def test_writes_enqueue_push_for_active_sending_mirrors_only(svc, repo, joao):
    cal = cal_pessoal(svc, joao)
    u = svc.uow(ORG, joao)
    u.inserir("agenda_google_conexoes", {"id": "c0000000-0000-4000-8000-000000000001", "escopo": "usuario", "user_id": JOAO,
                                         "credencial_chave": "k", "status": "ativa"})
    for vid, direcao in (("v0000000-0000-4000-8000-000000000001", "bidirecional"), ("v0000000-0000-4000-8000-000000000002", "receber")):
        u.inserir("agenda_google_vinculos", {"id": vid, "conexao_id": "c0000000-0000-4000-8000-000000000001", "calendario_id": cal["id"],
                                             "google_calendar_id": vid, "direcao": direcao, "enviar_convites": "externalOnly", "ativo": True})
    u.commit()
    c = _evento(svc, joao, cal)
    pend = repo.listar("agenda_sync_pendencias", ORG)
    assert [(p["vinculo_id"], p["operacao"], p["enviar_convites"], p["versao"]) for p in pend] == [
        ("v0000000-0000-4000-8000-000000000001", "enviar", "externalOnly", 1)]
    svc.atualizar_compromisso(ORG, joao, c["id"], {"titulo": "y"}, enviar_convites="none")
    (p,) = repo.listar("agenda_sync_pendencias", ORG)
    assert (p["versao"], p["enviar_convites"]) == (2, "none")
