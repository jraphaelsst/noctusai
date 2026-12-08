"""noctus.dev.owner_digest - what landed, grouped by area, one line per change (real git)."""
from __future__ import annotations

import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev import owner_digest as od  # noqa: E402

NOW = datetime(2026, 12, 7, 12, tzinfo=timezone.utc)


def _commit(r: Path, rel: str, msg: str, when: str = "2026-12-07T10:00:00+00:00") -> str:
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@t", "GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when}
    p = r / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(p.read_text() + "x" if p.exists() else "x")
    for cmd in (["add", "-A"], ["commit", "-q", "-m", msg]):
        subprocess.run(["git", *cmd], cwd=r, check=True, env=env, capture_output=True)
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=r, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture()
def repo(tmp_path):
    subprocess.run(["git", "init", "-q", "-b", "dev"], cwd=tmp_path, check=True)
    _commit(tmp_path, "README.md", "init", "2026-11-01T10:00:00+00:00")
    return tmp_path


def _run(r, hours=24, **kw):
    kw.setdefault("notes", lambda: {})
    kw.setdefault("decisions", lambda: [])
    return od.owner_digest(hours=hours, ref="dev", root=r, now=NOW, **kw)


def test_groups_by_product_and_area_one_line_per_branch(repo):
    _commit(repo, "products/igig/a.py", "feat(igig): quotes can be shared\n\nClients asked for it.\n\nNoc-Branch: feat/q")
    _commit(repo, "products/igig/b.py", "test(igig): more\n\nNoc-Branch: feat/q")
    _commit(repo, "mcp/tool.py", "fix(tools): faster\n\nNoc-Branch: fix/t")
    out = _run(repo)
    assert out["status"] == "ok" and [a["area"] for a in out["areas"]] == ["igig", "Tools and process"]
    ch = out["areas"][0]["changes"]
    assert len(ch) == 1 and ch[0]["what"] == "quotes can be shared" and ch[0]["why"] == "Clients asked for it."
    assert ch[0]["commits"] == 2
    assert "**igig**" in out["markdown"] and "quotes can be shared" in out["markdown"]


def test_the_written_explanation_beats_the_commit_message(repo):
    _commit(repo, "products/igig/a.py", "feat(igig): x\n\nBody.\n\nNoc-Branch: feat/q")
    out = _run(repo, notes=lambda: {"feat/q": "Agora o cliente recebe o link."})
    assert out["areas"][0]["changes"][0]["how_it_works_now"] == "Agora o cliente recebe o link."
    assert "Agora o cliente recebe o link." in out["markdown"]


def test_a_long_message_is_cut_to_one_sentence_but_kept_whole_in_the_data(repo):
    _commit(repo, "seed/a.py", "feat: x\n\nFirst reason. " + "word " * 200)
    out = _run(repo)
    assert "First reason." in out["markdown"] and "word" not in out["markdown"]
    assert len(out["areas"][0]["changes"][0]["why"]) > 500


def test_decisions_spec_and_criteria_are_named(repo):
    _commit(repo, "seed/a.py", "feat: x\n\nSpec: specs/x.md\nAC: 1, 2\nDecisions: d-1\nNoc-Branch: feat/q")
    out = _run(repo, decisions=lambda: [{"id": "d-1", "decision": "We will round up."}])
    ch = out["areas"][0]["changes"][0]
    assert ch["refs"] == ["specs/x.md", "AC 1, 2"] and ch["decisions"] == ["We will round up."]


def test_housekeeping_is_counted_not_listed(repo):
    _commit(repo, "KNOWLEDGE-BASE/a.md", "chore(kb-counts): regenerate derived counts at compose [auto]")
    out = _run(repo)
    assert out["areas"] == [] and out["housekeeping"] == 1


def test_a_commit_written_long_ago_but_landed_now_is_included(repo):
    _commit(repo, "products/igig/a.py", "feat: recent one\n\nNoc-Branch: feat/a")
    _commit(repo, "products/igig/b.py", "feat: old work\n\nNoc-Branch: feat/b", "2026-12-01T10:00:00+00:00")
    _commit(repo, "products/igig/c.py", "feat: newest\n\nNoc-Branch: feat/c")
    what = {c["what"] for c in _run(repo)["areas"][0]["changes"]}
    assert what == {"recent one", "old work", "newest"}


def test_nothing_landed_says_so(repo):
    out = _run(repo)
    assert out["status"] == "empty" and "Nothing landed" in out["markdown"]


def test_unreadable_sources_are_named_not_hidden(repo):
    def boom():
        raise OSError("ledger down")
    _commit(repo, "seed/a.py", "feat: x")
    out = _run(repo, notes=boom)
    assert out["status"] == "ok" and any("ledger down" in w for w in out["warnings"])


def test_bad_ref_is_an_error(repo):
    assert od.owner_digest(hours=24, ref="nope", root=repo, now=NOW, notes=dict, decisions=list)["status"] == "error"


def test_the_return_line_is_kept_with_the_slice_score():
    from tools.noctus.dev.dispatch_token_log import how_it_works_now
    assert how_it_works_now("x\n**how-it-works-now:** O cliente vê\n  o total.\n\ndrift-found: none") == "O cliente vê o total."
    assert how_it_works_now("how-it-works-now: n/a — only tests") is None
    assert how_it_works_now("nothing here") is None
