"""A client changed in social-wiring reaches Vista -- and everything that must NOT reach it does not."""
from __future__ import annotations

import logging
from datetime import datetime, timezone

import pytest
from noctusai_lib.integrations.vista import FakeVistaAdapter
from noctusai_lib.integrations.vista.client import VistaPermissionDenied, VistaRateLimited, VistaTimeout

from app.modules.leads.services import vista_clientes_sync as sync
from app.modules.vista_saida import registro

from .apoio import ANA, BIA, DONO, ORG, OUTRA, VISTA_ANA, Cena, sincronizar

# ─── the three states ────────────────────────────────────────────────────


def test_off_is_the_default_and_nothing_is_captured_queued_or_read():
    cena = Cena(modo=None)
    cena.mudar(profissao="Arquiteta")
    assert cena.tick() == {}
    assert cena.linhas("vista_saida_mudancas") == [] and cena.mensagens() == [] and cena.pedidos_de_adapter == []


def test_simulation_records_exactly_what_would_be_sent_and_never_touches_vista():
    cena = Cena(modo="simulacao")
    cena.mudar(profissao="Arquiteta", celular="+5511977770003")
    cena.tick()
    [item] = cena.itens()
    assert item["situacao"] == "simulado" and item["codigo_vista"] == "100"
    assert {c["campo"]: c["valor"] for c in item["campos"]} == {"profissao": "Arquiteta", "celular": "+5511977770003"}
    assert cena.mensagens()[0]["payload"]["campos"] == {"Profissao": "Arquiteta", "Celular": "(11) 97777-0003"}
    assert cena.pedidos_de_adapter == [] and cena.enviados == [] and cena.resultados() == ["simulada"]


def test_what_was_simulated_is_never_sent_when_the_sending_is_turned_on():
    cena = Cena(modo="simulacao")
    cena.mudar(profissao="Arquiteta")
    cena.tick()
    cena.mudar(profissao="Médica")  # captured in simulation, still open when the switch moves
    cena.ponte.mudar_modo(ORG, "ligada", DONO)
    cena.tick()
    cena.tick(60)
    assert cena.enviados == [] and [m["status"] for m in cena.mensagens()] == ["retido"]
    assert sorted(cena.resultados()) == ["envio_mudou", "simulada"]


def test_on_sends_the_changed_field_with_a_dated_note_and_keeps_the_teams_notes():
    cena = Cena()
    cena.mudar(profissao="Arquiteta")
    cena.tick()
    assert cena.enviados == [("100", {"Profissao": "Arquiteta"})]
    nota = cena.vista.clientes_atualizados[0][1]["Observacoes"]
    # the arrow is written as "->": Vista keeps its notes in Latin-1 (seed observacoes.texto_seguro_vista)
    assert "Cliente antiga" in nota and "Engenheira para Arquiteta" in nota and "social-wiring" in nota and f"{datetime.now():%d/%m/%y}" in nota
    assert cena.itens()[0]["situacao"] == "enviado"


def test_turning_it_off_holds_the_queue_and_on_again_releases_it():
    cena = Cena()
    cena.vista.falhar_escrita("get_cliente", VistaRateLimited("lento", "/clientes/detalhes", retry_after=1))
    cena.mudar(profissao="Arquiteta")
    cena.tick()
    cena.vista.falhar_escrita("get_cliente", None)
    cena.ponte.mudar_modo(ORG, "desligada", DONO)
    cena.tick(60)
    assert cena.enviados == [] and cena.itens()[0]["situacao"] == "parado"
    cena.ponte.mudar_modo(ORG, "ligada", DONO)
    cena.tick(60)
    assert cena.enviados == [("100", {"Profissao": "Arquiteta"})]


def test_the_switch_never_touches_the_imovel_switch_and_records_who_moved_it():
    cena = Cena(modo=None)
    cena.ponte.mudar_modo(ORG, "ligada", DONO)
    assert cena.linhas("vista_divergencias_config") == []  # the existing one is not created, not read, not turned on
    [e] = cena.linhas("vista_saida_eventos")
    assert (e["tipo"], e["modo_de"], e["modo_para"], e["ator_id"]) == ("modo_alterado", "desligada", "ligada", DONO)


