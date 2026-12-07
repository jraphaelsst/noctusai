import logging, uuid

from loja import catalogo, estoque
from loja.banco import transacao
from loja.erros import Conflito, Indisponivel, NaoExiste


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


def _resumo(p):
    return {"id": p["id"], "total_centavos": p["total_centavos"], "status": p["status"]}


def _passar(id, de, para):
    """Muda o status só se ele ainda for o esperado. Devolve True se mudou."""
    with transacao() as con:
        sql = "UPDATE pedidos_pedidos SET status = ? WHERE id = ? AND status = ?"
        return con.execute(sql, (para, id, de)).rowcount == 1


def criar(cliente, sku, qtd):
    id = uuid.uuid4().hex
    with transacao() as con:  # 1. anota a intenção ANTES de sair pela rede
        total = _total(catalogo.produto(con, sku)["preco_centavos"], qtd)
        con.execute("INSERT INTO pedidos_pedidos VALUES (?, ?, ?, ?, ?, 'pendente')", (id, cliente, sku, qtd, total))
    _tentar_confirmar(id, sku, qtd)
    pedido = ver(id)
    if pedido["status"] == "recusado":
        raise Conflito("sem estoque")
    return pedido


def _tentar_confirmar(id, sku, qtd):
    try:
        estoque.reservar(id, sku, qtd)  # 2. o id do pedido é a chave: repetir é seguro
    except Conflito:
        _passar(id, "pendente", "recusado")
    except Indisponivel:
        pass  # não sabemos se reservou: o pedido FICA pendente, e reconciliar() pergunta de novo
    else:
        _passar(id, "pendente", "confirmado")  # 3. anota o resultado


def reconciliar():
    """Retoma o que ficou sem resposta. Em produção, um agendador chama isto de tempos em tempos."""
    with transacao() as con:
        sql = "SELECT * FROM pedidos_pedidos WHERE status IN ('pendente', 'cancelando')"
        abertos = con.execute(sql).fetchall()
    retomados = 0
    for p in abertos:
        try:
            if p["status"] == "pendente":
                _tentar_confirmar(p["id"], p["sku"], p["qtd"])
            else:
                _tentar_devolver(p["id"])
            retomados += 1
        except Exception:  # um pedido com problema não pode impedir os outros
            logging.exception("reconciliar: pedido %s falhou", p["id"])
    return retomados


def ver(id):
    with transacao() as con:
        return _resumo(_buscar(con, id))


def cancelar(id):
    ver(id)  # 404 se não existe
    if not _passar(id, "confirmado", "cancelando"):
        raise Conflito("pedido não está confirmado")
    _tentar_devolver(id)
    return ver(id)


def _tentar_devolver(id):
    try:
        estoque.devolver(id)
    except Indisponivel:
        pass  # fica 'cancelando' até a próxima reconciliação
    else:
        _passar(id, "cancelando", "cancelado")
