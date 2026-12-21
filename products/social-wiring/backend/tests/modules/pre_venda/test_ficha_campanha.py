"""The lead's ficha: the reference apart from the title, what the campaign already tells, the property's captador, who a lead waits under before it is
distributed, and the two icons of "Detalhes" (the next date and a free next step, for ONE case only). Invented people and properties only."""
from __future__ import annotations

import pytest

from .conftest import BR_A, BR_B, BR_INATIVO, COORD, DONO, GERENTE, LEITOR, MEMBRO, ORG


def _vista(mundo, codigo="AP001", **kw):
    mundo.fontes.adicionar_imovel(ORG, codigo, kw.pop("titulo", "Casa de condomínio"), kw.pop("valor", 90000000), **kw)


def _qualif(mundo, lead_id, **q):
    next(x for x in mundo.fontes.leads if x["id"] == lead_id)["qualificacao_form"] = q


def _caso_com_qualif(mundo, qualif, **kw):
    cid = mundo.caso(**kw)
    lead = mundo.fontes.leads[-1]
    lead["qualificacao_form"] = qualif
    return cid, lead


def _eventos(mundo, cid):
    return mundo.servico.carregar(ORG, cid).eventos


# ----------------------------------------------------------------------------- 1. the title: reference and condomínio


def test_titulo_do_lead_e_referencia_e_condominio(mundo):
    """Owner 2026-12-21: `REF - condomínio`; the ad title only stands in when the property has no condomínio."""
    _vista(mundo, "ONE0002", titulo="Casa ampla com piscina", condominio="São Paulo II")
    cid = mundo.caso(imovel="ONE0002")
    assert mundo.ler(cid)["imovel"]["titulo"] == "ONE0002 - São Paulo II"
    assert mundo.get("?aba=todos").json()["itens"][0]["imovel"]["titulo"] == "ONE0002 - São Paulo II"


def test_sem_condominio_o_titulo_e_referencia_e_anuncio(mundo):
    _vista(mundo, "ONE0001", titulo="Casa ampla com piscina")
    cid = mundo.caso(imovel="ONE0001")
    assert mundo.ler(cid)["imovel"] == {"codigo": "ONE0001", "titulo": "ONE0001 - Casa ampla com piscina", "valor_centavos": 90000000, "referencia": "ONE0001"}


def test_lancamento_sem_registro_no_vista_e_so_um_nome(mundo):
    cid = mundo.caso(imovel="Residencial Aurora")
    d = mundo.ler(cid)
    assert d["imovel"] == {"codigo": "Residencial Aurora", "titulo": "Residencial Aurora", "valor_centavos": None, "referencia": None}
    assert d["captador"] is None and d["perfil_campanha"]["imovel_visto"] == "Residencial Aurora"
    linha = mundo.get("?aba=todos").json()["itens"][0]
    assert linha["imovel"]["referencia"] is None


# ----------------------------------------------------------------------------- 2. what the campaign already tells


def test_o_que_o_cliente_procura_vem_da_campanha(mundo):
    _vista(mundo, "ONE0001", dormitorios=3, cidade="Cotia", finalidades=["venda"])
    cid, _ = _caso_com_qualif(mundo, {"orcamento_texto": "Até R$ 900 mil", "orcamento_max": 900000, "fase_compra_texto": "Pesquisando",
                                      "regiao_interesse": {"pergunta": "Qual região?", "resposta": "Granja Viana", "confirmou": None}}, imovel="ONE0001")
    d = mundo.ler(cid)
    assert d["perfil"] == {}
    assert d["perfil_campanha"] == {"imovel_visto": "Casa de condomínio (ONE0001)", "regiao": "Granja Viana", "faixa_valor": "Até R$ 900 mil",
                                    "prazo": "Pesquisando", "quartos": "3 quartos", "operacao": "comprar"}