def test_an_imovel_write_is_refused_by_this_queue():
    cena = Cena()
    m = cena.ponte.outbox.enfileirar(ORG, destino="vista", operacao="imoveis.atualizar", payload={"codigo": "ONE1", "campos": {"ValorVenda": "1"}},
                                     idem_key="x", motivo="m", autor="a").mensagem
    assert m.status == "nao_suportado"


# ─── what is sent ────────────────────────────────────────────────────────


def test_identity_documents_and_money_are_not_exportable():
    vista = set(sync.CAMPOS_EXPORTAVEIS.values())
    assert not vista & {"CPFCNPJ", "RG", "RGEmissor", *sync.VISTA_PROIBIDOS}
    assert not {"cpf", "rg", "rg_orgao_expedidor", "renda", "nome_mae"} & set(sync.CAMPOS_EXPORTAVEIS)
    cena = Cena()
    cena.mudar(cpf="123.456.789-09", profissao="Arquiteta")
    cena.tick()
    assert "123" not in str(cena.vista.clientes_atualizados) and "cpf" not in str(cena.mensagens())


def test_two_quick_edits_become_one_write_of_the_latest_value():
    cena = Cena()
    cena.mudar(profissao="Arquiteta")
    cena.mudar(profissao="Médica")
    cena.tick()
    assert cena.enviados == [("100", {"Profissao": "Médica"})]


def test_an_edit_undone_before_the_worker_runs_sends_nothing():
    cena = Cena()
    cena.mudar(profissao="Arquiteta")
    cena.mudar(profissao="Engenheira")
    cena.tick()
    assert cena.enviados == [] and cena.mensagens() == [] and set(cena.resultados()) == {"sem_mudanca"}


def test_a_changed_address_goes_whole():
    cena = Cena()
    cena.mudar(endereco_logradouro="Rua B", endereco_numero="20")
    cena.tick()
    [(_, campos)] = cena.enviados
    assert campos["EnderecoResidencial"] == "Rua B" and campos["EnderecoNumero"] == "20"


@pytest.mark.parametrize("kw, motivo", [
    ({"profissao": None}, "campo_vazio"),
    ({"profissao": "Arquiteta", "origem": "vista"}, "veio_do_vista"),
    ({"profissao": "Arquiteta", "origem": None}, "origem_desconhecida"),
    ({"estado_civil": "enrolado"}, "valor_nao_enviavel"),
])
def test_what_is_not_sent_says_why(kw, motivo):
    cena = Cena()
    cena.mudar(**kw)
    cena.tick()
    assert cena.enviados == [] and cena.mensagens() == [] and cena.resultados() == [motivo]
    assert cena.ponte.resumo(ORG)["nao_enviadas"] == {motivo: 1}


def test_a_phone_filled_by_a_background_job_is_not_sent_but_one_typed_is():
    for automatico, esperado in ((True, []), (False, [("100", {"Celular": "(11) 97777-0003"})])):
        cena = Cena(vista=[{**VISTA_ANA, "Celular": ""}])
        cena.db.table("clientes").update({"celular": None}).eq("id", ANA).execute()
        cena.mudar(celular="+5511977770003", automatico=automatico)
        cena.tick()
        assert cena.enviados == esperado


def test_a_client_without_a_vista_link_sends_nothing():
    cena = Cena()
    cena.db.table("vista_cliente_links").delete().eq("cliente_id", ANA).execute()
    cena.mudar(profissao="Arquiteta")
    cena.tick()
    assert cena.enviados == [] and cena.resultados() == ["sem_vinculo"]


# ─── idempotency ─────────────────────────────────────────────────────────


def test_running_the_worker_again_sends_nothing_new():
    cena = Cena()
    cena.mudar(profissao="Arquiteta")
    for _ in range(3):
        cena.tick(10)
    assert len(cena.enviados) == 1 and len(cena.mensagens()) == 1


def test_a_worker_that_died_before_closing_the_capture_does_not_queue_it_twice():
    cena = Cena()
    cena.mudar(profissao="Arquiteta")
    cena.ponte.planejar({ORG: "ligada"})
    cena.db.table("vista_saida_mudancas").update({"processada_em": None, "resultado": None, "antes": {"profissao": "Engenheira"}}).eq("org_id", ORG).execute()
    cena.tick()
    assert len(cena.mensagens()) == 1 and len(cena.enviados) == 1


