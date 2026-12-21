"""Partner agencies (migration "imobiliaria_parceira") and the internal "Em negociação" flag of a property.

Partner list: create / dedupe (case, accents, `&`) / list / the manual property that names its partner / the split of the metrics.
Flag: ON while a property has an OPEN proposal; OFF once it is accepted, refused, withdrawn or cancelled; derived from the case index, never kept.
Public surfaces: nothing a public/vitrine/Vista-bound reader sees can carry the flag (pinned below).
"""
from __future__ import annotations

from pathlib import Path

import pytest

from app.modules.imovel_hub import parceiras_service
from app.modules.processos import negociacao_imovel
from noctusai_lib.testing.migrations import migration_path

from app.services import vitrine_exclusivos_service

from .conftest import CORRETOR_A, CORRETOR_B, GILSON, ORG, Mundo

CADASTRO = {"titulo": "Casa da parceria", "valor_venda": 750000,
            "endereco": {"logradouro": "Rua A", "numero": "10", "bairro": "Centro", "cidade": "Santos", "uf": "SP"}}
MIGRACAO = migration_path(Path(__file__).resolve().parents[3], "imobiliaria_parceira")


def _lista(mundo: Mundo) -> list[dict]:
    r = mundo.get("/parceiras", CORRETOR_A)
    assert r.status_code == 200, r.text
    return r.json()["data"]


# ---------------------------------------------------------------- partner list: create, dedupe, list


def test_cadastrar_parceira_cria_e_lista_em_ordem_de_nome(mundo):
    r = mundo.post("/parceiras", {"nome": "  Zeta   Imóveis "}, CORRETOR_A)
    assert r.status_code == 201, r.text
    assert r.json()["data"] == {"id": r.json()["data"]["id"], "nome": "Zeta Imóveis", "criada": True}
    mundo.post("/parceiras", {"nome": "Alfa Imóveis"}, CORRETOR_B)
    assert [p["nome"] for p in _lista(mundo)] == ["Alfa Imóveis", "Zeta Imóveis"]
    assert mundo.parceiras.eventos[0]["evento"] == "parceira_cadastrada" and mundo.parceiras.eventos[0]["por"] == CORRETOR_A      # who + what, with the row


@pytest.mark.parametrize("repetido", ["casa azul", "CASA AZUL", "Cása  Azul ", "casa-azul"])
def test_mesmo_nome_ignorando_caixa_e_acento_devolve_a_existente(mundo, repetido):
    primeira = mundo.post("/parceiras", {"nome": "Casa Azul"}, CORRETOR_A).json()["data"]
    r = mundo.post("/parceiras", {"nome": repetido}, CORRETOR_B)
    assert r.status_code == 200, r.text                                   # found, not created
    assert r.json()["data"] == {"id": primeira["id"], "nome": "Casa Azul", "criada": False}
    assert len(_lista(mundo)) == 1 and len(mundo.parceiras.eventos) == 1  # no second row, no second event


def test_e_comercial_e_a_letra_e_sao_o_mesmo_nome():
    assert parceiras_service.normalizar("Casa & Cia") == parceiras_service.normalizar("CASA E CIA") == "casa e cia"
    assert parceiras_service.normalizar("Imobiliária São João") == "imobiliaria sao joao"


@pytest.mark.parametrize("nome", ["", "   ", "---", "x" * 121])
def test_nome_vazio_ou_longo_demais_e_422_com_o_campo(mundo, nome):
    r = mundo.post("/parceiras", {"nome": nome}, CORRETOR_A)
    assert r.status_code == 422, r.text
    assert r.json()["code"] == "campo_invalido" and r.json()["campos"][0]["chave"] in ("nome",)
    assert _lista(mundo) == []


def test_parceiras_sao_por_organizacao(mundo):
    mundo.post("/parceiras", {"nome": "Casa Azul"}, CORRETOR_A)
    assert mundo.parceiras.listar("outra-org") == []
    assert mundo.parceiras.cadastrar("outra-org", "Casa Azul", usuario_id="u")["criada"] is True       # the same name in another org is another partner