def test_a_resposta_da_pessoa_vence_a_campanha_e_nunca_e_sobrescrita(mundo):
    _vista(mundo, "ONE0001", dormitorios=2, cidade="Cotia")
    cid, _ = _caso_com_qualif(mundo, {"orcamento_texto": "Até 900 mil"}, imovel="ONE0001")
    mundo.ok(cid, "salvar_perfil", {"campos": {"faixa_valor": "Até 700 mil"}}, COORD)
    d = mundo.ler(cid)
    assert d["perfil"] == {"faixa_valor": "Até 700 mil"} and "faixa_valor" not in d["perfil_campanha"]
    assert d["perfil_campanha"]["quartos"] == "2 quartos"


def test_nunca_inventa_sem_formulario_so_o_que_o_imovel_diz(mundo):
    _vista(mundo, "ONE0001", dormitorios=None, cidade=None, finalidades=["venda", "aluguel"])
    cid = mundo.caso(imovel="ONE0001")
    assert mundo.ler(cid)["perfil_campanha"] == {"imovel_visto": "Casa de condomínio (ONE0001)"}


def test_resposta_sim_ou_nao_nao_e_regiao(mundo):
    _vista(mundo, "ONE0001", cidade="Cotia")
    cid, _ = _caso_com_qualif(mundo, {"regiao_interesse": {"pergunta": "Procura na Granja Viana?", "resposta": "Sim", "confirmou": True}}, imovel="ONE0001")
    assert mundo.ler(cid)["perfil_campanha"]["regiao"] == "Cotia"            # the city of the property, not the word "Sim"


def test_contato_repetido_usa_o_lead_mais_novo(mundo):
    _vista(mundo, "ONE0001")
    pessoa = "99999999-9999-4999-8999-999999999999"
    cid, antigo = _caso_com_qualif(mundo, {"fase_compra_texto": "Pesquisando"}, imovel="ONE0001", cliente=pessoa)
    mundo.relogio.avancar(hours=3)
    novo = mundo.lead(pessoa, imovel="ONE0001")
    novo["qualificacao_form"] = {"fase_compra_texto": "Quer comprar agora"}
    mundo.intake.rodar(reconciliar=False)
    d = mundo.ler(cid)
    assert d["reentradas"] == 1 and d["perfil_campanha"]["prazo"] == "Quer comprar agora"


def test_como_chegou_mostra_o_rotulo_da_origem(mundo):
    mundo.configurar(entrada={"ativo": True, "desde": "2026-12-01T00:00:00+00:00", "fontes": ["meta-lead-ads", "portal-novo-x"]})
    cid = mundo.caso(fonte="meta-lead-ads")
    assert mundo.ler(cid)["origem"] == {"fonte": "meta-lead-ads", "rotulo": "Meta Ads (Leads)"}
    cid2 = mundo.caso(fonte="portal-novo-x")
    assert mundo.ler(cid2)["origem"]["rotulo"] == "Portal novo x"


def test_o_dado_pessoal_nao_vai_para_os_eventos(mundo):
    _vista(mundo, "ONE0001")
    cid, _ = _caso_com_qualif(mundo, {"orcamento_texto": "Até 900 mil"}, imovel="ONE0001")
    mundo.ler(cid)
    # Look for the personal value itself: a bare "900" also matches random uuids in the payload (flaky, 2026-12-12).
    assert "900 mil" not in str([e["data"] for e in _eventos(mundo, cid)])


# ----------------------------------------------------------------------------- 3. captador and first owner


def _imovel_com_captadores(mundo, principal_origem="vista", linhas=None):
    _vista(mundo, "ONE0001")
    for corr, codigo, nome, papel in (linhas or [(BR_A, "10", "Corretor A", "principal"), (BR_B, "20", "Corretor B", "parceiro")]):
        mundo.fontes.adicionar_corretor_do_imovel(ORG, "ONE0001", corr, papel=papel, principal_origem=principal_origem if papel == "principal" else None,
                                                  vista_codigo=codigo, nome=nome)


