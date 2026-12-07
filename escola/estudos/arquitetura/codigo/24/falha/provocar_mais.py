"""Mais três acidentes, nas etapas 4 e 5: E (serviço lento), F (a loja morre no meio), G (cancelar sem resposta)."""
import pathlib, sqlite3, sys, threading, time
from contextlib import closing

import httpx

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from lab import sistema


def comprar(s, sku, codigos):
    try:
        r = httpx.post(f"{s.url_loja}/pedidos", json={"cliente": "Ana", "sku": sku, "qtd": 1}, timeout=30)
        codigos.append(r.status_code)
    except httpx.TransportError:
        codigos.append("sem resposta")  # o comprador também fica no "não sei"


def saldo_direto(s):
    return s.estoque.get("/saldos/cafe").json()["disponivel"]


def status_gravados(s):
    """Lê o banco da loja: quando a loja morre, o comprador nem chega a saber o id do pedido."""
    with closing(sqlite3.connect(s.dados + "/loja.db")) as con:
        return [status for (status,) in con.execute("SELECT status FROM pedidos_pedidos")]


def ver(s, rotulo):
    print(f"  {rotulo:<46} pedidos={status_gravados(s)}  saldo do café={saldo_direto(s)}")


def reconciliar(s):
    s.estoque.post("/_laboratorio/atrasar/0")
    s.loja.post("/_laboratorio/reconciliar").raise_for_status()
    ver(s, "     ...depois de reconciliar")


for etapa in "45":
    print(f"\nETAPA {etapa}   (saldo inicial do café: 5)")

    with sistema(etapa) as s:
        antigo = s.comprar("caneca").json()["id"]
        s.estoque.post("/_laboratorio/atrasar/100")
        codigos = []
        compradores = [threading.Thread(target=comprar, args=(s, "caneca", codigos)) for _ in range(6)]
        for c in compradores:
            c.start()
        time.sleep(0.3)
        a = time.perf_counter()
        r = httpx.get(f"{s.url_loja}/pedidos/{antigo}", timeout=30)
        demora = time.perf_counter() - a
        for c in compradores:
            c.join()
        print(f"  E. estoque lento, 6 compradores: ver um pedido antigo levou {demora:.2f} s (HTTP {r.status_code})")
        print(f"     respostas aos compradores: {codigos}")

    with sistema(etapa) as s:
        s.estoque.post("/_laboratorio/atrasar/2")
        comprador = threading.Thread(target=comprar, args=(s, "cafe", []))
        comprador.start()
        limite = time.monotonic() + 5
        while saldo_direto(s) == 5:  # espera o estoque gravar a reserva; a resposta ainda está a caminho
            if time.monotonic() > limite:
                raise RuntimeError("a reserva não chegou ao estoque")
            time.sleep(0.01)
        s.matar_loja()
        comprador.join()
        s.ligar_loja()
        ver(s, "F. a loja morre depois de reservar 1")
        if etapa == "5":
            reconciliar(s)

    with sistema(etapa) as s:
        id = s.comprar().json()["id"]
        s.estoque.post("/_laboratorio/atrasar/2")
        r = s.loja.post(f"/pedidos/{id}/cancelar")
        ver(s, f"G. cancelar, 2 respostas perdidas (HTTP {r.status_code})")
        if etapa == "5":
            reconciliar(s)
