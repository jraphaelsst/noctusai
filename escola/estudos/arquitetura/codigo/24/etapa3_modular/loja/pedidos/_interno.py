import uuid

from loja import catalogo, estoque
from loja.banco import transacao
from loja.erros import Conflito, NaoExiste


def preparar(con):
    con.execute("""CREATE TABLE IF NOT EXISTS pedidos_pedidos (id TEXT PRIMARY KEY, cliente TEXT CHECK (length(cliente) > 0),
                   sku TEXT, qtd INT, total_centavos INT, status TEXT)""")


def _total(preco_centavos, qtd):
    bruto = preco_centavos * qtd
    return bruto * 90 // 100 if qtd >= 3 else bruto


def _buscar(con, id):
    p = con.execute("SELECT * FROM pedidos_pedidos WHERE id = ?", (id,)).fetchone()
    if p is None:
        raise NaoExiste(id)
    return p


def _resumo(p, status=None):
    return {"id": p["id"], "total_centavos": p["total_centavos"], "status": status or p["status"]}


def criar(cliente, sku, qtd):
    id = uuid.uuid4().hex
    with transacao() as con:
        total = _total(catalogo.produto(con, sku)["preco_centavos"], qtd)
        estoque.reservar(con, sku, qtd)
        con.execute("INSERT INTO pedidos_pedidos VALUES (?, ?, ?, ?, ?, 'confirmado')", (id, cliente, sku, qtd, total))
    return {"id": id, "total_centavos": total, "status": "confirmado"}


def ver(id):
    with transacao() as con:
        return _resumo(_buscar(con, id))


def cancelar(id):
    with transacao() as con:
        p = _buscar(con, id)
        sql = "UPDATE pedidos_pedidos SET status = 'cancelado' WHERE id = ? AND status = 'confirmado'"
        if con.execute(sql, (id,)).rowcount == 0:
            raise Conflito("pedido não está confirmado")
        estoque.devolver(con, p["sku"], p["qtd"])
    return _resumo(p, "cancelado")
