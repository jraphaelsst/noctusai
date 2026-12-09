"""rev7 L3 / L7 / L10: the list is a bounded read (a constant number of store/repo/cursor calls however many cases exist), it can return open
and closed cases together, and its search ignores case and accents.

"""
from __future__ import annotations

from collections import Counter
from urllib.parse import quote
from typing import Any

import pytest

from .conftest import CORRETOR_A, CORRETOR_B, GILSON, MARINA, ORG, Mundo, proposta

CONTRACT_OF = ("products/social-wiring/projects/processos-venda-REV6.md",)       # § rev7: L3, L7, L10


class Contando:
    """DI-seam proxy: forwards every call to the real object and counts it by name."""

    def __init__(self, alvo: Any, contagem: Counter, prefixo: str) -> None:
        self._alvo, self._contagem, self._prefixo = alvo, contagem, prefixo

    def __getattr__(self, nome: str) -> Any:
        attr = getattr(self._alvo, nome)
        if not callable(attr):
            return attr

        def chamado(*a: Any, **k: Any) -> Any:
            self._contagem[f"{self._prefixo}.{nome}"] += 1
            return attr(*a, **k)

        return chamado


def _contar(mundo: Mundo) -> Counter:
    c: Counter = Counter()
    mundo.servico.store = Contando(mundo.es, c, "store")
    mundo.servico.repo = Contando(mundo.repo, c, "repo")
    mundo.servico.cursor = Contando(mundo.cursor, c, "cursor")
    mundo.servico.identidade = Contando(mundo.identidade, c, "identidade")
    return c


def _povoar(mundo: Mundo, n: int, *, aceitos: int = 0) -> None:
    for i in range(n):
        pid = mundo.registrar(CORRETOR_A, imovel_codigo="AP001" if i % 2 else "AP002", comprador_nome=f"Comprador {i}")
        if i < aceitos:
            mundo.ok(pid, "proposta_recusada", {"motivo": "teste"})


def _chamadas_da_lista(mundo: Mundo, caminho: str = "", user: str = GILSON) -> tuple[int, Counter]:
    c = _contar(mundo)
    r = mundo.get(caminho, user)
    assert r.status_code == 200, r.text
    return len(r.json()["data"]), Counter(c)


@pytest.mark.parametrize("user", [GILSON, CORRETOR_A])
def test_l3_the_list_makes_a_constant_number_of_calls(user):
    pequeno, grande = Mundo(), Mundo()
    _povoar(pequeno, 3)
    _povoar(grande, 24)
    for m in (pequeno, grande):                      # a financeiro row on every case: the owner totals read them all
        for p in m.repo.listar_indice(ORG):
            m.repo.gravar_financeiro(ORG, p["processo_id"], {"comissao_venda_centavos": 1000}, esperado=0, por=GILSON)
    n1, c1 = _chamadas_da_lista(pequeno, "", user)
    n2, c2 = _chamadas_da_lista(grande, "", user)
    assert (n1, n2) == (3, 24)
    assert sum(c1.values()) == sum(c2.values()), (dict(c1), dict(c2))
    assert c2["store.load"] == 0 and c2["repo.ler_financeiro"] == 0 and c2["repo.ler_imovel"] == 0, dict(c2)
    assert sum(c2.values()) <= 13, dict(c2)       # 13: the open-cases read (X1) is one more bounded read, whatever the count


def test_l3_a_case_written_a_moment_ago_is_in_the_very_next_list():
    """Read-your-writes: the list reads the event log, never a projection that could lag behind."""
    m = Mundo()
    _povoar(m, 2)
    novo = m.registrar(CORRETOR_A, imovel_codigo="AP002", comprador_nome="Recem Chegado")
    assert novo in [i["processo_id"] for i in m.get("").json()["data"]]


def test_l3_the_supabase_repo_reads_many_streams_in_batches_not_one_by_one():
    from app.modules.processos.repo import LOTE, SupabaseProcessoRepo

    chamadas: list[tuple[str, dict]] = []

    class Rpc:
        def __init__(self, nome, params):
            chamadas.append((nome, params))

        def execute(self):
            ids = chamadas[-1][1]["p_ids"]
            return type("R", (), {"data": {i: {"version": 1, "events": [{
                "global_position": 1, "event_id": "e", "org_id": ORG, "stream_type": "processo_venda", "stream_id": i, "version": 1,
                "event_type": "proposta_registrada", "schema_version": 1, "data": {}, "metadata": {}, "occurred_at": "2026-12-07T10:00:00+00:00",
                "recorded_at": "2026-12-07T10:00:00+00:00", "tx_id": 1}]} for i in ids}})()

    class Client:
        def rpc(self, nome, params):
            return Rpc(nome, params)

    ids = [f"00000000-0000-4000-8000-{n:012d}" for n in range(LOTE + 1)]
    out = SupabaseProcessoRepo(Client()).carregar_streams(ORG, ids)
    assert len(out) == LOTE + 1 and [n for n, _ in chamadas] == ["processo_load_many"] * 2           # 101 cases = 2 trips
    assert all(p["p_org"] == ORG and p["p_stream_type"] == "processo_venda" for _, p in chamadas)


