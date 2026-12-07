"""Estoque com pedidos idempotentes: a mesma chave, repetida, tem um efeito só."""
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
    con.execute("""CREATE TABLE reservas (pedido_id TEXT PRIMARY KEY, sku TEXT, qtd INT,
                   situacao TEXT CHECK (situacao IN ('reservada', 'recusada', 'devolvida')))""")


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


@app.put("/reservas/{pedido_id}")
def reservar(pedido_id: str, i: Item):
    situacao = _reservar_uma_vez(pedido_id, i)
    _atrasar()
    if situacao != "reservada":
        raise HTTPException(409)
    return {"situacao": situacao}


def _reservar_uma_vez(pedido_id, i):
    with conectar() as con:
        con.execute("BEGIN IMMEDIATE")  # um por vez: duas tentativas iguais não passam juntas
        antes = con.execute("SELECT sku, qtd, situacao FROM reservas WHERE pedido_id = ?", (pedido_id,)).fetchone()
        if antes:
            if antes[:2] != (i.sku, i.qtd):
                raise HTTPException(422, "mesma chave, conteúdo diferente")
            return antes[2]  # já decidi este pedido: repito a resposta, sem repetir o efeito
        sql = "UPDATE saldos SET saldo = saldo - ? WHERE sku = ? AND saldo >= ?"
        mudou = con.execute(sql, (i.qtd, i.sku, i.qtd)).rowcount
        situacao = "reservada" if mudou else "recusada"
        con.execute("INSERT INTO reservas VALUES (?, ?, ?, ?)", (pedido_id, i.sku, i.qtd, situacao))
        return situacao


@app.delete("/reservas/{pedido_id}")
def devolver(pedido_id: str):
    with conectar() as con:
        con.execute("BEGIN IMMEDIATE")
        sql = "UPDATE reservas SET situacao = 'devolvida' WHERE pedido_id = ? AND situacao = 'reservada' RETURNING sku, qtd"
        for sku, qtd in con.execute(sql, (pedido_id,)).fetchall():
            con.execute("UPDATE saldos SET saldo = saldo + ? WHERE sku = ?", (qtd, sku))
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
