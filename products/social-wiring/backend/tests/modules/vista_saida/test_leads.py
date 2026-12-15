"""A lead typed by a person becomes a Vista client and the link is stored; a lead Vista already receives is never sent back."""
from __future__ import annotations

from datetime import date
from uuid import UUID

import pytest
from noctusai_lib.integrations.vista import FakeVistaAdapter
from noctusai_lib.integrations.vista.client import VistaRateLimited, VistaTimeout

from app.modules.vista_saida import registro

from .apoio import ANA, BIA, DONO, INDICACAO, ORG, SITE, ZAP, Cena


def _com_lead(cena: Cena, cliente_id=BIA, **kw) -> dict:
    cena.db.table("clientes").insert({"id": BIA, "org_id": ORG, "nome": "Caio Lima", "chave_canonica": "+5511988880002", "chave_tipo": "telefone"}).execute()
    lead = cena.lead(**kw)
    registro.registrar_lead_manual(cena.db, ORG, lead, cliente_id)
    return lead


def test_a_typed_lead_creates_the_client_in_vista_and_stores_the_link():
    cena = Cena()
    _com_lead(cena)
    cena.tick()
    [enviado] = cena.vista.leads
    assert enviado == {"nome": "Caio Lima", "fone": "(11) 98888-0002", "mensagem": "Lead cadastrado pela equipe no social-wiring.", "veiculo": "Indicação",
                       "anuncio": "ONE100", "interesse": "Venda"}
    [link] = cena.linhas("vista_cliente_links", cliente_id=BIA)
    assert link["vista_codigo"] and link["casado_por"] == "telefone"
    assert [e["tipo"] for e in cena.linhas("vista_saida_eventos")] == ["vinculo_criado"]


def test_the_same_lead_is_captured_and_sent_once():
    cena = Cena()
    _com_lead(cena)
    for _ in range(3):
        cena.tick(10)
    assert len(cena.vista.leads) == 1


def test_off_captures_nothing_and_simulation_only_records():
    cena = Cena(modo=None)
    _com_lead(cena)
    assert cena.linhas("vista_saida_mudancas") == []
    cena = Cena(modo="simulacao")
    _com_lead(cena)
    cena.tick()
    assert cena.vista.leads == [] and cena.itens()[0]["situacao"] == "simulado" and cena.pedidos_de_adapter == []


@pytest.mark.parametrize("kw, motivo", [
    ({"origem_id": ZAP}, "canal_alimenta_vista"), ({"origem_id": SITE}, "canal_alimenta_vista"), ({"origem_id": None}, "sem_canal"),
    ({"cliente_nome": " "}, "sem_nome"), ({"contato": "sem telefone", "contato_norm": None}, "sem_contato"),
])
def test_a_lead_that_is_not_sent_says_why(kw, motivo):
    cena = Cena()
    _com_lead(cena, **kw)
    cena.tick()
    assert cena.vista.leads == [] and cena.mensagens() == [] and cena.resultados() == [motivo]


def test_the_notes_typed_on_the_lead_are_never_sent():
    cena = Cena()
    _com_lead(cena, observacoes="paga em dinheiro, cpf 123.456.789-09")
    cena.tick()
    assert "dinheiro" not in str(cena.vista.leads) and "dinheiro" not in str(cena.mensagens())


def test_an_unknown_outcome_waits_for_a_person_because_a_second_lead_would_be_a_duplicate():
    cena = Cena()
    cena.vista.falhar_escrita("enviar_lead", VistaTimeout("/lead"))
    _com_lead(cena)
    cena.tick()
    cena.vista.falhar_escrita("enviar_lead", None)
    cena.tick(600)
    [item] = cena.itens()
    assert cena.vista.leads == [] and item["situacao"] == "falhou" and item["pode_duplicar"] is True


