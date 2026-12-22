"""Clients who RETURN to the agency become leads too (`vista_leads_leitura`, owner 2026-12-22: "traz também os clientes antigos que voltam").

A client registered long ago keeps the old `DataCadastro`; the new contact is a "Novo atendimento" entry in the client's history. Each
(client, entry date) is ONE new lead of the same person. FakeVistaAdapter (relation filter) + MockSupabaseClient. Synthetic data only."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from noctusai_lib.integrations.vista import FakeVistaAdapter
from noctusai_lib.primitives.timeutil import frozen_time
from noctusai_lib.testing import MockSupabaseClient

from app.modules.leads.services import vista_leads_leitura as leitura

ORG = uuid4()
AGORA = datetime(2026, 12, 21, 15, 0, tzinfo=timezone.utc)
FONTES = ("zap", "site", "imovel-web", "whatsapp", "instagram-josi", "instagram", "indicacao", "senseys", "meta-lead-ads")
VAZIAS = ("leads", "clientes", "cliente_touches", "cliente_membros", "cliente_merges", "cliente_origens_excluidas", "lead_source_aliases",
          "lead_corretor_aliases", "vista_cliente_links", "vista_cliente_avisos", "vista_saida_config", "vista_saida_mudancas", "vista_leads_config",
          "vista_leads_eventos", "atendimentos", "notifications", "vista_clientes_sync_estado")


@pytest.fixture(autouse=True)
def _relogio():
    with frozen_time(AGORA):
        yield


@pytest.fixture
def db():
    c = MockSupabaseClient().schema("social_wiring")
    for t in VAZIAS:
        c.set_table_data(t, [])
    c.set_table_data("lead_sources", [{"id": str(uuid4()), "org_id": str(ORG), "slug": s, "label": s, "categoria": "portal", "ativo": True, "ordem": n}
                                      for n, s in enumerate(FONTES)])
    c.set_table_data("lead_corretores", [{"id": str(uuid4()), "org_id": str(ORG), "nome": "Corretor Um", "ativo": True, "vista_codigo": "16"}])
    return c


def _h(*entradas: tuple) -> dict:
    """History entries `(Data, Hora, VeiculodeCaptacao[, Assunto])` in Vista's dict-keyed shape."""
    return {str(n): {"Codigo": str(n), "Data": e[0], "Hora": e[1], "VeiculodeCaptacao": e[2], "Assunto": e[3] if len(e) > 3 else "Novo atendimento"}
            for n, e in enumerate(entradas, 1)}


def _c(codigo, *entradas, rotulo="GrupoZapLais", fone="11 98888.0001", data="2025-03-10", **kw):
    return {"Codigo": str(codigo), "Nome": f"Pessoa {codigo}", "DataCadastro": data, "VeiculoCaptacao": rotulo, "Cliente": "Sim", "Proprietario": "Nao",
            "FonePrincipal": fone, "CorretorCliente": {"16": {"Codigo": "16", "Nome": "Corretor Um"}}, "historicos": _h(*entradas), **kw}


def _linhas(db, tabela, **eq):
    return [r for r in db.table(tabela).select("*").execute().data if all(r.get(k) == v for k, v in eq.items())]


def _real(db, *itens, **kw):
    if not leitura.ler_config(db, ORG)["ativa"]:
        leitura.salvar_config(db, ORG, ativa=True, desde=datetime(2026, 12, 1).date())
    return leitura.executar(db, FakeVistaAdapter(clientes=list(itens)), ORG, dry_run=False, **kw)


def _pessoa(db, chave="+5511988880001"):
    p = {"id": str(uuid4()), "org_id": str(ORG), "nome": "Pessoa 1", "chave_canonica": chave, "chave_tipo": "telefone", "ativo": True}
    db.set_table_data("clientes", [p])
    db.set_table_data("cliente_touches", [{"id": str(uuid4()), "org_id": str(ORG), "cliente_id": p["id"], "chave_canonica": chave,
                                            "origem_tabela": "meta_ads_leads", "origem_id": str(uuid4()), "ocorreu_em": "2025-03-10T12:00:00+00:00"}])
    return p


def test_an_old_client_who_returns_becomes_a_new_lead_of_the_person_we_already_have(db):
    pessoa = _pessoa(db)
    rel = _real(db, _c(1, ("2026-12-20", "09:28:43", "WhatsAppLais")))
    [lead] = _linhas(db, "leads")
    [whatsapp] = _linhas(db, "lead_sources", slug="whatsapp")
    assert lead["id"] == leitura.retorno_lead_id(ORG, "1", "2026-12-20") and lead["external_lead_id"] == "1@2026-12-20"
    assert (lead["external_source"], lead["data_entrada"], lead["origem_id"], lead["needs_review"]) == ("vista", "2026-12-20", whatsapp["id"], False)
    assert lead["cliente_id"] == pessoa["id"] and len(_linhas(db, "clientes")) == 1
    assert rel["novos"] == 0 and rel["retornos"]["resultado"]["importado"] == 1 and rel["retornos"]["por_fonte"] == {"whatsapp": 1}


