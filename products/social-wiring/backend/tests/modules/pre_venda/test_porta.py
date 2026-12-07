"""The door: strict 401 per route, scope/issuer 403, visibility (404), off-by-default, replay, access tier, no julia import."""
from __future__ import annotations

from noctusai_lib.testing.migrations import migration_path

import ast
import pathlib
import uuid

import pytest

from app.modules.pre_venda.router import router

from .conftest import CORRETOR_A, CORRETOR_B, COORD, DONO, GERENTE, INATIVO, ORG, OUTRA_ORG, PC, SEM_PAPEL

CID = str(uuid.uuid4())
ROTAS = [("GET", "/eu"), ("GET", "/configuracao"), ("PUT", "/configuracao"), ("GET", "/equipe"), ("PUT", f"/equipe/{PC}"), ("GET", ""),
         ("GET", f"/{CID}"), ("GET", f"/{CID}/conversa"), ("POST", f"/{CID}/comandos/aceitar")]


@pytest.mark.parametrize("metodo,caminho", ROTAS)
def test_sem_token_e_401(mundo, metodo, caminho):
    assert mundo.chamar(metodo, caminho, DONO, {}, token=None).status_code == 401


@pytest.mark.parametrize("metodo,caminho", ROTAS)
def test_token_desconhecido_e_401(mundo, metodo, caminho):
    assert mundo.chamar(metodo, caminho, DONO, {}, token="nao_existe").status_code == 401


@pytest.mark.parametrize("metodo,caminho", ROTAS)
def test_token_sem_assertion_e_401(mundo, metodo, caminho):
    assert mundo.chamar(metodo, caminho, None, {}, assertion=None).status_code == 401


@pytest.mark.parametrize("metodo,caminho", ROTAS)
def test_assertion_invalida_e_401(mundo, metodo, caminho):
    assert mundo.chamar(metodo, caminho, DONO, {}, assertion="lixo.lixo.lixo").status_code == 401


@pytest.mark.parametrize("metodo,caminho", ROTAS)
def test_escopo_e_emissor_403(mundo, metodo, caminho):
    assert mundo.chamar(metodo, caminho, DONO, {}, token="tok_sem_escopo").status_code == 403
    assert mundo.chamar(metodo, caminho, DONO, {}, token="tok_emissor").status_code == 403


def test_escopo_de_leitura_nao_escreve(mundo):
    assert mundo.chamar("PUT", "/configuracao", DONO, {}, token="tok_read").status_code == 403
    assert mundo.get("/eu", token="tok_read").status_code == 200
    assert mundo.get("/eu", token="tok_write").status_code == 403


def test_usuario_inativo_403(mundo):
    r = mundo.get("/eu", INATIVO)
    assert r.status_code == 403 and r.json()["code"] == "usuario_inativo"


def test_assertion_de_outra_org_nao_passa(mundo):
    # the token serves another org while the assertion is bound to ORG: refused with its own 403 code
    r = mundo.get("/eu", DONO, token="tok_outra_org")
    assert r.status_code == 403 and r.json()["code"] == "org_sem_processos"


def test_desligado_sem_configuracao(mundo):
    assert mundo.get("/eu").json()["data"]["ativo"] is False
    cfg = mundo.get("/configuracao").json()["data"]
    assert cfg["ativo"] is False and cfg["versao"] == 0 and cfg["roteiros"] == []
    assert mundo.get("").json()["itens"] == []


def test_comando_com_modulo_desligado_403(mundo):
    cid = mundo.caso()
    mundo.configurar(ativo=False)                       # the owner switches the module off: reads stay, commands are refused
    r = mundo.comando(cid, "registrar_contato", {"canal": "whatsapp", "resultado": "respondeu"})
    assert r.status_code == 403 and r.json()["code"] == "modulo_desligado"
    assert mundo.ler(cid)["acoes"] == []


def test_sem_configuracao_nenhum_caso_e_aberto(mundo):
    mundo.lead()
    assert mundo.intake.rodar(reconciliar=False)["orgs"] == 0
    assert mundo.get("").json()["itens"] == []


def test_corretor_nao_designado_recebe_404(mundo):
    cid = mundo.caso()
    for quem in (CORRETOR_A, CORRETOR_B):
        r = mundo.get(f"/{cid}", quem)
        assert r.status_code == 404 and r.json()["code"] == "nao_encontrado"
        assert mundo.get(f"/{cid}/conversa", quem).status_code == 404
        assert mundo.comando(cid, "aceitar", {}, quem).status_code == 404
    assert mundo.get(f"/{uuid.uuid4()}", DONO).status_code == 404
    assert mundo.get("/nao-e-uuid", DONO).status_code == 404


def test_caso_de_outra_org_e_404(mundo):
    cid = mundo.caso()
    mundo.identidade.orgs[OUTRA_ORG] = {DONO: {"papel": "dono", "nome": "Outro Dono"}}
    r = mundo.chamar("GET", f"/{cid}", DONO, token="tok_outra_org", org=OUTRA_ORG)
    assert r.status_code == 404
    assert mundo.get("", DONO, token="tok_outra_org", org=OUTRA_ORG).json()["itens"] == []


