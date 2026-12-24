"""TJSP e-Proc: the system makes the pedido (`tribunal/tjsp/pedido-civel`), the
court e-mails the certidão and a person attaches it.

The cell must say so ("aguardando e-mail"), never read as `sucesso`, never ask
twice, and never invent a company's head office.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

import pytest
from noctusai_lib.integrations.cnpj_registry import (
    CnpjRegistryFields,
    CnpjRegistryUpstreamError,
    FakeCnpjRegistryLookup,
)
from noctusai_lib.integrations.storage import FakeStorageBackend

from app.modules.certidoes import registry, service
from app.modules.certidoes.pedido_estado import dia_local
from tests.modules.certidoes.test_tjsp_esaj_pedido import (
    AGORA,
    CNPJ,
    _erro,
    _Http,
    _linha,
    _ok,
    _pf,
    _pj,
)
from tests.modules.test_certidoes_service import _db, _resultado

PEDIDO = "tribunal/tjsp/pedido-civel"
SEGREDOS = {
    "infosimples_token": "tok", "infosimples_email_envio": "a@b.c",
    "infosimples_govbr_cpf": "00000000191", "infosimples_govbr_senha": "s3nha",
}
EMPRESA = "11111111-1111-1111-1111-111111111111"


@pytest.fixture(autouse=True)
def _credenciais(credenciais):
    credenciais(SEGREDOS.get)


def _eproc(**kw) -> dict:
    return _resultado(**{"id": "r1", "tipo": "tjsp_eproc", "nome_display": "TJSP e-PROC", "ordem": 13,
                         "status": "na_fila", **kw})


def _recibo() -> dict:
    return _ok({"numero_pedido": "998877", "tipo_certidao": "Cível", "email": "a@b.c",
                "site_receipt": "https://x/recibo.pdf"})


def _registro(cnpj=CNPJ, **kw) -> FakeCnpjRegistryLookup:
    fake = FakeCnpjRegistryLookup()
    fake.registrar(cnpj, CnpjRegistryFields(**{
        "cnpj": cnpj, "razao_social": "ACME LTDA", "situacao_cadastral": "ativa",
        "situacao_cadastral_bruta": "ATIVA", "data_situacao_cadastral": None, "source": "fake",
        "municipio": "CAMPINAS", "uf": "SP", "matriz": True, **kw,
    }))
    return fake


async def _pedir(db, http, *, registro=None):
    consulta = db.table("certidao_consultas").select("*").execute().data[0]
    await service._process_single_certidao(
        registry.config_for("tjsp_eproc"), consulta, "tok", db, "r1", http, FakeStorageBackend(),
        core_db=MagicMock(), agora=AGORA, cnpj_registry_lookup=registro or _registro(),
    )


class TestPedido:
    @pytest.mark.asyncio
    async def test_cpf_pede_e_fica_aguardando_o_email(self):
        db, http = _db(certidao_consultas=[_pf()], certidao_resultados=[_eproc()]), _Http({PEDIDO: _recibo()})
        registro = _registro()
        await _pedir(db, http, registro=registro)
        [(caminho, params)] = http.chamadas
        assert caminho == PEDIDO
        assert set(params) == {"token", "cpf", "nome", "email", "finalidade", "instancia", "login_cpf", "login_senha"}
        assert (params["instancia"], params["finalidade"]) == ("1", "Levantamento para venda de imóvel")
        assert registro.chamadas == []  # a person has no sede
        row = _linha(db)
        assert (row["status"], row["pedido_numero"], row["resultado"]) == ("pendente", "998877", None)
        assert row["arquivo_url"] is None  # the receipt is not the certidão
        assert row["erro_mensagem"] == (
            "Pedido feito no e-Proc nº 998877 em 21/12/2026 — o TJSP envia a certidão por e-mail; "
            "anexe o PDF aqui quando chegar"
        )
        assert registry.tipo_de_pendencia(row) == "aguardando_email_tjsp"
        assert not row.get("pedido_proxima_em")  # nothing to poll

    @pytest.mark.asyncio
    async def test_cnpj_manda_a_sede_do_cadastro_publico(self):
        db, http = _db(certidao_consultas=[_pj()], certidao_resultados=[_eproc()]), _Http({PEDIDO: _recibo()})
        await _pedir(db, http)
        params = http.chamadas[0][1]
        assert set(params) == {
            "token", "cnpj", "razao_social", "pais", "uf", "municipio", "email", "finalidade",
            "instancia", "login_cpf", "login_senha",
        }
        assert (params["pais"], params["uf"], params["municipio"]) == ("Brasil", "SP", "CAMPINAS")
        assert _linha(db)["pedido_numero"] == "998877"

    @pytest.mark.asyncio
    async def test_filial_usa_a_sede_da_matriz(self):
        filial = "11222333000262"
        db = _db(certidao_consultas=[{**_pj(), "documento": filial}], certidao_resultados=[_eproc()])
        http, registro = _Http({PEDIDO: _recibo()}), _registro()
        await _pedir(db, http, registro=registro)
        assert registro.chamadas == [CNPJ]
        assert (http.chamadas[0][1]["cnpj"], http.chamadas[0][1]["municipio"]) == (filial, "CAMPINAS")

    @pytest.mark.asyncio
    async def test_sede_digitada_na_parte_vence_o_cadastro_publico(self):
        db = _db(
            certidao_consultas=[{**_pj(), "empresa_id": EMPRESA}], certidao_resultados=[_eproc()],
            atendimento_partes=[{"id": "p", "org_id": _pj()["org_id"], "empresa_id": EMPRESA,
                                 "pj_sede_cidade": "Santos", "pj_sede_uf": "SP", "created_at": "2026-01-01"}],
        )
        http, registro = _Http({PEDIDO: _recibo()}), _registro()
        await _pedir(db, http, registro=registro)
        assert http.chamadas[0][1]["municipio"] == "Santos" and registro.chamadas == []

    @pytest.mark.asyncio
    @pytest.mark.parametrize("registro", [
        FakeCnpjRegistryLookup(erro=CnpjRegistryUpstreamError("fora do ar")),
        _registro(municipio=None), _registro(uf=None), _registro(matriz=False),
    ], ids=["fora-do-ar", "sem-municipio", "sem-uf", "nao-e-matriz"])
    async def test_sede_desconhecida_vira_pendencia_sem_chamar(self, registro):
        db, http = _db(certidao_consultas=[_pj()], certidao_resultados=[_eproc()]), _Http({})
        await _pedir(db, http, registro=registro)
        row = _linha(db)
        assert http.chamadas == [] and row["status"] == "pendente"
        assert "município/UF da sede" in row["erro_mensagem"]
        assert registry.tipo_de_pendencia(row) == "sede_empresa"

    @pytest.mark.asyncio
    @pytest.mark.parametrize("consulta", [_pf, _pj])
    @pytest.mark.parametrize("falta, pendencia", [
        ("infosimples_govbr_senha", "credencial_govbr"), ("infosimples_email_envio", "credencial_email"),
    ])
    async def test_sem_credencial_vira_pendencia_sem_chamar(self, credenciais, consulta, falta, pendencia):
        credenciais({**SEGREDOS, falta: None}.get)
        db, http, registro = (
            _db(certidao_consultas=[consulta()], certidao_resultados=[_eproc()]), _Http({}), _registro(),
        )
        await _pedir(db, http, registro=registro)
        assert http.chamadas == [] and registro.chamadas == []
        assert registry.tipo_de_pendencia(_linha(db)) == pendencia

    @pytest.mark.asyncio
    async def test_612_nao_vira_negativa(self):
        db = _db(certidao_consultas=[_pf()], certidao_resultados=[_eproc()])
        await _pedir(db, _Http({PEDIDO: _erro(612, "nada")}))
        assert _linha(db)["status"] == "erro" and _linha(db)["resultado"] is None

    @pytest.mark.asyncio
    async def test_segredos_e_dados_pessoais_nao_vao_para_o_log(self, caplog):
        caplog.set_level("DEBUG")
        db = _db(certidao_consultas=[_pj()], certidao_resultados=[_eproc()])
        await _pedir(db, _Http({PEDIDO: _erro(620, "x")}))
        for segredo in (SEGREDOS["infosimples_govbr_cpf"], SEGREDOS["infosimples_govbr_senha"], CNPJ, "ACME"):
            assert segredo not in caplog.text


class TestNuncaRepete:
    def _aguardando(self, **kw) -> dict:
        # The service counts the pedido age in the LOCAL (Brazil) day; a UTC date runs a day ahead from 21:00 to 24:00.
        hoje = dia_local(datetime.now(timezone.utc))
        return _eproc(**{
            "status": "pendente", "pedido_numero": "998877", "pedido_data": hoje.isoformat(),
            "pedido_solicitado_em": f"{hoje}T00:00:00+00:00",
            "erro_mensagem": registry.msg_aguardando_email("998877", f"{hoje:%d/%m/%Y}"), **kw,
        })

    async def _processar(self, db):
        chamados = []

        async def process_one(config, *_a, **_k):
            chamados.append(config["tipo"])

        await service.processar_consulta("consulta-001", db, FakeStorageBackend(), process_one=process_one,
                                         schedule_tjsp=lambda *a: chamados.append("fila"))
        return chamados

    @pytest.mark.asyncio
    async def test_so_o_que_foi_pedido_e_ainda_nao_saiu_e_processado(self):
        async def com(row):
            return await self._processar(_db(certidao_consultas=[_pf()], certidao_resultados=[row]))

        assert await com(_eproc()) == ["tjsp_eproc"]
        assert await com(_eproc(status="pendente", erro_mensagem=registry.MSG_FALTA_SEDE)) == ["tjsp_eproc"]
        assert await com(self._aguardando()) == []
        assert await com(_eproc(status="pendente")) == []  # the old upload slot

    @pytest.mark.asyncio
    async def test_aguardar_o_email_nao_prende_a_consulta(self):
        db = _db(certidao_consultas=[_pf()], certidao_resultados=[self._aguardando()])
        service._atualizar_status_consulta("consulta-001", _eproc()["org_id"], db)
        assert db.table("certidao_consultas").select("*").execute().data[0]["status"] != "processando"

    def test_em_aberto_por_30_dias(self):
        assert service.pedido_em_aberto(self._aguardando())
        velho = (dia_local(datetime.now(timezone.utc)) - timedelta(days=31)).isoformat()
        assert not service.pedido_em_aberto(self._aguardando(pedido_data=velho))

    def test_nao_disputa_a_fila_do_esaj(self):
        chamados = []
        db = _db(certidao_consultas=[], certidao_resultados=[_eproc()])
        service.schedule_tjsp_for_org(_eproc()["org_id"], db, FakeStorageBackend(),
                                      delayed=lambda *a: chamados.append(a))
        assert chamados == []

    @pytest.mark.asyncio
    async def test_pedido_perdido_num_reinicio_e_retomado_pela_varredura(self):
        db = _db(certidao_consultas=[_pf()], certidao_resultados=[_eproc()])
        chamados = []

        async def process_one(config, *_a, **_k):
            chamados.append(config["tipo"])

        await service.retomar_fila_janela(db, FakeStorageBackend(), agora=AGORA, process_one=process_one,
                                          token_for=lambda _o: "tok")
        assert chamados == ["tjsp_eproc"]

    def test_valor_digitado_fecha_a_celula(self):
        db = _db(certidao_consultas=[_pf()], certidao_resultados=[self._aguardando()])
        service.confirmar_resultado(db, _eproc()["org_id"], "r1", {
            "resultado": "negativa", "numero": "1", "emitida_em": "2026-12-22",
        }, None)
        row = _linha(db)
        assert (row["status"], row["erro_mensagem"]) == ("sucesso", None)

    @pytest.mark.asyncio
    async def test_upload_manual_fecha_o_pedido(self):
        db = _db(certidao_consultas=[_pf()], certidao_resultados=[self._aguardando()])
        await service.process_manual_upload(
            b"%PDF-1.4", "r1", _pf(), "tjsp_eproc", "TJSP e-PROC", _eproc()["org_id"], db, FakeStorageBackend(),
        )
        row = _linha(db)
        assert row["arquivo_url"] and row["status"] == "processando" and row["erro_mensagem"] is None
        assert not service.pedido_em_aberto(row)
        assert await self._processar(db) == []

    @pytest.mark.asyncio
    async def test_outra_celula_do_mesmo_documento_usa_o_pedido_em_aberto(self):
        aberto = self._aguardando(id="r0", consulta_id="outra")
        db = _db(certidao_consultas=[_pf(), {**_pf(), "id": "outra"}], certidao_resultados=[_eproc(), aberto])
        http = _Http({})
        await _pedir(db, http)
        assert http.chamadas == [] and _linha(db)["pedido_numero"] == "998877"
        assert _linha(db)["status"] == "pendente"

    @pytest.mark.asyncio
    async def test_pedido_ja_atendido_em_outra_linha_nao_e_reusado(self):
        """The e-mail already came and was attached to an older cell: waiting
        for it again would never end."""
        aberto = self._aguardando(id="r0", consulta_id="outra", pedido_data="2026-12-10")
        chegou = _eproc(id="r9", consulta_id="outra", status="sucesso", resultado="negativa",
                        emitida_em="2026-12-11", arquivo_url="k")
        db = _db(certidao_consultas=[_pf(), {**_pf(), "id": "outra"}],
                 certidao_resultados=[_eproc(), aberto, chegou])
        http = _Http({PEDIDO: _recibo()})
        await _pedir(db, http)
        assert len(http.chamadas) == 1
