"""Unpublished, sold and suspended imóveis in the catalog sync (owner 2026-12-21): they come in or are followed, they are never
"removed from Vista", and they never reach anyone who offers imóveis.

Synthetic data, Fake Vista adapter, MockSupabaseClient whose sweep behaves like migration 064."""
from __future__ import annotations

import asyncio

import pytest
from noctusai_lib.integrations.vista.client import VistaUpstreamError

from tests.services.test_imoveis_sync_detalhes import ORG, _linha, _reg, _svc
from tests.services.test_imoveis_sync_integridade import DIA_SEGUINTE, _aviso, _DbAvisos, _detalhes, _im, _listar, _row, _Vista


class _Db(_DbAvisos):
    recusou = False

    def rpc(self, name, params=None):
        if name != "sweep_imovel_registry":
            return super().rpc(name, params)
        self.rpc_calls.append((name, params))
        outer = self

        class _R:
            def execute(self):
                presentes = {r["codigo"].upper() for r in outer.table("imoveis").select("*").execute().data
                             if (r.get("sincronizado_em") or "") >= params["p_run_at"]}
                registro = outer.table("imovel_registry").select("*").execute().data
                ativos = [r["codigo_canonical"] for r in registro if r["ativo_no_vista"]]
                ausentes = [c for c in ativos if c not in presentes]
                if len(ausentes) > 50 and len(ausentes) * 100 > 20 * len(ativos):
                    outer.recusou = True
                    raise RuntimeError("sweep_imovel_registry refused")
                for c in [r["codigo_canonical"] for r in registro]:
                    patch = ({"ativo_no_vista": True, "delistado_em": None} if c in presentes
                             else {"ativo_no_vista": False, "delistado_em": params["p_run_at"]} if c in ausentes else None)
                    if patch:
                        outer.table("imovel_registry").update(patch).eq("codigo_canonical", c).execute()
                return type("D", (), {"data": [{"marcados_ativos": len(presentes), "marcados_delistados": len(ausentes)}]})()
        return _R()


def _db(*mirror, registry=None, avisos=()):
    db = _Db()
    db.set_table_data("imoveis", [dict(r) for r in mirror])
    db.set_table_data("imovel_registry", [dict(r) for r in (registry if registry is not None else [_reg(r["codigo"]) for r in mirror])])
    for t in ("vista_divergencias_config", "imovel_campo_conflitos", "imovel_captacao", "imovel_dados", "julia_proprietarios_contatos",
              "imovel_historico", "imoveis_sync_execucoes"):
        db.set_table_data(t, [])
    db.set_table_data("imovel_ref_avisos", [dict(a) for a in avisos])
    return db


def _tabela(db, nome):
    return db.table(nome).select("*").execute().data


def _lida(codigo, **kw):
    """A mirror row that already agrees with `_im(codigo)` and was read after its day was over."""
    return _linha(codigo, **{"data_atualizacao": "2026-11-02", "sincronizado_em": DIA_SEGUINTE, "valor_venda": 200.0, **kw})


# ─── what comes in ────────────────────────────────────────────────────────


def test_unpublished_codes_for_sale_or_rent_come_in_hidden_and_the_archive_does_not():
    db = _db(_linha("CA0001"))
    a = _Vista(
        _im("CA0001"), _im("CA0002", exibir_no_site=False), _im("EMP0003", status="Venda e Aluguel", categoria="Empreendimento", exibir_no_site=False),
        _im("CA0004", status="Vendido"), _im("CA0005", status="Suspenso", exibir_no_site=False), _im("CA0006", status="Pendente"),
    )
    rep = _listar(db, a)
    assert {r["codigo"]: r["exibir_no_site"] for r in _tabela(db, "imoveis")} == {"CA0001": True, "CA0002": False, "EMP0003": False}
    assert rep.novos == 2 and rep.status_final == "ok" and sorted(rep.novos_vista_codigos) == ["CA0002", "EMP0003"]


def test_the_change_signal_brings_a_new_unpublished_code_but_not_a_new_sold_one():
    db = _db(_lida("CA0001"))
    a = _Vista(_im("CA0001"), _im("CA0002", exibir_no_site=False), _im("CA0004", status="Vendido"))
    rep = _detalhes(db, a, escopo="vitrine")
    assert a.lidos == ["CA0002"] and rep.descobertos == ["CA0002"] and _row(db, "CA0002")["exibir_no_site"] is False


