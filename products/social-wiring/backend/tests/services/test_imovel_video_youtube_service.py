"""`imovel_video_youtube_service` (migration 371): the ONE published YouTube video of an imóvel.

REPLACE semantics with the previous value kept in `imovel_historico`; an unknown código is the contract's 404; the Vista write-back of
`VideoDestaque` (+ our dated ObsVenda line with the motivo) ALWAYS happens (owner 2026-12-11: no `vista_escrita_ativa` gate; that
switch still gates only the prices) and never for a value that came FROM Vista; a Vista failure is recorded in the history and never
raised; `reenviar_ao_vista` resends a video whose latest send outcome is missing/failed (idempotent); URL/id parsing refuses a Short. MockSupabaseClient +
FakeVistaAdapter (the seed Fakes); nothing of ours is patched.
"""
from __future__ import annotations

import asyncio
from uuid import uuid4

import pytest
from noctusai_lib.domain.real_estate import Imovel
from noctusai_lib.primitives.tasks import run_coro_sync
from noctusai_lib.integrations.vista import FakeVistaAdapter, VistaConfigError, VistaUpstreamError
from noctusai_lib.integrations.vista.client import VistaRecordUnpublished, VistaTimeout, VistaWriteNotApplied
from noctusai_lib.primitives.exceptions import AppException
from noctusai_lib.testing import MockSupabaseClient

from app.services import imovel_video_youtube_service as svc_mod
from app.services.imovel_video_youtube_service import (
    VideoYoutubeInvalido, VideoYoutubeShort, build_imovel_video_youtube_service, extrair_video_id,
)

ORG = str(uuid4())
OUTRA = str(uuid4())
COD = "CA0001"
V1 = "dQw4w9WgXcQ"
V2 = "9bZkp7q19f0"
USER = "00000000-0000-4000-8000-0000000000a1"
JOB = "00000000-0000-4000-8000-00000000b0b0"


def _db(*, escrita: bool = False) -> MockSupabaseClient:
    db = MockSupabaseClient()
    db.set_table_data("imovel_registry", [{"org_id": ORG, "codigo_canonical": COD}, {"org_id": OUTRA, "codigo_canonical": "OU0001"}])
    db.set_table_data("imovel_video_youtube", [])
    db.set_table_data("imovel_historico", [])
    db.set_table_data("vista_divergencias_config", [{"org_id": ORG, "ativa": True, "vista_escrita_ativa": escrita}])
    return db


def _vista(**registro) -> FakeVistaAdapter:
    fake = FakeVistaAdapter(imoveis={COD: Imovel(codigo=COD)})
    fake.set_registro(COD, {"VideoDestaque": "", "ObsVenda": "Lote 3 quadra B\n10/10/26 Fulano informa visita. (CY)", **registro})
    return fake


class _Fila:
    """Records what would be queued (`agendar`) and the owner notices (`notificar`) -- the service's DI seams."""

    def __init__(self) -> None:
        self.jobs: list[tuple[dict, object, str]] = []
        self.avisos: list[tuple] = []

    def agendar(self, payload, quando, chave):
        self.jobs.append((payload, quando, chave))

    def notificar(self, org_id, codigo, url, detalhe):
        self.avisos.append((org_id, codigo, url, detalhe))


def _svc(db, vista=None, fila: _Fila | None = None, provider=None):
    fila = fila or _Fila()
    return build_imovel_video_youtube_service(
        db, vista_provider=provider or (lambda _org: vista if vista is not None else _vista()), agendar=fila.agendar,
        notificar=fila.notificar)


def _historico(db):
    return db.table("imovel_historico").select("*").execute().data


def _linhas(db):
    return db.table("imovel_video_youtube").select("*").execute().data