def test_l3_the_migration_function_is_org_checked_capped_and_closed_to_the_public():
    from pathlib import Path

    from noctusai_lib.testing.migrations import migration_sql

    sql = migration_sql(Path(__file__).resolve().parents[3], "processo_rev7_lista")
    codigo = "\n".join(l for l in sql.splitlines() if not l.strip().startswith("--"))
    assert "s.org_id = p_org" in codigo and "p_ids[1:200]" in codigo and "SECURITY DEFINER" in codigo
    assert "REVOKE ALL ON FUNCTION social_wiring.processo_load_many(UUID, TEXT, UUID[]) FROM PUBLIC, anon, authenticated" in codigo
    assert "TO service_role" in codigo and "lock_timeout" in codigo


def test_l15_the_sql_projection_and_its_python_twin_name_the_same_terminal_events():
    import re
    from pathlib import Path

    from noctusai_lib.testing.migrations import migration_sql

    from app.modules.processos import catalog, projecoes

    sql = migration_sql(Path(__file__).resolve().parents[3], "processo_rev7_lista")
    na_funcao = re.search(r"terminal = CASE WHEN \$3 = ANY \(ARRAY\[([^\]]*)\]", sql).group(1)
    assert set(re.findall(r"'(\w+)'", na_funcao)) == set(projecoes._TERMINAIS)
    backfill = sql.split("-- Backfill")[1]
    assert set(re.findall(r"'(\w+)'", backfill.split("AND e.event_type IN")[1].split("ORDER")[0])) == set(projecoes._TERMINAIS) | {"processo_reaberto"}
    assert len(projecoes._TERMINAIS) == len(catalog.ESTADOS_TERMINAIS)       # one end event per terminal state


@pytest.mark.parametrize("fim,corpo", [("proposta_recusada", {"motivo": "x"}), ("proposta_desistida", {"motivo": "x"}), ("processo_cancelado", None)])
def test_l15_every_end_state_is_terminal_in_the_index_and_reopen_clears_it(fim, corpo):
    m = Mundo()
    if corpo is None:
        pid, corpo = m.processo_em_andamento(), {"motivo": "x"}
    else:
        pid = m.registrar(CORRETOR_A)
    m.ok(pid, fim, corpo)
    flag = lambda: next(r["terminal"] for r in m.repo.listar_indice(ORG) if r["processo_id"] == pid)   # noqa: E731
    assert flag() is True and m.servico.carregar(ORG, pid).terminal
    if fim != "proposta_recusada":
        m.ok(pid, "processo_reaberto", {"motivo": "voltou"}) if fim == "processo_cancelado" else None
    assert flag() == m.servico.carregar(ORG, pid).terminal                     # the index never drifts from the fold


def test_l7_open_and_closed_cases_come_back_together():
    m = Mundo()
    aberto = m.registrar(CORRETOR_A, imovel_codigo="AP001")
    fechado = m.registrar(CORRETOR_A, imovel_codigo="AP002")
    m.ok(fechado, "proposta_recusada", {"motivo": "Valor baixo"})
    ids = lambda q: {i["processo_id"] for i in m.get(q).json()["data"]}       # noqa: E731
    assert ids("") == {aberto} and ids("?situacao=abertos") == {aberto}
    assert ids("?situacao=encerrados") == {fechado} == ids("?etapa=encerrado")
    assert ids("?situacao=todos") == {aberto, fechado}
    r = m.get("?situacao=todos").json()
    assert r["total"] == 2 and r["meta"]["contadores"]["encerrados"] == 1
    assert m.get("?situacao=qualquer").status_code == 422 or m.get("?situacao=qualquer").json()["code"] == "filtro_invalido"
    # the corretor sees only his own, still together
    assert {i["processo_id"] for i in m.get("?situacao=todos", CORRETOR_A).json()["data"]} == {aberto, fechado}
    assert {i["processo_id"] for i in m.get("?situacao=todos", CORRETOR_B).json()["data"]} == set()


def test_l10_search_ignores_case_and_accents():
    m = Mundo()
    pid = m.registrar(CORRETOR_A, comprador_nome="José D'Ávila")
    m.registrar(CORRETOR_A, imovel_codigo="AP002", comprador_nome="Outra Pessoa")
    achou = lambda q, user=GILSON: [i["processo_id"] for i in m.get("?q=" + quote(q), user).json()["data"]]   # noqa: E731
    assert achou("jose d") == [pid] and achou("JOSÉ") == [pid] and achou("avila") == [pid] and achou("ÁVILA") == [pid]
    assert achou("jose d", CORRETOR_A) == []            # the corretor's search never reads the buyer's name (allow-list unchanged)
    assert achou("apartamento") != []                       # the property title still matches
    assert achou("nada disso") == []


# ---- rev8: the owner's list carries each deal's own commission (no one read per sale), owner only

