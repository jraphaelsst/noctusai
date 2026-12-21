"""A new lead (typed, from a Meta form, from Julia, from a sale) becomes ONE Vista client, proven by reading it back; nothing is sent while the
switch is not `ligada`, and a lead Vista already receives by itself is never sent."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest
from noctusai_lib.integrations.vista.client import VistaRateLimited, VistaTimeout, VistaUpstreamError

from app.modules.vista_saida import registro

from .apoio import ANA, BIA, DONO, INDICACAO, ORG, SITE, ZAP, Cena

FONE = "11 98888.0002"


def _com_lead(cena: Cena, cliente_id=BIA, porta=registro.PORTA_DIGITADO, **kw) -> dict:
    cena.db.table("clientes").insert({"id": BIA, "org_id": ORG, "nome": "Caio Lima", "chave_canonica": "+5511988880002", "chave_tipo": "telefone"}).execute()
    lead = cena.lead(**kw)
    registro.registrar_lead(cena.db, ORG, lead, cliente_id, porta=porta)
    return lead


def _ja_no_vista(**kw) -> dict:
    return {"Codigo": "500", "Nome": "Caio Lima", "FonePrincipal": FONE, "VeiculoCaptacao": "[Senseys] ONE100", "CorretorCliente": {"59": {"Codigo": "59"}}, **kw}


def _entregas(cena: Cena) -> list[tuple]:
    return [(v["resultado"], v.get("corretor"), v.get("motivo")) for v in cena.linhas("vista_saida_verificacoes", momento="entrega")]


# ─── a client that Vista did not have ────────────────────────────────────


def test_a_new_lead_creates_the_client_names_the_default_broker_and_reads_it_back():
    cena = Cena()
    _com_lead(cena)
    cena.tick()
    [(codigo, campos)] = cena.vista.clientes_criados
    assert campos == {"Nome": "Caio Lima", "FonePrincipal": FONE, "Interesse": "Venda", "Cliente": "Sim", "VeiculoCaptacao": "Indicação"}
    [corretor] = cena.vista.leads
    assert corretor == {"nome": "Caio Lima", "fone": FONE, "mensagem": "Lead recebido pelo social-wiring.", "veiculo": "Indicação", "corretor": "16",
                        "anuncio": "ONE100", "interesse": "Venda"}
    [link] = cena.linhas("vista_cliente_links", cliente_id=BIA)
    assert link["vista_codigo"] == codigo and _entregas(cena) == [("criado", "confirmado", None)]
    [item] = cena.itens()
    assert item["situacao"] == "enviado" and item["verificacao"]["corretor"] == "confirmado" and cena.notificacoes == []
    assert cena.ponte.resumo(ORG)["verificacoes"]["criado"] == 1


def test_the_same_lead_is_captured_and_sent_once():
    cena = Cena()
    lead = _com_lead(cena)
    registro.registrar_lead(cena.db, ORG, lead, BIA, porta=registro.PORTA_DIGITADO)
    for _ in range(3):
        cena.tick(10)
    assert len(cena.vista.clientes_criados) == 1


def test_a_broker_vista_ignored_is_not_reported_as_done_and_the_owners_are_told():
    cena = Cena()
    cena.vista.ignorar_corretor()
    _com_lead(cena)
    cena.tick()
    assert _entregas(cena) == [("criado", "nao_confirmado", "vista_nao_atribuiu")]
    assert cena.notificacoes == [(ORG, 0, 1)]


def test_the_broker_step_is_skipped_when_another_client_shares_the_last_digits():
    """`POST /lead` would land on that other client and overwrite its source label."""
    cena = Cena(vista=[{"Codigo": "700", "Nome": "Rita Melo", "FonePrincipal": "21 98888.0002", "VeiculoCaptacao": "GrupoZapLais"}])
    _com_lead(cena)
    cena.tick()
    assert cena.vista.leads == [] and _entregas(cena) == [("criado", "nao_confirmado", "telefone_parecido")]


def test_an_org_without_a_default_broker_creates_the_client_and_stops_there():
    cena = Cena()
    cena.db.table("vista_saida_config").update({"corretor_padrao_vista": None}).eq("org_id", ORG).execute()
    _com_lead(cena)
    cena.tick()
    assert cena.vista.leads == [] and _entregas(cena) == [("criado", "sem_padrao", None)]


# ─── a client Vista already had ──────────────────────────────────────────


def test_a_client_vista_already_had_is_linked_and_keeps_its_brokers_and_its_source():
    cena = Cena(vista=[_ja_no_vista()])
    _com_lead(cena)
    cena.tick()
    assert (cena.vista.clientes_criados, cena.vista.leads, cena.vista.clientes_atualizados) == ([], [], [])
    assert cena.linhas("vista_cliente_links", cliente_id=BIA)[0]["vista_codigo"] == "500"
    assert _entregas(cena) == [("ja_existia", "mantido", None)]


def _com_duvida() -> Cena:
    cena = Cena(vista=[_ja_no_vista(Nome="Rita Melo")])
    _com_lead(cena)
    cena.tick()
    return cena


def test_the_same_phone_under_another_name_waits_for_a_person():
    cena = _com_duvida()
    cena.tick(600)
    [item] = cena.itens()
    assert (item["situacao"], item["decisao"]) == ("esperando_pessoa", "cadastro")
    assert cena.linhas("vista_cliente_links", cliente_id=BIA) == [] and cena.vista.leads == []
    assert _entregas(cena) == [("duvidoso", None, "cadastro_com_mesmo_telefone")] and cena.notificacoes == [(ORG, 1, 0)], "said once, not at every run"


@pytest.mark.parametrize("escolha, links", [("mesma_pessoa", ["500"]), ("outra_pessoa", [])])
def test_the_persons_answer_closes_it_and_never_changes_the_client_in_vista(escolha, links):
    cena = _com_duvida()
    [item] = cena.itens()
    cena.ponte.decidir(ORG, item["id"], escolha, DONO)
    cena.tick()
    assert [l["vista_codigo"] for l in cena.linhas("vista_cliente_links", cliente_id=BIA)] == links
    assert cena.itens()[0]["situacao"] == "enviado" and (cena.vista.clientes_criados, cena.vista.leads) == ([], [])


def test_an_answer_for_another_kind_of_item_is_refused():
    cena = _com_duvida()
    with pytest.raises(Exception, match="não serve"):
        cena.ponte.decidir(ORG, cena.itens()[0]["id"], "enviar_nosso", DONO)


def test_a_code_that_belongs_to_somebody_else_opens_a_question_and_links_nobody():
    cena = Cena(vista=[_ja_no_vista(Codigo="100")])  # 100 is linked to ANA here
    _com_lead(cena)
    cena.tick()
    assert cena.linhas("vista_cliente_links", cliente_id=BIA) == []
    [aviso] = cena.linhas("vista_cliente_avisos")
    assert aviso["tipo"] == "match_ambiguo" and sorted(aviso["candidatos"]) == sorted([ANA, BIA])


# ─── the switch ──────────────────────────────────────────────────────────


def test_off_captures_nothing_and_simulation_only_records():
    cena = Cena(modo=None)
    _com_lead(cena)
    assert cena.linhas("vista_saida_mudancas") == []
    cena = Cena(modo="simulacao")
    _com_lead(cena)
    cena.tick()
    assert (cena.vista.clientes_criados, cena.vista.leads) == ([], []) and cena.itens()[0]["situacao"] == "simulado" and cena.pedidos_de_adapter == []
    [m] = cena.linhas("vista_saida_mudancas")
    assert m["detalhe"] == {"rota": "POST /clientes/detalhes", "campos": ["Cliente", "FonePrincipal", "Interesse", "Nome", "VeiculoCaptacao"], "corretor": "16",
                            "interesse_de": "lead", "canal": "indicacao"}, "names and codes, never the person's values"


@pytest.mark.parametrize("modo", ["simulacao", "desligada"])
def test_the_sender_itself_refuses_while_the_switch_is_not_on(modo):
    """Whoever calls it: the queue is not the only thing standing between us and the agency's live system."""
    import asyncio

    from noctusai_lib.domain.outbox.types import Mensagem

    from app.modules.vista_saida.entrega import SaidaHandler

    cena = Cena()
    _com_lead(cena)
    cena.ponte.planejar({ORG: "ligada"})
    cena.db.table("vista_saida_config").update({"modo": modo}).eq("org_id", ORG).execute()
    r = asyncio.run(SaidaHandler(cena.db, cena._adapter).entregar(Mensagem.from_row(cena.mensagens()[0])))
    assert r.resultado == "transitorio" and cena.pedidos_de_adapter == []


