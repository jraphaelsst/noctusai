"""Payment-due MARCOS (migration vencimento_marcos) — one vocabulary for a parcela's due
date AND the deal's financing / escritura deadlines (`marcos_prazo`).

Claims:
1. One vocabulary: the HTTP Literal equals `MARCOS_PRAZO`; the editor reads the
   labels from `termos_opcoes.marcos_prazo`.
2. A parcela is due on a date (dia/mes, as before) OR at an event marco, plus N
   dias corridos counted from it (the posse shape). Wrong is a named 400: a
   date AND an event, dias on a date, negative dias.
3. The termos carry the financing and escritura deadlines with the same marco
   vocabulary; a deadline cannot be its own marco.
4. The generator prints every marco in pt-BR, and the deadlines as their own
   paragraphs of the price clause.
Synthetic data only."""
from __future__ import annotations

from dataclasses import replace
from datetime import date
from pathlib import Path
from typing import get_args

import pytest
from noctusai_lib.domain.texto_ptbr import dias_por_extenso
from noctusai_lib.integrations.docx_render import get_docx_render_adapter
from noctusai_lib.primitives.exceptions import ValidationError_
from noctusai_lib.testing.migrations import migration_sql

from app.modules.card_hub import marcos_prazo
from app.modules.card_hub.contrato_gerador import derivacao, documento, frases, lint
from app.modules.card_hub.negociacao_estruturada_service import TERMOS_CAMPOS
from tests.modules.card_hub import contrato_gerador_fixtures as fx
from tests.modules.card_hub.test_negociacao_termos import (
    _criar_parcela,
    _estruturada,
    _patch_parcela,
    _put_termos,
    _seed,
)

MIGRATIONS = Path(__file__).resolve().parents[3] / "migrations"


def _campo(r) -> str:
    """The `field` a named 400 points at."""
    erro = r.json()["error"]
    assert erro["code"] == "VALIDATION_ERROR", erro
    return erro["details"]["field"]


class TestVocabulario:
    def test_literal_is_the_one_vocabulary(self):
        assert get_args(marcos_prazo.MarcoPrazo) == marcos_prazo.MARCOS_PRAZO

    def test_every_marco_has_a_label_and_contract_wording(self):
        for m in marcos_prazo.MARCOS_PRAZO:
            assert marcos_prazo.ROTULOS[m]
        for m in marcos_prazo.MARCOS_EVENTO:
            assert frases.marco_prazo_texto(m, None)
            assert frases.marco_prazo_texto(m, 10).startswith("em até 10 (dez) dias corridos a contar d")

    def test_validar_refuses_a_deadline_on_its_own_marco(self):
        with pytest.raises(ValidationError_) as e:
            marcos_prazo.validar(
                marcos_prazo.MARCO_ESCRITURA, None, None, campo_marco="m", campo_prazo="p",
                campo_data="d", rotulo="do prazo da escritura", proibido=marcos_prazo.MARCO_ESCRITURA,
            )
        assert e.value.details["field"] == "m"

    def test_migration_is_additive(self):
        sql = migration_sql(MIGRATIONS, "vencimento_marcos")
        for col in ("vencimento_marco", "vencimento_prazo_dias", "financiamento_prazo_marco",
                    "escritura_prazo_data"):
            assert f"ADD COLUMN IF NOT EXISTS {col}" in sql


