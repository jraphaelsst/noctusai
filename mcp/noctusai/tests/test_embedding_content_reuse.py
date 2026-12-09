"""Content-addressed reuse for the embedding caches (2026-12-09).

The owner's rule: only refresh what is new — a small edit must not re-embed
everything, guaranteed by the tool. Every stored vector is keyed by
(sha256(chunk_text), embedding model); a refresh reuses any vector whose key
already exists in the cache and sends only genuinely new texts to the
provider. These tests drive the REAL engine (`_embedding_corpus`) through the
provider seam (`embed_batch_sync`, the one function that reaches the provider)
with a recording fake embedder, and prove:

  (a) a second refresh of an unchanged tree makes 0 provider calls;
  (b) editing one chunk of a multi-chunk doc embeds exactly that chunk;
  (c) `force` without a model change embeds 0 texts;
  (d) a model change (or explicit `reembed`) re-embeds;
  plus cross-file reuse, in-place migration of a legacy cache (no re-embed),
  the same behaviour through the kb and code caches, and the organ path.

KB § PATTERNS/common/vectorize-embed-cache-framework.md
"""
from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev import _embedding_corpus as ec  # noqa: E402
from tools.noctus.dev import code_embeddings as ce  # noqa: E402
from tools.noctus.dev import kb_embeddings as kbe  # noqa: E402
from tools.noctus.dev import vector_costs as vc  # noqa: E402


class Embedder:
    """Recording fake of the provider seam. Vector = f(text), so a reused
    vector is distinguishable from a re-embedded one only by call records."""

    def __init__(self):
        self.texts: list[str] = []

    def __call__(self, texts: list[str]) -> list[list[float]]:
        self.texts.extend(texts)
        return [[(sum(map(ord, t)) % 97) / 97.0] * ec.EMBEDDING_DIM for t in texts]


@pytest.fixture
def emb(monkeypatch):
    e = Embedder()
    monkeypatch.setattr(ec, "embed_batch_sync", e)
    monkeypatch.setattr(kbe, "_embed_batch_sync", e)
    monkeypatch.setattr(ce, "_embed_batch_sync", e)
    monkeypatch.setattr(ec, "HAS_VEC", False)  # JSON-fallback engine: no sqlite-vec dep
    monkeypatch.setattr(ec, "embedding_model", lambda: "model-a")
    monkeypatch.setattr(vc, "log_refresh_batch", lambda **kw: {"ok": True})
    return e


def _doc(n: int, *, edit: dict[int, str] | None = None) -> str:
    """`n` H2 sections, each its own chunk with UNIQUE text."""
    edit = edit or {}
    parts = []
    for i in range(n):
        body = edit.get(i, f"section {i} body") + " padding to clear the min chunk size. " * 6
        parts.append(f"## Section {i}\n\n{body}\n")
    return "# Title\n\n" + "\n".join(parts)


def _corpus(tmp_path: Path, docs: dict[str, str]) -> ec.MarkdownCorpus:
    src = tmp_path / "src"
    src.mkdir(exist_ok=True)
    for rel, text in docs.items():
        (src / rel).write_text(text)

    def _enum():
        for p in sorted(src.glob("*.md")):
            yield p.name, p, {}

    return ec.MarkdownCorpus(
        cache_path=tmp_path / "cache.sqlite", chunks_table="t_chunks",
        vec_table="t_vec", json_table="t_json", enumerate_sources=_enum,
    )


# ── (a) unchanged tree ───────────────────────────────────────────────────────
def test_unchanged_tree_makes_zero_provider_calls(tmp_path, emb):
    corpus = _corpus(tmp_path, {"a.md": _doc(6), "b.md": _doc(4, edit={0: "other"})})
    first = ec.refresh_markdown_corpus(corpus)
    assert first["embedded_chunks"] > 0 and first["reused_chunks"] == 0
    emb.texts.clear()

    second = ec.refresh_markdown_corpus(corpus)
    assert emb.texts == []
    assert second["embedded_chunks"] == 0 and second["rows_written"] == 0
    assert set(second["skipped"]) == {"a.md", "b.md"}


# ── (b) one-chunk edit ───────────────────────────────────────────────────────
def test_editing_one_chunk_embeds_exactly_that_chunk(tmp_path, emb):
    corpus = _corpus(tmp_path, {"a.md": _doc(30)})
    ec.refresh_markdown_corpus(corpus)
    emb.texts.clear()

    (tmp_path / "src" / "a.md").write_text(_doc(30, edit={7: "EDITED"}))
    res = ec.refresh_markdown_corpus(corpus)

    assert len(emb.texts) == 1 and "EDITED" in emb.texts[0]
    assert res["embedded_chunks"] == 1
    assert res["reused_chunks"] == 29
    assert res["rows_written"] == 30
    conn = sqlite3.connect(str(corpus.cache_path))
    n = conn.execute("SELECT count(*) FROM t_chunks").fetchone()[0]
    nv = conn.execute("SELECT count(*) FROM t_json").fetchone()[0]
    conn.close()
    assert n == 30 and nv == 30  # no orphans, no gaps


