"""Julia "Vídeos Prontos" (julia-videos-prontos-youtube S2): pairing, debounce, processing, retry, outcomes.

Every collaborator is a constructor seam of `JuliaVideosProntosService` (fakes: `tests/support/
julia_videos_prontos_fakes.py`). No guard of ours is patched.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.services import gdrive_service
from app.services import julia_videos_prontos_service as svc
from tests.support.julia_videos_prontos_fakes import (
    CONN, EDITOR, GRUPO, ID_A, ID_B, ORG, OUTRO, PASTA_A, PASTA_B, MorteDoProcesso, Video, World, run,
)


# ─── the parser ─────────────────────────────────────────────────────────────
class TestExtrair:
    def test_codigo_e_pasta_na_mesma_mensagem(self):
        e = svc.extrair(f"ONE10898 (EXCLUSIVIDADE)\n{PASTA_A}")
        assert (e.codigo, e.drive_folder_id, e.exclusividade) == ("ONE10898", ID_A, True)
        assert e.drive_folder_url == PASTA_A

    def test_codigo_nao_e_lido_de_dentro_do_link(self):
        e = svc.extrair("https://drive.google.com/drive/folders/1xyzABC12345defghijklmn")
        assert e.codigo is None and e.drive_folder_id == "1xyzABC12345defghijklmn"

    def test_codigo_minusculo_normalizado(self):
        assert svc.extrair("ca2411").codigo == "CA2411"

    def test_link_de_arquivo_nao_e_pasta(self):
        e = svc.extrair("https://drive.google.com/file/d/1abcDEF/view")
        assert e.drive_folder_id is None and not e.relevante

    def test_conversa_comum_ignorada(self):
        assert not svc.extrair("bom dia pessoal!").relevante


# ─── pairing + debounce (by MESSAGE time; migration 431) ────────────────────
def _status(w: World) -> list[tuple]:
    return sorted((r["codigo"], r["drive_folder_id"], r["status"]) for r in w.repo.rows.values())


class TestPareamento:
    def test_codigo_depois_link(self):
        w = World()
        w.upload.pastas[ID_A] = [Video("a", "youtube")]
        assert w.msg("ONE10898") == "registrada"
        w.relogio.avancar(3)
        assert w.msg(PASTA_A) == "registrada"
        w.relogio.avancar(27)
        assert w.drenar() == ["aguardando"]  # the first message's job: the burst was still arriving
        w.relogio.avancar(3)
        assert w.drenar() == [svc.PROCESSANDO, svc.CONCLUIDO]
        r = w.unica()
        assert (r["codigo"], r["drive_folder_id"], r["status"]) == ("ONE10898", ID_A, svc.CONCLUIDO)
        assert all(m["submissao_id"] == r["id"] for m in w.repo.mensagens.values())

    def test_link_depois_codigo(self):
        w = World()
        w.upload.pastas[ID_A] = [Video("a", "youtube")]
        w.msg(PASTA_A)
        w.relogio.avancar(2)
        w.msg("ONE10898 (EXCLUSIVIDADE)")
        w.relogio.avancar(30)
        w.drenar()
        r = w.unica()
        assert r["status"] == svc.CONCLUIDO and r["exclusividade"] is True

    def test_ambos_numa_mensagem(self):
        w = World()
        w.upload.pastas[ID_A] = [Video("a", "youtube")]
        w.msg(f"ONE10898 {PASTA_A}")
        w.relogio.avancar(30)
        assert w.drenar() == [svc.PROCESSANDO, svc.CONCLUIDO]

    def test_nada_e_pareado_antes_da_rajada_acalmar(self):
        w = World()
        w.upload.pastas[ID_A] = [Video("a", "youtube")]
        w.msg("ONE10898")
        w.relogio.avancar(6)
        w.msg(PASTA_A)
        w.relogio.avancar(27)  # 33 s after the first message, 27 s after the second: the burst is not quiet
        assert w.drenar() == ["aguardando"]
        assert w.repo.rows == {} and w.upload.fanouts == 0
        w.relogio.avancar(3)
        assert w.drenar() == [svc.PROCESSANDO, svc.CONCLUIDO]

    def test_um_job_de_pareamento_por_mensagem(self):
        w = World()
        w.msg("ONE10898")
        w.msg(PASTA_A)
        chaves = [j["dedupe_key"] for j in w.jobs.do_tipo(svc.JOB_PAREAR)]
        assert chaves == [f"vp:par:{m}" for m in w.repo.mensagens]

    def test_entrega_duplicada_do_webhook_nao_duplica(self):
        w = World()
        assert w.msg("ONE10898", mid="m1") == "registrada"
        assert w.msg("ONE10898", mid="m1") == "duplicada"
        assert w.msg(PASTA_A, mid="m2") == "registrada"
        assert w.msg(PASTA_A, mid="m2") == "duplicada"
        assert len(w.repo.mensagens) == 2

    def test_entrega_duplicada_apos_processar_nao_reabre(self):
        w = World()
        w.upload.pastas[ID_A] = [Video("a", "youtube")]
        w.msg(f"ONE10898 {PASTA_A}", mid="m1")
        w.relogio.avancar(30)
        w.drenar()
        assert w.msg(f"ONE10898 {PASTA_A}", mid="m1") == "duplicada"
        assert len(w.repo.rows) == 1

    def test_mensagem_de_submissao_anterior_a_431_e_duplicada(self):
        w = World()
        w.repo.rows["legado"] = {"id": "legado", "org_id": ORG, "chat_id": GRUPO, "remetente": EDITOR,
                                 "status": svc.CONCLUIDO, "ids_mensagens": ["m-velha"]}
        assert w.msg("ONE10898", mid="m-velha") == "duplicada"
        assert w.repo.mensagens == {}

    def test_dois_imoveis_seguidos_ficam_separados(self):
        w = World()
        w.upload.pastas[ID_A] = [Video("a", "youtube")]
        w.upload.pastas[ID_B] = [Video("b", "youtube")]
        w.msg("ONE10898")
        w.msg(PASTA_A)
        w.relogio.avancar(2)
        w.msg("CA2411")
        w.msg(PASTA_B)
        w.relogio.avancar(30)
        w.drenar()
        assert _status(w) == [("CA2411", ID_B, svc.CONCLUIDO), ("ONE10898", ID_A, svc.CONCLUIDO)]

    def test_remetentes_diferentes_nao_se_misturam(self):
        w = World()
        w.msg("ONE10898", remetente=EDITOR)
        w.msg(PASTA_B, remetente=OUTRO)
        w.relogio.avancar(30)
        assert w.drenar() == ["aguardando_par", "aguardando_par"]  # each half waits for ITS sender's other half
        assert w.repo.rows == {}

    def test_mensagem_sem_codigo_nem_link_ignorada(self):
        w = World()
        assert w.msg("subi agora pessoal") == "ignorada"
        assert w.repo.mensagens == {} and w.jobs.fila == []

    def test_par_longe_demais_no_tempo_nao_pareia(self):
        w = World()
        t0 = w.relogio.t
        w.msg("ONE10898", enviada_em=t0)
        w.msg(PASTA_A, enviada_em=t0 + timedelta(seconds=svc.JANELA_PAR_S + 60))
        w.relogio.avancar(svc.JANELA_PAR_S + 120)
        w.drenar()
        w.relogio.avancar(svc.JANELA_PAR_S)  # the folder, the newest half, waited for a partner that never came
        w.drenar()
        assert sorted((r["codigo"] or "", r["motivo"]) for r in w.repo.rows.values()) == [
            ("", svc.MOTIVO_FALTOU_CODIGO), ("ONE10898", svc.MOTIVO_FALTOU_LINK)]


class TestParearMensagens:
    """The pure rule: adjacency + window in MESSAGE time, closest neighbour wins, repeats absorbed."""

    @staticmethod
    def _m(n: int, s: float, *, codigo=None, pasta=None) -> svc.Mensagem:
        from datetime import datetime, timezone

        t = datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc) + timedelta(seconds=s)
        return svc.Mensagem(id=str(n), mensagem_id=f"m{n}", enviada_em=t, recebida_em=t, codigo=codigo,
                            drive_folder_url=pasta and f"https://drive.google.com/drive/folders/{pasta}",
                            drive_folder_id=pasta)

    def _pares(self, *msgs):
        return [(p.codigo, p.pasta.drive_folder_id if p.pasta else None) for p in svc.parear_mensagens(msgs)]

    def test_ordem_de_chegada_nao_importa(self):
        m = [self._m(1, 0, pasta="P66"), self._m(2, 4, codigo="ONE11066"),
             self._m(3, 9696, pasta="P20"), self._m(4, 9699, codigo="ONE11120")]
        esperado = [("ONE11066", "P66"), ("ONE11120", "P20")]
        assert self._pares(*m) == esperado
        assert self._pares(m[3], m[0], m[2], m[1]) == esperado

    def test_vizinho_mais_proximo_vence(self):
        # C1 at 0, L at 300, C2 at 302: L belongs with C2 (2 s), C1 stays alone
        assert self._pares(self._m(1, 0, codigo="ONE1001"), self._m(2, 300, pasta="P"),
                           self._m(3, 302, codigo="ONE1002")) == [("ONE1001", None), ("ONE1002", "P")]

    def test_outro_codigo_no_meio_impede_o_par(self):
        assert self._pares(self._m(1, 0, codigo="ONE1001"), self._m(2, 5, codigo="ONE1002"),
                           self._m(3, 9, codigo="ONE1003")) == [("ONE1001", None), ("ONE1002", None), ("ONE1003", None)]

    def test_repeticao_do_mesmo_codigo_e_absorvida(self):
        pares = svc.parear_mensagens([self._m(1, 0, codigo="ONE1001"), self._m(2, 3, codigo="ONE1001"),
                                      self._m(3, 6, pasta="P")])
        assert [(p.codigo, len(p.mensagens)) for p in pares] == [("ONE1001", 3)]


# ─── processing outcomes ────────────────────────────────────────────────────
class TestProcessamento:
    def _enviar(self, w: World, texto: str = f"ONE10898 {PASTA_A}") -> dict:
        w.msg(texto)
        w.relogio.avancar(30)
        w.drenar()
        return w.unica()

    @pytest.mark.parametrize("texto,motivo", [("ONE10898", svc.MOTIVO_FALTOU_LINK), (PASTA_A, svc.MOTIVO_FALTOU_CODIGO)])
    def test_so_um_dos_dois_fica_incompleto_sem_upload(self, texto, motivo):
        w = World()
        w.msg(texto)
        w.relogio.avancar(30)
        assert w.drenar() == ["aguardando_par"]  # its other half may still come: no "faltou" yet
        assert w.grupo == [] and w.donos == []
        w.relogio.avancar(svc.JANELA_PAR_S)
        w.drenar()
        r = w.unica()
        assert (r["status"], r["motivo"]) == (svc.INCOMPLETO, motivo)
        assert w.upload.fanouts == 0
        assert [k for k, _ in w.donos] == ["video_pronto_incompleto"]
        assert len(w.grupo) == 1 and "faltou" in w.grupo[0]
        assert "video_pronto_incompleto" in w.tipos()

    def test_um_video_horizontal_preenche_o_campo(self):
        w = World()
        w.upload.pastas[ID_A] = [Video("h", "youtube")]
        r = self._enviar(w)
        assert r["status"] == svc.CONCLUIDO and r["video_imovel_youtube_id"] == "yt_h"
        assert w.imovel.chamadas == [{"codigo": "ONE10898", "youtube_video_id": "yt_h", "origem": "julia",
                                      "motivo": svc.MOTIVO_CAMPO_IMOVEL, "upload_job_id": w.imovel.chamadas[0]["upload_job_id"],
                                      "kind": "youtube"}]
        assert w.grupo == []  # success is never posted in the group
        kind, texto = w.donos[0]
        assert kind == "video_pronto_concluido" and "https://youtu.be/yt_h" in texto
        assert w.tipos()[:4] == ["video_pronto_recebido", "video_pronto_pareado", "video_pronto_upload_iniciado",
                                 "video_pronto_concluido"]

    def test_um_video_vertical_nao_toca_o_campo(self):
        w = World()
        w.upload.pastas[ID_A] = [Video("v", "shorts")]
        r = self._enviar(w)
        assert r["status"] == svc.CONCLUIDO and r["video_imovel_youtube_id"] is None
        assert w.imovel.chamadas == []
        assert "https://youtube.com/shorts/yt_v" in w.donos[0][1]

    def test_varios_videos_todos_enviados_o_primeiro_horizontal_vai_ao_campo(self):
        w = World()
        w.upload.pastas[ID_A] = [Video("s1", "shorts"), Video("h1", "youtube"), Video("h2", "youtube")]
        r = self._enviar(w)
        assert r["status"] == svc.CONCLUIDO
        assert len(w.upload.execucoes) == 3
        assert [c["youtube_video_id"] for c in w.imovel.chamadas] == ["yt_h1"]

    def test_pasta_vazia(self):
        w = World()
        r = self._enviar(w)
        assert (r["status"], r["motivo"]) == (svc.SEM_VIDEOS, svc.MOTIVO_PASTA_VAZIA)
        assert [k for k, _ in w.donos] == ["video_pronto_sem_videos"]
        assert len(w.grupo) == 1 and "Não encontrei vídeos" in w.grupo[0]
        assert w.jobs.do_tipo(svc.JOB_RETRY) == []  # nothing to retry
        assert "video_pronto_sem_videos" in w.tipos()

    def test_pasta_inacessivel_avisa_o_grupo_na_hora(self):
        w = World()
        w.upload.pastas[ID_A] = gdrive_service.GoogleDriveError("403 forbidden")
        r = self._enviar(w)
        assert (r["status"], r["motivo"]) == (svc.FALHOU, svc.MOTIVO_PASTA_INACESSIVEL)
        assert len(w.grupo) == 1 and "compartilhada" in w.grupo[0]
        assert len(w.jobs.do_tipo(svc.JOB_RETRY)) == 1

    def test_imovel_inexistente(self):
        w = World()
        w.upload.pastas[ID_A] = [Video("a", "youtube")]
        r = self._enviar(w, f"ONE99999 {PASTA_A}")
        assert (r["status"], r["motivo"]) == (svc.FALHOU, svc.MOTIVO_IMOVEL_NAO_ENCONTRADO)
        assert w.upload.fanouts == 0

    def test_imovel_fora_do_catalogo_e_buscado_no_vista_antes_de_desistir(self):
        """ONE11120 (2026-12-16): a pending listing `/imoveis/listar` never returns is fetched on demand (`/imoveis/detalhes` with
        showInternal+showSuspended) and the upload proceeds."""
        pedidos: list[str] = []

        async def garantir(org_id, codigo):
            pedidos.append(codigo)
            w.catalogo.add(codigo)  # what `garantir_no_catalogo` -> `refresh_codigo` leaves behind: the code in the catalog
            return True

        w = World(garantir_catalogo=garantir)
        w.catalogo.discard("ONE11120")
        w.codigo_da_pasta[ID_A] = "ONE11120"
        w.upload.pastas[ID_A] = [Video("a", "youtube")]
        r = self._enviar(w, f"ONE11120 {PASTA_A}")
        assert pedidos == ["ONE11120"] and r["status"] != svc.FALHOU and w.upload.fanouts == 1

    def test_imovel_que_nem_o_vista_tem_continua_nao_encontrado(self):
        pedidos: list[str] = []

        async def garantir(org_id, codigo):
            pedidos.append(codigo)
            return False  # `[]` even with the flags

        w = World(garantir_catalogo=garantir)
        w.upload.pastas[ID_A] = [Video("a", "youtube")]
        r = self._enviar(w, f"ONE99999 {PASTA_A}")
        assert pedidos == ["ONE99999"] and (r["status"], r["motivo"]) == (svc.FALHOU, svc.MOTIVO_IMOVEL_NAO_ENCONTRADO)
        assert w.upload.fanouts == 0

    def test_falha_parcial_mantem_os_sucessos(self):
        w = World()
        w.upload.pastas[ID_A] = [Video("ok", "youtube"), Video("ruim", "shorts", falhas=5)]
        r = self._enviar(w)
        assert r["status"] == svc.PARCIAL
        publicados = [j for j in w.upload.jobs.values() if j["status"] == "published"]
        assert [j["youtube_video_id"] for j in publicados] == ["yt_ok"]
        assert w.imovel.chamadas[0]["youtube_video_id"] == "yt_ok"
        assert w.grupo == []  # the first failure is retried before the group hears about it
        assert [k for k, _ in w.donos] == ["video_pronto_parcial"]


# ─── retry ──────────────────────────────────────────────────────────────────
class TestRetry:
    def test_retry_automatico_so_dos_falhos_e_sem_segundo(self):
        w = World()
        w.upload.pastas[ID_A] = [Video("ok", "youtube"), Video("ruim", "shorts", falhas=5)]
        w.msg(f"ONE10898 {PASTA_A}")
        w.relogio.avancar(30)
        w.drenar()
        [retry] = w.jobs.do_tipo(svc.JOB_RETRY)
        assert retry["scheduled_for"] == w.relogio.t + timedelta(seconds=120)
        w.relogio.avancar(60)
        assert w.drenar() == []  # not due yet
        w.relogio.avancar(60)
        assert w.drenar() == [svc.PARCIAL]
        r = w.unica()
        ruim = next(j for j in w.upload.jobs.values() if j["file_name"] == "ruim")
        assert w.upload.retentados == [ruim["id"]]  # the published child is never re-uploaded
        assert r["tentativas_retry"] == 1
        assert len(w.jobs.do_tipo(svc.JOB_RETRY)) == 1  # no second automatic retry
        assert len(w.grupo) == 1 and "mesmo depois de tentar de novo" in w.grupo[0]
        assert [k for k, _ in w.donos] == ["video_pronto_parcial", "video_pronto_parcial"]
        assert len(w.imovel.chamadas) == 1  # the field was written once

    def test_retry_que_recupera_conclui(self):
        w = World()
        w.upload.pastas[ID_A] = [Video("ok", "youtube"), Video("tarde", "youtube", falhas=1)]
        w.msg(f"ONE10898 {PASTA_A}")
        w.relogio.avancar(30)
        w.drenar()
        w.relogio.avancar(120)
        assert w.drenar() == [svc.CONCLUIDO]
        assert w.grupo == []
        assert w.donos[-1][0] == "video_pronto_concluido" and "após nova tentativa" in w.donos[-1][1]

    def test_retry_de_fanout_que_falhou_refaz_a_pasta(self):
        w = World()
        w.upload.pastas[ID_A] = gdrive_service.GoogleDriveError("timeout")
        w.msg(f"ONE10898 {PASTA_A}")
        w.relogio.avancar(30)
        w.drenar()
        w.upload.pastas[ID_A] = [Video("a", "youtube")]
        w.relogio.avancar(120)
        assert w.drenar() == [svc.CONCLUIDO]
        assert w.upload.fanouts == 2

    def test_retry_manual_depois_do_automatico(self):
        w = World()
        w.upload.pastas[ID_A] = [Video("ruim", "youtube", falhas=2)]
        w.msg(f"ONE10898 {PASTA_A}")
        w.relogio.avancar(30)
        w.drenar()
        w.relogio.avancar(120)
        assert w.drenar() == [svc.FALHOU]
        rid = w.unica()["id"]
        out = run(w.service.solicitar_retry(ORG, rid, ator_id="u1"))
        assert out == {"submissao_id": rid, "tentativa": 2, "agendado": True}
        assert w.drenar() == [svc.CONCLUIDO]
        assert w.unica()["tentativas_retry"] == 2

    def test_retry_manual_recusa_o_que_nao_e_retentavel(self):
        w = World()
        w.upload.pastas[ID_A] = [Video("a", "youtube")]
        w.msg(f"ONE10898 {PASTA_A}")
        w.relogio.avancar(30)
        w.drenar()
        with pytest.raises(svc.RetryRecusado):
            run(w.service.solicitar_retry(ORG, w.unica()["id"], ator_id="u1"))
        with pytest.raises(svc.SubmissaoNaoEncontrada):
            run(w.service.solicitar_retry("99999999-9999-9999-9999-999999999999", w.unica()["id"], ator_id="u1"))


# ─── remake replaces / identical file skipped (owner 2026-11-28) ────────────
class TestRefacao:
    def _postar(self, w: World, texto: str = f"ONE10898 {PASTA_A}", remetente: str = EDITOR) -> None:
        w.msg(texto, remetente=remetente)
        w.relogio.avancar(30)
        w.drenar()
        w.relogio.avancar(600)

    def _ultima(self, w: World) -> dict:
        return max(w.repo.rows.values(), key=lambda r: list(w.repo.rows).index(r["id"]))

    def test_o_fluxo_pede_o_skip_por_arquivo_ao_modulo_youtube(self):
        w = World()
        w.upload.pastas[ID_A] = [Video("h", "youtube")]
        self._postar(w)
        assert w.upload.skip_pedido == [True]

    def test_reenvio_depois_de_pasta_vazia_e_permitido(self):
        w = World()
        self._postar(w)
        w.upload.pastas[ID_A] = [Video("a", "youtube")]
        self._postar(w)
        assert sorted(r["status"] for r in w.repo.rows.values()) == [svc.CONCLUIDO, svc.SEM_VIDEOS]

    def test_arquivo_identico_repostado_e_ignorado_ja_publicado(self):
        w = World()
        w.upload.pastas[ID_A] = [Video("h", "youtube"), Video("s", "shorts")]
        self._postar(w)
        privados_antes, execucoes_antes, donos_antes = list(w.youtube.privados), len(w.upload.execucoes), len(w.donos)
        self._postar(w)  # the same code + folder, the same files
        novo = self._ultima(w)
        assert (novo["status"], novo["motivo"]) == (svc.JA_PUBLICADO, svc.MOTIVO_JA_PUBLICADO)
        assert len(w.upload.execucoes) == execucoes_antes  # nothing uploaded
        assert w.youtube.privados == privados_antes  # no YouTube call
        assert novo["batch_id"] is None
        kind, texto = w.donos[donos_antes]
        assert kind == "video_pronto_ja_publicado" and "nada novo" in texto and "https://youtu.be/yt_h" in texto
        assert w.grupo == []  # nothing in the group
        assert w.jobs.do_tipo(svc.JOB_RETRY) == []
        assert "video_pronto_ja_publicado" in w.tipos()
        assert len(w.imovel.chamadas) == 1  # the field is not touched again

    def test_refacao_sobe_o_novo_privatiza_o_antigo_e_move_o_campo(self):
        w = World()
        antigo = w.upload.publicado_antes("ONE10898", "velho", "youtube")
        w.imovel.apontar("ONE10898", "yt_velho", "julia")
        w.upload.pastas[ID_A] = [Video("novo", "youtube")]
        self._postar(w)
        r = w.unica()
        assert r["status"] == svc.CONCLUIDO
        assert w.youtube.privados == ["yt_velho"]
        assert w.upload.jobs[antigo["id"]]["privacy_status"] == "private"  # the catalog mirror
        assert w.imovel.atual["ONE10898"].youtube_video_id == "yt_novo"
        assert [c["youtube_video_id"] for c in w.imovel.chamadas] == ["yt_novo"]
        ev = [p for t, p in w.eventos if t == "video_pronto_substituido"]
        assert ev == [{"submissao_id": r["id"], "codigo": "ONE10898", "batch_id": r["batch_id"],
                       "youtube_video_id": "yt_velho", "upload_job_id": antigo["id"], "target_format": "youtube",
                       "resultado": "privado", "origem": "upload_job"}]
        kind, texto = w.donos[-1]
        assert kind == "video_pronto_concluido"
        assert "https://youtu.be/yt_novo" in texto and "ficaram privados" in texto and "https://youtu.be/yt_velho" in texto

    def test_pasta_com_um_identico_e_um_novo_so_o_novo_sobe_e_so_o_seu_tipo_e_substituido(self):
        w = World()
        w.upload.pastas[ID_A] = [Video("h1", "youtube"), Video("s1", "shorts")]
        self._postar(w)
        assert w.youtube.privados == []
        # the editor re-edits the Short only and re-posts the same folder
        w.upload.pastas[ID_A] = [Video("h1", "youtube"), Video("s2", "shorts")]
        self._postar(w)
        novo = self._ultima(w)
        assert novo["status"] == svc.CONCLUIDO
        do_lote = [j for j in w.upload.jobs.values() if j["batch_id"] == novo["batch_id"]]
        assert [j["file_name"] for j in do_lote] == ["s2"]  # the identical standard video is not uploaded again
        assert w.youtube.privados == ["yt_s1"]  # only the Short kind is superseded; yt_h1 stays public
        assert w.imovel.atual["ONE10898"].youtube_video_id == "yt_h1"  # Shorts never move the field
        assert "1 arquivo(s) da pasta já estavam publicados" in w.donos[-1][1]

    def test_novo_upload_que_falha_nao_privatiza_o_antigo(self):
        w = World()
        w.upload.publicado_antes("ONE10898", "velho", "youtube")
        w.imovel.apontar("ONE10898", "yt_velho", "julia")
        w.upload.pastas[ID_A] = [Video("novo", "youtube", falhas=5)]
        self._postar(w)
        assert w.unica()["status"] == svc.FALHOU
        assert w.youtube.privados == []
        assert w.imovel.atual["ONE10898"].youtube_video_id == "yt_velho"
        assert "video_pronto_substituido" not in w.tipos()

    def test_privacidade_recusada_e_registrada_e_a_submissao_conclui(self):
        w = World()
        w.upload.publicado_antes("ONE10898", "velho", "youtube")
        w.youtube.recusar.add("yt_velho")
        w.upload.pastas[ID_A] = [Video("novo", "youtube")]
        self._postar(w)
        assert w.unica()["status"] == svc.CONCLUIDO
        ev = [p for t, p in w.eventos if t == "video_pronto_substituido"]
        assert [(e["youtube_video_id"], e["resultado"], e["erro"]) for e in ev] == [("yt_velho", "recusado", "YouTubeServiceError")]
        assert "Não consegui deixar privados" in w.donos[-1][1]
        assert w.imovel.atual["ONE10898"].youtube_video_id == "yt_novo"  # the field still moves

    def test_refacao_so_de_shorts_privatiza_os_shorts_antigos_e_nao_toca_o_campo(self):
        w = World()
        w.upload.publicado_antes("ONE10898", "padrao", "youtube")
        w.upload.publicado_antes("ONE10898", "short_velho", "shorts")
        w.imovel.apontar("ONE10898", "yt_padrao", "julia")
        w.upload.pastas[ID_A] = [Video("short_novo", "shorts")]
        self._postar(w)
        assert w.unica()["status"] == svc.CONCLUIDO
        assert w.youtube.privados == ["yt_short_velho"]
        assert w.imovel.chamadas == [] and w.imovel.atual["ONE10898"].youtube_video_id == "yt_padrao"

    def test_campo_apontando_para_video_do_vista_tenta_privatizar_e_tolera_a_recusa(self):
        w = World()
        w.imovel.apontar("ONE10898", "VISTA123456", "vista")
        w.youtube.recusar.add("VISTA123456")  # not our channel
        w.upload.pastas[ID_A] = [Video("novo", "youtube")]
        self._postar(w)
        assert w.unica()["status"] == svc.CONCLUIDO
        ev = [p for t, p in w.eventos if t == "video_pronto_substituido"]
        assert [(e["youtube_video_id"], e["resultado"], e["origem"]) for e in ev] == [("VISTA123456", "recusado", "extra")]
        assert w.imovel.atual["ONE10898"].youtube_video_id == "yt_novo"

    def test_campo_apontando_para_video_manual_e_privatizado(self):
        w = World()
        w.imovel.apontar("ONE10898", "MANUAL12345", "manual")
        w.upload.pastas[ID_A] = [Video("novo", "youtube")]
        self._postar(w)
        assert w.youtube.privados == ["MANUAL12345"]

    def test_retry_nao_privatiza_o_que_o_proprio_lote_publicou(self):
        w = World()
        w.upload.publicado_antes("ONE10898", "velho", "youtube")
        w.upload.pastas[ID_A] = [Video("ok", "youtube"), Video("tarde", "youtube", falhas=1)]
        w.msg(f"ONE10898 {PASTA_A}")
        w.relogio.avancar(30)
        w.drenar()
        w.relogio.avancar(120)
        assert w.drenar() == [svc.CONCLUIDO]
        assert w.youtube.privados == ["yt_velho"]  # once; yt_ok (same batch) never superseded

    def test_falha_do_passo_de_substituicao_inteiro_nao_derruba_o_upload(self):
        def quebra(org):
            raise RuntimeError("no credentials")

        w = World(ciclo_video_factory=quebra)
        w.upload.pastas[ID_A] = [Video("novo", "youtube")]
        self._postar(w)
        assert w.unica()["status"] == svc.CONCLUIDO
        assert ("acao_falhou", {"acao": "video_pronto_substituir", "submissao_id": w.unica()["id"],
                                "codigo": "ONE10898"}) in w.eventos


# ─── shared videos stay public (owner 2026-11-28) ───────────────────────────
class TestVideoCompartilhado:
    def _postar(self, w: World) -> None:
        w.msg(f"ONE10898 {PASTA_A}")
        w.relogio.avancar(30)
        w.drenar()

    def test_video_do_campo_usado_por_outros_imoveis_fica_publico_e_o_campo_move(self):
        w = World()
        w.imovel.apontar("ONE10898", "VISTA123456", "vista")
        for codigo in ("CA2411", "ONE20000", "AP0001"):
            w.imovel.apontar(codigo, "VISTA123456", "vista")
        w.upload.pastas[ID_A] = [Video("novo", "youtube")]
        self._postar(w)
        r = w.unica()
        assert r["status"] == svc.CONCLUIDO
        assert w.youtube.privados == []
        assert w.imovel.atual["ONE10898"].youtube_video_id == "yt_novo"
        assert w.imovel.atual["CA2411"].youtube_video_id == "VISTA123456"
        ev = [p for t, p in w.eventos if t == "video_pronto_substituido"]
        assert [(e["youtube_video_id"], e["resultado"], e["compartilhado_por"], e["exemplos"]) for e in ev] == [
            ("VISTA123456", "mantido_compartilhado", 3, ["AP0001", "CA2411", "ONE20000"])]
        dados = w.repo.dados_de(r["id"], svc.CONCLUIDO)
        assert (dados["mantidos_compartilhados"], dados["substituidos"], dados["substituicao_recusada"]) == (1, 0, 0)
        kind, texto = w.donos[-1]
        assert kind == "video_pronto_concluido"
        assert "mantido público, usado por 3 outro(s) imóvel(is) (ex.: AP0001, CA2411, ONE20000)" in texto
        assert "https://youtu.be/VISTA123456" in texto and "ficaram privados" not in texto

    def test_video_publicado_por_upload_de_outro_imovel_fica_publico(self):
        w = World()
        antigo = w.upload.publicado_antes("ONE10898", "velho", "youtube")
        w.upload.publicado_antes("CA2411", "velho", "youtube")  # same video id, another property's upload
        w.upload.pastas[ID_A] = [Video("novo", "youtube")]
        self._postar(w)
        assert w.youtube.privados == []
        assert w.upload.jobs[antigo["id"]]["privacy_status"] == "public"
        ev = [p for t, p in w.eventos if t == "video_pronto_substituido"]
        assert [(e["youtube_video_id"], e["resultado"], e["compartilhado_por"]) for e in ev] == [
            ("yt_velho", "mantido_compartilhado", 1)]

    def test_video_exclusivo_continua_privatizado(self):
        w = World()
        w.upload.publicado_antes("ONE10898", "velho", "youtube")
        w.imovel.apontar("CA2411", "yt_outro", "vista")  # another property, another video
        w.upload.pastas[ID_A] = [Video("novo", "youtube")]
        self._postar(w)
        assert w.youtube.privados == ["yt_velho"]

    def test_falha_na_verificacao_nao_privatiza_e_registra(self):
        w = World()
        w.upload.publicado_antes("ONE10898", "velho", "youtube")
        w.referencias.falha = True
        w.upload.pastas[ID_A] = [Video("novo", "youtube")]
        self._postar(w)
        r = w.unica()
        assert r["status"] == svc.CONCLUIDO
        assert w.youtube.privados == []
        assert w.imovel.atual["ONE10898"].youtube_video_id == "yt_novo"
        ev = [p for t, p in w.eventos if t == "video_pronto_substituido"]
        assert [(e["youtube_video_id"], e["resultado"], e["erro"]) for e in ev] == [
            ("yt_velho", "nao_verificado", "ConnectionError")]
        assert w.repo.dados_de(r["id"], svc.CONCLUIDO)["substituicao_nao_verificada"] == 1
        assert "Não consegui verificar se outros imóveis usam" in w.donos[-1][1]

# ─── the webhook entry ──────────────────────────────────────────────────────
class TestWebhook:
    def _ingerir(self, w: World, texto: str, chat: str = GRUPO, org: str = ORG) -> str:
        svc.limpar_cache_config()
        return run(svc.ingerir_do_webhook(org_id=org, connection_id=CONN, chat_id=chat, remetente=EDITOR,
                                          mensagem_id=str(uuid4()), texto=texto, service_factory=lambda: w.service))

    def test_grupo_ativo_entra(self):
        w = World()
        assert self._ingerir(w, "ONE10898") == "registrada"

    def test_outro_grupo_fora(self):
        w = World()
        assert self._ingerir(w, "ONE10898", chat="999@g.us") == "fora"
        assert w.repo.rows == {}

    def test_config_desligada_fora(self):
        w = World()
        w.repo.configs[ORG]["ativo"] = False
        assert self._ingerir(w, "ONE10898") == "fora"

    def test_sem_codigo_nem_link_nem_consulta(self):
        def nunca():
            raise AssertionError("the service is not even built for an irrelevant message")

        svc.limpar_cache_config()
        assert run(svc.ingerir_do_webhook(org_id=ORG, connection_id=CONN, chat_id=GRUPO, remetente=EDITOR,
                                          mensagem_id="x", texto="ok!", service_factory=nunca)) == "ignorada"

    def test_erro_nunca_escapa(self, caplog):
        def quebra():
            raise RuntimeError("boom")

        svc.limpar_cache_config()
        eventos: list = []
        out = run(svc.ingerir_do_webhook(org_id=ORG, connection_id=CONN, chat_id=GRUPO, remetente=EDITOR,
                                         mensagem_id="x", texto="ONE10898", service_factory=quebra,
                                         emitir=lambda org, tipo, payload: eventos.append((tipo, payload))))
        assert out == "erro"
        assert any("NOT ingested" in r.getMessage() for r in caplog.records)
        assert eventos == [("acao_falhou", {"acao": "video_pronto_receber", "motivo": "RuntimeError"})]


# ─── the job handlers ───────────────────────────────────────────────────────
class TestHandlers:
    def test_handlers_despacham_para_o_servico(self):
        w = World()
        w.upload.pastas[ID_A] = [Video("a", "youtube")]
        w.msg(f"ONE10898 {PASTA_A}")
        h = svc.handlers(service_factory=lambda: w.service)
        assert set(h) == set(svc.JOB_TYPES)

        @dataclass
        class J:
            payload: dict

        w.relogio.avancar(30)
        run(h[svc.JOB_PAREAR](J(w.jobs.do_tipo(svc.JOB_PAREAR)[0]["payload"])))
        run(h[svc.JOB_EXECUTAR](J(w.jobs.do_tipo(svc.JOB_EXECUTAR)[0]["payload"])))
        assert w.unica()["status"] == svc.CONCLUIDO


# ─── recovery after a restart (2026-12-01: the submission stayed `processando`, its job re-claimed -> obsoleto) ──
class TestRecuperacaoAposReinicio:
    def _morre_no_meio(self, w: World) -> dict:
        w.upload.pastas[ID_A] = [Video("a", "youtube"), Video("b", "shorts")]
        w.upload.morrer_em.add("b")
        w.msg(f"ONE10898 {PASTA_A}")
        w.relogio.avancar(30)
        with pytest.raises(MorteDoProcesso):
            w.drenar()
        r = w.unica()
        assert r["status"] == svc.PROCESSANDO and r["batch_id"]
        return r

    def test_job_reentregue_fecha_a_submissao_e_arma_o_retry(self):
        w = World()
        r = self._morre_no_meio(w)
        assert run(w.service.processar(r["id"], r["versao"])) == svc.PARCIAL
        assert w.repo.dados_de(r["id"], svc.PARCIAL)["motivo"] == svc.MOTIVO_UPLOAD_INTERROMPIDO
        assert len(w.upload.interrompidos) == 1
        assert [j["payload"]["tentativa"] for j in w.jobs.do_tipo(svc.JOB_RETRY)] == [1]

    def test_o_retry_reenvia_so_o_interrompido_nunca_o_publicado(self):
        w = World()
        r = self._morre_no_meio(w)
        run(w.service.processar(r["id"], r["versao"]))
        execucoes_antes = list(w.upload.execucoes)
        w.relogio.avancar(121)
        assert w.drenar() == [svc.CONCLUIDO]
        novas = w.upload.execucoes[len(execucoes_antes):]
        assert novas == w.upload.interrompidos  # only the dead child ran again

    def test_filho_ainda_vivo_nao_e_tocado(self):
        w = World()
        r = self._morre_no_meio(w)
        for j in w.upload.jobs.values():
            if j["status"] == "uploading":
                j["vivo"] = True
        assert run(w.service.processar(r["id"], r["versao"])) == "em_andamento"
        assert w.unica()["status"] == svc.PROCESSANDO and w.upload.interrompidos == []

    def test_executar_reentregue_tambem_recupera(self):
        w = World()
        r = self._morre_no_meio(w)
        assert run(w.service.executar(r["id"])) == svc.PARCIAL

    def test_tudo_publicado_so_faltou_fechar_conclui_normalmente(self):
        w = World()
        r = self._morre_no_meio(w)
        for j in w.upload.jobs.values():
            if j["status"] == "uploading":
                j.update(status="published", youtube_video_id="yt_b")
        assert run(w.service.processar(r["id"], r["versao"])) == svc.CONCLUIDO
        assert w.upload.interrompidos == []

    def test_sem_lote_recente_espera_e_antigo_falha(self):
        w = World()
        w.upload.pastas[ID_A] = [Video("a", "youtube")]
        r = w.repo.criar(ORG, {"connection_id": CONN, "chat_id": GRUPO, "remetente": EDITOR, "codigo": "ONE10898",
                               "drive_folder_url": PASTA_A, "drive_folder_id": ID_A, "exclusividade": False,
                               "status": svc.AGUARDANDO, "versao": 1, "due_at": w.relogio.t.isoformat(),
                               "ids_mensagens": ["m1"]})
        w.repo.transicionar(ORG, r["id"], de=svc.AGUARDANDO, para=svc.PROCESSANDO, evento="upload_iniciado", dados={})
        w.repo.atualizar(r["id"], {"updated_at": w.relogio.t.isoformat()})
        assert run(w.service.recuperar_interrompida(r)) == "em_andamento"
        w.relogio.avancar(svc.PARADA_SEM_LOTE_S + 1)
        assert run(w.service.recuperar_interrompida(r)) == svc.FALHOU
        assert w.jobs.do_tipo(svc.JOB_RETRY)

    def test_varredura_recupera_as_submissoes_paradas(self):
        from app.modules.youtube.services.upload_recovery import recover_videos_prontos

        w = World()
        r = self._morre_no_meio(w)
        assert run(recover_videos_prontos(w.service)) == [(r["id"], svc.PARCIAL)]

    def test_ultima_traz_a_submissao_e_os_videos(self):
        w = World()
        r = self._morre_no_meio(w)
        out = w.service.ultima(ORG)
        assert out["submissao"]["id"] == r["id"] and len(out["videos"]) == 2


# ─── 2026-12-15 prod: the reconnect replay scrambled the pairing ────────────
# the real folders of 2026-12-15
ID66 = "1y3e3XZSADESB-j2ylHOFT1_GZPOI2H1v"
P66 = f"https://drive.google.com/drive/folders/{ID66}?usp=sharing"
ID20 = "1xbDi7NKIL2QwMTPvMVHX5G4xmxVccmZo"
P20 = f"https://drive.google.com/drive/folders/{ID20}?usp=drive_link"
BRT = timezone(timedelta(hours=-3))
EDITOR_LID = "203749161046163@lid"


def _sequencia_de_12_15() -> list[dict]:
    """What the editor posted on 2026-12-15 while the line was down (LINK then CODE, per property)."""
    from tests.support.julia_videos_prontos_fakes import waha_msg

    dia = lambda h, m, s: datetime(2026, 12, 15, h, m, s, tzinfo=BRT)  # noqa: E731
    return [
        waha_msg(P66, enviada_em=dia(11, 45, 15), keyid="3EB0L66", remetente=EDITOR_LID),
        waha_msg("ONE11066", enviada_em=dia(11, 45, 19), keyid="3EB0C66", remetente=EDITOR_LID),
        waha_msg(P20, enviada_em=dia(14, 26, 51), keyid="3EB0L20", remetente=EDITOR_LID),
        waha_msg("ONE11120", enviada_em=dia(14, 26, 54), keyid="3EB0C20", remetente=EDITOR_LID),
    ]


def _mundo_de_12_15() -> World:
    w = World()
    w.relogio.t = datetime(2026, 12, 15, 14, 56, 30, tzinfo=BRT)
    w.upload.pastas[ID66] = [Video("YT ONE11066.mp4", "youtube"), Video("REELS ONE11066.mp4", "shorts")]
    w.upload.pastas[ID20] = [Video("YT ONE11120.mp4", "youtube"), Video("REELS ONE11120.mp4", "shorts")]
    return w


def _pares(w: World) -> dict:
    return {r["codigo"]: (r["drive_folder_id"], r["status"]) for r in w.repo.rows.values()}


class TestReplayDaReconexao:
    @pytest.mark.parametrize("ordem", [(3, 0, 1, 2), (1, 3, 2, 0), (2, 3, 0, 1), (0, 1, 2, 3)])
    def test_rajada_embaralhada_pareia_por_horario_da_mensagem(self, ordem):
        w = _mundo_de_12_15()
        seq = _sequencia_de_12_15()
        for i in ordem:  # WAHA's replay at 14:56, in scrambled arrival order, ~1 s apart
            assert w.entregar(seq[i]) == "registrada"
            w.relogio.avancar(1)
        w.relogio.avancar(30)
        w.drenar()
        assert _pares(w) == {"ONE11066": (ID66, svc.CONCLUIDO), "ONE11120": (ID20, svc.CONCLUIDO)}
        publicados = {j["file_name"]: j["product_code"] for j in w.upload.jobs.values()}
        assert publicados == {"YT ONE11066.mp4": "ONE11066", "REELS ONE11066.mp4": "ONE11066",
                              "YT ONE11120.mp4": "ONE11120", "REELS ONE11120.mp4": "ONE11120"}
        assert {c["codigo"]: c["youtube_video_id"] for c in w.imovel.chamadas} == {
            "ONE11066": "yt_YT ONE11066.mp4", "ONE11120": "yt_YT ONE11120.mp4"}
        assert w.grupo == []  # no "faltou ..." in the group
        assert "video_pronto_incompleto" not in w.tipos()
        assert sorted(r["remetente"] for r in w.repo.rows.values()) == [EDITOR_LID, EDITOR_LID]

    def test_rajada_entregue_duas_vezes_conta_uma(self):
        w = _mundo_de_12_15()
        seq = _sequencia_de_12_15()
        for m in seq + seq[::-1]:
            w.entregar(m)
        w.relogio.avancar(30)
        w.drenar()
        assert len(w.repo.rows) == 2 and len(w.repo.mensagens) == 4

    def test_recuperacao_e_replay_dao_o_mesmo_resultado(self):
        w = _mundo_de_12_15()
        w.grupo_waha = _sequencia_de_12_15()
        out = run(w.service.recuperar_grupo(ORG, motivo="manual"))
        assert out == {"status": "ok", "lidas": 4, "novas": 4, "ja_vistas": 0, "ignoradas": 0}
        for m in reversed(_sequencia_de_12_15()):  # WAHA's own replay arrives afterwards: every message already read
            assert w.entregar(m) == "duplicada"
        w.relogio.avancar(30)
        w.drenar()
        assert _pares(w) == {"ONE11066": (ID66, svc.CONCLUIDO), "ONE11120": (ID20, svc.CONCLUIDO)}
        assert w.grupo == []
        origem = {m["origem"] for m in w.repo.mensagens.values()}
        assert origem == {svc.ORIGEM_RECUPERACAO}

    def test_a_metade_ainda_no_ar_nao_gera_faltou(self):
        """The replay stalls after L20: L20 waits for its code (no group message); C20 arrives minutes later and pairs."""
        w = _mundo_de_12_15()
        seq = _sequencia_de_12_15()
        for m in (seq[2], seq[0], seq[1]):
            w.entregar(m)
        w.relogio.avancar(30)
        w.drenar()
        assert _pares(w) == {"ONE11066": (ID66, svc.CONCLUIDO)}
        assert w.grupo == [] and "video_pronto_incompleto" not in w.tipos()
        w.relogio.avancar(240)
        w.entregar(seq[3])
        w.relogio.avancar(30)
        w.drenar()
        assert _pares(w) == {"ONE11066": (ID66, svc.CONCLUIDO), "ONE11120": (ID20, svc.CONCLUIDO)}
        assert w.grupo == []

    def test_metade_que_nunca_completa_fecha_depois_da_janela(self):
        w = _mundo_de_12_15()
        w.entregar(_sequencia_de_12_15()[2])
        w.relogio.avancar(30)
        w.drenar()
        assert w.repo.rows == {}
        w.relogio.avancar(svc.JANELA_PAR_S)
        w.drenar()
        assert [(r["status"], r["motivo"]) for r in w.repo.rows.values()] == [(svc.INCOMPLETO, svc.MOTIVO_FALTOU_CODIGO)]
        assert len(w.grupo) == 1

    @pytest.mark.parametrize("primeiro,segundo", [("ONE10898", PASTA_A), (PASTA_A, "ONE10898")])
    def test_codigo_e_link_a_29s_pareiam_em_qualquer_ordem(self, primeiro, segundo):
        w = World()
        w.upload.pastas[ID_A] = [Video("a", "youtube")]
        w.msg(primeiro)
        w.relogio.avancar(29)
        w.msg(segundo)
        w.relogio.avancar(30)
        w.drenar()
        assert _pares(w) == {"ONE10898": (ID_A, svc.CONCLUIDO)}
        assert w.grupo == []


class TestConferenciaAntesDoUpload:
    """Owner 2026-12-15: every video name must carry the submission code (and the folder name, when it names one)."""

    def _postar(self, w: World, codigo: str, pasta: str) -> dict:
        w.msg(pasta)
        w.msg(codigo)
        w.relogio.avancar(30)
        w.drenar()
        return w.unica()

    def _recusada(self, w: World, r: dict, encontrado: str) -> None:
        assert (r["status"], r["motivo"]) == (svc.FALHOU, svc.MOTIVO_CODIGO_DIVERGENTE)
        assert w.upload.fanouts == 0 and w.upload.jobs == {} and w.imovel.chamadas == []  # refused BEFORE the upload
        assert w.grupo == [] and w.jobs.do_tipo(svc.JOB_RETRY) == []
        kind, texto = w.donos[-1]
        assert kind == "video_pronto_falhou" and "NADA foi enviado" in texto
        assert f"Esperado: {r['codigo']}" in texto and encontrado in texto
        assert w.repo.dados_de(r["id"], svc.FALHOU)["detalhe"] == encontrado
        ev = next(p for t, p in w.eventos if t == "video_pronto_falhou")
        assert ev["motivo"] == svc.MOTIVO_CODIGO_DIVERGENTE and ev["detalhe"] == encontrado

    def test_caso_real_one11066_com_a_pasta_do_one11120(self):
        w = _mundo_de_12_15()
        r = self._postar(w, "ONE11066", P20)  # the 2026-12-15 mix-up: ONE11120's folder posted as ONE11066
        self._recusada(w, r, "ONE11120")

    def test_nome_da_pasta_com_outro_codigo(self):
        w = World()
        w.upload.pastas[ID_A] = [Video("a", "youtube")]
        w.nome_da_pasta[ID_A] = "ONE11120 - Ed. Solar"
        self._recusada(w, self._postar(w, "ONE10898", PASTA_A), "ONE11120")

    def test_video_sem_codigo_no_nome_e_recusado(self):
        w = World()
        w.upload.pastas[ID_A] = [Video("a", "youtube", arquivo="video final.mp4")]
        self._recusada(w, self._postar(w, "ONE10898", PASTA_A), gdrive_service.SEM_CODIGO)

    def test_pasta_certa_passa_e_o_fanout_tambem_confere(self):
        w = _mundo_de_12_15()
        r = self._postar(w, "ONE11066", P66)
        assert r["status"] == svc.CONCLUIDO
        assert w.upload.codigo_pedido == ["ONE11066"]  # the fan-out's own name check is asked for too
        assert w.imovel.chamadas[-1]["kind"] == "youtube"  # S1's Shorts guard is always armed on this path

    def test_listagem_ilegivel_nao_e_veredito(self):
        w = World()
        w.upload.pastas[ID_A] = [Video("a", "youtube")]
        w.service._listar_pasta = lambda url: (_ for _ in ()).throw(gdrive_service.GoogleDriveError("listing down"))
        r = self._postar(w, "ONE10898", PASTA_A)
        assert r["status"] == svc.CONCLUIDO and w.upload.codigo_pedido == ["ONE10898"]


class TestCorrigir:
    """The 2026-12-15 prod case: ONE11066's submission published ONE11120's videos (jPjfBV8MuGY + 59II2nOYiTs)."""

    def _publicado_errado(self) -> tuple[World, dict]:
        w = _mundo_de_12_15()
        w.upload.pastas[ID20] = [Video("YT ONE11120.mp4", "youtube", file_id="drv_yt20"),
                                 Video("REELS ONE11120.mp4", "shorts", file_id="drv_reels20")]
        w.service._listar_pasta = lambda url: gdrive_service.ListagemPasta(nome=None, arquivos=[])  # pre-gate image
        w.msg(P20)
        w.msg("ONE11066")
        w.relogio.avancar(30)
        w.drenar()
        r = w.unica()
        assert r["status"] == svc.CONCLUIDO
        ids = {j["file_name"]: j for j in w.upload.jobs.values()}
        ids["YT ONE11120.mp4"]["youtube_video_id"] = "jPjfBV8MuGY"
        ids["REELS ONE11120.mp4"]["youtube_video_id"] = "59II2nOYiTs"
        w.repo.atualizar(r["id"], {"video_imovel_youtube_id": "jPjfBV8MuGY"})
        w.imovel.apontar("ONE11066", "jPjfBV8MuGY", "julia")
        w.service._listar_pasta = w._listar_pasta
        return w, w.unica()

    def test_apaga_restaura_o_campo_e_marca_corrigida(self):
        w, r = self._publicado_errado()
        w.imovel.anteriores[("ONE11066", "jPjfBV8MuGY")] = "AntigoVid66"
        out = run(w.service.corrigir(ORG, r["id"], ator_id="dono"))
        assert sorted(w.yt_org.apagados) == ["59II2nOYiTs", "jPjfBV8MuGY"] and w.yt_org.privados == []
        assert out["apagados"] == 2 and out["escopo_insuficiente"] is False
        assert out["campo"]["acao"] == "restaurado" and w.imovel.atual["ONE11066"].youtube_video_id == "AntigoVid66"
        assert out["campo"]["vista"] == "enviado" and "Vista atualizado" in w.donos[-1][1]
        assert w.imovel.chamadas[-1]["remover"] is True  # one path: S1's remover (SW + Vista)
        assert w.unica()["status"] == svc.CORRIGIDA
        assert all(j["status"] == "failed" for j in w.upload.jobs.values())  # no longer "published" for anything
        assert "video_pronto_corrigido" in w.tipos()
        assert w.donos[-1][0] == "video_pronto_corrigido" and "apagado do YouTube" in w.donos[-1][1]
        assert w.jobs.do_tipo(svc.JOB_RECUPERAR_GRUPO)[0]["payload"] == {"org_id": ORG, "motivo": "correcao"}

    def test_token_sem_escopo_de_apagar_deixa_privado_e_diz_por_que(self):
        w, r = self._publicado_errado()
        w.yt_org.escopos_concedidos = ["https://www.googleapis.com/auth/youtube.upload"]
        out = run(w.service.corrigir(ORG, r["id"], ator_id="dono"))
        assert w.yt_org.apagados == [] and sorted(w.yt_org.privados) == ["59II2nOYiTs", "jPjfBV8MuGY"]
        assert out["escopo_insuficiente"] is True
        assert all(v == {**v, "apagado": False, "motivo": "escopo", "privado": True} for v in out["videos"])
        assert "reconecte o YouTube" in w.donos[-1][1]
        assert out["campo"]["acao"] == "removido" and "ONE11066" not in w.imovel.atual
        assert out["campo"]["vista"] == "enviado"

    def test_depois_da_correcao_a_recuperacao_pareia_certo_e_reenvia(self):
        """(d): the catch-up re-reads the group; the corrected submission's messages no longer count as read and
        ONE11120's files (published under ONE11066 before) are uploaded again for ONE11120 -- never `ja_publicado`."""
        w, r = self._publicado_errado()
        # the messages, as WAHA's store holds them (ids = the ones the wrong submission recorded)
        seq = _sequencia_de_12_15()
        for m in w.repo.mensagens.values():
            m["submissao_id"] = None  # the image before 431 never stored them
        w.repo.mensagens.clear()
        w.repo.atualizar(r["id"], {"ids_mensagens": [seq[2]["id"], seq[1]["id"]]})
        w.grupo_waha = seq
        run(w.service.corrigir(ORG, r["id"], ator_id="dono"))
        w.drenar()  # the catch-up job
        w.relogio.avancar(30)
        w.drenar()
        finais = {x["codigo"]: (x["drive_folder_id"], x["status"]) for x in w.repo.rows.values() if x["id"] != r["id"]}
        assert finais == {"ONE11066": (ID66, svc.CONCLUIDO), "ONE11120": (ID20, svc.CONCLUIDO)}
        novos = {j["file_name"]: j["product_code"] for j in w.upload.jobs.values() if j["status"] == "published"}
        assert novos == {"YT ONE11066.mp4": "ONE11066", "REELS ONE11066.mp4": "ONE11066",
                         "YT ONE11120.mp4": "ONE11120", "REELS ONE11120.mp4": "ONE11120"}

    def test_recusa_o_que_nao_pode_ser_corrigido(self):
        w, r = self._publicado_errado()
        run(w.service.corrigir(ORG, r["id"], ator_id="dono"))
        with pytest.raises(svc.CorrecaoRecusada):
            run(w.service.corrigir(ORG, r["id"], ator_id="dono"))
        with pytest.raises(svc.SubmissaoNaoEncontrada):
            run(w.service.corrigir("99999999-9999-9999-9999-999999999999", r["id"], ator_id="dono"))