class TestDefinir:
    def test_sets_the_video_and_records_the_history(self):
        db = _db()
        v = _svc(db).definir(ORG, " ca0001 ", youtube_video_id=V1, origem="julia", motivo="Julia publicou o vídeo", upload_job_id=JOB)
        assert (v.codigo, v.youtube_video_id, v.youtube_url, v.origem, v.upload_job_id) == (
            COD, V1, f"https://www.youtube.com/watch?v={V1}", "julia", JOB)
        [row] = _linhas(db)
        assert row["org_id"] == ORG and row["codigo"] == COD and row["youtube_video_id"] == V1
        h, enviado = _historico(db)  # the definition + the (always-on) send to Vista
        assert enviado["acao"] == "enviado_ao_vista"
        assert (h["acao"], h["origem"], h["campo"], h["valor_anterior"], h["valor_novo"], h["detalhe"]) == (
            "video_youtube_definido", "julia", "video_youtube", None, v.youtube_url, "Julia publicou o vídeo")

    def test_replace_newest_wins_and_the_old_value_stays_in_the_history(self):
        db = _db()
        svc = _svc(db)
        svc.definir(ORG, COD, youtube_video_id=V1, origem="julia", motivo="primeiro")
        v = svc.definir(ORG, COD, youtube_video_id=f"https://youtu.be/{V2}", origem="manual", motivo="trocado", definido_por=USER)
        [row] = _linhas(db)
        assert row["youtube_video_id"] == V2 and row["origem"] == "manual" and v.definido_por == USER
        assert svc.obter(ORG, COD).youtube_video_id == V2
        segundo = _historico(db)[-1]
        assert (segundo["valor_anterior"], segundo["valor_novo"], segundo["origem"], segundo["ator_user_id"]) == (
            svc_mod.url_de(V1), svc_mod.url_de(V2), "usuario", USER)

    def test_the_same_video_again_is_a_no_op(self):
        db = _db(escrita=True)
        vista = _vista()
        svc = _svc(db, vista)
        svc.definir(ORG, COD, youtube_video_id=V1, origem="julia", motivo="publicado")
        svc.definir(ORG, COD, youtube_video_id=V1, origem="julia", motivo="publicado (retry)")
        assert len(_linhas(db)) == 1 and [h["acao"] for h in _historico(db)] == ["video_youtube_definido", "enviado_ao_vista"]
        assert len(vista.atualizacoes) == 1

    def test_unknown_codigo_is_refused_with_the_contract_404(self):
        db = _db()
        with pytest.raises(AppException) as exc:
            _svc(db).definir(ORG, "OU0001", youtube_video_id=V1, origem="julia", motivo="x")  # another org's imóvel
        assert exc.value.status_code == 404
        assert _linhas(db) == [] and _historico(db) == []

    @pytest.mark.parametrize("kw", [{"motivo": "  "}, {"origem": "outra"}, {"youtube_video_id": "curto"}])
    def test_refuses_without_motivo_an_unknown_origem_or_a_bad_id(self, kw):
        db = _db(escrita=True)
        args = {"youtube_video_id": V1, "origem": "julia", "motivo": "ok", **kw}
        with pytest.raises(VideoYoutubeInvalido):
            _svc(db).definir(ORG, COD, **args)
        assert _linhas(db) == [] and _historico(db) == []


class TestVista:
    @pytest.mark.parametrize("escrita", [False, True])
    def test_the_video_always_goes_to_vista_whatever_the_price_switch(self, escrita):
        db = _db(escrita=escrita)
        vista = _vista()
        _svc(db, vista).definir(ORG, COD, youtube_video_id=V1, origem="julia", motivo="publicado")
        [(cod, campos)] = vista.atualizacoes
        assert cod == COD and campos["VideoDestaque"] == svc_mod.url_de(V1)
        assert [h["acao"] for h in _historico(db)] == ["video_youtube_definido", "enviado_ao_vista"]

    def test_no_config_row_at_all_still_sends(self):
        db = _db()
        db.set_table_data("vista_divergencias_config", [])
        vista = _vista()
        _svc(db, vista).definir(ORG, COD, youtube_video_id=V1, origem="manual", motivo="definido")
        assert len(vista.atualizacoes) == 1

    def test_sets_videodestaque_and_the_dated_obsvenda_line_with_the_motivo(self):
        db = _db(escrita=True)
        vista = _vista()
        _svc(db, vista).definir(ORG, COD, youtube_video_id=V1, origem="julia", motivo="Julia publicou o vídeo do imóvel")
        [(cod, campos)] = vista.atualizacoes
        url = svc_mod.url_de(V1)
        assert cod == COD and campos["VideoDestaque"] == url
        obs = campos["ObsVenda"].split("\n")
        assert obs[0] == "Lote 3 quadra B" and obs[2] == "10/10/26 Fulano informa visita. (CY)"  # header + old log untouched
        nota = obs[1]
        assert "Julia informa via YouTube" in nota and url in nota and "Julia publicou o vídeo do imóvel." in nota and nota.endswith("(NoctusAI)")
        enviado = _historico(db)[-1]
        assert (enviado["acao"], enviado["campo"], enviado["detalhe"]) == ("enviado_ao_vista", "video_youtube", nota)

    def test_a_value_from_vista_is_never_echoed_back(self):
        db = _db(escrita=True)
        vista = _vista(VideoDestaque=svc_mod.url_de(V1))
        v = _svc(db, vista).definir(ORG, COD, youtube_video_id=svc_mod.url_de(V1), origem="vista", motivo="importado do Vista")
        assert v.origem == "vista" and vista.atualizacoes == []
        [h] = _historico(db)
        assert (h["acao"], h["origem"]) == ("video_youtube_definido", "vista_sync")

    def test_a_transient_vista_failure_is_recorded_retried_and_not_raised(self):
        db = _db(escrita=True)
        vista, fila = _vista(), _Fila()
        vista.permitir_escrita(True, VistaUpstreamError(502, "bad gateway", "/imoveis/detalhes"))
        v = _svc(db, vista, fila).definir(ORG, COD, youtube_video_id=V1, origem="julia", motivo="publicado")
        assert v.youtube_video_id == V1 and len(_linhas(db)) == 1  # our value is saved
        assert v.vista["status"] == "falhou_transitorio" and "HTTP 502" in v.vista["detalhe"] and "1 de 3" in v.vista["detalhe"]
        h = _historico(db)[-1]
        assert h["acao"] == "envio_vista_reagendado" and h["valor_novo"] == svc_mod.url_de(V1)
        [(payload, _quando, chave)] = fila.jobs
        assert payload == {"operacao": "definir", "org_id": ORG, "codigo": COD, "youtube_video_id": V1, "tentativa": 1}
        assert chave.endswith(":t1") and fila.avisos == []

    def test_no_vista_credential_is_not_applicable_and_recorded(self):
        db = _db()

        def provider(_org):
            raise VistaConfigError("Vista não configurada")

        v = _svc(db, provider=provider).definir(ORG, COD, youtube_video_id=V1, origem="julia", motivo="publicado")
        assert v.vista["status"] == "nao_aplicavel" and _historico(db)[-1]["acao"] == "envio_vista_ignorado"


