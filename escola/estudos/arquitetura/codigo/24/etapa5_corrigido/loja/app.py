"""Montagem: cria as tabelas de cada módulo e liga as rotas HTTP às interfaces públicas."""
from fastapi import FastAPI, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, PositiveInt

from loja import catalogo, estoque, pedidos
from loja.banco import transacao
from loja.erros import Conflito, Indisponivel, NaoExiste

with transacao() as con:
    for modulo in (catalogo, estoque, pedidos):
        modulo.preparar(con)

app = FastAPI()


class NovoPedido(BaseModel):
    cliente: str
    sku: str
    qtd: PositiveInt


@app.exception_handler(NaoExiste)
def _404(req, erro):
    return JSONResponse({"erro": "não existe"}, 404)


@app.exception_handler(Conflito)
def _409(req, erro):
    return JSONResponse({"erro": str(erro)}, 409)


@app.exception_handler(Indisponivel)
def _503(req, erro):
    return JSONResponse({"erro": str(erro)}, 503)


@app.get("/produtos/{sku}")
def ver_produto(sku: str):
    with transacao() as con:
        produto = catalogo.produto(con, sku)
    try:
        return produto | {"disponivel": estoque.disponivel(sku)}
    except Indisponivel:
        return produto | {"disponivel": None}  # a vitrine continua no ar, sem o saldo


@app.post("/pedidos", status_code=201)
def criar(p: NovoPedido, resposta: Response):
    pedido = pedidos.criar(p.cliente, p.sku, p.qtd)
    if pedido["status"] == "pendente":
        resposta.status_code = 202  # "aceitei, ainda não sei o resultado"
    return pedido


@app.post("/_laboratorio/reconciliar")
def reconciliar():
    return {"retomados": pedidos.reconciliar()}


@app.get("/pedidos/{id}")
def ver(id: str):
    return pedidos.ver(id)


@app.post("/pedidos/{id}/cancelar")
def cancelar(id: str):
    return pedidos.cancelar(id)
