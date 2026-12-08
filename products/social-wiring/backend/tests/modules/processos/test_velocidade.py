"""Speed by construction for the sales (processos) READS (skill noc-fast-responses): a read costs a FIXED number of database round trips,
however many cases exist, and the independent reads of one request run at the same time, so the wall time is the longest chain.

One call of a store / repo / people / cursor method is one PostgREST or RPC round trip (the Supabase implementations are one call per method; the
batch readers split at `repo.LOTE` ids). The service talks to the database only through those objects, so counting their calls counts the trips.
Budget (p95): reads 300 ms (`deploy/fleet/latency-budgets.json`); at ~25-50 ms a trip, a read may use at most 12 trips and its longest chain
at most 6 levels: `test_tempo_simulado_cabe_no_p95` measures that with a 40 ms trip."""
from __future__ import annotations

import time

import pytest

from .conftest import CORRETOR_A, GILSON, MARINA, Mundo

TETO_VIAGENS = 12
VIAGEM_S = 0.04
ORCAMENTO_S = 0.3


class Contador:
    """Wraps an object; every public method call is one counted round trip (optionally slowed to a realistic trip time)."""

    def __init__(self, alvo, marca, latencia=0.0):
        self._alvo, self._marca, self._latencia = alvo, marca, latencia

    def __getattr__(self, nome):
        v = getattr(self._alvo, nome)
        if not callable(v) or nome.startswith("_"):
            return v

        def contado(*a, **kw):
            self._marca.append(f"{type(self._alvo).__name__}.{nome}")
            if self._latencia:
                time.sleep(self._latencia)
            return v(*a, **kw)
        return contado


def instrumentar(m: Mundo, latencia: float = 0.0) -> list[str]:
    chamadas: list[str] = []
    s = m.servico
    s.store, s.repo, s.identidade, s.cursor = (Contador(o, chamadas, latencia) for o in (s.store, s.repo, s.identidade, s.cursor))
    return chamadas


def povoar(m: Mundo, n: int) -> str:
    """n open cases; returns the id of the last one, already accepted (so it has a buyer, a history and a responsible)."""
    ids = [m.registrar(CORRETOR_A) for _ in range(n)]
    m.aceitar(ids[-1])
    return ids[-1]


def medir(m: Mundo, chamadas: list[str], fn) -> int:
    chamadas.clear()
    r = fn()
    assert r.status_code == 200, r.text
    return len(chamadas)


def cenario(n: int) -> dict[str, int]:
    m = Mundo()
    pid = povoar(m, n)
    chamadas = instrumentar(m)
    leituras = {"lista_dono": lambda: m.get("", GILSON), "lista_staff": lambda: m.get("", MARINA), "lista_corretor": lambda: m.get("", CORRETOR_A),
                "ficha": lambda: m.get(f"/{pid}", MARINA), "status": lambda: m.get(f"/{pid}/status", MARINA),
                "historico": lambda: m.get(f"/{pid}/historico", MARINA)}
    return {nome: medir(m, chamadas, fn) for nome, fn in leituras.items()}


def test_cada_leitura_custa_um_numero_fixo_de_viagens_com_3_ou_40_casos():
    pouco, muito = cenario(3), cenario(40)
    assert pouco == muito, f"the number of trips must not grow with the cases: 3 -> {pouco}, 40 -> {muito}"
    for nome, n in muito.items():
        assert n <= TETO_VIAGENS, f"{nome}: {n} trips (ceiling {TETO_VIAGENS})"


def test_a_porta_nao_le_a_equipe_inteira_so_para_saber_quem_esta_ativo():
    """`_ativos` is memberships only (one read), not memberships + profiles."""
    m = Mundo()
    pid = povoar(m, 2)
    chamadas = instrumentar(m)
    assert m.get(f"/{pid}", MARINA).status_code == 200
    assert "FakeIdentidade.equipe" not in chamadas


@pytest.mark.parametrize("rota", ["lista", "ficha", "historico"])
def test_tempo_simulado_cabe_no_p95(rota):
    """With a 40 ms trip (the VPS to PostgREST), the read answers inside the 300 ms read budget: independent reads overlap."""
    m = Mundo()
    pid = povoar(m, 12)
    instrumentar(m, VIAGEM_S)
    caminho = {"lista": "", "ficha": f"/{pid}", "historico": f"/{pid}/historico"}[rota]
    inicio = time.perf_counter()
    r = m.get(caminho, MARINA)
    gasto = time.perf_counter() - inicio
    assert r.status_code == 200, r.text
    assert gasto < ORCAMENTO_S, f"{rota}: {gasto * 1000:.0f} ms with a 40 ms trip (budget {ORCAMENTO_S * 1000:.0f} ms)"