def test_visibilidade_por_papel(mundo):
    cid = mundo.caso()
    for quem in (DONO, COORD, GERENTE, PC, SEM_PAPEL):      # staff + the first-contact desk see a case that sits at the first contact
        assert mundo.get(f"/{cid}", quem).status_code == 200, quem
    mundo.ate_corretor(cid, CORRETOR_A)
    assert mundo.get(f"/{cid}", PC).status_code == 404         # it left the first contact
    assert mundo.get(f"/{cid}", CORRETOR_A).status_code == 200
    assert mundo.get(f"/{cid}", CORRETOR_B).status_code == 404
    assert mundo.get(f"/{cid}", COORD).status_code == 200


def test_comando_desconhecido_404_e_papel_403(mundo):
    cid = mundo.caso()
    assert mundo.comando(cid, "nao_existe", {}).status_code == 404
    r = mundo.comando(cid, "encaminhar", {"proximo_passo": "x"}, COORD)
    assert r.status_code == 403 and r.json()["code"] == "papel_insuficiente"


def test_replay_nao_cria_nada(mundo):
    cid = mundo.caso()
    chave = str(uuid.uuid4())
    corpo = {"canal": "whatsapp", "resultado": "sem_resposta", "expected_version": mundo.servico.carregar(ORG, cid).versao}
    r1 = mundo.chamar("POST", f"/{cid}/comandos/registrar_contato", PC, corpo, chave=chave)
    n = len(mundo.servico.carregar(ORG, cid).eventos)
    r2 = mundo.chamar("POST", f"/{cid}/comandos/registrar_contato", PC, corpo, chave=chave)
    assert r1.status_code == r2.status_code == 200 and r2.headers.get("Idempotent-Replayed") == "true"
    assert r1.json() == r2.json() and len(mundo.servico.carregar(ORG, cid).eventos) == n
    r3 = mundo.chamar("POST", f"/{cid}/comandos/registrar_contato", PC, {**corpo, "resultado": "respondeu"}, chave=chave)
    assert r3.status_code == 422 and r3.json()["code"] == "idempotency_key_reuse"


def test_sem_chave_de_idempotencia_422(mundo):
    cid = mundo.caso()
    r = mundo.chamar("POST", f"/{cid}/comandos/registrar_contato", PC, {"canal": "whatsapp", "resultado": "respondeu", "expected_version": 1}, chave=None)
    assert r.status_code == 422 and r.json()["code"] == "idempotency_key_obrigatoria"


def test_versao_desatualizada_409_e_expected_version_obrigatorio(mundo):
    cid = mundo.caso()
    r = mundo.chamar("POST", f"/{cid}/comandos/registrar_contato", PC, {"canal": "whatsapp", "resultado": "respondeu", "expected_version": 99})
    assert r.status_code == 409 and r.json()["code"] == "versao_desatualizada"
    r = mundo.chamar("POST", f"/{cid}/comandos/registrar_contato", PC, {"canal": "whatsapp", "resultado": "respondeu"})
    assert r.status_code == 422 and r.json()["code"] == "expected_version_obrigatorio"


def test_corpo_estrito_campo_desconhecido_422(mundo):
    cid = mundo.caso()
    assert mundo.comando(cid, "registrar_contato", {"canal": "whatsapp", "resultado": "respondeu", "extra": 1}, PC).status_code == 422


def test_toda_rota_declara_o_tier_service():
    """`access_tier` is a runtime no-op marker read statically: every route function of the router carries `@access_tier("service")`."""
    arvore = ast.parse((pathlib.Path(__file__).resolve().parents[3] / "app" / "modules" / "pre_venda" / "router.py").read_text())
    rotas = [f for f in ast.walk(arvore) if isinstance(f, ast.AsyncFunctionDef) and any(
        isinstance(d, ast.Call) and getattr(d.func, "attr", "") in ("get", "post", "put") for d in f.decorator_list)]
    assert len(rotas) == 9
    for f in rotas:
        tiers = [d for d in f.decorator_list if isinstance(d, ast.Call) and getattr(d.func, "id", "") == "access_tier"]
        assert tiers and tiers[0].args[0].value == "service", f.name
    assert router.routes


def test_pre_venda_nao_importa_julia():
    raiz = pathlib.Path(__file__).resolve().parents[3] / "app" / "modules" / "pre_venda"
    achados = []
    for arq in raiz.glob("*.py"):
        for no in ast.walk(ast.parse(arq.read_text())):
            if isinstance(no, ast.Import):
                nomes = [a.name for a in no.names]
            elif isinstance(no, ast.ImportFrom):
                nomes = [no.module or ""] + [a.name for a in no.names]
            else:
                continue
            achados += [f"{arq.name}:{n}" for n in nomes if "julia" in n.lower()]
    assert achados == []


def test_migracao_registra_so_as_duas_projecoes_novas():
    sql = migration_path(pathlib.Path(__file__).resolve().parents[3], "pre_venda").read_text()
    registros = [linha for linha in sql.splitlines() if "es_register_projection(" in linha and not linha.lstrip().startswith("--")]
    assert len(registros) == 2 and not any("'record_access'" in r for r in registros)
    assert all("'pre_venda_caso'" in r for r in registros)
