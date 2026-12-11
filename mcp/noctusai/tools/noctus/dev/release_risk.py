"""release_risk: the risk tier of a landed range - `auto` (the steward may cut it on its own) or `owner` (held).

WHY (2026-12-11). Code that passed the merge queue waited a median 26.8 h (p90 106.8 h) to reach prod, because every cut
needed the owner's ask, while the prod image build itself takes 10-15 min. The owner: "im not loosening the leash, im just
impatient with rookie decisions freezing the process". So the leash stays and gets a shape: a PURE function from the diff
(paths, added lines) and the commit metadata to a tier, with the reasons. Fail-closed: anything it cannot classify is `owner`.

What makes a range `owner` (each reason carries the rubric CATEGORY it answers to, KB release-steward.md § 10):
  migration                - a pending migration                                       -> prod_schema_data
  exposure_surface         - prod compose / tunnel ingress / build-and-push / consent  -> new_exposure_surface
  access_tier_registry     - the access-tier registry or its baselines                  -> new_exposure_surface
  new_route                - an added route decorator / include_router in backend code  -> new_exposure_surface
  money                    - billing / credits / checkout / payment / finance paths     -> money
  auth_legal               - auth / SSO / RLS / consent / legal / privacy paths         -> legal_consent
  outbound_messages        - WhatsApp / email / notification paths (behaviour change)   -> messages_to_people
  data_deletion            - added DELETE / DROP / TRUNCATE / rmtree in backend code    -> prod_schema_data
  infra_config             - env / compose / tunnel / fleet / workflows / Dockerfiles   -> infra_config
  commit_marked_owner      - a `Release-Tier: owner` trailer or a breaking-change mark  -> product_scope
  unclassified             - a path no rule knows                                       -> unclassified

Everything else is `auto`. Path SETS are derived where a catalog exists (the prod-exposure surfaces from `compliance`, the
access-tier registry path from `access_tiers`, the route decorator shape from `access_tier_guard`, the CI product/shared
split from `ci_scope`, the live set from `build_scope`); the keyword families (money, auth, outbound) are the one hand list
and live in this file only. Stdlib at import; the catalogs are imported lazily and a missing one makes the answer `owner`.

KB: PATTERNS/devops/release-steward.md § 10 (the rubric) and ship-consent-riders.md (the standing ask).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable

AUTO, OWNER = "auto", "owner"

#: the owner's questions (rubric); everything else is the steward's to decide from evidence and log
RUBRIC_CATEGORIES = ("money", "prod_schema_data", "messages_to_people", "new_exposure_surface", "legal_consent",
                     "product_scope")
#: hold categories that are NOT rubric questions (still held: the old rule stays for tier `owner`)
OTHER_CATEGORIES = ("infra_config", "unclassified", "predeploy_not_clean", "process")

GitFn = Callable[..., tuple[int, str, str]]
AddedFn = Callable[[str, str], str]

# -- path families ------------------------------------------------------------------------------------------------
_DOC_RE = re.compile(r"(\.(md|mdx|txt)$)|^(KNOWLEDGE-BASE|project-history|docs|projects|archive|features|system-design|"
                     r"templates|CLAUDE)/")
_TEST_RE = re.compile(r"(^|/)(tests?|__tests__|e2e|fixtures)/|(^|/)(conftest|test_[^/]*)\.py$|\.(test|spec)\.[jt]sx?$")
_MIGRATION_RE = re.compile(r"(^|/)migrations/[^/]+\.sql$")
_INFRA_RE = re.compile(r"^(deploy/|scripts/infra/|\.github/|docker-compose[^/]*\.yml$|start\.sh$|stop\.sh$)|"
                       r"(^|/)(Dockerfile[^/]*|compose\.[^/]+|\.env[^/]*|[^/]*\.env)$|(^|/)secrets?/")
_TOOLING_RE = re.compile(r"^(mcp/|\.claude/|\.claude-plugin/|scripts/|\.githooks/|bandit\.yml$|bandit-baseline\.json$)")
_META_RE = re.compile(r"^(VERSION|\.gitignore|\.gitattributes|LICENSE[^/]*|requirements[^/]*\.txt|package(-lock)?\.json|"
                      r"OPENAI\.md|findings\.md)$")
_PRODUCT_RE = re.compile(r"^products/([^/]+)/")
_DEPS_RE = re.compile(r"(^|/)(package(-lock)?\.json|requirements[^/]*\.txt)$")

def _short(*tokens: str) -> str:
    """Short tokens (sso, rls, sms...) match only at a word edge, so `association` is not `sso`; camelCase `useSSO` is."""
    return "|".join(f"(?<![a-z]){t}|{t}(?![a-z])" for t in tokens)


# the one hand list (no catalog names "which paths mean money / auth / outbound"); matched on the LOWERCASED path, so a
# camelCase file (`AICreditBadge.tsx`, `useAuth.ts`) is seen. Conservative on purpose: a false `owner` costs a held cut,
# a false `auto` costs a prod incident.
_MONEY_RE = re.compile(r"billing|credit|checkout|payment|wallet|stripe|invoice|fatura|subscription|assinatura|pricing|"
                       r"finance|d4sign|asaas|cobranca|recarga|topup|top_up")
_AUTH_RE = re.compile(r"auth(?!or)|login|consent|legal|lgpd|privacy|password|security|access[_-]?tiers?|api[_-]?tokens?|"
                      + _short("sso", "rls", "terms"))
_OUTBOUND_RE = re.compile(r"waha|whatsapp|e-?mail|mailer|smtp|notif|outbound|broadcast|campaign|newsletter|"
                          r"push_notification|" + _short("sms"))
_DELETE_RE = re.compile(r"\.delete\(|\bDELETE\s+FROM\b|\bDROP\s+(TABLE|SCHEMA|COLUMN)\b|\bTRUNCATE\b|\brmtree\(", re.I)
_INCLUDE_ROUTER_RE = re.compile(r"\binclude_router\(")
_BREAKING_RE = re.compile(r"^\w+(\([^)]*\))?!:|^BREAKING[ -]CHANGE:", re.M)
_OWNER_TRAILER_RE = re.compile(r"^Release-Tier:\s*owner\b", re.M | re.I)
_CODE_SURFACE_RE = re.compile(r"\.(py|sql)$")


def _reason(code: str, category: str, detail: str, *, sha: str = "", path: str = "") -> dict[str, str]:
    return {"code": code, "category": category, "detail": detail, **({"sha": sha[:9]} if sha else {}),
            **({"path": path} if path else {})}


@dataclass(frozen=True)
class Commit:
    """One commit of the range: `files` are (status, path); `added(sha, path)` returns the added lines of one file."""
    sha: str
    subject: str
    body: str
    files: tuple[tuple[str, str], ...]


@dataclass
class Context:
    """What the classifier needs from the repo. `awake` = active-scope slugs, `live` = the build-scope (deployed) set;
    `exposure_paths` / `registry_paths` / `route_re` are the derived catalogs (see `derive_context`)."""
    awake: frozenset[str] = frozenset()
    live: tuple[str, ...] = ()
    exposure_paths: frozenset[str] = frozenset()
    registry_paths: tuple[str, ...] = ()
    route_re: re.Pattern[str] | None = None
    added: AddedFn = field(default=lambda sha, path: "")
    #: a catalog that could not be read; any entry makes the verdict `owner` (unmeasurable is never auto)
    unreadable: tuple[str, ...] = ()


@dataclass
class Verdict:
    tier: str
    reasons: list[dict[str, str]]
    commits: list[dict[str, Any]]
    products: list[str]
    #: first owner-tier commit in history order, and how many later commits are auto-tier but wait behind it
    held_at: str | None = None
    blocked_auto_behind: int = 0

    def as_dict(self) -> dict[str, Any]:
        return {"tier": self.tier, "reasons": self.reasons, "products": self.products, "held_at": self.held_at,
                "blocked_auto_behind": self.blocked_auto_behind, "commits": self.commits}


def derive_context(*, added: AddedFn | None = None, root: Any = None) -> Context:
    """The Real context: every set comes from its catalog, never a copy. A catalog that cannot be read is recorded in
    `unreadable` (the verdict becomes `owner`) instead of silently shrinking a set."""
    unreadable: list[str] = []
    awake: frozenset[str] = frozenset()
    live: tuple[str, ...] = ()
    exposure: frozenset[str] = frozenset()
    registry: tuple[str, ...] = ()
    route_re = None
    try:
        from pathlib import Path

        from settings import REPO_ROOT
        base = Path(root) if root else Path(REPO_ROOT)
        active = base / "deploy" / "fleet" / "active-scope.txt"
        awake = frozenset(x.strip() for x in active.read_text(encoding="utf-8").splitlines()
                          if x.strip() and not x.lstrip().startswith("#"))
        if not awake:
            unreadable.append("active-scope.txt is empty")
    except Exception as exc:  # noqa: BLE001 - recorded, fail-closed
        unreadable.append(f"active-scope.txt: {type(exc).__name__}")
    try:
        from .build_scope import read_build_scope
        live = tuple(read_build_scope())
        if not live:
            unreadable.append("build-scope.txt is empty")
    except Exception as exc:  # noqa: BLE001
        unreadable.append(f"build-scope: {type(exc).__name__}")
    try:
        from . import compliance as _c
        exposure = frozenset({_c._PROD_COMPOSE_REL, _c._PROD_INGRESS_REL, _c._PROD_BUILD_PUSH_REL})
        registry = (str(_c._PROD_CONSENT_DIR_REL) + "/",)
    except Exception as exc:  # noqa: BLE001
        unreadable.append(f"compliance exposure surfaces: {type(exc).__name__}")
    try:
        from .access_tiers import REGISTRY_REL
        registry = (*registry, str(REGISTRY_REL), "project-history/access-tiers/")
    except Exception as exc:  # noqa: BLE001
        unreadable.append(f"access_tiers registry: {type(exc).__name__}")
    try:
        from .access_tier_guard import _ROUTE_RE
        route_re = _ROUTE_RE
    except Exception as exc:  # noqa: BLE001
        unreadable.append(f"access_tier_guard route shape: {type(exc).__name__}")
    return Context(awake=awake, live=live, exposure_paths=exposure, registry_paths=registry, route_re=route_re,
                   added=added or (lambda sha, path: ""), unreadable=tuple(unreadable))


def _is_docs_or_test(path: str) -> bool:
    return bool(_DOC_RE.search(path) or _TEST_RE.search(path))


def classify_path(path: str, ctx: Context) -> list[dict[str, str]]:
    """Reasons a single PATH forces owner tier (empty = no path-level objection). `unclassified` is returned when no
    rule knows the path at all - the fail-closed case."""
    p = path.strip()
    if not p or p.startswith('"') or ".." in p.split("/"):
        return [_reason("unclassified", "unclassified", "path could not be read safely", path=path)]
    pm = _PRODUCT_RE.match(p)
    if pm and ctx.awake and pm.group(1) not in ctx.awake:
        return []  # an ASLEEP product: zero work, and no image of it is built or deployed
    if p in ctx.exposure_paths:
        return [_reason("exposure_surface", "new_exposure_surface", "prod exposure surface (compose/ingress/build-and-push)", path=p)]
    if any(p == r or (r.endswith("/") and p.startswith(r)) for r in ctx.registry_paths):
        return [_reason("access_tier_registry", "new_exposure_surface", "access-tier registry / baseline or prod consent record", path=p)]
    if _MIGRATION_RE.search(p):
        return [_reason("migration", "prod_schema_data", "a migration is pending", path=p)]
    if _INFRA_RE.search(p):
        return [_reason("infra_config", "infra_config", "env / compose / tunnel / fleet / workflow / Dockerfile", path=p)]
    if _is_docs_or_test(p):
        return []
    out: list[dict[str, str]] = []
    low = p.lower()
    if _MONEY_RE.search(low):
        out.append(_reason("money", "money", "money / billing / credits / checkout path", path=p))
    if _AUTH_RE.search(low):
        out.append(_reason("auth_legal", "legal_consent", "auth / SSO / RLS / consent / legal path", path=p))
    if _OUTBOUND_RE.search(low):
        out.append(_reason("outbound_messages", "messages_to_people", "outbound message path (WhatsApp / email / notifications)", path=p))
    if out:
        return out
    m = _PRODUCT_RE.match(p)
    known = (m is not None) or p.startswith("seed/") or bool(_TOOLING_RE.match(p)) or bool(_META_RE.match(p))
    if not known:
        return [_reason("unclassified", "unclassified", "no rule knows this path", path=p)]
    return []


def _content_reasons(c: Commit, ctx: Context) -> list[dict[str, str]]:
    """Added-line checks for the code files a commit touches (routes, deletions)."""
    out: list[dict[str, str]] = []
    for status, path in c.files:
        if status.startswith("D") or _is_docs_or_test(path) or not _CODE_SURFACE_RE.search(path):
            continue
        pm = _PRODUCT_RE.match(path)
        if not (path.startswith("seed/") or pm):
            continue
        if pm and ctx.awake and pm.group(1) not in ctx.awake:
            continue
        text = ctx.added(c.sha, path)
        if not text:
            continue
        if ctx.route_re is not None and (ctx.route_re.search(text) or _INCLUDE_ROUTER_RE.search(text)):
            out.append(_reason("new_route", "new_exposure_surface", "adds a route / mounts a router", sha=c.sha, path=path))
        if _DELETE_RE.search(text):
            out.append(_reason("data_deletion", "prod_schema_data", "adds a delete / drop / truncate", sha=c.sha, path=path))
    return out


def classify_commit(c: Commit, ctx: Context) -> list[dict[str, str]]:
    reasons: list[dict[str, str]] = []
    full = f"{c.subject}\n{c.body}"
    if _OWNER_TRAILER_RE.search(full):
        reasons.append(_reason("commit_marked_owner", "product_scope", "Release-Tier: owner trailer", sha=c.sha))
    if _BREAKING_RE.search(full):
        reasons.append(_reason("commit_marked_owner", "product_scope", "marked as a breaking change", sha=c.sha))
    for status, path in c.files:
        for r in classify_path(path, ctx):
            reasons.append({**r, "sha": c.sha[:9]})
        if status.startswith("D") and _MIGRATION_RE.search(path):
            reasons.append(_reason("migration", "prod_schema_data", "a migration file is deleted", sha=c.sha, path=path))
    reasons.extend(_content_reasons(c, ctx))
    return reasons


def affected_products(paths: list[str], ctx: Context) -> list[str]:
    """The product images a diff changes: the CI classifier's own split (shared roots rebuild every live product)."""
    from .ci_scope import classify as ci_classify
    scope = ci_classify(paths)
    live = list(ctx.live)
    if scope.shared_changed:
        return live
    return [s for s in live if s in scope.changed_products]


