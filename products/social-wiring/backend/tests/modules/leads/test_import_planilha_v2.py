"""History import v2 against SYNTHETIC workbooks (openpyxl, built here — never real data, no real names/phones/staff).

Covers: a header-less late tab, the new layout (venda/locação + temperatura + plano), a 2024-style tab skipped by ``anos``,
canal/atendente alias mapping (SENSEYS = tráfego pago), the dedupe merge against automatic leads, idempotent re-import,
unparseable rows flagged for review, and the per-tab dry-run counts.
"""
from __future__ import annotations

import io
from datetime import date
from uuid import UUID

import openpyxl

from noctusai_lib.testing import MockSupabaseClient

from app.modules.leads.importer import import_service
from app.modules.leads.services import atendentes_service, dimensions_service

ORG = UUID("00000000-0000-4000-8000-0000000000a1")
PHONE_A, PHONE_B, PHONE_C = "11911110001", "11911110002", "11911110003"
ATENDENTE = "Atendente Sintetico"


def _db():
    return MockSupabaseClient().schema("social_wiring")


def _workbook(builders: dict) -> bytes:
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for name, rows in builders.items():
        ws = wb.create_sheet(name)
        for r in rows:
            ws.append(r)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


# the 2026 layout: DATA, CODIGO, ORIGEM, NOVO/RETORNO, VENDA/LOCACAO, CLIENTE, CONTATO, CORRETOR, PLANO, TEMPERATURA, OBS
NEW_LAYOUT = [
    ["DATA", "CODIGO", "ORIGEM", "NOVO/RETORNO", "VENDA/LOCAÇÃO", "CLIENTE", "CONTATO", "CORRETOR", "PLANO", "TEMPERATURA", "OBS"],
    [date(2026, 3, 2), "ONE0001", "ZAP/ATTEND", "NOVO", "VENDA", "Cliente Um", PHONE_A, "CORRETOR UM", "DESTAQUE", "QUENTE", "obs"],
    [date(2026, 3, 3), "ONE0002", "SITE", "RETORNO", "LOCAÇÃO", "Cliente Dois", PHONE_B, "CORRETOR UM", "TRIPLO DESTAQUE", "FRIO", None],
    [date(2026, 3, 4), "ONE0003", "SENSEYS", "NOVO", "VENDA", "Cliente Tres", PHONE_C, "CORRETOR DOIS", None, None, None],
]
# a late tab with NO header row at all and no origem column: DATA, CODIGO, NOME, CONTATO, CORRETOR
HEADERLESS = [
    [date(2026, 11, 2), "ONE0010", "Cliente Quatro", "11911110004", "CORRETOR DOIS"],
    [date(2026, 11, 3), "ONE0011", "Cliente Cinco", "11911110005", "CORRETOR UM"],
]
# a 2024-style tab: whole tab is another year
TAB_2024 = [
    ["DATA", "CODIGO", "ORIGEM", "CLIENTE", "CONTATO", "CONSULTOR"],
    ["01.07.24", "ONE0900", "SITE", "Cliente Seis", "11911110006", "CORRETOR UM"],
]


def _by_tab(result, name):
    return next(t for t in result["tabs"] if t["sheet"] == name)


class TestPreviewPerTab:
    def test_counts_per_tab_and_the_2024_tab_contributes_nothing(self):
        wb = _workbook({"MARCO_26": NEW_LAYOUT, "NOVEMBRO_26": HEADERLESS, "JULHO_24": TAB_2024})
        res = import_service.preview(_db(), ORG, wb, "t.xlsx", anos=(2025, 2026))
        assert res["rows_new"] == 5 and res["rows_merged"] == 0
        assert _by_tab(res, "MARCO_26")["insert"] == 3
        assert _by_tab(res, "NOVEMBRO_26")["insert"] == 2
        assert _by_tab(res, "JULHO_24")["insert"] == 0 and _by_tab(res, "JULHO_24")["fora_do_periodo"] == 1
        assert res["rows_fora_do_periodo"] == 1

    def test_year_agnostic_all_years_when_anos_is_none(self):
        wb = _workbook({"JULHO_24": TAB_2024})
        res = import_service.preview(_db(), ORG, wb, "t.xlsx", anos=None)
        assert res["rows_new"] == 1