def test_captador_e_o_corretor_principal_que_o_vista_informou(mundo):
    _imovel_com_captadores(mundo)
    cid = mundo.caso(imovel="ONE0001")
    assert mundo.ler(cid)["captador"] == {"id": BR_A, "nome": "Corretor A", "origem": "vista"}


def test_linhas_como_o_intake_grava_principal_vista_parceiros_e_sem_cadastro(mundo):
    """Rows exactly as `registrar_corretores_do_imovel` writes them: one principal (vista), partners with no origin, and a Vista broker
    not yet linked to the roster (corretor_id None)."""
    _vista(mundo, "ONE0001")
    f = mundo.fontes
    f.adicionar_corretor_do_imovel(ORG, "ONE0001", None, papel="parceiro", vista_codigo="99", nome="Sem cadastro")
    f.adicionar_corretor_do_imovel(ORG, "ONE0001", BR_B, papel="parceiro", vista_codigo="20", nome="Corretor B")
    f.adicionar_corretor_do_imovel(ORG, "ONE0001", BR_A, papel="principal", principal_origem="vista", vista_codigo="10", nome="Corretor A")
    assert mundo.ler(mundo.caso(imovel="ONE0001"))["captador"] == {"id": BR_A, "nome": "Corretor A", "origem": "vista"}


def test_so_parceiros_ou_principal_sem_cadastro_nao_tem_captador(mundo):
    _vista(mundo, "ONE0001")
    f = mundo.fontes
    f.adicionar_corretor_do_imovel(ORG, "ONE0001", BR_B, papel="parceiro", vista_codigo="20", nome="Corretor B")
    f.adicionar_corretor_do_imovel(ORG, "ONE0001", None, papel="principal", principal_origem="vista", vista_codigo="10", nome="Fora do cadastro")
    assert mundo.ler(mundo.caso(imovel="ONE0001"))["captador"] is None          # a partner is never promoted to captador


def test_principal_de_fallback_nao_se_apresenta_como_captador(mundo):
    _imovel_com_captadores(mundo, principal_origem="fallback")
    cid = mundo.caso(imovel="ONE0001")
    cap = mundo.ler(cid)["captador"]
    assert cap == {"id": BR_A, "nome": "Corretor A", "origem": "padrao"}
    assert mundo.get("/imoveis/ONE0001").json()["data"]["sugerido"] is None          # never preselected


def test_captador_fora_do_cadastro_ativo_nao_e_escolhido(mundo):
    _imovel_com_captadores(mundo, linhas=[(BR_INATIVO, "30", "Corretor Inativo", "principal")])
    cid = mundo.caso(imovel="ONE0001")
    assert mundo.ler(cid)["captador"] is None


def test_imovel_sem_corretores_gravados_nao_tem_captador(mundo):
    _vista(mundo, "ONE0001")
    assert mundo.ler(mundo.caso(imovel="ONE0001"))["captador"] is None


def test_form_do_novo_lead_sugere_o_captador_do_imovel(mundo):
    _imovel_com_captadores(mundo, linhas=[(BR_B, "20", "Corretor B", "principal")])
    d = mundo.get("/imoveis/ONE0001", COORD).json()["data"]
    assert d["conhecido"] is True and d["sugerido"] == BR_B and d["captador"]["origem"] == "vista"
    assert mundo.get("/imoveis/NAOEXISTE", COORD).json()["data"] == {"conhecido": False, "codigo": None, "titulo": None, "captador": None}
    assert mundo.get("/imoveis/ONE0001", MEMBRO).status_code == 404


def _publicar(mundo, entrada):
    base = (mundo.repo.ler_config(ORG) or {"versao": 0})["versao"]
    return mundo.chamar("PUT", "/configuracao", DONO, {"versao_base": base, "conteudo": {"ativo": True, "entrada": entrada}})


