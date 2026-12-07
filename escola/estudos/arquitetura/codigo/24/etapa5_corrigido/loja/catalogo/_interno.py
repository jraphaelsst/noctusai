from loja.erros import NaoExiste


def preparar(con):
    con.execute("CREATE TABLE IF NOT EXISTS catalogo_produtos (sku TEXT PRIMARY KEY, nome TEXT, preco_centavos INT)")
    con.execute("INSERT OR IGNORE INTO catalogo_produtos VALUES ('cafe','Café 500 g',3000), ('caneca','Caneca',4500)")


def produto(con, sku):
    achado = con.execute("SELECT * FROM catalogo_produtos WHERE sku = ?", (sku,)).fetchone()
    if achado is None:
        raise NaoExiste(sku)
    return dict(achado)
