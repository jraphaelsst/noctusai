"""The WhatsApp line watchdog (`julia_linha_vigia`): a dead WAHA line is started, then restarted -- never logged out --
and the owner is warned when it stays down or asks for a QR; the Vídeos Prontos group is read back once it is WORKING.
Seams: the seed `FakeWahaClient` (real session state machine + the real line-policy guard), fakeredis, recorded jobs /
events / notices."""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import fakeredis
import pytest
from noctusai_lib.integrations.whatsapp.fake_adapter import FakeWahaClient
from noctusai_lib.integrations.whatsapp.line_policy import LinePolicy

from app.services import julia_linha_vigia as vigia
from app.services.julia_videos_prontos_service import JOB_RECUPERAR_GRUPO

ORG = "11111111-1111-1111-1111-111111111111"
CONN = "22222222-2222-2222-2222-222222222222"


def run(coro):
    return asyncio.run(coro)


class WahaSemLogout(FakeWahaClient):
    """The seed Fake, plus a hard failure if anything tries to unpair the phone. `start_religa`: a session whose
    credentials are fine comes back on `start` alone (the seed Fake models only the restart path)."""

    start_religa = False

    async def start_session(self):
        out = await super().start_session()
        if self.start_religa and self.paired_me is not None and not self.credentials_dead:
            self.session_status = "WORKING"
            out = {"name": self.session, "status": "WORKING"}
        return out

    async def logout_session(self):  # pragma: no cover - the assertion IS that it never runs
        raise AssertionError("the watchdog must never log a line out")

    async def recover_session(self, **kw):  # pragma: no cover
        raise AssertionError("the watchdog must never run the logout ladder")


class Mundo:
    def __init__(self, *, auto_repair: bool = True, transporte: str = "waha", grupo: bool = True) -> None:
        self.waha = WahaSemLogout(line_policy=LinePolicy("enabled", True, True, auto_repair))
        self.waha.simulate_pair()
        self.redis = fakeredis.FakeRedis(decode_responses=True)
        self.jobs: list[dict] = []
        self.eventos: list[tuple[str, dict]] = []
        self.avisos: list[tuple[str, str, str]] = []
        self.dormidas: list[float] = []
        self.t = datetime(2026, 12, 15, 17, 0, tzinfo=timezone.utc)
        self.linha = SimpleNamespace(id=CONN, org_id=ORG, label="Julia ONE", transporte=transporte)
        self.grupo = grupo
        self.falhar_aviso = False
        self.v = vigia.LinhaVigia(
            carregar=lambda cid: self.linha if str(cid) == CONN else None,
            waha_de=lambda linha: self.waha, redis=self.redis, enfileirar=self._enfileirar,
            emitir=lambda org, tipo, dados: self.eventos.append((tipo, dados)), notificar=self._notificar,
            grupo_da_linha=lambda org, cid: self.grupo, agora=lambda: self.t, dormir=self._dormir,
            espera_s=10.0, intervalo_s=5.0,
        )

    async def _enfileirar(self, **kw):
        if any(j["dedupe_key"] == kw["dedupe_key"] for j in self.jobs):
            return None
        self.jobs.append(kw)
        return kw

    async def _notificar(self, org, kind, assunto, texto):
        if self.falhar_aviso:
            raise ConnectionError("resend down")
        self.avisos.append((kind, assunto, texto))

    async def _dormir(self, s):
        self.dormidas.append(s)

    def tipos(self):
        return [t for t, _ in self.eventos]

    def religar(self, gatilho="webhook:FAILED"):
        return run(self.v.religar(CONN, gatilho=gatilho))