def test_responsavel_e_derivado_enquanto_nao_ha_corretor(mundo):
    mundo.configurar(entrada={"ativo": True, "desde": "2026-12-01T00:00:00+00:00", "fontes": ["meta"], "responsavel_id": BR_A})
    cid = mundo.caso()
    versao = mundo.servico.carregar(ORG, cid).versao
    d = mundo.ler(cid)
    assert d["responsavel"] == {"id": BR_A, "nome": "Corretor A"} and d["corretor"] is None and d["situacao"] == "novo"
    assert [a["comando"] for a in d["acoes"] if a.get("principal")] == ["designar"]               # distribution still happens
    assert mundo.servico.carregar(ORG, cid).versao == versao                                         # derived: no event
    mundo.ate_corretor(cid, BR_B)
    assert mundo.ler(cid)["responsavel"] is None


def test_sem_configuracao_nada_muda(mundo):
    mundo.configurar()
    assert mundo.ler(mundo.caso())["responsavel"] is None


def test_responsavel_que_saiu_do_cadastro_some_sem_erro(mundo):
    mundo.configurar(entrada={"ativo": True, "desde": "2026-12-01T00:00:00+00:00", "fontes": ["meta"], "responsavel_id": BR_INATIVO})
    assert mundo.ler(mundo.caso())["responsavel"] is None


def test_publicar_responsavel_valida_contra_o_cadastro(mundo):
    ruim = _publicar(mundo, {"responsavel_id": BR_INATIVO})
    assert ruim.status_code == 422
    assert _publicar(mundo, {"responsavel_id": "d0000000-0000-4000-8000-00000000000d"}).status_code == 422
    ok = _publicar(mundo, {"responsavel_id": BR_A})
    assert ok.status_code == 200 and ok.json()["data"]["entrada"]["responsavel_id"] == BR_A


# ----------------------------------------------------------------------------- 4. the date icon


def test_remarcar_muda_so_a_data_e_aparece_na_lista_e_no_historico(mundo):
    cid = mundo.caso()
    mundo.ate_corretor(cid)
    antes = mundo.ler(cid)
    d = mundo.ok(cid, "remarcar", {"volta_em": mundo.dia(5)}, GERENTE)
    assert d["volta_em"] == mundo.dia(5) and d["situacao"] == antes["situacao"] and d["tarefa"] == antes["tarefa"]
    assert d["historico"][0]["texto"] == "Próxima data mudada para 12/12" and d["historico"][0]["autor"] == "Gerente Teste"
    linha = next(i for i in mundo.get("?aba=todos", GERENTE).json()["itens"] if i["id"] == cid)
    assert linha["volta_em"] == mundo.dia(5)
    assert mundo.servico.carregar(ORG, cid).eventos[-1]["tipo"] == "retorno_remarcado"


def test_remarcar_aceita_hoje_e_atrasado_mas_nao_o_passado(mundo):
    cid = mundo.caso()
    mundo.ate_corretor(cid)
    mundo.relogio.avancar(days=4)                                      # overdue
    assert mundo.ler(cid)["atrasado_dias"] == 3
    d = mundo.ok(cid, "remarcar", {"volta_em": mundo.dia(0)}, GERENTE)
    assert d["atrasado_dias"] == 0 and d["tarefa"] == "Perguntar ao corretor"             # due today: the task is on
    r = mundo.comando(cid, "remarcar", {"volta_em": mundo.dia(-1)}, GERENTE)
    assert r.status_code == 422 and r.json()["campos"][0]["chave"] == "volta_em"


