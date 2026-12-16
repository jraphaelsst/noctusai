"""`/api/julia/videos-prontos` (julia-videos-prontos-youtube S2): auth boundary (strict `== 401`), the org scope (a
submission of another org is a 404), the manual retry (202, 409 nao_retentavel). The service is the router's own
`get_videos_prontos_service` seam (fakes: `tests/support/julia_videos_prontos_fakes.py`); auth is the REAL chain over
a mocked session."""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from noctusai_lib.testing import TEST_USER_ID, MockUser, MockUserResponse, bind_consent_module_to_mock

from app.services import julia_videos_prontos_service as svc
from tests.support.julia_videos_prontos_fakes import PASTA_A, ID_A, Video
from tests.support.julia_videos_prontos_fakes import World as VPWorld
from tests.support.julia_world import ORG_ID, OTHER_ORG_ID, World

BASE = "/api/julia/videos-prontos"
H = {"Authorization": "Bearer test-token"}
SEM = "00000000-0000-4000-8000-0000000000ff"


def _cena(role: str):
    world = World()
    world.core.set_table_data("noctus_users", [{"id": TEST_USER_ID, "org_id": ORG_ID, "org_role": role}])
    world.root.auth.get_user = MagicMock(return_value=MockUserResponse(MockUser(org_id=ORG_ID, org_role=role)))
    vp = VPWorld(org=ORG_ID)
    with (
        patch("noctusai_seed.database.DatabaseModule.get_client", return_value=world.root),
        patch("noctusai_seed.database.DatabaseModule.get_core_client", return_value=world.root),
        patch("noctusai_seed.database.DatabaseModule.get_admin_client", return_value=world.admin),
    ):
        from app.main import app
        from app.routers.julia_videos_prontos_router import get_videos_prontos_service

        bind_consent_module_to_mock(world.root)
        app.dependency_overrides[get_videos_prontos_service] = lambda: vp.service
        yield TestClient(app), vp
        app.dependency_overrides.pop(get_videos_prontos_service, None)


@pytest.fixture
def cena():
    yield from _cena("member")


@pytest.fixture
def cena_admin():
    yield from _cena("admin")


def _falhou(vp: VPWorld) -> dict:
    vp.upload.pastas[ID_A] = [Video("ruim", "youtube", falhas=9)]
    vp.msg(f"ONE10898 {PASTA_A}")
    vp.relogio.avancar(30)
    vp.drenar()
    vp.relogio.avancar(120)
    vp.drenar()
    return vp.unica()


class TestAuth:
    @pytest.mark.parametrize("method,url", [("get", ""), ("get", "/ultima"), ("post", f"/{SEM}/retry"),
                                            ("post", f"/{SEM}/corrigir"), ("post", "/recuperar-grupo")])
    def test_no_token_is_exactly_401(self, cena, method, url):
        tc, _ = cena
        assert getattr(tc, method)(f"{BASE}{url}").status_code == 401


class TestListar:
    def test_lista_so_da_org(self, cena):
        tc, vp = cena
        row = _falhou(vp)
        vp.repo.rows["x"] = {**row, "id": "x", "org_id": OTHER_ORG_ID}
        r = tc.get(BASE, headers=H)
        assert r.status_code == 200
        assert [s["id"] for s in r.json()["data"]] == [row["id"]]


class TestUltima:
    def test_ultima_com_os_videos_do_lote(self, cena):
        tc, vp = cena
        row = _falhou(vp)
        r = tc.get(f"{BASE}/ultima", headers=H)
        assert r.status_code == 200, r.text
        data = r.json()["data"]
        assert data["submissao"]["id"] == row["id"] and len(data["videos"]) == 1

    def test_sem_submissao_e_null(self, cena):
        tc, _ = cena
        r = tc.get(f"{BASE}/ultima", headers=H)
        assert r.status_code == 200 and r.json()["data"] is None


