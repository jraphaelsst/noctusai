"""Adding a lead by hand: `GET /origens`, `POST /leads` (contract § 5a). The case opens at once whatever the intake switch says, never twice,
a person with an open case is a re-entry, the double submit is one lead. Test phones are the 555 fictional range; no real data here."""
from __future__ import annotations

import uuid

import pytest

from .conftest import BR_A, BR_INATIVO, COORD, DONO, GERENTE, LEITOR, MEMBRO, ORG

CORPO = {"nome": "Cliente Teste", "telefone": "(11) 99999-0101", "origem": "zap"}


def criar(mundo, corpo=None, user=DONO, **kw):
    return mundo.chamar("POST", "/leads", user, dict(CORPO if corpo is None else corpo), **kw)


# ----------------------------------------------------------------------------- the door

def test_rotas_novas_exigem_credencial_401(mundo):
    for metodo, caminho in (("GET", "/origens"), ("POST", "/leads")):
        assert mundo.chamar(metodo, caminho, DONO, {}, token=None).status_code == 401
        assert mundo.chamar(metodo, caminho, None, {}, assertion=None).status_code == 401
        assert mundo.chamar(metodo, caminho, DONO, {}, assertion="lixo.lixo.lixo").status_code == 401
        assert mundo.chamar(metodo, caminho, DONO, {}, token="tok_sem_escopo").status_code == 403


def test_origens_so_as_ativas_portais_e_meta_primeiro(mundo):
    r = mundo.get("/origens")
    assert r.status_code == 200
    data = r.json()["data"]
    assert [o["slug"] for o in data] == ["zap", "imovel-web", "meta-lead-ads", "site", "outro"]      # portals and Meta first, the rest by order; inactive hidden
    assert set(data[0]) == {"slug", "label", "categoria", "destaque"} and r.json()["total"] == 5
    assert [o["destaque"] for o in data] == [True, True, True, False, False]


def test_origens_so_para_a_equipe(mundo):
    assert mundo.get("/origens", COORD).status_code == 200
    assert mundo.get("/origens", MEMBRO).status_code == 404


# ----------------------------------------------------------------------------- roles, module

@pytest.mark.parametrize("user,esperado", [(DONO, 201), (COORD, 201), (GERENTE, 201)])
def test_quem_pode_criar(mundo, user, esperado):
    mundo.configurar(entrada={"ativo": False, "fontes": []})
    assert criar(mundo, user=user).status_code == esperado


def test_admin_le_mas_nao_cria_e_membro_comum_nao_ve(mundo):
    mundo.configurar()
    r = criar(mundo, user=LEITOR)
    assert r.status_code == 403 and r.json()["code"] == "papel_insuficiente"
    assert criar(mundo, user=MEMBRO).status_code == 404


def test_modulo_desligado_403(mundo):
    r = criar(mundo)
    assert r.status_code == 403 and r.json()["code"] == "modulo_desligado"
    mundo.configurar(ativo=False)
    assert criar(mundo).json()["code"] == "modulo_desligado"


def test_sem_chave_de_idempotencia_422(mundo):
    mundo.configurar()
    r = criar(mundo, chave=None)
    assert r.status_code == 422 and r.json()["code"] == "idempotency_key_obrigatoria"


# ----------------------------------------------------------------------------- the case opens at once, whatever the intake says

def test_abre_o_caso_na_hora_mesmo_com_a_entrada_desligada(mundo):
    mundo.configurar(entrada={"ativo": False, "fontes": []})
    r = criar(mundo, {**CORPO, "imovel_codigo": "AP001", "corretor_id": BR_A}, COORD)
    assert r.status_code == 201, r.text
    d = r.json()["data"]
    assert d["reentrada"] is False and d["situacao"] == "com_corretor" and d["origem"] == {"slug": "zap", "label": "ZAP"}
    caso = mundo.ler(d["caso_id"])
    assert caso["situacao"] == "com_corretor" and caso["corretor"]["id"] == BR_A and caso["imovel"]["codigo"] == "AP001"
    # the broker was chosen on the form (Marina 2026-12-21: "ele pede de novo"): the next task is not to choose one again
    assert [a["comando"] for a in caso["acoes"] if a.get("principal")] == ["continuar_conversa"]      # the highlighted step (the screen reads `principal`)
    assert caso["origem"]["fonte"] == "zap" and caso["cliente"]["nome"] == "Cliente Teste"
    assert mundo.get("?aba=todos").json()["contagens"]["situacoes"]["com_corretor"] == 1     # the board counts it at once (the projection ran)


