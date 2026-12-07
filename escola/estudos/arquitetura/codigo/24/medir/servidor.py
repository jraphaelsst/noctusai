"""Servidor mínimo para medir a chamada de rede: a mesma função de medir/chamada.py, atrás de HTTP."""
from fastapi import FastAPI

from funcao import saldo

app = FastAPI()


@app.get("/saldo/{n}")
async def um(n: int):
    return {"saldo": saldo(n)}


@app.get("/lote/{quantos}")
async def lote(quantos: int):
    return {"saldos": [saldo(n) for n in range(quantos)]}
