"""Financiamento / Escritura — the deal's closing paperwork (078).

WHAT THESE PIN
--------------
- 🔴 the tab is a screen, not a store (migration 435): the person's papers
  (certidão de casamento, IR, FGTS...) land in the PERSON box
  (`cliente_documentos`, the deal kept as provenance) and the deal's own
  papers (ITBI, proposta/contrato) in `atendimento_documentos`; the tab
  lists both plus legacy deal rows not yet moved, never a file twice;
- `situacao` is three-valued — "pendente" is not "recusado";
- 🔴 every CONTENT read appends to the access log, and listing metadata does
  NOT. An imposto de renda com recibo de entrega is a person's full declared
  income; who opened it has to be answerable;
- a soft-deleted document keeps its access log, including its own delete
  entry — soft delete is not erasure;
- the FGTS documents are a distinct GROUP, so the UI cannot render one set in
  the other's section.

Auth is not re-tested here — `test_auth_boundary.py` enumerates every mounted
card_hub route and asserts a strict 401 on each.
"""
from __future__ import annotations

from uuid import uuid4

import pytest

from noctusai_lib.primitives.exceptions import ValidationError_

from app.modules.card_hub import financiamento_service as svc
from tests.modules.card_hub.conftest import ORG_ID, cliente_row, documento_tipo_row

PDF = ("ir.pdf", b"%PDF-1.7 fake", "application/pdf")


def _auth() -> dict:
    return {"Authorization": "Bearer test-token"}


def _atendimento(aid: str, cliente_id: str) -> dict:
    return {
        "id": aid,
        "org_id": ORG_ID,
        "cliente_id": cliente_id,
        "lead_id": None,
        "meta_ads_lead_id": None,
        "status": "aberta",
        "substituida_por": None,
        "arquivado": False,
        "titulo": "Compra do apto",
        "created_at": "2026-01-01T00:00:00+00:00",
        "closed_at": None,
    }


def _seed(scoped):
    cid, aid = str(uuid4()), str(uuid4())
    scoped.set_table_data("clientes", [cliente_row(cid, nome="Luciano")])
    scoped.set_table_data("atendimentos", [_atendimento(aid, cid)])
    scoped.set_table_data("atendimento_financiamento", [])
    scoped.set_table_data("atendimento_documentos", [])
    scoped.set_table_data("atendimento_documento_acessos", [])
    # The person box (migration 435): the person tipos of this tab are
    # `cliente_documento_tipos` rows, stored in `cliente_documentos`.
    scoped.set_table_data("cliente_documento_tipos", [
        documento_tipo_row(t, categoria="financeiro", retencao_dias=None) for t in svc.TIPOS_DA_PESSOA
    ])
    scoped.set_table_data("cliente_documentos", [])
    scoped.set_table_data("cliente_documento_acessos", [])
    scoped.set_table_data("documento_caixa_eventos", [])
    # The imóvel box (owner 2026-12-18): the deal's imóvel rows are read too.
    scoped.set_table_data("atendimento_negociacao", [])
    scoped.set_table_data("imovel_registry", [])
    scoped.set_table_data("imovel_documentos", [])
    scoped.set_table_data("imovel_documento_acessos", [])
    return cid, aid


def _imovel_do_negocio(scoped, aid, codigo="ONE100"):
    scoped.set_table_data("atendimento_negociacao", [{"atendimento_id": aid, "org_id": ORG_ID, "imovel_codigo": codigo}])
    scoped.set_table_data("imovel_registry", [{"org_id": ORG_ID, "codigo_canonical": codigo, "vinculado_a": None}])


def _doc_do_imovel(codigo, tipo="matricula", **extra):
    did = str(uuid4())
    return {"id": did, "org_id": ORG_ID, "codigo": codigo, "tipo_documento": tipo, "nome_original": "m.pdf",
            "mime_type": "application/pdf", "tamanho_bytes": 3, "storage_path": f"{ORG_ID}/imoveis/{codigo}/{did}",
            "enviado_por": None, "deleted_at": None, "extracao_status": "pendente",
            "created_at": "2026-01-03T00:00:00+00:00", **extra}


def _upload(client, cid, *, tipo="certidao_casamento", arquivo=PDF):
    return client.post(
        f"/api/clientes/{cid}/financiamento/documentos",
        files={"file": arquivo},
        data={"tipo_documento": tipo},
        headers=_auth(),
    )


