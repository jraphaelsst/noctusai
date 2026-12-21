"""Leads born in Vista land here (`vista_leads_leitura`, migration 441): one lead per client, silent, off by default, never outbound.
FakeVistaAdapter + MockSupabaseClient (which validates every write against the migrations). Synthetic data only."""
from __future__ import annotations

import contextlib
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest
from noctusai_lib.integrations.vista import FakeVistaAdapter
from noctusai_lib.primitives.timeutil import frozen_time
from noctusai_lib.testing import MockSupabaseClient

from app.modules.leads.services import vista_leads_leitura as leitura
from app.modules.leads.services import vista_leads_leitura_job as job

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


def _c(codigo, rotulo="GrupoZapLais", fone="11 98888.0001", data="2026-12-20", **kw):
    return {"Codigo": str(codigo), "Nome": f"Pessoa {codigo}", "DataCadastro": data, "VeiculoCaptacao": rotulo, "Cliente": "Sim", "Proprietario": "Nao",
            "FonePrincipal": fone, "CorretorCliente": {"16": {"Codigo": "16", "Nome": "Corretor Um"}}, **kw}


def _linhas(db, tabela, **eq):
    return [r for r in db.table(tabela).select("*").execute().data if all(r.get(k) == v for k, v in eq.items())]


def _ligar(db, desde="2026-12-01"):
    leitura.salvar_config(db, ORG, ativa=True, desde=datetime.fromisoformat(desde).date())


def _real(db, *itens, **kw):
    if not leitura.ler_config(db, ORG)["ativa"]:
        _ligar(db)
    return leitura.executar(db, FakeVistaAdapter(clientes=list(itens)), ORG, dry_run=False, **kw)


def _meta(fone="+5511988880001", contato="11988880001"):
    return {"id": str(uuid4()), "org_id": str(ORG), "external_source": "meta-lead-ads", "external_lead_id": "m1", "contato": contato, "contato_norm": fone,
            "created_at": AGORA.isoformat(), "data_entrada": "2026-12-20"}


def test_a_client_becomes_one_lead_with_its_origin_date_person_and_broker(db):
    rel = _real(db, _c(1))
    [lead] = _linhas(db, "leads")
    [zap] = _linhas(db, "lead_sources", slug="zap")
    [corretor] = _linhas(db, "lead_corretores")
    assert (lead["external_source"], lead["external_lead_id"], lead["data_entrada"], lead["contato_norm"]) == ("vista", "1", "2026-12-20", "+5511988880001")
    assert (lead["origem_id"], lead["origem_raw"], lead["needs_review"], lead["corretor_id"]) == (zap["id"], "GrupoZapLais", False, corretor["id"])
    [pessoa] = _linhas(db, "clientes")
    assert lead["cliente_id"] == pessoa["id"] and pessoa["chave_canonica"] == "+5511988880001"
    assert rel["resultado"]["importado"] == 1 and rel["por_fonte"] == {"zap": 1} and rel["pessoas"]["nova"] == 1


def test_reading_the_same_window_again_writes_nothing_new(db):
    _real(db, _c(1), _c(2, fone="11 98888.0002"))
    rel = _real(db, _c(1), _c(2, fone="11 98888.0002"), _c(3, fone="11 98888.0003"))
    assert rel["ja_lidos"] == 2 and rel["novos"] == 1
    assert sorted(l["external_lead_id"] for l in _linhas(db, "leads")) == ["1", "2", "3"]


def test_a_run_cut_between_the_lead_and_its_fact_is_completed_not_doubled(db):
    _real(db, _c(1))
    db.set_table_data("vista_leads_eventos", [])
    _real(db, _c(1))
    assert len(_linhas(db, "leads")) == 1 and len(_linhas(db, "vista_leads_eventos", tipo="cliente_lido")) == 1


def test_the_window_overlaps_three_days_before_the_cursor(db):
    _real(db)
    assert leitura.ler_config(db, ORG)["cursor_em"] == "2026-12-21"
    rel = _real(db, _c(1, data="2026-12-18"), _c(2, data="2026-12-17", fone="11 98888.0002"))
    assert rel["janela_desde"] == "2026-12-18" and [l["external_lead_id"] for l in _linhas(db, "leads")] == ["1"]


def test_leads_past_the_limit_wait_and_the_cursor_does_not_move(db):
    itens = [_c(n, fone=f"11 98888.000{n}") for n in (1, 2, 3)]
    assert _real(db, *itens, limite=2)["adiados"] == 1
    assert leitura.ler_config(db, ORG)["cursor_em"] is None
    assert _real(db, *itens, limite=2)["adiados"] == 0 and len(_linhas(db, "leads")) == 3


