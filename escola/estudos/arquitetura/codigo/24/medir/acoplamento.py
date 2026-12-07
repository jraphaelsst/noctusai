"""Conta os imports entre os módulos de uma pasta, lendo o código sem executar.

uso: python medir/acoplamento.py <pasta dos módulos> <nome do pacote>
ex.: python medir/acoplamento.py etapa3_modular/loja loja
"""
import ast, pathlib, sys
from collections import Counter

raiz, pacote = pathlib.Path(sys.argv[1]), sys.argv[2].split(".")
setas, internos = Counter(), 0
modulos = {p.name for p in raiz.iterdir() if (p / "__init__.py").exists()}

for arquivo in raiz.rglob("*.py"):
    caminho = arquivo.relative_to(raiz).parts
    if caminho[0] not in modulos:
        continue
    for no in ast.walk(ast.parse(arquivo.read_text())):
        if isinstance(no, ast.Import):
            nomes = [a.name for a in no.names]
        elif isinstance(no, ast.ImportFrom):
            base = [*pacote, *caminho[:-1]]
            base = base[: len(base) - (no.level - 1)] if no.level else []
            inicio = ".".join(base + ([no.module] if no.module else []))
            # "from pacote import modulo" traz o módulo no nome importado
            nomes = [f"{inicio}.{a.name}" for a in no.names] if inicio.split(".") == pacote else [inicio]
        else:
            continue
        for nome in nomes:
            partes = nome.split(".")
            if partes[: len(pacote)] != pacote or len(partes) <= len(pacote):
                continue
            destino = partes[len(pacote)]
            if destino in modulos and destino != caminho[0]:
                setas[caminho[0], destino] += 1
                internos += len(partes) > len(pacote) + 1

mutuos = sorted((a, b) for a, b in setas if a < b and (b, a) in setas)
print(f"módulos: {len(modulos)}   imports entre módulos: {sum(setas.values())}   pares ligados: {len(setas)}")
print(f"imports que entram num submódulo do outro: {internos}")
print(f"pares que dependem um do outro nos dois sentidos: {len(mutuos)}", *mutuos, sep="\n  ")
