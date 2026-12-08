"""Archiving a sale (`processo_arquivado` / `processo_desarquivado`, migration 409): the case leaves every list, counter, metric, search and
property check and frees its property, WITHOUT erasing anything; unarchiving brings it back. Owner only, from any state, nobody is told.
"""
from __future__ import annotations

import pytest

from noctusai_lib.domain.event_store import NewEvent

from app.modules.processos import projecoes
from app.modules.processos.service import STREAM

from .conftest import CORRETOR_A, CORRETOR_B, GILSON, JOSI, MARINA, ORG, Mundo

MOTIVO = {"motivo": "Venda de teste, nunca existiu"}


def ids_da_lista(m: Mundo, user: str = GILSON, query: str = "") -> list[str]:
    r = m.get(f"/?filtro=todos&situacao=todos{query}", user)
    assert r.status_code == 200, r.text
    return [x["processo_id"] for x in r.json()["data"]]


def arquivar(m: Mundo, pid: str, user: str = GILSON, corpo: dict | None = None):
    return m.comando(pid, "processo_arquivado", MOTIVO if corpo is None else corpo, user)


def test_archiving_takes_the_case_out_of_every_staff_and_broker_view_and_unarchiving_brings_it_back(mundo):
    a, b = mundo.registrar(CORRETOR_A), mundo.registrar(CORRETOR_A, imovel_codigo="AP002")
    assert set(ids_da_lista(mundo)) == {a, b} and set(ids_da_lista(mundo, CORRETOR_A)) == {a, b}
    ficha = mundo.ok(a, "processo_arquivado", MOTIVO)["ficha"]
    assert ficha["arquivado"] is True and ficha["estado"] == "recebida"                       # nothing erased: the state is what it was
    for user in (GILSON, MARINA, CORRETOR_A):
        assert ids_da_lista(mundo, user) == [b], user
    lista = mundo.get("/?filtro=todos&situacao=todos").json()
    assert lista["total"] == 1 and lista["meta"]["contadores"]["todos"] == 1
    assert ids_da_lista(mundo, query="&q=AP001") == [] and ids_da_lista(mundo, query="&q=AP002") == [b]       # search skips it too
    assert mundo.get("/metricas").json()["data"]["meta"]["casos_analisados"] == 1
    assert [r["processo_id"] for r in mundo.repo.listar_indice(ORG)] == [b]
    assert mundo.repo.ids_do_participante(ORG, CORRETOR_A) == [b]
    mundo.ok(a, "processo_desarquivado", {"motivo": "Era uma venda de verdade"})
    assert set(ids_da_lista(mundo)) == {a, b} and set(ids_da_lista(mundo, CORRETOR_A)) == {a, b}
    assert mundo.get(f"/{a}").json()["data"]["arquivado"] is False


def test_only_the_owner_can_archive_or_unarchive_and_a_reason_is_required(mundo):
    pid = mundo.registrar()
    for quem in (MARINA, JOSI, CORRETOR_A, CORRETOR_B):
        r = arquivar(mundo, pid, quem)
        assert r.status_code == 403, (quem, r.text)
    assert mundo.servico.carregar(ORG, pid).arquivado is False
    assert arquivar(mundo, pid, GILSON, {"motivo": "  "}).json()["code"] == "motivo_obrigatorio"
    assert arquivar(mundo, pid, GILSON, {}).status_code == 422
    mundo.ok(pid, "processo_arquivado", MOTIVO)
    assert mundo.comando(pid, "processo_desarquivado", {"motivo": "volta"}, MARINA).status_code == 404      # an admin cannot even see it: not found
    assert mundo.comando(pid, "processo_desarquivado", {"motivo": "volta"}, CORRETOR_A).status_code == 403
    assert mundo.comando(pid, "processo_desarquivado", {"motivo": "  "}, GILSON).json()["code"] == "motivo_obrigatorio"


@pytest.mark.parametrize("como", ["proposta", "em_andamento", "cancelada", "encerrada"])
def test_a_case_can_be_archived_from_any_state_open_or_ended(mundo, como):
    from .jornada import Jornada

    pid = mundo.registrar()
    if como == "em_andamento":
        mundo.ok(pid, "proposta_aceita", {})
    elif como == "cancelada":
        mundo.ok(pid, "proposta_aceita", {})
        mundo.ok(pid, "processo_cancelado", {"motivo": "Comprador sem credito"})
    elif como == "encerrada":
        mundo.ok(pid, "proposta_aceita", {})
        Jornada(mundo, pid).ate_encerrar()
    antes = mundo.servico.carregar(ORG, pid).estado
    mundo.ok(pid, "processo_arquivado", MOTIVO)
    p = mundo.servico.carregar(ORG, pid)
    assert p.arquivado and p.estado == antes
    assert ids_da_lista(mundo) == []
    mundo.ok(pid, "processo_desarquivado", {"motivo": "Voltou"})
    assert mundo.servico.carregar(ORG, pid).estado == antes and ids_da_lista(mundo) == [pid]


