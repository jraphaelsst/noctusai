"""D29 (rev 12): when an installment is paid -- the boleto and the deed (cash sale only) and "em X dias corridos, a partir de ..."."""
from __future__ import annotations

from .conftest import CORRETOR_A, ORG, composicao_a_vista, composicao_financiada, proposta

_E = 20_000_000


def _vista(*entradas):
    return proposta(forma="a_vista", composicao=composicao_a_vista(entradas=list(entradas), saldo={"valor_centavos": 90_000_000 - _E * len(entradas), "via": "escritura"}))


def _fin(*entradas):
    return composicao_financiada(entradas=list(entradas), saldo={"valor_centavos": 90_000_000 - _E * len(entradas), "via": "financiamento_bancario"}) | {"fgts_centavos": 5_000_000}


def _enviar(mundo, body):
    return mundo.post("", body, CORRETOR_A)


def test_boleto_and_escritura_exist_only_in_a_cash_sale(mundo):
    for marco in ("na_apresentacao_do_boleto", "na_assinatura_da_escritura"):
        r = _enviar(mundo, _vista({"valor_centavos": _E, "marco": marco}))
        assert r.status_code == 201, (marco, r.text)
        pid = r.json()["data"]["processo_id"]
        # the composition lands in the event payload as chosen
        ev = [e for e in mundo.servico.carregar(ORG, pid).eventos if e.tipo == "proposta_registrada"][0]
        assert ev.data["composicao"]["entradas"][0]["marco"] == marco
        r = _enviar(mundo, proposta(composicao=_fin({"valor_centavos": _E, "marco": marco})))
        assert r.status_code == 422 and r.json()["code"] == "campo_invalido", (marco, r.text)


def test_old_na_assinatura_code_is_still_accepted_in_both_kinds_of_sale(mundo):
    assert _enviar(mundo, _vista({"valor_centavos": _E, "marco": "na_assinatura"})).status_code == 201
    assert _enviar(mundo, proposta(composicao=_fin({"valor_centavos": _E, "marco": "na_assinatura"}))).status_code == 201


def test_dias_corridos_needs_dias_and_an_applicable_event(mundo):
    ok = {"valor_centavos": _E, "marco": "dias_corridos", "dias": 30, "apos": "na_apresentacao_do_boleto"}
    r = _enviar(mundo, _vista(ok))
    assert r.status_code == 201, r.text
    ev = [e for e in mundo.servico.carregar(ORG, r.json()["data"]["processo_id"]).eventos if e.tipo == "proposta_registrada"][0]
    assert ev.data["composicao"]["entradas"][0]["dias"] == 30 and ev.data["composicao"]["entradas"][0]["apos"] == "na_apresentacao_do_boleto"
    for bad in ({**ok, "dias": 0}, {**ok, "dias": -1}, {**ok, "apos": "data"}, {**ok, "apos": "dias_corridos"}, {**ok, "apos": "inexistente"},
                {**ok, "data": "2030-01-01"}):
        r = _enviar(mundo, _vista(bad))
        assert r.status_code == 422 and r.json()["code"] == "campo_invalido", (bad, r.text)
    sem = {k: v for k, v in ok.items() if k != "apos"}
    assert _enviar(mundo, _vista(sem)).status_code == 422
    # dias / apos on any other marco is refused
    assert _enviar(mundo, _vista({"valor_centavos": _E, "marco": "na_assinatura", "dias": 5})).status_code == 422
    assert _enviar(mundo, _vista({"valor_centavos": _E, "marco": "na_assinatura", "apos": "na_assinatura"})).status_code == 422


def test_dias_corridos_counted_from_an_event_that_does_not_exist_in_this_sale_is_refused(mundo):
    assert _enviar(mundo, proposta(composicao=_fin({"valor_centavos": _E, "marco": "dias_corridos", "dias": 10, "apos": "na_assinatura_da_escritura"}))).status_code == 422
    assert _enviar(mundo, proposta(composicao=_fin({"valor_centavos": _E, "marco": "dias_corridos", "dias": 10, "apos": "na_entrega_das_certidoes_dos_vendedores"}))).status_code == 201


def test_dias_corridos_after_the_financing_signing_is_refused_by_the_d29_rule(mundo):
    r = _enviar(mundo, proposta(composicao=_fin({"valor_centavos": _E, "marco": "dias_corridos", "dias": 15, "apos": "na_assinatura_do_contrato_de_financiamento"})))
    assert r.status_code == 422 and r.json()["code"] == "entrada_apos_financiamento" and r.json()["entrada_indice"] == 0
