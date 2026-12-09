"""Regression tests for `check_embed_provider_outside_seam` (build triad:
backstop gate for content-addressed embedding reuse, 2026-12-09)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev.compliance import check_embed_provider_outside_seam  # noqa: E402


def _tree(tmp_path: Path, files: dict[str, str]) -> Path:
    for rel, src in files.items():
        p = tmp_path / "mcp" / "noctusai" / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(src)
    return tmp_path


class TestEmbedProviderOutsideSeam:
    def test_clean_tree_no_issues(self, tmp_path):
        root = _tree(tmp_path, {
            "tools/noctus/dev/_embedding_corpus.py":
                "def embed_batch_sync(t):\n    return generate_embeddings_batch(t)\n"
                "def embed_sync(t):\n    return generate_embedding(t)\n",
            "tools/noctus/dev/vectorize.py": "def f(t):\n    return generate_embedding(t)\n",
            # passing the seam as a VALUE (not a call) is the sanctioned shape
            "tools/noctus/dev/kb_embeddings.py":
                "def refresh(engine):\n    return engine.replace(embed_fn=_embed_batch_sync)\n",
        })
        assert check_embed_provider_outside_seam(repo_root=root) == []

    def test_batch_call_in_a_new_cache_is_flagged(self, tmp_path):
        root = _tree(tmp_path, {
            "tools/noctus/dev/new_cache.py":
                "from ._embedding_corpus import embed_batch_sync\n"
                "def refresh(texts):\n    return embed_batch_sync(texts)\n",
        })
        issues = check_embed_provider_outside_seam(repo_root=root)
        assert len(issues) == 1
        assert issues[0]["severity"] == "warning"
        assert issues[0]["symbol"] == "embed-provider-outside-seam"
        assert issues[0]["file"].endswith("new_cache.py")

    def test_attribute_and_alias_calls_are_flagged(self, tmp_path):
        root = _tree(tmp_path, {
            "tools/x.py":
                "def a(ec, t):\n    return ec.embed_batch_sync(t)\n"
                "def b(t):\n    return _embed_batch_sync(t)\n"
                "def c(llm, t):\n    return llm.generate_embeddings_batch(t)\n"
                "def d(llm, t):\n    return llm.generate_embedding(t)\n",
        })
        assert len(check_embed_provider_outside_seam(repo_root=root)) == 4

    def test_single_embed_allowed_only_in_seam_files(self, tmp_path):
        root = _tree(tmp_path, {
            "tools/noctus/dev/vectorize.py": "def f(t):\n    return generate_embedding(t)\n",
            "tools/noctus/dev/other.py": "def f(t):\n    return generate_embedding(t)\n",
        })
        issues = check_embed_provider_outside_seam(repo_root=root)
        assert [i["file"].endswith("other.py") for i in issues] == [True]

    def test_tests_are_out_of_scope(self, tmp_path):
        root = _tree(tmp_path, {
            "tests/test_x.py": "def t():\n    return embed_batch_sync(['a'])\n",
        })
        assert check_embed_provider_outside_seam(repo_root=root) == []

    def test_real_tree_is_clean(self):
        assert check_embed_provider_outside_seam() == []
