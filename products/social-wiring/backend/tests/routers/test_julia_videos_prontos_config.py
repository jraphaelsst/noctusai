"""`GET|PUT /api/julia/videos-prontos/config` (owner 2026-11-28 "add the switch"): strict `== 401` without a session, 403 for
a member's PUT, validation (the line is the org's, the chat is a `@g.us` group of THAT line, privacy enum), the upsert,
the `video_pronto_config_alterado` event (before/after) and the webhook config cache reset.

Seams: the router's own `get_videos_prontos_config_service` / `get_videos_prontos_core` overrides; the service is the REAL
`VideosProntosConfigService` over the mock DB with the REAL `WhatsAppChatStore.list_group_chats` and the REAL
`julia_eventos_service.emitir`. Nothing of ours is patched."""
from __future__ import annotations

from unittest.mock import MagicMock, patch
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from noctusai_lib.testing import TEST_USER_ID, MockUser, MockUserResponse, bind_consent_module_to_mock

from app.services import julia_eventos_service
from app.services import julia_videos_prontos_config_service as cfg_svc
from app.services import julia_videos_prontos_service as vp_svc
from app.services.whatsapp_chat_store import WhatsAppChatStore
from tests.support.julia_world import CONNECTION_ID, LEAD_CHAT, ORG_ID, OTHER_ORG_ID, World

URL = "/api/julia/videos-prontos/config"
H = {"Authorization": "Bearer test-token"}
GRUPO = "120363369180055435@g.us"
OUTRO_GRUPO = "120363000000000001@g.us"
OUTRA_CONEXAO = "00000000-0000-4000-8000-0000000000e9"


class Scene:
    def __init__(self, tc: TestClient, w: World) -> None:
        self.tc, self.w = tc, w

    def put(self, **over):
        body = {"connection_id": CONNECTION_ID, "chat_id": GRUPO, "privacy_status": "public", "ativo": True, **over}
        return self.tc.put(URL, json=body, headers=H)

    def eventos(self) -> list[dict]:
        return [r for r in self.w.rows("julia_eventos") if r["tipo"] == cfg_svc.EVENTO]


def _service(w: World) -> cfg_svc.VideosProntosConfigService:
    def conexoes(org_id):
        return [{"id": str(r["id"]), "label": r["label"]} for r in w.rows("whatsapp_connections") if str(r["org_id"]) == str(org_id)]

    def grupos(org_id, connection_id):
        return WhatsAppChatStore(admin_supabase=w.admin, org_id=UUID(str(org_id))).list_group_chats(
            connection_id=UUID(str(connection_id)))

    return cfg_svc.VideosProntosConfigService(
        client=w.sw, listar_conexoes=conexoes, listar_grupos=grupos,
        emitir=lambda org, tipo, payload: julia_eventos_service.emitir(w.sw, org, tipo, None, payload),
        limpar_cache=vp_svc.limpar_cache_config,
    )


def _scene(role: str):
    w = World()
    w.seed_connection()
    w.seed_chat(LEAD_CHAT)
    w.seed_chat(GRUPO, title="Vídeos Prontos ONE", last_message_at="2026-11-28T10:00:00+00:00")
    w.seed_chat(OUTRO_GRUPO, title="Corretores", last_message_at="2026-11-28T11:00:00+00:00")
    w.sw.set_table_data("julia_videos_prontos_config", [])
    w.core.set_table_data("noctus_users", [{"id": TEST_USER_ID, "org_id": ORG_ID, "org_role": role}])
    w.root.auth.get_user = MagicMock(return_value=MockUserResponse(MockUser(org_id=ORG_ID, org_role=role)))
    with (
        patch("noctusai_seed.database.DatabaseModule.get_client", return_value=w.root),
        patch("noctusai_seed.database.DatabaseModule.get_core_client", return_value=w.root),
        patch("noctusai_seed.database.DatabaseModule.get_admin_client", return_value=w.admin),
    ):
        from app.main import app
        from app.routers.julia_videos_prontos_router import get_videos_prontos_config_service, get_videos_prontos_core

        bind_consent_module_to_mock(w.root)
        overrides = {get_videos_prontos_config_service: lambda: _service(w), get_videos_prontos_core: lambda: w.root}
        app.dependency_overrides.update(overrides)
        yield Scene(TestClient(app), w)
        for k in overrides:
            app.dependency_overrides.pop(k, None)


@pytest.fixture
def admin():
    yield from _scene("owner")


