"""A sale registered WITHOUT a property (partnership: the property is not in the list): creation, every read path, the one-sale-per-property
guard that must ignore a null code, and the intent-named `imovel_vinculado` that attaches the property later (same guard as accepting)."""
from __future__ import annotations

from .conftest import CORRETOR_A, CORRETOR_B, GILSON, ORG, proposta


def _ficha(m, pid, user=GILSON):
    r = m.get(f"/{pid}", user)
    assert r.status_code == 200, r.text
    return r.json()["data"]


def _eventos(m, pid):
    return m.servico.carregar(ORG, pid).eventos


def test_proposta_sem_imovel_e_criada_e_registra_que_o_imovel_foi_pulado(mundo):
    pid = mundo.registrar(imovel_codigo=None)
    ev = _eventos(mundo, pid)[0]
    assert ev.tipo == "proposta_registrada" and ev.data["imovel_codigo"] is None and ev.data["sem_imovel"] is True


def test_imovel_ausente_do_corpo_tambem_vale(mundo):
    corpo = {k: v for k, v in proposta().items() if k != "imovel_codigo"}
    r = mundo.post("", corpo, CORRETOR_A)
    assert r.status_code == 201, r.text


def test_com_imovel_continua_marcando_sem_imovel_falso(mundo):
    pid = mundo.registrar()
    assert _eventos(mundo, pid)[0].data["sem_imovel"] is False


def test_codigo_inexistente_continua_recusado(mundo):
    r = mundo.post("", proposta(imovel_codigo="NAO-EXISTE"), CORRETOR_A)
    assert r.status_code == 422 and r.json()["code"] == "imovel_nao_encontrado"


def test_ficha_lista_e_status_leem_o_caso_sem_imovel(mundo):
    pid = mundo.registrar(imovel_codigo=None)
    f = _ficha(mundo, pid)
    assert f["imovel"]["codigo"] is None and f["imovel"]["titulo"] == "Sem imóvel vinculado"
    assert mundo.get(f"/{pid}/status", CORRETOR_A).status_code == 200
    assert mundo.get("", GILSON).status_code == 200 and mundo.get("", CORRETOR_A).status_code == 200


def test_duas_vendas_sem_imovel_podem_ser_aceitas_ao_mesmo_tempo(mundo):
    a = mundo.registrar(imovel_codigo=None)
    b = mundo.registrar(CORRETOR_B, imovel_codigo=None)
    mundo.ok(a, "proposta_aceita", {})
    mundo.ok(b, "proposta_aceita", {})                                    # a null code is never "the same property"
    assert mundo.servico.carregar(ORG, a).estado == "em_andamento"       # b's accept did not retire a
    assert mundo.servico.carregar(ORG, b).estado == "em_andamento"


def test_aceitar_sem_imovel_nao_preterir_propostas_de_outros_imoveis(mundo):
    outra = mundo.registrar(imovel_codigo="AP002")
    sem = mundo.registrar(CORRETOR_B, imovel_codigo=None)
    mundo.ok(sem, "proposta_aceita", {})
    assert mundo.servico.carregar(ORG, outra).estado != "preterida"


def test_aviso_de_proposta_sem_imovel_fala_da_venda_sem_traco():
    from app.modules.processos.avisos import texto_do_aviso
    t = texto_do_aviso("proposta_registrada", codigo_imovel=None, etapa=None, link="https://x")
    assert "nesta venda" in t and " - " not in t
    assert "imóvel AP001" in texto_do_aviso("proposta_registrada", codigo_imovel="AP001", etapa=None, link="https://x")
    assert "desta venda" in texto_do_aviso("etapa_mudou", codigo_imovel=None, etapa="Contrato", link="https://x")


# ---------------------------------------------------------------- link later


def test_vincular_depois_registra_o_evento_e_a_ficha_mostra_o_imovel(mundo):
    pid = mundo.registrar(imovel_codigo=None)
    assert _ficha(mundo, pid)["pode"]["vincular_imovel"] is True
    mundo.ok(pid, "imovel_vinculado", {"imovel_codigo": "AP001"}, user=CORRETOR_A)          # the corretor of the sale may link it
    f = _ficha(mundo, pid)
    assert f["imovel"]["codigo"] == "AP001" and f["imovel"]["titulo"] == "AP001 - Apartamento 1" and f["pode"]["vincular_imovel"] is False
    assert [e.tipo for e in _eventos(mundo, pid)].count("imovel_vinculado") == 1


def test_vincular_imovel_inexistente_e_recusado(mundo):
    pid = mundo.registrar(imovel_codigo=None)
    r = mundo.comando(pid, "imovel_vinculado", {"imovel_codigo": "NAO-EXISTE"})
    assert r.status_code == 422 and r.json()["code"] == "imovel_nao_encontrado"


