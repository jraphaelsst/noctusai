"""release_risk - the auto|owner tier of a landed range, on real path shapes and a real range."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev import release_risk as rr  # noqa: E402
from tools.noctus.dev.access_tier_guard import _ROUTE_RE  # noqa: E402

AWAKE = frozenset({"core", "agents", "assistant", "nosnolimiar", "seed", "social-wiring"})
LIVE = ("agents", "assistant", "core", "nosnolimiar", "seed", "social-wiring")


def ctx(added=None, **kw) -> rr.Context:
    base = dict(awake=AWAKE, live=LIVE,
                exposure_paths=frozenset({"deploy/fleet/docker-compose.prod.yml", "deploy/tunnel/ingress.yml",
                                          "scripts/infra/build-and-push.sh"}),
                registry_paths=("seed/lib/backend/noctusai_lib/api/access_tiers.py", "project-history/access-tiers/"),
                route_re=_ROUTE_RE, added=added or (lambda s, p: ""))
    base.update(kw)
    return rr.Context(**base)


def commit(sha, *files, subject="feat(x): y", body=""):
    return rr.Commit(sha=sha * 40 if len(sha) == 1 else sha, subject=subject, body=body,
                     files=tuple(f if isinstance(f, tuple) else ("M", f) for f in files))


@pytest.mark.parametrize("path,code", [
    ("products/social-wiring/backend/migrations/323_leads.sql", "migration"),
    ("products/core/backend/migrations/101_x.sql", "migration"),
    ("deploy/fleet/docker-compose.prod.yml", "exposure_surface"),
    ("deploy/tunnel/ingress.yml", "exposure_surface"),
    ("scripts/infra/build-and-push.sh", "exposure_surface"),
    ("seed/lib/backend/noctusai_lib/api/access_tiers.py", "access_tier_registry"),
    ("project-history/access-tiers/baseline.json", "access_tier_registry"),
    ("deploy/fleet/env.fleet.keys", "infra_config"),
    (".github/workflows/build-and-push.yml", "infra_config"),
    ("products/agents/backend/Dockerfile", "infra_config"),
    ("seed/framework/frontend/src/shell/AICreditBadge.tsx", "money"),
    ("products/core/backend/app/routers/billing.py", "money"),
    ("products/social-wiring/backend/app/services/checkout_service.py", "money"),
    ("products/core/backend/app/routers/auth.py", "auth_legal"),
    ("seed/framework/frontend/src/auth/useAuth.ts", "auth_legal"),
    ("products/core/frontend/src/pages/SSOCallback.tsx", "auth_legal"),
    ("products/social-wiring/backend/app/integrations/waha/sender.py", "outbound_messages"),
    ("products/assistant/backend/app/services/email_notifier.py", "outbound_messages"),
])
def test_owner_path_shapes(path, code):
    assert code in {r["code"] for r in rr.classify_path(path, ctx())}


@pytest.mark.parametrize("path", [
    "products/agents/frontend/src/pages/ThreadList.tsx",
    "products/social-wiring/backend/app/services/pipeline_service.py",
    "products/agents/backend/tests/test_threads.py",
    "products/core/backend/tests/test_billing.py",         # a TEST about billing is not billing
    "KNOWLEDGE-BASE/CONTEXT/PATTERNS/devops/release-steward.md",
    "KNOWLEDGE-BASE/CONTEXT/PATTERNS/legal/consent.md",     # docs never trip the keyword families
    "project-history/auto-improvement.ndjson",
    "mcp/noctusai/tools/noctus/dev/auto_cut.py",
    ".claude/agents/tooling-engineer.md",
    "CHANGELOG.md",
    "VERSION",
    "products/agents/frontend/src/association.tsx",         # `sso` inside a word is not SSO
    "products/orbity/backend/migrations/001_x.sql",         # ASLEEP product: zero work, no image
    "products/orbity/backend/app/routers/billing.py",
])
def test_auto_path_shapes(path):
    assert rr.classify_path(path, ctx()) == []


def test_unknown_paths_fail_closed():
    for p in ("somenewtop/thing.bin", '"products/agents/odd \\303\\251.py"', "weird/../escape.py", ""):
        assert {r["code"] for r in rr.classify_path(p, ctx())} == {"unclassified"}, p


def test_unreadable_catalog_is_owner_never_auto():
    v = rr.classify([commit("a", "products/agents/frontend/src/pages/A.tsx")], ctx(unreadable=("active-scope.txt: OSError",)))
    assert v.tier == rr.OWNER and "catalog unreadable" in v.reasons[0]["detail"]


def test_empty_range_is_owner():
    assert rr.classify([], ctx()).tier == rr.OWNER


def test_clean_frontend_and_docs_range_is_auto_and_names_the_products():
    v = rr.classify([commit("a", "products/agents/frontend/src/pages/A.tsx"),
                     commit("b", "KNOWLEDGE-BASE/CONTEXT/PATTERNS/x.md", "products/social-wiring/backend/app/services/p.py")], ctx())
    assert v.tier == rr.AUTO and v.reasons == [] and v.products == ["agents", "social-wiring"]


def test_seed_change_rebuilds_every_live_product():
    v = rr.classify([commit("a", "seed/lib/frontend/src/components/Button.tsx")], ctx())
    assert v.tier == rr.AUTO and v.products == list(LIVE)


def test_new_route_and_data_deletion_come_from_the_added_lines():
    added = {("a" * 40, "products/agents/backend/app/routers/threads.py"): '@router.get("/threads/export")\ndef export(): ...',
             ("b" * 40, "products/agents/backend/app/services/purge.py"): 'client.table("threads").delete().eq("id", i).execute()'}
    c = ctx(added=lambda sha, path: added.get((sha, path), ""))
    v = rr.classify([commit("a", "products/agents/backend/app/routers/threads.py"),
                     commit("b", "products/agents/backend/app/services/purge.py"),
                     commit("c", "products/agents/frontend/src/pages/Z.tsx")], c)
    assert {r["code"] for r in v.reasons} == {"new_route", "data_deletion"}
    assert v.tier == rr.OWNER and v.held_at == "a" * 9 and v.blocked_auto_behind == 1


def test_commit_trailer_and_breaking_change_force_owner():
    assert rr.classify([commit("a", "products/agents/frontend/src/A.tsx", body="Release-Tier: owner")], ctx()).tier == rr.OWNER
    assert rr.classify([commit("a", "products/agents/frontend/src/A.tsx", subject="feat(api)!: drop v1")], ctx()).tier == rr.OWNER


def test_held_line_says_main_is_linear_and_what_waits():
    cs = [commit("a", "products/social-wiring/backend/migrations/9_x.sql"), commit("b", "products/agents/frontend/src/A.tsx"),
          commit("c", "products/agents/frontend/src/B.tsx")]
    v = rr.classify(cs, ctx())
    line = rr.held_line("p" * 40, "c" * 40, v)
    assert "tier=owner" in line and "prod_schema_data" in line and "migration" in line
    assert "main is linear: 2 later auto-tier commit(s) wait behind aaaaaaaaa" in line and "not reordered" in line


# -- a real repository -------------------------------------------------------------------------------------------
def _vcs(root: Path, *a: str) -> str:
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
    return subprocess.run(["git", *a], cwd=root, check=True, env=env, capture_output=True, text=True).stdout


def _write(root: Path, rel: str, text: str, msg: str) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    _vcs(root, "add", "-A")
    _vcs(root, "commit", "-q", "-m", msg)


def _runner(root: Path):
    def g(*a, env_extra=None, stdin=None):
        r = subprocess.run(["git", *a], cwd=root, capture_output=True, text=True, check=False)
        return r.returncode, r.stdout, r.stderr
    return g


def test_classify_range_on_a_real_repo(tmp_path):
    _vcs(tmp_path, "init", "-q", "-b", "main")
    _write(tmp_path, "README.md", "x", "init")
    base = _vcs(tmp_path, "rev-parse", "HEAD").strip()
    _write(tmp_path, "products/agents/frontend/src/A.tsx", "a", "feat(agents): a\n\nbody")
    _write(tmp_path, "products/agents/backend/app/routers/t.py", '@router.post("/x")\ndef x(): ...\n', "feat(agents): route")
    g = _runner(tmp_path)
    res = rr.classify_range(g, base, "HEAD", ctx(added=rr.git_added_lines(g)))
    assert res["tier"] == "owner" and [c["tier"] for c in res["commits"]] == ["auto", "owner"]
    assert "new_route" in {r["code"] for r in res["reasons"]} and res["line"].startswith("HELD ")
    res2 = rr.classify_range(g, base, "HEAD~1", ctx(added=rr.git_added_lines(g)))
    assert res2["tier"] == "auto" and res2["products"] == ["agents"]


def test_classify_range_unreadable_range_is_owner(tmp_path):
    _vcs(tmp_path, "init", "-q", "-b", "main")
    res = rr.classify_range(_runner(tmp_path), "nope", "HEAD", ctx())
    assert res["tier"] == "owner" and res["reasons"][0]["code"] == "unclassified"


def test_derived_context_reads_the_real_catalogs():
    c = rr.derive_context()
    assert c.unreadable == (), c.unreadable
    assert "core" in c.live and "deploy/fleet/docker-compose.prod.yml" in c.exposure_paths and c.route_re is not None
    assert any(p.endswith("access_tiers.py") for p in c.registry_paths)