def test_archiving_notifies_nobody_and_silences_what_was_still_waiting_to_go_out(mundo):
    pid = mundo.registrar()
    mundo.avisos.repo.registrar_envio({"org_id": ORG, "processo_id": pid, "chave": "etapa_mudou", "destinatario_user_id": CORRETOR_A, "event_id": "e-antigo",
                                       "canal": "whatsapp", "codigo_imovel": "AP001", "etapa": "X", "status": "pendente"})
    antes = len(mundo.repo.listar_envios(ORG))
    mundo.ok(pid, "processo_arquivado", MOTIVO)
    assert len(mundo.repo.listar_envios(ORG)) == antes                                          # no new notice row at all
    assert [e["status"] for e in mundo.repo.listar_envios(ORG, pid) if e["event_id"] == "e-antigo"] == ["silenciado"]
    assert mundo.repo.listar_pendentes(10) == []
    mundo.ok(pid, "processo_desarquivado", {"motivo": "Voltou"})
    assert len(mundo.repo.listar_envios(ORG)) == antes


def test_an_archived_case_takes_no_command_but_the_unarchive_and_stays_readable_only_for_the_owner(mundo):
    pid = mundo.registrar(CORRETOR_A)
    mundo.ok(pid, "processo_arquivado", MOTIVO)
    versao = mundo.servico.carregar(ORG, pid).versao
    for evento, corpo in (("proposta_avaliacao_iniciada", {}), ("comentario_adicionado", {"texto": "oi"}), ("processo_arquivado", MOTIVO),
                          ("processo_cancelado", {"motivo": "x"}), ("proposta_aceita", {})):
        r = mundo.comando(pid, evento, corpo)
        assert r.status_code == 409 and r.json()["code"] == "processo_arquivado", (evento, r.text)
    assert mundo.servico.carregar(ORG, pid).versao == versao                                         # the refusals wrote nothing
    # the owner opens it by its URL, read-only
    assert mundo.get(f"/{pid}").status_code == 200 and mundo.get(f"/{pid}/status").status_code == 200
    assert mundo.get(f"/{pid}/historico").status_code == 200 and mundo.get(f"/{pid}/financeiro").status_code == 200
    assert mundo.get(f"/{pid}").json()["data"]["passos_possiveis"] == []                         # no step offered on an archived case
    assert mundo.chamar("PUT", f"/{pid}/financeiro", GILSON, {"expected_version": 0, "comissao_venda_centavos": 1}).json()["code"] == "processo_arquivado"
    # everyone else: the case does not exist for them (no existence oracle for the broker)
    assert mundo.get(f"/{pid}", MARINA).status_code == 404 and mundo.get(f"/{pid}/status", MARINA).status_code == 404
    assert mundo.get(f"/{pid}/status", CORRETOR_A).status_code == 403 and mundo.get(f"/{pid}/status", CORRETOR_B).status_code == 403
    assert mundo.get(f"/{pid}/status", CORRETOR_A).json()["code"] == "sem_acesso"


def test_archiving_is_idempotent_and_a_second_archive_is_refused(mundo):
    pid = mundo.registrar()
    v = mundo.servico.carregar(ORG, pid).versao
    r1 = mundo.post(f"/{pid}/comandos/processo_arquivado", {**MOTIVO, "expected_version": v}, chave="5e0b3c2e-6b0a-4c8e-9a52-3a5d4c1f9e11")
    r2 = mundo.post(f"/{pid}/comandos/processo_arquivado", {**MOTIVO, "expected_version": v}, chave="5e0b3c2e-6b0a-4c8e-9a52-3a5d4c1f9e11")
    assert r1.status_code == 200 and r2.status_code == 200
    assert mundo.servico.carregar(ORG, pid).versao == v + 1