def test_discovery_does_not_import_a_code_that_is_not_for_sale_or_rent():
    db = _db(_lida("CA0001"))
    a = _Vista(_im("CA0001"), _im("CA0004", status="Vendido"))

    async def achou(_adapter, _conhecidos, _report):
        return {"CA0004": None}

    rep = asyncio.run(_svc(db, a).sync_detalhes(ORG, descobridores=[achou]))
    assert [r["codigo"] for r in _tabela(db, "imoveis")] == ["CA0001"] and rep.descobertos == [] and rep.novos == 0


def test_vista_not_saying_whether_a_new_code_is_published_keeps_it_hidden():
    db = _db(_linha("CA0001"))
    _listar(db, _Vista(_im("CA0001", exibir_no_site=None), _im("CA0002", exibir_no_site=None)))
    assert _row(db, "CA0001")["exibir_no_site"] is True  # what the mirror already knew stands
    assert _row(db, "CA0002")["exibir_no_site"] is False


# ─── a held code is followed whatever its status becomes ──────────────────


@pytest.mark.parametrize("status", ["Vendido", "Alugado Terceiros", "Suspenso", "Pendente"])
def test_a_status_change_reaches_a_code_we_hold_even_with_the_same_date(status):
    db = _db(_lida("CA0001"), _lida("CA0002"))
    a = _Vista(_im("CA0001"), _im("CA0002", status=status))
    rep = _listar(db, a)
    assert _row(db, "CA0002")["status"] == status and a.lidos == ["CA0002"] and rep.atualizados == 1
    assert {r["codigo_canonical"]: r["ativo_no_vista"] for r in _tabela(db, "imovel_registry")} == {"CA0001": True, "CA0002": True}
    assert _tabela(db, "imovel_ref_avisos") == []


def test_a_run_where_nothing_changed_reads_no_details():
    codigos = [f"CA{n:04d}" for n in range(1, 121)]
    vendidos = [f"CA{n:04d}" for n in range(200, 261)]
    db = _db(*[_lida(c) for c in codigos], *[_lida(c, status="Vendido") for c in vendidos])
    a = _Vista(*[_im(c) for c in codigos], *[_im(c, status="Vendido") for c in vendidos])
    rep = _listar(db, a)
    assert a.lidos == [] and (rep.inalterados, rep.atualizados, rep.upserted) == (181, 0, 0) and rep.status_final == "ok"
    assert rep.chamadas == {"listar": 3 + 2}  # 120 for sale = 3 pages; 61 held codes no longer for sale = 2 lots of codes
    assert all(r["ativo_no_vista"] for r in _tabela(db, "imovel_registry"))


# ─── "not published" is not "removed" ─────────────────────────────────────


def test_a_run_keeps_an_unpublished_imovel_active_and_hidden_and_still_delists_a_gone_one():
    db = _db(_linha("CA0001"), _linha("CA0002"), _linha("CA0003"))
    rep = _listar(db, _Vista(_im("CA0001"), _im("CA0002", exibir_no_site=False)))  # CA0003 deleted in Vista
    assert {r["codigo_canonical"]: r["ativo_no_vista"] for r in _tabela(db, "imovel_registry")} == {"CA0001": True, "CA0002": True, "CA0003": False}
    assert _row(db, "CA0002")["exibir_no_site"] is False and _row(db, "CA0002")["valor_venda"] == 200.0
    assert [x["codigo_canonical"] for x in _tabela(db, "imovel_ref_avisos")] == ["CA0003"]
    assert rep.pausados_codigos == ["CA0003"] and rep.status_final == "ok"


