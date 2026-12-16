"""`GET/PUT/DELETE /api/imoveis/{codigo}/video-youtube` (migration 371): the manual set / edit / clear of the imóvel's published
YouTube video. Strict `== 401` without a session; any org member may read and write (tier org); a PUT takes a URL or an id
(`origem = manual`, replace semantics, history written); 422 for a bad link or a Short; 404 for an unknown código. Seams: the
routes' own `Depends` (service built on the mock DB + FakeVistaAdapter); nothing of ours is patched."""
from __future__ import annotations

import pytest
from noctusai_lib.domain.real_estate import Imovel
from noctusai_lib.integrations.vista import FakeVistaAdapter

from tests.routers.test_julia_equipe_protecao import member, override_settings_factory  # noqa: F401
from tests.support.julia_world import ORG_ID

COD = "CA0001"
URL = f"/api/imoveis/{COD}/video-youtube"
V1 = "dQw4w9WgXcQ"
V2 = "9bZkp7q19f0"


@pytest.fixture
def cena(member):  # noqa: F811
    from app.main import app
    from app.routers.imovel_video_youtube_router import get_imovel_video_youtube_service
    from app.services.imovel_video_youtube_service import build_imovel_video_youtube_service

    sw = member.w.sw
    sw.set_table_data("imovel_registry", [{"org_id": ORG_ID, "codigo_canonical": COD}])
    for t in ("imovel_video_youtube", "imovel_historico", "vista_divergencias_config"):
        sw.set_table_data(t, [])
    member.vista = FakeVistaAdapter(imoveis={COD: Imovel(codigo=COD)})
    member.jobs, member.avisos = [], []
    app.dependency_overrides[get_imovel_video_youtube_service] = lambda: build_imovel_video_youtube_service(
        sw, vista_provider=lambda _org: member.vista, agendar=lambda *a: member.jobs.append(a),
        notificar=lambda *a: member.avisos.append(a))
    yield member
    app.dependency_overrides.pop(get_imovel_video_youtube_service, None)


class TestAuth:
    @pytest.mark.parametrize("method", ["get", "put", "delete"])
    def test_no_session_is_strictly_401(self, cena, method):
        kw = {"json": {"youtube": V1}} if method == "put" else {}
        assert getattr(cena.tc, method)(URL, **kw).status_code == 401

    def test_resend_without_session_is_strictly_401(self, cena):
        assert cena.tc.post(f"{URL}/reenviar-vista").status_code == 401


class TestFluxo:
    def test_empty_then_put_url_then_replace_then_delete(self, cena):
        assert cena.req("get", URL).json() == {"data": None}
        r = cena.req("put", URL, {"youtube": f"https://www.youtube.com/watch?v={V1}"})
        assert r.status_code == 200
        d = r.json()["data"]
        assert (d["codigo"], d["youtube_video_id"], d["youtube_url"], d["origem"]) == (
            COD, V1, f"https://www.youtube.com/watch?v={V1}", "manual")
        assert d["definido_por"]
        r = cena.req("put", URL, {"youtube": V2, "motivo": "vídeo novo do imóvel"})
        assert r.status_code == 200 and cena.req("get", URL).json()["data"]["youtube_video_id"] == V2
        hist = cena.w.sw.table("imovel_historico").select("*").execute().data
        # each definition is followed by its (always-on, owner 2026-12-11) send to Vista, whatever the price switch says
        assert [h["acao"] for h in hist] == ["video_youtube_definido", "enviado_ao_vista"] * 2
        assert hist[2]["valor_anterior"].endswith(V1) and hist[2]["detalhe"] == "vídeo novo do imóvel"
        assert [c[1]["VideoDestaque"] for c in cena.vista.atualizacoes] == [f"https://www.youtube.com/watch?v={V}" for V in (V1, V2)]
        assert cena.req("get", URL).json()["data"]["vista"]["status"] == "enviado"
        r = cena.req("delete", URL, params={"motivo": "vídeo errado"})
        assert r.status_code == 200 and r.json()["data"]["youtube_video_id"] == V2 and r.json()["data"]["vista"]["status"] == "enviado"
        # the link V2 replaced comes back (owner 2026-12-15: a removal restores the previous link, in SW and in Vista)
        assert cena.req("get", URL).json()["data"]["youtube_video_id"] == V1
        r = cena.req("delete", URL, params={"motivo": "sem vídeo"})
        assert r.json()["data"]["youtube_video_id"] == V1 and cena.req("get", URL).json() == {"data": None}

    @pytest.mark.parametrize("valor", [f"https://youtube.com/shorts/{V1}", "não é link"])
    def test_a_short_or_garbage_is_422(self, cena, valor):
        assert cena.req("put", URL, {"youtube": valor}).status_code == 422
        assert cena.w.sw.table("imovel_video_youtube").select("*").execute().data == []

    def test_unknown_field_is_422(self, cena):
        assert cena.req("put", URL, {"youtube": V1, "origem": "julia"}).status_code == 422

    def test_unknown_codigo_is_404(self, cena):
        assert cena.req("put", "/api/imoveis/XX9999/video-youtube", {"youtube": V1}).status_code == 404


class TestReenviar:
    def test_resend_reports_the_outcome_and_is_idempotent(self, cena):
        cena.req("put", URL, {"youtube": V1})
        r = cena.req("post", f"{URL}/reenviar-vista")
        assert r.status_code == 200
        d = r.json()["data"]
        assert d["status"] == "ja_enviado" and d["vista"]["status"] == "enviado" and len(cena.vista.atualizacoes) == 1

    def test_resend_unknown_codigo_is_404(self, cena):
        assert cena.req("post", "/api/imoveis/XX9999/video-youtube/reenviar-vista").status_code == 404