def test_the_owner_list_carries_each_commission_null_until_launched_and_nobody_else_sees_it():
    m = Mundo()
    _povoar(m, 3)
    ids = [p["processo_id"] for p in m.repo.listar_indice(ORG)]
    lancado, sem = ids[0], ids[1]
    m.repo.gravar_financeiro(ORG, lancado, {"comissao_venda_centavos": 1000, "comissao_financiamento_centavos": 500}, esperado=0, por=GILSON)
    itens = {i["processo_id"]: i for i in m.get("?situacao=todos", GILSON).json()["data"]}
    assert itens[lancado]["comissao_total_centavos"] == 1500
    assert all("comissao_total_centavos" in i for i in itens.values())
    assert itens[sem]["comissao_total_centavos"] is None and itens[ids[2]]["comissao_total_centavos"] is None
    for quem in (CORRETOR_A, MARINA):
        for i in m.get("?situacao=todos", quem).json()["data"]:
            assert "comissao_total_centavos" not in i, quem


def test_an_accepted_sale_does_not_stay_late_for_the_old_proposal_deadline():
    """Found by the campo de provas (journey 16): the proposal's own next action ("Avaliar proposta", due the day after it came in) was
    never cleared by the ACCEPTANCE, so every accepted sale counted as late in the list's late counter and filter once that day had passed,
    for the rest of its life, while its own row said it was on time. The counter and the filter read `acoes_do_caso`; the row, `item_staff`."""
    from datetime import datetime, timedelta, timezone

    relogio = {"agora": datetime(2026, 12, 7, 15, 0, tzinfo=timezone.utc)}
    m = Mundo(clock=lambda: relogio["agora"])
    pid = m.registrar(imovel_codigo="AP001")
    relogio["agora"] += timedelta(days=3)                       # past the proposal's "Avaliar proposta" day
    assert pid in [i["processo_id"] for i in m.get("?filtro=atrasados").json()["data"]], "a proposal nobody evaluated IS late"
    m.ok(pid, "proposta_aceita", {})
    lista = m.get("?filtro=atrasados").json()
    item = [i for i in m.get("").json()["data"] if i["processo_id"] == pid][0]
    assert item["prazo_situacao"] != "atrasado"
    assert pid not in [i["processo_id"] for i in lista["data"]], "accepted: the old proposal deadline no longer makes it late"
    assert lista["meta"]["contadores"]["atrasados"] == lista["total"] == 0


def test_an_old_open_overdue_case_is_not_pushed_out_of_the_list_by_more_than_max_fold_newer_closed_ones():
    """X1: the staff list folded the MAX_FOLD most recently moved cases, closed ones included, so above that the OLDEST open (likeliest late)
    case dropped out of the list and of the late counter. The open set is now its own read (`repo.listar_indice_abertos`)."""
    from datetime import datetime, timedelta, timezone

    from app.modules.processos.service import MAX_FOLD

    relogio = {"agora": datetime(2026, 12, 1, 15, 0, tzinfo=timezone.utc)}
    m = Mundo(clock=lambda: relogio["agora"])
    velho = m.registrar(imovel_codigo="AP001")                  # old, open, its "Avaliar proposta" day passes
    relogio["agora"] += timedelta(days=5)
    for i in range(MAX_FOLD + 1):                               # more newer cases than one fold, all closed
        pid = m.registrar(imovel_codigo="AP002", comprador_nome=f"Comprador {i}")
        m.ok(pid, "proposta_recusada", {"motivo": "teste"})
    assert velho not in [r["processo_id"] for r in m.repo.listar_indice(ORG, limite=MAX_FOLD)], "the premise: the recent-200 read drops it"
    lista = m.get("?filtro=atrasados").json()
    assert [i["processo_id"] for i in lista["data"]] == [velho]
    assert lista["meta"]["contadores"]["atrasados"] == 1
    assert velho in [i["processo_id"] for i in m.get("").json()["data"]]
    rows, truncado = m.repo.listar_indice_abertos(ORG)
    assert [r["processo_id"] for r in rows] == [velho] and truncado is False
    assert m.repo.listar_indice_abertos(ORG, teto=0) == ([], True)


def test_the_supabase_open_index_read_filters_open_pages_and_flags_the_overflow():
    paginas: list[tuple[int, int]] = []
    filtros: list[tuple] = []
    linhas = [{"processo_id": f"00000000-0000-4000-8000-{n:012d}", "org_id": ORG} for n in range(7)]

    class Q:
        def select(self, *_): return self
        def eq(self, *a): filtros.append(a); return self
        def order(self, *_, **__): return self
        def range(self, a, b): paginas.append((a, b)); self.a, self.b = a, b; return self
        def execute(self): return type("R", (), {"data": linhas[self.a:self.b + 1]})()

    class Client:
        def table(self, _): return Q()

    from app.modules.processos.repo import SupabaseProcessoRepo
    rows, truncado = SupabaseProcessoRepo(Client()).listar_indice_abertos(ORG, teto=5)
    assert len(rows) == 5 and truncado is True and paginas == [(0, 999)]
    assert ("terminal", False) in filtros and ("arquivado", False) in filtros