class TestReenviar:
    """`reenviar_ao_vista`: sends the CURRENT field video when its latest send outcome is missing or failed; idempotent."""

    def _set_sem_envio(self, db):
        """The state of ONE8048/ONE10520: the video is set, history has `video_youtube_definido` and no send outcome."""
        _svc(db, _vista()).definir(ORG, COD, youtube_video_id=V1, origem="julia", motivo="publicado")
        linhas = [h for h in _historico(db) if h["acao"] == "video_youtube_definido"]
        db.set_table_data("imovel_historico", linhas)

    def test_sends_a_video_with_no_outcome_and_records_it(self):
        db = _db()
        self._set_sem_envio(db)
        vista = _vista()
        r = _svc(db, vista).reenviar_ao_vista(ORG, " ca0001 ")
        assert (r.status, r.codigo, r.youtube_url) == ("enviado", COD, svc_mod.url_de(V1))
        [(cod, campos)] = vista.atualizacoes
        assert cod == COD and campos["VideoDestaque"] == svc_mod.url_de(V1)
        obs = campos["ObsVenda"].split("\n")
        assert obs[0] == "Lote 3 quadra B" and "Julia informa via YouTube" in obs[1] and obs[2] == "10/10/26 Fulano informa visita. (CY)"
        enviado = _historico(db)[-1]
        assert (enviado["acao"], enviado["campo"], enviado["valor_novo"], enviado["detalhe"]) == (
            "enviado_ao_vista", "video_youtube", svc_mod.url_de(V1), obs[1])

    def test_is_idempotent_once_the_latest_outcome_is_sent(self):
        db = _db()
        self._set_sem_envio(db)
        vista = _vista()
        svc = _svc(db, vista)
        assert svc.reenviar_ao_vista(ORG, COD).status == "enviado"
        n_hist = len(_historico(db))
        again = svc.reenviar_ao_vista(ORG, COD)
        assert again.status == "ja_enviado" and len(vista.atualizacoes) == 1 and len(_historico(db)) == n_hist

    def test_a_video_sent_by_definir_is_already_sent(self):
        db = _db()
        vista = _vista()
        svc = _svc(db, vista)
        svc.definir(ORG, COD, youtube_video_id=V1, origem="julia", motivo="publicado")
        assert svc.reenviar_ao_vista(ORG, COD).status == "ja_enviado" and len(vista.atualizacoes) == 1

    def test_resends_when_the_latest_outcome_failed_then_stops_after_success(self):
        db = _db()
        falha = _vista()
        falha.permitir_escrita(True, VistaUpstreamError(400, '{"status":400,"message":"Campo invalido"}', "/imoveis/detalhes"))
        _svc(db, falha).definir(ORG, COD, youtube_video_id=V1, origem="julia", motivo="publicado")
        assert _historico(db)[-1]["acao"] == "envio_vista_falhou"
        ok = _vista()
        svc = _svc(db, ok)
        assert svc.reenviar_ao_vista(ORG, COD).status == "enviado" and len(ok.atualizacoes) == 1
        assert _historico(db)[-1]["acao"] == "enviado_ao_vista"
        assert svc.reenviar_ao_vista(ORG, COD).status == "ja_enviado" and len(ok.atualizacoes) == 1

    def test_a_send_of_an_older_video_does_not_count_for_the_current_one(self):
        db = _db()
        vista = _vista()
        svc = _svc(db, vista)
        svc.definir(ORG, COD, youtube_video_id=V1, origem="julia", motivo="primeiro")
        svc.definir(ORG, COD, youtube_video_id=V2, origem="manual", motivo="trocado")
        db.set_table_data("imovel_historico", [h for h in _historico(db) if not (h["acao"] == "enviado_ao_vista" and h["valor_novo"].endswith(V2))])
        fora = _vista()  # Vista NOT holding V2 (and unreadable as in-step): the older video's send does not count either way
        r = _svc(db, fora).reenviar_ao_vista(ORG, COD)
        assert r.status == "enviado" and r.youtube_url == svc_mod.url_de(V2)
        assert fora.atualizacoes[-1][1]["VideoDestaque"] == svc_mod.url_de(V2)
        fora.falhar_leitura(VistaTimeout("timeout"))  # unreadable: the history decides, by the CURRENT video only
        db.set_table_data("imovel_historico", [h for h in _historico(db) if not (h["acao"] == "enviado_ao_vista" and h["valor_novo"].endswith(V2))])
        assert _svc(db, fora).reenviar_ao_vista(ORG, COD, dry_run=True).status == "enviaria"

    def test_a_failed_resend_is_recorded_and_reported_not_raised(self):
        db = _db()
        self._set_sem_envio(db)
        vista = _vista()
        vista.permitir_escrita(True, VistaUpstreamError(403, '{"status":403,"message":"Sem permissao"}', "/imoveis/detalhes"))
        r = _svc(db, vista).reenviar_ao_vista(ORG, COD)
        assert r.status == "falhou" and _historico(db)[-1]["acao"] == "envio_vista_falhou"
        assert r.vista["status"] == "falhou_permanente" and "Sem permissao" in r.vista["detalhe"]

    def test_dry_run_reports_would_send_and_touches_nothing(self):
        db = _db()
        self._set_sem_envio(db)
        vista = _vista()
        antes = len(_historico(db))
        r = _svc(db, vista).reenviar_ao_vista(ORG, COD, dry_run=True)
        assert r.status == "enviaria" and vista.atualizacoes == [] and len(_historico(db)) == antes

    def test_no_video_and_a_vista_origin_video_send_nothing(self):
        db = _db()
        vista = _vista()
        svc = _svc(db, vista)
        assert svc.reenviar_ao_vista(ORG, COD).status == "sem_video"
        svc.definir(ORG, COD, youtube_video_id=svc_mod.url_de(V1), origem="vista", motivo="importado do Vista")
        assert svc.reenviar_ao_vista(ORG, COD).status == "origem_vista" and vista.atualizacoes == []

    def test_an_unknown_codigo_is_the_contract_404(self):
        with pytest.raises(AppException) as exc:
            _svc(_db()).reenviar_ao_vista(ORG, "OU0001")
        assert exc.value.status_code == 404


