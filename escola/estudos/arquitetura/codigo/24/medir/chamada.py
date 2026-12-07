"""Quanto custa perguntar o saldo: dentro do processo e pela rede (aqui, a rede local da própria máquina)."""
import pathlib, sys, time

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
import httpx
from funcao import saldo
from lab import subir


def medir(rotulo, f, vezes):
    f()  # aquecimento
    t = []
    for _ in range(vezes):
        a = time.perf_counter_ns()
        f()
        t.append(time.perf_counter_ns() - a)
    t.sort()
    p50, p99 = t[vezes // 2], t[vezes * 99 // 100]
    print(f"{rotulo:<46} p50 {p50 / 1000:>10.2f} µs   p99 {p99 / 1000:>10.2f} µs")
    return p50


processo, url = subir("medir", "servidor:app", {})
try:
    # A função é rápida demais para o relógio: mede 1000 de uma vez e divide.
    a = time.perf_counter_ns()
    for _ in range(1000):
        for _ in range(1000):
            saldo(7)
    local = (time.perf_counter_ns() - a) / 1_000_000
    print(f"{'chamada de função (inclui o laço)':<46} média {local / 1000:>8.3f} µs")

    cliente = httpx.Client(base_url=url)

    def cliente_novo():
        with httpx.Client(base_url=url) as c:
            c.get("/saldo/7")

    rede = medir("HTTP, conexão reaproveitada", lambda: cliente.get("/saldo/7"), 2000)
    medir("HTTP, um httpx.Client novo por chamada", cliente_novo, 100)
    print(f"\nrede ÷ função = {rede / local:,.0f} vezes\n")

    def cem():
        for n in range(100):
            cliente.get(f"/saldo/{n}")

    medir("100 saldos, 100 chamadas em fila", cem, 100)
    medir("100 saldos, 1 chamada em lote", lambda: cliente.get("/lote/100"), 100)
finally:
    processo.terminate()
    processo.wait()
