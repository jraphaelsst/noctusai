"""Contract gaps reported by the assistant frontend/BFF: list `regua`, `meta.financeiro` (owner), `corretor` filter, `valor_centavos` on the
status proposals, `outros_custos` on the financeiro, and the byte-identical `req` hash for the collection with a trailing slash + query."""
from __future__ import annotations

from .conftest import CORRETOR_A, CORRETOR_B, GILSON, JOSI


def test_list_items_carry_the_regua(mundo):
    mundo.processo_em_andamento()
    item = mundo.get("").json()["data"][0]
    assert isinstance(item["regua"], list) and {"trilha", "rotulo", "estado"} <= set(item["regua"][0])
    corr = mundo.get("", CORRETOR_A).json()["data"][0]
    assert "regua" not in corr                                         # the corretor's list row stays an allow-list


def test_meta_financeiro_totals_owner_only(mundo):
    a = mundo.processo_em_andamento()
    mundo.chamar("PUT", "/financeiro/aliquota", GILSON, {"aliquota_bps": 1000})
    mundo.chamar("PUT", f"/{a}/financeiro", GILSON, {"expected_version": 0, "comissao_venda_centavos": 5_000_000})
    dono = mundo.get("").json()["meta"]
    assert dono["financeiro"] == {"comissao_total_centavos": 5_000_000, "imposto_nf_centavos": 500_000, "liquido_centavos": 4_500_000,
                                  "processos_com_financeiro": 1}
    assert "financeiro" not in mundo.get("", JOSI).json()["meta"]
    assert "financeiro" not in mundo.get("", CORRETOR_A).json()["meta"]


def test_corretor_filter_staff_only(mundo):
    a = mundo.registrar(CORRETOR_A)
    mundo.registrar(CORRETOR_B, imovel_codigo="AP002")
    r = mundo.get(f"?corretor={CORRETOR_A}").json()
    assert [i["processo_id"] for i in r["data"]] == [a] and r["total"] == 1
    assert mundo.get(f"?corretor={CORRETOR_A}", CORRETOR_A).status_code == 422          # a corretor never filters by another person
    assert mundo.get("?corretor=nao-e-uuid").status_code == 422


def test_status_proposals_expose_valor_centavos(mundo):
    pid = mundo.registrar(CORRETOR_A)
    st = mundo.get(f"/{pid}/status", CORRETOR_A).json()["data"]
    assert st["propostas"][0]["valor_centavos"] == st["propostas"][0]["valor_proposto_centavos"] == 100_000_000


def test_outros_custos_alias_on_financeiro(mundo):
    pid = mundo.processo_em_andamento()
    r = mundo.chamar("PUT", f"/{pid}/financeiro", GILSON, {"expected_version": 0, "comissao_venda_centavos": 100_000, "outros_custos": 20_000})
    assert r.status_code == 200 and r.json()["data"]["outros_custos_centavos"] == 20_000 and r.json()["data"]["outros_custos"] == 20_000
    both = mundo.chamar("PUT", f"/{pid}/financeiro", GILSON, {"expected_version": 1, "outros_custos": 1, "outros_custos_centavos": 1})
    assert both.status_code == 422


def test_req_hash_is_over_the_exact_target_with_trailing_slash_and_query(mundo):
    for alvo in ("/api/assistant/processos/?filtro=todos&limit=5", "/api/assistant/processos?filtro=todos", "/api/assistant/processos/"):
        assert mundo.get(alvo).status_code == 200, alvo
    a = mundo.assinar(GILSON, "GET", "/api/assistant/processos/?filtro=todos", b"")
    r = mundo.client.get("/api/assistant/processos?filtro=todos", headers={"Authorization": "Bearer tok_ok", "X-Noctus-User-Assertion": a})
    assert r.status_code == 401 and r.json()["code"] == "assertion_invalida"          # one byte of difference = another request
