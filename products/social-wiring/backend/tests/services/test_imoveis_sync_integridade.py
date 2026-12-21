"""The Vista -> social-wiring imóveis sync never loses an edit and never degrades what it already holds.

Four guarantees: a second edit on the same day is applied; an unreadable notices table never un-hides a paused imóvel; a failed
detalhes read never blanks detail-only columns; a code an earlier run failed on is retried whatever its date.
Synthetic data, Fake Vista adapter, MockSupabaseClient."""
from __future__ import annotations

import asyncio
from datetime import date

import pytest
from noctusai_lib.domain.real_estate import Imovel
from noctusai_lib.integrations.vista import FakeVistaAdapter
from noctusai_lib.integrations.vista.client import VistaNotFound, VistaUpstreamError

from tests.services.test_imoveis_sync_detalhes import ORG, _Db, _linha, _reg, _svc

DIA = date(2026, 11, 2)
MESMO_DIA = "2026-11-02T15:00:00+00:00"
DIA_SEGUINTE = "2026-11-03T15:00:00+00:00"


class _DbAvisos(_Db):
    avisos_ilegiveis = False

    def table(self, name):
        if name == "imovel_ref_avisos" and self.avisos_ilegiveis:
            raise RuntimeError("relation imovel_ref_avisos is unreadable")
        return super().table(name)


def _db(*mirror, execucoes=()):
    db = _DbAvisos()
    db.set_table_data("imoveis", [dict(r) for r in mirror])
    db.set_table_data("imovel_registry", [_reg(r["codigo"]) for r in mirror])
    for t in ("vista_divergencias_config", "imovel_campo_conflitos", "imovel_captacao", "imovel_dados",
              "julia_proprietarios_contatos", "imovel_historico", "imovel_ref_avisos"):
        db.set_table_data(t, [])
    db.set_table_data("imoveis_sync_execucoes", [
        {"id": str(n), "org_id": str(ORG), "caminho": "detalhes", "escopo": "todos", **e} for n, e in enumerate(execucoes)])
    return db


class _Vista(FakeVistaAdapter):
    """The Fake with what the wire really does on `listar`: rows WITHOUT the detail-only fields. `lidos` = every detalhes call."""

    SO_DETALHES = {"caracteristicas": frozenset(), "caracteristicas_raw": {}, "descricao_web": None, "numero": None,
                   "empreendimento": None, "valor_iptu": None}

    def __init__(self, *imoveis):
        super().__init__()
        self.lidos: list[str] = []
        self.falham: set[str] = set()
        self.sem_detalhes: set[str] = set()  # listed, but detalhes answers 404
        self.filtros: list[dict] = []
        for i in imoveis:
            self.add_imovel(i)

    async def list_imoveis(self, **kw):
        self.filtros.append(kw.get("filter_"))
        pagina = await super().list_imoveis(**kw)
        return pagina.model_copy(update={"items": [i.model_copy(update=self.SO_DETALHES) for i in pagina.items]})

    async def refresh_imovel(self, code):
        self.lidos.append(code)
        if code in self.falham:
            raise VistaUpstreamError(500, "boom", "/imoveis/detalhes")
        if code in self.sem_detalhes:
            raise VistaNotFound(404, "no such record", "/imoveis/detalhes")
        return await super().refresh_imovel(code)


def _im(codigo, **kw):
    base = {"status": "Venda", "valor_venda": 200.0, "data_atualizacao": DIA, "exibir_no_site": True}
    return Imovel(codigo=codigo, **{**base, **kw})


def _row(db, codigo, tabela="imoveis", coluna="codigo"):
    return next(r for r in db.table(tabela).select("*").execute().data if r[coluna] == codigo)


def _detalhes(db, a, **kw):
    return asyncio.run(_svc(db, a).sync_detalhes(ORG, descobrir=False, **kw))


def _listar(db, a, **kw):
    return asyncio.run(_svc(db, a).sync(ORG, **kw))


# ─── 1. a second edit on the same day ─────────────────────────────────────


def test_a_second_edit_on_the_same_day_is_applied_when_the_record_was_read():
    db = _db(_linha("CA0001", data_atualizacao="2026-11-02", sincronizado_em=DIA_SEGUINTE))  # `todos` re-reads the vitrine
    rep = _detalhes(db, _Vista(_im("CA0001")), escopo="todos")
    assert _row(db, "CA0001")["valor_venda"] == 200.0 and (rep.atualizados, rep.inalterados) == (1, 0)