@pytest.mark.parametrize("rotulo,slug", [
    ("GrupoZapLais", "zap"), ("PropWebsiteLais", "site"), ("ImovelWebLais", "imovel-web"), ("WhatsAppLais", "whatsapp"), ("PropEmailLais", "email"),
    ("ImovelWeb", "imovel-web"), ("INSTAGRAM_JOSI", "instagram-josi"), ("Instagram", "instagram"), ("Indicação", "indicacao")])
def test_each_label_maps_to_its_channel(db, rotulo, slug):
    _real(db, _c(1, rotulo))
    [lead], [fonte] = _linhas(db, "leads"), _linhas(db, "lead_sources", slug=slug)
    assert lead["origem_id"] == fonte["id"]


@pytest.mark.parametrize("rotulo,mostrado", [("Já conhece a imobiliária", "Já conhece a imobiliária"), ("", "(vazio)")])
def test_an_unknown_label_is_kept_raw_and_counted_never_guessed(db, rotulo, mostrado):
    rel = _real(db, _c(1, rotulo))
    [lead] = _linhas(db, "leads")
    assert lead["origem_id"] is None and lead["needs_review"] is True and lead["origem_raw"] == (rotulo or None)
    assert rel["rotulos_desconhecidos"] == {mostrado: 1} and rel["por_fonte"] == {"desconhecida": 1}


def test_a_senseys_client_whose_meta_lead_is_here_is_only_recorded(db):
    db.set_table_data("leads", [_meta()])
    rel = _real(db, _c(1, "[Senseys] ONE10123"))
    assert rel["resultado"]["senseys_ja_aqui"] == 1 and len(_linhas(db, "leads")) == 1


def test_a_senseys_client_matches_a_meta_lead_with_the_same_unreadable_number(db):
    db.set_table_data("leads", [_meta(fone=None, contato="+55 11 8888")])
    assert _real(db, _c(1, "[Senseys] ONE10123", fone="11 8888", data="2026-12-10"))["resultado"]["senseys_ja_aqui"] == 1


def test_a_senseys_client_that_never_reached_us_waits_a_day_then_is_a_counted_loss(db):
    rel = _real(db, _c(1, "[Senseys] ONE10123", data="2026-12-21"))
    assert rel["aguardando_senseys"] == 1 and _linhas(db, "leads") == []
    with frozen_time(AGORA + timedelta(days=2)):
        rel = _real(db, _c(1, "[Senseys] ONE10123", data="2026-12-21"))
    [lead], [senseys] = _linhas(db, "leads"), _linhas(db, "lead_sources", slug="senseys")
    assert rel["resultado"]["senseys_perdido"] == 1 and lead["codigo_imovel"] == "ONE10123"
    assert lead["origem_id"] == senseys["id"]  # never `meta-lead-ads`: that channel opens a pré-venda case


def test_test_records_owners_and_people_deleted_here_are_not_imported(db):
    db.set_table_data("cliente_origens_excluidas", [{"id": str(uuid4()), "org_id": str(ORG), "origem_tabela": "leads", "origem_id": leitura.lead_id(ORG, "3")}])
    rel = _real(db, _c(1, "Teste NoctusAI"), _c(2, Cliente="Nao", Proprietario="Sim"), _c(3))
    assert _linhas(db, "leads") == []
    assert (rel["resultado"]["teste"], rel["resultado"]["so_proprietario"], rel["resultado"]["excluido_aqui"]) == (1, 1, 1)


def test_a_client_our_own_sending_created_does_not_come_back_as_a_new_lead(db):
    pessoa = str(uuid4())
    db.set_table_data("vista_cliente_links", [{"id": str(uuid4()), "org_id": str(ORG), "cliente_id": pessoa, "vista_codigo": "1"}])
    db.set_table_data("vista_saida_mudancas", [{"id": str(uuid4()), "org_id": str(ORG), "cliente_id": pessoa, "tipo": "lead", "modo": "ligada"}])
    assert _real(db, _c(1))["resultado"]["criado_por_nos"] == 1 and _linhas(db, "leads") == []


def test_a_similar_phone_is_another_person(db):
    outro = {"id": str(uuid4()), "org_id": str(ORG), "nome": "Pessoa 1", "chave_canonica": "+5521988880001", "chave_tipo": "telefone", "ativo": True}
    db.set_table_data("clientes", [outro])
    rel = _real(db, _c(1, fone="11 98888.0001"))
    assert rel["pessoas"] == {"nova": 1, "existente": 0, "ambigua": 0}
    assert len(_linhas(db, "clientes")) == 2 and _linhas(db, "leads")[0]["cliente_id"] != outro["id"]