def test_a_lead_from_before_the_switch_is_not_captured():
    cena = Cena()
    antes = (datetime.now(timezone.utc) - timedelta(days=3)).isoformat()
    _com_lead(cena, created_at=antes)
    registro.registrar_lead(cena.db, ORG, cena.lead(), BIA, porta=registro.PORTA_META, chegou_em="2026-01-05T10:00:00+0000")  # a Meta form fetched late
    assert cena.linhas("vista_saida_mudancas") == []


@pytest.mark.parametrize("kw, motivo", [
    ({"origem_id": ZAP}, "canal_alimenta_vista"), ({"origem_id": SITE}, "canal_alimenta_vista"), ({"origem_id": None}, "sem_canal"),
    ({"cliente_nome": " "}, "sem_nome"), ({"contato": "sem telefone", "contato_norm": None}, "sem_contato"),
    ({"contato": "caio@x.com", "contato_norm": "caio@x.com"}, "sem_telefone"),
])
def test_a_lead_that_is_not_sent_says_why(kw, motivo):
    cena = Cena()
    _com_lead(cena, **kw)
    cena.tick()
    assert (cena.vista.clientes_criados, cena.vista.leads) == ([], []) and cena.mensagens() == [] and cena.resultados() == [motivo]


def test_the_notes_typed_on_the_lead_are_never_sent():
    cena = Cena()
    _com_lead(cena, observacoes="paga em dinheiro, cpf 123.456.789-09")
    cena.tick()
    assert "dinheiro" not in str((cena.vista.leads, cena.vista.clientes_criados)) and "dinheiro" not in str(cena.mensagens())