# ─── no loops ────────────────────────────────────────────────────────────


def test_a_value_we_sent_and_read_back_is_not_a_new_change():
    cena = Cena()
    cena.mudar(profissao="Arquiteta", celular="+5511977770003")
    cena.tick()
    r = sincronizar(cena)
    assert r["campos_preenchidos"] == 0 and r["divergencias"] == 0 and cena.linhas("vista_cliente_avisos") == []
    cena.tick(60)
    assert len(cena.enviados) == 1


def test_a_value_the_inbound_sync_filled_is_not_sent_back():
    cena = Cena()
    cena.db.table("clientes").update({"nome_completo": None, "profissao": None}).eq("id", ANA).execute()
    agora = datetime.now(timezone.utc)
    cena.db.table("vista_cliente_links").update({"campos_preenchidos": ["nome_completo", "profissao"], "ultima_sync_em": agora.isoformat()}).eq("cliente_id", ANA).execute()
    cena.mudar(nome_completo="Ana Souza", profissao="Engenheira", origem="vista", quando=agora)
    cena.tick()
    assert cena.mensagens() == [] and cena.resultados() == ["veio_do_vista"]


# ─── conflict: the tech lead's default, not an owner answer ──────────────


def _conflito() -> Cena:
    cena = Cena()
    cena.mudar(profissao="Arquiteta")
    cena.vista._clientes[0]["Profissao"] = "Advogada"  # somebody at the agency changed it meanwhile
    cena.tick()
    return cena


def test_a_value_changed_in_vista_meanwhile_is_not_overwritten_and_waits_for_a_person():
    cena = _conflito()
    assert cena.enviados == []
    [item] = cena.itens()
    assert item["situacao"] == "esperando_pessoa" and "Profissão" in item["erro"]
    assert [(c["valor"], c["valor_vista"], c["divergente"]) for c in item["campos"]] == [("Arquiteta", "Advogada", True)]
    [aviso] = cena.linhas("vista_cliente_avisos")
    assert (aviso["tipo"], aviso["status"], aviso["campo"]) == ("campo_divergente", "pendente", "profissao")
    cena.tick(600)
    assert cena.enviados == []  # it waits; time does not decide


def test_the_other_fields_still_go_when_one_is_in_conflict():
    cena = Cena()
    cena.mudar(profissao="Arquiteta", email="ana@novo.com")
    cena.vista._clientes[0]["Profissao"] = "Advogada"
    cena.tick()
    assert cena.enviados == [("100", {"EmailResidencial": "ana@novo.com"})] and cena.itens()[0]["situacao"] == "esperando_pessoa"


def test_the_address_is_held_whole_when_any_part_of_it_changed_in_vista():
    cena = Cena()
    cena.mudar(endereco_numero="20")
    cena.vista._clientes[0]["EnderecoResidencial"] = "Rua C"  # the person moved: our new number is not on that street
    cena.tick()
    assert cena.enviados == [] and cena.itens()[0]["situacao"] == "esperando_pessoa"
    assert {a["campo"] for a in cena.linhas("vista_cliente_avisos")} == {"endereco_logradouro", "endereco_numero"}


def test_an_empty_field_in_vista_is_not_a_conflict():
    cena = Cena(vista=[{**VISTA_ANA, "Profissao": ""}])
    cena.mudar(profissao="Arquiteta")
    cena.tick()
    assert cena.enviados == [("100", {"Profissao": "Arquiteta"})]


def test_a_person_chooses_our_value_and_it_is_sent_over_the_one_they_saw():
    cena = _conflito()
    cena.ponte.decidir(ORG, cena.itens()[0]["id"], "enviar_nosso", DONO)
    cena.tick()
    assert cena.enviados == [("100", {"Profissao": "Arquiteta"})] and cena.itens()[0]["situacao"] == "enviado"
    assert [a["status"] for a in cena.linhas("vista_cliente_avisos")] == ["resolvida"]
    assert [e["escolha"] for e in cena.linhas("vista_saida_eventos", tipo="divergencia_decidida")] == ["enviar_nosso"]


