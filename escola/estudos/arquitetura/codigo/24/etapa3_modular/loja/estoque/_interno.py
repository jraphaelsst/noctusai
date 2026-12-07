from loja.erros import Conflito


def preparar(con):
    con.execute("CREATE TABLE IF NOT EXISTS estoque_saldos (sku TEXT PRIMARY KEY, saldo INT CHECK (saldo >= 0))")
    con.execute("INSERT OR IGNORE INTO estoque_saldos VALUES ('cafe', 5), ('caneca', 10)")


def disponivel(con, sku):
    return con.execute("SELECT saldo FROM estoque_saldos WHERE sku = ?", (sku,)).fetchone()["saldo"]


def reservar(con, sku, qtd):
    sql = "UPDATE estoque_saldos SET saldo = saldo - ? WHERE sku = ? AND saldo >= ?"
    if con.execute(sql, (qtd, sku, qtd)).rowcount == 0:
        raise Conflito("sem estoque")


def devolver(con, sku, qtd):
    con.execute("UPDATE estoque_saldos SET saldo = saldo + ? WHERE sku = ?", (qtd, sku))