def test_historico_diz_quem_criou_e_que_foi_a_mao(mundo):
    mundo.configurar()
    d = criar(mundo, user=COORD).json()["data"]
    linha = mundo.ler(d["caso_id"])["historico"][-1]
    assert linha["texto"] == "Lead cadastrado à mão" and linha["autor"] == "Coord Teste"
    ev = mundo.es.load(ORG, "pre_venda_caso", d["caso_id"]).events[0]
    assert ev.event_type == "lead_recebido" and ev.metadata["actor_id"] == COORD and ev.metadata["actor_kind"] == "user" and ev.metadata["source"] == "manual"
    assert ev.data["cadastro"] == "manual" and ev.data["lead_id"] == d["lead_id"]


def test_o_intake_nunca_abre_um_segundo_caso_para_o_lead(mundo):
    mundo.configurar(entrada={"ativo": True, "desde": "2026-12-01T00:00:00+00:00", "fontes": ["zap"]})
    d = criar(mundo).json()["data"]
    assert mundo.intake.rodar(reconciliar=False)["casos"] == 0
    mundo.fontes.ja_com_caso.clear()                 # even when the lead source forgets its anti-join, the case id is uuid5(org, lead)
    assert mundo.intake.rodar(reconciliar=False)["casos"] == 0
    assert len(mundo.es.tables["pre_venda_casos"]) == 1 and d["caso_id"] in mundo.es.tables["pre_venda_casos"]


def test_o_lead_e_criado_pelo_servico_de_leads_com_a_pessoa_anexada(mundo):
    mundo.configurar()
    d = criar(mundo).json()["data"]
    lead = next(x for x in mundo.fontes.leads if x["id"] == d["lead_id"])
    assert lead["origem_slug"] == "zap" and lead["cliente_id"] == d["cliente_id"] and lead["contato"] == "(11) 99999-0101"


# ----------------------------------------------------------------------------- the same person again

def test_pessoa_com_caso_aberto_e_reentrada_nao_segundo_caso(mundo):
    mundo.configurar()
    primeiro = criar(mundo, user=COORD).json()["data"]
    r = criar(mundo, {**CORPO, "origem": "site"}, GERENTE)
    assert r.status_code == 200
    d = r.json()["data"]
    assert d["reentrada"] is True and d["caso_id"] == primeiro["caso_id"] and d["lead_id"] != primeiro["lead_id"]
    caso = mundo.ler(primeiro["caso_id"])
    assert caso["reentradas"] == 1 and len(mundo.es.tables["pre_venda_casos"]) == 1
    ev = mundo.es.load(ORG, "pre_venda_caso", primeiro["caso_id"]).events[-1]
    assert ev.event_type == "reentrada_registrada" and ev.metadata["actor_id"] == GERENTE and ev.metadata["source"] == "manual"


def test_pessoa_com_caso_encerrado_abre_caso_novo_ligado_ao_anterior(mundo):
    mundo.configurar(motivos=[{"chave": "sem_interesse", "rotulo": "Sem interesse"}])
    primeiro = criar(mundo).json()["data"]
    mundo.ok(primeiro["caso_id"], "encerrar", {"motivo_chave": "sem_interesse"}, GERENTE)
    r = criar(mundo)
    assert r.status_code == 201
    novo = mundo.ler(r.json()["data"]["caso_id"])
    assert novo["caso_anterior_id"] == primeiro["caso_id"] and novo["situacao"] == "novo"