def test_vincular_quando_ja_tem_imovel_e_recusado(mundo):
    pid = mundo.registrar()
    r = mundo.comando(pid, "imovel_vinculado", {"imovel_codigo": "AP002"})
    assert r.status_code == 409 and r.json()["code"] == "imovel_ja_vinculado"


def test_vincular_exige_participante_ou_equipe(mundo):
    pid = mundo.registrar(imovel_codigo=None)
    assert mundo.comando(pid, "imovel_vinculado", {"imovel_codigo": "AP001"}, user=CORRETOR_B).status_code == 403


def test_vincular_imovel_ocupado_por_outra_venda_aceita_e_recusado_quando_este_caso_ja_ocupa(mundo):
    a = mundo.registrar()
    mundo.ok(a, "proposta_aceita", {})                                    # a holds AP001
    b = mundo.registrar(CORRETOR_B, imovel_codigo=None)
    mundo.ok(b, "proposta_aceita", {})                                    # b is accepted with no property
    r = mundo.comando(b, "imovel_vinculado", {"imovel_codigo": "AP001"})
    assert r.status_code == 409 and r.json()["code"] == "imovel_ja_com_proposta_aceita"
    assert mundo.servico.carregar(ORG, b).imovel_codigo is None
    mundo.ok(b, "imovel_vinculado", {"imovel_codigo": "AP002"})           # a free property links fine
    assert mundo.servico.carregar(ORG, b).imovel_codigo == "AP002"


def test_vincular_numa_proposta_ainda_aberta_nao_trava_e_a_guarda_vale_no_aceite(mundo):
    a = mundo.registrar()
    mundo.ok(a, "proposta_aceita", {})
    b = mundo.registrar(CORRETOR_B, imovel_codigo=None)
    mundo.ok(b, "imovel_vinculado", {"imovel_codigo": "AP001"})          # still a proposal: holds nothing, so it links
    r = mundo.comando(b, "proposta_aceita", {})
    assert r.status_code == 409 and r.json()["code"] == "imovel_ja_com_proposta_aceita"


def test_indice_reflete_o_imovel_vinculado_para_a_listagem_por_imovel(mundo):
    pid = mundo.registrar(imovel_codigo=None)
    assert mundo.repo.listar_indice(ORG, imovel_codigo="AP002") == []
    mundo.ok(pid, "imovel_vinculado", {"imovel_codigo": "AP002"})
    assert [r["processo_id"] for r in mundo.repo.listar_indice(ORG, imovel_codigo="AP002")] == [pid]


# ---------------------------------------------------------------- register the property by hand (the existing manual captação)

CADASTRO = {"titulo": "Casa da parceria", "valor_venda": 750000, "endereco": {"logradouro": "Rua A", "numero": "10", "bairro": "Centro", "cidade": "Santos", "uf": "SP"}}


def test_cadastrar_imovel_manual_devolve_a_linha_do_seletor_e_serve_para_a_proposta(mundo):
    r = mundo.post("/imoveis/manuais", CADASTRO, CORRETOR_A)
    assert r.status_code == 201, r.text
    novo = r.json()["data"]
    assert novo["codigo"].startswith("SW-") and novo["titulo"] == "Casa da parceria" and novo["valor_tabela_centavos"] == 75_000_000
    assert mundo.cadastro.chamadas[0]["usuario_id"] == CORRETOR_A                      # the captação records WHO registered it
    pid = mundo.registrar(imovel_codigo=novo["codigo"])                                 # and the proposal accepts the new code
    assert _ficha(mundo, pid)["imovel"]["codigo"] == novo["codigo"]
    assert novo["codigo"] in [i["codigo"] for i in mundo.get("/imoveis?q=parceria").json()["data"]]


def test_cadastrar_exige_titulo_endereco_e_valor(mundo):
    for faltando in ("titulo", "valor_venda", "endereco"):
        corpo = {k: v for k, v in CADASTRO.items() if k != faltando}
        assert mundo.post("/imoveis/manuais", corpo, CORRETOR_A).status_code == 422, faltando
    assert mundo.post("/imoveis/manuais", {**CADASTRO, "valor_venda": 0}, CORRETOR_A).status_code == 422
    assert mundo.cadastro.chamadas == []


def test_cadastrar_sem_credencial_e_401(mundo):
    assert mundo.post("/imoveis/manuais", CADASTRO, CORRETOR_A, token=None).status_code == 401
    assert mundo.post("/imoveis/manuais", CADASTRO, CORRETOR_A, assertion=None).status_code == 401
    assert mundo.cadastro.chamadas == []