# ---------------------------------------------------------------- the manual property names its partner


def test_imovel_manual_de_parceiro_guarda_a_parceira_e_a_devolve(mundo):
    par = mundo.post("/parceiras", {"nome": "Casa Azul"}, CORRETOR_A).json()["data"]
    r = mundo.post("/imoveis/manuais", {**CADASTRO, "parceira_id": par["id"]}, CORRETOR_A)
    assert r.status_code == 201, r.text
    assert mundo.cadastro.chamadas[0]["parceira_id"] == par["id"]
    assert r.json()["data"]["parceira"] == {"id": par["id"], "nome": "Casa Azul"}


def test_imovel_manual_proprio_nao_tem_parceira(mundo):
    r = mundo.post("/imoveis/manuais", CADASTRO, CORRETOR_A)
    assert r.status_code == 201 and r.json()["data"]["parceira"] is None


def test_parceira_desconhecida_no_cadastro_do_imovel_e_422_e_nada_e_gravado(mundo):
    r = mundo.post("/imoveis/manuais", {**CADASTRO, "parceira_id": "11111111-1111-4111-8111-111111111111"}, CORRETOR_A)
    assert r.status_code == 422 and r.json()["campos"][0]["chave"] == "parceira_id"
    assert not any(i["codigo"].startswith("SW-") for i in mundo.imoveis)
    assert mundo.post("/imoveis/manuais", {**CADASTRO, "parceira_id": "nao-e-uuid"}, CORRETOR_A).status_code == 422


# ---------------------------------------------------------------- metrics: own vs partner vs no property


def test_metricas_separam_proprio_parceiro_e_sem_imovel(mundo):
    par = mundo.post("/parceiras", {"nome": "Casa Azul"}, CORRETOR_A).json()["data"]
    outra = mundo.post("/parceiras", {"nome": "Beta Imóveis"}, CORRETOR_A).json()["data"]
    codigo = lambda parceira: mundo.post("/imoveis/manuais", {**CADASTRO, **({"parceira_id": parceira["id"]} if parceira else {})}, CORRETOR_A).json()["data"]["codigo"]
    mundo.registrar(imovel_codigo="AP001")                                      # ours
    mundo.registrar(CORRETOR_B, imovel_codigo=codigo(par))                      # partner 1
    mundo.registrar(imovel_codigo=codigo(par))                                  # partner 1 again
    mundo.registrar(CORRETOR_B, imovel_codigo=codigo(outra))                    # partner 2
    mundo.registrar(imovel_codigo=None)                                         # registered before the property exists
    r = mundo.get("/metricas?periodo=tudo", GILSON)
    assert r.status_code == 200, r.text
    origem = r.json()["data"]["por_origem"]
    assert (origem["proprio"]["propostas"], origem["parceiro"]["propostas"], origem["sem_imovel"]["propostas"]) == (1, 3, 1)
    assert [(p["nome"], p["propostas"]) for p in origem["parceiros"]] == [("Casa Azul", 2), ("Beta Imóveis", 1)]


# ---------------------------------------------------------------- the red flag, derived from the open proposals


def _flag(mundo: Mundo, codigo: str) -> bool:
    linhas = mundo.get(f"/imoveis?q={codigo}", CORRETOR_B).json()["data"]
    return next(i for i in linhas if i["codigo"] == codigo)["em_negociacao"]


def test_proposta_aberta_liga_o_aviso_e_aceitar_desliga(mundo):
    assert _flag(mundo, "AP001") is False
    pid = mundo.registrar(imovel_codigo="AP001")
    assert _flag(mundo, "AP001") is True                                        # registered, not yet accepted
    assert _flag(mundo, "AP002") is False                                       # another property is untouched
    mundo.aceitar(pid)
    assert _flag(mundo, "AP001") is False                                       # accepted: the property is held by that sale, no longer "negotiating"


