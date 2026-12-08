"""Intake: the cutover date (no flood), idempotence, re-entry, re-entry after a closed case, a merged person, a removed person."""
from __future__ import annotations

import uuid
from urllib.parse import quote
from datetime import date, datetime, timedelta, timezone

from .conftest import AGORA, BR_A, COORD, DESDE, DONO, GERENTE, ORG


def casos(mundo):
    return mundo.get("?aba=todos&limit=100", DONO).json()["itens"] + mundo.get("?aba=encerrados&limit=100", DONO).json()["itens"]


def test_lead_antigo_nao_abre_caso_data_de_corte(mundo):
    mundo.configurar()
    # a backfill writes OLD leads with today's created_at: data_entrada keeps the submission date
    mundo.lead(criado=AGORA, entrada=date(2026, 11, 15))
    mundo.lead(criado=AGORA, entrada=DESDE.date() - timedelta(days=1))
    # and an old row whose created_at is also before the cutover
    mundo.lead(criado=DESDE - timedelta(days=3), entrada=DESDE.date() - timedelta(days=3))
    t = mundo.intake.rodar(reconciliar=False)
    assert t["casos"] == 0 and casos(mundo) == []
    novo = mundo.lead(criado=AGORA, entrada=DESDE.date())
    assert mundo.intake.rodar(reconciliar=False)["casos"] == 1
    assert [c["imovel"]["codigo"] for c in casos(mundo)] == [novo["codigo_imovel"]]


def test_fonte_fora_da_lista_nao_entra(mundo):
    mundo.configurar()
    mundo.lead(fonte="portal-x")
    assert mundo.intake.rodar(reconciliar=False)["casos"] == 0


def test_sem_desde_ou_sem_fontes_ou_desligada_nao_ha_entrada(mundo):
    for entrada in ({"ativo": True, "fontes": ["meta"]}, {"ativo": True, "desde": DESDE.isoformat(), "fontes": []},
                    {"ativo": False, "desde": DESDE.isoformat(), "fontes": ["meta"]}):
        m = type(mundo)()
        m.configurar(entrada=entrada)
        m.lead()
        assert m.intake.rodar(reconciliar=False)["casos"] == 0, entrada
    m = type(mundo)()
    m.configurar(ativo=False)
    m.lead()
    assert m.intake.rodar(reconciliar=False)["casos"] == 0


def test_rodar_duas_vezes_nao_cria_nada(mundo):
    mundo.configurar()
    mundo.lead()
    assert mundo.intake.rodar(reconciliar=False)["casos"] == 1
    n = len(mundo.es.tables["pre_venda_casos"])
    again = mundo.intake.rodar(reconciliar=False)
    assert again["casos"] == 0 and again["reentradas"] == 0 and len(mundo.es.tables["pre_venda_casos"]) == n
    # even when the lead source "forgets" the anti-join, the deterministic ids make the second append a replay, never a second case
    mundo.fontes.ja_com_caso.clear()
    mundo.intake.rodar(reconciliar=False)
    assert len(mundo.es.tables["pre_venda_casos"]) == 1


def test_pessoa_sem_cadastro_aguarda_o_proximo_ciclo(mundo):
    mundo.configurar()
    lead = mundo.lead()
    mundo.fontes.nao_anexa.add(lead["id"])
    t = mundo.intake.rodar(reconciliar=False)
    assert t["casos"] == 0 and t["sem_pessoa"] == 1
    mundo.fontes.nao_anexa.clear()
    assert mundo.intake.rodar(reconciliar=False)["casos"] == 1


def test_reentrada_vai_para_o_caso_aberto(mundo):
    mundo.configurar()
    pessoa = str(uuid.uuid4())
    cid = mundo.caso(cliente=pessoa)
    mundo.relogio.avancar(hours=2)
    mundo.lead(cliente=pessoa)
    t = mundo.intake.rodar(reconciliar=False)
    assert t["casos"] == 0 and t["reentradas"] == 1
    c = mundo.ler(cid)
    assert c["reentradas"] == 1 and c["reentrada_em"]
    assert len(casos(mundo)) == 1
    mundo.intake.rodar(reconciliar=False)
    assert mundo.ler(cid)["reentradas"] == 1                                    # idempotent