def test_choosing_our_value_does_not_cover_a_third_value_that_appeared_later():
    cena = _conflito()
    cena.ponte.decidir(ORG, cena.itens()[0]["id"], "enviar_nosso", DONO)
    cena.vista._clientes[0]["Profissao"] = "Juíza"
    cena.tick()
    assert cena.enviados == [] and cena.itens()[0]["situacao"] == "esperando_pessoa"


def test_a_person_keeps_vistas_value_and_our_record_takes_it():
    cena = _conflito()
    cena.ponte.decidir(ORG, cena.itens()[0]["id"], "manter_vista", DONO)
    [ana] = cena.linhas("clientes", id=ANA)
    assert (ana["profissao"], ana["profissao_origem"]) == ("Advogada", "vista")
    cena.tick()
    assert cena.enviados == [] and cena.itens("esperando_pessoa") == []


def test_a_newer_edit_replaces_a_message_that_was_waiting():
    cena = _conflito()
    cena.vista._clientes[0]["Profissao"] = "Engenheira"  # put back there
    cena.mudar(profissao="Médica")
    cena.tick()
    cena.tick(10)
    assert cena.enviados == [("100", {"Profissao": "Médica"})]
    assert {i["situacao"] for i in cena.itens()} == {"enviado"}


def test_an_edit_that_never_reached_vista_does_not_make_the_next_one_a_conflict():
    cena = Cena()
    cena.vista.falhar_escrita("get_cliente", VistaRateLimited("lento", "/clientes/detalhes", retry_after=3600))
    cena.mudar(profissao="Arquiteta")
    cena.tick()
    cena.vista.falhar_escrita("get_cliente", None)
    cena.mudar(profissao="Médica")  # last known by us = Arquiteta; Vista still holds Engenheira
    cena.tick()
    assert cena.enviados == [("100", {"Profissao": "Médica"})]
    cena.vista.falhar_escrita("get_cliente", VistaRateLimited("lento", "/clientes/detalhes", retry_after=3600))
    cena.tick(600)
    assert len(cena.enviados) == 1  # the older message finds itself superseded...
    assert {i["situacao"] for i in cena.itens()} == {"enviado"}  # ...and closes without even reading Vista


def test_the_inbound_sync_leaves_a_waiting_field_alone_and_still_warns_about_the_others():
    cena = Cena()
    cena.mudar(profissao="Arquiteta")
    cena.vista._clientes[0]["EmailResidencial"] = "ana@outro.com"
    sincronizar(cena)
    [ana] = cena.linhas("clientes", id=ANA)
    assert ana["profissao"] == "Arquiteta"
    assert [a["campo"] for a in cena.linhas("vista_cliente_avisos")] == ["email"]


def test_the_inbound_sync_warns_normally_when_the_sending_is_off():
    cena = Cena(modo=None)
    cena.mudar(profissao="Arquiteta")
    sincronizar(cena)
    assert [a["campo"] for a in cena.linhas("vista_cliente_avisos")] == ["profissao"]


# ─── failures ────────────────────────────────────────────────────────────


def test_an_unknown_outcome_is_a_dead_letter_never_a_second_write():
    cena = Cena()
    cena.vista.falhar_escrita("atualizar_cliente", VistaTimeout("/clientes/detalhes"))
    cena.mudar(profissao="Arquiteta")
    cena.tick()
    cena.vista.falhar_escrita("atualizar_cliente", None)
    cena.tick(600)
    [item] = cena.itens()
    assert cena.enviados == [] and item["situacao"] == "falhou" and "não confirmou" in item["erro"]
    cena.ponte.tentar_de_novo(ORG, item["id"], DONO)
    cena.tick()
    assert cena.enviados == [("100", {"Profissao": "Arquiteta"})]


class _GravaEPerdeAResposta(FakeVistaAdapter):
    async def atualizar_cliente(self, codigo, campos, **kw):
        await super().atualizar_cliente(codigo, campos, **kw)
        raise VistaTimeout("/clientes/detalhes")