class TestRetry:
    def test_retry_manual_agendado(self, cena):
        tc, vp = cena
        row = _falhou(vp)
        assert row["status"] == svc.FALHOU
        r = tc.post(f"{BASE}/{row['id']}/retry", headers=H)
        assert r.status_code == 202, r.text
        assert r.json()["data"] == {"submissao_id": row["id"], "tentativa": 2, "agendado": True}
        assert vp.jobs.do_tipo(svc.JOB_RETRY)[-1]["payload"]["ator_id"] == TEST_USER_ID

    def test_concluida_nao_retentavel_409(self, cena):
        tc, vp = cena
        vp.upload.pastas[ID_A] = [Video("ok", "youtube")]
        vp.msg(f"ONE10898 {PASTA_A}")
        vp.relogio.avancar(30)
        vp.drenar()
        r = tc.post(f"{BASE}/{vp.unica()['id']}/retry", headers=H)
        assert r.status_code == 409 and r.json()["error"]["code"] == "nao_retentavel"

    def test_de_outra_org_404(self, cena):
        tc, vp = cena
        row = _falhou(vp)
        vp.repo.rows[row["id"]]["org_id"] = OTHER_ORG_ID
        r = tc.post(f"{BASE}/{row['id']}/retry", headers=H)
        assert r.status_code == 404 and r.json()["error"]["code"] == "nao_encontrada"


class TestCorrigirRota:
    def _publicado(self, vp: VPWorld) -> dict:
        vp.upload.pastas[ID_A] = [Video("ok", "youtube")]
        vp.msg(f"ONE10898 {PASTA_A}")
        vp.relogio.avancar(30)
        vp.drenar()
        return vp.unica()

    def test_membro_e_403_e_nada_muda(self, cena):
        tc, vp = cena
        row = self._publicado(vp)
        r = tc.post(f"{BASE}/{row['id']}/corrigir", headers=H, json={})
        assert r.status_code == 403
        assert vp.unica()["status"] == svc.CONCLUIDO and vp.yt_org.apagados == []

    def test_admin_corrige(self, cena_admin):
        tc, vp = cena_admin
        row = self._publicado(vp)
        r = tc.post(f"{BASE}/{row['id']}/corrigir", headers=H, json={"recuperar": False})
        assert r.status_code == 200, r.text
        d = r.json()["data"]
        assert d["status"] == svc.CORRIGIDA and d["apagados"] == 1 and d["recuperacao_agendada"] is False
        assert d["liberadas"] == []
        assert vp.unica()["status"] == svc.CORRIGIDA

    def test_campo_desconhecido_422(self, cena_admin):
        tc, vp = cena_admin
        row = self._publicado(vp)
        assert tc.post(f"{BASE}/{row['id']}/corrigir", headers=H, json={"apagar": True}).status_code == 422

    def test_ja_corrigida_409_e_outra_org_404(self, cena_admin):
        tc, vp = cena_admin
        row = self._publicado(vp)
        assert tc.post(f"{BASE}/{row['id']}/corrigir", headers=H, json={"recuperar": False}).status_code == 200
        r = tc.post(f"{BASE}/{row['id']}/corrigir", headers=H, json={})
        assert r.status_code == 409 and r.json()["error"]["code"] == "nao_corrigivel"
        vp.repo.rows[row["id"]]["org_id"] = OTHER_ORG_ID
        assert tc.post(f"{BASE}/{row['id']}/corrigir", headers=H, json={}).status_code == 404


class TestRecuperarGrupoRota:
    def test_membro_e_403(self, cena):
        tc, vp = cena
        assert tc.post(f"{BASE}/recuperar-grupo", headers=H).status_code == 403
        assert vp.leituras_grupo == 0

    def test_admin_le_o_grupo_e_devolve_as_contagens(self, cena_admin):
        tc, vp = cena_admin
        r = tc.post(f"{BASE}/recuperar-grupo", headers=H)
        assert r.status_code == 200, r.text
        d = r.json()["data"]
        assert {k: d[k] for k in ("lidas", "novas", "ignoradas", "ja_vistas")} == {
            "lidas": 0, "novas": 0, "ignoradas": 0, "ja_vistas": 0}
        assert vp.leituras_grupo == 1
