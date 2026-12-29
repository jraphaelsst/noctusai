"""Wake-debt ratchet (`tools.noctus.dev.wake_debt`): waking a product records its keeper debt so only NEW debt blocks,
the baseline only shrinks, and every recorded item is a findings-ledger row (security-class labelled). 2026-12-29: the
wake of adconnect/commerce/community/dev-team made every full-tree keeper refuse every product commit fleet-wide."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev import wake_debt as wd

F = "products/woke/backend/app/x.py"


def _tree(tmp_path: Path, baseline: dict | None = None, active=("woke", "other")) -> Path:
    (tmp_path / "deploy" / "fleet").mkdir(parents=True)
    (tmp_path / "deploy" / "fleet" / "active-scope.txt").write_text("\n".join(active) + "\n", encoding="utf-8")
    if baseline is not None:
        (tmp_path / wd.BASELINE_REL).write_text(json.dumps(baseline), encoding="utf-8")
    return tmp_path


def _base(n: int = 2, keeper: str = "check_k", product: str = "woke", f: str = F) -> dict:
    return {"products": {product: {"woke_on": "2026-12-29", "woke_commit": "abc", "keepers": {keeper: {f: n}}}}}


def _issues(n: int, f: str = F) -> list[dict]:
    return [{"file": f"{f}:{i + 1}", "severity": "high", "issue": f"bad {i}"} for i in range(n)]


# ─── filter ───
def test_baselined_debt_is_hidden_while_it_does_not_grow(tmp_path):
    root = _tree(tmp_path, _base(2))
    assert wd.filter_issues("check_k", _issues(2), root, emit=False) == []


def test_one_more_shows_every_issue_of_that_file(tmp_path):
    root = _tree(tmp_path, _base(2))
    out = wd.filter_issues("check_k", _issues(3), root, emit=False)
    assert len(out) == 3 and all(i["wake_debt_baseline"] == 2 for i in out)


def test_other_products_other_keepers_and_no_baseline_are_untouched(tmp_path):
    root = _tree(tmp_path, _base(5))
    other = _issues(1, "products/other/backend/app/y.py")
    assert wd.filter_issues("check_k", list(other), root, emit=False) == other
    assert len(wd.filter_issues("check_other", _issues(1), root, emit=False)) == 1
    bare = _tree(tmp_path / "bare")
    assert len(wd.filter_issues("check_k", _issues(1), bare, emit=False)) == 1


def test_absolute_paths_are_attributed(tmp_path):
    root = _tree(tmp_path, _base(1))
    assert wd.filter_issues("check_k", [{"file": str(root / F), "issue": "x"}], root, emit=False) == []


def test_wrapped_keeper_filters_and_raw_env_shows_all(tmp_path, monkeypatch):
    root = _tree(tmp_path, _base(2))

    def check_k(repo_root=None):
        return _issues(2)

    w = wd.ratcheted("check_k", check_k)
    assert w(repo_root=root) == [] and w(root) == []
    monkeypatch.setenv(wd.RAW_ENV, "1")
    assert len(w(repo_root=root)) == 2


def test_compliance_keepers_are_ratcheted():
    from tools.noctus.dev import compliance as c

    assert getattr(c.check_no_metadata_authz, "_wake_debt_ratcheted", False)
    assert not getattr(c.check_wake_debt_baseline, "_wake_debt_ratcheted", False)


def test_security_classification():
    assert wd.is_security("check_no_metadata_authz") and wd.is_security("check_hand_copied_org_admin")
    assert not wd.is_security("check_model_dump_json_mode")


# ─── record / lower ───
def _fake_keepers(n: int):
    def check_k(repo_root=None):
        return _issues(n) + _issues(1, "products/other/backend/app/y.py") + [{"file": F, "env_state": True}]

    def check_boom(repo_root=None):
        raise RuntimeError("no node")

    return [("check_k", check_k), ("check_boom", check_boom)]


def test_record_counts_only_the_woken_product_and_names_unmeasured(tmp_path):
    root = _tree(tmp_path)
    plan = wd.record(root, ["woke"], keepers=_fake_keepers(3), woke_commit="sha1")
    assert plan["status"] == "planned" and plan["products"] == {"woke": {"check_k": 3}}
    assert [u["keeper"] for u in plan["unmeasured"]] == ["check_boom"]
    assert not (root / wd.BASELINE_REL).exists()  # dry run writes nothing
    done = wd.record(root, ["woke"], keepers=_fake_keepers(3), woke_commit="sha1", confirm=True)
    assert done["status"] == "recorded"
    data = json.loads((root / wd.BASELINE_REL).read_text())
    assert data["products"]["woke"]["keepers"] == {"check_k": {F: 3}}
    assert data["products"]["woke"]["unmeasured"] == ["check_boom"]


def test_record_refuses_rebaseline_and_asleep(tmp_path):
    root = _tree(tmp_path, _base(1))
    out = wd.record(root, ["woke", "sleeper"], keepers=_fake_keepers(9))
    assert out["status"] == "nothing_to_record" and set(out["refused"]) == {"woke", "sleeper"}


def test_lower_shrinks_never_grows(tmp_path):
    root = _tree(tmp_path, _base(3))
    out = wd.lower(root, keepers=_fake_keepers(1)[:1], confirm=True)
    assert out["status"] == "lowered"
    assert json.loads((root / wd.BASELINE_REL).read_text())["products"]["woke"]["keepers"] == {"check_k": {F: 1}}
    wd.lower(root, keepers=_fake_keepers(5)[:1], confirm=True)
    assert json.loads((root / wd.BASELINE_REL).read_text())["products"]["woke"]["keepers"] == {"check_k": {F: 1}}
    wd.lower(root, keepers=_fake_keepers(0)[:1], confirm=True)
    assert json.loads((root / wd.BASELINE_REL).read_text())["products"]["woke"]["keepers"] == {}


def test_lower_never_shrinks_on_an_unmeasured_keeper(tmp_path):
    root = _tree(tmp_path, _base(3, keeper="check_boom"))
    assert wd.lower(root, keepers=_fake_keepers(0)[1:], confirm=True)["status"] == "up_to_date"


def test_drop_slept(tmp_path):
    root = _tree(tmp_path, _base(3))
    assert wd.drop_slept(root, ["woke", "x"]) == ["woke"]
    assert json.loads((root / wd.BASELINE_REL).read_text())["products"] == {}


# ─── backstop keeper (real git) ───
def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)


def _repo(tmp_path: Path, baseline: dict, active=("woke", "other")) -> Path:
    root = _tree(tmp_path, baseline, active)
    _git(root, "init", "-q", "-b", "dev")
    _git(root, "-c", "user.email=t@t", "-c", "user.name=t", "add", "-A")
    _git(root, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "base")
    return root


def test_check_clean_when_shrinking(tmp_path):
    root = _repo(tmp_path, _base(3))
    (root / wd.BASELINE_REL).write_text(json.dumps(_base(1)))
    assert wd.check(root, base_ref="HEAD") == []


def test_check_refuses_growth(tmp_path):
    root = _repo(tmp_path, _base(1))
    (root / wd.BASELINE_REL).write_text(json.dumps(_base(2)))
    out = wd.check(root, base_ref="HEAD")
    assert len(out) == 1 and "grew" in out[0]["issue"]


def test_check_refuses_an_unexplained_new_product(tmp_path):
    root = _repo(tmp_path, {"products": {}})
    (root / wd.BASELINE_REL).write_text(json.dumps(_base(1)))
    assert "no wake explains" in wd.check(root, base_ref="HEAD")[0]["issue"]


def test_check_accepts_a_new_product_woken_in_the_same_change(tmp_path):
    root = _repo(tmp_path, {"products": {}}, active=("other",))
    (root / "deploy/fleet/active-scope.txt").write_text("other\nwoke\n")
    (root / wd.BASELINE_REL).write_text(json.dumps(_base(1)))
    assert wd.check(root, base_ref="HEAD") == []


def test_check_accepts_a_new_product_with_a_scope_bot_wake_commit(tmp_path):
    root = _repo(tmp_path, {"products": {}}, active=("other",))
    (root / "deploy/fleet/active-scope.txt").write_text("other\nwoke\n")
    _git(root, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qam",
         "chore(scope): sync product scope from catalog — woke: woke; slept: none")
    (root / wd.BASELINE_REL).write_text(json.dumps(_base(1)))
    assert wd.check(root, base_ref="HEAD") == []


def test_check_refuses_an_asleep_entry(tmp_path):
    root = _repo(tmp_path, _base(1))
    (root / "deploy/fleet/active-scope.txt").write_text("other\n")
    assert any("asleep" in i["issue"] for i in wd.check(root, base_ref="HEAD"))


# ─── ledger scanner ───
def test_every_baselined_item_is_a_ledger_row_security_labelled(tmp_path):
    base = _base(2)
    base["products"]["woke"]["keepers"]["check_no_metadata_authz"] = {"products/woke/backend/app/a.py": 4}
    rows = wd.current_rows(_tree(tmp_path, base))
    sec = rows["wake:woke:check_no_metadata_authz:products/woke/backend/app/a.py"]
    assert sec["class"] == "security" and sec["severity"] == "high" and sec["note"].startswith("SECURITY")
    assert rows[f"wake:woke:check_k:{F}"]["class"] == "quality" and rows[f"wake:woke:check_k:{F}"]["scope"] == "woke"


def test_measure_counts_a_composed_keeper_raw(tmp_path):
    """A keeper built from other (ratcheted) keepers must not count the already-baselined part as gone (lower would
    shrink the baseline on a filtered read)."""
    root = _tree(tmp_path, _base(2, keeper="check_inner"))
    inner = wd.ratcheted("check_inner", lambda repo_root=None: _issues(2))

    def check_outer(repo_root=None):
        return inner(repo_root=repo_root)

    m = wd.measure(root, ["woke"], keepers=[("check_outer", check_outer)])
    assert m["counts"]["woke"] == {"check_outer": {F: 2}}


class TestCheckWakeDebtBaseline:
    """The compliance keeper is the shrink-only backstop (`wake_debt.check` against origin/dev)."""

    def test_true_positive_growth(self, tmp_path):
        root = _repo(tmp_path, _base(1))
        (root / wd.BASELINE_REL).write_text(json.dumps(_base(4)))
        assert [i["severity"] for i in wd.check(root, base_ref="HEAD")] == ["high"]

    def test_false_positive_shape_shrink_is_clean_via_the_keeper(self, tmp_path):
        from tools.noctus.dev import compliance as c

        root = _repo(tmp_path, _base(3))
        _git(root, "update-ref", "refs/remotes/origin/dev", "HEAD")
        (root / wd.BASELINE_REL).write_text(json.dumps(_base(2)))
        assert c.check_wake_debt_baseline(repo_root=root) == []