class TestCorrigirLiberaIncompletas:
    """2026-12-16 prod: the 12-15 burst left THREE wrong submissions of one sender -- b5333bbb (ONE11066 + ONE11120's
    folder, concluido), 65c4617b (ONE11120, no link) and 1d8de7e6 (ONE11066's folder, no code). Correcting only
    b5333bbb freed C66 + L20 (2.7 h apart: unpairable) while L66 and C20 stayed locked in the two incomplete ones."""

    BURST = datetime(2026, 12, 15, 14, 56, 40, tzinfo=BRT)

    def _cena(self, *, pos_431: bool) -> tuple[World, dict, dict, dict]:
        w, errada = TestCorrigir()._publicado_errado()
        seq = _sequencia_de_12_15()
        l66, c66, l20, c20 = seq
        w.repo.mensagens.clear()
        w.repo.atualizar(errada["id"], {"remetente": EDITOR_LID, "ids_mensagens": [c66["id"], l20["id"]],
                                        "created_at": self.BURST.isoformat()})
        sem_link = self._incompleta(w, codigo="ONE11120", pasta=None, msg=c20, motivo=svc.MOTIVO_FALTOU_LINK)
        sem_codigo = self._incompleta(w, codigo=None, pasta=P66, msg=l66, motivo=svc.MOTIVO_FALTOU_CODIGO)
        if pos_431:  # the messages stored + linked (migration 431's table), WAHA's store re-read gives nothing new
            for sub, msgs in ((errada, (c66, l20)), (sem_link, (c20,)), (sem_codigo, (l66,))):
                for m in msgs:
                    ext = svc.extrair(m["body"])
                    row = w.repo.registrar_mensagem(ORG, {
                        "connection_id": CONN, "chat_id": GRUPO, "remetente": EDITOR_LID, "mensagem_id": m["id"],
                        "enviada_em": svc.epoch_para_datetime(m["timestamp"]).isoformat(),
                        "recebida_em": self.BURST.isoformat(), "origem": svc.ORIGEM_WEBHOOK, "codigo": ext.codigo,
                        "drive_folder_url": ext.drive_folder_url, "drive_folder_id": ext.drive_folder_id,
                        "exclusividade": False})
                    w.repo.vincular_mensagens([row["id"]], sub["id"])
        w.grupo_waha = seq
        w.grupo.clear()
        w.donos.clear()
        w.relogio.t = datetime(2026, 12, 16, 9, 0, tzinfo=BRT)  # the operator's correction, the next morning
        return w, w.repo.obter(errada["id"]), sem_link, sem_codigo

    def _incompleta(self, w: World, *, codigo, pasta, msg, motivo) -> dict:
        r = w.repo.criar(ORG, {"connection_id": CONN, "chat_id": GRUPO, "remetente": EDITOR_LID, "codigo": codigo,
                               "drive_folder_url": pasta, "drive_folder_id": ID66 if pasta else None,
                               "exclusividade": False, "status": svc.AGUARDANDO, "versao": 1,
                               "due_at": self.BURST.isoformat(), "ids_mensagens": [msg["id"]]})
        w.repo.transicionar(ORG, r["id"], de=svc.AGUARDANDO, para=svc.INCOMPLETO, evento="incompleto", dados={})
        w.repo.atualizar(r["id"], {"motivo": motivo, "created_at": (self.BURST + timedelta(seconds=2)).isoformat()})
        return w.repo.obter(r["id"])

    def _repareia(self, w: World, errada: dict) -> dict:
        out = run(w.service.corrigir(ORG, errada["id"], ator_id="dono"))
        for _ in range(3):
            w.drenar()
            w.relogio.avancar(31)
        w.drenar()
        return out

    def _finais(self, w: World, *ignorar: dict) -> dict:
        fora = {r["id"] for r in ignorar}
        return {x["codigo"]: (x["drive_folder_id"], x["status"]) for x in w.repo.rows.values() if x["id"] not in fora}

    @pytest.mark.parametrize("pos_431", [False, True])
    def test_uma_correcao_libera_as_metades_presas_e_tudo_pareia_certo(self, pos_431):
        w, errada, sem_link, sem_codigo = self._cena(pos_431=pos_431)
        out = self._repareia(w, errada)
        assert sorted(out["liberadas"]) == sorted([sem_link["id"], sem_codigo["id"]])
        for r in (errada, sem_link, sem_codigo):
            assert w.repo.obter(r["id"])["status"] == svc.CORRIGIDA
        assert w.repo.dados_de(sem_link["id"], svc.CORRIGIDA)["liberada_por"] == errada["id"]
        assert self._finais(w, errada, sem_link, sem_codigo) == {"ONE11066": (ID66, svc.CONCLUIDO),
                                                                 "ONE11120": (ID20, svc.CONCLUIDO)}
        assert w.grupo == []  # no "faltou ..." in the group
        assert w.yt_org.apagados and all(v.startswith(("jPjf", "59II")) for v in w.yt_org.apagados)

    def test_incompleta_de_outra_rajada_nao_e_liberada(self):
        w, errada, sem_link, sem_codigo = self._cena(pos_431=False)
        w.repo.atualizar(sem_link["id"], {"created_at": (self.BURST - timedelta(days=2)).isoformat()})
        out = run(w.service.corrigir(ORG, errada["id"], ator_id="dono", recuperar=True))
        assert out["liberadas"] == [sem_codigo["id"]]
        assert w.repo.obter(sem_link["id"])["status"] == svc.INCOMPLETO

    def test_incompleta_de_outro_remetente_nao_e_liberada(self):
        w, errada, sem_link, sem_codigo = self._cena(pos_431=False)
        w.repo.atualizar(sem_link["id"], {"remetente": OUTRO})
        out = run(w.service.corrigir(ORG, errada["id"], ator_id="dono"))
        assert out["liberadas"] == [sem_codigo["id"]]

    def test_sem_recuperar_nada_e_liberado(self):
        w, errada, sem_link, sem_codigo = self._cena(pos_431=False)
        out = run(w.service.corrigir(ORG, errada["id"], ator_id="dono", recuperar=False))
        assert out["liberadas"] == []
        assert w.repo.obter(sem_link["id"])["status"] == svc.INCOMPLETO

    def test_um_aviso_so_para_a_correcao_inteira(self):
        w, errada, sem_link, sem_codigo = self._cena(pos_431=True)
        run(w.service.corrigir(ORG, errada["id"], ator_id="dono"))
        assert [k for k, _ in w.donos] == ["video_pronto_corrigido"]
        texto = w.donos[0][1]
        assert "os vídeos eram de outro imóvel" in texto and "apagado do YouTube" in texto
        assert "código ONE11120 sem link (mensagem de 15/12 14:26)" in texto
        assert "link da pasta 1y3e3XZS… sem código (mensagem de 15/12 11:45)" in texto
        assert "(sem código)" not in texto

    def test_corrigir_incompleta_sozinha_diz_que_e_pareamento_liberado(self):
        """The notice of 2026-12-16: 'Submissão do imóvel ONE11120 corrigida (os vídeos eram de outro imóvel):' + an
        empty list, and '(sem código)' -- read as 'Julia did not find the code in the videos'."""
        w, errada, sem_link, sem_codigo = self._cena(pos_431=True)
        longe = (self.BURST - timedelta(days=2)).isoformat()
        for r in (errada, sem_link):  # the other two lie far from ONE11066's folder: nothing else to release
            w.repo.atualizar(r["id"], {"created_at": longe})
        for m in w.repo.mensagens.values():
            if m["submissao_id"] in (errada["id"], sem_link["id"]):
                m["enviada_em"] = longe
        out = run(w.service.corrigir(ORG, sem_codigo["id"], ator_id="dono"))
        assert out["liberadas"] == [] and out["videos"] == []
        kind, texto = w.donos[-1]
        assert kind == "video_pronto_corrigido"
        assert texto.startswith("🧹 Pareamento incompleto liberado para novo pareamento: link da pasta 1y3e3XZS… sem "
                                "código (mensagem de 15/12 11:45)")
        assert "outro imóvel" not in texto and "(sem código)" not in texto and "•" not in texto
        run(w.service.corrigir(ORG, sem_link["id"], ator_id="dono"))
        assert "Pareamento incompleto liberado para novo pareamento: código ONE11120 sem link (mensagem de 13/12 14:56)" in w.donos[-1][1]
        assert "outro imóvel" not in w.donos[-1][1]


