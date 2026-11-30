"""Social Wiring's notifications agent (`notificacoes-sw`) on the seed `notification_dispatch` organ.

The rendered migration is the generator's output; the catalog is declared on core; the scheduler seam + dispatcher send an
owner's agenda reminder over WhatsApp (Julia's line seam) and email -- with Fakes, nothing leaves the process; the job backs
off when idle; the settings API is strict `== 401` unauthenticated, `== 403` for a non-member and for a non-admin on the
org switch. Seams: the organ's DI + FastAPI dependency overrides; nothing of ours is patched.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from noctusai_lib.domain.notification_catalog import FakeNotificationGate, declared_kinds
from noctusai_lib.domain.notification_dispatch import (
    FakeChannel,
    FakeRecipientPolicy,
    NotificationDispatcher,
    NotificationScheduler,
    Principal,
    Ref,
    build_notification_store,
)
from noctusai_lib.testing.organs import assert_organ_migration_current

from app.modules.notificacoes import catalogo as cat
from app.modules.notificacoes import job, servico
from app.modules.notificacoes.wake import GATE

PRODUCT_DIR = Path(__file__).resolve().parents[2]
ORG = "5b0e8f7a-1c2d-4e3f-9a8b-7c6d5e4f3a2b"
DONO = "11111111-1111-4111-8111-111111111111"
CORRETOR = "22222222-2222-4222-8222-222222222222"
BASE = "/api/notificacoes/envio"


def test_rendered_migration_is_the_generators_output():
    assert_organ_migration_current(PRODUCT_DIR, "notification_dispatch", schema="social_wiring")


def test_catalog_declares_every_tipo_on_core_with_the_agent_as_sender():
    declared = {k.kind for k in declared_kinds("social-wiring")}
    assert {"agenda_lembrete", "tarefa_lembrete", "demanda_prazo_vencendo", "demanda_atribuida"} <= declared
    assert servico.CFG.sender_agent_key == "notificacoes-sw" and servico.CFG.schema == "social_wiring"
    ativos = cat.CATALOGO.ativos_por_padrao()
    assert ativos == {"agenda.lembrete": True, "tarefa.lembrete": True, "demanda.prazo_vencendo": False,
                      "demanda.atribuida": False}


def _world(now):
    store = build_notification_store(servico.CFG, use_fake=True, clock=lambda: now)
    wa, em = FakeChannel("whatsapp"), FakeChannel("email")
    gate = FakeNotificationGate(product="social-wiring")

    async def pacer(_bucket):
        return 0.0

    d = NotificationDispatcher(servico.CFG, cat.CATALOGO, store, channels={"whatsapp": wa, "email": em},
                               policy=FakeRecipientPolicy({(ORG, DONO): "owner", (ORG, CORRETOR): "corretor"}),
                               pacer=pacer, gate=lambda: gate, clock=lambda: now, worker_id="t")
    return store, NotificationScheduler(servico.CFG, cat.CATALOGO, store), d, wa, em


def test_an_agenda_reminder_reaches_the_owner_on_both_channels_and_only_the_owner():
    now = datetime(2026, 12, 1, 15, 0, tzinfo=timezone.utc)
    store, sched, d, wa, em = _world(now)
    for uid, numero in ((DONO, "+5511999998888"), (CORRETOR, "+5511977776666")):
        store.ledger.salvar_preferencias(ORG, {"principal_kind": "user", "principal_id": uid, "canais": ["whatsapp", "email"],
                                               "whatsapp_e164": numero, "email": f"{uid[:4]}@example.com"})
    ctx = {"titulo": "Visita no Ed. Aurora", "quando": "hoje às 14:00"}
    for uid in (DONO, CORRETOR):
        sched.agendar(ORG, Principal.user(uid), now - timedelta(minutes=1), cat.AGENDA_LEMBRETE, Ref("agenda_evento", "e1"),
                      contexto=ctx)
    rel = asyncio.run(d.processar())
    assert rel.resultados == {"enviada": 1, "suprimida:destinatario": 1}  # default switch: owner only
    assert [a for _, a, _ in wa.enviados] == ["+5511999998888"]
    assert wa.enviados[0][2].texto == "*Lembrete da agenda*\nVisita no Ed. Aurora\nhoje às 14:00"
    assert em.enviados[0][2].assunto == "Lembrete: Visita no Ed. Aurora"


def test_job_backs_off_when_there_is_nothing_due_and_wakes_on_scheduling():
    now = datetime.now(timezone.utc)
    store, sched, d, wa, _ = _world(now)
    GATE.wake()
    asyncio.run(job.dispatcher_job(d))
    assert not GATE.due()  # idle: backed off
    servico.wake_dispatcher()
    assert GATE.due()
    GATE.wake()


def test_the_scheduler_seam_is_wired_to_the_store_and_wakes_the_job():
    now = datetime.now(timezone.utc)
    store = build_notification_store(servico.CFG, use_fake=True)
    servico.configurar_store(store)
    try:
        GATE.wake()
        assert GATE.due()
        GATE.idle()
        assert not GATE.due()
        s = servico.get_notification_scheduler()
        s.agendar(ORG, Principal.user(DONO), now + timedelta(hours=1), cat.TAREFA_LEMBRETE, Ref("tarefa", "t1"),
                  contexto={"titulo": "Enviar contrato", "prazo": "amanhã 10:00"})
        assert GATE.due()
        assert len(s.pendentes(ORG, ref=Ref("tarefa", "t1"))) == 1
    finally:
        servico.configurar_store(None)


# -- the settings API ---------------------------------------------------------------------------------------------

class _Core:
    """Core client stand-in answering `org_memberships` (the only table the router reads from core)."""

    def __init__(self, members: dict[str, str]):
        self.members = members

    def table(self, name):
        assert name == "org_memberships", name
        q = SimpleNamespace(filters={})
        core = self

        class _Q:
            def select(self, *_a, **_k):
                return self

            def eq(self, col, val):
                q.filters[col] = val
                return self

            def maybe_single(self):
                return self

            def execute(self):
                role = core.members.get(q.filters.get("user_id"))
                data = {"user_id": q.filters["user_id"], "org_id": q.filters["org_id"], "org_role": role,
                        "status": "active"} if role else None
                return SimpleNamespace(data=data)

        return _Q()


@pytest.fixture
def api():
    from app.dependencies import get_current_user_org
    from app.main import app
    from app.modules.notificacoes.router import get_notificacoes_core, get_notificacoes_store

    store = build_notification_store(servico.CFG, use_fake=True)
    who = {"id": DONO}
    core = _Core({DONO: "owner", CORRETOR: "corretor"})
    app.dependency_overrides[get_current_user_org] = lambda: (SimpleNamespace(id=who["id"]), "tok", ORG)
    app.dependency_overrides[get_notificacoes_store] = lambda: store
    app.dependency_overrides[get_notificacoes_core] = lambda: core
    try:
        yield SimpleNamespace(tc=TestClient(app), who=who, store=store)
    finally:
        for dep in (get_current_user_org, get_notificacoes_store, get_notificacoes_core):
            app.dependency_overrides.pop(dep, None)


def test_unauthenticated_is_strict_401():
    from app.main import app

    tc = TestClient(app)
    assert tc.get(f"{BASE}/catalogo").status_code == 401
    assert tc.get(f"{BASE}/preferencias").status_code == 401
    assert tc.put(f"{BASE}/preferencias", json={}).status_code == 401
    assert tc.get(f"{BASE}/config").status_code == 401
    assert tc.put(f"{BASE}/config", json={"modo": "equipe"}).status_code == 401


def test_a_non_member_is_403_everywhere(api):
    api.who["id"] = "33333333-3333-4333-8333-333333333333"
    assert api.tc.get(f"{BASE}/catalogo").status_code == 403
    assert api.tc.get(f"{BASE}/preferencias").status_code == 403
    assert api.tc.put(f"{BASE}/preferencias", json={}).status_code == 403
    assert api.tc.get(f"{BASE}/config").status_code == 403


def test_a_member_saves_own_preferences_normalised_and_cannot_touch_the_org_switch(api):
    api.who["id"] = CORRETOR
    r = api.tc.put(f"{BASE}/preferencias", json={"canais": ["whatsapp"], "whatsapp": "(11) 99999-8888",
                                                  "silencio_inicio": "22:00", "silencio_fim": "07:00"})
    assert r.status_code == 200, r.text
    d = r.json()["data"]
    assert d["whatsapp"] == "+5511999998888" and d["canais"] == ["whatsapp"] and d["silencio_inicio"] == "22:00"
    assert api.tc.get(f"{BASE}/preferencias").json()["data"]["salvas"] is True
    assert api.tc.put(f"{BASE}/preferencias", json={"whatsapp": "123"}).status_code == 422
    assert api.tc.put(f"{BASE}/preferencias", json={"canal_errado": True}).status_code == 422  # strict body
    assert api.tc.put(f"{BASE}/preferencias", json={"tipos_desligados": ["nao.existe"]}).status_code == 422
    assert api.tc.get(f"{BASE}/config").status_code == 403
    assert api.tc.put(f"{BASE}/config", json={"modo": "equipe"}).status_code == 403


def test_the_owner_reads_the_catalog_and_flips_the_org_switch(api):
    cat_ = api.tc.get(f"{BASE}/catalogo").json()["data"]
    assert cat_["modo"] == "somente_dono" and cat_["remetente"] == "notificacoes-sw"
    by = {t["tipo"]: t for t in cat_["tipos"]}
    assert by["agenda.lembrete"]["ativo_na_org"] is True and by["demanda.atribuida"]["ativo_na_org"] is False
    r = api.tc.put(f"{BASE}/config", json={"modo": "equipe", "tipos": {"demanda.atribuida": True}})
    assert r.status_code == 200, r.text
    assert api.tc.get(f"{BASE}/config").json()["data"]["modo"] == "equipe"
    assert api.tc.put(f"{BASE}/config", json={"modo": "ligado"}).status_code == 422
    assert api.tc.put(f"{BASE}/config", json={"modo": "equipe", "tipos": {"x.y": True}}).status_code == 422