def test_reentrada_depois_de_caso_encerrado_abre_novo_caso_ligado(mundo):
    pessoa = str(uuid.uuid4())
    cid = mundo.caso(cliente=pessoa)
    mundo.ok(cid, "encerrar", {"motivo": "x"}, GERENTE)
    mundo.relogio.avancar(days=1)
    novo = mundo.caso(cliente=pessoa)
    assert novo != cid
    assert mundo.ler(novo)["caso_anterior_id"] == cid
    assert mundo.ler(cid)["terminal"] is True
    abertos = mundo.get("?aba=todos", DONO).json()["itens"]
    assert [i["id"] for i in abertos] == [novo]


def test_uma_pessoa_tem_no_maximo_um_caso_aberto(mundo):
    mundo.configurar()
    pessoa = str(uuid.uuid4())
    for _ in range(3):
        mundo.lead(cliente=pessoa)
    mundo.intake.rodar(reconciliar=False)
    abertos = [r for r in mundo.es.tables["pre_venda_casos"].values() if not r["terminal"]]
    assert len(abertos) == 1 and abertos[0]["reentradas"] == 2


def test_reabrir_recusado_se_a_pessoa_ja_tem_outro_caso_aberto(mundo):
    pessoa = str(uuid.uuid4())
    antigo = mundo.caso(cliente=pessoa)
    mundo.ok(antigo, "encerrar", {"motivo": "x"}, GERENTE)
    mundo.caso(cliente=pessoa)
    r = mundo.comando(antigo, "reabrir", {}, GERENTE)
    assert r.status_code == 409 and r.json()["code"] == "transicao_invalida"


def test_pessoa_unificada_reaponta_o_caso(mundo):
    pessoa, sobrevivente = str(uuid.uuid4()), str(uuid.uuid4())
    cid = mundo.caso(cliente=pessoa)
    mundo.fontes.adicionar_cliente(ORG, sobrevivente, nome="Sobrevivente")
    del mundo.fontes.clientes[(ORG, pessoa)]
    mundo.fontes.fusoes[(ORG, pessoa)] = sobrevivente
    t = mundo.intake.rodar(reconciliar=True)
    assert t["unificados"] == 1
    assert mundo.ler(cid)["cliente"]["nome"] == "Sobrevivente" and not mundo.ler(cid)["terminal"]
    assert mundo.intake.rodar(reconciliar=True)["unificados"] == 0


def test_duas_pessoas_com_caso_aberto_unificadas_mantem_o_mais_antigo(mundo):
    a, b = str(uuid.uuid4()), str(uuid.uuid4())
    antigo = mundo.caso(cliente=a)
    mundo.relogio.avancar(hours=1)
    novo = mundo.caso(cliente=b)
    del mundo.fontes.clientes[(ORG, b)]
    mundo.fontes.fusoes[(ORG, b)] = a
    mundo.intake.rodar(reconciliar=True)
    assert mundo.ler(antigo)["terminal"] is False
    c = mundo.ler(novo)
    assert c["terminal"] is True and c["encerramento"]["tipo"] == "unificado"


def test_pessoa_removida_fecha_o_caso_e_apaga_o_texto(mundo):
    pessoa = str(uuid.uuid4())
    cid = mundo.caso(cliente=pessoa)
    mundo.ok(cid, "salvar_perfil", {"campos": {"regiao": "Centro"}}, GERENTE)
    mundo.ok(cid, "anotar", {"texto": "texto livre"}, GERENTE)
    del mundo.fontes.clientes[(ORG, pessoa)]
    assert mundo.intake.rodar(reconciliar=True)["removidos"] == 1
    c = mundo.ler(cid)
    assert c["terminal"] is True and c["encerramento"]["tipo"] == "pessoa_removida"
    assert mundo.repo.ler_dossie(ORG, cid) == {"criterios": {}, "corpos": {}}
    assert mundo.comando(cid, "reabrir", {}, GERENTE).status_code == 409           # not reopenable


