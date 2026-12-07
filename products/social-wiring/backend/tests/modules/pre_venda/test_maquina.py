"""The state machine end to end through the HTTP door: the happy path, every command's refusals, and each exception of the flow."""
from __future__ import annotations

import uuid
from datetime import timedelta

import pytest

from .conftest import AGORA, CORRETOR_A, CORRETOR_B, COORD, DONO, GERENTE, ORG, PC


def acoes(corpo):
    return {a["comando"] for a in corpo["acoes"]}


def test_caminho_feliz_ate_a_proposta(mundo):
    cid = mundo.caso(imovel="AP007")
    c = mundo.ler(cid)
    assert (c["etapa"], c["com_quem"], c["versao"]) == ("novo", "primeiro_contato", 1)
    assert c["imovel"] == {"codigo": "AP007"} and c["cliente"]["nome"]
    c = mundo.ok(cid, "registrar_contato", {"canal": "whatsapp", "resultado": "respondeu"}, PC)
    assert c["etapa"] == "em_conversa" and c["primeiro_contato_em"]
    c = mundo.ok(cid, "salvar_perfil", {"campos": {"operacao": "comprar", "regiao": "Centro"}}, PC)
    assert c["dossie"]["criterios"] == {"operacao": "comprar", "regiao": "Centro"} and "faixa_valor" in c["faltando"]
    c = mundo.ok(cid, "encaminhar", {"proximo_passo": "ligar amanhã", "temperatura": "quente"}, PC)
    assert c["com_quem"] == "coordenacao" and c["temperatura"] == "quente" and c["dossie"]["resumo"]["proximo_passo"] == "ligar amanhã"
    c = mundo.ok(cid, "designar", {"user_id": CORRETOR_A}, COORD)
    assert c["com_quem"] == "corretor_pendente" and c["corretor"]["user_id"] == CORRETOR_A
    c = mundo.ok(cid, "aceitar", {}, CORRETOR_A)
    assert c["com_quem"] == "corretor"
    c = mundo.ok(cid, "agendar_visita", {"data": "2026-12-20"}, CORRETOR_A)
    assert c["etapa"] == "visitas"
    c = mundo.ok(cid, "visita_resultado", {"resultado": "realizada_com_interesse"}, CORRETOR_A)
    proc = str(uuid.uuid4())
    c = mundo.ok(cid, "registrar_proposta", {"processo_id": proc}, CORRETOR_A)
    assert c["etapa"] == "proposta" and c["processos"] == [proc]
    c = mundo.ok(cid, "proposta_desfeita", {"processo_id": proc}, COORD)
    assert c["etapa"] == "visitas" and c["processos"] == []


def test_encaminhar_exige_so_o_proximo_passo(mundo):
    cid = mundo.caso()
    r = mundo.comando(cid, "encaminhar", {}, PC)
    assert r.status_code == 422 and r.json()["code"] == "resumo_obrigatorio"
    assert mundo.comando(cid, "encaminhar", {"proximo_passo": "   "}, PC).status_code == 422
    c = mundo.ok(cid, "encaminhar", {"proximo_passo": "retornar"}, PC)        # nothing else: no profile, no contact registered
    assert c["com_quem"] == "coordenacao" and c["faltando"]


def test_nenhum_campo_de_qualificacao_bloqueia(mundo):
    cid = mundo.caso()
    for etapa in ("pronto_para_corretor", "qualificado", "perfil_basico"):
        c = mundo.ok(cid, "definir_etapa", {"para": etapa}, PC)
        assert c["etapa"] == etapa and c["faltando"]                          # advisory only
    r = mundo.comando(cid, "salvar_perfil", {"campos": {"inexistente": "x"}}, PC)
    assert r.status_code == 422 and r.json()["code"] == "campo_invalido" and r.json()["campos"][0]["chave"] == "inexistente"
    assert mundo.comando(cid, "salvar_perfil", {"campos": {"operacao": "talvez"}}, PC).status_code == 422


