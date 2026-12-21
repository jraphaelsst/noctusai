"""TJSP e-SAJ in two steps: `pedido-certidao` (the request) then `obter-certidao`
(the PDF), polled by the certidões sweep.

A pedido is only a receipt: the cell must never read as `sucesso` until the
certidão itself is on file and read. Responses follow the vendor docs (read
2026-12-18); only httpx, storage and the AI/text seams are faked.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

import pytest
from noctusai_lib.integrations.storage import FakeStorageBackend

from app.modules.certidoes import registry, service
from tests.modules.test_certidoes_service import (
    _consulta_row,
    _db,
    _noop_analyze,
    _resultado,
)

AGORA = datetime(2026, 12, 21, 15, 0, tzinfo=timezone.utc)
CNPJ = "11222333000181"
PEDIDO = "tribunal/tjsp/pedido-certidao"
OBTER = "tribunal/tjsp/obter-certidao"

TEXTO_NEGATIVA = (
    "TRIBUNAL DE JUSTIÇA DO ESTADO DE SÃO PAULO\nCERTIDÃO ESTADUAL DE DISTRIBUIÇÕES CÍVEIS\n"
    "CERTIDÃO Nº: 1234567 FOLHA: 1/1\nverificou NADA CONSTAR como réu/requerido/interessado em nome de:\n"
)
TEXTO_HOMONIMOS = (
    "TRIBUNAL DE JUSTIÇA DO ESTADO DE SÃO PAULO\nCERTIDÃO ESTADUAL DE DISTRIBUIÇÕES CÍVEIS\n"
    "verificou NADA CONSTAR como réu/requerido/interessado em nome de: *** FULANO DE TAL, RG: 1, CPF: 2. "
    "CERTIFICA AINDA QUE verificou CONSTAR como réu/requerido/interessado em nome de FULANO DE TAL, "
    "NÃO QUALIFICADO(A), a distribuição abaixo relacionada, que pode referir-se a homônimo:\n"
    "Processo: 1000000-00.2020.8.26.0100\n"
)
TEXTO_POSITIVA = (
    "TRIBUNAL DE JUSTIÇA DO ESTADO DE SÃO PAULO\nCERTIDÃO ESTADUAL DE DISTRIBUIÇÕES CÍVEIS\n"
    "verificou CONSTAR como réu/requerido/interessado em nome de: FULANO DE TAL, CPF: 123.456.789-01, "
    "a(s) seguinte(s) distribuição(ões):\nProcesso: 1000000-00.2020.8.26.0100\n"
)


def _ok(item: dict) -> dict:
    return {"code": 200, "code_message": "ok", "header": {"price": "0.2", "billable": True},
            "errors": [], "data": [item]}


def _recibo(numero="12345678", data="21/12/2026") -> dict:
    return _ok({"numero_pedido": numero, "pedido_data": data, "site_receipt": "https://x/recibo.html"})


def _certidao(codigo="7654321", negativa=True) -> dict:
    return _ok({
        "certidao_codigo": codigo, "conseguiu_emitir_certidao_negativa": negativa,
        "emissao_data": "22/12/2026", "numero_pedido": "12345678",
        "site_receipt": "https://x/certidao.pdf",
    })


def _erro(code: int, msg: str) -> dict:
    return {"code": code, "code_message": msg, "errors": [msg], "header": {}, "data": []}


class _Http:
    """`httpx.AsyncClient` stand-in: one canned answer per InfoSimples endpoint."""

    def __init__(self, respostas: dict, *, corpo=b"%PDF-1.4 x", content_type="application/pdf"):
        self.respostas = respostas
        self.corpo, self.content_type = corpo, content_type
        self.chamadas: list[tuple[str, dict]] = []

    async def _api(self, url, params):
        caminho = url.removeprefix(service.INFOSIMPLES_BASE_URL + "/")
        self.chamadas.append((caminho, dict(params or {})))
        resposta = self.respostas[caminho]
        if isinstance(resposta, Exception):
            raise resposta
        resp = MagicMock(status_code=200)
        resp.json.return_value = resposta
        return resp

    async def post(self, url, **kw):
        return await self._api(url, kw.get("data"))

    async def get(self, url, **kw):
        if url.startswith(service.INFOSIMPLES_BASE_URL):
            return await self._api(url, kw.get("params"))
        resp = MagicMock(status_code=200, content=self.corpo)
        resp.headers = {"content-type": self.content_type}
        return resp

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_):
        return False


@pytest.fixture(autouse=True)
def _credenciais(credenciais):
    credenciais(lambda n: {"infosimples_token": "tok", "infosimples_email_envio": "a@b.c"}.get(n))


def _pf(**kw):
    return _consulta_row(**{"rg": "123456789", **kw})


def _pj(**kw):
    return _consulta_row(tipo_documento="cnpj", documento=CNPJ, nome="ACME LTDA", **kw)


def _linha(db, rid="r1") -> dict:
    return next(r for r in db.table("certidao_resultados").select("*").execute().data if r["id"] == rid)


def _esaj(**kw) -> dict:
    return _resultado(**{"id": "r1", "tipo": "tjsp_esaj", "nome_display": "TJSP e-SAJ", "ordem": 12,
                         "status": "na_fila", **kw})


def _com_pedido(**kw) -> dict:
    return _esaj(**{
        "pedido_numero": "12345678", "pedido_data": "2026-12-21", "pedido_tentativas": 0,
        "pedido_solicitado_em": (AGORA - timedelta(minutes=30)).isoformat(),
        "pedido_proxima_em": (AGORA - timedelta(minutes=1)).isoformat(), **kw,
    })


async def _pedir(db, http, rid="r1"):
    consulta = db.table("certidao_consultas").select("*").execute().data[0]
    await service._process_single_certidao(
        registry.config_for("tjsp_esaj"), consulta, "tok", db, rid, http, FakeStorageBackend(),
        core_db=MagicMock(),
    )


async def _buscar(db, http, texto=TEXTO_NEGATIVA, *, agora=AGORA, storage=None):
    from app.modules.certidoes import pedidos_tjsp

    async def extrair(_pdf, _nome, _org, **_kw):
        return service.ExtractedPdfText(para_ia=texto, texto_extraido=texto, paginas_texto=(texto,))

    async def sem_ia(*_a, **_k):
        return {}

    return await pedidos_tjsp.buscar_pedidos(
        db, storage or FakeStorageBackend(), agora=agora, http_client_factory=lambda: http,
        extract_text=extrair, analyze=_noop_analyze, analyze_estrutura=sem_ia, core_db=MagicMock(),
    )


class TestRegistro:
    def test_esaj_e_automatica_e_nao_mais_manual(self):
        cfg = registry.config_for("tjsp_esaj")
        assert cfg and cfg["endpoint"] == PEDIDO and cfg["ordem"] == 12
        assert registry.manual_config_for("tjsp_esaj") is None

    def test_cpf_exige_rg_e_cnpj_nao(self):
        cfg = registry.config_for("tjsp_esaj")
        base = {"org_id": "o", "nome": "FULANO"}
        falta = registry.pendencia_pre_chamada(cfg, {**base, "tipo_documento": "cpf"})
        assert falta and "RG" in falta
        assert registry.pendencia_pre_chamada(cfg, {**base, "tipo_documento": "cnpj"}) is None


class TestPedido:
    @pytest.mark.asyncio
    async def test_cpf_faz_o_pedido_e_fica_aguardando_nunca_sucesso(self):
        db, http = _db(certidao_consultas=[_pf()], certidao_resultados=[_esaj()]), _Http({PEDIDO: _recibo()})
        await _pedir(db, http)
        caminho, params = http.chamadas[0]
        assert caminho == PEDIDO and params["modelo"] == "4" and params["email_envio"] == "a@b.c"
        assert params["nome_completo"] and params["rg"] == "123456789"
        # `_pf()` also holds birth date, gender and the parents' names.
        assert set(params) == {
            "token", "cpf", "nome_completo", "rg", "modelo", "email_envio", "birthdate", "genero",
            "nome_mae", "nome_pai",
        }
        row = _linha(db)
        assert row["status"] == "na_fila" and row["resultado"] is None and row["arquivo_url"] is None
        assert (row["pedido_numero"], row["pedido_data"]) == ("12345678", "2026-12-21")
        assert "12345678" in row["erro_mensagem"] and row["pedido_proxima_em"]

    @pytest.mark.asyncio
    async def test_cnpj_manda_razao_social_sem_rg(self):
        db, http = _db(certidao_consultas=[_pj()], certidao_resultados=[_esaj()]), _Http({PEDIDO: _recibo()})
        await _pedir(db, http)
        params = http.chamadas[0][1]
        assert params["cnpj"] == CNPJ and params["razao_social"] == "ACME LTDA"
        assert set(params) == {"token", "cnpj", "razao_social", "modelo", "email_envio"}
        assert _linha(db)["status"] == "na_fila"

    @pytest.mark.asyncio
    async def test_pedido_em_aberto_nunca_e_refeito(self):
        db, http = _db(certidao_consultas=[_pf()], certidao_resultados=[_com_pedido()]), _Http({})
        await _pedir(db, http)
        assert http.chamadas == []

    @pytest.mark.asyncio
    async def test_outra_linha_do_mesmo_documento_reaproveita_o_pedido(self):
        antiga = _com_pedido(id="r0", consulta_id="consulta-000", status="erro")
        db = _db(
            certidao_consultas=[_pf(), _pf(id="consulta-000")],
            certidao_resultados=[_esaj(), antiga],
        )
        http = _Http({})
        await _pedir(db, http)
        assert http.chamadas == [] and _linha(db)["pedido_numero"] == "12345678"

    @pytest.mark.asyncio
    async def test_612_no_pedido_nao_vira_negativa(self):
        db = _db(certidao_consultas=[_pf()], certidao_resultados=[_esaj()])
        await _pedir(db, _Http({PEDIDO: _erro(612, "nada")}))
        row = _linha(db)
        assert row["status"] == "erro" and row["resultado"] is None

    @pytest.mark.asyncio
    async def test_sem_resposta_nao_repete_a_chamada_cobrada(self):
        db = _db(certidao_consultas=[_pf()], certidao_resultados=[_esaj()])
        http = _Http({PEDIDO: TimeoutError("lento")})
        await _pedir(db, http)
        row = _linha(db)
        assert len(http.chamadas) == 1 and row["status"] == "erro"
        assert "pode ter sido" in row["erro_mensagem"]

    @pytest.mark.asyncio
    @pytest.mark.parametrize("humano", [{"resultado_origem": "manual", "resultado": "negativa"},
                                        {"arquivo_url": "o/certidoes/c/x.pdf"}])
    async def test_linha_preenchida_por_humano_nao_chama_nem_sobrescreve(self, humano):
        db, http = _db(certidao_consultas=[_pf()], certidao_resultados=[_esaj(**humano)]), _Http({})
        await _pedir(db, http)
        row = _linha(db)
        assert http.chamadas == [] and {k: row[k] for k in humano} == humano
        assert row["status"] != "na_fila"  # never left spinning in the queue


class TestFila:
    @pytest.mark.asyncio
    async def test_processar_consulta_poe_na_fila_e_agenda_sem_chamar(self):
        db = _db(certidao_consultas=[_pf()], certidao_resultados=[_esaj()])
        agendados, processados = [], []

        async def process_one(*a, **k):
            processados.append(a)

        await service.processar_consulta("consulta-001", db, FakeStorageBackend(),
                                         process_one=process_one, schedule_tjsp=lambda *a: agendados.append(a))
        assert processados == [] and len(agendados) == 1

    @pytest.mark.asyncio
    async def test_falta_de_rg_aparece_na_hora_sem_esperar_a_fila(self):
        db = _db(certidao_consultas=[_consulta_row(rg=None)], certidao_resultados=[_esaj()])
        agendados = []
        await service.processar_consulta("consulta-001", db, FakeStorageBackend(),
                                         schedule_tjsp=lambda *a: agendados.append(a))
        row = _linha(db)
        assert row["status"] == "pendente" and "RG" in row["erro_mensagem"] and agendados == []

    @pytest.mark.asyncio
    async def test_slot_de_upload_antigo_nunca_vira_pedido(self):
        """A `pendente` row nobody requested (the pre-automation upload slot of
        a linked consulta) must not be billed when the consulta is retried."""
        db = _db(certidao_consultas=[_pf()], certidao_resultados=[_esaj(status="pendente")])
        agendados = []
        await service.processar_consulta("consulta-001", db, FakeStorageBackend(),
                                         schedule_tjsp=lambda *a: agendados.append(a))
        assert agendados == [] and _linha(db)["status"] == "pendente"

    def test_cooldown_e_compartilhado_com_o_tjsp_legado(self):
        recente = (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat()
        for linha in (_esaj(pedido_solicitado_em=recente), _resultado(tipo="tjsp", api_requested_at=recente)):
            db = _db(certidao_consultas=[], certidao_resultados=[linha])
            restante = service._get_tjsp_remaining_cooldown(linha["org_id"], db)
            assert 39 * 60 < restante <= 40 * 60

    def test_upload_manual_nao_conta_como_pedido_no_cooldown(self):
        recente = datetime.now(timezone.utc).isoformat()
        db = _db(certidao_consultas=[], certidao_resultados=[_esaj(api_requested_at=recente)])
        assert service._get_tjsp_remaining_cooldown(_esaj()["org_id"], db) == 0.0

    @pytest.mark.asyncio
    async def test_a_fila_ignora_quem_ja_tem_pedido(self):
        db = _db(certidao_consultas=[], certidao_resultados=[_com_pedido()])
        chamados = []
        service.schedule_tjsp_for_org(_esaj()["org_id"], db, FakeStorageBackend(),
                                      delayed=lambda *a: chamados.append(a))
        assert chamados == []

    def test_reprocessar_retoma_o_mesmo_pedido(self):
        db = _db(certidao_consultas=[_pf()], certidao_resultados=[
            _com_pedido(status="erro", pedido_tentativas=12, pedido_data=datetime.now(timezone.utc).date().isoformat()),
        ])
        service.reprocessar_resultados(db, _esaj()["org_id"], "consulta-001")
        row = _linha(db)
        assert row["status"] == "na_fila" and row["pedido_numero"] == "12345678" and row["pedido_tentativas"] == 0


class TestBusca:
    @pytest.mark.asyncio
    @pytest.mark.parametrize("consulta, texto, esperado", [
        (_pf, TEXTO_NEGATIVA, "negativa"),
        (_pf, TEXTO_HOMONIMOS, "negativa_com_homonimos"),
        (_pf, TEXTO_POSITIVA, "positiva"),
        (_pj, TEXTO_NEGATIVA, "negativa"),
        (_pj, TEXTO_POSITIVA, "positiva"),
    ], ids=["cpf-negativa", "cpf-homonimos", "cpf-positiva", "cnpj-negativa", "cnpj-positiva"])
    async def test_pdf_chega_e_e_lido_como_um_upload(self, consulta, texto, esperado):
        db = _db(certidao_consultas=[consulta()], certidao_resultados=[_com_pedido()])
        http = _Http({OBTER: _certidao(negativa=esperado == "negativa")})
        storage = FakeStorageBackend()
        assert await _buscar(db, http, texto, storage=storage) == 1
        params = http.chamadas[0][1]
        chave = "cpf" if consulta is _pf else "cnpj"
        assert set(params) == {"token", chave, "numero_pedido", "pedido_data"}
        assert (params["numero_pedido"], params["pedido_data"]) == ("12345678", "2026-12-21")
        row = _linha(db)
        assert row["status"] == "sucesso" and row["resultado"] == esperado
        assert service.is_storage_key(row["arquivo_url"]) and row["erro_mensagem"] is None
        assert row["numero"] and row["emitida_em"] == "2026-12-22"

    @pytest.mark.asyncio
    @pytest.mark.parametrize("resposta", [_erro(612, "sem dados"), _erro(620, "ainda não disponível"),
                                          _ok({"mensagem": "em processamento", "site_receipt": ""})])
    async def test_sem_pdf_continua_aguardando_com_espera_crescente(self, resposta):
        db = _db(certidao_consultas=[_pf()], certidao_resultados=[_com_pedido()])
        await _buscar(db, _Http({OBTER: resposta}))
        row = _linha(db)
        assert row["status"] == "na_fila" and row["resultado"] is None and row["pedido_tentativas"] == 1
        assert row["pedido_proxima_em"] > AGORA.isoformat()
        http = _Http({OBTER: resposta})
        assert await _buscar(db, http) == 0 and http.chamadas == []  # not due yet

    @pytest.mark.asyncio
    async def test_tentativas_esgotadas_viram_erro_visivel(self):
        db = _db(certidao_consultas=[_pf()], certidao_resultados=[_com_pedido(pedido_tentativas=11)])
        await _buscar(db, _Http({OBTER: _erro(620, "ainda não disponível")}))
        row = _linha(db)
        assert row["status"] == "erro" and "12345678" in row["erro_mensagem"]

    @pytest.mark.asyncio
    async def test_html_que_nao_e_certidao_nao_e_aceito(self):
        db = _db(certidao_consultas=[_pf()], certidao_resultados=[_com_pedido()])
        http = _Http({OBTER: _certidao()}, corpo=b"<html><body>Pedido em andamento</body></html>",
                     content_type="text/html")
        await _buscar(db, http)
        assert _linha(db)["status"] == "na_fila" and _linha(db)["arquivo_url"] is None

    @pytest.mark.asyncio
    async def test_upload_humano_durante_a_busca_vence(self):
        db = _db(certidao_consultas=[_pf()], certidao_resultados=[_com_pedido()])

        class _HumanoNoMeio(_Http):
            async def _api(self, url, params):
                db.table("certidao_resultados").update(
                    {"status": "processando", "arquivo_url": "o/certidoes/c/humano.pdf"}
                ).eq("id", "r1").execute()
                return await super()._api(url, params)

        await _buscar(db, _HumanoNoMeio({OBTER: _certidao()}))
        assert _linha(db)["arquivo_url"] == "o/certidoes/c/humano.pdf"

    @pytest.mark.asyncio
    async def test_dado_pessoal_nao_vai_para_o_log(self, caplog):
        caplog.set_level("DEBUG")
        db = _db(certidao_consultas=[_pf()], certidao_resultados=[_com_pedido()])
        await _buscar(db, _Http({OBTER: _erro(620, "x")}))
        consulta = _pf()
        assert consulta["documento"] not in caplog.text and consulta["nome"] not in caplog.text


class TestRecuperacao:
    @pytest.mark.parametrize("recuperar", ["recover_stale_processando", "recover_stuck_processando"])
    def test_pedido_interrompido_vira_erro_e_nao_volta_para_a_fila(self, recuperar):
        """The call may have reached the court: putting the row back in the
        queue would send (and pay for) a second pedido by itself."""
        db = _db(certidao_consultas=[_pf()], certidao_resultados=[
            _esaj(status="processando", api_requested_at="2026-01-01T00:00:00+00:00"),
        ])
        getattr(service, recuperar)(db)
        row = _linha(db)
        assert row["status"] == "erro" and "pode ter sido" in row["erro_mensagem"]

    def test_upload_que_falhou_na_leitura_nao_vira_pedido_no_reprocesso(self):
        db = _db(certidao_consultas=[_pf()], certidao_resultados=[
            _esaj(status="erro", arquivo_url="o/certidoes/c/x.pdf"),
        ])
        assert service.reprocessar_resultados(db, _esaj()["org_id"], "consulta-001") == []
        assert _linha(db)["status"] == "erro"

    def test_pedido_antigo_e_abandonado_e_pedido_de_novo(self):
        db = _db(certidao_consultas=[_pf()], certidao_resultados=[
            _com_pedido(status="erro", pedido_data="2020-01-01"),
        ])
        service.reprocessar_resultados(db, _esaj()["org_id"], "consulta-001")
        row = _linha(db)
        assert row["status"] == "na_fila" and row["pedido_numero"] is None

    def test_aguardar_o_pdf_nao_deixa_a_consulta_processando(self):
        db = _db(certidao_consultas=[_pf()], certidao_resultados=[_com_pedido()])
        service._atualizar_status_consulta("consulta-001", _esaj()["org_id"], db)
        assert db.table("certidao_consultas").select("*").execute().data[0]["status"] != "processando"


class TestContrato:
    """The contract reads the certidão on file, not the request for one."""

    @pytest.mark.parametrize("esaj, esperado", [
        ({"status": "na_fila", "pedido_numero": "1"}, "tjsp"),
        ({"status": "erro", "pedido_numero": "1"}, "tjsp"),
        ({"status": "sucesso", "resultado": "positiva", "arquivo_url": "k"}, "tjsp_esaj"),
    ])
    def test_tjsp_generico_segue_valendo_enquanto_o_esaj_nao_chega(self, esaj, esperado):
        from app.modules.card_hub.contrato_gerador import carregador, derivacao

        base = {"id": "x", "consulta_tipo_documento": "cpf", "consulta_nome": "F", "consulta_documento": "1"}
        certidoes = carregador._certidoes_emitidas([
            {**base, "tipo": "tjsp", "status": "sucesso", "resultado": "negativa"},
            {**base, "tipo": "tjsp_esaj", **esaj},
        ])
        idx = derivacao.indice_certidoes(certidoes, "cpf")
        assert idx["tjsp_esaj"].resultado == {"tjsp": "negativa", "tjsp_esaj": "positiva"}[esperado]