class TestTheEmptyState:
    def test_a_deal_with_no_financing_reads_as_pendente(self, client, scoped):
        """Not a 404 — a deal that has not reached the bank yet is normal."""
        cid, aid = _seed(scoped)
        body = client.get(f"/api/clientes/{cid}/financiamento", headers=_auth()).json()
        assert body["situacao"] == "pendente"
        assert body["existe"] is False
        assert body["fgts"] is False
        assert body["documentos"] == []

    def test_it_advertises_both_document_groups(self, client, scoped):
        """The UI renders two sections; the groups come from the server so a
        naming convention never has to be re-derived on the client."""
        cid, aid = _seed(scoped)
        body = client.get(f"/api/clientes/{cid}/financiamento", headers=_auth()).json()
        assert body["tipos_escritura"] == [
            "certidao_casamento",
            "escritura_pacto",
            "registro_pacto",
            "comprovante_residencia",
        ]
        assert body["tipos_fgts"] == [
            "imposto_renda_com_recibo",
            "carteira_trabalho",
            "extratos_fgts",
            "comprovante_residencia_1ano",
        ]


class TestTheDecision:
    def test_pendente_is_not_recusado(self, client, scoped):
        cid, aid = _seed(scoped)
        r = client.patch(
            f"/api/clientes/{cid}/financiamento",
            json={"situacao": "aprovado"},
            headers=_auth(),
        )
        assert r.status_code == 200
        assert r.json()["situacao"] == "aprovado"
        assert r.json()["situacao_em"] is not None

    def test_an_unknown_situacao_is_refused(self, client, scoped):
        cid, aid = _seed(scoped)
        r = client.patch(
            f"/api/clientes/{cid}/financiamento",
            json={"situacao": "talvez"},
            headers=_auth(),
        )
        assert r.status_code == 422

    def test_the_decision_timestamp_is_not_bumped_by_an_unrelated_edit(
        self, client, scoped
    ):
        """🔴 Otherwise "when was this approved" silently becomes "when was
        this last edited"."""
        cid, aid = _seed(scoped)
        primeiro = client.patch(
            f"/api/clientes/{cid}/financiamento",
            json={"situacao": "aprovado"},
            headers=_auth(),
        ).json()["situacao_em"]

        depois = client.patch(
            f"/api/clientes/{cid}/financiamento",
            json={"observacoes": "conversado com o gerente"},
            headers=_auth(),
        ).json()
        assert depois["situacao_em"] == primeiro
        assert depois["situacao"] == "aprovado"


