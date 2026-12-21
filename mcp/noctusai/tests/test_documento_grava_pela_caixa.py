"""Colocated regression test for `check_documento_grava_pela_caixa` (a social-wiring document is stored only through
`app/services/documento_caixas.py::guardar`, the owner box of its tipo)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev.compliance import (  # noqa: E402
    check_documento_grava_pela_caixa,
    refresh_documento_grava_pela_caixa_baseline,
)

_APP = Path("products/social-wiring/backend/app")


def _write(root: Path, rel: str, text: str) -> None:
    p = root / _APP / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


class TestDocumentoGravaPelaCaixa:
    def test_clean_tree_has_no_issues(self, tmp_path):
        _write(tmp_path, "modules/x/service.py", "def f(c):\n    c.table('clientes').insert({}).execute()\n")
        assert check_documento_grava_pela_caixa(repo_root=tmp_path) == []

    def test_insert_into_a_document_table_outside_the_seam_is_flagged(self, tmp_path):
        _write(tmp_path, "modules/x/service.py",
               'DOCS = "cliente_documentos"\n\ndef f(c):\n    c.table(DOCS).insert({}).execute()\n')
        issues = check_documento_grava_pela_caixa(repo_root=tmp_path)
        assert [i["severity"] for i in issues] == ["high"]
        assert "insert into cliente_documentos" in issues[0]["issue"]

    def test_a_tuple_constant_and_a_helper_chain_are_resolved(self, tmp_path):
        _write(tmp_path, "modules/x/repo.py",
               'DOCS, ACESSOS = "processo_documentos", "processo_documento_acessos"\n\n'
               "class R:\n    def g(self, r):\n        self._t(DOCS).upsert(r).execute()\n"
               "    def h(self, r):\n        self._t(ACESSOS).insert(r).execute()\n")
        issues = check_documento_grava_pela_caixa(repo_root=tmp_path)
        assert len(issues) == 1 and "upsert into processo_documentos" in issues[0]["issue"]

    def test_calling_a_box_store_directly_is_flagged(self, tmp_path):
        _write(tmp_path, "modules/x/router.py",
               "from app.modules.card_hub import documentos_service as docs_svc\n\n"
               "async def r(c, s):\n    await docs_svc.upload_documento(c, s)\n")
        issues = check_documento_grava_pela_caixa(repo_root=tmp_path)
        assert len(issues) == 1 and "upload_documento" in issues[0]["issue"]

    def test_the_seam_and_the_box_store_back_ends_are_not_findings(self, tmp_path):
        _write(tmp_path, "services/documento_caixas.py",
               "from app.modules.card_hub import documentos_service\n\n"
               "async def guardar(c, s):\n    await documentos_service.upload_documento(c, s)\n")
        _write(tmp_path, "modules/card_hub/financiamento_service.py",
               'STORE = DocumentoStore(table="atendimento_documentos")\n\n'
               "async def guardar_na_negociacao(c):\n    return await STORE.guardar(c)\n")
        assert check_documento_grava_pela_caixa(repo_root=tmp_path) == []

    def test_a_named_remediation_marker_escapes_one_site(self, tmp_path):
        _write(tmp_path, "modules/x/service.py",
               "def f(c):\n    # NOC-REMEDIATE[documento-caixa]: legacy intake; tracked: follow-up slice -- 2026-12-16\n"
               "    c.table('imovel_documentos').insert({}).execute()\n")
        assert check_documento_grava_pela_caixa(repo_root=tmp_path) == []

    def test_the_ratchet_tolerates_the_baseline_and_refuses_growth(self, tmp_path):
        _write(tmp_path, "modules/x/service.py", "def f(c):\n    c.table('imovel_documentos').insert({}).execute()\n")
        assert refresh_documento_grava_pela_caixa_baseline(repo_root=tmp_path) == {
            "products/social-wiring/backend/app/modules/x/service.py": 1}
        assert check_documento_grava_pela_caixa(repo_root=tmp_path) == []
        _write(tmp_path, "modules/x/service.py",
               "def f(c):\n    c.table('imovel_documentos').insert({}).execute()\n"
               "def g(c):\n    c.table('imovel_documentos').upsert({}).execute()\n")
        assert len(check_documento_grava_pela_caixa(repo_root=tmp_path)) == 1
        # shrink-only: a refresh never ratifies the new site
        refresh_documento_grava_pela_caixa_baseline(repo_root=tmp_path)
        data = json.loads((tmp_path / "mcp/noctusai/tests/documento_grava_pela_caixa_baseline.json").read_text())
        assert data["files"] == {"products/social-wiring/backend/app/modules/x/service.py": 1}