def classify(commits: list[Commit], ctx: Context) -> Verdict:
    """The tier of `commits` (oldest first). Empty or unreadable catalogs -> owner."""
    reasons: list[dict[str, str]] = []
    per: list[dict[str, Any]] = []
    for u in ctx.unreadable:
        reasons.append(_reason("unclassified", "unclassified", f"catalog unreadable: {u}"))
    if not commits:
        reasons.append(_reason("unclassified", "unclassified", "empty range: nothing to judge"))
    held_at: str | None = None
    for c in commits:
        cr = classify_commit(c, ctx)
        per.append({"sha": c.sha[:9], "subject": c.subject[:100], "tier": OWNER if cr else AUTO,
                    "reasons": sorted({r["code"] for r in cr})})
        reasons.extend(cr)
        if cr and held_at is None:
            held_at = c.sha[:9]
    paths = sorted({p for c in commits for s, p in c.files if not s.startswith("D")} | {p for c in commits for s, p in c.files if s.startswith("D")})
    products = affected_products(paths, ctx) if paths else []
    tier = OWNER if reasons else AUTO
    behind = 0
    if held_at is not None:
        idx = next(i for i, x in enumerate(per) if x["sha"] == held_at)
        behind = sum(1 for x in per[idx + 1:] if x["tier"] == AUTO)
    return Verdict(tier=tier, reasons=_dedupe(reasons), commits=per, products=products,
                   held_at=held_at, blocked_auto_behind=behind)


