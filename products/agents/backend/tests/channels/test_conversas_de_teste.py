"""Test conversations of an agent in evaluation mode (owner 2026-12-05): the panel's read model + Retomar + Reiniciar, and the
"N aberta(s)" counter that must not hide a paused / concluded conversation. The REAL app + the shared Fake stores of the ``chan``
harness bound through ``dependency_overrides``: nothing of ours is patched."""
from __future__ import annotations

from uuid import uuid4

import pytest

from app.stores.agent_controles import AVALIACAO_NUMEROS_MAX  # noqa: F401 — the allow-list is the real store's
from tests.channels.conftest import CONNECTION_ID, chan, turn_body  # noqa: F401 — fixture
from tests.routers.conftest import DEFAULT_ORG_ID, DEFAULT_USER_ID, seed_org_role

TESTE = "+5511999990000"      # the default contact of turn_body: on the allow-list
LEAD_REAL = "+5511444440000"   # a real lead: NOT on the allow-list
KEY = "julia"
URL = f"/api/studio/plataforma/agentes/{KEY}/conversas-de-teste"


@pytest.fixture
def painel(chan):
    chan.seed_agent()
    chan.controles.set_contatos_permitidos(chan.org_id, chan.agent.id, numeros=[TESTE], actor=DEFAULT_USER_ID)
    return chan


def _conversa(painel, **kw):
    """Open the test number's thread through the real turn endpoint; returns the thread id."""
    r = painel.turn(turn_body("Oi, quero um apartamento", **kw))
    assert r.json()["status"] == "respondido", r.text
    return r.json()["thread_id"]


def _lista(painel) -> dict:
    r = painel.client.get(URL)
    assert r.status_code == 200, r.text
    return r.json()


def _estado(painel, thread_id):
    from uuid import UUID

    return painel.threads.get_participante(painel.org_id, UUID(thread_id), painel.agent.id)


def _move(painel, thread_id, para, motivo=None):
    from uuid import UUID

    assert painel.threads.transicionar(
        painel.org_id, UUID(thread_id), painel.agent.id, de=("ativo", "pausado", "concluido", "encerrado"), para=para,
        ator_tipo="sistema", motivo=motivo)


# ── boundary ────────────────────────────────────────────────────────────────

ROTAS = [("GET", URL), ("POST", f"{URL}/{uuid4()}/retomar"), ("POST", f"{URL}/{uuid4()}/reiniciar")]


@pytest.mark.parametrize("method,url", ROTAS)
def test_no_credentials_is_exactly_401(painel, method, url):
    assert painel.client.raw().request(method, url).status_code == 401


@pytest.mark.parametrize("method,url", ROTAS)
def test_a_non_platform_admin_is_exactly_403_and_nothing_moves(painel, method, url):
    tid = _conversa(painel)
    _move(painel, tid, "pausado", "pedido_humano")
    seed_org_role(painel.client, role="member")
    alvo = url.replace(url.split("/")[-2], tid) if method == "POST" else url
    resp = getattr(painel.client, method.lower())(alvo)
    assert resp.status_code == 403 and resp.json()["code"] == "platform_admin_required"
    assert _estado(painel, tid).estado == "pausado"


def test_a_channel_token_is_not_an_admin_session(painel):
    with painel.as_token():
        assert painel.request("GET", URL).status_code == 403


# ── the read model ──────────────────────────────────────────────────────────


def test_a_number_without_a_conversation_is_listed_once_with_no_thread(painel):
    body = _lista(painel)
    assert [n["numero"] for n in body["numeros"]] == [TESTE]
    (c,) = body["conversas"]
    assert (c["numero"], c["thread_id"], c["estado"], c["pode_retomar"], c["pode_reiniciar"]) == (TESTE, None, None, False, False)
    assert "abre uma conversa nova" in c["significado"]