def test_the_first_registration_and_each_return_are_separate_leads_of_one_person(db):
    novo = _c(1, ("2026-12-10", "10:00:00", ""), ("2026-12-18", "11:00:00", "Instagram"), data="2026-12-10")
    _real(db, novo)
    leads = sorted(_linhas(db, "leads"), key=lambda l: l["data_entrada"])
    assert [l["external_lead_id"] for l in leads] == ["1", "1@2026-12-18"]
    assert len({l["cliente_id"] for l in leads}) == 1 and leads[0]["cliente_id"]


def test_an_entry_on_the_registration_day_is_the_new_client_not_a_return(db):
    rel = _real(db, _c(1, ("2026-12-20", "09:00:00", "GrupoZapLais"), ("2026-12-20", "15:00:00", ""), data="2026-12-20"))
    assert [l["external_lead_id"] for l in _linhas(db, "leads")] == ["1"]
    assert rel["retornos"]["lidos"] == 0 and rel["retornos"]["mesmo_dia_do_cadastro"] == 1


def test_a_reread_writes_nothing_new_and_a_new_date_is_one_more_lead(db):
    _real(db, _c(1, ("2026-12-18", "09:00:00", "Instagram")))
    rel = _real(db, _c(1, ("2026-12-18", "09:00:00", "Instagram"), ("2026-12-19", "09:00:00", ""), ("2026-12-19", "16:00:00", "Indicação")))
    assert rel["retornos"]["ja_lidos"] == 1 and rel["retornos"]["novos"] == 1
    assert sorted(l["external_lead_id"] for l in _linhas(db, "leads")) == ["1@2026-12-18", "1@2026-12-19"]
    [segundo] = _linhas(db, "leads", external_lead_id="1@2026-12-19")
    [indicacao] = _linhas(db, "lead_sources", slug="indicacao")
    assert segundo["origem_id"] == indicacao["id"]  # the day's first entry that names a channel
    assert len(_linhas(db, "vista_leads_eventos", tipo="retorno_lido")) == 2


def test_a_run_cut_between_the_return_lead_and_its_fact_is_completed_not_doubled(db):
    _real(db, _c(1, ("2026-12-19", "09:00:00", "Instagram")))
    db.set_table_data("vista_leads_eventos", [])
    _real(db, _c(1, ("2026-12-19", "09:00:00", "Instagram")))
    assert len(_linhas(db, "leads")) == 1 and len(_linhas(db, "vista_leads_eventos", tipo="retorno_lido")) == 1


@pytest.mark.parametrize("veiculo,rotulo,slug,sem_canal,do_cadastro", [
    ("Instagram", "GrupoZapLais", "instagram", 0, 0), ("", "GrupoZapLais", "zap", 0, 1), ("", "", None, 1, 1)])
def test_the_channel_comes_from_the_entry_then_the_client_and_none_is_counted_never_guessed(db, veiculo, rotulo, slug, sem_canal, do_cadastro):
    rel = _real(db, _c(1, ("2026-12-20", "09:00:00", veiculo), rotulo=rotulo))
    [lead] = _linhas(db, "leads")
    fonte = _linhas(db, "lead_sources", slug=slug)[0]["id"] if slug else None
    assert lead["origem_id"] == fonte and lead["needs_review"] is (slug is None) and lead["origem_raw"] == ((veiculo or rotulo) or None)
    assert (rel["retornos"]["sem_canal"], rel["retornos"]["canal_do_cadastro"]) == (sem_canal, do_cadastro)
    assert rel["retornos"]["por_fonte"] == {slug or "desconhecida": 1}


def test_test_records_owners_people_deleted_here_and_our_own_clients_are_not_returns(db):
    pessoa = str(uuid4())
    db.set_table_data("cliente_origens_excluidas", [{"id": str(uuid4()), "org_id": str(ORG), "origem_tabela": "leads", "origem_id": leitura.lead_id(ORG, "3")}])
    db.set_table_data("vista_cliente_links", [{"id": str(uuid4()), "org_id": str(ORG), "cliente_id": pessoa, "vista_codigo": "4"}])
    db.set_table_data("vista_saida_mudancas", [{"id": str(uuid4()), "org_id": str(ORG), "cliente_id": pessoa, "tipo": "lead", "modo": "ligada"}])
    e = ("2026-12-20", "09:00:00", "Instagram")
    rel = _real(db, _c(1, e, rotulo="Teste NoctusAI"), _c(2, e, Cliente="Nao", Proprietario="Sim", fone="11 98888.0002"),
                _c(3, e, fone="11 98888.0003"), _c(4, e, fone="11 98888.0004"))
    assert _linhas(db, "leads") == []
    r = rel["retornos"]["resultado"]
    assert (r["teste"], r["so_proprietario"], r["excluido_aqui"], r["criado_por_nos"]) == (1, 1, 1, 1)