class TestRemover:
    def test_clear_without_previous_clears_sw_and_vista_and_notes_why(self):
        """ONE11066 (prod 2026-12-15): ONE11120's video landed on it -- the correction leaves the listing clean."""
        db = _db(escrita=True)
        vista = _vista()
        svc = _svc(db, vista)
        svc.definir(ORG, COD, youtube_video_id=V1, origem="julia", motivo="definido")
        removido = svc.remover(ORG, COD, motivo="vídeo era de outro imóvel (ONE11120)", definido_por=USER)
        assert removido.youtube_video_id == V1 and _linhas(db) == [] and svc.obter(ORG, COD) is None
        assert removido.vista["status"] == "enviado"
        h = [r for r in _historico(db) if r["acao"] == "video_youtube_removido"][-1]
        assert (h["valor_anterior"], h["valor_novo"], h["detalhe"], h["ator_user_id"]) == (
            svc_mod.url_de(V1), None, "vídeo era de outro imóvel (ONE11120)", USER)
        campos = vista.atualizacoes[-1][1]
        assert campos["VideoDestaque"] == "" and "removido do imóvel" in campos["ObsVenda"]
        assert "vídeo era de outro imóvel (ONE11120)" in campos["ObsVenda"]
        # the wrong entry of the Video relation is hidden, identified by its `Codigo` (the fake numbers new entries from 90001)
        assert ("ocultar", COD, "90001") in vista.videos_relacao_escritas

    def test_restore_previous_puts_the_replaced_link_back_in_both_places(self):
        db = _db()
        vista = _vista()
        svc = _svc(db, vista)
        svc.definir(ORG, COD, youtube_video_id=V1, origem="manual", motivo="o certo")
        svc.definir(ORG, COD, youtube_video_id=V2, origem="julia", motivo="vídeo trocado por engano")
        removido = svc.remover(ORG, COD, motivo="vídeo era de outro imóvel")
        assert removido.youtube_video_id == V2 and removido.vista["status"] == "enviado"
        atual = svc.obter(ORG, COD)
        assert atual.youtube_video_id == V1 and atual.origem == "manual"
        assert vista.atualizacoes[-1][1]["VideoDestaque"] == svc_mod.url_de(V1)
        assert f"vídeo anterior {svc_mod.url_de(V1)} restaurado" in vista.atualizacoes[-1][1]["ObsVenda"]

    def test_a_transient_failure_of_the_removal_is_retried_by_the_job(self):
        db = _db()
        vista, fila = _vista(), _Fila()
        svc = _svc(db, vista, fila)
        svc.definir(ORG, COD, youtube_video_id=V1, origem="julia", motivo="definido")
        vista.permitir_escrita(True, VistaTimeout("timeout"))
        removido = svc.remover(ORG, COD, motivo="vídeo errado")
        assert removido.vista["status"] == "falhou_transitorio"
        [(payload, _q, _c)] = fila.jobs
        assert payload["operacao"] == "remover" and payload["removido"] == svc_mod.url_de(V1) and payload["restaurar"] is None
        vista.permitir_escrita(True, None)
        assert svc.executar_job(payload)["status"] == "enviado" and vista.atualizacoes[-1][1]["VideoDestaque"] == ""

    def test_nothing_to_remove_returns_none_and_writes_nothing(self):
        db = _db()
        assert _svc(db).remover(ORG, COD, motivo="x") is None and _historico(db) == []

    def test_remover_needs_a_motivo(self):
        with pytest.raises(VideoYoutubeInvalido):
            _svc(_db()).remover(ORG, COD, motivo="")