class TestParcelaRouter:
    def test_event_marco_with_dias_round_trips(self, client, scoped):
        cid, _ = _seed(scoped)
        r = _criar_parcela(client, cid, tipo="direta", valor="1000.00",
                           vencimento_marco="assinatura_escritura", vencimento_prazo_dias=30)
        assert r.status_code == 201, r.text
        p = r.json()["parcelas"][0]
        assert (p["vencimento_marco"], p["vencimento_prazo_dias"], p["vencimento"]) == (
            "assinatura_escritura", 30, None)

    def test_a_date_without_marco_is_the_data_marco(self, client, scoped):
        cid, _ = _seed(scoped)
        p = _criar_parcela(client, cid, tipo="direta", valor="1.00",
                           vencimento="2027-01-10").json()["parcelas"][0]
        assert (p["vencimento_marco"], p["vencimento"]) == ("data", "2027-01-10")

    def test_legacy_row_with_date_reads_as_data(self):
        assert marcos_prazo.marco_efetivo_parcela({"vencimento": "2027-01-10"}) == "data"
        assert marcos_prazo.marco_efetivo_parcela({"vencimento": None}) is None
        assert marcos_prazo.marco_efetivo_parcela(
            {"vencimento": None, "vencimento_marco": "assinatura_escritura"}) == "assinatura_escritura"

    def test_date_and_event_marco_together_is_refused(self, client, scoped):
        cid, _ = _seed(scoped)
        r = _criar_parcela(client, cid, tipo="direta", valor="1.00", vencimento="2027-01-10",
                           vencimento_marco="assinatura_contrato_particular")
        assert r.status_code == 400, r.text
        assert _campo(r) == "vencimento"

    def test_dias_on_a_date_is_refused(self, client, scoped):
        cid, _ = _seed(scoped)
        r = _criar_parcela(client, cid, tipo="direta", valor="1.00", vencimento="2027-01-10",
                           vencimento_prazo_dias=5)
        assert r.status_code == 400, r.text
        assert _campo(r) == "vencimento_prazo_dias"

    def test_negative_dias_is_refused(self, client, scoped):
        cid, _ = _seed(scoped)
        r = _criar_parcela(client, cid, tipo="direta", valor="1.00",
                           vencimento_marco="apresentacao_boleto_financiamento", vencimento_prazo_dias=-1)
        assert r.status_code == 400, r.text
        assert "negativ" in r.text

    def test_unknown_marco_is_refused_by_the_schema(self, client, scoped):
        cid, _ = _seed(scoped)
        r = _criar_parcela(client, cid, tipo="direta", valor="1.00", vencimento_marco="amanha")
        assert r.status_code == 422

    def test_patch_event_marco_drops_the_stored_date(self, client, scoped):
        cid, _ = _seed(scoped)
        p = _criar_parcela(client, cid, tipo="direta", valor="1.00",
                           vencimento="2027-01-10").json()["parcelas"][0]
        r = _patch_parcela(client, cid, p["id"], vencimento_marco="assinatura_contrato_financiamento")
        assert r.status_code == 200, r.text
        q = r.json()["parcelas"][0]
        assert (q["vencimento_marco"], q["vencimento"], q["vencimento_prazo_dias"]) == (
            "assinatura_contrato_financiamento", None, None)

    def test_patch_a_new_date_switches_back_to_data(self, client, scoped):
        cid, _ = _seed(scoped)
        p = _criar_parcela(client, cid, tipo="direta", valor="1.00",
                           vencimento_marco="assinatura_escritura", vencimento_prazo_dias=10).json()["parcelas"][0]
        q = _patch_parcela(client, cid, p["id"], vencimento="2027-03-01").json()["parcelas"][0]
        assert (q["vencimento_marco"], q["vencimento"], q["vencimento_prazo_dias"]) == ("data", "2027-03-01", None)

    def test_patch_keeps_dias_when_only_other_fields_change(self, client, scoped):
        cid, _ = _seed(scoped)
        p = _criar_parcela(client, cid, tipo="direta", valor="1.00",
                           vencimento_marco="assinatura_escritura", vencimento_prazo_dias=10).json()["parcelas"][0]
        q = _patch_parcela(client, cid, p["id"], valor="2.00").json()["parcelas"][0]
        assert (q["vencimento_marco"], q["vencimento_prazo_dias"]) == ("assinatura_escritura", 10)

    def test_the_aggregate_serves_the_vocabulary(self, client, scoped):
        cid, _ = _seed(scoped)
        opcoes = _estruturada(client, cid)["termos_opcoes"]["marcos_prazo"]
        assert [o["chave"] for o in opcoes] == list(marcos_prazo.MARCOS_PRAZO)
        assert opcoes[0]["aceita_prazo_dias"] is False


class TestTermosPrazos:
    def test_fields_are_part_of_the_whole_replace(self):
        for campo in ("financiamento_prazo_marco", "financiamento_prazo_dias", "financiamento_prazo_data",
                      "escritura_prazo_marco", "escritura_prazo_dias", "escritura_prazo_data"):
            assert campo in TERMOS_CAMPOS

    def test_round_trip(self, client, scoped):
        cid, _ = _seed(scoped)
        r = _put_termos(client, cid, financiamento_prazo_marco="assinatura_contrato_particular",
                        financiamento_prazo_dias=60, escritura_prazo_marco="data",
                        escritura_prazo_data="2027-06-30")
        assert r.status_code == 200, r.text
        t = r.json()["termos"]
        assert (t["financiamento_prazo_marco"], t["financiamento_prazo_dias"]) == ("assinatura_contrato_particular", 60)
        assert (t["escritura_prazo_marco"], t["escritura_prazo_data"], t["escritura_prazo_dias"]) == ("data", "2027-06-30", None)

    def test_financing_deadline_cannot_be_its_own_signing(self, client, scoped):
        cid, _ = _seed(scoped)
        r = _put_termos(client, cid, financiamento_prazo_marco="assinatura_contrato_financiamento")
        assert r.status_code == 400, r.text
        assert _campo(r) == "financiamento_prazo_marco"

    def test_data_marco_needs_its_date(self, client, scoped):
        cid, _ = _seed(scoped)
        r = _put_termos(client, cid, escritura_prazo_marco="data")
        assert r.status_code == 400, r.text
        assert _campo(r) == "escritura_prazo_data"

    def test_a_date_on_an_event_marco_is_refused(self, client, scoped):
        cid, _ = _seed(scoped)
        r = _put_termos(client, cid, escritura_prazo_marco="assinatura_contrato_financiamento",
                        escritura_prazo_data="2027-06-30")
        assert r.status_code == 400, r.text


