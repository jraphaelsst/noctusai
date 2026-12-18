"""CENPROT emitted through InfoSimples `ieptb/protestos` (IEPTB / CENPROT nacional).

InfoSimples retired the SP-only `cenprot-sp/protestos` ("não está mais
disponível desde que o site oficial foi reformulado"): prod answered 379/379
calls with 615 "API pausada" / 603. The live endpoint needs the org's GOV.BR
login (`login_cpf` + `login_senha`, a CPF with an account at
pesquisaprotesto.com.br) — the same credential the Certidão Única already uses.

Fixtures are built from the vendor's documented 200 example (docs read
2026-12-18); only httpx is faked, the registry/builders/parser are real.
"""
from __future__ import annotations

from unittest.mock import MagicMock

import pytest
from noctusai_lib.integrations.storage import FakeStorageBackend
from noctusai_lib.testing import MockSupabaseClient

from app.modules.certidoes import service
from app.modules.certidoes.registry import (
    MSG_REQUER_GOVBR,
    PARAM_BUILDERS,
    PENDENCIA_CREDENCIAL_GOVBR,
    config_for,
    parse_resultado,
    pendencia_pre_chamada,
    resumo_cenprot,
    tipo_de_pendencia,
)
from tests.modules.test_certidoes_service import (
    _consulta_row,
    _db,
    _noop_analyze,
    _noop_extract_text,
    _resultado,
)

CFG = config_for("cenprot")
CPF, SENHA = "98765432100", "s3nh4-super-secreta"


def _com_login(name, org_id=None):
    return {"infosimples_govbr_cpf": CPF, "infosimples_govbr_senha": SENHA}.get(name)


def _sem_login(name, org_id=None):
    return None


def _protesto(valor: str, valor_string: str) -> dict:
    # Fields the docs list; several come back empty/fixed on this endpoint.
    return {
        "cpf_cnpj": "123.456.789-01", "data": "", "data_protesto": "2026-03-10",
        "data_protesto_string": "10/03/2026", "data_vencimento": "2026-02-01",
        "data_vencimento_string": "01/02/2026", "valor": valor, "valor_string": valor_string,
        "chave": "", "nome_apresentante": "", "nome_cedente": "", "tem_anuencia": False,
    }


def _cartorio(protestos: list[dict]) -> dict:
    return {
        "codigo": None, "obter_detalhes": "abc", "nome": "1º Tabelião de Protesto",
        "telefone": "", "endereco": "", "cidade_codigo": "", "cidade_codigo_ibge": "3550308",
        "municipio": "São Paulo", "cidade": "São Paulo", "bairro": "", "atualizacao_data": "",
        "quantidade": len(protestos), "periodo_pesquisa": "", "protestos": protestos,
    }


#: The documented 200 shape — protests found in two cartórios of two UFs.
R_200_POSITIVA = {
    "code": 200,
    "code_message": "A requisição foi processada com sucesso.",
    "header": {"api_version": "v2", "service": "ieptb/protestos", "price": "0.24",
               "requested_at": "2026-12-18T10:00:00.000-03:00"},
    "data_count": 1,
    "data": [{
        "cartorios": {
            "SP": [_cartorio([_protesto("1500.5", "R$ 1.500,50"), _protesto("100", "R$ 100,00")])],
            "RJ": [_cartorio([_protesto("49.5", "R$ 49,50")])],
        },
        "consulta_data": "17/12/2026",
        "consulta_datahora": "17/12/2026 14:32",
        "documento_pesquisado": "123.456.789-01",
        "quantidade_titulos": 3,
        "site_receipt": "https://storage.infosimples.com/ieptb-recibo.html",
    }],
    "site_receipts": ["https://storage.infosimples.com/ieptb-recibo.html"],
}

#: Nothing protested: the same 200 shape, no cartório, zero titles.
R_200_NEGATIVA = {
    "code": 200,
    "header": {"service": "ieptb/protestos", "price": "0.24"},
    "data": [{
        "cartorios": {},
        "consulta_data": "17/12/2026",
        "consulta_datahora": "17/12/2026 14:32",
        "documento_pesquisado": "123.456.789-01",
        "quantidade_titulos": 0,
        "site_receipt": "https://storage.infosimples.com/ieptb-negativa.html",
    }],
    "site_receipts": ["https://storage.infosimples.com/ieptb-negativa.html"],
}