class TestShapesAndMapping:
    def _commit(self, client=None):
        client = client or _db()
        wb = _workbook({"MARCO_26": NEW_LAYOUT, "NOVEMBRO_26": HEADERLESS})
        import_service.commit(client, ORG, wb, "t.xlsx", anos=(2025, 2026))
        rows = {r["codigo_imovel"]: r for r in client.table("leads").select("*").execute().data}
        return client, rows

    def test_new_columns_are_read(self):
        _, rows = self._commit()
        assert rows["ONE0001"]["transacao"] == "venda" and rows["ONE0001"]["temperatura"] == "quente"
        assert rows["ONE0001"]["anuncio_tier"] == "destaque"
        assert rows["ONE0002"]["transacao"] == "locacao" and rows["ONE0002"]["anuncio_tier"] == "triplo_destaque"
        assert rows["ONE0002"]["tipo_lead"] == "retorno"

    def test_headerless_tab_has_no_origem_and_keeps_name_and_corretor(self):
        _, rows = self._commit()
        r = rows["ONE0010"]
        assert r["origem_raw"] in (None, "")  # the name is NOT misread as the origem
        assert r["corretor_raw"] == "CORRETOR DOIS"
        assert r["contato_norm"]

    def test_senseys_is_paid_traffic_the_same_canal_as_meta_lead_ads(self):
        client, rows = self._commit()
        sources = {s["id"]: s["slug"] for s in dimensions_service.list_sources(client, ORG)}
        assert sources[rows["ONE0003"]["origem_id"]] == "meta-lead-ads"
        assert not any(s == "senseys" for s in sources.values())

    def test_composite_origem_splits_canal_and_atendente(self):
        client = _db()
        dimensions_service.ensure_default_dimensions(client, ORG)
        att = atendentes_service.create_atendente(client, ORG, nome=ATENDENTE)
        atendentes_service.create_alias(client, ORG, alias="ATTEND", atendente_id=UUID(att["id"]))
        wb = _workbook({"MARCO_26": NEW_LAYOUT})
        import_service.commit(client, ORG, wb, "t.xlsx", anos=(2026,))
        rows = {r["codigo_imovel"]: r for r in client.table("leads").select("*").execute().data}
        zap = rows["ONE0001"]
        sources = {s["id"]: s["slug"] for s in dimensions_service.list_sources(client, ORG)}
        assert sources[zap["origem_id"]] == "zap" and zap["atendente_id"] is not None
        # plain "SITE" is the canal only
        assert rows["ONE0002"]["atendente_id"] is None


