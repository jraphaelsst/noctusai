"""`/api/whatsapp-chat` (slice sw-whatsapp-chat-janela): strict `== 401` / `== 403`, the line resolver (own session ->
SDR fallback, every reason), the opt-out refusal, the Julia pause on a human send, the send ledger (ids only, no text,
no phone), the 9th-digit chat reuse.

Seams: mock DB, seed `FakeWahaClient`, seed `FakeAgentsClient`, the line history injected through `get_linha_log`
(`_LogDoMundo`: the transition-log protocol over the same mock DB), the real auth chain over a mocked session --
nothing of ours is patched."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from noctusai_lib.integrations.agents_channel.client import ConsentInfo, FakeAgentsClient
from noctusai_lib.domain.transition_log import TransitionOutcome
from noctusai_lib.integrations.whatsapp.fake_adapter import FakeWahaClient
from noctusai_lib.testing import TEST_USER_ID, MockUser, MockUserResponse, bind_consent_module_to_mock

from tests.support.julia_world import CONNECTION_ID, ENCRYPTION_KEY, LEAD_CHAT, LEAD_PHONE, ORG_ID, World

H = {"Authorization": "Bearer test-token"}
BASE = "/api/whatsapp-chat"
TEAM_CONN = "00000000-0000-4000-8000-0000000000e9"
TEAM_URL = "https://waha-equipe.example.com"
MARINA = "00000000-0000-4000-8000-0000000000a1"  # a principal of the org whose line the admin configures
CONTATO = {"tipo": "lead", "ref": "lead-123", "nome": "Ana", "telefone": "(11) 98888-7777"}


class _LogDoMundo:
    """The seed `TransitionLog` protocol over the World's mock DB (the state row IS `whatsapp_linhas`, as in prod where
    the `whatsapp_linha_transition` RPC moves it): compare-and-set + one event row per call."""

    def __init__(self, w: World):
        self.w = w

    def _evento(self, org_id, key, de, para, tipo, data, actor_id, actor_kind):
        seq = len(self.w.rows("whatsapp_linha_events", entity_id=key["entity_id"])) + 1
        ev = {"org_id": org_id, "entity_id": key["entity_id"], "seq": seq,
              "from_state": de, "to_state": para, "event_type": tipo, "data": dict(data or {}),
              "actor_id": actor_id, "actor_kind": actor_kind}
        self.w.sw.table("whatsapp_linha_events").insert(ev).execute()
        return TransitionOutcome("ok", event=ev)

    def record_created(self, org_id, key, *, data=None, actor_id=None, actor_kind="user", **_kw):
        [row] = self.w.rows("whatsapp_linhas", id=key["entity_id"])
        return self._evento(org_id, key, None, row["saude"], "created", data, actor_id, actor_kind)

    def transition(self, org_id, key, *, from_state, to_state, event_type="transitioned", data=None, actor_id=None,
                   actor_kind="user", **_kw):
        [row] = self.w.rows("whatsapp_linhas", id=key["entity_id"])
        if row["saude"] != from_state:
            return TransitionOutcome("refused", code="stale_state", current_state=row["saude"])
        if not self.w.rows("whatsapp_linha_events", entity_id=key["entity_id"]):  # the seed's lazy first event
            self._evento(org_id, key, None, from_state, "imported_initial_state", {"synthetic": True}, None, "synthetic")
        self.w.sw.table("whatsapp_linhas").update({"saude": to_state}).eq("id", key["entity_id"]).execute()
        return self._evento(org_id, key, from_state, to_state, event_type, data, actor_id, actor_kind)


class Scene:
    def __init__(self, tc: TestClient, w: World, team: FakeWahaClient):
        self.tc, self.w, self.team = tc, w, team

    def conversa(self, contato=None, headers=H):
        return self.tc.post(f"{BASE}/conversa", json={"contato": contato or CONTATO}, headers=headers)

    def enviar(self, texto="Oi Ana, tudo bem?", contato=None, headers=H):
        return self.tc.post(f"{BASE}/enviar", json={"contato": contato or CONTATO, "texto": texto}, headers=headers)

    def envios(self):
        return self.w.rows("whatsapp_chat_envios")

    def linha_propria(self, **over):
        row = {"id": str(uuid4()), "org_id": ORG_ID, "user_id": TEST_USER_ID, "container": "waha-equipe",
               "session": "one-juridico", "connection_id": TEAM_CONN, "rotulo": "Jurídico", "ativo": True,
               "saude": "desconhecida", "saude_status": None, "saude_verificada_em": None,
               "created_at": "2026-11-30T00:00:00+00:00", "updated_at": "2026-11-30T00:00:00+00:00"}
        row.update(over)
        self.w.sw.table("whatsapp_linhas").insert(row).execute()
        return row

    def julia_ativa(self, chat=LEAD_CHAT):
        tid = FakeAgentsClient.thread_id_for(CONNECTION_ID, chat)
        self.w.agents.participantes[(tid, "julia")] = "ativo"
        return tid

    def contato_julia(self, chat=LEAD_CHAT):
        cid = str(uuid4())
        self.w.sw.table("julia_contatos").insert({
            "id": cid, "org_id": ORG_ID, "connection_id": CONNECTION_ID, "chat_id": chat, "gen": 0, "slots": {},
            "canal": "whatsapp", "status_envio": "nao_pronto", "arquivado": False, "bloqueado": False,
        }).execute()
        return cid


def _scene(role: str):
    w = World()
    for t in ("whatsapp_linhas", "whatsapp_linha_events", "whatsapp_chat_envios", "julia_conhecimento_secoes"):
        w.sw.set_table_data(t, [])
    w.seed_connection()
    w.seed_connection(id=TEAM_CONN, label="Equipe Jurídico", base_url=TEAM_URL, session_name="one-juridico",
                      agente_leads_ativo=False, agente_leads_key=None, webhook_token="team-token")
    team = FakeWahaClient(session="one-juridico")
    w.core.set_table_data("noctus_users", [
        {"id": TEST_USER_ID, "org_id": ORG_ID, "org_role": role, "nome": "Marina"},
        {"id": MARINA, "org_id": ORG_ID, "org_role": "member", "nome": "Marina Jurídico"},
    ])
    w.root.auth.get_user = MagicMock(return_value=MockUserResponse(MockUser(org_id=ORG_ID, org_role=role)))

    estado = {"falhar": False}

    class _WahaFora:
        """WAHA refusing the send (the external boundary failing; nothing of ours is patched)."""

        async def send_text(self, chat_id, text):
            raise ConnectionError("waha down")

    def waha_factory(*, base_url=None, api_key=None, session=None, **_kw):
        if estado["falhar"]:
            return _WahaFora()
        return team if base_url == TEAM_URL else w.waha

    from app.config import settings as _settings
    from app.dependencies import get_settings

    stub = _settings.model_copy(update={"encryption_key": ENCRYPTION_KEY, "redis_url": ""})
    with (
        patch("noctusai_seed.database.DatabaseModule.get_client", return_value=w.root),
        patch("noctusai_seed.database.DatabaseModule.get_core_client", return_value=w.root),
        patch("noctusai_seed.database.DatabaseModule.get_admin_client", return_value=w.admin),
    ):
        from app.main import app
        from app.modules.whatsapp_chat.router import get_linha_log, get_whatsapp_chat_db
        from app.routers.whatsapp_connections_router import get_agents_client_factory, get_waha_client_factory

        bind_consent_module_to_mock(w.root)
        overrides = {
            get_settings: lambda: stub,
            get_whatsapp_chat_db: lambda: w.sw,
            get_linha_log: lambda: _LogDoMundo(w),
            get_waha_client_factory: lambda: waha_factory,
            get_agents_client_factory: lambda: (lambda org_id: w.agents),
        }
        app.dependency_overrides.update(overrides)
        scene = Scene(TestClient(app), w, team)
        scene.estado = estado
        yield scene
        for dep in overrides:
            app.dependency_overrides.pop(dep, None)


@pytest.fixture
def member():
    yield from _scene("member")


@pytest.fixture
def admin():
    yield from _scene("admin")


# ── auth ────────────────────────────────────────────────────────────────────
class TestAuth:
    @pytest.mark.parametrize("method,url,body", [
        ("post", f"{BASE}/conversa", {"contato": CONTATO}),
        ("post", f"{BASE}/enviar", {"contato": CONTATO, "texto": "oi"}),
        ("get", f"{BASE}/linhas", None),
        ("put", f"{BASE}/linhas/{MARINA}", {"container": "waha-equipe", "session": "one-adm"}),
    ])
    def test_no_session_is_401(self, member, method, url, body):
        r = getattr(member.tc, method)(url, **({"json": body} if body is not None else {}))
        assert r.status_code == 401

    def test_member_cannot_read_lines(self, member):
        assert member.tc.get(f"{BASE}/linhas", headers=H).status_code == 403

    def test_member_cannot_configure_lines(self, member):
        r = member.tc.put(f"{BASE}/linhas/{MARINA}", json={"container": "waha-equipe", "session": "one-adm"}, headers=H)
        assert r.status_code == 403
        assert member.w.rows("whatsapp_linhas") == []


# ── conversation ────────────────────────────────────────────────────────────
class TestConversa:
    def test_no_line_config_falls_back_to_the_sdr_line(self, member):
        r = member.conversa()
        assert r.status_code == 200, r.text
        d = r.json()["data"]
        assert d["linha"] == {"tipo": "sdr", "motivo": "sem_configuracao", "connection_id": CONNECTION_ID,
                              "rotulo": "Linha da Julia", "julia": True}
        assert d["chat_id"] == LEAD_CHAT and d["connection_id"] == CONNECTION_ID
        assert d["frente"] == "leads_followup"
        assert d["contato"]["telefone"] == f"+{LEAD_PHONE}"
        assert d["opt_out"]["opt_out_ativo"] is False
        assert d["julia"]["fonte"] == "nenhuma"

    def test_cliente_and_corretor_are_central_demandas(self, member):
        for tipo in ("cliente", "corretor"):
            assert member.conversa({**CONTATO, "tipo": tipo}).json()["data"]["frente"] == "central_demandas"

    def test_an_existing_chat_under_the_other_9th_digit_spelling_is_reused(self, member):
        member.w.seed_chat("551188887777@c.us")
        r = member.conversa()
        assert r.json()["data"]["chat_id"] == "551188887777@c.us"

    def test_invalid_phone_is_422(self, member):
        r = member.conversa({**CONTATO, "telefone": "11 9945-7x"})
        assert r.status_code == 422

    def test_working_own_session_is_used(self, member):
        member.linha_propria()
        member.team.session_status = "WORKING"
        d = member.conversa().json()["data"]
        assert d["linha"]["tipo"] == "propria" and d["linha"]["connection_id"] == TEAM_CONN
        assert d["julia"] is None  # Julia does not answer on a team line
        linha = member.w.rows("whatsapp_linhas")[0]
        assert linha["saude"] == "working" and linha["saude_status"] == "WORKING"
        eventos = member.w.rows("whatsapp_linha_events")
        assert [(e["event_type"], e["from_state"], e["to_state"]) for e in eventos] == [
            ("imported_initial_state", None, "desconhecida"), ("saude_alterada", "desconhecida", "working")]

    @pytest.mark.parametrize("over,status,motivo", [
        ({"ativo": False}, "WORKING", "inativa"),
        ({"connection_id": None}, "WORKING", "sem_conexao"),
        ({}, "SCAN_QR_CODE", "sessao_indisponivel"),
    ])
    def test_unusable_own_line_falls_back_with_the_reason(self, member, over, status, motivo):
        member.linha_propria(**over)
        member.team.session_status = status
        d = member.conversa().json()["data"]
        assert d["linha"]["tipo"] == "sdr" and d["linha"]["motivo"] == motivo
        assert d["connection_id"] == CONNECTION_ID

    def test_a_recent_working_probe_is_trusted_without_probing(self, member):
        member.linha_propria(saude="working", saude_verificada_em=datetime.now(timezone.utc).isoformat())
        member.team.session_status = "FAILED"  # would fall back if probed
        assert member.conversa().json()["data"]["linha"]["tipo"] == "propria"

    def test_a_stale_probe_is_redone(self, member):
        velho = (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat()
        member.linha_propria(saude="working", saude_verificada_em=velho)
        member.team.session_status = "FAILED"
        assert member.conversa().json()["data"]["linha"]["motivo"] == "sessao_indisponivel"

    def test_opt_out_is_shown_with_its_reason(self, member):
        cid = member.contato_julia()
        member.w.agents.consentimentos[cid] = ConsentInfo(lead_ref=cid, opt_out_ativo=True, opt_out_em="2026-11-01",
                                                           opt_out_motivo="pediu para sair", opt_out_origem="lead")
        d = member.conversa().json()["data"]
        assert d["opt_out"]["opt_out_ativo"] is True and d["opt_out"]["motivo"] == "pediu para sair"


# ── send ────────────────────────────────────────────────────────────────────
class TestEnviar:
    def test_sends_on_the_sdr_line_stores_and_records_the_ledger(self, member):
        r = member.enviar()
        assert r.status_code == 201, r.text
        d = r.json()["data"]
        assert member.w.sent_texts() == ["Oi Ana, tudo bem?"]
        assert member.team.sent_messages == []
        msgs = member.w.messages(LEAD_CHAT)
        assert len(msgs) == 1 and msgs[0]["origem"] == "humano" and msgs[0]["direction"] == "outbound"
        assert d["mensagem"]["id"] == str(msgs[0]["id"]) and d["julia_pausada"] is False
        [envio] = member.envios()
        assert envio["resultado"] == "enviado" and envio["linha"] == "sdr" and envio["motivo_linha"] == "sem_configuracao"
        assert envio["frente"] == "leads_followup" and envio["contato_ref"] == "lead-123"
        assert envio["mensagem_id"] == str(msgs[0]["id"])
        # the ledger carries ids and enums only: never the text, never the phone
        assert "Oi Ana" not in str(envio) and LEAD_PHONE not in str(envio)

    def test_human_send_on_julia_line_pauses_julia(self, member):
        tid = member.julia_ativa()
        d = member.enviar().json()["data"]
        assert d["julia_pausada"] is True
        assert member.w.agents.participantes[(tid, "julia")] == "pausado"
        call = member.w.agents.participante_calls[-1]
        assert call["estado"] == "pausado" and call["ator_user_id"] == TEST_USER_ID
        assert member.w.agents.appended[-1]["role"] == "humano"
        assert member.envios()[0]["julia_pausada"] is True

    def test_own_line_send_does_not_touch_julia(self, member):
        member.linha_propria()
        member.team.session_status = "WORKING"
        tid = member.julia_ativa()
        d = member.enviar().json()["data"]
        assert d["linha"]["tipo"] == "propria"
        assert [m["text"] for m in member.team.sent_messages] == ["Oi Ana, tudo bem?"]
        assert member.w.sent_texts() == []
        assert member.w.agents.participantes[(tid, "julia")] == "ativo"
        assert member.envios()[0]["julia_pausada"] is None

    def test_opted_out_contact_is_refused_with_the_reason(self, member):
        cid = member.contato_julia()
        member.w.agents.consentimentos[cid] = ConsentInfo(lead_ref=cid, opt_out_ativo=True, opt_out_motivo="pediu")
        r = member.enviar()
        assert r.status_code == 409
        err = r.json()["error"]
        assert err["code"] == "contato_opt_out" and err["details"]["motivo"] == "pediu"
        assert member.w.sent_texts() == [] and member.w.messages(LEAD_CHAT) == []
        assert member.envios()[0]["resultado"] == "bloqueado_opt_out"

    def test_empty_text_is_422_and_nothing_is_sent(self, member):
        r = member.enviar(texto="   ")
        assert r.status_code == 422
        assert member.w.sent_texts() == []

    def test_waha_failure_is_503_and_recorded(self, member):
        member.estado["falhar"] = True
        r = member.enviar()
        assert r.status_code == 503  # the seed's edge-safe upstream status (CloudFlare masks a 502 body)
        assert r.json()["error"]["code"] == "waha_send_failed"
        assert member.w.messages(LEAD_CHAT) == []
        assert member.envios()[0]["resultado"] == "falha_envio"


# ── line config (admin) ─────────────────────────────────────────────────────
class TestLinhas:
    def test_admin_configures_a_line_and_events_are_recorded(self, admin):
        body = {"container": "waha-equipe", "session": "one-adm", "connection_id": TEAM_CONN, "rotulo": "ADM", "ativo": True}
        r = admin.tc.put(f"{BASE}/linhas/{MARINA}", json=body, headers=H)
        assert r.status_code == 200, r.text
        [linha] = admin.w.rows("whatsapp_linhas")
        assert linha["session"] == "one-adm" and linha["ativo"] is True
        tipos = [e["event_type"] for e in admin.w.rows("whatsapp_linha_events")]
        assert tipos == ["created"]
        body["ativo"] = False
        assert admin.tc.put(f"{BASE}/linhas/{MARINA}", json=body, headers=H).status_code == 200
        eventos = admin.w.rows("whatsapp_linha_events")
        assert [(e["event_type"], e["actor_kind"]) for e in eventos] == [("created", "user"), ("linha_desativada", "user")]
        assert admin.w.rows("whatsapp_linhas")[0]["saude"] == "desconhecida"
        listed = admin.tc.get(f"{BASE}/linhas", headers=H).json()["data"]
        assert [x["session"] for x in listed] == ["one-adm"]

    def test_a_person_outside_the_org_is_refused(self, admin):
        body = {"container": "waha-equipe", "session": "one-adm", "connection_id": TEAM_CONN, "ativo": True}
        r = admin.tc.put(f"{BASE}/linhas/{uuid4()}", json=body, headers=H)
        assert r.status_code == 422 and r.json()["error"]["code"] == "usuario_desconhecido"
        assert admin.w.rows("whatsapp_linhas") == []

    def test_unknown_connection_is_refused(self, admin):
        body = {"container": "waha-equipe", "session": "one-adm", "connection_id": str(uuid4()), "ativo": True}
        r = admin.tc.put(f"{BASE}/linhas/{MARINA}", json=body, headers=H)
        assert r.status_code == 422
        assert admin.w.rows("whatsapp_linhas") == []


# ── inbox pages (data-driven per frente) ────────────────────────────────────
class TestCaixas:
    def test_no_session_is_401(self, member):
        assert member.tc.get(f"{BASE}/caixas/juridico").status_code == 401

    def test_unknown_frente_is_422(self, member):
        assert member.tc.get(f"{BASE}/caixas/nao-existe", headers=H).status_code == 422

    def test_unconfigured_area_lists_my_sdr_fallback_conversations(self, member):
        assert member.enviar(texto="Sobre a escritura").status_code == 201  # no area -> leads_followup
        r = member.tc.post(f"{BASE}/enviar", json={"contato": CONTATO, "texto": "Documentos?", "frente": "juridico"},
                           headers=H)
        assert r.status_code == 201, r.text
        assert member.envios()[-1]["frente"] == "juridico"
        d = member.tc.get(f"{BASE}/caixas/juridico", headers=H).json()["data"]
        assert d["configurada"] is False and d["linhas"] == []
        assert d["fallback"]["connection_id"] == CONNECTION_ID
        [chat] = d["fallback"]["chats"]
        assert chat["chat_id"] == LEAD_CHAT and chat["contato_tipo"] == "lead" and chat["contato_ref"] == "lead-123"
        # another area of the same user is empty: the list is per area
        assert member.tc.get(f"{BASE}/caixas/redes_sociais", headers=H).json()["data"]["fallback"]["chats"] == []

    def test_a_configured_line_row_is_the_inbox(self, member):
        member.linha_propria(frente="juridico")
        d = member.tc.get(f"{BASE}/caixas/juridico", headers=H).json()["data"]
        assert d["configurada"] is True and d["fallback"] is None
        [linha] = d["linhas"]
        assert linha["session"] == "one-juridico" and linha["connection_id"] == TEAM_CONN
        assert "api_key" not in linha