def _dedupe(reasons: list[dict[str, str]]) -> list[dict[str, str]]:
    seen: set[tuple[str, str, str]] = set()
    out: list[dict[str, str]] = []
    for r in reasons:
        k = (r["code"], r.get("path", ""), r.get("sha", ""))
        if k not in seen:
            seen.add(k)
            out.append(r)
    return out


def held_line(base: str, tip: str, v: Verdict, limit: int = 3) -> str:
    """The ONE line the owner digest / inbox shows for a held range."""
    cats = sorted({r["category"] for r in v.reasons})
    first = [f"{r['code']}{(':' + r['path']) if r.get('path') else ''}" for r in v.reasons[:limit]]
    more = f" (+{len(v.reasons) - limit} more)" if len(v.reasons) > limit else ""
    line = f"HELD {base[:9]}..{tip[:9]} tier=owner [{', '.join(cats)}]: {'; '.join(first)}{more}"
    if v.held_at and v.blocked_auto_behind:
        line += (f" | main is linear: {v.blocked_auto_behind} later auto-tier commit(s) wait behind {v.held_at}"
                 " (history is not reordered)")
    return line


# -- git adapter ---------------------------------------------------------------------------------------------------
def load_commits(git: GitFn, base: str, tip: str) -> tuple[list[Commit] | None, str]:
    """`base..tip` oldest first with name-status per commit (first-parent diff for merges). None + why on a git failure."""
    rc, out, err = git("-c", "core.quotepath=false", "log", "--reverse", "--first-parent", "-m", "--name-status",
                       "--format=%x1e%H%x1f%s%x1f%b%x1f", f"{base}..{tip}")
    if rc != 0:
        return None, (err.strip() or out.strip())[:300]
    commits: list[Commit] = []
    for rec in out.split("\x1e")[1:]:
        parts = rec.split("\x1f")
        if len(parts) < 4:
            return None, "unparseable git log record"
        sha, subject, body, tail = parts[0], parts[1], parts[2], parts[3]
        files: list[tuple[str, str]] = []
        for ln in tail.splitlines():
            if not ln.strip():
                continue
            cols = ln.split("\t")
            if len(cols) < 2:
                return None, f"unparseable name-status line: {ln[:80]!r}"
            files.extend((cols[0], c) for c in cols[1:])
        commits.append(Commit(sha=sha.strip(), subject=subject, body=body, files=tuple(files)))
    return commits, ""