def test_a_reconciliacao_so_roda_de_quinze_em_quinze_minutos(mundo):
    pessoa = str(uuid.uuid4())
    mundo.caso(cliente=pessoa)
    del mundo.fontes.clientes[(ORG, pessoa)]
    mundo.relogio.t = datetime(2026, 12, 7, 12, 7, tzinfo=timezone.utc)
    assert mundo.intake.rodar()["removidos"] == 0
    mundo.relogio.t = datetime(2026, 12, 7, 12, 15, tzinfo=timezone.utc)
    assert mundo.intake.rodar()["removidos"] == 1


def test_lead_antigo_abre_como_conferir_e_o_novo_como_novo(mundo):
    mundo.configurar(entrada={"ativo": True, "desde": DESDE.isoformat(), "conferir_ate": "2026-12-07", "fontes": ["meta"]})
    antigo = mundo.caso(entrada=date(2026, 12, 3))
    novo = mundo.caso(entrada=date(2026, 12, 7))
    assert (mundo.ler(antigo)["situacao"], mundo.ler(antigo)["volta_em"]) == ("conferir", "2026-12-07")
    assert (mundo.ler(novo)["situacao"], mundo.ler(novo)["volta_em"]) == ("novo", None)


def test_sem_conferir_ate_tudo_abre_como_novo(mundo):
    mundo.configurar()
    assert mundo.ler(mundo.caso(entrada=date(2026, 12, 2)))["situacao"] == "novo"


def test_o_corretor_que_o_lead_ja_tem_vem_preenchido_se_estiver_no_cadastro(mundo):
    mundo.configurar()
    com = mundo.caso(corretor=BR_A)
    assert mundo.ler(com)["corretor"] == {"id": BR_A, "nome": "Corretor A"} and mundo.ler(com)["situacao"] == "novo"
    desconhecido = mundo.caso(corretor=str(uuid.uuid4()))
    assert mundo.ler(desconhecido)["corretor"] is None


def test_lista_busca_filtros_e_contagens(mundo):
    mundo.configurar()
    mundo.lead(imovel="AP001")
    mundo.lead(imovel="AP002")
    mundo.intake.rodar(reconciliar=False)
    lista = mundo.get("?aba=todos", DONO).json()
    assert len(lista["itens"]) == 2 and lista["contagens"]["abas"]["todos"] == 2 and lista["contagens"]["situacoes"]["novo"] == 2
    assert [i["imovel"]["codigo"] for i in mundo.get("?aba=todos&q=ap002", DONO).json()["itens"]] == ["AP002"]
    nome = lista["itens"][0]["cliente"]["nome"]
    assert nome in [i["cliente"]["nome"] for i in mundo.get(f"?aba=todos&q={quote(nome.lower())}", DONO).json()["itens"]]        # name search is accent/case-blind
    assert mundo.get("?aba=todos&q=zzzinexistente", DONO).json()["itens"] == []
    assert mundo.get("?aba=todos&limit=1", DONO).json()["cursor"]
    assert mundo.get("?aba=nao_existe", DONO).status_code == 422
    assert mundo.get("?situacao=nao_existe", DONO).status_code == 422
    assert mundo.get("?corretor=nao-e-uuid", DONO).status_code == 422
    assert mundo.get(f"?aba=todos&corretor={BR_A}", DONO).json()["itens"] == []
    assert [i["tarefa"] for i in mundo.get("?aba=tarefas", COORD).json()["itens"]] == ["Escolher o corretor"] * 2
    assert mundo.get("?aba=tarefas", GERENTE).json()["itens"] == []                       # the manager follows cases that have a broker


def test_abas_por_papel_e_ordem_pelo_atraso(mundo):
    mundo.configurar()
    a, b = mundo.caso(), mundo.caso()
    mundo.ate_corretor(a)
    mundo.relogio.avancar(days=1)
    mundo.ate_corretor(b)
    mundo.relogio.avancar(days=2)                                           # a was due 2 days ago (designated on day 0, due day 1), b 1 day ago
    ids = lambda quem: [i["id"] for i in mundo.get("?aba=tarefas", quem).json()["itens"]]  # noqa: E731
    assert ids(GERENTE) == [a, b] and ids(COORD) == [] and ids(DONO) == [a, b]
    assert [i["atrasado_dias"] for i in mundo.get("?aba=tarefas", GERENTE).json()["itens"]] == [2, 1]
