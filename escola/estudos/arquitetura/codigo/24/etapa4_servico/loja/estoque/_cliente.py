import os

import httpx

from loja.erros import Conflito, Indisponivel

http = httpx.Client(base_url=os.environ["URL_ESTOQUE"], timeout=0.5)


def _chamar(metodo, rota, corpo=None, tentativas=2):
    for _ in range(tentativas):
        try:
            r = http.request(metodo, rota, json=corpo)
        except httpx.TransportError:  # prazo estourado, conexão recusada: NÃO SABEMOS o que houve lá
            continue
        if r.status_code == 409:
            raise Conflito("sem estoque")
        if r.status_code < 500:
            return r.raise_for_status().json()
    raise Indisponivel("estoque não respondeu")


def preparar(con):
    """Nada a criar: a tabela agora é do serviço."""


def disponivel(sku):
    return _chamar("GET", f"/saldos/{sku}")["disponivel"]


def reservar(sku, qtd):
    _chamar("POST", "/reservas", {"sku": sku, "qtd": qtd})


def devolver(sku, qtd):
    _chamar("POST", "/devolucoes", {"sku": sku, "qtd": qtd})