class TestReligar:
    def test_failed_volta_com_start_e_le_o_grupo(self):
        m = Mundo()
        m.waha.session_status = "FAILED"
        m.waha.start_religa = True
        assert m.religar() == "religada"
        assert (m.waha.start_count, m.waha.restart_count) == (1, 0)
        assert m.tipos() == ["linha_religamento_tentado", "linha_religada"]
        assert m.eventos[1][1]["via"] == "start"
        rec = [j for j in m.jobs if j["type"] == JOB_RECUPERAR_GRUPO]
        assert len(rec) == 1 and rec[0]["payload"] == {"org_id": ORG, "motivo": "linha_religada"}
        assert m.avisos == []

    def test_start_nao_basta_restart_religa(self):
        m = Mundo()
        m.waha.session_status = "FAILED"
        assert m.religar() == "religada"
        assert (m.waha.start_count, m.waha.restart_count) == (1, 1)
        assert m.eventos[-1] == ("linha_religada", m.eventos[-1][1]) and m.eventos[-1][1]["via"] == "restart"

    def test_continua_fora_avisa_o_dono_uma_vez_por_queda(self):
        m = Mundo()
        m.waha.simulate_stuck_session(status="FAILED")
        assert m.religar() == "falhou"
        assert m.tipos() == ["linha_religamento_tentado", "linha_religamento_falhou"]
        assert len(m.avisos) == 1 and m.avisos[0][0] == vigia.KIND_NAO_RELIGOU
        assert "não voltou sozinha" in m.avisos[0][2] and "http" not in m.avisos[0][2]
        assert m.religar() == "falhou"  # the backstop again: tries, but the owner is not spammed
        assert len(m.avisos) == 1
        assert m.dormidas and max(m.dormidas) <= 5.0  # bounded wait

    def test_tentativas_por_queda_sao_limitadas(self):
        m = Mundo()
        m.waha.simulate_stuck_session(status="FAILED")
        for _ in range(vigia.MAX_TENTATIVAS):
            m.religar()
        antes = (m.waha.start_count, m.waha.restart_count)
        assert m.religar() == "esgotado"
        assert (m.waha.start_count, m.waha.restart_count) == antes == (vigia.MAX_TENTATIVAS, vigia.MAX_TENTATIVAS)

    def test_qr_code_nao_tenta_e_pede_qr(self):
        m = Mundo()
        m.waha.session_status = "SCAN_QR_CODE"
        assert m.religar("webhook:SCAN_QR_CODE") == "requer_qr"
        assert (m.waha.start_count, m.waha.restart_count) == (0, 0)
        assert m.tipos() == ["linha_requer_qr"]
        assert "QR code" in m.avisos[0][2]
        m.religar("cron")
        assert m.tipos() == ["linha_requer_qr"] and len(m.avisos) == 1

    def test_restart_vira_qr_pede_qr(self):
        m = Mundo()
        m.waha.session_status = "FAILED"
        m.waha.paired_me = None  # the phone removed the device: a restart only brings the QR back
        assert m.religar() == "requer_qr"
        assert m.tipos() == ["linha_religamento_tentado", "linha_requer_qr"]
        assert "QR code" in m.avisos[0][2]

    def test_auto_repair_desligado_e_recusa_registrada_nao_erro(self):
        m = Mundo(auto_repair=False)
        m.waha.simulate_stuck_session(status="FAILED")
        assert m.religar() == "recusado"
        assert m.waha.restart_count == 0 and m.waha.start_count == 1
        assert m.eventos[-1][0] == "linha_religamento_falhou" and m.eventos[-1][1]["motivo"] == "auto_repair_desligado"
        assert "NÃO ser religada automaticamente" in m.avisos[0][2]

    def test_stopped_sem_ter_funcionado_e_parada_deliberada(self):
        m = Mundo()
        m.waha.session_status = "STOPPED"
        assert m.religar("cron") == "aguardando"
        assert (m.waha.start_count, m.waha.restart_count) == (0, 0) and m.eventos == []

    def test_stopped_depois_de_funcionar_e_queda(self):
        m = Mundo()
        m.waha.session_status = "STOPPED"
        m.redis.set(vigia.MARCADOR_QUEDA_WEBHOOK.format(conn=CONN), "STOPPED")
        assert m.religar("webhook:STOPPED") == "religada"

    def test_linha_cloud_fica_de_fora(self):
        m = Mundo(transporte="cloud")
        assert m.religar() == "fora" and m.eventos == []

    def test_aviso_que_falha_vira_evento_nao_excecao(self):
        m = Mundo()
        m.waha.simulate_stuck_session(status="FAILED")
        m.falhar_aviso = True
        assert m.religar() == "falhou"
        assert m.tipos()[-1] == "acao_falhou"

    def test_viva_sem_queda_nao_faz_nada(self):
        m = Mundo()
        assert m.religar("cron") == "viva"
        assert m.eventos == [] and m.jobs == [] and m.waha.start_count == 0

    def test_backstop_le_o_grupo_se_a_ultima_leitura_e_anterior_a_queda(self):
        m = Mundo()
        m.redis.set(f"jl:ultima_queda:{CONN}", (m.t - timedelta(hours=2)).isoformat())
        m.redis.set(f"jl:ultima_recuperacao:{CONN}", (m.t - timedelta(hours=5)).isoformat())
        assert m.religar("cron") == "viva"
        assert [j["type"] for j in m.jobs] == [JOB_RECUPERAR_GRUPO]
        assert m.religar("cron") == "viva" and len(m.jobs) == 1  # caught up: not again

    def test_linha_sem_o_grupo_nao_le(self):
        m = Mundo(grupo=False)
        m.redis.set(f"jl:ultima_queda:{CONN}", m.t.isoformat())
        m.religar("cron")
        assert m.jobs == []

    def test_sem_redis_ainda_checa_e_religa(self):
        m = Mundo()
        m.v._redis = None
        m.waha.session_status = "FAILED"
        assert m.religar() == "religada"