def test_a_paused_conversation_says_who_paused_it_since_when_and_what_it_means(painel):
    tid = _conversa(painel)
    _move(painel, tid, "pausado", "pedido_humano")
    (c,) = _lista(painel)["conversas"]
    assert (c["thread_id"], c["estado"], c["motivo"]) == (tid, "pausado", "pedido_humano")
    assert c["desde"] and c["ultima_mensagem_em"]
    assert c["significado"].startswith("Pausada: um humano assumiu") and "pediu para falar com uma pessoa" in c["significado"]
    assert c["pode_retomar"] and c["pode_reiniciar"]


def test_a_concluded_conversation_explains_why_the_agent_is_silent(painel):
    tid = _conversa(painel)
    _move(painel, tid, "concluido", "qualificacao_concluida")
    (c,) = _lista(painel)["conversas"]
    assert c["estado"] == "concluido"
    assert "não responde mais nesta conversa" in c["significado"]
    assert _lista(painel)["resumo"] == {"abertas": 0, "pausadas": 0, "concluidas": 1, "encerradas": 0}


def test_a_real_lead_never_appears_in_the_panel(painel):
    lead = painel.threads.upsert_lead_ref(painel.org_id, "real-1", contato={"nome": "Cliente"})
    painel.rt.stores.conversations.create_channel(
        painel.org_id, painel.agent.id, "whatsapp", {"connection_id": str(CONNECTION_ID), "chat_id": "c-real"},
        {"phone_e164": LEAD_REAL}, lead_ref_id=lead.id)
    assert [c["thread_id"] for c in _lista(painel)["conversas"]] == [None]


# ── the counter ─────────────────────────────────────────────────────────────


def test_the_open_counter_does_not_hide_paused_or_concluded_conversations(painel):
    tid = _conversa(painel)
    ctl = painel.client.get(f"/api/studio/agents/{KEY}/controle").json()
    assert (ctl["threads_abertas"], ctl["threads_pausadas"], ctl["threads_concluidas"]) == (1, 0, 0)
    _move(painel, tid, "pausado", "pedido_humano")
    ctl = painel.client.get(f"/api/studio/agents/{KEY}/controle").json()
    assert (ctl["threads_abertas"], ctl["threads_pausadas"], ctl["threads_concluidas"]) == (0, 1, 0)
    _move(painel, tid, "concluido")
    ctl = painel.client.get(f"/api/studio/agents/{KEY}/controle").json()
    assert (ctl["threads_abertas"], ctl["threads_pausadas"], ctl["threads_concluidas"]) == (0, 0, 1)


# ── Retomar ─────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("estado", ["pausado", "concluido"])
def test_retomar_brings_the_agent_back_and_the_next_message_is_answered(painel, estado):
    tid = _conversa(painel)
    _move(painel, tid, estado, "pedido_humano")
    painel.rt.stores.messages.add(
        painel.org_id, __import__("uuid").UUID(tid), "humano", "Oi, aqui e a equipe", autor_user_id=__import__("uuid").uuid4())
    assert painel.turn(turn_body("Alguém aí?", ids=["x1"])).json()["status"] in (
        "conversa_pausada", "conversa_com_outro_responsavel")
    resp = painel.client.post(f"{URL}/{tid}/retomar")
    assert resp.status_code == 200, resp.text
    assert [c["estado"] for c in resp.json()["conversas"]] == ["ativo"]
    ev = painel.threads.list_eventos(painel.org_id, __import__("uuid").UUID(tid))[-1]
    assert (ev.para, ev.motivo, ev.ator_tipo, ev.ator_id) == ("ativo", "teste_retomado", "usuario", DEFAULT_USER_ID)
    assert painel.turn(turn_body("Voltei", ids=["x2"])).json()["status"] == "respondido"


