import os, sqlite3
from contextlib import contextmanager

ARQUIVO = os.environ["DADOS"] + "/loja.db"


@contextmanager
def transacao():
    """Tudo o que acontece dentro do `with` vale junto, ou nada vale."""
    con = sqlite3.connect(ARQUIVO, isolation_level=None)
    con.row_factory = sqlite3.Row
    try:
        con.execute("BEGIN IMMEDIATE")
        yield con
        con.execute("COMMIT")
    except BaseException:
        if con.in_transaction:
            con.execute("ROLLBACK")
        raise
    finally:
        con.close()


def preparar():
    with transacao() as con:
        con.execute("CREATE TABLE produtos (sku TEXT PRIMARY KEY, nome TEXT, preco_centavos INT, disponivel INT)")
        con.execute("""CREATE TABLE pedidos (id TEXT PRIMARY KEY, cliente TEXT CHECK (length(cliente) > 0),
                       sku TEXT, qtd INT, total_centavos INT, status TEXT)""")
        con.execute("INSERT INTO produtos VALUES ('cafe','Café 500 g',3000,5), ('caneca','Caneca',4500,10)")
