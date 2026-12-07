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