def test_definir_etapa_regras(mundo):
    cid = mundo.caso()
    assert mundo.comando(cid, "definir_etapa", {"para": "visitas"}, PC).status_code == 422
    assert mundo.comando(cid, "definir_etapa", {"para": "descartado"}, PC).status_code == 422
    c = mundo.ok(cid, "definir_etapa", {"para": "nutrir", "retorno_em": "2026-12-30"}, PC)
    assert c["etapa"] == "nutrir" and c["retorno_em"] == "2026-12-30"
    assert mundo.comando(cid, "definir_etapa", {"para": "nutrir"}, PC).status_code == 409


def test_nutrir_usa_o_prazo_configurado(mundo):
    mundo.configurar(prazos={"retorno_nutrir_dias": 14})
    cid = mundo.caso()
    assert mundo.ok(cid, "definir_etapa", {"para": "nutrir"}, PC)["retorno_em"] == (AGORA + timedelta(days=14)).date().isoformat()


def test_transicoes_invalidas_409(mundo):
    cid = mundo.caso()
    for cmd, corpo, quem in (("devolver_ao_contato", {"motivo": "x"}, COORD), ("aceitar", {}, DONO), ("agendar_visita", {"data": "2026-12-20"}, DONO),
                             ("confirmar_descarte", {}, COORD), ("reabrir", {"motivo": "x"}, COORD), ("designar", {"user_id": CORRETOR_A}, COORD)):
        r = mundo.comando(cid, cmd, corpo, quem)
        assert r.status_code == 409 and r.json()["code"] == "transicao_invalida", (cmd, r.text)


def test_coordenador_devolve_ao_primeiro_contato(mundo):
    cid = mundo.caso()
    mundo.ok(cid, "encaminhar", {"proximo_passo": "x"}, PC)
    assert mundo.comando(cid, "devolver_ao_contato", {}, COORD).status_code == 422          # reason required
    assert mundo.ok(cid, "devolver_ao_contato", {"motivo": "faltou detalhe"}, COORD)["com_quem"] == "primeiro_contato"


def test_designar_valida_o_corretor(mundo):
    cid = mundo.caso()
    mundo.ok(cid, "encaminhar", {"proximo_passo": "x"}, PC)
    r = mundo.comando(cid, "designar", {"user_id": str(uuid.uuid4())}, COORD)
    assert r.status_code == 422 and r.json()["code"] == "participante_invalido"


def test_corretor_recusa_e_devolve_volta_ao_coordenador(mundo):
    cid = mundo.caso()
    mundo.ok(cid, "encaminhar", {"proximo_passo": "x"}, PC)
    mundo.ok(cid, "designar", {"user_id": CORRETOR_A}, COORD)
    assert mundo.comando(cid, "recusar", {}, CORRETOR_A).status_code == 422                   # reason required
    c = mundo.ok(cid, "recusar", {"motivo": "fora da região"}, CORRETOR_A)
    assert c["com_quem"] == "coordenacao" and c["corretor"] is None
    assert mundo.get(f"/{cid}", CORRETOR_A).status_code == 404                               # no longer his
    mundo.ok(cid, "designar", {"user_id": CORRETOR_B}, COORD)
    mundo.ok(cid, "aceitar", {}, CORRETOR_B)
    assert mundo.ok(cid, "devolver", {"motivo": "cliente mudou de região"}, CORRETOR_B)["com_quem"] == "coordenacao"


def test_silencio_do_corretor_e_atraso_na_leitura(mundo):
    mundo.configurar(prazos={"aceite_horas": 4, "coordenacao_horas": 24, "primeiro_contato_horas": 2})
    cid = mundo.caso()
    assert mundo.ler(cid)["atrasado"] is False
    mundo.relogio.avancar(hours=3)
    assert mundo.ler(cid)["atrasado"] is True                                                 # first contact overdue, flagged on READ (no event)
    n = len(mundo.servico.carregar(ORG, cid).eventos)
    mundo.ok(cid, "registrar_contato", {"canal": "whatsapp", "resultado": "respondeu"}, PC)
    mundo.ok(cid, "encaminhar", {"proximo_passo": "x"}, PC)
    mundo.ok(cid, "designar", {"user_id": CORRETOR_A}, COORD)
    assert mundo.ler(cid)["atrasado"] is False
    mundo.relogio.avancar(hours=5)
    assert mundo.ler(cid)["atrasado"] is True                                                 # broker silent past the accept deadline
    assert mundo.ler(cid, CORRETOR_A)["atrasado"] is False                                    # lateness is a staff signal only
    assert len(mundo.servico.carregar(ORG, cid).eventos) == n + 3                              # reading created nothing
    assert mundo.get("?fila=corretores").json()["itens"][0]["atrasado"] is True