def test_a_worker_that_died_while_sending_never_sends_the_lead_again():
    cena = Cena()
    _com_lead(cena)
    cena.ponte.planejar({ORG: "ligada"})
    cena.store.ledger.reservar(cena.relogio[0], 1, 60, ["vista"])  # claimed, then the process died: no outcome was recorded
    cena.tick(60)
    assert cena.vista.leads == [] and cena.itens()[0]["situacao"] == "falhou"


def test_a_refused_attempt_is_tried_again():
    cena = Cena()
    cena.vista.falhar_escrita("enviar_lead", VistaRateLimited("lento", "/lead", retry_after=1))
    _com_lead(cena)
    cena.tick()
    cena.vista.falhar_escrita("enviar_lead", None)
    cena.tick(60)
    assert len(cena.vista.leads) == 1


def test_a_code_that_belongs_to_somebody_else_opens_a_question_and_links_nobody():
    class JaEhDaAna(FakeVistaAdapter):
        async def enviar_lead(self, lead):
            r = await super().enviar_lead(lead)
            return type(r)(**{**r.__dict__, "cliente_codigo": "100"})

    cena = Cena(adapter=JaEhDaAna())
    _com_lead(cena)
    cena.tick()
    assert cena.linhas("vista_cliente_links", cliente_id=BIA) == []
    [aviso] = cena.linhas("vista_cliente_avisos")
    assert aviso["tipo"] == "match_ambiguo" and sorted(aviso["candidatos"]) == sorted([ANA, BIA])


def test_a_capture_that_fails_never_breaks_the_lead_and_is_logged_without_the_person(caplog):
    class Quebrado:
        def table(self, _):
            raise RuntimeError("banco fora")

    registro.registrar_lead_manual(Quebrado(), ORG, {"id": "L1", "cliente_nome": "Caio Lima"}, None)
    assert "L1" in caplog.text and "Caio" not in caplog.text


# ─── the doors ───────────────────────────────────────────────────────────


def test_the_web_door_captures_the_lead(monkeypatch):
    from app.modules.leads.schemas import LeadCreate
    from app.modules.leads.services import lead_entrada
    from app.services import clientes_service

    cena = Cena(modo="simulacao")
    cena.db.set_table_data("imoveis", [{"id": ANA, "org_id": ORG, "codigo": "ONE100"}])
    monkeypatch.setattr(lead_entrada.atendimento_imoveis_service, "resolver_codigo_para_lead", lambda *a: "ONE100")
    monkeypatch.setattr(lead_entrada, "vincular_imovel_do_lead", lambda *a: {})
    monkeypatch.setattr(clientes_service, "attach_lead_now", lambda *a: ANA)
    row, _ = lead_entrada.criar_lead_manual(cena.db, UUID(ORG), LeadCreate(
        data_entrada=date(2026, 12, 14), codigo_imovel="ONE100", origem_id=UUID(INDICACAO), cliente_nome="Caio Lima", contato="11 98888-0002"))
    [m] = cena.linhas("vista_saida_mudancas")
    assert (m["tipo"], m["lead_id"], m["cliente_id"]) == ("lead", str(row["id"]), ANA)


def test_the_assistant_door_captures_a_new_lead_and_not_a_replay(monkeypatch):
    from app.modules.imovel_hub import atendimento_imoveis_service
    from app.modules.pre_venda.fontes import SupabaseFontes
    from app.services import clientes_service

    cena = Cena(modo="simulacao")
    monkeypatch.setattr(atendimento_imoveis_service, "vincular_lead_seguro", lambda *a, **k: None)
    monkeypatch.setattr(clientes_service, "attach_lead_now", lambda *a: ANA)
    dados = {"data_entrada": "2026-12-14", "origem_id": INDICACAO, "origem_slug": "indicacao", "nome": "Caio Lima", "telefone": "11 98888-0002"}
    for _ in range(2):
        SupabaseFontes(cena.db).criar_lead(ORG, BIA, dados)
    [m] = cena.linhas("vista_saida_mudancas")
    assert (m["lead_id"], m["cliente_id"]) == (BIA, ANA)
    assert DONO  # no user id travels with the capture: the note in Vista is signed by social-wiring
