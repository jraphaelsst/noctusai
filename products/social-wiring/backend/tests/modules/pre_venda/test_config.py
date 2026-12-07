"""Configuration (data, append-only, every key optional), the team's roles, and the suggested script."""
from __future__ import annotations

import uuid

from .conftest import CORRETOR_A, COORD, DONO, ORG, PC, SEM_PAPEL


def publicar(mundo, conteudo, base=None, user=DONO, **kw):
    if base is None:
        base = (mundo.repo.ler_config(ORG) or {"versao": 0})["versao"]
    return mundo.chamar("PUT", "/configuracao", user, {"versao_base": base, "conteudo": conteudo}, **kw)


def test_configuracao_vazia_da_uma_tela_usavel(mundo):
    mundo.configurar(entrada={"ativo": False})
    cid = mundo.caso() if False else None
    r = publicar(mundo, {"ativo": True})                          # {} + the switch: no scripts, no deadlines, no reasons, no dates
    assert r.status_code == 200
    d = r.json()["data"]
    assert d["ativo"] is True and d["roteiros"] == [] and d["motivos"] == [] and d["prazos"] == {k: None for k in d["prazos"]}
    assert [e["chave"] for e in d["etapas"]][0] == "novo" and d["tipos_contato"] and d["criterios"]
    mundo.configurar()
    cid = mundo.caso()
    c = mundo.ler(cid)
    assert c["roteiro_sugerido"] is None and c["acoes"] and c["atrasado"] is False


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
    assert publicar(mundo, {"roteiros": [{"chave": "Chave Inválida"}]}).status_code == 422
    assert publicar(mundo, {"prazos": {"aceite_horas": 0}}).status_code == 422


def test_replay_da_publicacao(mundo):
    chave = str(uuid.uuid4())
    r1 = publicar(mundo, {"ativo": True}, base=0, chave=chave)
    r2 = publicar(mundo, {"ativo": True}, base=0, chave=chave)
    assert r1.status_code == r2.status_code == 200 and r2.headers.get("Idempotent-Replayed") == "true" and len(mundo.repo.configs) == 1


def test_motivo_chave_precisa_existir_na_configuracao(mundo):
    mundo.configurar(motivos=[{"chave": "sem_interesse", "rotulo": "Sem interesse"}])
    cid = mundo.caso()
    r = mundo.comando(cid, "sugerir_descarte", {"motivo_chave": "inventado"}, PC)
    assert r.status_code == 422
    assert mundo.ok(cid, "sugerir_descarte", {"motivo_chave": "sem_interesse"}, PC)["descarte_pendente"]["motivo"] == "sem_interesse"


def test_roteiro_sugerido_preenche_variaveis_e_prefere_a_fonte(mundo):
    mundo.configurar(roteiros=[
        {"chave": "primeiro_contato", "titulo": "Primeiro contato", "quando_usar": "ao receber", "mensagens": ["Oi {nome}, sobre o {imovel}!"], "proxima_acao": "ligar"},
        {"chave": "primeiro_contato.meta", "titulo": "Pela campanha", "mensagens": ["Olá {nome}, {atendente} aqui", "{desconhecida} fica"]},
        {"mensagens": []}])                                                                     # every key is optional, even the key
    cid = mundo.caso(imovel="AP009")
    r = mundo.ler(cid, PC)["roteiro_sugerido"]
    assert r["chave"] == "primeiro_contato.meta" and r["mensagens"][0].startswith("Olá Pessoa") and "Contato Teste aqui" in r["mensagens"][0]
    assert r["mensagens"][1] == "{desconhecida} fica"
    mundo.ok(cid, "registrar_contato", {"canal": "whatsapp", "resultado": "respondeu"}, PC)
    assert mundo.ler(cid)["roteiro_sugerido"] is None                                          # no script for the new situation


def test_equipe_e_papeis(mundo):
    r = mundo.get("/equipe", COORD)
    assert r.status_code == 200 and {m["user_id"] for m in r.json()["data"]} >= {DONO, COORD, PC}
    assert mundo.get("/equipe", PC).status_code == 403 and mundo.get("/equipe", CORRETOR_A).status_code == 403
    r = mundo.chamar("PUT", f"/equipe/{SEM_PAPEL}", DONO, {"papeis": ["primeiro_contato", "gerencia"]})
    assert r.status_code == 200 and r.json()["data"]["papeis"] == ["admin", "gerencia", "primeiro_contato"]
    assert mundo.chamar("PUT", f"/equipe/{SEM_PAPEL}", COORD, {"papeis": []}).status_code == 403
    assert mundo.chamar("PUT", f"/equipe/{SEM_PAPEL}", DONO, {"papeis": ["dono"]}).status_code == 422
    assert mundo.chamar("PUT", f"/equipe/{uuid.uuid4()}", DONO, {"papeis": []}).status_code == 422
    assert mundo.get("/eu", SEM_PAPEL).json()["data"]["papeis"] == ["admin", "gerencia", "primeiro_contato"]
    mundo.chamar("PUT", f"/equipe/{SEM_PAPEL}", DONO, {"papeis": []})
    assert mundo.get("/eu", SEM_PAPEL).json()["data"]["papeis"] == ["admin"]


def test_configuracao_lida_por_qualquer_membro_e_valida(mundo):
    assert mundo.get("/configuracao", CORRETOR_A).status_code == 200
    mundo.configurar()
    assert mundo.get("/configuracao", PC).json()["data"]["validos"] is True      # an owner of the first contact and a coordinator exist
    mundo.repo.papeis.clear()
    assert mundo.get("/configuracao", PC).json()["data"]["validos"] is False