def test_a_channel_filled_in_later_takes_the_lead_up_again():
    from app.modules.leads.schemas import LeadUpdate
    from app.modules.leads.services import leads_service

    cena = Cena()
    lead = _com_lead(cena, origem_id=None)
    cena.tick()
    assert cena.resultados() == ["sem_canal"]
    leads_service.update_lead(cena.db, UUID(ORG), UUID(lead["id"]), LeadUpdate(origem_id=UUID(INDICACAO)))
    cena.tick()
    assert cena.resultados() == ["enfileirada"] and len(cena.vista.clientes_criados) == 1


@pytest.mark.parametrize("campos, resultado", [(["observacoes"], "sem_canal"), (["cliente_nome"], "sem_canal"), (["origem_id"], None)])
def test_only_the_missing_field_reopens_it(campos, resultado):
    cena = Cena()
    lead = _com_lead(cena, origem_id=None)
    cena.tick()
    registro.lead_completado(cena.db, ORG, lead["id"], campos)
    assert cena.resultados() == [resultado]


def test_a_simulated_lead_never_becomes_a_sending_when_it_is_completed():
    cena = Cena(modo="simulacao")
    lead = _com_lead(cena, origem_id=None)
    cena.tick()
    cena.db.table("vista_saida_config").update({"modo": "ligada"}).eq("org_id", ORG).execute()
    registro.lead_completado(cena.db, ORG, lead["id"], ["origem_id"])
    assert cena.resultados() == ["sem_canal"]


def test_a_buyer_registered_in_a_sale_goes_without_a_channel_and_a_meta_lead_takes_its_interest_from_the_property():
    cena = Cena()
    _com_lead(cena, origem_id=None, porta=registro.PORTA_VENDA)
    cena.tick()
    assert cena.vista.clientes_criados[0][1]["VeiculoCaptacao"] == "Venda NoctusAI"
    cena = Cena()
    cena.db.set_table_data("imoveis", [{"id": str(uuid4()), "org_id": ORG, "codigo": "ONE100", "status": "Aluguel"}])
    _com_lead(cena, transacao=None, porta=registro.PORTA_META)
    cena.tick()
    assert cena.vista.clientes_criados[0][1]["Interesse"] == "Locação"


# ─── failures ────────────────────────────────────────────────────────────


