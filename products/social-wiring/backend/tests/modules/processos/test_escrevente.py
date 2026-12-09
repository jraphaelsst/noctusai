"""The clerk (escrevente) of a CASH sale: optional on the proposal, set or changed later by an immutable `escrevente_definido` event,
refused on a financed sale, and its options come from the catalog (the UI hardcodes none). Real service, router and domain."""
from __future__ import annotations

from .conftest import CORRETOR_A, GILSON, ORG, composicao_a_vista, composicao_financiada, proposta


def _ficha(m, pid, user=GILSON):
    return m.get(f"/{pid}", user).json()["data"]


def _tipos(m, pid):
    return [e.tipo for e in m.servico.carregar(ORG, pid).eventos]


def test_catalogo_serve_as_opcoes_do_escrevente():
    from app.modules.processos import catalog
    opcoes = catalog.catalogo(completo=False)["escreventes"]
    assert [(o["valor"], o["rotulo"]) for o in opcoes] == [
        ("dorival", "Dorival"), ("antonio", "Antônio"), ("do_cliente", "Escrevente do cliente"), ("outro", "Outro")]


def test_proposta_a_vista_sem_escrevente_salva_e_ficha_vem_vazia(mundo):
    pid = mundo.registrar(forma="a_vista", composicao=composicao_a_vista())
    f = _ficha(mundo, pid)
    assert f["escrevente"] is None and f["pode"]["definir_escrevente"] is True


def test_proposta_a_vista_com_escrevente_da_lista(mundo):
    pid = mundo.registrar(forma="a_vista", composicao=composicao_a_vista(), escrevente={"codigo": "dorival"})
    assert _ficha(mundo, pid)["escrevente"] == {"codigo": "dorival", "rotulo": "Dorival", "nome": None}


def test_proposta_a_vista_com_outro_guarda_o_nome_digitado(mundo):
    pid = mundo.registrar(forma="a_vista", composicao=composicao_a_vista(), escrevente={"codigo": "outro", "nome": "Fulana de Tal"})
    assert _ficha(mundo, pid)["escrevente"] == {"codigo": "outro", "rotulo": "Outro", "nome": "Fulana de Tal"}


def test_outro_sem_nome_e_nome_sem_outro_sao_recusados(mundo):
    base = dict(forma="a_vista", composicao=composicao_a_vista())
    r = mundo.post("", proposta(**base, escrevente={"codigo": "outro"}), CORRETOR_A)
    assert r.status_code == 422 and "nome do escrevente" in r.text
    r = mundo.post("", proposta(**base, escrevente={"codigo": "dorival", "nome": "Fulana"}), CORRETOR_A)
    assert r.status_code == 422
    r = mundo.post("", proposta(**base, escrevente={"codigo": "ninguem"}), CORRETOR_A)
    assert r.status_code == 422


def test_venda_financiada_recusa_o_escrevente_com_mensagem_clara(mundo):
    r = mundo.post("", proposta(escrevente={"codigo": "antonio"}), CORRETOR_A)          # `proposta()` defaults to financed
    assert r.status_code == 422
    assert "escrevente_so_a_vista" in r.text and "só vale para venda à vista" in r.text


def test_definir_depois_e_trocar_grava_eventos_e_nao_so_a_coluna(mundo):
    pid = mundo.registrar(forma="a_vista", composicao=composicao_a_vista())
    mundo.ok(pid, "escrevente_definido", {"codigo": "antonio"}, user=CORRETOR_A)          # the corretor of the sale may fill it in
    mundo.ok(pid, "escrevente_definido", {"codigo": "outro", "nome": "Beltrano"})
    assert _ficha(mundo, pid)["escrevente"]["nome"] == "Beltrano"
    assert _tipos(mundo, pid).count("escrevente_definido") == 2                          # immutable, intent-named history
    mundo.ok(pid, "escrevente_definido", {"codigo": None})
    assert _ficha(mundo, pid)["escrevente"] is None


def test_comando_em_venda_financiada_e_recusado_no_servidor(mundo):
    pid = mundo.registrar()
    r = mundo.comando(pid, "escrevente_definido", {"codigo": "dorival"})
    assert r.status_code == 422 and "escrevente_so_a_vista" in r.text
    assert _ficha(mundo, pid)["pode"]["definir_escrevente"] is False


def test_trocar_para_financiado_na_contraproposta_derruba_o_escrevente(mundo):
    pid = mundo.registrar(forma="a_vista", composicao=composicao_a_vista(), escrevente={"codigo": "dorival"})
    mundo.ok(pid, "proposta_avaliacao_iniciada")
    mundo.ok(pid, "contraproposta_do_vendedor_registrada", {"lado": "vendedor", "forma": "financiado", "composicao": composicao_financiada()})
    assert _ficha(mundo, pid)["escrevente"] is None