def test_descarte_sugerido_confirmado_e_reaberto(mundo):
    cid = mundo.caso()
    assert mundo.comando(cid, "sugerir_descarte", {}, PC).status_code == 422
    c = mundo.ok(cid, "sugerir_descarte", {"motivo": "sem interesse"}, PC)
    assert c["descarte_pendente"]["motivo"] == "sem interesse" and "confirmar_descarte" in acoes(mundo.ler(cid, COORD))
    assert mundo.comando(cid, "confirmar_descarte", {}, PC).status_code == 403
    c = mundo.ok(cid, "confirmar_descarte", {}, COORD)
    assert c["terminal"] and c["encerramento"] == "descartado" and c["etapa"] == "descartado"
    assert mundo.comando(cid, "registrar_contato", {"canal": "whatsapp", "resultado": "respondeu"}, PC).status_code == 409
    c = mundo.ok(cid, "reabrir", {"motivo": "voltou a falar"}, COORD)
    assert not c["terminal"] and c["com_quem"] == "coordenacao"


def test_descarte_recusado_mantem_aberto(mundo):
    cid = mundo.caso()
    mundo.ok(cid, "sugerir_descarte", {"motivo": "x"}, PC)
    c = mundo.ok(cid, "recusar_descarte", {}, COORD)
    assert c["descarte_pendente"] is None and not c["terminal"]
    assert mundo.comando(cid, "recusar_descarte", {}, COORD).status_code == 409


def test_numero_errado_oferece_descarte(mundo):
    cid = mundo.caso()
    c = mundo.ok(cid, "registrar_contato", {"canal": "telefone", "resultado": "numero_errado"}, PC)
    assert c["oferecer_descarte"] is True and "sugerir_descarte" in acoes(c)


def test_tipo_contato_e_fora_do_funil(mundo):
    cid = mundo.caso()
    assert mundo.comando(cid, "sugerir_descarte", {"motivo": "x", "desfecho": "nao_e_lead"}, PC).status_code == 409   # a buyer is a lead
    assert mundo.ok(cid, "classificar_contato", {"tipo_contato": "fornecedor"}, PC)["tipo_contato"] == "fornecedor"
    assert mundo.comando(cid, "classificar_contato", {"tipo_contato": "fornecedor"}, PC).status_code == 409
    assert cid in [i["id"] for i in mundo.get("?fila=outros").json()["itens"]]
    assert cid not in [i["id"] for i in mundo.get("?fila=contato").json()["itens"]]                              # never in the funnel queues
    mundo.ok(cid, "sugerir_descarte", {"motivo": "fornecedor", "desfecho": "nao_e_lead"}, PC)
    assert mundo.ok(cid, "confirmar_descarte", {}, COORD)["encerramento"] == "nao_e_lead"
    assert mundo.ok(cid, "reabrir", {"motivo": "era cliente"}, COORD)["terminal"] is False


@pytest.mark.parametrize("tipo,fila", [("parceria", "parcerias"), ("proprietario", "proprietarios"), ("comprador", "contato")])
def test_filas_por_tipo(mundo, tipo, fila):
    cid = mundo.caso()
    mundo.ok(cid, "classificar_contato", {"tipo_contato": tipo}, PC)
    assert cid in [i["id"] for i in mundo.get(f"?fila={fila}").json()["itens"]]


def test_cobranca_marca_urgente_ate_designar(mundo):
    cid = mundo.caso()
    mundo.ok(cid, "encaminhar", {"proximo_passo": "x"}, PC)
    c = mundo.ok(cid, "registrar_cobranca", {}, COORD)
    assert c["urgente"] is True and c["cobranca_desde"]
    assert cid in [i["id"] for i in mundo.get("?fila=coordenacao").json()["itens"] if i["urgente"]]
    assert mundo.ok(cid, "designar", {"user_id": CORRETOR_A}, COORD)["urgente"] is False
    assert mundo.ok(cid, "registrar_cobranca", {}, COORD)["urgente"] is True
    mundo.ok(cid, "registrar_contato", {"canal": "whatsapp", "resultado": "respondeu"}, DONO)
    assert mundo.ler(cid)["urgente"] is False                                                  # a contact clears it