class TestDeclaracao:
    def test_endpoint_vivo_com_login_govbr(self):
        assert CFG["endpoint"] == "ieptb/protestos"
        assert CFG["params_fn"] == "govbr"
        assert CFG["requer_credencial"] == "govbr"
        assert CFG["parse_fn"] == "cenprot"
        assert "pesquisaprotesto" in CFG["requisitos_evidencia"]

    def test_timeout_cobre_o_da_fonte(self):
        """The docs' example asks the vendor to wait up to 600 s for the
        source; our HTTP wait must outlast it, or we hang up on a billed answer."""
        assert CFG["timeout_fonte"] == 600
        assert CFG["timeout"] > CFG["timeout_fonte"]

    def test_tst_continua_simples(self):
        assert config_for("cnd_trabalhista_tst")["params_fn"] == "simples"


class TestSemLoginGovbr:
    def test_pendencia_pre_chamada(self, credenciais):
        credenciais(_sem_login)
        assert pendencia_pre_chamada(CFG, _consulta_row()) == MSG_REQUER_GOVBR

    @pytest.mark.asyncio
    async def test_nao_chama_e_fica_pendente_credencial_govbr(self, credenciais):
        credenciais(_sem_login)
        http = MagicMock()
        db = _db(certidao_consultas=[_consulta_row()],
                 certidao_resultados=[_resultado(tipo="cenprot", id="r-c", status="na_fila")])
        await service._process_single_certidao(
            CFG, _consulta_row(), "tok", db, "r-c", http, FakeStorageBackend(),
            analyze=_noop_analyze, extract_text=_noop_extract_text,
            core_db=MockSupabaseClient(schema="public"),
        )
        assert not http.get.called and not http.post.called
        row = db.table("certidao_resultados").select("*").eq("id", "r-c").execute().data[0]
        assert row["status"] == "pendente"
        assert tipo_de_pendencia(row) == PENDENCIA_CREDENCIAL_GOVBR


class _Http:
    def __init__(self, resposta: dict):
        self.resposta = resposta
        self.gets: list[dict] = []
        self.posts: list[dict] = []

    async def post(self, url, **kw):
        self.posts.append({"url": url, **kw})
        r = MagicMock()
        r.json.return_value = self.resposta
        return r

    async def get(self, url, **kw):
        self.gets.append({"url": url, **kw})
        r = MagicMock()
        r.json.return_value = self.resposta
        return r


class TestComLoginGovbr:
    def test_params(self, credenciais):
        credenciais(_com_login)
        c = _consulta_row()
        assert pendencia_pre_chamada(CFG, c) is None
        assert set(PARAM_BUILDERS[CFG["params_fn"]](c, "tok")) == {"token", "cpf", "login_cpf", "login_senha"}

    @pytest.mark.asyncio
    async def test_post_no_endpoint_novo_com_timeout_da_fonte(self, credenciais):
        credenciais(_com_login)
        http = _Http(R_200_NEGATIVA)
        r = await service._fetch_certidao(CFG, _consulta_row(), "tok", http)
        assert r["success"] and http.gets == []
        sent = http.posts[0]
        assert sent["url"].endswith("/ieptb/protestos")
        assert sent["data"]["login_cpf"] == CPF and sent["data"]["login_senha"] == SENHA
        assert sent["data"]["timeout"] == 600
        assert sent["timeout"] == CFG["timeout"]
        assert r["file_url"] == "https://storage.infosimples.com/ieptb-negativa.html"