def test_an_unknown_outcome_that_did_land_is_confirmed_by_reading_again():
    cena = Cena(adapter=_GravaEPerdeAResposta(clientes=[dict(VISTA_ANA)]))
    cena.mudar(profissao="Arquiteta")
    cena.tick()
    assert len(cena.enviados) == 1 and cena.itens()[0]["situacao"] == "enviado"
    assert cena.mensagens()[0]["resposta"]["confirmado_por"] == "releitura"


def test_a_failed_read_writes_nothing_and_is_tried_again():
    cena = Cena()
    cena.vista.falhar_escrita("get_cliente", VistaTimeout("/clientes/detalhes"))
    cena.mudar(profissao="Arquiteta")
    cena.tick()
    assert cena.enviados == [] and cena.itens()[0]["situacao"] == "tentando_de_novo"
    cena.vista.falhar_escrita("get_cliente", None)
    cena.tick(60)
    assert cena.enviados == [("100", {"Profissao": "Arquiteta"})]


def test_a_refusal_by_vista_stops_with_a_reason_in_portuguese():
    cena = Cena()
    cena.vista.falhar_escrita("atualizar_cliente", VistaPermissionDenied(401, "denied", "/clientes/detalhes"))
    cena.mudar(profissao="Arquiteta")
    cena.tick()
    [item] = cena.itens("falhou")
    assert item["erro"] == "A chave do Vista não tem permissão para esta alteração."


# ─── isolation and privacy ───────────────────────────────────────────────


def test_one_org_never_reaches_another_orgs_vista_or_queue():
    cena = Cena()
    cena.db.table("clientes").insert({"id": BIA, "org_id": OUTRA, "nome": "Bia", "profissao": "Atriz", "profissao_origem": "manual"}).execute()
    cena.db.table("vista_cliente_links").insert({"id": BIA, "org_id": OUTRA, "cliente_id": BIA, "vista_codigo": "100", "casado_por": "email", "campos_preenchidos": [],
                                                 "flags": {}, "created_at": "2026-01-01T00:00:00+00:00", "ultima_sync_em": "2026-01-01T00:00:00+00:00"}).execute()
    cena.db.table("vista_saida_mudancas").insert({"id": BIA, "org_id": OUTRA, "tipo": "cliente", "cliente_id": BIA, "lead_id": None, "modo": "ligada",
                                                  "campos": ["profissao"], "antes": {"profissao": "Dançarina"}, "automatico": False,
                                                  "created_at": "2026-01-01T00:00:00+00:00", "processada_em": None, "resultado": None}).execute()
    cena.mudar(profissao="Arquiteta")
    cena.tick()
    assert cena.pedidos_de_adapter == [ORG, ORG] and cena.enviados == [("100", {"Profissao": "Arquiteta"})]
    assert cena.mensagens(OUTRA) == [] and cena.itens(org=OUTRA) == []  # the other org never turned it on
    with pytest.raises(Exception) as e:
        cena.ponte.tentar_de_novo(OUTRA, cena.itens()[0]["id"], DONO)
    assert e.value.status_code == 404


def test_no_personal_value_reaches_the_logs_the_event_logs_or_the_closed_captures(caplog):
    caplog.set_level(logging.DEBUG)
    cena = Cena()
    cena.mudar(profissao="Arquiteta", email="ana@novo.com", celular="+5511977770003")
    cena.vista._clientes[0]["Profissao"] = "Advogada"
    cena.tick()
    guardado = str(cena.eventos()) + str(cena.linhas("vista_saida_eventos")) + str(cena.linhas("vista_saida_mudancas")) + caplog.text
    for valor in ("ana@", "97777", "99999", "Arquiteta", "Advogada", "Engenheira"):
        assert valor not in guardado
    assert {"tentativa", "morta"} <= {e["evento"] for e in cena.eventos()}  # the attempt itself is recorded


def test_an_idle_worker_costs_one_read_when_every_org_is_off():
    cena = Cena(modo=None)
    lidas: list[str] = []

    class Conta:
        def table(self, nome):
            lidas.append(nome)
            return cena.db.table(nome)

    cena.ponte.client = Conta()
    cena.tick()
    assert lidas == [registro.T_CONFIG]