def test_the_change_signal_rereads_a_code_last_read_on_the_day_of_its_edit_then_settles():
    db = _db(_linha("CA0001", data_atualizacao="2026-11-02", sincronizado_em=MESMO_DIA))
    a = _Vista(_im("CA0001"))
    _detalhes(db, a, escopo="vitrine")
    assert a.lidos == ["CA0001"] and _row(db, "CA0001")["valor_venda"] == 200.0
    _detalhes(db, a, escopo="vitrine")  # read after the day was over: nothing can have been missed
    assert a.lidos == ["CA0001"]


def test_an_identical_record_is_still_counted_unchanged():
    db = _db(_linha("CA0001", data_atualizacao="2026-10-01"))
    a = _Vista(_im("CA0001"))
    _detalhes(db, a, escopo="todos")
    rep = _detalhes(db, a, escopo="todos")
    assert (rep.atualizados, rep.inalterados, rep.upserted) == (0, 1, 0)


def test_a_paused_imovel_with_no_other_change_is_unchanged_and_stays_hidden():
    class _SemSinal(_Vista):  # listar failing: every code is walked, the paused one included
        async def list_changed_since(self, since, **_kw):
            raise VistaUpstreamError(500, "boom", "/imoveis/listar")

    db = _db(_linha("CA0001", data_atualizacao="2026-10-01"))
    db.set_table_data("imovel_ref_avisos", [_aviso("CA0001")])
    a = _SemSinal(_im("CA0001"))
    _detalhes(db, a, escopo="todos")
    rep = _detalhes(db, a, escopo="todos")
    assert (rep.atualizados, rep.inalterados) == (0, 1) and _row(db, "CA0001")["exibir_no_site"] is False


# ─── 2. the pause fails closed ────────────────────────────────────────────


def _aviso(codigo):
    return {"id": f"a-{codigo}", "org_id": str(ORG), "codigo_canonical": codigo, "tipo": "ref_sumiu_no_vista", "status": "pendente",
            "exibir_antes": True, "notas": [], "created_at": "2026-11-01T00:00:00+00:00"}


@pytest.mark.parametrize("caminho", ["listar", "detalhes", "codigo"])
def test_an_unreadable_notices_table_never_unhides_a_paused_imovel(caminho):
    db = _db(_linha("CA0001", exibir_no_site=False), _linha("CA0002"))
    db.avisos_ilegiveis = True
    a = _Vista(_im("CA0001"), _im("CA0002"))
    if caminho == "codigo":
        saida = asyncio.run(_svc(db, a).refresh_codigo(ORG, "CA0001"))
        rep = saida.report
        assert saida.mudancas == {}  # nothing was written, nothing is claimed
    else:
        rep = _listar(db, a) if caminho == "listar" else _detalhes(db, a, escopo="todos")
        assert _row(db, "CA0002")["valor_venda"] == 200.0  # a visible imóvel is still refreshed
        assert rep.upserted == 1 and rep.atualizados == 1
    linha = _row(db, "CA0001")
    assert linha["exibir_no_site"] is False
    assert linha["data_atualizacao"] == "2026-10-01"  # not marked as read: the next run takes it again
    assert rep.retidos_codigos == ["CA0001"] and rep.status_final == "incompleto"
    assert db.rpc_calls == [], "a run that held a row back must not sweep it as absent"


# ─── 3. a failed detalhes read never blanks detail-only columns ───────────


def _completa(codigo):
    return _linha(codigo, caracteristicas=["piscina"], caracteristicas_raw={"Piscina": "Sim"}, descricao_web="Texto", numero="12",
                  empreendimento="Cond X", valor_iptu=450.0, vista_raw={"Numero": "12"}, corretores=[{"codigo": "7", "nome": "Ana", "fone": "11"}],
                  finalidades=["aluguel", "venda"])


def test_a_failed_detalhes_read_keeps_the_detail_only_columns_and_applies_the_listing():
    db = _db(_completa("CA0001"))
    a = _Vista(_im("CA0001", caracteristicas=frozenset({"piscina"}), vista_raw={"ValorVenda": "200"}))
    a.falham = {"CA0001"}
    rep = _listar(db, a)
    linha = _row(db, "CA0001")
    assert rep.detalhes_failed == ["CA0001"] and linha["valor_venda"] == 200.0
    assert linha["caracteristicas"] == ["piscina"] and linha["caracteristicas_raw"] == {"Piscina": "Sim"}
    assert (linha["descricao_web"], linha["numero"], linha["empreendimento"], linha["valor_iptu"]) == ("Texto", "12", "Cond X", 450.0)
    assert linha["exibir_no_site"] is True and linha["finalidades"] == ["aluguel", "venda"]
    assert linha["corretores"][0]["fone"] == "11" and linha["vista_raw"] == {"Numero": "12", "ValorVenda": "200"}
    # the date is the version whose DETAILS we hold, so the change signal still sees this code as pending
    assert linha["data_atualizacao"] == "2026-10-01"