# ----------------------------------------------------------------------------- idempotency

def test_duplo_envio_com_a_mesma_chave_e_um_lead_e_um_caso(mundo):
    mundo.configurar()
    chave = str(uuid.uuid4())
    a, b = criar(mundo, chave=chave), criar(mundo, chave=chave)
    assert a.status_code == 201 and b.status_code == 201
    assert b.headers.get("Idempotent-Replayed") == "true" and a.json() == b.json()
    assert len(mundo.fontes.leads) == 1 and len(mundo.es.tables["pre_venda_casos"]) == 1


def test_duplo_envio_que_passa_pelo_replay_ainda_converge(mundo):
    """Two concurrent submits both miss the stored key: the deterministic lead id and case id make the second a replay, not a second lead."""
    mundo.configurar()
    chave = str(uuid.uuid4())
    a = criar(mundo, chave=chave)
    mundo.repo.idem.clear()                          # the stored answer is not there yet when the second submit arrives
    b = criar(mundo, chave=chave)
    assert a.json()["data"]["caso_id"] == b.json()["data"]["caso_id"] and len(mundo.fontes.leads) == 1 and len(mundo.es.tables["pre_venda_casos"]) == 1


def test_mesma_chave_outro_corpo_422(mundo):
    mundo.configurar()
    chave = str(uuid.uuid4())
    assert criar(mundo, chave=chave).status_code == 201
    r = criar(mundo, {**CORPO, "nome": "Outro Nome"}, chave=chave)
    assert r.status_code == 422 and r.json()["code"] == "idempotency_key_reuse"


def test_pessoa_nao_anexada_guarda_o_lead_e_a_mesma_chave_continua(mundo):
    mundo.configurar()
    mundo.fontes.falha_anexar = True
    chave = str(uuid.uuid4())
    r = criar(mundo, chave=chave)
    assert r.status_code == 503 and r.json()["code"] == "servico_indisponivel"
    assert len(mundo.fontes.leads) == 1 and mundo.es.tables["pre_venda_casos"] == {}
    mundo.fontes.falha_anexar = False
    r = criar(mundo, chave=chave)
    assert r.status_code == 201 and len(mundo.fontes.leads) == 1 and len(mundo.es.tables["pre_venda_casos"]) == 1


# ----------------------------------------------------------------------------- strict body

@pytest.mark.parametrize("corpo,codigo", [
    ({"telefone": "(11) 99999-0101", "origem": "zap"}, "campo_invalido"),
    ({"nome": "  ", "telefone": "(11) 99999-0101", "origem": "zap"}, "campo_invalido"),
    ({"nome": "A", "origem": "zap"}, "campo_invalido"),
    ({"nome": "A", "telefone": "123", "origem": "zap"}, "campo_invalido"),
    ({"nome": "A", "telefone": "(11) 99999-0101"}, "campo_invalido"),
    ({**CORPO, "extra": 1}, "campo_invalido"),
    ({**CORPO, "origem": "nao-existe"}, "origem_invalida"),
    ({**CORPO, "origem": "antiga"}, "origem_invalida"),
    ({**CORPO, "imovel_codigo": "XX999"}, "imovel_invalido"),
    ({**CORPO, "corretor_id": BR_INATIVO}, "corretor_invalido"),
    ({**CORPO, "corretor_id": "nao-e-uuid"}, "campo_invalido"),
])
def test_corpo_invalido_422_e_nada_e_gravado(mundo, corpo, codigo):
    mundo.configurar()
    r = criar(mundo, corpo)
    assert r.status_code == 422 and r.json()["code"] == codigo, r.text
    assert mundo.fontes.leads == [] and mundo.es.tables["pre_venda_casos"] == {}


def test_imovel_e_corretor_sao_opcionais(mundo):
    mundo.configurar()
    d = criar(mundo).json()["data"]
    caso = mundo.ler(d["caso_id"])
    assert caso["imovel"] is None and caso["corretor"] is None