class TestDesfechoVista:
    def _concluir(self, w: World) -> dict:
        w.upload.pastas[ID_A] = [Video("h", "youtube")]
        w.msg(f"ONE10898 {PASTA_A}")
        w.relogio.avancar(30)
        w.drenar()
        return w.unica()

    def test_sucesso_diz_que_o_link_foi_ao_vista(self):
        w = World()
        r = self._concluir(w)
        assert "Link do vídeo horizontal enviado ao Vista" in w.donos[-1][1]
        dados = w.repo.dados_de(r["id"], svc.CONCLUIDO)
        assert (dados["campo_imovel"], dados["vista"]) == ("definido", "enviado")
        evento = next(p for t, p in w.eventos if t == "video_pronto_concluido")
        assert evento["vista"] == "enviado"

    def test_recusa_do_vista_vai_ao_dono_com_o_motivo_sem_url(self):
        w = World()
        w.imovel.vista = {"status": "falhou_permanente",
                          "detalhe": "A edição deste cadastro gera duplicidade (provável ONE8400) "
                                     "https://x.vistahost.com.br/imoveis/detalhes?key=SEGREDO"}
        r = self._concluir(w)
        texto = w.donos[-1][1]
        assert "NÃO foi enviado ao Vista" in texto and "duplicidade" in texto and "ONE8400" in texto
        assert "SEGREDO" not in texto and "vistahost" not in texto
        assert r["status"] == svc.CONCLUIDO and w.grupo == []
        assert w.repo.dados_de(r["id"], svc.CONCLUIDO)["vista"] == "falhou_permanente"

    def test_falha_temporaria_avisa_que_ainda_nao_foi(self):
        w = World()
        w.imovel.vista = {"status": "falhou_transitorio", "detalhe": "o Vista está instável (erro 502)"}
        self._concluir(w)
        assert "ainda NÃO foi enviado ao Vista" in w.donos[-1][1] and "502" in w.donos[-1][1]

    def test_sem_desfecho_do_vista_nao_inventa_linha(self):
        w = World()
        w.imovel.vista = None
        self._concluir(w)
        assert "Vista" not in w.donos[-1][1]