@pytest.fixture
def membro():
    yield from _scene("member")


class TestAuth:
    @pytest.mark.parametrize("method", ["get", "put"])
    def test_no_session_is_exactly_401(self, admin, method):
        assert getattr(admin.tc, method)(URL).status_code == 401

    def test_member_put_is_403_and_nothing_written(self, membro):
        r = membro.put()
        assert r.status_code == 403
        assert membro.w.rows("julia_videos_prontos_config") == []
        assert membro.eventos() == []

    def test_member_can_read(self, membro):
        assert membro.tc.get(URL, headers=H).status_code == 200


class TestLer:
    def test_not_configured_lists_only_groups_and_suggests_videos_prontos(self, admin):
        d = admin.tc.get(URL, headers=H).json()["data"]
        assert d["configurado"] is False and d["config"] is None
        assert d["conexoes"] == [{"id": CONNECTION_ID, "label": "Linha da Julia"}]
        assert {g["chat_id"] for g in d["grupos"]} == {GRUPO, OUTRO_GRUPO}  # the 1:1 lead chat is not a group
        assert d["grupo_sugerido"] == {"connection_id": CONNECTION_ID, "chat_id": GRUPO}
        assert d["privacidades"] == ["public", "unlisted", "private"]


class TestSalvar:
    def test_first_save_upserts_and_records_the_event(self, admin):
        r = admin.put()
        assert r.status_code == 200, r.text
        d = r.json()["data"]
        assert d["configurado"] is True
        assert d["config"] | {"updated_at": None} == {
            "ativo": True, "connection_id": CONNECTION_ID, "chat_id": GRUPO, "privacy_status": "public", "updated_at": None}
        [ev] = admin.eventos()
        assert ev["payload"]["antes"] is None
        assert ev["payload"]["depois"]["ativo"] is True and ev["payload"]["ator"] == TEST_USER_ID
        assert ev["payload"]["chaves"] == list(cfg_svc.CAMPOS)

    def test_switch_off_records_before_after_and_only_changed_keys(self, admin):
        admin.put()
        r = admin.put(ativo=False)
        assert r.status_code == 200 and r.json()["data"]["config"]["ativo"] is False
        assert len(admin.w.rows("julia_videos_prontos_config")) == 1
        ev = admin.eventos()[-1]["payload"]
        assert ev["antes"]["ativo"] is True and ev["depois"]["ativo"] is False and ev["chaves"] == ["ativo"]

    def test_unchanged_save_records_nothing(self, admin):
        admin.put()
        admin.put()
        assert len(admin.eventos()) == 1

    def test_save_clears_the_webhook_config_cache(self, admin):
        vp_svc._config_cache[("x", "y")] = (0.0, None)
        admin.put()
        assert vp_svc._config_cache == {}

    def test_privacy_unlisted_is_stored(self, admin):
        assert admin.put(privacy_status="unlisted").json()["data"]["config"]["privacy_status"] == "unlisted"


class TestValidacao:
    def test_one_to_one_chat_is_refused_422(self, admin):
        r = admin.put(chat_id=LEAD_CHAT)
        assert r.status_code == 422 and r.json()["error"]["code"] == "grupo_invalido"
        assert admin.w.rows("julia_videos_prontos_config") == []

    def test_group_not_on_the_line_is_refused_422(self, admin):
        r = admin.put(chat_id="999999999999999999@g.us")
        assert r.status_code == 422 and r.json()["error"]["code"] == "grupo_invalido"

    def test_other_org_connection_is_refused_422(self, admin):
        admin.w.seed_connection(id=OUTRA_CONEXAO, org_id=OTHER_ORG_ID, webhook_token="outro-token")
        r = admin.put(connection_id=OUTRA_CONEXAO)
        assert r.status_code == 422 and r.json()["error"]["code"] == "conexao_invalida"

    def test_unknown_privacy_is_422(self, admin):
        assert admin.put(privacy_status="secreto").status_code == 422
        assert admin.w.rows("julia_videos_prontos_config") == []


class TestSugestao:
    @pytest.mark.parametrize("titulo,esperado", [
        ("Vídeos Prontos ONE", True), ("videos prontos", True), ("VÍDEO PRONTO", True), ("Corretores", False),
        ("Prontos para visita", False),
    ])
    def test_parece_videos_prontos(self, titulo, esperado):
        assert cfg_svc.parece_videos_prontos(titulo) is esperado
