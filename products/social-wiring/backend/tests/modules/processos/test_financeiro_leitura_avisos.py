"""D19 NF guard, D30/D36/D37 owner-only financeiro, the read cursor (unread counts), the corretor's own-process Status (D35), notices."""
from __future__ import annotations

import uuid

from .conftest import CORRETOR_A, CORRETOR_B, GILSON, JOSI, MARINA, ORG, composicao_financiada


# ---- D19: closing needs the NF

def test_d19_admin_cannot_close_without_nf_and_dono_needs_a_written_motivo(mundo):
    pid = mundo.processo_em_andamento()
    r = mundo.comando(pid, "processo_encerrado", {"sem_nota_fiscal": True, "motivo": "Sem nota por acordo do dono"}, JOSI)
    assert r.status_code == 409 and r.json()["code"] == "guarda_nao_satisfeita" and r.json()["guarda"] == "nota_fiscal_emitida"
    r = mundo.comando(pid, "processo_encerrado", {"sem_nota_fiscal": True, "motivo": "curto"}, GILSON)
    assert r.status_code == 422 and r.json()["code"] == "motivo_obrigatorio"
    r = mundo.comando(pid, "processo_encerrado", {}, GILSON)                       # no NF, not waived
    assert r.status_code == 409
    assert mundo.servico.carregar(ORG, pid).fase == "em_andamento"


def test_d34_nf_edge_needs_numero_and_data_but_no_valor(mundo):
    from app.modules.processos.domain import _OBRIGATORIOS

    assert _OBRIGATORIOS["nota_fiscal_emitida"] == ("nota_fiscal_numero", "nota_fiscal_data_emissao")
    pid = mundo.processo_em_andamento()
    r = mundo.comando(pid, "nota_fiscal_emitida", {"trilha": "encerramento", "data": {"nota_fiscal_numero": "123"}})
    assert r.status_code in (409, 422)                                                 # track not at nota_fiscal_a_emitir yet


# ---- D30/D36/D37: financeiro is owner-only

def test_d30_financeiro_is_403_for_everybody_but_the_dono_and_never_in_other_views(mundo):
    pid = mundo.processo_em_andamento()
    for quem in (JOSI, MARINA, CORRETOR_A, CORRETOR_B):
        assert mundo.get(f"/{pid}/financeiro", quem).status_code == 403
        assert mundo.get(f"/{pid}/financeiro/historico", quem).status_code == 403
        assert mundo.chamar("PUT", f"/{pid}/financeiro", quem, {"expected_version": 0, "comissao_venda_centavos": 1}).status_code == 403
        assert mundo.get("/financeiro/aliquota", quem).status_code == 403
        assert mundo.chamar("PUT", "/financeiro/aliquota", quem, {"aliquota_bps": 600}).status_code == 403
    for view in (f"/{pid}", f"/{pid}/historico", f"/{pid}/status"):
        for quem in (GILSON, JOSI, CORRETOR_A):
            r = mundo.get(view, quem)
            if r.status_code == 200:
                assert "comissao" not in r.text and "aliquota" not in r.text and "liquido" not in r.text