class TestDocuments:
    def test_an_escritura_document_uploads_into_its_group(
        self, client, scoped, fake_storage
    ):
        cid, aid = _seed(scoped)
        r = _upload(client, cid, tipo="certidao_casamento")
        assert r.status_code == 200
        assert r.json()["grupo"] == "escritura"

    def test_an_fgts_document_uploads_into_the_other_group(
        self, client, scoped, fake_storage
    ):
        cid, aid = _seed(scoped)
        r = _upload(client, cid, tipo="imposto_renda_com_recibo")
        assert r.json()["grupo"] == "fgts"

    def test_an_unknown_type_is_refused_by_name(self, client, scoped, fake_storage):
        cid, aid = _seed(scoped)
        r = _upload(client, cid, tipo="passaporte")
        assert r.status_code == 400
        assert "passaporte" in r.text

    def test_a_negociacao_document_uploads_into_its_own_group(
        self, client, scoped, fake_storage, fake_identity_extractor
    ):
        """S2 contract §A — `guia_itbi`/`proposta_financiamento`/
        `contrato_financiamento` render under a THIRD section, distinct
        from `escritura`/`fgts`. `fake_identity_extractor` overrides the
        extractor-factory DI seam so the scheduled background extraction
        never reaches a real (S1) factory."""
        cid, aid = _seed(scoped)
        scoped.set_table_data("atendimento_partes", [])
        scoped.set_table_data("atendimento_negociacao", [])
        scoped.set_table_data("atendimento_negociacao_parcelas", [])
        scoped.set_table_data("atendimento_campo_conflitos", [])
        scoped.set_table_data("agentes_financeiros", [])
        r = _upload(client, cid, tipo="guia_itbi")
        assert r.status_code == 200
        assert r.json()["grupo"] == "financiamento_negociacao"
        assert r.json()["extracao_status"] == "pendente"

    def test_comprovante_itbi_uploads_but_is_never_marked_for_extraction(
        self, client, scoped, fake_storage
    ):
        """§H10 — archive only, no extraction lifecycle."""
        cid, aid = _seed(scoped)
        r = _upload(client, cid, tipo="comprovante_itbi")
        assert r.status_code == 200
        assert r.json()["extracao_status"] is None

    def test_dps_is_refused_by_construction(self, client, scoped, fake_storage):
        """§H8 (owner, binding) — DPS is never stored; it is not a member
        of any `TIPOS_*` tuple, so the upload is refused the same way an
        unknown type is (never a runtime special case)."""
        cid, aid = _seed(scoped)
        r = _upload(client, cid, tipo="dps")
        assert r.status_code == 400
        rows = scoped.table("atendimento_documentos").select("*").execute().data
        assert rows == []

    def test_the_storage_key_starts_with_the_org_id(
        self, client, scoped, fake_storage
    ):
        """🔴 Migration 057's object-RLS policies match on the FIRST path
        segment. A key shaped any other way is readable across orgs."""
        cid, aid = _seed(scoped)
        _upload(client, cid, tipo="comprovante_itbi")  # a deal (negociação) document
        rows = scoped.table("atendimento_documentos").select("*").execute().data
        assert rows
        assert rows[0]["storage_path"].startswith(f"{ORG_ID}/atendimentos/{aid}/")

    def test_a_soft_deleted_document_is_not_listed(
        self, client, scoped, fake_storage
    ):
        cid, aid = _seed(scoped)
        did = _upload(client, cid).json()["id"]
        r = client.delete(
            f"/api/clientes/{cid}/financiamento/documentos/{did}?motivo=errado",
            headers=_auth(),
        )
        assert r.status_code == 204
        body = client.get(f"/api/clientes/{cid}/financiamento", headers=_auth()).json()
        assert body["documentos"] == []

    def test_delete_requires_a_motivo(self, client, scoped, fake_storage):
        cid, aid = _seed(scoped)
        did = _upload(client, cid).json()["id"]
        r = client.delete(
            f"/api/clientes/{cid}/financiamento/documentos/{did}", headers=_auth()
        )
        assert r.status_code == 422

    def test_the_size_limit_is_driven_through_the_seam_not_a_patch(self):
        """No monkeypatching of the configured ceiling — see
        `DocumentoStore.validar`."""
        with pytest.raises(ValidationError_) as exc:
            svc.STORE.validar(
                tipo_documento="certidao_casamento",
                content_type="application/pdf",
                tamanho_bytes=50,
                max_bytes=10,
            )
        assert "0MB" not in str(exc.value)


class TestTheAccessLog:
    """🔴 An imposto de renda is a person's full declared income."""

    def test_reading_a_documents_content_is_logged(
        self, client, scoped, fake_storage
    ):
        cid, aid = _seed(scoped)
        did = _upload(client, cid, tipo="imposto_renda_com_recibo").json()["id"]

        r = client.get(
            f"/api/clientes/{cid}/financiamento/documentos/{did}/url",
            headers=_auth(),
        )
        assert r.status_code == 200

        log = client.get(
            f"/api/clientes/{cid}/financiamento/documentos/{did}/acessos",
            headers=_auth(),
        ).json()
        assert log["total"] == 1
        assert log["items"][0]["acao"] == "view"

    def test_listing_metadata_is_NOT_logged(self, client, scoped, fake_storage):
        """Listing does not touch the file's bytes, so it is not an access.

        A log that recorded every page render would bury the reads that
        matter under noise and stop being usable as evidence.
        """
        cid, aid = _seed(scoped)
        did = _upload(client, cid).json()["id"]
        client.get(f"/api/clientes/{cid}/financiamento", headers=_auth())
        client.get(f"/api/clientes/{cid}/financiamento", headers=_auth())

        log = client.get(
            f"/api/clientes/{cid}/financiamento/documentos/{did}/acessos",
            headers=_auth(),
        ).json()
        assert log["total"] == 0

    def test_a_delete_is_logged_and_its_log_survives_the_delete(
        self, client, scoped, fake_storage
    ):
        """🔴 Soft delete is not erasure. The record of the deletion is
        precisely the thing an audit needs, so it must outlive the row's
        visibility."""
        cid, aid = _seed(scoped)
        did = _upload(client, cid).json()["id"]
        client.delete(
            f"/api/clientes/{cid}/financiamento/documentos/{did}?motivo=duplicado",
            headers=_auth(),
        )
        log = client.get(
            f"/api/clientes/{cid}/financiamento/documentos/{did}/acessos",
            headers=_auth(),
        ).json()
        assert [i["acao"] for i in log["items"]] == ["delete"]

    def test_a_download_is_logged_distinctly_from_a_view(
        self, client, scoped, fake_storage
    ):
        cid, aid = _seed(scoped)
        did = _upload(client, cid).json()["id"]
        client.get(
            f"/api/clientes/{cid}/financiamento/documentos/{did}/url?intent=download",
            headers=_auth(),
        )
        log = client.get(
            f"/api/clientes/{cid}/financiamento/documentos/{did}/acessos",
            headers=_auth(),
        ).json()
        assert log["items"][0]["acao"] == "download"