class TestDedupeMerge:
    def _auto_lead(self, client, phone, day, **extra):
        dimensions_service.ensure_default_dimensions(client, ORG)
        meta = next(s for s in dimensions_service.list_sources(client, ORG) if s["slug"] == "meta-lead-ads")
        row = {
            "id": f"aaaaaaaa-0000-4000-8000-{abs(hash(phone + day)) % 10**12:012d}", "org_id": str(ORG), "data_entrada": day,
            "origem_id": meta["id"], "external_source": "meta-lead-ads", "external_lead_id": f"ext-{phone}",
            "contato_norm": phone if phone.startswith("55") else "55" + phone, "tipo_lead": "desconhecido", "codigo_imovel": None,
            "nome": None, "source_sheet": None, "source_row": None, "needs_review": False,
        }
        row.update(extra)
        client.table("leads").insert(row).execute()
        return row

    def test_same_phone_within_a_day_merges_keeps_external_id_and_fills_empty(self):
        client = _db()
        auto = self._auto_lead(client, PHONE_A, "2026-03-03")  # one day off the sheet row
        wb = _workbook({"MARCO_26": NEW_LAYOUT})
        res = import_service.preview(client, ORG, wb, "t.xlsx", anos=(2026,))
        assert _by_tab(res, "MARCO_26")["merge"] == 1 and res["rows_merged"] == 1 and res["rows_new"] == 2
        import_service.commit(client, ORG, wb, "t.xlsx", anos=(2026,))
        rows = client.table("leads").select("*").execute().data
        assert len(rows) == 3  # merged, not duplicated
        merged = next(r for r in rows if r["id"] == auto["id"])
        assert merged["external_lead_id"] == auto["external_lead_id"]
        assert merged["codigo_imovel"] == "ONE0001" and merged["source_sheet"] == "MARCO_26"

    def test_two_days_apart_does_not_merge(self):
        client = _db()
        self._auto_lead(client, PHONE_A, "2026-03-05")
        res = import_service.preview(client, ORG, _workbook({"MARCO_26": NEW_LAYOUT}), "t.xlsx", anos=(2026,))
        assert res["rows_merged"] == 0 and res["rows_new"] == 3

    def test_one_automatic_lead_absorbs_exactly_one_sheet_row(self):
        client = _db()
        self._auto_lead(client, PHONE_A, "2026-03-02")
        two = [NEW_LAYOUT[0], NEW_LAYOUT[1], [date(2026, 3, 2), "ONE0009", "SITE", "NOVO", "VENDA", "Cliente Um", PHONE_A, "CORRETOR UM", None, None, None]]
        res = import_service.preview(client, ORG, _workbook({"MARCO_26": two}), "t.xlsx", anos=(2026,))
        assert res["rows_merged"] == 1 and res["rows_new"] == 1

    def test_reimport_is_idempotent(self):
        client = _db()
        wb = _workbook({"MARCO_26": NEW_LAYOUT})
        import_service.commit(client, ORG, wb, "t.xlsx", anos=(2026,))
        first = len(client.table("leads").select("id").execute().data)
        res = import_service.preview(client, ORG, wb, "t.xlsx", anos=(2026,))
        assert res["rows_new"] == 0 and res["rows_merged"] == 0
        import_service.commit(client, ORG, wb, "t.xlsx", anos=(2026,))
        assert len(client.table("leads").select("id").execute().data) == first


class TestReview:
    def test_unparseable_contact_goes_to_review(self):
        rows = [NEW_LAYOUT[0], [date(2026, 3, 2), "ONE0001", "SITE", "NOVO", "VENDA", "Cliente Um", "sem telefone", "CORRETOR UM", None, None, None]]
        res = import_service.preview(_db(), ORG, _workbook({"MARCO_26": rows}), "t.xlsx", anos=(2026,))
        assert res["rows_review"] == 1


class TestReferenceMatrix:
    def test_fechamento_matrix_is_read_and_stored_for_reconciliation(self):
        fechamento = [
            ["CANAL", "JANEIRO", "FEVEREIRO", "TOTAL"], ["ZAP", 3, 2, 5], ["SITE", 1, 0, 1], ["TOTAL", 4, 2, 6],
        ]
        client = _db()
        wb = _workbook({"MARCO_26": NEW_LAYOUT, "FECHAMENTO 2026": fechamento})
        res = import_service.preview(client, ORG, wb, "t.xlsx", anos=(2026,))
        assert res["referencia_linhas"] >= 3
        import_service.commit(client, ORG, wb, "t.xlsx", anos=(2026,))
        ref = client.table("lead_fechamento_referencia").select("*").execute().data
        assert {(r["mes"], r["origem_raw"], r["quantidade"]) for r in ref} >= {(1, "ZAP", 3), (2, "ZAP", 2), (1, "SITE", 1)}
        assert not any(r["origem_raw"].upper() == "TOTAL" for r in ref)