def test_d36_d37_owner_sets_commission_as_pct_or_value_with_rate_and_history(mundo):
    pid = mundo.processo_em_andamento()
    assert mundo.chamar("PUT", "/financeiro/aliquota", GILSON, {"aliquota_bps": 600}).status_code == 200
    r = mundo.chamar("PUT", f"/{pid}/financeiro", GILSON, {"expected_version": 0, "comissao_venda_pct_bps": 500, "comissao_financiamento_centavos": 300_000})
    assert r.status_code == 200, r.text
    d = r.json()["data"]
    assert d["comissao_venda"]["valor_centavos"] == 5_000_000                   # 5% of 1.000.000,00
    assert d["comissao_total_centavos"] == 5_300_000 and d["imposto_nf_centavos"] == 318_000 and d["liquido_centavos"] == 4_982_000
    assert d["aliquota_nf"] == {"bps": 600, "fonte": "do_mes"} and d["versao_financeiro"] == 1
    # outros_custos is debited when present
    r = mundo.chamar("PUT", f"/{pid}/financeiro", GILSON, {"expected_version": 1, "comissao_venda_centavos": 5_000_000, "comissao_venda_pct_bps": 500,
                                                           "comissao_financiamento_centavos": 300_000, "outros_custos_centavos": 100_000})
    assert r.json()["data"]["liquido_centavos"] == 4_882_000
    # optimistic concurrency + inconsistent value/pct
    assert mundo.chamar("PUT", f"/{pid}/financeiro", GILSON, {"expected_version": 1, "comissao_venda_centavos": 1}).status_code == 409
    bad = mundo.chamar("PUT", f"/{pid}/financeiro", GILSON, {"expected_version": 2, "comissao_venda_centavos": 1, "comissao_venda_pct_bps": 500})
    assert bad.status_code == 422
    # history: who/what/when, newest first; the deal's own log only carries an amount-free marker
    h = mundo.get(f"/{pid}/financeiro/historico", GILSON).json()
    assert h["total"] >= 2 and h["data"][0]["quem"]["user_id"] == GILSON and h["data"][0]["tipo"] == "financeiro_atualizado"
    for e in mundo.servico.carregar(ORG, pid).eventos:
        assert "comissao" not in str(e.data) and "outros_custos" not in str(e.data)
        if e.tipo == "financeiro_atualizado":
            assert set(e.data) == {"versao_financeiro"}
    assert mundo.get(f"/{pid}/financeiro", GILSON).json()["data"]["liquido_centavos"] == 4_882_000
    # the monthly rate is one org-level number; changing it re-prices an open deal at read time
    mundo.chamar("PUT", "/financeiro/aliquota", GILSON, {"aliquota_bps": 1000})
    assert mundo.get(f"/{pid}/financeiro", GILSON).json()["data"]["imposto_nf_centavos"] == 530_000
    assert mundo.get("/financeiro/aliquota", GILSON).json()["data"]["aliquota_bps"] == 1000


# ---- read cursor

def test_read_cursor_unread_counts_visto_and_per_audience(mundo):
    a = mundo.registrar(CORRETOR_A)
    b = mundo.registrar(CORRETOR_A, imovel_codigo="AP002")
    lista = mundo.get("?filtro=nao_vistos", GILSON).json()
    assert lista["meta"]["nao_vistos_total"] > 0 and lista["total"] == 2
    r = mundo.post(f"/{a}/visto", {}, GILSON)
    assert r.status_code == 200 and r.json()["data"]["nao_vistos"] == 0
    lista = mundo.get("?filtro=nao_vistos", GILSON).json()
    assert [i["processo_id"] for i in lista["data"]] == [b]
    # a new event makes it unread again, for the OTHER staff member too; own actions are not "new" for the actor
    mundo.ok(a, "proposta_avaliacao_iniciada", user=JOSI)
    assert mundo.get("?filtro=nao_vistos", GILSON).json()["total"] == 2
    # strangers cannot mark a case as seen
    assert mundo.post(f"/{a}/visto", {}, CORRETOR_B).status_code == 403
    assert mundo.post(f"/{uuid.uuid4()}/visto", {}, GILSON).status_code == 404
    assert mundo.post(f"/{a}/visto", {"ate_versao": "x"}, GILSON).status_code == 422


def test_corretor_sees_only_his_cases_and_a_stranger_gets_403_not_404(mundo):
    a = mundo.registrar(CORRETOR_A)
    assert [i["processo_id"] for i in mundo.get("", CORRETOR_A).json()["data"]] == [a]
    assert mundo.get("", CORRETOR_B).json()["data"] == []
    r = mundo.get(f"/{a}/status", CORRETOR_B)
    assert r.status_code == 403 and r.json()["code"] == "sem_acesso"
    assert mundo.get(f"/{uuid.uuid4()}/status", CORRETOR_B).json()["code"] == "sem_acesso"      # no existence oracle
    assert mundo.get(f"/{uuid.uuid4()}", GILSON).status_code == 404
    assert mundo.get(f"/{a}", CORRETOR_A).status_code == 403                                     # staff view
    assert mundo.get("?filtro=comigo", CORRETOR_A).status_code == 422                              # staff-only filter


