"""Os MESMOS testes para toda etapa. Só conhecem a API HTTP, nunca o código por dentro."""
import pathlib, sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from lab import ETAPAS, sistema


@pytest.fixture(params=sorted(ETAPAS), ids=lambda e: f"etapa{e}")
def s(request):
    with sistema(request.param) as ligado:
        yield ligado


def test_comprar_baixa_o_estoque(s):
    r = s.comprar(qtd=2)
    assert r.status_code == 201
    assert (r.json()["total_centavos"], r.json()["status"]) == (6000, "confirmado")
    assert s.saldo() == 3


def test_tres_ou_mais_ganham_dez_por_cento(s):
    assert s.comprar(qtd=3).json()["total_centavos"] == 8100


def test_nao_vende_o_que_nao_tem(s):
    assert s.comprar(qtd=6).status_code == 409
    assert s.saldo() == 5


def test_produto_que_nao_existe(s):
    assert s.comprar(sku="nada").status_code == 404
    assert s.loja.get("/produtos/nada").status_code == 404


def test_ver_pedido(s):
    criado = s.comprar().json()
    assert s.loja.get(f"/pedidos/{criado['id']}").json() == criado
    assert s.loja.get("/pedidos/nada").status_code == 404


def test_cancelar_devolve_uma_vez_so(s):
    id = s.comprar(qtd=2).json()["id"]
    r = s.loja.post(f"/pedidos/{id}/cancelar")
    assert (r.status_code, r.json()["status"]) == (200, "cancelado")
    assert s.saldo() == 5
    assert s.loja.post(f"/pedidos/{id}/cancelar").status_code == 409
    assert s.saldo() == 5
