"""O estoque virou um programa separado, com banco próprio."""
import os, sqlite3, time
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, PositiveInt

ARQUIVO = os.environ["DADOS"] + "/estoque.db"
app = FastAPI()
lentas = 0  # só para o laboratório: quantas respostas devem atrasar DEPOIS de gravar


def conectar():
    return sqlite3.connect(ARQUIVO)


with conectar() as con:
    con.execute("CREATE TABLE saldos (sku TEXT PRIMARY KEY, saldo INT CHECK (saldo >= 0))")
    con.execute("INSERT INTO saldos VALUES ('cafe', 5), ('caneca', 10)")


class Item(BaseModel):
    sku: str
    qtd: PositiveInt


@app.get("/saldos/{sku}")
def saldo(sku: str):
    with conectar() as con:
        achado = con.execute("SELECT saldo FROM saldos WHERE sku = ?", (sku,)).fetchone()
    if achado is None:
        raise HTTPException(404)
    return {"disponivel": achado[0]}


@app.post("/reservas")
def reservar(i: Item):
    sql = "UPDATE saldos SET saldo = saldo - ? WHERE sku = ? AND saldo >= ?"
    with conectar() as con:
        mudou = con.execute(sql, (i.qtd, i.sku, i.qtd)).rowcount
    _atrasar()
    if not mudou:
        raise HTTPException(409)
    return {"ok": True}


@app.post("/devolucoes")
def devolver(i: Item):
    with conectar() as con:
        con.execute("UPDATE saldos SET saldo = saldo + ? WHERE sku = ?", (i.qtd, i.sku))
    _atrasar()
    return {"ok": True}


@app.post("/_laboratorio/atrasar/{n}")
def programar_atraso(n: int):
    global lentas
    lentas = n


def _atrasar():
    global lentas
    if lentas > 0:
        lentas -= 1
        time.sleep(1.5)  # maior que o prazo do cliente: a gravação já valeu, a resposta chega tarde
