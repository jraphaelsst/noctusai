"""Google two-way sync against the seed FakeCalendarSyncClient (no live calls): push, pull, echo, conflicts, retry."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from noctusai_lib.integrations.google_calendar import FakeCalendarSyncClient

from app.modules.agenda import google_sync as gs
from app.modules.agenda.google_sync import GoogleSync
from tests.modules.agenda.dados import JOAO, ORG, cal_org, cal_pessoal

UTC = timezone.utc
CONEXAO_ORG = "c0000000-0000-4000-8000-0000000000aa"
CONEXAO_JOAO = "c0000000-0000-4000-8000-0000000000bb"


@pytest.fixture
def google():
    return {"org": FakeCalendarSyncClient(), "joao": FakeCalendarSyncClient()}


@pytest.fixture
def sync(svc, google):
    def fabrica(conexao):
        if conexao["credencial_chave"] == "ausente":
            raise LookupError("sem credencial")
        return google["org" if conexao["escopo"] == "org" else "joao"]

    return GoogleSync(svc, fabrica)


def _conectar(svc, joao, *, cal, conexao_id, escopo, direcao="bidirecional", gcal="primary", chave=None):
    u = svc.uow(ORG, joao)
    if not svc.repo.obter("agenda_google_conexoes", ORG, conexao_id):
        u.inserir("agenda_google_conexoes", {"id": conexao_id, "escopo": escopo, "user_id": JOAO if escopo == "usuario" else None,
                                             "credencial_chave": chave or f"google_calendar{'' if escopo == 'org' else ':usuario:' + JOAO}",
                                             "status": "ativa"})
    vid = f"{conexao_id[:-2]}{'1' if escopo == 'org' else '2'}{len(svc.repo.listar('agenda_google_vinculos', ORG))}"
    u.inserir("agenda_google_vinculos", {"id": vid, "conexao_id": conexao_id, "calendario_id": cal["id"], "google_calendar_id": gcal,
                                         "direcao": direcao, "enviar_convites": "all", "ativo": True})
    u.commit()
    return svc.repo.obter("agenda_google_vinculos", ORG, vid)


def _evento(svc, ator, cal, **kw):
    return svc.criar_compromisso(ORG, ator, {"calendario_id": cal["id"], "titulo": "Visita", "inicio": "2026-12-03T13:00:00+00:00",
                                             "fim": "2026-12-03T14:00:00+00:00", **kw})


def test_push_inserts_then_patches_with_etag(svc, repo, sync, google, joao):
    cal = cal_org(svc, joao)
    v = _conectar(svc, joao, cal=cal, conexao_id=CONEXAO_ORG, escopo="org")
    c = _evento(svc, joao, cal, convidados=[{"email": "cliente@x.com"}], lembretes=[{"metodo": "email", "minutos": 60}],
                conferencia_meet=True, notificar_convidados=None)
    assert sync.drenar() == {"enviadas": 1, "falhas": 0, "mortas": 0, "conflitos": 0, "ignoradas": 0}
    (mapa,) = repo.listar("agenda_compromisso_google", ORG)
    ev = google["org"].event("primary", mapa["google_event_id"])
    assert ev["summary"] == "Visita" and ev["attendees"][0]["email"] == "cliente@x.com"
    assert ev["reminders"] == {"useDefault": False, "overrides": [{"method": "email", "minutes": 60}]}
    assert ev["extendedProperties"]["private"]["noctus_id"] == c["id"]
    assert ev["conferenceData"]["createRequest"]["conferenceSolutionKey"]["type"] == "hangoutsMeet"
    assert google["org"].calls[-1] == ("insert", "primary", None, "all")
    assert repo.listar("agenda_sync_pendencias", ORG)[0]["status"] == "concluida"
    assert repo.eventos("google_enviado")

    svc.atualizar_compromisso(ORG, joao, c["id"], {"titulo": "Visita remarcada"}, enviar_convites="none")
    sync.drenar()
    assert google["org"].calls[-1] == ("patch", "primary", mapa["google_event_id"], "none")
    assert google["org"].event("primary", mapa["google_event_id"])["summary"] == "Visita remarcada"
    assert v["id"] == mapa["vinculo_id"]


def test_pull_skips_our_own_echo(svc, repo, sync, joao):
    cal = cal_org(svc, joao)
    v = _conectar(svc, joao, cal=cal, conexao_id=CONEXAO_ORG, escopo="org")
    _evento(svc, joao, cal)
    sync.drenar()
    n = len(repo.eventos())
    assert sync.puxar(repo.obter("agenda_google_vinculos", ORG, v["id"])) == 0
    assert len([e for e in repo.eventos() if e["intencao"] != "google_importado"]) == n


def test_pull_creates_event_and_task_from_google(svc, repo, sync, google, joao):
    cal = cal_pessoal(svc, joao)
    v = _conectar(svc, joao, cal=cal, conexao_id=CONEXAO_JOAO, escopo="usuario")
    google["joao"].remote_create("primary", {"summary": "Dentista", "start": {"dateTime": "2026-12-04T14:00:00-03:00", "timeZone": "America/Sao_Paulo"},
                                             "end": {"dateTime": "2026-12-04T15:00:00-03:00", "timeZone": "America/Sao_Paulo"},
                                             "attendees": [{"email": "dr@x.com", "responseStatus": "accepted"}]})
    assert sync.puxar(v) == 1
    (c,) = repo.listar("agenda_compromissos", ORG)
    assert (c["titulo"], c["inicio"], c["origem"], c["criado_por_tipo"]) == ("Dentista", "2026-12-04T17:00:00+00:00", "google", "google")
    (t,) = repo.listar("agenda_tarefas", ORG)
    assert t["compromisso_id"] == c["id"] and t["hora"] == "14:00"
    assert repo.listar("agenda_compromisso_convidados", ORG)[0]["resposta"] == "aceito"
    assert not repo.listar("agenda_sync_pendencias", ORG), "an import never echoes back to its own mirror"
    assert repo.eventos("google_importado")
    assert repo.obter("agenda_google_vinculos", ORG, v["id"])["sync_token"]


def test_remote_change_propagates_to_the_other_mirror_not_back(svc, repo, sync, google, joao):
    cal = cal_org(svc, joao)
    v_org = _conectar(svc, joao, cal=cal, conexao_id=CONEXAO_ORG, escopo="org")
    _conectar(svc, joao, cal=cal, conexao_id=CONEXAO_JOAO, escopo="usuario")
    c = _evento(svc, joao, cal)
    sync.drenar()
    gid = repo.listar("agenda_compromisso_google", ORG, {"vinculo_id": v_org["id"]})[0]["google_event_id"]
    google["org"].remote_edit("primary", gid, {"summary": "Editado no Google"})
    sync.puxar(repo.obter("agenda_google_vinculos", ORG, v_org["id"]))
    assert repo.obter("agenda_compromissos", ORG, c["id"])["titulo"] == "Editado no Google"
    assert svc.obter_tarefa(ORG, joao, c["tarefa_id"])["titulo"] == "Editado no Google"
    pend = [p for p in repo.listar("agenda_sync_pendencias", ORG) if p["status"] == "pendente"]
    assert [p["vinculo_id"] for p in pend] != [] and all(p["vinculo_id"] != v_org["id"] for p in pend)
    sync.drenar()
    joao_gid = repo.listar("agenda_compromisso_google", ORG, {"vinculo_id": pend[0]["vinculo_id"]})[0]["google_event_id"]
    assert google["joao"].event("primary", joao_gid)["summary"] == "Editado no Google"


def test_pull_cancelled_deletes_locally(svc, repo, sync, google, joao):
    cal = cal_org(svc, joao)
    v = _conectar(svc, joao, cal=cal, conexao_id=CONEXAO_ORG, escopo="org")
    c = _evento(svc, joao, cal)
    sync.drenar()
    sync.puxar(repo.obter("agenda_google_vinculos", ORG, v["id"]))  # first pull: takes the syncToken (echo skipped)
    gid = repo.listar("agenda_compromisso_google", ORG)[0]["google_event_id"]
    google["org"].delete("primary", gid)
    sync.puxar(repo.obter("agenda_google_vinculos", ORG, v["id"]))
    assert repo.obter("agenda_compromissos", ORG, c["id"]).get("excluido_em")
    assert repo.obter("agenda_tarefas", ORG, c["tarefa_id"]).get("excluida_em")
    assert not repo.listar("agenda_compromisso_google", ORG)


def test_expired_sync_token_restarts_with_full_window(svc, repo, sync, google, joao):
    cal = cal_pessoal(svc, joao)
    v = _conectar(svc, joao, cal=cal, conexao_id=CONEXAO_JOAO, escopo="usuario")
    sync.puxar(v)
    google["joao"].remote_create("primary", {"summary": "Novo", "start": {"dateTime": "2026-12-05T10:00:00+00:00"},
                                             "end": {"dateTime": "2026-12-05T11:00:00+00:00"}})
    google["joao"].expire_tokens()
    assert sync.puxar(repo.obter("agenda_google_vinculos", ORG, v["id"])) == 1


def test_recurring_series_and_instance_override_push(svc, repo, sync, google, joao):
    cal = cal_org(svc, joao)
    _conectar(svc, joao, cal=cal, conexao_id=CONEXAO_ORG, escopo="org")
    s = _evento(svc, joao, cal, titulo="Semanal", inicio="2026-12-07T12:00:00+00:00", fim="2026-12-07T13:00:00+00:00",
                rrule="FREQ=WEEKLY;COUNT=4")
    sync.drenar()
    gid = repo.listar("agenda_compromisso_google", ORG, {"compromisso_id": s["id"]})[0]["google_event_id"]
    assert google["org"].event("primary", gid)["recurrence"] == ["RRULE:FREQ=WEEKLY;COUNT=4"]
    svc.excluir_compromisso(ORG, joao, s["id"], escopo="este", ocorrencia="2026-12-14T12:00:00+00:00")
    ov = svc.atualizar_compromisso(ORG, joao, s["id"], {"titulo": "Especial"}, escopo="este", ocorrencia="2026-12-21T12:00:00+00:00")
    sync.drenar()
    assert google["org"].event("primary", gid)["recurrence"] == ["RRULE:FREQ=WEEKLY;COUNT=4", "EXDATE:20261214T120000Z"]
    inst = google["org"].event("primary", f"{gid}_20261221T120000Z")
    assert inst["summary"] == "Especial" and inst["recurringEventId"] == gid
    assert repo.listar("agenda_compromisso_google", ORG, {"compromisso_id": ov["id"]})[0]["google_event_id"] == f"{gid}_20261221T120000Z"


def test_etag_conflict_newer_google_side_wins(svc, repo, sync, google, joao, relogio):
    relogio.agora = datetime.now(UTC) - timedelta(hours=1)
    cal = cal_org(svc, joao)
    _conectar(svc, joao, cal=cal, conexao_id=CONEXAO_ORG, escopo="org")
    c = _evento(svc, joao, cal)
    sync.drenar()
    gid = repo.listar("agenda_compromisso_google", ORG)[0]["google_event_id"]
    svc.atualizar_compromisso(ORG, joao, c["id"], {"titulo": "Local (mais antigo)"})
    google["org"].remote_edit("primary", gid, {"summary": "Google (mais novo)"})  # updated = real now > local clock
    tally = sync.drenar()
    assert tally["conflitos"] == 1
    assert repo.obter("agenda_compromissos", ORG, c["id"])["titulo"] == "Google (mais novo)"
    (ev,) = repo.eventos("google_conflito")
    assert ev["dados"]["vencedor"] == "google"


def test_etag_conflict_newer_local_side_wins(svc, repo, sync, google, joao, relogio):
    relogio.agora = datetime.now(UTC) - timedelta(hours=1)
    cal = cal_org(svc, joao)
    _conectar(svc, joao, cal=cal, conexao_id=CONEXAO_ORG, escopo="org")
    c = _evento(svc, joao, cal)
    sync.drenar()
    gid = repo.listar("agenda_compromisso_google", ORG)[0]["google_event_id"]
    google["org"].remote_edit("primary", gid, {"summary": "Google (mais antigo)"})
    relogio.agora = datetime.now(UTC) + timedelta(hours=1)
    svc.atualizar_compromisso(ORG, joao, c["id"], {"titulo": "Local (mais novo)"})
    assert sync.drenar()["conflitos"] == 1
    assert google["org"].event("primary", gid)["summary"] == "Local (mais novo)"
    assert repo.eventos("google_conflito")[0]["dados"]["vencedor"] == "plataforma"


def test_failure_backs_off_then_dies_loudly(svc, repo, sync, joao, relogio):
    cal = cal_org(svc, joao)
    _conectar(svc, joao, cal=cal, conexao_id=CONEXAO_ORG, escopo="org", chave="ausente")
    _evento(svc, joao, cal)
    assert sync.drenar()["falhas"] == 1
    (p,) = repo.listar("agenda_sync_pendencias", ORG)
    assert p["tentativas"] == 1 and p["status"] == "pendente" and "sem credencial" in p["ultimo_erro"]
    assert repo.obter("agenda_google_conexoes", ORG, CONEXAO_ORG)["status"] == "erro"
    assert sync.drenar()["falhas"] == 0, "not due yet: backoff holds it"
    for _ in range(gs.MAX_TENTATIVAS):
        relogio.agora += timedelta(hours=8)
        sync.drenar()
    (p,) = repo.listar("agenda_sync_pendencias", ORG)
    assert p["status"] == "morta" and p["tentativas"] == gs.MAX_TENTATIVAS
    assert repo.eventos("google_falhou")


def test_backoff_is_bounded_with_jitter():
    assert gs.backoff(1, rnd=lambda: 0.5) == timedelta(seconds=120)
    assert gs.backoff(20, rnd=lambda: 1.0) == timedelta(seconds=6 * 3600 * 1.2)
    assert gs.backoff(3, rnd=lambda: 0.0) == timedelta(seconds=480 * 0.8)


def test_receive_only_mirror_is_never_pushed(svc, repo, sync, joao):
    cal = cal_org(svc, joao)
    _conectar(svc, joao, cal=cal, conexao_id=CONEXAO_ORG, escopo="org", direcao="receber")
    _evento(svc, joao, cal)
    assert not repo.listar("agenda_sync_pendencias", ORG)
