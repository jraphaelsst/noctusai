"""Guide co-change BY CONSTRUCTION at filing (owner order 2026-12-14), proven on REAL git.

The incident: feat/followup-cadencia changed social-wiring behaviour BEFORE the help-chat guide
existed on dev. At enqueue the queue rebased it onto a dev that had the guide; the CI range leg
then judged every rebased commit against it and ejected the entry after ~50 min - while the
filing had said `deliverable`. The fix had to rewrite history (squash + force-push, then a -v2).

Now: (1) the delivery contract's item 8 runs the SAME keeper on the COMPOSED range at filing and
enqueue, naming the guide; (2) the range is ONE delivery, so one more commit fixes it; (3) a
re-filing supersedes the old slug and `ack withdrawn` takes `reason=`; (4) each refusal is a
gate event of class `guide-cochange-at-<stage>`.

Nothing of ours is monkeypatched: real git repos (bare origin + clone), the documented DI seams
(`derived_check=`, `StewardStore(...)`), and the gate-event log path via its env var.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from textwrap import dedent

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev import release_steward as RS  # noqa: E402
from tools.noctus.dev.compliance import check_product_guide_cochange_range  # noqa: E402

_ENV = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
        "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
GUIDE = "products/sw/backend/app/knowledge/guia-sw.md"
SCREEN = "products/sw/frontend/src/pages/Reengajamento.tsx"
CONSUMER = dedent('''
    from pathlib import Path
    from noctusai_lib.domain.help_chat import create_help_chat_router
    GUIA_PATH = Path(__file__).resolve().parent.parent / "knowledge" / "guia-sw.md"
    router = create_help_chat_router(product_name="SW", knowledge_path=GUIA_PATH)
''')


def sh(cwd: Path, *cmd: str) -> str:
    return subprocess.run(cmd, cwd=cwd, check=True, capture_output=True, text=True, env=_ENV).stdout.strip()


class World:
    def __init__(self, tmp: Path) -> None:
        self.tmp = tmp
        self.origin = tmp / "origin.git"
        self.repo = tmp / "repo"
        sh(tmp, "git", "init", "-q", "--bare", "-b", "dev", str(self.origin))
        sh(tmp, "git", "clone", "-q", str(self.origin), str(self.repo))
        sh(self.repo, "git", "checkout", "-q", "-b", "dev")
        self.write(self.repo, {"deploy/fleet/active-scope.txt": "sw\ncore\n",
                               "products/sw/backend/app/main.py": "x = 1\n", SCREEN: "v1\n"})
        self.commit(self.repo, "init (no guide yet)")
        sh(self.repo, "git", "push", "-q", "origin", "dev")

    @staticmethod
    def write(where: Path, files: dict[str, str]) -> None:
        for rel, body in files.items():
            (where / rel).parent.mkdir(parents=True, exist_ok=True)
            (where / rel).write_text(body)

    def commit(self, where: Path, msg: str, files: dict[str, str] | None = None) -> str:
        if files:
            self.write(where, files)
        sh(where, "git", "add", "-A")
        sh(where, "git", "commit", "-q", "-m", msg)
        return sh(where, "git", "rev-parse", "HEAD")

    def worktree(self, branch: str = "feat/cad") -> Path:
        wt = self.repo / ".claude" / "worktrees" / branch.split("/")[-1]
        sh(self.repo, "git", "worktree", "add", "-q", str(wt), "-b", branch, "origin/dev")
        return wt

    def land_guide_on_dev(self) -> None:
        """Somebody else lands the help-chat consumer + its guide on origin/dev (the suporte organ, 12-12)."""
        other = self.tmp / "other"
        sh(self.tmp, "git", "clone", "-q", str(self.origin), str(other))
        sh(other, "git", "checkout", "-q", "dev")
        self.commit(other, "feat: help chat + guide",
                    {GUIDE: "# guia\nReengajamento: v1\n", "products/sw/backend/app/routers/ajuda.py": CONSUMER})
        sh(other, "git", "push", "-q", "origin", "dev")

    def push(self, wt: Path, branch: str = "feat/cad") -> str:
        sh(wt, "git", "push", "-q", "origin", f"{branch}:refs/heads/{branch}")
        return sh(wt, "git", "rev-parse", "HEAD")

    def deliverable(self, branch: str = "feat/cad", stage: str = "filing") -> dict:
        return RS.deliverable(branch, cwd=self.repo, derived_check=lambda head: {"ok": True, "detail": "stub"},
                              verdict_store=self.tmp / "verdicts.ndjson", stage=stage)


def item(result: dict, name: str = "guide_cochange") -> dict:
    return next(i for i in result["items"] if i["name"] == name)


@pytest.fixture()
def world(tmp_path, monkeypatch):
    monkeypatch.setenv("NOCTUS_GUARD_EVENT_LOG", str(tmp_path / "gate-events.ndjson"))
    return World(tmp_path)


def _events(tmp_path: Path) -> list[dict]:
    p = tmp_path / "gate-events.ndjson"
    return [json.loads(ln) for ln in p.read_text().splitlines() if ln.strip()] if p.exists() else []


def test_branch_older_than_the_guide_is_needs_resync_at_filing_naming_the_guide(world, tmp_path):
    wt = world.worktree()
    world.commit(wt, "feat: cadencia", {SCREEN: "v2 with cadencia\n"})
    world.push(wt)
    assert item(world.deliverable())["ok"]          # before the guide exists: nothing owed
    world.land_guide_on_dev()                       # dev gains the guide; the queue would rebase onto it
    d = world.deliverable()
    g = item(d)
    assert d["verdict"] == "needs_resync" and "guide_cochange" in d["failing"]
    assert not g["ok"] and g["guides"] == [GUIDE] and SCREEN in g["changed"]
    assert GUIDE in g["detail"] and SCREEN in g["detail"] and "ONE commit" in g["detail"]
    classes = [e.get("class") for e in _events(tmp_path) if e.get("guard") == "guide-cochange"]
    assert classes[-1] == "guide-cochange-at-filing"


def test_one_more_guide_commit_passes_filing_and_the_range_leg(world):
    wt = world.worktree()
    world.commit(wt, "feat: cadencia", {SCREEN: "v2 with cadencia\n"})
    world.push(wt)
    world.land_guide_on_dev()
    assert not item(world.deliverable())["ok"]
    # the additive fix: merge dev in (no rebase) and add ONE guide commit on the same branch
    sh(wt, "git", "fetch", "-q", "origin", "dev")
    sh(wt, "git", "merge", "-q", "--no-edit", "origin/dev")
    world.commit(wt, "docs(sw): guide describes cadencia", {GUIDE: "# guia\nReengajamento: v2, cadencia\n"})
    world.push(wt)
    d = world.deliverable()
    assert item(d)["ok"], item(d)
    # the queue replays the branch onto dev and the CI range leg judges dev..candidate as one delivery
    cand = world.tmp / "cand"
    sh(world.tmp, "git", "clone", "-q", str(world.origin), str(cand))
    sh(cand, "git", "checkout", "-q", "-b", "c", "origin/feat/cad")
    sh(cand, "git", "rebase", "-q", "origin/dev")
    assert check_product_guide_cochange_range("origin/dev..HEAD", repo_root=cand) == []


def test_behaviour_without_any_guide_commit_fails_the_range_leg(world):
    wt = world.worktree()
    world.commit(wt, "feat: cadencia", {SCREEN: "v2\n"})
    world.push(wt)
    world.land_guide_on_dev()
    cand = world.tmp / "cand"
    sh(world.tmp, "git", "clone", "-q", str(world.origin), str(cand))
    sh(cand, "git", "checkout", "-q", "-b", "c", "origin/feat/cad")
    sh(cand, "git", "rebase", "-q", "origin/dev")
    out = check_product_guide_cochange_range("origin/dev..HEAD", repo_root=cand)
    assert [i["missing"] for i in out if i["severity"] == "high"] == [[GUIDE]]


def test_enqueue_stage_refusal_is_its_own_class(world, tmp_path):
    world.land_guide_on_dev()
    wt = world.worktree()
    world.commit(wt, "feat: cadencia", {SCREEN: "v2\n"})
    world.push(wt)
    assert not item(world.deliverable(stage="enqueue"))["ok"]
    assert [e.get("class") for e in _events(tmp_path) if e.get("guard") == "guide-cochange"][-1] == "guide-cochange-at-enqueue"


def test_guide_unaffected_trailer_and_unrelated_products_pass(world):
    world.land_guide_on_dev()
    wt = world.worktree()
    world.commit(wt, "refactor: rename\n\nGuide-Unaffected: internal rename, nothing user-visible",
                 {SCREEN: "v1 renamed\n"})
    world.commit(wt, "feat: other", {"products/core/backend/app/x.py": "y = 1\n"})
    world.push(wt)
    assert item(world.deliverable())["ok"]


# -- supersede + withdraw ---------------------------------------------------------------------

STEWARD = "11111111-aaaa"


@pytest.fixture()
def store(tmp_path):
    s = RS.StewardStore(tmp_path / "steward", resolve_head=lambda b: None, default_ttl_s=7200)
    assert s.claim(STEWARD, "steward", "ships", claude_pid=os.getpid())["ok"]
    return s


def test_refiling_supersedes_an_ejected_slug_without_an_error(store):
    assert store.request(STEWARD, "cad", head_sha="a" * 40)["ok"]
    store.ack(STEWARD, "cad", "enqueued", note="queue ref mq/cad--aaaaaaa")
    store.ack(STEWARD, "cad", "ejected", note="guide-cochange range leg")
    r = store.request(STEWARD, "cad-v2", head_sha="b" * 40, supersedes="cad")
    assert r["ok"] and r["superseded"]["status"] == "superseded" and r["superseded"]["was"] == "ejected"
    old = store.requests()["cad"]
    assert old["status"] == "withdrawn" and old["ack_note"] == "superseded by cad-v2"
    assert store.requests()["cad-v2"]["supersedes"] == "cad"
    # idempotent: a second supersede of a closed slug is reported, never an error
    again = store.request(STEWARD, "cad-v3", head_sha="c" * 40, supersedes="cad")
    assert again["ok"] and again["superseded"]["status"] == "already_withdrawn"


def test_supersede_same_slug_is_a_revision_and_unknown_slug_is_reported(store):
    store.request(STEWARD, "cad", head_sha="a" * 40)
    r = store.request(STEWARD, "cad", head_sha="b" * 40, supersedes="cad")
    assert r["ok"] and r["superseded"]["status"] == "revision" and store.requests()["cad"]["revision"] == 2
    r2 = store.request(STEWARD, "x", head_sha="d" * 40, supersedes="nope")
    assert r2["ok"] and r2["superseded"]["status"] == "not_found"


def test_ack_withdrawn_on_an_ejected_request_takes_reason(store):
    # 2026-12-14: `--release-steward ack --steward-outcome withdrawn --steward-reason "..."` returned
    # status=error ("needs notes"): the reason was given under the other name.
    store.request(STEWARD, "cad", head_sha="a" * 40)
    store.ack(STEWARD, "cad", "ejected", note="guide-cochange")
    r = RS.run_action("ack", STEWARD, store=store, slug="cad", outcome="withdrawn",
                      reason="superseded by cad-v2")
    assert r["ok"] and r["status"] == "acked_withdrawn", r
    assert store.requests()["cad"]["ack_note"] == "superseded by cad-v2"
    w = RS.run_action("withdraw", STEWARD, store=store, slug="cad", reason="again")
    assert w["ok"] and w["status"] == "withdrawn"
    bad = RS.run_action("ack", STEWARD, store=store, slug="cad", outcome="withdrawn")
    assert bad["status"] == "error" and "--steward-reason" in bad["error"]