class TestRecuperarGrupo:
    def test_le_so_o_que_nao_e_meu_e_esta_na_janela(self):
        from tests.support.julia_videos_prontos_fakes import waha_msg

        w = World()
        agora = w.relogio.t
        w.grupo_waha = [
            waha_msg("ONE10898", enviada_em=agora - timedelta(days=8), keyid="VELHA"),
            waha_msg("Recebi o código...", enviada_em=agora - timedelta(hours=2), keyid="JULIA", from_me=True),
            waha_msg("bom dia", enviada_em=agora - timedelta(hours=1), keyid="PAPO"),
            waha_msg(PASTA_A, enviada_em=agora - timedelta(minutes=5), keyid="L1"),
            {**waha_msg("ONE10898", enviada_em=agora - timedelta(minutes=5) + timedelta(seconds=3), keyid="C1"),
             "id": {"_serialized": f"false_{GRUPO}_C1_{EDITOR}"}},
        ]
        out = run(w.service.recuperar_grupo(ORG, motivo="linha_reconectada"))
        assert out == {"status": "ok", "lidas": 5, "novas": 2, "ja_vistas": 0, "ignoradas": 3}
        assert run(w.service.recuperar_grupo(ORG, motivo="cron"))["ja_vistas"] == 2
        ev = [p for t, p in w.eventos if t == "video_pronto_grupo_recuperado"]
        assert ev[0]["motivo"] == "linha_reconectada" and ev[0]["novas"] == 2

    def test_falha_de_leitura_nao_levanta(self):
        w = World()

        async def quebra(*a):
            raise TimeoutError("waha hung")

        w.service._ler_grupo = quebra
        out = run(w.service.recuperar_grupo(ORG, motivo="manual"))
        assert out["status"] == "falhou" and out["erro"] == "TimeoutError"

    def test_sem_grupo_ativo(self):
        w = World()
        w.repo.configs[ORG]["ativo"] = False
        assert run(w.service.recuperar_grupo(ORG, motivo="manual"))["status"] == "sem_grupo"
        assert w.leituras_grupo == 0