def test_two_people_of_ours_open_the_existing_notice_and_nobody_is_merged(db):
    a, b = ({"id": str(uuid4()), "org_id": str(ORG), "nome": n, "chave_canonica": k, "chave_tipo": t, "ativo": True}
            for n, k, t in (("A", "+5511988880001", "telefone"), ("B", "p@exemplo.com", "email")))
    db.set_table_data("clientes", [a, b])
    rel = _real(db, _c(1, EmailResidencial="p@exemplo.com"))
    [aviso] = _linhas(db, "vista_cliente_avisos")
    assert rel["pessoas"]["ambigua"] == 1 and aviso["tipo"] == "match_ambiguo" and set(aviso["candidatos"]) == {a["id"], b["id"]}
    assert _linhas(db, "cliente_merges") == [] and len(_linhas(db, "leads")) == 1


def test_an_unusable_phone_is_counted_and_the_lead_is_not_lost(db):
    rel = _real(db, _c(1, fone="11 8888"))
    [lead] = _linhas(db, "leads")
    assert rel["contato_invalido"] == 1 and lead["contato"] == "11 8888" and lead["contato_norm"] is None


def test_off_by_default_and_a_real_run_is_refused(db):
    adapter = FakeVistaAdapter(clientes=[_c(1)])
    assert leitura.ler_config(db, ORG)["ativa"] is False and leitura.orgs_ativas(db) == []
    with pytest.raises(leitura.LeituraDesligada):
        leitura.executar(db, adapter, ORG, dry_run=False)
    assert adapter.clientes_fields_asked == [] and _linhas(db, "leads") == []


def test_a_dry_run_counts_the_same_and_writes_nothing(db):
    itens = [_c(1), _c(2, "Rótulo novo", fone="11 98888.0002"), _c(3, "PropEmailLais", fone="123")]
    antes = {t: _linhas(db, t) for t in (*VAZIAS, "lead_sources")}
    seco = leitura.executar(db, FakeVistaAdapter(clientes=itens), ORG, desde=datetime(2026, 12, 1).date())
    assert {t: _linhas(db, t) for t in antes} == antes
    real = _real(db, *itens)
    assert {k: v for k, v in seco.items() if k != "dry_run"} == {k: v for k, v in real.items() if k != "dry_run"}


def test_the_reading_is_silent_and_never_an_outbound_candidate(db):
    """With the outbound leg ON: nothing captured, no link (a link arms the capture trigger), no notice, no card, and only reads in Vista."""
    db.set_table_data("vista_saida_config", [{"org_id": str(ORG), "modo": "ligada"}])
    adapter = FakeVistaAdapter(clientes=[_c(1), _c(2, "[Senseys] ONE10123", data="2026-12-10", fone="11 98888.0002")])
    _ligar(db)
    leitura.executar(db, adapter, ORG, dry_run=False)
    assert len(_linhas(db, "leads")) == 2
    for tabela in ("vista_saida_mudancas", "vista_cliente_links", "notifications", "atendimentos", "vista_cliente_avisos"):
        assert _linhas(db, tabela) == [], tabela
    assert adapter.clientes_atualizados == []


def test_a_run_leaves_one_summary_fact_without_personal_data(db):
    _real(db, _c(1))
    [rodada] = _linhas(db, "vista_leads_eventos", tipo="rodada")
    assert rodada["resumo"]["resultado"]["importado"] == 1
    assert "Pessoa 1" not in str(_linhas(db, "vista_leads_eventos")) and "98888" not in str(_linhas(db, "vista_leads_eventos"))


def test_only_what_a_lead_needs_is_asked_of_vista(db):
    adapter = FakeVistaAdapter(clientes=[_c(1)])
    leitura.executar(db, adapter, ORG)
    pedidos = {f for f in adapter.clientes_fields_asked[0] if isinstance(f, str)}
    assert not pedidos & {"CPFCNPJ", "RG", "SenhaWeb", "DataNascimento", "Observacoes", "EnderecoResidencial"}


@pytest.mark.parametrize("dias", [-1, 121])
def test_the_first_date_must_be_recent(db, dias):
    with pytest.raises(ValueError):
        leitura.salvar_config(db, ORG, ativa=True, desde=AGORA.date() - timedelta(days=dias))


def test_the_job_reads_only_the_orgs_that_are_on(db):
    pedidas = []

    def fabrica(org):
        pedidas.append(org)
        return FakeVistaAdapter(clientes=[_c(1)])

    livre = lambda nome: contextlib.nullcontext(True)  # noqa: E731
    assert job.run(client=db, adapter_factory=fabrica, lease_fn=livre) == {} and pedidas == []
    _ligar(db)
    assert job.run(client=db, adapter_factory=fabrica, lease_fn=lambda n: contextlib.nullcontext(False)) == {str(ORG): {"pulado": "lease_ocupada"}}
    rel = job.run(client=db, adapter_factory=fabrica, lease_fn=livre)
    assert pedidas == [str(ORG)] and rel[str(ORG)]["resultado"]["importado"] == 1 and UUID(_linhas(db, "leads")[0]["id"])