def test_identical_text_in_another_file_is_reused(tmp_path, emb):
    corpus = _corpus(tmp_path, {"a.md": _doc(5)})
    ec.refresh_markdown_corpus(corpus)
    emb.texts.clear()

    (tmp_path / "src" / "copy.md").write_text(_doc(5))
    res = ec.refresh_markdown_corpus(corpus)
    assert emb.texts == []
    assert res["reused_chunks"] == 5 and res["embedded_chunks"] == 0


# ── (c) force without a model change ─────────────────────────────────────────
def test_force_without_model_change_embeds_nothing(tmp_path, emb):
    corpus = _corpus(tmp_path, {"a.md": _doc(8)})
    ec.refresh_markdown_corpus(corpus)
    emb.texts.clear()

    res = ec.refresh_markdown_corpus(corpus, force=True)
    assert emb.texts == []
    assert res["embedded_chunks"] == 0 and res["reused_chunks"] == 8
    assert res["rows_written"] == 8 and "a.md" in res["refreshed"]


# ── (d) model change / explicit reembed ──────────────────────────────────────
def test_model_change_reembeds(tmp_path, emb, monkeypatch):
    corpus = _corpus(tmp_path, {"a.md": _doc(5)})
    ec.refresh_markdown_corpus(corpus)
    emb.texts.clear()

    monkeypatch.setattr(ec, "embedding_model", lambda: "model-b")
    res = ec.refresh_markdown_corpus(corpus)  # no force: stale model alone triggers it
    assert len(emb.texts) == 5 and res["embedded_chunks"] == 5
    conn = sqlite3.connect(str(corpus.cache_path))
    models = {r[0] for r in conn.execute("SELECT DISTINCT embed_model FROM t_chunks")}
    conn.close()
    assert models == {"model-b"}


def test_reembed_flag_pays_again_on_unchanged_text(tmp_path, emb):
    corpus = _corpus(tmp_path, {"a.md": _doc(5)})
    ec.refresh_markdown_corpus(corpus)
    emb.texts.clear()

    res = ec.refresh_markdown_corpus(corpus, reembed=True)
    assert len(emb.texts) == 5 and res["embedded_chunks"] == 5


def test_duplicate_texts_inside_one_pass_embed_once(tmp_path, emb):
    same = _doc(3)
    corpus = _corpus(tmp_path, {"a.md": same, "b.md": same})
    res = ec.refresh_markdown_corpus(corpus)
    assert res["embedded_chunks"] == len(set(emb.texts)) == 3
    assert res["reused_chunks"] == 3


# ── failure leaves last good rows ────────────────────────────────────────────
def test_provider_failure_keeps_last_good_rows_and_reports(tmp_path, emb, monkeypatch):
    corpus = _corpus(tmp_path, {"a.md": _doc(4)})
    ec.refresh_markdown_corpus(corpus)
    conn = sqlite3.connect(str(corpus.cache_path))
    before = conn.execute("SELECT chunk_text FROM t_chunks ORDER BY chunk_idx").fetchall()
    conn.close()

    def boom(texts):
        raise RuntimeError("provider down")

    monkeypatch.setattr(ec, "embed_batch_sync", boom)
    (tmp_path / "src" / "a.md").write_text(_doc(4, edit={1: "NEW"}))
    res = ec.refresh_markdown_corpus(corpus)
    assert res["ok"] is False
    conn = sqlite3.connect(str(corpus.cache_path))
    after = conn.execute("SELECT chunk_text FROM t_chunks ORDER BY chunk_idx").fetchall()
    conn.close()
    assert after == before