def test_papeis_nos_comandos(mundo):
    cid = mundo.caso()
    # visible to the caller but not allowed -> 403
    assert mundo.comando(cid, "encaminhar", {"proximo_passo": "x"}, COORD).status_code == 403
    assert mundo.comando(cid, "designar", {"user_id": CORRETOR_A}, PC).status_code == 403
    assert mundo.comando(cid, "confirmar_descarte", {}, PC).status_code == 403
    # not visible -> 404 (the existence of a case is not disclosed)
    assert mundo.comando(cid, "registrar_contato", {"canal": "whatsapp", "resultado": "respondeu"}, CORRETOR_A).status_code == 404
    assert mundo.comando(cid, "confirmar_descarte", {}, CORRETOR_A).status_code == 404
    assert mundo.ok(cid, "registrar_contato", {"canal": "whatsapp", "resultado": "respondeu"}, GERENTE)["primeiro_contato_em"]
    assert mundo.ok(cid, "encaminhar", {"proximo_passo": "x"}, DONO)["com_quem"] == "coordenacao"


def test_acoes_so_as_validas_agora(mundo):
    cid = mundo.caso()
    a = mundo.ler(cid, PC)["acoes"]
    nomes = {x["comando"] for x in a}
    assert {"registrar_contato", "encaminhar", "sugerir_descarte", "classificar_contato"} <= nomes
    assert not nomes & {"designar", "aceitar", "reabrir", "confirmar_descarte"}
    assert sum(1 for x in a if x.get("principal")) == 1 and next(x for x in a if x.get("principal"))["comando"] == "registrar_contato"
    enc = next(x for x in a if x["comando"] == "encaminhar")
    assert [c["chave"] for c in enc["campos"] if c["obrigatorio"]] == ["proximo_passo"]
    mundo.ok(cid, "registrar_contato", {"canal": "whatsapp", "resultado": "respondeu"}, PC)
    assert next(x for x in mundo.ler(cid, PC)["acoes"] if x.get("principal"))["comando"] == "encaminhar"


def test_conversa_lista_as_acoes_sem_texto_livre(mundo):
    cid = mundo.caso()
    mundo.ok(cid, "registrar_contato", {"canal": "whatsapp", "resultado": "respondeu"}, PC)
    itens = mundo.get(f"/{cid}/conversa").json()["itens"]
    assert [i["tipo"] for i in itens] == ["acao", "acao"] and itens[1]["autor"] == "Contato Teste" and itens[0]["autor"] == "Sistema"
    p = mundo.get(f"/{cid}/conversa?limit=1").json()
    assert len(p["itens"]) == 1 and p["cursor"]
    assert len(mundo.get(f"/{cid}/conversa?limit=1&cursor={p['cursor']}").json()["itens"]) == 1


def test_eventos_sem_texto_livre_nem_pii(mundo):
    cid = mundo.caso()
    mundo.ok(cid, "registrar_contato", {"canal": "whatsapp", "resultado": "respondeu"}, PC)
    mundo.ok(cid, "encaminhar", {"proximo_passo": "texto confidencial", "interesse": "algo"}, PC)
    mundo.ok(cid, "sugerir_descarte", {"motivo": "motivo livre"}, COORD)
    blob = str([e["data"] for e in mundo.servico.carregar(ORG, cid).eventos])
    assert "confidencial" not in blob and "motivo livre" not in blob and "algo" not in blob and "Pessoa" not in blob


def test_resumo_fica_no_dossie_e_replay_nao_duplica(mundo):
    cid = mundo.caso()
    chave = str(uuid.uuid4())
    corpo = {"proximo_passo": "ligar", "expected_version": 1}
    mundo.chamar("POST", f"/{cid}/comandos/encaminhar", PC, corpo, chave=chave)
    mundo.chamar("POST", f"/{cid}/comandos/encaminhar", PC, corpo, chave=chave)
    assert len([r for r in mundo.repo.dossie.values() if r["tipo"] == "resumo"]) == 1