def test_archiving_frees_the_property_and_unarchiving_cannot_dodge_the_one_sale_per_property_index(mundo):
    a = mundo.registrar()
    mundo.ok(a, "proposta_aceita", {})
    mundo.ok(a, "processo_arquivado", MOTIVO)
    assert mundo.es.tables["processo_indice"][a]["ocupa_imovel"] is False
    b = mundo.registrar(CORRETOR_B)
    mundo.ok(b, "proposta_aceita", {})                                                           # the property is free: B holds it now
    r = mundo.comando(a, "processo_desarquivado", {"motivo": "Voltou"})
    assert r.status_code == 409 and r.json()["code"] == "imovel_ja_com_proposta_aceita"
    assert mundo.servico.carregar(ORG, a).arquivado is True                                      # still archived
    mundo.ok(b, "processo_cancelado", {"motivo": "Desistiu"})
    mundo.ok(a, "processo_desarquivado", {"motivo": "Voltou"})
    assert mundo.es.tables["processo_indice"][a]["ocupa_imovel"] is True                         # it held the property before: it holds it again
    c = mundo.registrar(CORRETOR_B)
    assert mundo.comando(c, "proposta_aceita", {}).json()["code"] == "imovel_ja_com_proposta_aceita"


def test_unarchiving_a_case_that_never_held_the_property_restores_no_hold(mundo):
    a = mundo.registrar()                                                                         # a proposal: holds nothing
    mundo.ok(a, "processo_arquivado", MOTIVO)
    b = mundo.registrar(CORRETOR_B)
    mundo.ok(b, "proposta_aceita", {})
    mundo.ok(a, "processo_desarquivado", {"motivo": "Voltou"})                                    # allowed even though B holds it: A held nothing
    assert mundo.es.tables["processo_indice"][a]["ocupa_imovel"] is False


def test_an_archived_competitor_is_not_retired_and_does_not_block_an_acceptance(mundo):
    a, b = mundo.registrar(), mundo.registrar(CORRETOR_B)
    mundo.ok(a, "processo_arquivado", MOTIVO)
    mundo.ok(b, "proposta_aceita", {})
    assert mundo.servico.carregar(ORG, a).estado == "recebida"                                     # not retired by B's acceptance


def test_a_closed_sale_that_is_archived_frees_its_property(mundo):
    from .jornada import Jornada

    a = mundo.registrar()
    mundo.ok(a, "proposta_aceita", {})
    Jornada(mundo, a).ate_encerrar()
    mundo.ok(a, "processo_arquivado", MOTIVO)
    novo = mundo.registrar(CORRETOR_B)
    assert mundo.ok(novo, "proposta_aceita", {})["ficha"]["estado"] == "em_andamento"


def test_the_python_projection_twin_gives_the_same_rows_from_the_events_alone(mundo):
    """A projection rebuild from the log must give the very rows the incremental run left (the real one runs the SQL twin in migration 409)."""
    a, b = mundo.registrar(), mundo.registrar(CORRETOR_B, imovel_codigo="AP002")
    mundo.ok(a, "proposta_aceita", {})
    mundo.ok(a, "processo_arquivado", MOTIVO)
    mundo.ok(b, "processo_arquivado", MOTIVO)
    mundo.ok(b, "processo_desarquivado", {"motivo": "Voltou"})
    mundo.ok(a, "processo_desarquivado", {"motivo": "Voltou"})
    mundo.ok(a, "processo_arquivado", MOTIVO)
    esperado = {k: dict(v) for k, v in mundo.es.tables["processo_indice"].items()}
    refeito: dict = {}
    eventos = [e for e in mundo.es._events if e.stream_type == STREAM]
    projecoes.apply_indice(eventos, refeito)
    assert refeito == esperado
    assert refeito[a]["arquivado"] is True and refeito[a]["ocupa_imovel"] is False and refeito[b]["arquivado"] is False


def test_while_archived_an_occupying_event_never_makes_the_case_hold_the_property_until_it_is_unarchived():
    from noctusai_lib.domain.event_store import StoredEvent

    def ev(n: int, tipo: str, data: dict | None = None) -> StoredEvent:
        return StoredEvent(event_id=f"e{n}", global_position=n, org_id=ORG, stream_type=STREAM, stream_id="p1", version=n, event_type=tipo,
                           schema_version=1, data=data or {}, metadata={}, occurred_at=f"2026-01-01T00:00:0{n}+00:00",
                           recorded_at=f"2026-01-01T00:00:0{n}+00:00", tx_id=n)

    tabela: dict = {}
    projecoes.apply_indice([ev(1, "proposta_registrada", {"imovel_codigo": "X1", "corretor_user_id": None}), ev(2, "processo_arquivado"),
                            ev(3, "proposta_aceita")], tabela)
    assert tabela["p1"]["arquivado"] and not tabela["p1"]["ocupa_imovel"]
    projecoes.apply_indice([ev(4, "processo_desarquivado")], tabela)
    assert not tabela["p1"]["arquivado"] and tabela["p1"]["ocupa_imovel"]