@pytest.mark.parametrize("evento,corpo", [("proposta_recusada", {"motivo": "Valor abaixo do pedido"}), ("proposta_desistida", {"motivo": "Comprador desistiu"}),
                                          ("processo_cancelado", {"motivo": "Comprador sem credito"})])
def test_proposta_que_cai_desliga_o_aviso(mundo, evento, corpo):
    pid = mundo.registrar(imovel_codigo="AP001")
    assert _flag(mundo, "AP001") is True
    mundo.ok(pid, evento, corpo)
    assert _flag(mundo, "AP001") is False


def test_duas_propostas_abertas_o_aviso_fica_ate_a_ultima_cair_ou_ser_aceita(mundo):
    a = mundo.registrar(imovel_codigo="AP001")
    b = mundo.registrar(CORRETOR_B, imovel_codigo="AP001")
    mundo.ok(a, "proposta_recusada", {"motivo": "Valor abaixo do pedido"})
    assert _flag(mundo, "AP001") is True                                        # b is still open
    mundo.aceitar(b)
    assert _flag(mundo, "AP001") is False


def test_venda_sem_imovel_nao_marca_nenhum_imovel(mundo):
    mundo.registrar(imovel_codigo=None)
    assert _flag(mundo, "AP001") is False and _flag(mundo, "AP002") is False


def test_a_regra_olha_a_linha_do_indice_e_nao_guarda_nada():
    aberta = {"imovel_codigo": "X", "arquivado": False, "terminal": False, "ocupa_imovel": False}
    assert negociacao_imovel.aberta(aberta)
    assert not negociacao_imovel.aberta({**aberta, "arquivado": True})          # archived: out of every enumeration
    assert not negociacao_imovel.aberta({**aberta, "terminal": True})
    assert not negociacao_imovel.aberta({**aberta, "ocupa_imovel": True})
    assert not negociacao_imovel.aberta({**aberta, "imovel_codigo": None})


def test_o_aviso_exige_as_mesmas_credenciais_do_seletor(mundo):
    assert mundo.get("/imoveis?q=AP", CORRETOR_A, token=None).status_code == 401


# ---------------------------------------------------------------- 🔴 nothing public carries the flag or the partner


def test_a_saida_publica_da_vitrine_nao_tem_aviso_nem_parceira():
    proibidas = {c for c in vitrine_exclusivos_service.CAMPOS_SAIDA if "negocia" in c or "parceir" in c}
    assert proibidas == set()


def test_o_aviso_nao_e_coluna_de_nenhuma_view_ou_tabela_lida_por_fora():
    """The flag is added by the staff routers at read time. If it ever became a column of `imoveis_catalogo` (read by the list, Julia, any
    export) it would travel to places that must not have it."""
    sql = MIGRACAO.read_text()
    assert "em_negociacao" not in sql.split("CREATE OR REPLACE VIEW", 1)[1].split("COMMENT ON VIEW", 1)[0]
    for migracao in sorted(MIGRACAO.parent.glob("*.sql")):
        texto = migracao.read_text()
        if "imoveis_catalogo" in texto and "CREATE OR REPLACE VIEW social_wiring.imoveis_catalogo" in texto:
            corpo = texto.split("CREATE OR REPLACE VIEW social_wiring.imoveis_catalogo", 1)[1].split("COMMENT ON VIEW", 1)[0]
            assert "em_negociacao" not in corpo, migracao.name


def test_so_o_roteador_interno_de_imoveis_usa_a_regra_do_aviso():
    """Who may import the rule: the staff imóveis router and the processos module itself. A public router importing it would be the start of a leak."""
    app = Path(__file__).resolve().parents[3] / "app"
    usuarios = {str(p.relative_to(app)) for p in app.rglob("*.py") if "negociacao_imovel" in p.read_text() and p.name != "negociacao_imovel.py"}
    assert usuarios == {"routers/imoveis_router.py", "modules/processos/repo.py"}
    publicas = [p for p in (app / "routers").glob("*.py") if "access_tier('public'" in p.read_text() or 'access_tier("public"' in p.read_text()]
    assert all("negociacao_imovel" not in p.read_text() for p in publicas)


