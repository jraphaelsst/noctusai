"""The screen never offers a step the server will refuse for a reason it already knows: when another case holds the property, accepting a
proposal (and reopening a cancelled sale) comes back in `passos_possiveis` with `bloqueado` (a plain pt-BR sentence) and the holder's id so the
screen can link to it. The server still refuses; the button is only honest. At most ONE indexed read, only on the case page.
"""
from __future__ import annotations

from .conftest import CORRETOR_B, GILSON, ORG
from .jornada import Jornada

MOTIVO = {"motivo": "Venda de teste, nunca existiu"}
FRASE = "Este imóvel já tem outra venda em andamento. Cancele ou conclua essa antes de aceitar esta proposta."
FRASE_REABRIR = "Este imóvel já tem outra venda em andamento. Cancele ou conclua essa antes de reabrir esta venda."


def passo(m, pid: str, comando: str, user: str = GILSON, rota: str = ""):
    r = m.get(f"/{pid}{rota}", user)
    assert r.status_code == 200, r.text
    return next((p for p in r.json()["data"]["passos_possiveis"] if p["comando"] == comando), None)


def com_outra_aceita(m):
    """A holds the property; B is a proposal registered AFTER the accept (accepting retires the others that existed before)."""
    a = m.registrar()
    m.ok(a, "proposta_aceita", {})
    return a, m.registrar(CORRETOR_B)


def test_accepting_is_blocked_with_a_sentence_and_the_holders_id_while_another_case_holds_the_property(mundo):
    a, b = com_outra_aceita(mundo)
    p = passo(mundo, b, "proposta_aceita")
    assert p is not None and p["bloqueado"] == FRASE and p["bloqueado_por"] == {"processo_id": a}
    assert mundo.comando(b, "proposta_aceita", {}).json()["code"] == "imovel_ja_com_proposta_aceita"       # the server still refuses
    assert passo(mundo, b, "proposta_aceita", rota="/status")["bloqueado"] == FRASE                        # the status view says the same


def test_the_step_opens_on_the_next_read_when_the_property_frees_up(mundo):
    a, b = com_outra_aceita(mundo)
    mundo.ok(a, "processo_cancelado", {"motivo": "Comprador desistiu da compra"})
    p = passo(mundo, b, "proposta_aceita")
    assert p["bloqueado"] is None and "bloqueado_por" not in p


def test_reopening_a_cancelled_sale_is_blocked_while_another_holds_the_property(mundo):
    a = mundo.registrar()
    mundo.ok(a, "proposta_aceita", {})
    mundo.ok(a, "processo_cancelado", {"motivo": "Comprador sem credito"})
    assert passo(mundo, a, "processo_reaberto")["bloqueado"] is None                                       # free: honest
    b = mundo.registrar(CORRETOR_B)
    mundo.ok(b, "proposta_aceita", {})
    p = passo(mundo, a, "processo_reaberto")
    assert p["bloqueado"] == FRASE_REABRIR and p["bloqueado_por"] == {"processo_id": b}
    assert mundo.comando(a, "processo_reaberto", {"motivo": "Comprador voltou"}).json()["code"] == "imovel_ja_com_proposta_aceita"


def test_an_archived_case_never_blocks(mundo):
    a, b = com_outra_aceita(mundo)
    mundo.ok(a, "processo_arquivado", MOTIVO)
    p = passo(mundo, b, "proposta_aceita")
    assert p["bloqueado"] is None and "bloqueado_por" not in p


def test_a_closed_sale_still_blocks_and_another_property_does_not(mundo):
    a, b = com_outra_aceita(mundo)
    Jornada(mundo, a).ate_encerrar()
    assert passo(mundo, b, "proposta_aceita")["bloqueado_por"] == {"processo_id": a}
    c = mundo.registrar(CORRETOR_B, imovel_codigo="AP002")
    assert passo(mundo, c, "proposta_aceita")["bloqueado"] is None


def test_a_broker_never_learns_the_holder_and_the_step_is_not_theirs(mundo):
    a, b = com_outra_aceita(mundo)
    r = mundo.get(f"/{b}/status", CORRETOR_B)
    assert r.status_code == 200
    assert all(p["comando"] != "proposta_aceita" for p in r.json()["data"]["passos_possiveis"])
    assert a not in r.text                                                                                  # the holder's id is nowhere on the broker's page


def test_the_lookup_is_one_indexed_read_on_the_case_page_and_none_for_other_cases(mundo):
    a, b = com_outra_aceita(mundo)
    chamadas: list[str] = []
    original = mundo.repo.imovel_ocupado_por
    mundo.repo.imovel_ocupado_por = lambda *x, **k: (chamadas.append("x"), original(*x, **k))[1]     # a counter on the real read, not a stub of it
    mundo.get(f"/{b}")
    assert chamadas == ["x"]
    chamadas.clear()
    mundo.get(f"/{a}")                                                                                      # an accepted case offers neither step
    mundo.get("/?filtro=todos&situacao=todos")
    assert chamadas == []


def test_supabase_holder_lookup_is_one_org_and_property_scoped_read_of_the_flag_that_excludes_the_case_itself():
    from app.modules.processos.repo import SupabaseProcessoRepo

    from .test_seguranca import RecClient

    c = RecClient({"processo_indice": []})
    assert SupabaseProcessoRepo(c).imovel_ocupado_por(ORG, "AP001", exceto="p1") is None
    eqs = [a for a, _ in c.chamadas("processo_indice", "eq")]
    assert ("org_id", ORG) in eqs and ("imovel_codigo", "AP001") in eqs and ("ocupa_imovel", True) in eqs
    assert [a for a, _ in c.chamadas("processo_indice", "neq")] == [("processo_id", "p1")]