def test_a_senseys_return_already_here_as_a_meta_lead_is_not_a_second_lead_but_an_old_meta_lead_is_not_that_return(db):
    meta = {"id": str(uuid4()), "org_id": str(ORG), "external_source": "meta-lead-ads", "external_lead_id": "m1", "contato": "11988880001",
            "contato_norm": "+5511988880001", "created_at": AGORA.isoformat(), "data_entrada": "2026-12-19"}
    db.set_table_data("leads", [meta])
    rel = _real(db, _c(1, ("2026-12-19", "09:00:00", "[Senseys] ONE10123"), ("2026-12-02", "09:00:00", "[Senseys] ONE10999")))
    assert rel["retornos"]["resultado"]["senseys_ja_aqui"] == 1 and rel["retornos"]["resultado"]["senseys_perdido"] == 1
    [perdido] = [l for l in _linhas(db, "leads") if l["external_source"] == "vista"]
    assert perdido["external_lead_id"] == "1@2026-12-02" and perdido["codigo_imovel"] == "ONE10999"


def test_a_dry_run_reports_returns_apart_and_writes_nothing(db):
    itens = [_c(1, ("2026-12-20", "09:00:00", "Instagram")), _c(2, ("2026-12-19", "09:00:00", ""), rotulo="", fone="11 98888.0002"),
             _c(3, ("2026-12-20", "09:00:00", ""), data="2026-12-20", fone="11 98888.0003")]
    antes = {t: _linhas(db, t) for t in (*VAZIAS, "lead_sources")}
    seco = leitura.executar(db, FakeVistaAdapter(clientes=itens), ORG, desde=datetime(2026, 12, 1).date())
    assert {t: _linhas(db, t) for t in antes} == antes
    assert seco["novos"] == 1 and seco["resultado"]["importado"] == 1
    assert (seco["retornos"]["lidos"], seco["retornos"]["resultado"]["importado"], seco["retornos"]["sem_canal"]) == (2, 2, 1)
    assert seco["retornos"]["por_fonte"] == {"instagram": 1, "desconhecida": 1}
    real = _real(db, *itens)
    assert {k: v for k, v in seco.items() if k != "dry_run"} == {k: v for k, v in real.items() if k != "dry_run"}


def test_returns_are_silent_and_never_an_outbound_candidate(db):
    db.set_table_data("vista_saida_config", [{"org_id": str(ORG), "modo": "ligada"}])
    adapter = FakeVistaAdapter(clientes=[_c(1, ("2026-12-20", "09:00:00", "Instagram"))])
    leitura.salvar_config(db, ORG, ativa=True, desde=datetime(2026, 12, 1).date())
    leitura.executar(db, adapter, ORG, dry_run=False)
    assert len(_linhas(db, "leads")) == 1
    for tabela in ("vista_saida_mudancas", "vista_cliente_links", "notifications", "atendimentos", "vista_cliente_avisos"):
        assert _linhas(db, tabela) == [], tabela
    assert adapter.clientes_atualizados == []
    assert "Pessoa 1" not in str(_linhas(db, "vista_leads_eventos")) and "98888" not in str(_linhas(db, "vista_leads_eventos"))


def test_the_returns_are_read_with_the_same_overlapping_window(db):
    _real(db)
    rel = _real(db, _c(1, ("2026-12-18", "09:00:00", "Instagram")), _c(2, ("2026-12-17", "09:00:00", "Instagram"), fone="11 98888.0002"))
    assert rel["janela_desde"] == "2026-12-18" and [l["external_lead_id"] for l in _linhas(db, "leads")] == ["1@2026-12-18"]


def test_returns_past_the_limit_wait_and_the_cursor_does_not_move(db):
    itens = [_c(n, ("2026-12-20", "09:00:00", "Instagram"), fone=f"11 98888.000{n}") for n in (1, 2, 3)]
    assert _real(db, *itens, limite=2)["retornos"]["adiados"] == 1
    assert leitura.ler_config(db, ORG)["cursor_em"] is None
    assert _real(db, *itens, limite=2)["retornos"]["adiados"] == 0 and len(_linhas(db, "leads")) == 3


def test_only_new_contact_entries_of_the_window_count(db):
    rel = _real(db, _c(1, ("2026-12-20", "09:00:00", "Instagram", "Visita"), ("2026-11-02", "09:00:00", "Instagram")))
    assert _linhas(db, "leads") == [] and rel["retornos"]["lidos"] == 0


def test_after_one_day_a_returned_person_is_found_by_its_first_lead(db):
    _real(db, _c(1, ("2026-12-10", "09:00:00", ""), data="2026-12-10"))
    [primeiro] = _linhas(db, "leads")
    with frozen_time(AGORA + timedelta(days=1)):
        _real(db, _c(1, ("2026-12-21", "09:00:00", "Instagram"), data="2026-12-10", fone="11 98888.0001", Celular="11 97777.0009"))
    [retorno] = _linhas(db, "leads", external_lead_id="1@2026-12-21")
    assert retorno["cliente_id"] == primeiro["cliente_id"] and retorno["contato_norm"] == "+5511988880001"