def test_remarcar_vale_em_toda_situacao_com_data_e_nao_em_novo_nem_encerrado(mundo):
    cid = mundo.caso()
    assert "remarcar" not in [a["comando"] for a in mundo.ler(cid)["acoes"]]               # novo has no date
    assert mundo.comando(cid, "remarcar", {"volta_em": mundo.dia(2)}, DONO).status_code == 409
    mundo.ate_corretor(cid)
    mundo.ok(cid, "marcar_sem_resposta", {}, GERENTE)
    assert mundo.ok(cid, "remarcar", {"volta_em": mundo.dia(3)}, GERENTE)["situacao"] == "sem_resposta"
    mundo.ok(cid, "encerrar", {"motivo": "desistiu"}, GERENTE)
    assert mundo.comando(cid, "remarcar", {"volta_em": mundo.dia(3)}, DONO).status_code == 409


@pytest.mark.parametrize("quem,esperado", [(GERENTE, 200), (DONO, 200), (COORD, 403), (LEITOR, 403), (MEMBRO, 404)])
def test_quem_remarca_numa_situacao_que_a_gerencia_trabalha(mundo, quem, esperado):
    cid = mundo.caso()
    mundo.ate_corretor(cid)
    assert mundo.comando(cid, "remarcar", {"volta_em": mundo.dia(3)}, quem).status_code == esperado


def test_o_botao_so_aparece_para_quem_pode(mundo):
    cid = mundo.caso()
    mundo.ate_corretor(cid)
    assert "remarcar" in [a["comando"] for a in mundo.ler(cid, GERENTE)["acoes"]]
    assert "remarcar" not in [a["comando"] for a in mundo.ler(cid, COORD)["acoes"]]
    assert "definir_passo" not in [a["comando"] for a in mundo.ler(cid, COORD)["acoes"]]


# ----------------------------------------------------------------------------- 4. the free next step


def test_passo_livre_troca_a_frase_e_nao_mexe_na_etapa_nem_nos_botoes(mundo):
    cid = mundo.caso()
    mundo.ate_corretor(cid)
    mundo.relogio.avancar(days=1)
    antes = mundo.ler(cid, GERENTE)
    assert antes["tarefa"] == "Perguntar ao corretor" and antes["passo_livre"] is None and antes["passo_padrao"] == "Perguntar ao corretor"
    d = mundo.ok(cid, "definir_passo", {"texto": "Mandar a planta pelo WhatsApp do corretor"}, GERENTE)
    assert d["tarefa"] == d["passo_livre"] == "Mandar a planta pelo WhatsApp do corretor" and d["passo_padrao"] == "Perguntar ao corretor"
    assert d["situacao"] == antes["situacao"] and d["volta_em"] == antes["volta_em"]
    padroes = lambda x: [(a["comando"], a.get("principal", False)) for a in x["acoes"] if a["comando"] not in ("definir_passo", "remarcar")]  # noqa: E731
    assert padroes(d) == padroes(antes)                                                       # the standard buttons are the same, none hidden or unlocked
    linha = next(i for i in mundo.get("?aba=tarefas", GERENTE).json()["itens"] if i["id"] == cid)
    assert linha["tarefa"] == "Mandar a planta pelo WhatsApp do corretor"
    assert d["historico"][0]["texto"] == "Próximo passo escrito: Mandar a planta pelo WhatsApp do corretor" and d["historico"][0]["autor"] == "Gerente Teste"


def test_o_texto_livre_vale_so_para_aquele_caso(mundo):
    a, b = mundo.caso(), mundo.caso()
    for c in (a, b):
        mundo.ate_corretor(c)
    mundo.relogio.avancar(days=1)
    mundo.ok(a, "definir_passo", {"texto": "Ligar para o síndico"}, GERENTE)
    assert mundo.ler(b, GERENTE)["tarefa"] == "Perguntar ao corretor" and mundo.ler(b, GERENTE)["passo_livre"] is None


