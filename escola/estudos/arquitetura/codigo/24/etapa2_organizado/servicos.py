"""Toda a regra de negócio mora aqui."""
import uuid

import repositorio as repo
from banco import transacao


class NaoExiste(Exception): ...
class Conflito(Exception): ...


def calcular_total(preco_centavos, qtd):
    bruto = preco_centavos * qtd
    return bruto * 90 // 100 if qtd >= 3 else bruto


def ver_produto(sku):
    with transacao() as con:
        achado = repo.produto(con, sku)
    if achado is None:
        raise NaoExiste(sku)
    return dict(achado)


def criar_pedido(cliente, sku, qtd):
    with transacao() as con:
        produto = repo.produto(con, sku)
        if produto is None:
            raise NaoExiste(sku)
        if not repo.baixar(con, sku, qtd):
            raise Conflito("sem estoque")
        id, total = uuid.uuid4().hex, calcular_total(produto["preco_centavos"], qtd)
        repo.inserir_pedido(con, id, cliente, sku, qtd, total)
    return {"id": id, "total_centavos": total, "status": "confirmado"}


def ver_pedido(id):
    with transacao() as con:
        p = repo.pedido(con, id)
    if p is None:
        raise NaoExiste(id)
    return {"id": id, "total_centavos": p["total_centavos"], "status": p["status"]}


def cancelar_pedido(id):
    with transacao() as con:
        p = repo.pedido(con, id)
        if p is None:
            raise NaoExiste(id)
        if not repo.mudar_status(con, id, "confirmado", "cancelado"):
            raise Conflito("pedido não está confirmado")
        repo.repor(con, p["sku"], p["qtd"])
    return {"id": id, "total_centavos": p["total_centavos"], "status": "cancelado"}
