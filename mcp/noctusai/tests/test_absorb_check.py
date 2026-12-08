"""noctus.dev.absorb_check - uncertain marks to recheck, and documents the code contradicts."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev import absorb_check as ac  # noqa: E402


def _w(root: Path, rel: str, text: str) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


@pytest.fixture()
def app(tmp_path):
    _w(tmp_path, "src/app.py", "import os\nos.environ['REAL_KEY']\n@router.get('/orders/{id}/total')\ndef f(): pass\n")
    _w(tmp_path, "migrations/023_rename.sql", "select 1;\n")
    _w(tmp_path, "package.json", '{"scripts": {"build": "x"}}')
    return tmp_path


def _found(app, text):
    _w(app, "README.md", text)
    return ac.contradictions(app)


class TestContradictions:
    def test_true_claims_are_clear(self, app):
        out = _found(app, "See `src/app.py`, `023_rename.sql`, set `REAL_KEY`, run `npm run build`, call `GET /orders/:id/total`.\n")
        assert (out["status"], out["checked"], out["contradictions"]) == ("clear", 5, [])

    @pytest.mark.parametrize("claim,kind", [
        ("`src/gone.py`", "path"), ("`022_rename.sql`", "file"), ("`FAKE_KEY`", "env"),
        ("`npm run deploy`", "script"), ("`POST /orders/:id/refund`", "route")])
    def test_each_false_claim_is_named_with_its_line(self, app, claim, kind):
        out = _found(app, f"line one\nuse {claim} here\n")
        assert out["status"] == "found"
        c = out["contradictions"][0]
        assert (c["doc"], c["line"], c["kind"], c["claim"]) == ("README.md", 2, kind, claim.strip("`"))

    def test_a_lower_case_setting_and_an_optional_query_are_the_same_claim(self, app):
        _w(app, "src/settings.py", "lower_key: str = ''\n")
        assert _found(app, "`LOWER_KEY` `GET /orders/:id/total[?page=]`\n")["status"] == "clear"

    def test_a_document_does_not_prove_itself(self, app):
        _w(app, "docs/other.md", "`FAKE_KEY` is also mentioned here\n")
        assert _found(app, "`FAKE_KEY`\n")["status"] == "found"

    @pytest.mark.parametrize("text", ["`src/<name>.py`", "`src/*.py`", "`https://x.com/a.py`", "`a / b`", "`some words`",
                                      "`@scope/lib`", "`ghcr.io/org/image.py`", "`feat/branch-name`"])
    def test_placeholders_links_and_prose_are_not_claims(self, app, text):
        out = _found(app, text + "\n")
        assert out["checked"] == 0 and out["status"] == "unmeasured"

    def test_a_product_inside_a_repository_may_cite_the_shared_code_around_it(self, tmp_path):
        subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
        _w(tmp_path, "seed/lib.py", "SHARED_KEY = 1\n")
        _w(tmp_path, "docs/x.md", "ONLY_IN_DOCS\n")
        _w(tmp_path, "products/p/README.md", "`seed/lib.py` `SHARED_KEY` `ONLY_IN_DOCS`\n")
        subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
        out = ac.contradictions(tmp_path / "products" / "p")
        assert [c["claim"] for c in out["contradictions"]] == ["ONLY_IN_DOCS"]

    def test_no_documents_is_unmeasured_never_clear(self, app):
        assert ac.contradictions(app)["status"] == "unmeasured"

    def test_dependencies_and_links_out_of_the_tree_are_not_read(self, app, tmp_path_factory):
        outside = tmp_path_factory.mktemp("out")
        _w(outside, "x.py", "FAKE_KEY = 1\n")
        (app / "link").symlink_to(outside)
        _w(app, "node_modules/y.js", "FAKE_KEY\n")
        assert _found(app, "`FAKE_KEY`\n")["status"] == "found"

    def test_missing_folder_is_an_error(self, tmp_path):
        assert ac.contradictions(tmp_path / "none")["status"] == "error"


SPEC = """# Spec
Confidence: 🟢 2 · 🟡 1 · 🔴 1 (claims)
- 🟢 the total is summed (src/app.py:2)
- 🟢 owner said so, 2026-12-07
- 🟡 refunds look manual
- 🔴 who approves?
"""


class TestMarks:
    def test_lists_what_to_recheck(self, app):
        _w(app, "spec.md", SPEC)
        out = ac.marks(app / "spec.md", code_root=app)
        assert out["status"] == "recheck"
        assert [(m["mark"], m["line"]) for m in out["uncertain"]] == [("🟡", 5), ("🔴", 6)]
        assert out["count_mismatch"] == [] and out["stale_evidence"] == [] and out["unproven"] == []

    def test_wrong_count_line_dead_evidence_and_bare_confirmations(self, app):
        _w(app, "spec.md", SPEC.replace("🟡 1", "🟡 3").replace("src/app.py:2", "src/app.py:99")
           + "- 🟢 trust me\n")
        out = ac.marks(app / "spec.md", code_root=app)
        assert out["count_mismatch"][0]["declared"] == {"🟢": 2, "🟡": 3, "🔴": 1}
        assert out["stale_evidence"][0]["evidence"] == "src/app.py:99"
        assert out["unproven"][0]["text"].endswith("trust me")

    def test_letters_of_a_study_count_too(self, app):
        _w(app, "map.yaml", "x-evidence: I\n---\nx-evidence: C\n")
        _w(app, "notes.md", "- [I] maybe\n- [U] unknown\n")
        out = ac.marks(app, code_root=app)
        assert sorted(m["mark"] for m in out["uncertain"]) == ["I", "I", "U"]

    def test_all_confirmed_is_clear_and_no_marks_is_unmeasured(self, app):
        _w(app, "spec.md", "Confidence: 🟢 1 · 🟡 0 · 🔴 0\n- 🟢 a (src/app.py:1)\n")
        assert ac.marks(app / "spec.md", code_root=app)["status"] == "clear"
        _w(app, "spec.md", "nothing\n")
        assert ac.marks(app / "spec.md", code_root=app)["status"] == "unmeasured"

    def test_circles_outside_a_marked_spec_mean_severity(self, app):
        _w(app, "plan.md", "- 🔴 ABSOLUTE rule\n")
        assert ac.marks(app / "plan.md", code_root=app)["status"] == "unmeasured"