def test_the_sync_heals_a_code_wrongly_marked_removed_and_closes_its_notice():
    db = _db(
        _linha("CA0001"), _linha("CA0002", exibir_no_site=False), _linha("CA0003", exibir_no_site=False), _linha("CA0004", exibir_no_site=False),
        registry=[_reg("CA0001"), _reg("CA0002", ativo=False), _reg("CA0003", ativo=False), _reg("CA0004", ativo=False)],
        avisos=[_aviso("CA0002"), _aviso("CA0003"), {**_aviso("CA0004"), "status": "confirmada_sumiu"}],
    )
    _listar(db, _Vista(_im("CA0001"), _im("CA0002", exibir_no_site=False), _im("CA0003", status="Vendido"), _im("CA0004", exibir_no_site=False)))
    assert all(r["ativo_no_vista"] and r["delistado_em"] is None for r in _tabela(db, "imovel_registry"))
    assert _row(db, "CA0003")["status"] == "Vendido"
    assert {r["codigo_canonical"]: r["status"] for r in _tabela(db, "imovel_ref_avisos")} == {
        "CA0002": "restaurada", "CA0003": "restaurada", "CA0004": "confirmada_sumiu"}  # a human's answer is not overruled


def test_a_paused_code_that_comes_back_published_still_waits_for_a_human():
    db = _db(_linha("CA0001"), _linha("CA0002", exibir_no_site=False), registry=[_reg("CA0001"), _reg("CA0002", ativo=False)], avisos=[_aviso("CA0002")])
    _listar(db, _Vista(_im("CA0001"), _im("CA0002")))
    [aviso] = _tabela(db, "imovel_ref_avisos")
    assert aviso["status"] == "pendente" and aviso["notas"][-1]["tipo"] == "reapareceu" and _row(db, "CA0002")["exibir_no_site"] is False


# ─── the removal safeguards ───────────────────────────────────────────────


def test_an_absent_code_that_cannot_be_checked_postpones_the_sweep():
    db = _db(_linha("CA0001"), _linha("CA0002"))
    a = _Vista(_im("CA0001"))
    a.falham = {"CA0002"}
    rep = _listar(db, a)
    assert db.rpc_calls == [] and rep.status_final == "incompleto"
    assert _row(db, "CA0002", "imovel_registry", "codigo_canonical")["ativo_no_vista"] is True


def test_a_failed_lot_of_held_codes_postpones_the_sweep():
    class _LoteCai(_Vista):
        async def list_imoveis(self, **kw):
            if "Codigo" in (kw.get("filter_") or {}):
                raise VistaUpstreamError(500, "boom", "/imoveis/listar")
            return await super().list_imoveis(**kw)

    db = _db(_linha("CA0001"), _linha("CA0002"))
    rep = _listar(db, _LoteCai(_im("CA0001")))
    assert db.rpc_calls == [] and rep.status_final == "incompleto"


def test_the_mass_removal_breaker_still_refuses_and_costs_no_per_code_walk():
    codigos = [f"CA{n:04d}" for n in range(1, 81)]
    db = _db(*[_linha(c) for c in codigos])
    a = _Vista(_im("CA0001"))  # Vista lost 79 of 80
    rep = _listar(db, a)
    assert db.recusou and a.lidos == ["CA0001"] and rep.registry_failures
    assert all(r["ativo_no_vista"] for r in _tabela(db, "imovel_registry")) and _tabela(db, "imovel_ref_avisos") == []


def test_many_unpublished_imoveis_do_not_trip_the_breaker():
    ocultos = [f"CA{n:04d}" for n in range(1, 61)]
    db = _db(_linha("CA0100"), *[_linha(c, exibir_no_site=False) for c in ocultos])
    rep = _listar(db, _Vista(_im("CA0100"), *[_im(c, exibir_no_site=False) for c in ocultos]))
    assert not db.recusou and rep.status_final == "ok" and all(r["ativo_no_vista"] for r in _tabela(db, "imovel_registry"))


# ─── who may never see one ────────────────────────────────────────────────

FORA = [{"exibir_no_site": False, "status": "Venda"}, {"exibir_no_site": True, "status": "Vendido"}, {"exibir_no_site": None, "status": "Suspenso"}]


@pytest.mark.parametrize("campos", FORA)
def test_julia_and_the_showcase_never_offer_it(campos):
    from app.services.imoveis_service import ImovelSyncService
    from app.services.julia_catalogo_service import EspelhoCatalogo, publicado

    linha = _linha("CA0002", finalidades=["venda"], **campos)
    assert publicado(linha) is False and ImovelSyncService._e_vitrine(linha) is False
    assert EspelhoCatalogo(_db(linha), ORG).um("CA0002") is None