def _texto(d) -> str:
    pol = fx.politica_variante(1)
    sw = derivacao.derivar_switches(d, pol, fx.REFERENCIA)
    av = derivacao.avaliar(d, sw, pol, fx.ASSINATURA, fx.REFERENCIA)
    assert av.pronto, (av.faltando, av.bloqueios)
    r = documento.renderizar(get_docx_render_adapter(real=True), d, sw, pol, fx.ASSINATURA, fx.REFERENCIA)
    assert lint.lint(r.paragrafos, referencias=r.referencias, clausulas=r.clausulas) == []
    return "\n".join(r.paragrafos)


class TestGerador:
    def _momento(self, tipo="direta", tem_financiamento=True, **extra):
        p = fx.parcela("p2", tipo, "1000.00", 2, **extra)
        return frases._momento_parcela(p, tem_financiamento=tem_financiamento, ref_financiamento="03")

    @pytest.mark.parametrize("marco,esperado", [
        ("apresentacao_boleto_financiamento", "na apresentação do boleto do financiamento"),
        ("assinatura_contrato_particular", "no ato da assinatura do presente contrato"),
        ("assinatura_escritura", "por ocasião da assinatura da Escritura Pública de Compra e Venda"),
        ("assinatura_contrato_financiamento", "por ocasião da assinatura do Contrato de Financiamento Imobiliário"),
    ])
    def test_each_marco_at_the_event(self, marco, esperado):
        assert self._momento(vencimento_marco=marco) == esperado

    def test_dias_corridos_from_the_marco(self):
        assert self._momento(vencimento_marco="assinatura_contrato_particular", vencimento_prazo_dias=30) == (
            f"em até {dias_por_extenso(30)} a contar da assinatura do presente contrato")

    def test_intermediaria_at_the_financing_keeps_the_canonical_wording(self):
        assert self._momento(tipo="intermediaria", vencimento_marco="assinatura_contrato_financiamento") == (
            "por ocasião da assinatura do Contrato de Financiamento Imobiliário, previsto para quitação da Parcela 03")

    def test_the_marco_wins_over_a_stale_evento(self):
        assert self._momento(vencimento_marco="assinatura_escritura", evento="texto antigo") == (
            "por ocasião da assinatura da Escritura Pública de Compra e Venda")

    def test_data_marco_keeps_the_date_wording(self):
        assert self._momento(vencimento_marco="data", vencimento=date(2027, 5, 31)) == "com vencimento em 31/05/2027"

    def test_an_event_marco_is_a_moment_for_readiness(self):
        d = fx.variante(1)
        ps = [replace(p, vencimento=None, evento=None, vencimento_marco="assinatura_contrato_particular")
              if p.tipo == "sinal" else p for p in d.parcelas]
        d2 = replace(d, parcelas=ps)
        pol = fx.politica_variante(1)
        sw = derivacao.derivar_switches(d2, pol, fx.REFERENCIA)
        av = derivacao.avaliar(d2, sw, pol, fx.ASSINATURA, fx.REFERENCIA)
        assert not any(f["campo"].endswith(".momento") for f in av.faltando), av.faltando

    def test_a_financing_marco_without_financing_is_refused(self):
        d = fx.variante(1)
        ps = [replace(p, vencimento=None, evento=None, vencimento_marco="apresentacao_boleto_financiamento")
              if p.tipo == "sinal" else p for p in d.parcelas]
        d2 = replace(d, parcelas=[p for p in ps if p.tipo not in ("financiamento", "fgts")])
        pol = fx.politica_variante(1)
        sw = derivacao.derivar_switches(d2, pol, fx.REFERENCIA)
        av = derivacao.avaliar(d2, sw, pol, fx.ASSINATURA, fx.REFERENCIA)
        assert any(b["codigo"] == "MARCO_CITA_FINANCIAMENTO" for b in av.bloqueios)

    def test_deadlines_print_in_the_price_clause(self):
        d = fx.variante(1)
        d2 = replace(d, termos=replace(
            d.termos,
            financiamento_prazo_marco="assinatura_contrato_particular", financiamento_prazo_dias=60,
            escritura_prazo_marco="data", escritura_prazo_data=date(2027, 6, 30),
        ))
        texto = _texto(d2)
        assert (f"O Contrato de Financiamento Imobiliário deverá ser assinado em até {dias_por_extenso(60)} "
                "a contar da assinatura do presente contrato.") in texto
        assert "A Escritura Pública de Compra e Venda deverá ser assinada em 30/06/2027." in texto

    def test_no_deadline_no_paragraph(self):
        texto = _texto(fx.variante(1))
        assert "deverá ser assinado em" not in texto
        assert "Escritura Pública de Compra e Venda deverá ser assinada" not in texto