class TestParser:
    def test_negativa_sem_titulos(self):
        out = parse_resultado(CFG, {"raw_response": R_200_NEGATIVA})
        assert out == {"resultado": "negativa", "emitida_em": "2026-12-17"}

    def test_positiva_com_titulos(self):
        out = parse_resultado(CFG, {"raw_response": R_200_POSITIVA})
        assert out["resultado"] == "positiva"
        assert out["emitida_em"] == "2026-12-17"
        # No protocol number exists in this response — never invented.
        assert "numero" not in out

    def test_quantidade_ausente_conta_os_protestos(self):
        raw = {"code": 200, "data": [{**R_200_POSITIVA["data"][0]}]}
        del raw["data"][0]["quantidade_titulos"]
        assert parse_resultado(CFG, {"raw_response": raw})["resultado"] == "positiva"

    def test_forma_inesperada_fica_indeterminada(self):
        raw = {"code": 200, "data": [{"consulta_data": "17/12/2026"}]}
        out = parse_resultado(CFG, {"raw_response": raw})
        assert "resultado" not in out and out["emitida_em"] == "2026-12-17"

    def test_quantidade_contradiz_os_cartorios_fica_indeterminada(self):
        raw = {"code": 200, "data": [{**R_200_POSITIVA["data"][0], "quantidade_titulos": 0}]}
        assert "resultado" not in parse_resultado(CFG, {"raw_response": raw})

    def test_resposta_antiga_continua_legivel(self):
        """A stored `cenprot-sp/protestos` answer keeps its protocol-date read."""
        raw = {"data": [{"protocolo_consulta": "26091412345678"}]}
        assert parse_resultado(CFG, {"raw_response": raw})["emitida_em"] == "2026-09-14"

    def test_612_continua_negativa(self):
        assert parse_resultado(CFG, {"nada_consta": "Nada consta"}) == {"resultado": "negativa"}


class TestResumo:
    def test_resumo_positiva(self):
        assert resumo_cenprot(R_200_POSITIVA) == (
            "CENPROT (IEPTB): 3 título(s) protestado(s) em 2 cartório(s) — RJ, SP — "
            "total R$ 1.650,00. Consulta de 17/12/2026 14:32."
        )

    def test_resumo_negativa(self):
        assert resumo_cenprot(R_200_NEGATIVA) == (
            "CENPROT (IEPTB): nenhum título protestado. Consulta de 17/12/2026 14:32."
        )

    def test_valor_ilegivel_nao_soma(self):
        raw = {"data": [{**R_200_POSITIVA["data"][0], "cartorios": {"SP": [_cartorio([_protesto("", "")])]},
                         "quantidade_titulos": 1}]}
        assert resumo_cenprot(raw) == (
            "CENPROT (IEPTB): 1 título(s) protestado(s) em 1 cartório(s) — SP — "
            "valor total não informado pela fonte. Consulta de 17/12/2026 14:32."
        )

    def test_forma_inesperada_sem_resumo(self):
        assert resumo_cenprot({"data": [{}]}) is None
        assert resumo_cenprot(None) is None


class TestEmissaoPonta:
    @pytest.mark.asyncio
    async def test_positiva_grava_veredito_da_fonte_e_resumo_sem_ia(self, credenciais):
        credenciais(_com_login)

        async def _ia_proibida(*a, **k):  # pragma: no cover - must not run
            raise AssertionError("the source's own count decides; no AI call")

        class _HttpComArquivo(_Http):
            async def get(self, url, **kw):
                self.gets.append({"url": url, **kw})
                r = MagicMock()
                r.status_code = 200
                r.headers = {"content-type": "text/html"}
                r.content = b"<html><body><h1>Recibo IEPTB</h1></body></html>"
                return r

        http = _HttpComArquivo(R_200_POSITIVA)
        db = _db(certidao_consultas=[_consulta_row()],
                 certidao_resultados=[_resultado(tipo="cenprot", id="r-p", status="na_fila")])
        await service._process_single_certidao(
            CFG, _consulta_row(), "tok", db, "r-p", http, FakeStorageBackend(),
            analyze=_ia_proibida, extract_text=_noop_extract_text,
            analyze_estrutura=_ia_proibida,
            core_db=MockSupabaseClient(schema="public"),
        )
        row = db.table("certidao_resultados").select("*").eq("id", "r-p").execute().data[0]
        assert row["status"] == "sucesso"
        assert row["resultado"] == "positiva" and row["resultado_origem"] == "api"
        assert row["emitida_em"] == "2026-12-17"
        assert row["analise_ia"].startswith("CENPROT (IEPTB): 3 título(s)")