class TestExtrairVideoId:
    @pytest.mark.parametrize("valor", [
        V1, f"https://www.youtube.com/watch?v={V1}", f"youtube.com/watch?feature=share&v={V1}", f"https://m.youtube.com/watch?v={V1}&t=10s",
        f"https://youtu.be/{V1}?si=abc", f"https://www.youtube.com/embed/{V1}", f"https://www.youtube.com/live/{V1}", f"  {V1}  ",
    ])
    def test_accepts_the_id_and_the_usual_urls(self, valor):
        assert extrair_video_id(valor) == V1

    @pytest.mark.parametrize("valor", [
        "", "curto", f"https://www.youtube.com/shorts/{V1}", f"https://vimeo.com/{V1}", "https://www.youtube.com/watch?v=curto",
        "https://www.youtube.com/@canal", f"https://evil.example/watch?v={V1}",
    ])
    def test_refuses_shorts_other_hosts_and_garbage(self, valor):
        with pytest.raises(VideoYoutubeInvalido):
            extrair_video_id(valor)

    def test_a_short_says_why(self):
        with pytest.raises(VideoYoutubeInvalido, match="Shorts"):
            extrair_video_id(f"https://youtube.com/shorts/{V1}")


class TestDesfechoVista:
    """The `vista: {status, detalhe}` contract on definir / reenviar (consumed by the Vídeos Prontos slice)."""

    def test_sent_reports_enviado_and_obter_shows_it(self):
        db = _db()
        svc = _svc(db, _vista())
        v = svc.definir(ORG, COD, youtube_video_id=V1, origem="julia", motivo="publicado")
        assert v.vista["status"] == "enviado" and v.vista["detalhe"] is None
        assert svc.obter(ORG, COD).para_api()["vista"]["status"] == "enviado"

    def test_replacement_names_the_old_link_in_a_latin1_note_and_features_the_new_video(self):
        """ONE8048 (prod 2026-12-15): the OLD video sat in the Video relation; it must be named before the new one is set."""
        db = _db()
        vista = _vista(VideoDestaque=svc_mod.url_de(V2))
        vista.add_imovel_videos(COD, {"1": {"Codigo": "11458", "VideoCodigo": "1", "Video": V2, "Destaque": "Nao"}})
        _svc(db, vista).definir(ORG, COD, youtube_video_id=V1, origem="julia", motivo="vídeo novo publicado")
        campos = vista.atualizacoes[-1][1]
        assert campos["VideoDestaque"] == svc_mod.url_de(V1)
        linha = campos["ObsVenda"].split("\n")[1]
        assert f"vídeo antigo {svc_mod.url_de(V2)} substituído pelo novo vídeo {svc_mod.url_de(V1)}" in linha
        linha.encode("latin-1")
        assert "→" not in linha and "—" not in linha
        assert ("incluir", COD, svc_mod.url_de(V1)) in vista.videos_relacao_escritas

    def test_julia_replacing_a_vista_imported_video_is_accepted_and_keeps_the_old_link(self):
        db = _db()
        vista = _vista()
        svc = _svc(db, vista)
        svc.definir(ORG, COD, youtube_video_id=V2, origem="vista", motivo="importado do Vista")
        v = svc.definir(ORG, COD, youtube_video_id=V1, origem="julia", motivo="Julia publicou")
        assert v.origem == "julia" and v.vista["status"] == "enviado"
        h = [r for r in _historico(db) if r["acao"] == "video_youtube_definido"][-1]
        assert (h["valor_anterior"], h["valor_novo"]) == (svc_mod.url_de(V2), svc_mod.url_de(V1))

    def test_duplicidade_is_permanent_names_probable_duplicates_and_notifies(self):
        """ONE10520 (prod 2026-12-15): Vista's 400 'gera duplicidade' -- the probable duplicate is ONE8400."""
        db = _db()
        endereco = {"org_id": ORG, "cidade": "Goiânia", "logradouro": "Rua 1", "numero": "10", "complemento": "Ap 101", "bairro": "Setor X"}
        db.set_table_data("imoveis", [{**endereco, "codigo": COD}, {**endereco, "codigo": "ONE8400"},
                                      {**endereco, "codigo": "ONE9999", "complemento": "Ap 202"}])
        vista, fila = _vista(), _Fila()
        corpo = ('{"status":400,"message":"A edi\\u00e7\\u00e3o deste cadastro gera duplicidade. Campos de duplicidade: '
                 'Cidade, Endereco Complemento, Endereco, EnderecoNumero, Bairro"}')
        vista.permitir_escrita(True, VistaUpstreamError(400, corpo, "/imoveis/detalhes"))
        vista.falhar_escrita("video_relacao", VistaUpstreamError(404, "nao encontrado", "/imoveis/videos"))  # both refused
        v = _svc(db, vista, fila).definir(ORG, COD, youtube_video_id=V1, origem="julia", motivo="publicado")
        assert v.vista["status"] == "falhou_permanente"
        assert "gera duplicidade" in v.vista["detalhe"] and "ONE8400" in v.vista["detalhe"] and "ONE9999" not in v.vista["detalhe"]
        assert _historico(db)[-1]["acao"] == "envio_vista_falhou" and fila.jobs == []
        [(org, cod, url, detalhe)] = fila.avisos
        assert (org, cod, url) == (ORG, COD, svc_mod.url_de(V1)) and "ONE8400" in detalhe

    def test_duplicidade_on_the_root_never_skips_the_video_list(self):
        """ONE10520 (prod 2026-12-16): `PUT /imoveis/detalhes` refused for duplicity with the SUSPENDED CA0437 (same address); the
        Video relation is a separate write: it lands, the outcome is `enviado` with the partial detail + the named record's status."""
        db, fila = _db(), _Fila()
        vista = _vista()
        vista.add_imovel(Imovel(codigo="CA0437", status="Suspenso", exibir_no_site=False))
        corpo = ('{"status":400,"message":"A edi\\u00e7\\u00e3o deste cadastro gera duplicidade. Campos de duplicidade: '
                 'Endereco, EnderecoNumero, Complemento, Cidade {\'Codigo\': \'CA0437\'}"}')
        vista.permitir_escrita(True, VistaUpstreamError(400, corpo, "/imoveis/detalhes"))
        v = _svc(db, vista, fila).definir(ORG, COD, youtube_video_id=V1, origem="julia", motivo="publicado")
        assert v.vista["status"] == "enviado"
        assert "Lista de vídeos do Vista atualizada" in v.vista["detalhe"] and "CA0437 (suspenso, fora do site)" in v.vista["detalhe"]
        assert [(x.video, x.destaque) for x in run_coro_sync(lambda: vista.list_imovel_videos(COD))] == [(V1, True)]
        assert vista.atualizacoes == [] and _historico(db)[-1]["acao"] == "enviado_ao_vista" and fila.jobs == []
        [(_, _, _, detalhe)] = fila.avisos
        assert "CA0437" in detalhe

    def test_the_api_key_never_reaches_the_detail_or_the_history(self):
        db = _db()
        vista = _vista()
        chave = "0123456789abcdef0123456789ab644c"
        vista.permitir_escrita(True, VistaUpstreamError(401, f'{{"status":401,"message":"Permissao Negada: {chave}"}}', "/imoveis/detalhes"))
        v = _svc(db, vista).definir(ORG, COD, youtube_video_id=V1, origem="julia", motivo="publicado")
        assert v.vista["status"] == "falhou_permanente" and chave not in v.vista["detalhe"]
        assert all(chave not in str(r.get("detalhe")) for r in _historico(db))

    def test_unpublished_listing_is_permanent_and_says_how_to_fix(self):
        """ONE11120 (prod 2026-12-15): ExibirNoSite=Nao -> Vista returns no record (`VistaRecordUnpublished`)."""
        db = _db()
        vista, fila = _vista(), _Fila()
        vista.falhar_videos(COD, VistaRecordUnpublished(200, "{}", "/imoveis/detalhes"))
        v = _svc(db, vista, fila).definir(ORG, COD, youtube_video_id=V1, origem="julia", motivo="publicado")
        assert v.vista["status"] == "falhou_permanente" and "não está publicado no Vista" in v.vista["detalhe"]
        assert fila.jobs == [] and len(fila.avisos) == 1 and vista.atualizacoes == []

    def test_transient_retries_are_bounded_then_permanent(self):
        db = _db()
        vista, fila = _vista(), _Fila()
        vista.permitir_escrita(True, VistaUpstreamError(503, "unavailable", "/imoveis/detalhes"))
        svc = _svc(db, vista, fila)
        svc.definir(ORG, COD, youtube_video_id=V1, origem="julia", motivo="publicado")
        for n in (1, 2, 3):
            payload = fila.jobs[-1][0]
            assert payload["tentativa"] == n
            vista_final = svc.executar_job(payload)
        assert len(fila.jobs) == 3 and vista_final["status"] == "falhou_permanente"
        assert "depois de 3 novas tentativas" in vista_final["detalhe"] and len(fila.avisos) == 1

    def test_a_queued_retry_of_a_replaced_video_is_obsolete(self):
        db = _db()
        vista, fila = _vista(), _Fila()
        vista.permitir_escrita(True, VistaTimeout("timeout"))
        svc = _svc(db, vista, fila)
        svc.definir(ORG, COD, youtube_video_id=V1, origem="julia", motivo="publicado")
        vista.permitir_escrita(True, None)
        svc.definir(ORG, COD, youtube_video_id=V2, origem="manual", motivo="trocado")
        r = svc.reenviar_ao_vista(ORG, COD, tentativa=1, youtube_video_id=V1)
        assert r.status == "obsoleto"

    def test_relation_failure_is_still_sent_with_a_warning(self):
        db = _db()
        vista = _vista()
        vista.falhar_escrita("video_relacao", VistaUpstreamError(404, '{"status":404,"message":"Metodo nao encontrado"}', "/imoveis/videos"))
        v = _svc(db, vista).definir(ORG, COD, youtube_video_id=V1, origem="julia", motivo="publicado")
        assert v.vista["status"] == "enviado" and "lista de vídeos" in v.vista["detalhe"]

    def test_a_relation_write_vista_answered_ok_but_did_not_apply_is_never_a_silent_success(self):
        """Prod 2026-12-16 (ONE11066): the POST answered Ok and the relation read back `[]`. The seed now confirms by reading back
        and raises `VistaWriteNotApplied`; the outcome names it -- never a clean `enviado`."""
        db = _db()
        vista = _vista()
        vista.falhar_escrita("video_relacao", VistaWriteNotApplied(
            200, f"O Vista respondeu Ok, mas o vídeo {V1} não apareceu na lista de vídeos do imóvel {COD} (nada foi criado).",
            "/imoveis/videos"))
        v = _svc(db, vista).definir(ORG, COD, youtube_video_id=V1, origem="julia", motivo="publicado")
        assert v.vista["status"] == "enviado" and "não foi atualizada" in v.vista["detalhe"]
        assert "não apareceu na lista de vídeos" in v.vista["detalhe"]

    def test_a_kind_other_than_youtube_is_refused_before_any_write(self):
        db = _db()
        with pytest.raises(VideoYoutubeShort):
            _svc(db).definir(ORG, COD, youtube_video_id=V1, origem="julia", motivo="publicado", kind="short")
        assert _linhas(db) == [] and _historico(db) == []

    def test_a_vista_origin_value_is_not_applicable(self):
        v = _svc(_db()).definir(ORG, COD, youtube_video_id=V1, origem="vista", motivo="importado")
        assert v.vista["status"] == "nao_aplicavel"

    def test_a_row_with_no_outcome_reads_pendente(self):
        db = _db()
        _svc(db).definir(ORG, COD, youtube_video_id=V1, origem="julia", motivo="publicado")
        db.set_table_data("imovel_historico", [h for h in _historico(db) if h["acao"] == "video_youtube_definido"])
        assert _svc(db).obter(ORG, COD).vista["status"] == "pendente"


