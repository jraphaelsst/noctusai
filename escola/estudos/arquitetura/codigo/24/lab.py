"""Sobe os programas de uma etapa em portas livres, com banco novo, e derruba no fim."""
import os, pathlib, socket, subprocess, sys, tempfile, time
from contextlib import contextmanager

import httpx

AQUI = pathlib.Path(__file__).parent
ETAPAS = {
    "1": ("etapa1_script", "app:app", False),
    "2": ("etapa2_organizado", "app:app", False),
    "3": ("etapa3_modular", "loja.app:app", False),
    "4": ("etapa4_servico", "loja.app:app", True),
    "5": ("etapa5_corrigido", "loja.app:app", True),
}


def porta_livre():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def subir(pasta, alvo, ambiente):
    porta = porta_livre()
    comando = [sys.executable, "-m", "uvicorn", alvo, "--port", str(porta), "--log-level", "critical"]
    processo = subprocess.Popen(comando, cwd=AQUI / pasta, env=os.environ | ambiente)
    url = f"http://127.0.0.1:{porta}"
    for _ in range(200):
        if processo.poll() is not None:
            raise RuntimeError(f"{alvo} morreu ao subir")
        try:
            httpx.get(url + "/openapi.json")
            return processo, url
        except httpx.TransportError:
            time.sleep(0.05)
    processo.kill()
    raise RuntimeError(f"{alvo} não subiu")


class Sistema:
    def __init__(self, etapa):
        self.pasta, self.alvo, self.distribuido = ETAPAS[etapa]
        self.processos = []

    def ligar(self, dados):
        self.dados = dados
        ambiente = {"DADOS": dados, "PYTHONDONTWRITEBYTECODE": "1"}
        if self.distribuido:
            self.p_estoque, url = subir(self.pasta, "servico_estoque.app:app", ambiente)
            self.processos.append(self.p_estoque)
            ambiente["URL_ESTOQUE"] = url
            self.estoque = httpx.Client(base_url=url, timeout=10)
        self.ambiente = ambiente
        self.ligar_loja()

    def ligar_loja(self):
        self.p_loja, self.url_loja = subir(self.pasta, self.alvo, self.ambiente)
        self.processos.append(self.p_loja)
        self.loja = httpx.Client(base_url=self.url_loja, timeout=10)

    def matar_loja(self):
        self.p_loja.kill()
        self.p_loja.wait()

    def desligar(self):
        for p in self.processos:
            p.terminate()
            p.wait()

    # atalhos
    def comprar(self, sku="cafe", qtd=1, cliente="Ana"):
        return self.loja.post("/pedidos", json={"cliente": cliente, "sku": sku, "qtd": qtd})

    def saldo(self, sku="cafe"):
        return self.loja.get(f"/produtos/{sku}").json()["disponivel"]


@contextmanager
def sistema(etapa):
    with tempfile.TemporaryDirectory() as dados:
        s = Sistema(etapa)
        try:
            s.ligar(dados)
            yield s
        finally:
            s.desligar()
