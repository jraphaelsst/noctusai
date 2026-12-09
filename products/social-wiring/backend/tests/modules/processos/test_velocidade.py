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


# ---------------------------------------------------------------------------------------------------------------- writes (commands)

TETO_VIAGENS_ESCRITA = 30         # a command may use at most this many trips (the budget is 500 ms at ~25 ms a trip with the independent ones overlapping)
VIAGEM_ESCRITA_S = 0.025          # a warm PostgREST trip (the seed's own figure for `run_parallel`)
ORCAMENTO_ESCRITA_S = 0.5


def _comando(m: Mundo, pid: str, evento: str, corpo: dict | None = None):
    versao = m.servico.carregar("00000000-0000-4000-8000-0000000000a1", pid).versao
    return m.post(f"/{pid}/comandos/{evento}", {**(corpo or {}), "expected_version": versao})


def _preparar_aceite(m: Mundo, concorrentes: int = 0) -> str:
    pid = m.registrar(CORRETOR_A)
    for _ in range(concorrentes):
        m.registrar(CORRETOR_A)
    m.ok(pid, "proposta_avaliacao_iniciada")
    m.ok(pid, "proposta_avaliada")
    return pid


def _aceita(m: Mundo, pid: str):
    from .conftest import composicao_financiada
    return _comando(m, pid, "proposta_aceita", {"modalidade": "financiado", "composicao": composicao_financiada()})


def test_um_comando_custa_um_numero_fixo_de_viagens_com_poucos_ou_muitos_casos():
    contagens = []
    for n in (0, 12):
        m = Mundo()
        pid = _preparar_aceite(m, n)
        chamadas = instrumentar(m)
        assert _aceita(m, pid).status_code == 200
        contagens.append(len(chamadas))
    assert contagens[0] <= TETO_VIAGENS_ESCRITA, contagens
    # the competitors are read in ONE batch, so a dozen more open cases on the same property add no reads (only their own retirement writes)
    assert contagens[1] - contagens[0] <= 12 * 3, contagens


def test_aceitar_le_os_concorrentes_em_lote_nao_um_a_um():
    m = Mundo()
    pid = _preparar_aceite(m, 6)
    chamadas = instrumentar(m)
    assert _aceita(m, pid).status_code == 200
    assert chamadas.count("FakeProcessoRepo.carregar_streams") <= 3, chamadas


@pytest.mark.parametrize("evento", ["proposta_avaliada", "proposta_aceita"])
def test_tempo_simulado_de_um_comando_cabe_no_p95_de_escrita(evento):
    m = Mundo()
    pid = _preparar_aceite(m, 2)
    if evento == "proposta_avaliada":
        pid = m.registrar(CORRETOR_A)
        m.ok(pid, "proposta_avaliacao_iniciada")
    instrumentar(m, VIAGEM_ESCRITA_S)
    inicio = time.perf_counter()
    r = _comando(m, pid, evento) if evento == "proposta_avaliada" else _aceita(m, pid)
    gasto = time.perf_counter() - inicio
    assert r.status_code == 200, r.text
    assert gasto < ORCAMENTO_ESCRITA_S, f"{evento}: {gasto * 1000:.0f} ms at {VIAGEM_ESCRITA_S * 1000:.0f} ms a trip (budget {ORCAMENTO_ESCRITA_S * 1000:.0f} ms)"


class RepoComChaveQuebrada:
    """The repo with a dead idempotency table (everything else answers)."""

    def __init__(self, alvo):
        self._alvo = alvo

    def __getattr__(self, nome):
        if nome == "ler_idempotencia":
            def quebrado(*a, **k):
                raise RuntimeError("banco fora")
            return quebrado
        return getattr(self._alvo, nome)


def test_uma_leitura_da_chave_que_falha_nao_esconde_a_recusa_de_acesso():
    """The idempotency row is read together with the case, but its failure surfaces where it always did: AFTER the access checks."""
    m = Mundo()
    m.servico.repo = RepoComChaveQuebrada(m.servico.repo)
    r = m.post("/00000000-0000-4000-8000-00000000dead/comandos/proposta_avaliada", {"expected_version": 1})
    assert r.status_code == 404 and r.json()["code"] == "processo_nao_encontrado", r.text


def test_o_replay_devolve_a_resposta_guardada_sem_novo_efeito():
    m = Mundo()
    pid = m.registrar(CORRETOR_A)
    m.ok(pid, "proposta_avaliacao_iniciada")
    versao = m.servico.carregar("00000000-0000-4000-8000-0000000000a1", pid).versao
    corpo = {"expected_version": versao}
    primeira = m.post(f"/{pid}/comandos/proposta_avaliada", corpo, chave="5f0c2a52-8d0e-4d7b-9a53-0b6d9d1e7a11")
    chamadas = instrumentar(m)
    segunda = m.post(f"/{pid}/comandos/proposta_avaliada", corpo, chave="5f0c2a52-8d0e-4d7b-9a53-0b6d9d1e7a11")
    assert primeira.status_code == 200, primeira.text
    assert segunda.status_code == 200 and segunda.json() == primeira.json(), segunda.text
    assert "FakeEventStore.append" not in chamadas