def test_retomar_an_active_conversation_is_a_no_op_without_a_new_event(painel):
    from uuid import UUID

    tid = _conversa(painel)
    antes = len(painel.threads.list_eventos(painel.org_id, UUID(tid)))
    assert painel.client.post(f"{URL}/{tid}/retomar").status_code == 200
    assert len(painel.threads.list_eventos(painel.org_id, UUID(tid))) == antes


def test_retomar_refuses_a_conversation_of_a_number_outside_the_allow_list(painel):
    lead = painel.threads.upsert_lead_ref(painel.org_id, "real-1", contato={"nome": "Cliente"})
    t = painel.rt.stores.conversations.create_channel(
        painel.org_id, painel.agent.id, "whatsapp", {"connection_id": str(CONNECTION_ID), "chat_id": "c-real"},
        {"phone_e164": LEAD_REAL}, lead_ref_id=lead.id)
    painel.threads.add_participante(painel.org_id, t.id, painel.agent.id)
    _move(painel, str(t.id), "pausado", "pedido_humano")
    for acao in ("retomar", "reiniciar"):
        resp = painel.client.post(f"{URL}/{t.id}/{acao}")
        assert resp.status_code == 404 and resp.json()["code"] == "conversa_teste_nao_encontrada"
    assert _estado(painel, str(t.id)).estado == "pausado"
    assert painel.rt.stores.conversations.get(painel.org_id, t.id).status == "ativa"


def test_an_unknown_thread_and_an_unknown_agent_are_404(painel):
    assert painel.client.post(f"{URL}/{uuid4()}/retomar").status_code == 404
    assert painel.client.get("/api/studio/plataforma/agentes/nao-existe/conversas-de-teste").status_code == 404


# ── Reiniciar ───────────────────────────────────────────────────────────────


def test_reiniciar_archives_the_thread_records_the_event_and_the_next_message_opens_a_fresh_one(painel):
    from uuid import UUID

    old = _conversa(painel)
    _move(painel, old, "concluido", "qualificacao_concluida")
    msgs_antes = len(painel.rt.stores.messages.list(painel.org_id, UUID(old)))
    resp = painel.client.post(f"{URL}/{old}/reiniciar")
    assert resp.status_code == 200, resp.text
    assert [c["thread_id"] for c in resp.json()["conversas"]] == [None]  # back to "no conversation"
    ev = painel.threads.list_eventos(painel.org_id, UUID(old))[-1]
    assert (ev.para, ev.motivo, ev.ator_tipo, ev.ator_id) == ("encerrado", "teste_reiniciado", "usuario", DEFAULT_USER_ID)
    velha = painel.rt.stores.conversations.get(painel.org_id, UUID(old))
    assert velha.status == "arquivada"  # nothing deleted
    assert len(painel.rt.stores.messages.list(painel.org_id, UUID(old))) == msgs_antes
    novo = painel.turn(turn_body("Oi de novo", ids=["n1"])).json()
    assert novo["status"] == "respondido" and novo["thread_id"] != old
    assert [m.texto if hasattr(m, "texto") else m.content for m in painel.rt.stores.messages.list(painel.org_id, UUID(novo["thread_id"]))][0] != ""
    assert _estado(painel, novo["thread_id"]).estado == "ativo"


def test_reiniciar_is_idempotent(painel):
    old = _conversa(painel)
    assert painel.client.post(f"{URL}/{old}/reiniciar").status_code == 200
    # the archived thread is no longer the number's current one: a second call finds nothing to act on
    assert painel.client.post(f"{URL}/{old}/reiniciar").status_code == 404


def test_reiniciar_while_a_turn_is_running_is_409(painel):
    from uuid import UUID

    old = _conversa(painel)
    assert painel.rt.stores.conversations.try_acquire_turn(painel.org_id, UUID(old), "outra-instancia", 60)
    resp = painel.client.post(f"{URL}/{old}/reiniciar")
    assert resp.status_code == 409 and resp.json()["code"] == "turn_in_progress"
    assert _estado(painel, old).estado == "ativo"