class TestEachSurfaceNamesItsOwnAccessLog:
    def test_the_imovel_store_logs_to_its_own_table(self):
        """The LGPD posture is still one explicit field per surface rather
        than two divergent copies of a service — but the imóvel surface's
        value changed. It was `None` on the claim that a matrícula holds no
        personal data; migration 109 reversed that (a matrícula names its
        owners with CPF and estado civil), so it now logs, to ITS OWN table.
        Pinned so a regression back to `None` is a deliberate edit here, not
        a silent one there."""
        from app.modules.imovel_hub import documentos_service as imovel_docs

        assert imovel_docs.STORE.acessos_table == "imovel_documento_acessos"
        assert svc.STORE.acessos_table == "atendimento_documento_acessos"


class TestTheOwnerBox:
    """Owner rule 2026-12-16: every document tipo has ONE owner box."""

    def test_a_persons_document_is_stored_on_the_person_with_the_deal_as_provenance(
        self, client, scoped, fake_storage
    ):
        cid, aid = _seed(scoped)
        r = _upload(client, cid, tipo="imposto_renda_com_recibo")
        assert r.status_code == 200
        assert r.json()["caixa"] == "pessoa"
        assert scoped.table("atendimento_documentos").select("*").execute().data == []
        rows = scoped.table("cliente_documentos").select("*").execute().data
        assert [(x["cliente_id"], x["tipo_documento"], x["atendimento_origem_id"]) for x in rows] == [
            (cid, "imposto_renda_com_recibo", aid)
        ]
        assert rows[0]["storage_path"].startswith(f"{ORG_ID}/clientes/{cid}/")

    def test_a_deal_document_stays_on_the_deal(self, client, scoped, fake_storage):
        cid, aid = _seed(scoped)
        r = _upload(client, cid, tipo="comprovante_itbi")
        assert r.json()["caixa"] == "negociacao"
        assert scoped.table("cliente_documentos").select("*").execute().data == []
        assert len(scoped.table("atendimento_documentos").select("*").execute().data) == 1

    def test_each_stored_document_appends_one_box_event(self, client, scoped, fake_storage):
        cid, aid = _seed(scoped)
        _upload(client, cid, tipo="extratos_fgts")
        _upload(client, cid, tipo="comprovante_itbi")
        eventos = scoped.table("documento_caixa_eventos").select("*").execute().data
        assert sorted((e["tipo_evento"], e["caixa"], e["tipo_documento"]) for e in eventos) == [
            ("documento_guardado", "negociacao", "comprovante_itbi"),
            ("documento_guardado", "pessoa", "extratos_fgts"),
        ]

    def test_the_tab_lists_person_and_legacy_deal_rows_without_duplicates(
        self, client, scoped, fake_storage
    ):
        cid, aid = _seed(scoped)
        novo = _upload(client, cid, tipo="carteira_trabalho").json()["id"]
        legado_id, movido_id = str(uuid4()), str(uuid4())
        base = {"org_id": ORG_ID, "atendimento_id": aid, "nome_original": "x.pdf", "mime_type": "application/pdf",
                "tamanho_bytes": 3, "categoria_lgpd": "financeiro", "enviado_por": None, "deleted_at": None,
                "created_at": "2026-01-01T00:00:00+00:00", "extracao_status": None}
        scoped.table("atendimento_documentos").insert([
            {**base, "id": legado_id, "storage_path": f"{ORG_ID}/atendimentos/{aid}/{legado_id}",
             "tipo_documento": "certidao_casamento"},
            {**base, "id": movido_id, "storage_path": f"{ORG_ID}/atendimentos/{aid}/{movido_id}",
             "tipo_documento": "extratos_fgts"},
        ]).execute()
        # A legacy row and its person copy both live (mid-move): the file is listed once.
        scoped.table("cliente_documentos").insert({
            "id": str(uuid4()), "org_id": ORG_ID, "cliente_id": cid, "tipo_documento": "extratos_fgts",
            "storage_path": f"{ORG_ID}/atendimentos/{aid}/{movido_id}", "nome_original": "x.pdf",
            "mime_type": "application/pdf", "tamanho_bytes": 3, "categoria_lgpd": "financeiro",
            "documento_origem_id": movido_id, "deleted_at": None, "created_at": "2026-01-02T00:00:00+00:00",
        }).execute()
        docs = client.get(f"/api/clientes/{cid}/financiamento", headers=_auth()).json()["documentos"]
        assert sorted((d["id"], d["caixa"]) for d in docs) == sorted(
            [(novo, "pessoa"), (legado_id, "negociacao"), (movido_id, "negociacao")]
        )

    def test_the_tab_lists_the_deals_imovel_rows_once_and_archive_only(self, client, scoped, fake_storage):
        """Owner 2026-12-18: property papers live on the imóvel; the deal's tab reads them, never twice, and does
        not wait on their readings (those belong to the imóvel page)."""
        cid, aid = _seed(scoped)
        _imovel_do_negocio(scoped, aid)
        legado_id = str(uuid4())
        caminho = f"{ORG_ID}/atendimentos/{aid}/{legado_id}"
        scoped.table("atendimento_documentos").insert({
            "id": legado_id, "org_id": ORG_ID, "atendimento_id": aid, "tipo_documento": "guia_itbi",
            "nome_original": "g.pdf", "mime_type": "application/pdf", "tamanho_bytes": 3, "categoria_lgpd": "financeiro",
            "storage_path": caminho, "enviado_por": None, "deleted_at": None,
            "created_at": "2026-01-01T00:00:00+00:00", "extracao_status": None}).execute()
        matricula = _doc_do_imovel("ONE100")
        mesmo_arquivo = _doc_do_imovel("ONE100", "guia_iptu", storage_path=caminho)
        outro_imovel = _doc_do_imovel("ONE999")
        scoped.set_table_data("imovel_documentos", [matricula, mesmo_arquivo, outro_imovel])
        docs = client.get(f"/api/clientes/{cid}/financiamento", headers=_auth()).json()["documentos"]
        assert sorted((d["id"], d["caixa"]) for d in docs) == sorted(
            [(legado_id, "negociacao"), (matricula["id"], "imovel")])
        do_imovel = next(d for d in docs if d["caixa"] == "imovel")
        assert do_imovel["grupo"] == "imovel" and do_imovel["extracao_status"] is None
        r = client.get(f"/api/clientes/{cid}/financiamento/documentos/{matricula['id']}/url", headers=_auth())
        assert r.status_code == 200
        r = client.get(f"/api/clientes/{cid}/financiamento/documentos/{outro_imovel['id']}/url", headers=_auth())
        assert r.status_code == 404

    def test_a_deal_without_an_imovel_lists_no_imovel_rows(self, client, scoped, fake_storage):
        cid, aid = _seed(scoped)
        scoped.set_table_data("imovel_documentos", [_doc_do_imovel("ONE100")])
        docs = client.get(f"/api/clientes/{cid}/financiamento", headers=_auth()).json()["documentos"]
        assert docs == []

    def test_a_person_document_opens_deletes_and_keeps_its_log_through_the_tab(
        self, client, scoped, fake_storage
    ):
        cid, aid = _seed(scoped)
        did = _upload(client, cid, tipo="imposto_renda_com_recibo").json()["id"]
        r = client.get(f"/api/clientes/{cid}/financiamento/documentos/{did}/url", headers=_auth())
        assert r.status_code == 200
        r = client.delete(f"/api/clientes/{cid}/financiamento/documentos/{did}?motivo=errado", headers=_auth())
        assert r.status_code == 204
        log = client.get(f"/api/clientes/{cid}/financiamento/documentos/{did}/acessos", headers=_auth()).json()
        assert [i["acao"] for i in log["items"]] == ["delete", "view"]
        docs = client.get(f"/api/clientes/{cid}/financiamento", headers=_auth()).json()["documentos"]
        assert docs == []
