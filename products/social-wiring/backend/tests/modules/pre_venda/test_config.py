"""Configuration (data, append-only, every key optional) and the team's roles."""
from __future__ import annotations

import uuid

from .conftest import COORD, DONO, GERENTE, LEITOR, MEMBRO, ORG


def publicar(mundo, conteudo, base=None, user=DONO, **kw):
    if base is None:
        base = (mundo.repo.ler_config(ORG) or {"versao": 0})["versao"]
    return mundo.chamar("PUT", "/configuracao", user, {"versao_base": base, "conteudo": conteudo}, **kw)


def test_configuracao_vazia_da_uma_tela_usavel(mundo):
    r = publicar(mundo, {"ativo": True})                          # {} + the switch: no reasons, no labels, no dates
    assert r.status_code == 200
    d = r.json()["data"]
    assert d["ativo"] is True and d["motivos"] == [] and d["rotulos"] == {"situacoes": {}}
    assert [s["chave"] for s in d["situacoes"]][0] == "novo" and d["criterios"]
    mundo.configurar()
    cid = mundo.caso()
    assert mundo.ler(cid)["acoes"] and mundo.ler(cid)["rotulo"] == "Novo"


def test_publicar_so_o_dono_com_versao_base(mundo):
    assert publicar(mundo, {"ativo": True}, user=COORD).status_code == 403
    assert publicar(mundo, {"ativo": True}, base=5).status_code == 409
    r = publicar(mundo, {"ativo": True})
    assert r.status_code == 200 and r.json()["data"]["versao"] == 1
    r = publicar(mundo, {"ativo": True, "motivos": [{"chave": "sem_interesse", "rotulo": "Sem interesse"}]}, base=0)
    assert r.status_code == 409 and r.json()["code"] == "versao_desatualizada" and r.json()["versao_atual"] == 1
    assert publicar(mundo, {"ativo": True, "motivos": [{"chave": "sem_interesse"}]}, base=1).json()["data"]["versao"] == 2
    assert len(mundo.repo.configs) == 2                                                          # append-only: v1 is still there


def test_conteudo_estrito(mundo):
    assert publicar(mundo, {"ativo": True, "campo_novo": 1}).status_code == 422
    assert publicar(mundo, {"motivos": [{"chave": "Chave Inválida"}]}).status_code == 422
    assert publicar(mundo, {"entrada": {"conferir_ate": "ontem"}}).status_code == 422


def test_replay_da_publicacao(mundo):
    chave = str(uuid.uuid4())
    r1 = publicar(mundo, {"ativo": True}, base=0, chave=chave)
    r2 = publicar(mundo, {"ativo": True}, base=0, chave=chave)
    assert r1.status_code == r2.status_code == 200 and r2.headers.get("Idempotent-Replayed") == "true" and len(mundo.repo.configs) == 1


def test_rotulos_da_configuracao_aparecem_na_ficha(mundo):
    mundo.configurar(rotulos={"situacoes": {"novo": "Chegou"}})
    cid = mundo.caso()
    assert mundo.ler(cid)["rotulo"] == "Chegou" and mundo.get("").json()["itens"][0]["rotulo"] == "Chegou"


def test_equipe_e_papeis(mundo):
    r = mundo.get("/equipe", COORD)
    assert r.status_code == 200 and {m["user_id"] for m in r.json()["data"]} >= {DONO, COORD, GERENTE}
    assert mundo.get("/equipe", MEMBRO).status_code == 404
    r = mundo.chamar("PUT", f"/equipe/{MEMBRO}", DONO, {"papeis": ["coordenacao", "gerencia"]})
    assert r.status_code == 200 and r.json()["data"]["papeis"] == ["coordenacao", "gerencia"]
    assert mundo.chamar("PUT", f"/equipe/{MEMBRO}", COORD, {"papeis": []}).status_code == 403
    assert mundo.chamar("PUT", f"/equipe/{MEMBRO}", DONO, {"papeis": ["dono"]}).status_code == 422
    assert mundo.chamar("PUT", f"/equipe/{MEMBRO}", DONO, {"papeis": ["primeiro_contato"]}).status_code == 422          # that role no longer exists
    assert mundo.chamar("PUT", f"/equipe/{uuid.uuid4()}", DONO, {"papeis": []}).status_code == 422
    assert mundo.get("/eu", MEMBRO).json()["data"]["papeis"] == ["coordenacao", "gerencia"]
    mundo.chamar("PUT", f"/equipe/{MEMBRO}", DONO, {"papeis": []})
    assert mundo.get("/eu", MEMBRO).json()["data"]["papeis"] == []


def test_configuracao_lida_pela_equipe_e_valida(mundo):
    assert mundo.get("/configuracao", MEMBRO).status_code == 404
    assert mundo.get("/configuracao", LEITOR).status_code == 200
    mundo.configurar()
    assert mundo.get("/configuracao", DONO).json()["data"]["validos"] is True      # a coordinator and a manager exist
    mundo.repo.papeis.clear()
    assert mundo.get("/configuracao", DONO).json()["data"]["validos"] is False


def test_motivo_chave_precisa_existir_na_configuracao(mundo):
    mundo.configurar(motivos=[{"chave": "sem_interesse", "rotulo": "Sem interesse"}])
    cid = mundo.caso()
    assert mundo.comando(cid, "encerrar", {"motivo_chave": "inventado"}, GERENTE).status_code == 422
    assert mundo.ok(cid, "encerrar", {"motivo_chave": "sem_interesse"}, GERENTE)["encerramento"]["motivo_chave"] == "sem_interesse"
