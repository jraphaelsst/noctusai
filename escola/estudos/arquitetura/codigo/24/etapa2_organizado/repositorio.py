"""Todo o SQL mora aqui."""


def produto(con, sku):
    return con.execute("SELECT * FROM produtos WHERE sku = ?", (sku,)).fetchone()


def baixar(con, sku, qtd):
    sql = "UPDATE produtos SET disponivel = disponivel - ? WHERE sku = ? AND disponivel >= ?"
    return con.execute(sql, (qtd, sku, qtd)).rowcount == 1


def repor(con, sku, qtd):
    con.execute("UPDATE produtos SET disponivel = disponivel + ? WHERE sku = ?", (qtd, sku))


def inserir_pedido(con, *valores):
    con.execute("INSERT INTO pedidos VALUES (?, ?, ?, ?, ?, 'confirmado')", valores)


def pedido(con, id):
    return con.execute("SELECT * FROM pedidos WHERE id = ?", (id,)).fetchone()


def mudar_status(con, id, de, para):
    return con.execute("UPDATE pedidos SET status = ? WHERE id = ? AND status = ?", (para, id, de)).rowcount == 1
