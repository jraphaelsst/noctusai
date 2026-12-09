"""Speed by construction (skill noc-fast-responses): every endpoint costs a FIXED number of database round trips, however many cases exist.

One call of a store / repo / people / source method is one PostgREST or RPC round trip (the Supabase implementations are one call per method;
the two batch readers split at 100 ids, which the list page size of 30 never reaches). The service talks to the database only through those four
objects, so counting their calls counts the trips. Budgets (p95): reads 300 ms, writes 500 ms (`deploy/fleet/latency-budgets.json`); at ~25-50 ms
a trip, a read may use at most 10 trips and a write at most 16 -- the ceilings below; independent reads of one request run concurrently, so the wall time is the longest chain, which `test_tempo_simulado_cabe_no_p95` measures with a 40 ms trip. The count must be identical with 3 cases and with 80."""
from __future__ import annotations

import pytest

import time

from .conftest import BR_A, BR_B, COORD, DONO, GERENTE, Mundo

TETO_LEITURA = 10
TETO_ESCRITA = 16
VIAGEM_S = 0.04                    # a PostgREST trip from the VPS: 25-50 ms
ORCAMENTO_S = {"leitura": 0.3, "escrita": 0.5}


class Contador:
    """Wraps an object; every public method call is one counted round trip."""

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
    s.store, s.repo, s.identidade, s.fontes = (Contador(o, chamadas, latencia) for o in (s.store, s.repo, s.identidade, s.fontes))
    return chamadas


def povoar(m: Mundo, n: int) -> str:
    """n open cases in assorted situations; returns the id of one still `com_corretor`."""
    ids = [m.caso() for _ in range(n)]
    for i, cid in enumerate(ids):
        if i % 2 == 0:
            m.ate_corretor(cid, BR_A if i % 4 == 0 else BR_B)
    com = next(c for i, c in enumerate(ids) if i % 2 == 0)
    return com


def medir(m: Mundo, chamadas: list[str], fn) -> tuple[int, list[str]]:
    chamadas.clear()
    r = fn()
    assert r.status_code == 200, r.text
    return len(chamadas), list(chamadas)


def cenario(n: int) -> dict[str, int]:
    m = Mundo()
    com = povoar(m, n)
    chamadas = instrumentar(m)
    v = lambda c: m.servico.carregar("00000000-0000-4000-8000-0000000000a1", c).versao  # noqa: E731
    out: dict[str, int] = {}
    leituras = {"lista_tarefas": lambda: m.get("?aba=tarefas", DONO), "lista_todos": lambda: m.get("?aba=todos&limit=30", GERENTE),
                "lista_busca": lambda: m.get("?aba=todos&q=pessoa&corretor=" + BR_A, DONO), "caso": lambda: m.get(f"/{com}", GERENTE),
                "numeros": lambda: m.get("/numeros", DONO), "corretores": lambda: m.get("/corretores", COORD), "eu": lambda: m.get("/eu", COORD),
                "configuracao": lambda: m.get("/configuracao", DONO), "equipe": lambda: m.get("/equipe", DONO)}
    for nome, fn in leituras.items():
        out[nome], _ = medir(m, chamadas, fn)
    novo = m.caso()
    chamadas.clear()

    def cmd(nome, corpo, user, caso):
        enviado = {**corpo, "expected_version": v(caso)}                 # read the version BEFORE the measured request
        return lambda: m.chamar("POST", f"/{caso}/comandos/{nome}", user, enviado)

    escritas = [("designar", {"corretor_id": BR_A}, COORD, novo), ("marcar_visita", {"data": m.dia(2)}, GERENTE, novo), ("visita_resultado", {"aconteceu": True}, GERENTE, novo),
                ("continuar_conversa", {"proximo_passo": "x", "volta_em": m.dia(3)}, GERENTE, novo), ("marcar_sem_resposta", {}, GERENTE, novo),
                ("cliente_respondeu", {}, GERENTE, novo), ("tentar_depois", {"volta_em": m.dia(5)}, GERENTE, novo), ("anotar", {"texto": "x"}, COORD, novo),
                ("salvar_perfil", {"campos": {"regiao": "Centro"}}, GERENTE, novo), ("encerrar", {"motivo": "x"}, GERENTE, novo), ("reabrir", {}, GERENTE, novo),
                ("registrar_proposta", {"processo_id": "00000000-0000-4000-8000-0000000000c3", "forma_pagamento": "a_vista"}, GERENTE, novo)]
    for nome, corpo, user, caso in escritas:
        out[f"cmd_{nome}"], _ = medir(m, chamadas, cmd(nome, corpo, user, caso))
    return out


def test_viagens_ao_banco_nao_crescem_com_o_numero_de_casos():
    pequeno, grande = cenario(3), cenario(80)
    assert pequeno == grande, {k: (pequeno[k], grande[k]) for k in pequeno if pequeno[k] != grande[k]}


def test_cada_rota_cabe_no_orcamento_de_viagens():
    contagens = cenario(5)
    for nome, n in contagens.items():
        teto = TETO_ESCRITA if nome.startswith("cmd_") else TETO_LEITURA
        assert n <= teto, f"{nome}: {n} trips > {teto}"
    print("ROUND-TRIPS", contagens)                                    # the counts the delivery report quotes


@pytest.mark.parametrize("n", [80])
def test_a_lista_nao_le_um_caso_por_vez(n):
    m = Mundo()
    povoar(m, n)
    chamadas = instrumentar(m)
    _, quais = medir(m, chamadas, lambda: m.get("?aba=todos", DONO))
    assert not any(q.endswith(".load") for q in quais), quais          # a page is built from the projection rows, never from one event stream per case


def test_tempo_simulado_cabe_no_p95():
    """Every trip sleeps 40 ms: the request must still finish inside its p95 budget (the mechanism, not a wall-clock promise for the VPS)."""
    m = Mundo()
    com = povoar(m, 30)
    chamadas = instrumentar(m, VIAGEM_S)
    v = lambda c: m.servico.carregar("00000000-0000-4000-8000-0000000000a1", c).versao  # noqa: E731
    ritmos = {}
    for nome, fn in {"lista": lambda: m.get("?aba=todos", DONO), "caso": lambda: m.get(f"/{com}", GERENTE), "numeros": lambda: m.get("/numeros", DONO)}.items():
        t0 = time.perf_counter()
        medir(m, chamadas, fn)
        ritmos[nome] = ("leitura", time.perf_counter() - t0)
    for nome, corpo, user in (("marcar_visita", {"data": m.dia(2)}, GERENTE), ("anotar", {"texto": "x"}, COORD)):
        enviado = {**corpo, "expected_version": v(com)}
        t0 = time.perf_counter()
        medir(m, chamadas, lambda: m.chamar("POST", f"/{com}/comandos/{nome}", user, enviado))
        ritmos[nome] = ("escrita", time.perf_counter() - t0)
    print("SIMULATED-TIMES", {k: round(t, 3) for k, (_, t) in ritmos.items()})
    for nome, (classe, t) in ritmos.items():
        assert t <= ORCAMENTO_S[classe], f"{nome}: {t:.3f}s > {ORCAMENTO_S[classe]}s with {VIAGEM_S * 1000:.0f} ms per trip"