def test_a_failed_read_of_a_same_day_edit_is_retried_by_the_next_listing_run():
    db = _db(_linha("CA0001", data_atualizacao="2026-11-02", sincronizado_em=MESMO_DIA))
    a = _Vista(_im("CA0001", numero="7"))
    a.falham = {"CA0001"}
    _listar(db, a)
    a.falham = set()
    _listar(db, a)  # the dates are equal: only the untouched read stamp says the details are still missing
    assert _row(db, "CA0001")["numero"] == "7"


def test_a_new_imovel_whose_detalhes_failed_is_stored_and_read_again_by_the_next_run():
    db = _db(_linha("CA0001", data_atualizacao="2026-11-02", sincronizado_em=DIA_SEGUINTE, valor_venda=200.0))
    a = _Vista(_im("CA0001"), _im("CA0009", numero="9"))
    a.falham = {"CA0009"}
    _listar(db, a)
    assert _row(db, "CA0009")["valor_venda"] == 200.0 and _row(db, "CA0009")["numero"] is None
    a.falham = set()
    _detalhes(db, a, escopo="vitrine")
    assert "CA0009" in a.lidos and _row(db, "CA0009")["numero"] == "9"


def test_a_record_vista_answers_without_details_does_not_blank_them_either():
    """Listed, but detalhes answers 404: there are no details to read, which is not a failure and not a reason to blank ours."""
    db = _db(_completa("CA0001"))
    a = _Vista(_im("CA0001", vista_raw={"Codigo": "CA0001", "ValorVenda": "200"}))
    a.sem_detalhes = {"CA0001"}
    rep = _listar(db, a)
    linha = _row(db, "CA0001")
    assert rep.detalhes_failed == [] and linha["valor_venda"] == 200.0
    assert linha["caracteristicas"] == ["piscina"] and linha["numero"] == "12"


# ─── 4. the watermark never passes over a failed code ─────────────────────


def _dois_atrasados():
    """CA0002 moved on; CA0001 (edited 10-20) and CA0005 (new, 10-20) are behind the newest date the mirror holds."""
    db_linhas = (_linha("CA0001", data_atualizacao="2026-10-01"), _linha("CA0002", data_atualizacao="2026-11-02", sincronizado_em=DIA_SEGUINTE))
    a = _Vista(_im("CA0001", data_atualizacao=date(2026, 10, 20)), _im("CA0002"), _im("CA0005", data_atualizacao=date(2026, 10, 20)))
    return db_linhas, a


def test_a_code_an_earlier_run_failed_on_is_retried_although_newer_ones_landed():
    linhas, a = _dois_atrasados()
    db = _db(*linhas, execucoes=[
        {"status": "ok", "iniciado_em": "2026-10-19T12:00:00+00:00"},
        {"status": "incompleto", "iniciado_em": "2026-11-02T12:00:00+00:00"},
    ])
    rep = _detalhes(db, a, escopo="vitrine")
    assert sorted(a.lidos) == ["CA0001", "CA0005"] and rep.novos == 1  # CA0002 is settled: no call for it
    assert _row(db, "CA0001")["data_atualizacao"] == "2026-10-20"


def test_a_run_of_another_scope_does_not_vouch_for_this_one():
    linhas, a = _dois_atrasados()
    linhas = ({**linhas[0], "status": "Vendido"}, linhas[1])
    db = _db(*linhas, execucoes=[
        {"status": "ok", "iniciado_em": "2026-10-19T12:00:00+00:00"},
        {"status": "ok", "escopo": "vitrine", "iniciado_em": "2026-11-02T12:00:00+00:00"},
    ])
    _detalhes(db, a, escopo="resto")
    assert a.lidos == ["CA0001"]


def test_with_failed_runs_and_no_complete_one_everything_is_walked():
    linhas, a = _dois_atrasados()
    db = _db(*linhas, execucoes=[{"status": "incompleto", "iniciado_em": "2026-11-02T12:00:00+00:00"}])
    rep = _detalhes(db, a, escopo="vitrine")
    assert {"CA0001", "CA0002"} <= set(a.lidos) and "sinal" not in rep.chamadas


def test_a_complete_recent_run_keeps_the_signal_cheap():
    db = _db(_linha("CA0002", data_atualizacao="2026-11-02", sincronizado_em=DIA_SEGUINTE),
             execucoes=[{"status": "ok", "caminho": "listar", "escopo": "vitrine", "iniciado_em": DIA_SEGUINTE}])
    a = _Vista(_im("CA0002"))
    rep = _detalhes(db, a, escopo="vitrine")
    assert a.lidos == [] and rep.chamadas == {"sinal": 1}