def test_julias_development_answer_and_shelf_report_skip_it():
    from app.services import julia_ferramentas_service as ferramentas
    from app.services import julia_relatorios_service as relatorios

    linhas = [_linha(f"CA{n:04d}", empreendimento="Cond X", categoria="Casa", finalidades=["venda"], **c)
              for n, c in enumerate([{}, *FORA])]
    db = _db(*linhas)
    assert "status" in ferramentas.COLUNAS_EMPREENDIMENTO  # `publicado` needs it on the row
    assert [r["codigo"] for r in relatorios._prateleira(db, ORG, "compra")] == ["CA0000"]


def test_the_swap_job_never_offers_it():
    from app.modules.permutas import adapter
    from app.modules.permutas.vista_sync import sincronizar_vista

    db = _db(*[_linha(f"CA{n:04d}", aceita_permuta=True, **c) for n, c in enumerate([{}, *FORA])])
    db.set_table_data("permuta_ativos", [])
    sincronizar_vista(db, ORG)
    assert [a["imovel_codigo"] for a in _tabela(db, "permuta_ativos")] == ["CA0000"]
    assert adapter.motivo_indisponivel({"codigo": "X", "status": "Vendido"}, None) == adapter.INDISPONIVEL_FORA_DO_MERCADO


def test_a_condominios_listing_count_skips_what_is_off_the_market():
    from app.modules.condominios import service as condominios

    db = _db(*[_linha(c, status=s, valor_venda=100.0) for c, s in (("CA0001", "Venda"), ("CA0002", "Vendido"))])
    db.set_table_data("imovel_dados", [{"org_id": str(ORG), "codigo": c, "condominio_id": "c1"} for c in ("CA0001", "CA0002")])
    db.set_table_data("condominio_aliases", [])
    stats, _ = condominios._stats(db, ORG)
    assert (stats["c1"]["imoveis"], stats["c1"]["ativos"]) == (2, 1)


# ─── the catalog list ─────────────────────────────────────────────────────

NA_VITRINE = 'status.in.("Venda","Aluguel","Venda e Aluguel"),fonte.eq.manual'
FORA_DELA = 'status.is.null,status.not.in.("Venda","Aluguel","Venda e Aluguel")'
SEM_EMPREENDIMENTO = "categoria.is.null,categoria.neq.Empreendimento"


class _Escuta(_Db):
    """Records the clauses put on the catalog query: the mock's `or_` matches everything, so the expression itself is the evidence."""

    def __init__(self):
        super().__init__()
        self.vistos: list[tuple[str, object]] = []

    def table(self, name):
        tabela = super().table(name)
        if name != "imoveis_catalogo":
            return tabela
        original_select = tabela.select

        def select(*a, **k):
            q = original_select(*a, **k)
            original_or, original_eq = q.or_, q.eq
            q.or_ = lambda expr: (self.vistos.append(("or", expr)), original_or(expr))[1]
            q.eq = lambda col, val: (self.vistos.append((col, val)), original_eq(col, val))[1]
            return q

        tabela.select = select
        return tabela


@pytest.mark.parametrize("pedido,clausulas,iguais", [
    ({}, [NA_VITRINE, SEM_EMPREENDIMENTO], {}),
    ({"situacao": "indisponiveis"}, [FORA_DELA, SEM_EMPREENDIMENTO], {"fonte": "vista"}),
    ({"tipo": "empreendimentos"}, [NA_VITRINE], {"categoria": "Empreendimento"}),
    ({"situacao": "todos", "tipo": "todos"}, [], {}),
    ({"status": "Vendido"}, [SEM_EMPREENDIMENTO], {"status": "Vendido"}),  # asking for a status is asking for it
    ({"categoria": "Empreendimento"}, [NA_VITRINE], {"categoria": "Empreendimento"}),
])
def test_the_catalog_opens_on_what_is_on_the_market(pedido, clausulas, iguais):
    from app.services.imoveis_service import ImoveisService

    db = _Escuta()
    db.set_table_data("imoveis_catalogo", [])
    ImoveisService(db).list(ORG, **pedido)
    assert [e for c, e in db.vistos if c == "or"] == clausulas
    assert {c: v for c, v in db.vistos if c not in ("or", "org_id")} == iguais