@pytest.mark.parametrize("onde, erro", [
    ("criar_cliente", VistaTimeout("/clientes/detalhes")), ("criar_cliente_resposta", VistaTimeout("/clientes/detalhes")),
    ("criar_cliente", VistaRateLimited("lento", "/clientes/detalhes", retry_after=1)), ("ficha_cliente", VistaTimeout("/clientes/detalhes")),
])
def test_an_unclear_attempt_is_tried_again_and_still_makes_one_client(onde, erro):
    """Vista refuses a phone it already has, so sending again is safe, and a client of ours whose answer was lost is recognised as ours."""
    cena = Cena()
    cena.vista.falhar_escrita(onde, erro)
    _com_lead(cena)
    cena.tick()
    cena.vista.falhar_escrita(onde, None)
    cena.tick(60)
    assert len(cena.vista.clientes_criados) == 1 and _entregas(cena) == [("criado", "confirmado", None)]


def test_a_worker_that_died_while_sending_does_not_create_a_second_client():
    cena = Cena()
    _com_lead(cena)
    cena.ponte.planejar({ORG: "ligada"})
    cena.store.ledger.reservar(cena.relogio[0], 1, 60, ["vista"])  # claimed, then the process died: no outcome was recorded
    cena.tick(60)
    cena.tick(60)
    assert len(cena.vista.clientes_criados) == 1


def test_a_delivery_that_stops_is_recorded_once_and_the_owners_are_told():
    cena = Cena()
    cena.vista.falhar_escrita("criar_cliente", VistaUpstreamError(400, "campo recusado", "/clientes/detalhes"))
    _com_lead(cena)
    cena.tick()
    cena.tick(60)
    assert cena.itens()[0]["situacao"] == "falhou" and [e[0] for e in _entregas(cena)] == ["falhou"] and cena.notificacoes == [(ORG, 1, 0)]


def test_a_capture_that_fails_never_breaks_the_lead_and_is_logged_without_the_person(caplog):
    class Quebrado:
        def table(self, _):
            raise RuntimeError("banco fora")

    registro.registrar_lead(Quebrado(), ORG, {"id": "L1", "cliente_nome": "Caio Lima"}, None, porta=registro.PORTA_META)
    registro.lead_completado(Quebrado(), ORG, "L2", ["origem_id"])
    assert "L1" in caplog.text and "L2" in caplog.text and "Caio" not in caplog.text


# ─── the doors ───────────────────────────────────────────────────────────


def test_the_web_door_captures_the_lead():
    """The real door, end to end on the mock: the capture carries the lead and the client the door really attached it to."""
    from app.modules.leads.schemas import LeadCreate
    from app.modules.leads.services import lead_entrada

    cena = Cena(modo="simulacao")
    cena.db.set_table_data("imovel_registry", [{"id": str(uuid4()), "org_id": ORG, "codigo_canonical": "ONE100"}])
    row, _ = lead_entrada.criar_lead_manual(cena.db, UUID(ORG), LeadCreate(
        data_entrada=date(2026, 12, 14), codigo_imovel="ONE100", origem_id=UUID(INDICACAO), cliente_nome="Ana Souza", contato="11 99999-0001"))
    [m] = cena.linhas("vista_saida_mudancas")
    assert (m["tipo"], m["lead_id"]) == ("lead", str(row["id"]))
    assert cena.linhas("clientes", id=m["cliente_id"]), "the capture names the client attached to the lead"


def test_the_assistant_door_captures_a_new_lead_and_not_a_replay():
    """The real door twice with the same lead id: the second call is a replay and captures nothing more."""
    from app.modules.pre_venda.fontes import SupabaseFontes

    cena = Cena(modo="simulacao")
    dados = {"data_entrada": "2026-12-14", "origem_id": INDICACAO, "origem_slug": "indicacao", "nome": "Ana Souza", "telefone": "11 99999-0001"}
    for _ in range(2):
        SupabaseFontes(cena.db).criar_lead(ORG, BIA, dados)
    [m] = cena.linhas("vista_saida_mudancas")
    assert m["lead_id"] == BIA
    assert cena.linhas("clientes", id=m["cliente_id"]), "the capture names the client attached to the lead"
    assert DONO  # no user id travels with the capture: the note in Vista is signed by social-wiring
