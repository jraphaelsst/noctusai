"""The case body's four source reads (leads, the person, the origin labels, the property's captadores) are independent: one trip of wall time,
not four. A stub PostgREST chain whose every execution costs a fixed time proves it on the real `SupabaseFontes`."""
from __future__ import annotations

import time
from typing import Any

from app.modules.pre_venda.fontes import SupabaseFontes

ORG = "00000000-0000-4000-8000-0000000000a1"
VIAGEM_S = 0.05


class Cadeia:
    def __init__(self, banco: "Banco") -> None:
        self._banco = banco

    def __getattr__(self, _nome: str) -> Any:
        return lambda *a, **k: self

    def execute(self) -> Any:
        self._banco.execucoes += 1
        time.sleep(VIAGEM_S)
        return type("R", (), {"data": []})()


class Banco:
    def __init__(self) -> None:
        self.execucoes = 0

    def table(self, _nome: str) -> Cadeia:
        return Cadeia(self)


def test_a_ficha_le_as_quatro_fontes_ao_mesmo_tempo():
    banco = Banco()
    inicio = time.perf_counter()
    out = SupabaseFontes(banco).ficha(ORG, ["c1"], ["l1"], ["AP001"])
    gasto = time.perf_counter() - inicio
    assert banco.execucoes == 4 and set(out) == {"pessoas", "leads", "rotulos", "do_imovel"}
    assert gasto < VIAGEM_S * 2.5, f"{gasto * 1000:.0f} ms for 4 reads of {VIAGEM_S * 1000:.0f} ms: they ran one after the other"
