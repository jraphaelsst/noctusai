"""Só HTTP: traduz pedido da rede em chamada, e erro em código de status."""
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel, PositiveInt

import banco, servicos

banco.preparar()
app = FastAPI()


class NovoPedido(BaseModel):
    cliente: str
    sku: str
    qtd: PositiveInt


@app.exception_handler(servicos.NaoExiste)
def _404(req, erro):
    return JSONResponse({"erro": "não existe"}, 404)


@app.exception_handler(servicos.Conflito)
def _409(req, erro):
    return JSONResponse({"erro": str(erro)}, 409)


@app.get("/produtos/{sku}")
def ver_produto(sku: str):
    return servicos.ver_produto(sku)


@app.post("/pedidos", status_code=201)
def criar(p: NovoPedido):
    return servicos.criar_pedido(p.cliente, p.sku, p.qtd)


@app.get("/pedidos/{id}")
def ver(id: str):
    return servicos.ver_pedido(id)


@app.post("/pedidos/{id}/cancelar")
def cancelar(id: str):
    return servicos.cancelar_pedido(id)