def git_added_lines(git: GitFn) -> AddedFn:
    def added(sha: str, path: str) -> str:
        rc, out, _e = git("show", "--format=", "-U0", "--first-parent", "-m", sha, "--", path)
        if rc != 0:
            return ""
        return "\n".join(ln[1:] for ln in out.splitlines() if ln.startswith("+") and not ln.startswith("+++"))
    return added


def classify_range(git: GitFn, base: str, tip: str, ctx: Context | None = None) -> dict[str, Any]:
    """`classify` over `base..tip`. A git failure is `owner` with an `unclassified` reason, never an exception."""
    commits, why = load_commits(git, base, tip)
    if commits is None:
        v = Verdict(tier=OWNER, reasons=[_reason("unclassified", "unclassified", f"cannot read the range: {why}")],
                    commits=[], products=[])
        return {"ok": True, **v.as_dict(), "base": base, "tip": tip}
    c = ctx or derive_context(added=git_added_lines(git))
    if ctx is None:
        c.added = git_added_lines(git)
    v = classify(commits, c)
    return {"ok": True, **v.as_dict(), "base": base, "tip": tip, "line": held_line(base, tip, v) if v.tier == OWNER else None}


def register(server) -> None:
    @server.tool(
        name="noctus.dev.release_risk",
        description=(
            "READ-ONLY risk tier of a landed range base..tip: `auto` (the steward may cut it) or `owner` (held), with the reasons "
            "(migration, exposure surface, route, money, auth/legal, outbound messages, data deletion, infra config, "
            "unclassified) and the products whose image changes. Fail-closed: unknown paths are `owner`. Default range: "
            "origin/prod..origin/main. CLI: --release-risk. KB § PATTERNS/devops/release-steward.md § 10"
        ),
    )
    def _release_risk(base: str = "origin/prod", tip: str = "origin/main", worktree_path: str | None = None) -> dict:
        import subprocess

        def git(*a: str, env_extra=None, stdin=None):  # noqa: ARG001 - the seam shape release.py uses
            r = subprocess.run(["git", *a], cwd=worktree_path or None, capture_output=True, text=True, check=False)  # noqa: S603
            return r.returncode, r.stdout, r.stderr
        return classify_range(git, base, tip)


__all__ = ["AUTO", "OWNER", "RUBRIC_CATEGORIES", "OTHER_CATEGORIES", "Commit", "Context", "Verdict", "classify",
           "classify_path", "classify_range", "derive_context", "held_line", "load_commits", "register"]