class TestReenviarRealinha:
    """2026-12-16 (ONE8048): "already sent" = Vista READ in step with the whole contract, not the latest history outcome."""

    VELHO = "kgRwdAQrer8"

    def _enviado_pelo_codigo_antigo(self, db):
        """SW row + history `enviado_ao_vista` for V1 (the old code wrote only VideoDestaque)."""
        _svc(db, _vista()).definir(ORG, COD, youtube_video_id=V1, origem="julia", motivo="publicado")
        assert _historico(db)[-1]["acao"] == "enviado_ao_vista"

    def _one8048(self, **registro):
        vista = _vista(VideoDestaque=svc_mod.url_de(V1), **registro)
        # ONE8048 as read live 2026-12-16: the entry is identified by its `Codigo` (11458); the Real sends its `VideoCodigo` (1) as the key
        vista.add_imovel_videos(COD, {"1": {"Codigo": "11458", "VideoCodigo": "1", "Video": self.VELHO, "Tipo": "youtube", "Destaque": "Nao"}})
        return vista

    def test_one8048_dry_run_reports_the_difference_and_writes_nothing(self):
        db = _db()
        self._enviado_pelo_codigo_antigo(db)
        vista, antes = self._one8048(), len(_historico(db))
        r = _svc(db, vista).reenviar_ao_vista(ORG, COD, dry_run=True)
        assert r.status == "enviaria" and any(self.VELHO in d for d in r.diferencas)
        assert r.para_api()["diferencas"] == r.diferencas
        assert vista.atualizacoes == [] and vista.videos_relacao_escritas == [] and len(_historico(db)) == antes

    def test_one8048_real_run_notes_the_old_hides_it_features_the_new_then_is_already_sent(self):
        db = _db()
        self._enviado_pelo_codigo_antigo(db)
        vista = self._one8048()
        svc = _svc(db, vista)
        r = svc.reenviar_ao_vista(ORG, COD)
        assert r.status == "enviado" and r.diferencas
        [(cod, campos)] = vista.atualizacoes
        assert campos["VideoDestaque"] == svc_mod.url_de(V1)
        assert f"vídeo antigo https://www.youtube.com/watch?v={self.VELHO} substituído pelo novo vídeo" in campos["ObsVenda"]
        assert vista.videos_relacao_escritas == [("incluir", COD, svc_mod.url_de(V1)), ("ocultar", COD, "11458")]  # add first
        assert _historico(db)[-1]["acao"] == "enviado_ao_vista"
        n_hist = len(_historico(db))
        again = svc.reenviar_ao_vista(ORG, COD)
        assert again.status == "ja_enviado" and len(vista.atualizacoes) == 1 and len(_historico(db)) == n_hist

    def test_a_resend_after_vistas_read_lag_finds_the_video_and_never_adds_it_twice(self):
        """Prod 2026-12-17 18:41 UTC (ONE8048): Vista listed the POSTed entry only a minute later. The queued retry / resend runs
        minutes after the send (`BACKOFF_MIN`), reads Vista once the lag is over, and finds it in step -- no second `incluir`."""
        db = _db()
        self._enviado_pelo_codigo_antigo(db)
        vista = self._one8048()
        vista.atrasar_leitura_videos(COD, 1)
        svc = _svc(db, vista)
        assert svc.reenviar_ao_vista(ORG, COD).status == "enviado"
        # the lag window: the first read after the write still shows the old relation
        assert [v.video for v in asyncio.run(vista.list_imovel_videos(COD))] == [self.VELHO]
        again = svc.reenviar_ao_vista(ORG, COD)
        assert again.status == "ja_enviado"
        assert [e for e in vista.videos_relacao_escritas if e[0] == "incluir"] == [("incluir", COD, svc_mod.url_de(V1))]

    def test_one8048_a_hide_vista_does_not_apply_never_skips_the_add_and_the_detail_names_both(self):
        """Prod 2026-12-16 22:57 UTC: the hide of 11458 read back unchanged and, because it ran first, the new video was never
        added. Now the add runs first; the outcome says the new video is featured and the old one was not hidden, and why."""
        db = _db()
        self._enviado_pelo_codigo_antigo(db)
        vista = self._one8048()
        vista.falhar_escrita("video_ocultar", VistaWriteNotApplied(
            200, f"O Vista respondeu Ok, mas o vídeo de código 11458 do imóvel {COD} continua Destaque=Nao, ExibirNoSite=Sim.",
            "/imoveis/videos"))
        r = _svc(db, vista).reenviar_ao_vista(ORG, COD)
        assert r.status == "enviado"
        assert vista.videos_relacao_escritas == [("incluir", COD, svc_mod.url_de(V1))]
        detalhe = _historico(db)[-1]["detalhe"]
        assert "atualizada só em parte" in detalhe and f"novo vídeo {V1} incluído em destaque" in detalhe
        assert "vídeo antigo 11458 não foi ocultado" in detalhe and "VistaWriteNotApplied" in detalhe

    def test_an_in_step_listing_is_already_sent_without_any_write_even_with_no_recorded_outcome(self):
        db = _db()
        self._enviado_pelo_codigo_antigo(db)
        db.set_table_data("imovel_historico", [h for h in _historico(db) if h["acao"] == "video_youtube_definido"])
        vista = _vista(VideoDestaque=svc_mod.url_de(V1))
        vista.add_imovel_videos(COD, {"1": {"Codigo": "11458", "VideoCodigo": "1", "Video": V1, "Destaque": "Sim", "ExibirNoSite": "Sim"}})
        antes = len(_historico(db))
        r = _svc(db, vista).reenviar_ao_vista(ORG, COD)
        assert r.status == "ja_enviado" and r.diferencas == [] and r.leitura_vista is None
        assert vista.atualizacoes == [] and vista.videos_relacao_escritas == [] and len(_historico(db)) == antes

    def test_a_failed_read_falls_back_to_the_history_and_says_why(self):
        db = _db()
        self._enviado_pelo_codigo_antigo(db)
        vista = self._one8048()
        vista.falhar_videos(COD, VistaRecordUnpublished(200, "{}", "/imoveis/detalhes"))
        r = _svc(db, vista).reenviar_ao_vista(ORG, COD)
        assert r.status == "ja_enviado" and r.diferencas is None and "não está publicado" in (r.leitura_vista or "")
        assert vista.atualizacoes == [] and r.para_api()["leitura_vista"] == r.leitura_vista

    def test_a_failed_read_with_no_outcome_still_tries_the_send(self):
        db = _db()
        self._enviado_pelo_codigo_antigo(db)
        db.set_table_data("imovel_historico", [h for h in _historico(db) if h["acao"] == "video_youtube_definido"])
        vista = _vista()
        vista.falhar_leitura(VistaTimeout("timeout"))
        r = _svc(db, vista).reenviar_ao_vista(ORG, COD, dry_run=True)
        assert r.status == "enviaria" and r.leitura_vista and "VistaTimeout" in r.leitura_vista


def test_the_retry_handler_is_registered_on_the_julia_worker():
    from app.services import julia_reengajamento_worker as worker

    assert svc_mod in worker._servicos_com_repo()
    assert svc_mod.JOB_REENVIAR in svc_mod.handlers(client_provider=lambda: None)