# ----------------------------------------------------------------------------- the handover: every open stage can become a proposal

def _ate(mundo, cid, situacao):
    mundo.ate_corretor(cid) if situacao != "novo" else None
    if situacao == "conversando":
        mundo.ok(cid, "continuar_conversa", {"proximo_passo": "ligar", "volta_em": mundo.dia(2)}, GERENTE)
    elif situacao == "visita_marcada":
        mundo.ok(cid, "marcar_visita", {"data": mundo.dia(1)}, GERENTE)
    elif situacao == "visitou":
        mundo.ok(cid, "marcar_visita", {"data": mundo.dia(0)}, GERENTE)
        mundo.ok(cid, "visita_resultado", {"aconteceu": True}, GERENTE)
    elif situacao == "sem_resposta":
        mundo.ok(cid, "marcar_sem_resposta", {}, GERENTE)
    assert mundo.ler(cid)["situacao"] == situacao


@pytest.mark.parametrize("situacao", ["novo", "com_corretor", "conversando", "visita_marcada", "visitou", "sem_resposta"])
def test_lead_manual_vira_proposta_de_qualquer_etapa_aberta(mundo, situacao):
    mundo.configurar()
    cid = criar(mundo, user=COORD).json()["data"]["caso_id"]
    _ate(mundo, cid, situacao)
    assert "registrar_proposta" in [a["comando"] for a in mundo.ler(cid)["acoes"]]
    processo = str(uuid.uuid4())
    caso = mundo.ok(cid, "registrar_proposta", {"processo_id": processo, "forma_pagamento": "a_vista"}, GERENTE)
    assert caso["situacao"] == "proposta" and caso["processos"] == [processo] and caso["tarefa"] is None
    assert mundo.get("/numeros").json()["data"]["totais"]["propostas"] == 1
    assert mundo.get("?aba=todos").json()["contagens"]["situacoes"]["proposta"] == 1          # it left the flow and shows in the post-proposal column


def test_so_a_gerencia_registra_a_proposta_hoje(mundo):
    mundo.configurar()
    cid = criar(mundo).json()["data"]["caso_id"]
    r = mundo.comando(cid, "registrar_proposta", {"processo_id": str(uuid.uuid4()), "forma_pagamento": "a_vista"}, COORD)
    assert r.status_code == 403 and r.json()["code"] == "papel_insuficiente"


# ----------------------------------------------------------------------------- what the drawer really sends (found 2026-12-09)

# The "Novo lead" drawer sends the phone as E.164 (`toE164`), the property code it was told about and its captador as the broker.
CORPO_DA_GAVETA = {"nome": "Cliente Teste", "telefone": "+5511999990101", "origem": "zap", "imovel_codigo": "AP001", "corretor_id": BR_A}


def test_o_corpo_real_da_gaveta_cria_o_lead_com_o_captador_como_corretor(mundo):
    mundo.configurar()
    r = criar(mundo, CORPO_DA_GAVETA, COORD)
    assert r.status_code == 201, r.text
    caso = mundo.ler(r.json()["data"]["caso_id"])
    assert caso["corretor"]["id"] == BR_A and caso["imovel"]["codigo"] == "AP001"


@pytest.mark.parametrize("telefone", ["+5511111111111", "+5500999999999", "+5531123456789", "+55119999"])
def test_celular_fora_do_plano_brasileiro_e_recusado_no_campo_com_frase_clara(mundo, telefone):
    """A phone the server cannot dial is a 422 that NAMES the field and says what to do (the screen shows it next to the field)."""
    mundo.configurar()
    r = criar(mundo, {**CORPO_DA_GAVETA, "telefone": telefone}, COORD)
    assert r.status_code == 422 and r.json()["code"] == "campo_invalido", r.text
    assert r.json()["campos"] == [{"chave": "telefone", "mensagem": "Digite o telefone com DDD."}]
    assert mundo.fontes.leads == []