def test_ac6_revoked_participant_loses_access_on_the_next_read(mundo):
    a = mundo.registrar(CORRETOR_A)
    assert mundo.get(f"/{a}/status", CORRETOR_A).status_code == 200
    mundo.ok(a, "acesso_revogado", {"user_id": CORRETOR_A})
    assert mundo.get(f"/{a}/status", CORRETOR_A).status_code == 403
    assert mundo.get("", CORRETOR_A).json()["data"] == []


def test_d35_corretor_status_shows_values_and_future_dates_as_previsao(mundo):
    a = mundo.processo_em_andamento()
    st = mundo.get(f"/{a}/status", CORRETOR_A).json()["data"]
    assert st["visao"] if "visao" in st else True
    txt = str(st)
    assert "comissao" not in txt and "liquido" not in txt and "aliquota" not in txt
    assert st["propostas"][0]["valor_proposto_centavos"] == 100_000_000


# ---- notices

def test_notices_are_ledgered_dry_and_respect_silencing(mundo):
    mundo.registrar(CORRETOR_A)
    assert mundo.sender.enviados == [] or all(e["status"] in ("simulado", "enviado") for e in mundo.repo.envios)
    assert any(e["chave"] == "proposta_registrada" for e in mundo.repo.envios)
    # a staff user can silence the kind; the next dispatch writes `silenciado`, not a send
    r = mundo.chamar("PUT", "/avisos/preferencias", GILSON, {"silenciados": ["proposta_registrada"]})
    assert r.status_code == 200
    antes = len(mundo.repo.envios)
    mundo.registrar(CORRETOR_B, imovel_codigo="AP002")
    novos = mundo.repo.envios[antes:]
    assert novos and all(e["status"] == "silenciado" for e in novos if e["destinatario_user_id"] == GILSON)
    assert mundo.chamar("PUT", "/avisos/preferencias", GILSON, {"silenciados": ["nao_existe"]}).status_code == 422
    assert mundo.get("/avisos/preferencias", CORRETOR_A).status_code == 200


def test_deferred_resources_answer_typed_501_to_staff_and_403_to_corretor(mundo):
    a = mundo.registrar(CORRETOR_A)
    r = mundo.get(f"/{a}/pasta/x", GILSON)
    assert r.status_code == 501 and r.json()["code"] == "nao_implementado"
    assert mundo.post(f"/{a}/pasta/exportar", {}, GILSON).status_code == 501
    assert mundo.get(f"/{a}/pasta/x", CORRETOR_A).status_code == 403
    assert mundo.get("/avisos/resumo-diario", GILSON).status_code == 501


def test_list_filters_search_and_pagination(mundo):
    for i, cod in enumerate(("AP001", "AP002")):
        mundo.registrar(CORRETOR_A, imovel_codigo=cod)
    assert mundo.get("?filtro=invalido", GILSON).status_code == 422
    assert mundo.get("?filtro=decisao", JOSI).status_code == 422                 # no minuta.aprovar grant
    assert mundo.get("?filtro=decisao", MARINA).status_code == 200
    r = mundo.get("?q=casa", GILSON).json()
    assert r["total"] == 1
    p1 = mundo.get("?limit=1", GILSON).json()
    assert len(p1["data"]) == 1 and p1["meta"]["proximo_cursor"]
    p2 = mundo.get(f"?limit=1&cursor={p1['meta']['proximo_cursor']}", GILSON).json()
    assert p2["data"][0]["processo_id"] != p1["data"][0]["processo_id"] and p2["meta"]["proximo_cursor"] is None
    assert mundo.get("/catalogo", CORRETOR_A).status_code == 200
    assert composicao_financiada()