# ---------------------------------------------------------------- every kind of property: Vista, ours (manual) and a partner's


def test_o_aviso_vale_para_imovel_vista_proprio_manual_e_de_parceiro(mundo):
    par = mundo.post("/parceiras", {"nome": "Casa Azul"}, CORRETOR_A).json()["data"]
    propria = mundo.post("/imoveis/manuais", CADASTRO, CORRETOR_A).json()["data"]["codigo"]
    de_parceiro = mundo.post("/imoveis/manuais", {**CADASTRO, "parceira_id": par["id"]}, CORRETOR_A).json()["data"]["codigo"]
    codigos = ["AP001", propria, de_parceiro]                                     # Vista mirror row, our own manual one, a partner's
    assert [_flag(mundo, c) for c in codigos] == [False, False, False]
    pids = [mundo.registrar(imovel_codigo=c) for c in codigos]
    assert [_flag(mundo, c) for c in codigos] == [True, True, True]
    mundo.aceitar(pids[1])
    mundo.ok(pids[2], "proposta_recusada", {"motivo": "Valor abaixo do pedido"})
    assert [_flag(mundo, c) for c in codigos] == [True, False, False]


class _Cadeia:
    """The few calls `codigos_em_negociacao` makes, over index rows: `.table().select().eq()....in_().execute()`."""

    def __init__(self, linhas):
        self.linhas, self.filtros = linhas, {}

    def table(self, _):
        return self

    def select(self, _):
        return self

    def eq(self, col, val):
        self.filtros[col] = val
        return self

    def in_(self, col, vals):
        self.filtros[col] = list(vals)
        return self

    def execute(self):
        f = self.filtros
        dados = [{"imovel_codigo": r["imovel_codigo"]} for r in self.linhas
                 if r["org_id"] == f["org_id"] and r["arquivado"] == f["arquivado"] and r["terminal"] == f["terminal"]
                 and r["ocupa_imovel"] == f["ocupa_imovel"] and r["imovel_codigo"] in f["imovel_codigo"]]
        return type("R", (), {"data": dados})()


def test_a_leitura_do_hub_nao_distingue_a_origem_do_imovel():
    """The staff imóveis router asks by code only: a Vista code, one of ours and a partner's are all marked the same way."""
    base = {"org_id": "o", "arquivado": False, "terminal": False, "ocupa_imovel": False}
    linhas = [{**base, "imovel_codigo": "ONE10640"}, {**base, "imovel_codigo": "SW-0001"}, {**base, "imovel_codigo": "SW-0002", "terminal": True}]
    assert negociacao_imovel.codigos_em_negociacao(_Cadeia(linhas), "o", ["ONE10640", "SW-0001", "SW-0002", "SW-0003", None]) == {"ONE10640", "SW-0001"}


# ----------------------------------------------------------------------------- the partner broker of the proposal (Marina 2026-12-21)


def test_o_corretor_parceiro_fica_na_proposta_e_aparece_na_ficha(mundo):
    pid = mundo.registrar(corretor_parceiro_nome="  Parceiro de Teste ")
    assert mundo.get(f"/{pid}", GILSON).json()["data"]["corretor_parceiro"] == "Parceiro de Teste"
    evento = mundo.servico.carregar(ORG, pid).eventos[0]
    assert "Parceiro" not in str(evento.data)                      # the name lives in the text table; the event holds its id


def test_sem_corretor_parceiro_a_ficha_diz_que_nao_ha(mundo):
    assert mundo.get(f"/{mundo.registrar()}", GILSON).json()["data"]["corretor_parceiro"] is None