# ── in-place migration of a legacy (pre-reuse) cache ─────────────────────────
def test_legacy_cache_migrates_in_place_without_reembedding(tmp_path, emb):
    corpus = _corpus(tmp_path, {"a.md": _doc(5)})
    texts = ec.chunk_markdown(_doc(5))
    legacy = sqlite3.connect(str(corpus.cache_path))
    legacy.executescript("""
        CREATE TABLE cache_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE t_chunks (
          rowid_alias INTEGER PRIMARY KEY AUTOINCREMENT, path TEXT NOT NULL,
          chunk_idx INTEGER NOT NULL, chunk_text TEXT NOT NULL,
          source_sha TEXT NOT NULL, cached_at TEXT NOT NULL);
        CREATE TABLE t_json (chunk_rowid INTEGER PRIMARY KEY, embedding TEXT NOT NULL);
    """)
    for i, t in enumerate(texts):
        cur = legacy.execute(
            "INSERT INTO t_chunks(path,chunk_idx,chunk_text,source_sha,cached_at) "
            "VALUES (?,?,?,?,?)", ("a.md", i, t, "stale-file-sha", "2026-01-01"))
        legacy.execute("INSERT INTO t_json VALUES (?,?)",
                       (cur.lastrowid, json.dumps([0.5] * ec.EMBEDDING_DIM)))
    legacy.commit()
    legacy.close()

    # File sha differs from the stored one -> the file is re-chunked, but every
    # text is already in the legacy cache, so nothing reaches the provider.
    res = ec.refresh_markdown_corpus(corpus)
    assert emb.texts == []
    assert res["embedded_chunks"] == 0 and res["reused_chunks"] == len(texts)
    conn = sqlite3.connect(str(corpus.cache_path))
    nulls = conn.execute(
        "SELECT count(*) FROM t_chunks WHERE text_sha IS NULL OR embed_model IS NULL"
    ).fetchone()[0]
    conn.close()
    assert nulls == 0


# ── the same path through the kb and code caches ─────────────────────────────
def test_kb_one_chunk_edit_embeds_one_chunk(tmp_path, emb, monkeypatch):
    kb_dir = tmp_path / "KNOWLEDGE-BASE"
    kb_dir.mkdir()
    cache_dir = tmp_path / "cache"
    cache_dir.mkdir()
    monkeypatch.setattr(kbe, "KB_DIR", kb_dir)
    monkeypatch.setattr(kbe, "CACHE_DIR", cache_dir)
    monkeypatch.setattr(kbe, "CACHE_PATH", cache_dir / "kb-embeddings.sqlite")
    monkeypatch.setattr(kbe, "_HAS_VEC", False)

    (kb_dir / "doc.md").write_text(_doc(30))
    first = kbe.refresh()
    assert first["embedded_chunks"] == 30 and first["reused_chunks"] == 0
    emb.texts.clear()

    assert kbe.refresh()["embedded_chunks"] == 0 and emb.texts == []  # unchanged
    (kb_dir / "doc.md").write_text(_doc(30, edit={3: "EDITED"}))
    res = kbe.refresh()
    assert res["embedded_chunks"] == 1 and res["reused_chunks"] == 29
    assert len(emb.texts) == 1
    emb.texts.clear()
    assert kbe.refresh(force=True)["embedded_chunks"] == 0 and emb.texts == []


def test_code_one_symbol_edit_embeds_one_chunk(tmp_path, emb, monkeypatch):
    for r in ce._CODE_ROOTS:
        (tmp_path / r).mkdir(parents=True, exist_ok=True)
    cache_dir = tmp_path / "cache"
    cache_dir.mkdir()
    monkeypatch.setattr(ce, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(ce, "CACHE_DIR", cache_dir)
    monkeypatch.setattr(ce, "CACHE_PATH", cache_dir / "code-embeddings.sqlite")
    monkeypatch.setattr(ce, "_HAS_VEC", False)

    def src(n, edited=None):
        def label(i):
            return "EDIT" if i == edited else str(i)

        return "\n".join(
            f"def fn_{i}():\n    'docstring padding to clear the min-chunk size {label(i)}'\n    return {i}\n"
            for i in range(n))

    (tmp_path / "mcp" / "mod.py").write_text(src(12))
    assert ce.refresh(repo_root=tmp_path)["embedded_chunks"] == 12
    emb.texts.clear()

    (tmp_path / "mcp" / "mod.py").write_text(src(12, edited=5))
    res = ce.refresh(repo_root=tmp_path)
    assert res["embedded_chunks"] == 1 and res["reused_chunks"] == 11
    assert len(emb.texts) == 1


# ── ledger records both numbers ──────────────────────────────────────────────
def test_cost_ledger_row_carries_embedded_and_reused(tmp_path, emb, monkeypatch):
    rows: list[dict] = []
    monkeypatch.setattr(vc, "log_refresh_batch", lambda **kw: rows.append(kw) or {"ok": True})
    corpus = _corpus(tmp_path, {"a.md": _doc(6)})
    ec.refresh_markdown_corpus(corpus, cost_namespace="x-embeddings")
    (tmp_path / "src" / "a.md").write_text(_doc(6, edit={2: "EDITED"}))
    ec.refresh_markdown_corpus(corpus, cost_namespace="x-embeddings")
    assert [(r["chunk_count"], r["reused_chunks"]) for r in rows] == [(6, 0), (1, 5)]
    # an in-sync refresh logs nothing (nothing was paid for)
    ec.refresh_markdown_corpus(corpus, cost_namespace="x-embeddings")
    assert len(rows) == 2