def test_passo_padrao_concluido_devolve_a_frase_padrao(mundo):
    cid = mundo.caso()
    mundo.ate_corretor(cid)
    mundo.ok(cid, "definir_passo", {"texto": "Ligar para o síndico"}, GERENTE)
    d = mundo.ok(cid, "marcar_visita", {"data": mundo.dia(2)}, GERENTE)
    assert d["passo_livre"] is None and d["passo_padrao"] == "Confirmar a visita"
    row = next(r for r in mundo.repo.listar_casos(ORG) if r["caso_id"] == cid)
    assert row["passo_livre_id"] is None


def test_remarcar_nao_apaga_o_passo_livre(mundo):
    cid = mundo.caso()
    mundo.ate_corretor(cid)
    mundo.ok(cid, "definir_passo", {"texto": "Ligar para o síndico"}, GERENTE)
    assert mundo.ok(cid, "remarcar", {"volta_em": mundo.dia(4)}, GERENTE)["passo_livre"] == "Ligar para o síndico"


def test_limpar_o_texto_devolve_a_frase_padrao(mundo):
    cid = mundo.caso()
    mundo.ate_corretor(cid)
    mundo.relogio.avancar(days=1)
    mundo.ok(cid, "definir_passo", {"texto": "Ligar para o síndico"}, GERENTE)
    d = mundo.ok(cid, "definir_passo", {"texto": "   "}, GERENTE)
    assert d["passo_livre"] is None and d["tarefa"] == "Perguntar ao corretor"
    assert d["historico"][0]["texto"] == "Próximo passo voltou ao padrão"
    assert mundo.comando(cid, "definir_passo", {"texto": ""}, GERENTE).status_code == 409           # nothing left to take back


def test_passo_livre_em_novo_e_so_para_a_coordenacao_e_nao_move_a_etapa(mundo):
    cid = mundo.caso()
    assert mundo.comando(cid, "definir_passo", {"texto": "Pedir ao captador"}, GERENTE).status_code == 403
    d = mundo.ok(cid, "definir_passo", {"texto": "Pedir ao captador"}, COORD)
    assert d["situacao"] == "novo" and d["tarefa"] == "Pedir ao captador" and [a["comando"] for a in d["acoes"] if a.get("principal")] == ["designar"]
    assert mundo.ok(cid, "designar", {"corretor_id": BR_A}, COORD)["passo_livre"] is None        # the standard step completed


def test_passo_livre_tem_limite_e_vale_so_em_atendimento_aberto(mundo):
    cid = mundo.caso()
    assert mundo.comando(cid, "definir_passo", {"texto": "x" * 301}, COORD).status_code == 422
    mundo.ate_corretor(cid)
    mundo.ok(cid, "registrar_proposta", {"processo_id": "00000000-0000-4000-8000-0000000000c3", "forma_pagamento": "a_vista"}, GERENTE)
    assert mundo.comando(cid, "definir_passo", {"texto": "Ligar"}, GERENTE).status_code == 409


def test_o_texto_do_passo_livre_fica_no_dossie_e_nao_nos_eventos(mundo):
    cid = mundo.caso()
    mundo.ate_corretor(cid)
    mundo.ok(cid, "definir_passo", {"texto": "Texto sigiloso do passo"}, GERENTE)
    assert "sigiloso" not in str([e["data"] for e in _eventos(mundo, cid)])
    assert any(c.get("texto") == "Texto sigiloso do passo" for c in mundo.repo.dossie.values() for c in [c["corpo"]])


def test_o_passo_livre_so_aparece_na_linha_quando_ha_tarefa_hoje(mundo):
    cid = mundo.caso()
    mundo.ate_corretor(cid)                                            # due tomorrow: no task today
    mundo.ok(cid, "definir_passo", {"texto": "Ligar para o síndico"}, GERENTE)
    linha = next(i for i in mundo.get("?aba=todos", GERENTE).json()["itens"] if i["id"] == cid)
    assert linha["tarefa"] is None
    mundo.relogio.avancar(days=1)
    assert next(i for i in mundo.get("?aba=todos", GERENTE).json()["itens"] if i["id"] == cid)["tarefa"] == "Ligar para o síndico"