class TestGatilhos:
    def test_webhook_enfileira_por_queda_nunca_inline(self):
        jobs: list[dict] = []
        redis = fakeredis.FakeRedis(decode_responses=True)

        async def enfileirar(**kw):
            jobs.append(kw)

        conn = SimpleNamespace(id=CONN, org_id=ORG)
        agora = datetime(2026, 12, 15, 17, 0, tzinfo=timezone.utc)
        assert run(vigia.agendar_do_webhook(conn, "WORKING", "FAILED", redis=redis, enfileirar=enfileirar, agora=agora))
        assert run(vigia.agendar_do_webhook(conn, "FAILED", "FAILED", redis=redis, enfileirar=enfileirar,
                                            agora=agora + timedelta(minutes=5)))
        assert jobs[0]["type"] == vigia.JOB_RELIGAR and jobs[0]["dedupe_key"] == jobs[1]["dedupe_key"]  # same outage
        assert redis.get(f"jl:ultima_queda:{CONN}") == agora.isoformat()
        assert run(vigia.agendar_do_webhook(conn, "FAILED", "WORKING", redis=redis, enfileirar=enfileirar, agora=agora))
        assert jobs[-1]["dedupe_key"].startswith("jl:volta:")
        assert not run(vigia.agendar_do_webhook(conn, "WORKING", "WORKING", redis=redis, enfileirar=enfileirar,
                                                agora=agora))
        assert not run(vigia.agendar_do_webhook(conn, None, "STOPPED", redis=redis, enfileirar=enfileirar, agora=agora))

    def test_webhook_nunca_levanta(self):
        async def enfileirar(**kw):
            raise ConnectionError("db down")

        conn = SimpleNamespace(id=CONN, org_id=ORG)
        assert run(vigia.agendar_do_webhook(conn, "WORKING", "FAILED", redis=None, enfileirar=enfileirar)) is False

    def test_backstop_um_job_por_linha_por_meia_hora(self):
        jobs: list[dict] = []

        async def enfileirar(**kw):
            jobs.append(kw)

        linhas = lambda: [{"id": CONN}, {"id": "33333333-3333-3333-3333-333333333333"}]  # noqa: E731
        t = datetime(2026, 12, 15, 17, 30, tzinfo=timezone.utc)
        assert run(vigia.vigiar(linhas=linhas, enfileirar=enfileirar, agora=t)) == 2
        assert {j["dedupe_key"] for j in jobs} == {f"jl:vigia:{CONN}:2026121517" + "30",
                                                   "jl:vigia:33333333-3333-3333-3333-333333333333:202612151730"}
        assert all(j["payload"]["gatilho"] == "cron" for j in jobs)

    def test_cron_registrado_no_horario_de_sao_paulo(self):
        assert vigia.CRON_VIGIA == "0,30 * * * *"

    def test_handler_no_worker(self):
        from app.services import julia_videos_prontos_worker as worker

        class Repo:
            pass

        w = worker.build_worker(Repo())
        assert vigia.JOB_RELIGAR in w._handlers


@pytest.mark.parametrize("status,previous,agenda", [("FAILED", "WORKING", True), ("SCAN_QR_CODE", None, True),
                                                    ("STARTING", "STOPPED", False)])
def test_quais_status_agendam(status, previous, agenda):
    jobs: list[dict] = []

    async def enfileirar(**kw):
        jobs.append(kw)

    conn = SimpleNamespace(id=CONN, org_id=ORG)
    run(vigia.agendar_do_webhook(conn, previous, status, redis=fakeredis.FakeRedis(decode_responses=True),
                                 enfileirar=enfileirar))
    assert bool(jobs) is agenda
