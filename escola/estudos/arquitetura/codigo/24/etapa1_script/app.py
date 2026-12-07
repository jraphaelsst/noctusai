"""Etapa 1: o script. Funciona, e tudo sabe de tudo."""
import os, sqlite3, uuid
from fastapi import FastAPI, HTTPException

app = FastAPI()
db = os.environ["DADOS"] + "/loja.db"
c = sqlite3.connect(db)
c.execute("create table produtos (sku text primary key, nome text, preco int, qtd int)")
c.execute("create table pedidos (id text, cliente text check(length(cliente) > 0), sku text, qtd int, total int, st int)")
c.execute("insert into produtos values ('cafe', 'Café 500 g', 3000, 5), ('caneca', 'Caneca', 4500, 10)")
c.commit()
c.close()


@app.get("/produtos/{sku}")
def p(sku):
    c = sqlite3.connect(db)
    r = c.execute("select * from produtos where sku = ?", (sku,)).fetchone()
    c.close()
    if not r:
        raise HTTPException(404)
    return {"sku": r[0], "nome": r[1], "preco_centavos": r[2], "disponivel": r[3]}


@app.post("/pedidos", status_code=201)
def novo(d: dict):
    c = sqlite3.connect(db)
    try:
        r = c.execute("select * from produtos where sku = ?", (d["sku"],)).fetchone()
        if not r:
            raise HTTPException(404)
        t = r[2] * d["qtd"]
        if d["qtd"] >= 3:
            t = t * 90 // 100  # desconto que o Beto pediu
        n = c.execute("update produtos set qtd = qtd - ? where sku = ? and qtd >= ?", (d["qtd"], d["sku"], d["qtd"]))
        if n.rowcount == 0:
            raise HTTPException(409, "sem estoque")
        i = uuid.uuid4().hex
        c.execute("insert into pedidos values (?, ?, ?, ?, ?, 1)", (i, d["cliente"], d["sku"], d["qtd"], t))
        c.commit()
        return {"id": i, "total_centavos": t, "status": "confirmado"}
    finally:
        c.close()


@app.get("/pedidos/{i}")
def ver(i):
    c = sqlite3.connect(db)
    r = c.execute("select * from pedidos where id = ?", (i,)).fetchone()
    c.close()
    if not r:
        raise HTTPException(404)
    return {"id": r[0], "total_centavos": r[4], "status": "confirmado" if r[5] == 1 else "cancelado"}


@app.post("/pedidos/{i}/cancelar")
def canc(i):
    c = sqlite3.connect(db)
    try:
        r = c.execute("select * from pedidos where id = ?", (i,)).fetchone()
        if not r:
            raise HTTPException(404)
        n = c.execute("update pedidos set st = 2 where id = ? and st = 1", (i,))
        if n.rowcount == 0:
            raise HTTPException(409)
        c.execute("update produtos set qtd = qtd + ? where sku = ?", (r[3], r[2]))
        c.commit()
        return {"id": i, "total_centavos": r[4], "status": "cancelado"}
    finally:
        c.close()
