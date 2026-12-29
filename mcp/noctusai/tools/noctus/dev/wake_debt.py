"""Wake-debt ratchet — waking a product records its pre-existing keeper debt; only NEW debt blocks.

WHY (2026-12-29). The scope bot woke adconnect, commerce, community and dev-team. Every full-tree compliance keeper
then judged their OLD debt (adconnect alone: 10 user_metadata authz reads, 5 silent refusals, 4 organ re-implementations
...) and refused every commit that staged product code, in every worktree, for changes that never touched them. A
product the owner wakes must get its checks back (`KB § PATTERNS/architect/product-working-scope.md`), but its
history is not the next committer's to fix, and it must not disappear either.

THE MECHANISM (build triad, `KB § PATTERNS/common/gate-methodology-sync.md`):

  construction  `scope_settle.settle_scope_artifacts` calls :func:`record` for every product that WOKE, in the same
                bot commit that wakes it: every `check_*` keeper is run raw and the per-(keeper, file) counts of the
                woken product's issues land in ``deploy/fleet/woken-debt-baseline.json``. A slept product's entry is
                dropped (asleep = zero work). `noctus.dev.wake_debt action=record` is the same step by hand.
  ratchet       `compliance` wraps every `check_*` keeper with :func:`ratcheted`: an issue in a baselined product's
                file is hidden while that file's count is <= its baseline count; ONE more and every issue of that
                file shows (the per-file ratchet the house baselines use: line moves never re-red). The baseline
                only shrinks: `action=lower` (after a fix) and the keeper `check_wake_debt_baseline` refuses any
                count that grows or a product entry that no wake commit explains.
  visibility    every baselined (product, keeper, file) is a row of the living findings ledger ``wake-debt``
                (scanner = this baseline, deterministic), owned by the product. A SECURITY-class keeper's row is
                `class=security`, severity high, and names the security review; `check_findings_ledgers` fails while a
                baselined item has no row, so debt can never be admitted unseen.
  telemetry     each keeper call that hides something prints one stderr line (count, products, security flag) and
                records a gate event `wake-debt` (warn) — `gate_alignment` sees how much it carries.

Absorption SOURCES are not recorded: the keepers do not judge them at all (`compliance._active_product_dirs`); their
gaps are absorption input for the canon. ``NOCTUS_WAKE_DEBT_RAW=1`` turns the filter off (the raw debt, for audits).
KB § PATTERNS/architect/product-working-scope.md § 4f.
"""
from __future__ import annotations

import datetime as _dt
import functools
import inspect
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Callable

BASELINE_REL = "deploy/fleet/woken-debt-baseline.json"
RAW_ENV = "NOCTUS_WAKE_DEBT_RAW"
LEDGER = "wake-debt"
SECTION = "wake-debt"
GATE = "wake-debt"
#: keepers that are never ratcheted / measured: dispatchers, the ledger drift keeper (would cycle) and this one.
NOT_RATCHETED = frozenset({"check_all_products", "check_findings_ledgers", "check_wake_debt_baseline"})
#: a keeper is SECURITY-class when its name carries one of these (fails toward security: a false "security" costs a
#: review, a false "quality" hides a hole). Explicit names below cover the ones the words miss.
_SECURITY_WORDS = ("authz", "auth", "secret", "rls", "tenant", "security", "access_tier", "pii", "crypto", "token",
                   "signed_url", "sql", "bucket", "cors", "csrf", "xss", "injection", "password", "credential",
                   "permission", "org_role", "org_admin", "admin_gate", "anon_grant", "leak", "exposure", "grant", "policy", "secdef", "jwt",
                   "session", "sso", "oauth", "signature", "hmac", "public", "privacy", "lgpd")
SECURITY_KEEPERS = frozenset({"check_no_metadata_authz", "check_hand_copied_org_admin"})
_PRODUCT_PATH = re.compile(r"(?:^|/)products/([^/]+)(?:/(.*))?$")
_LINE_SUFFIX = re.compile(r"(?::\d+)+$")
_WOKE_SUBJECT = re.compile(r"sync product scope from catalog — woke: ([^;]*);")


def is_security(keeper: str) -> bool:
    return keeper in SECURITY_KEEPERS or any(w in keeper for w in _SECURITY_WORDS)


def _repo_root() -> Path:
    import settings

    return Path(settings.REPO_ROOT)


# ───────────────────────────── baseline file ─────────────────────────────
def baseline_path(root: Path) -> Path:
    return Path(root) / BASELINE_REL


_CACHE: dict[str, tuple[float, dict]] = {}


def load_baseline(root: Path) -> dict:
    """``{"products": {slug: {"woke_on", "woke_commit", "keepers": {keeper: {file: n}}, "unmeasured": [...]}}}``.
    A missing file is an empty baseline (nothing hidden). An unreadable one hides NOTHING and says so (fail closed)."""
    p = baseline_path(root)
    try:
        mtime = p.stat().st_mtime
    except OSError:
        return {"products": {}}
    hit = _CACHE.get(str(p))
    if hit and hit[0] == mtime:
        return hit[1]
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(data.get("products"), dict):
            raise ValueError("no `products` object")
    except (OSError, ValueError) as exc:
        print(f"[wake-debt] {BASELINE_REL} unreadable ({exc}); NO debt is hidden", file=sys.stderr)
        data = {"products": {}}
    _CACHE[str(p)] = (mtime, data)
    return data


def _dump(data: dict) -> str:
    return json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False) + "\n"


def write_baseline(root: Path, data: dict) -> None:
    data["_comment"] = ("GENERATED by noctus.dev.wake_debt (record on wake / lower after a fix). Shrink-only, never "
                        "hand-edit. KB § PATTERNS/architect/product-working-scope.md § 4f.")
    baseline_path(root).parent.mkdir(parents=True, exist_ok=True)
    baseline_path(root).write_text(_dump(data), encoding="utf-8")
    _CACHE.pop(str(baseline_path(root)), None)


# ───────────────────────────── attribution + filter ─────────────────────────────
def attribute(issue: Any, root: Path) -> tuple[str, str] | None:
    """(product, file key) of an issue, or None. File key = ``products/<slug>/<rel>`` with any `:line` stripped."""
    if not isinstance(issue, dict):
        return None
    raw = str(issue.get("file") or issue.get("path") or "")
    if raw:
        raw = _LINE_SUFFIX.sub("", raw)
        try:
            p = Path(raw)
            if p.is_absolute():
                raw = p.resolve().relative_to(Path(root).resolve()).as_posix()
        except ValueError:
            pass
        m = _PRODUCT_PATH.search(raw)
        if m:
            return m.group(1), f"products/{m.group(1)}" + (f"/{m.group(2)}" if m.group(2) else "")
    prod = issue.get("product")
    if isinstance(prod, str) and prod:
        return prod, f"products/{prod}"
    return None


def filter_issues(keeper: str, issues: list, root: Path, *, emit: bool = True) -> list:
    """Hide the issues the wake baseline covers (per file: count <= baseline). Everything else passes untouched."""
    products = load_baseline(root).get("products") or {}
    if not products or not issues:
        return issues
    groups: dict[tuple[str, str], list[int]] = {}
    for i, issue in enumerate(issues):
        a = attribute(issue, root)
        if a and a[0] in products and a[1] in ((products[a[0]].get("keepers") or {}).get(keeper) or {}):
            groups.setdefault(a, []).append(i)
    hidden: set[int] = set()
    per_product: dict[str, int] = {}
    for (prod, fkey), idx in groups.items():
        allowed = int(products[prod]["keepers"][keeper][fkey])
        if len(idx) <= allowed:
            hidden.update(idx)
            per_product[prod] = per_product.get(prod, 0) + len(idx)
        else:
            for i in idx:
                issues[i]["wake_debt_baseline"] = allowed
    if not hidden:
        return issues
    if emit:
        _announce(keeper, per_product)
    return [x for i, x in enumerate(issues) if i not in hidden]


def _announce(keeper: str, per_product: dict[str, int]) -> None:
    n = sum(per_product.values())
    where = ", ".join(f"{p}: {c}" for p, c in sorted(per_product.items()))
    sec = " SECURITY-class — open for security review" if is_security(keeper) else ""
    print(f"[wake-debt] {keeper}: {n} item(s) present when the product woke, not blocking ({where});{sec} "
          f"tracked in findings ledger `{LEDGER}`; a fix lowers the baseline (`--wake-debt lower`).", file=sys.stderr)
    try:
        from tools.noctus.dev import gate_alignment as ga

        ga.record_event(GATE, "warn", kind="compliance", target=keeper, reason=f"hid {n} baselined ({where})",
                        source="wake_debt")
    except Exception as exc:  # noqa: BLE001 - telemetry never changes a verdict
        print(f"[wake-debt] gate event not recorded ({exc}); verdict unchanged", file=sys.stderr)


def _root_from_call(sig: inspect.Signature | None, args: tuple, kwargs: dict) -> Path:
    if sig is not None:
        try:
            bound = sig.bind_partial(*args, **kwargs).arguments
        except TypeError:
            bound = {}
        for name in ("repo_root", "root"):
            v = bound.get(name)
            if isinstance(v, (str, Path)) and str(v):
                return Path(v)
        for name in ("products_dir", "products"):
            v = bound.get(name)
            if isinstance(v, (str, Path)) and str(v):
                return Path(v).parent
    return _repo_root()


def ratcheted(name: str, fn: Callable) -> Callable:
    """Wrap a `check_*` keeper with the wake-debt filter (list results only; anything else passes through)."""
    if getattr(fn, "_wake_debt_ratcheted", False):
        return fn
    try:
        sig = inspect.signature(fn)
    except (TypeError, ValueError):
        sig = None

    @functools.wraps(fn)
    def _wrapped(*args, **kwargs):
        res = fn(*args, **kwargs)
        if not isinstance(res, list) or not res or os.environ.get(RAW_ENV):
            return res
        return filter_issues(name, res, _root_from_call(sig, args, kwargs))

    _wrapped._wake_debt_ratcheted = True  # type: ignore[attr-defined]
    return _wrapped


def install(namespace: dict, module_name: str) -> int:
    """Wrap every `check_*` function DEFINED in ``module_name`` (compliance calls this once, at import end)."""
    n = 0
    for name, fn in list(namespace.items()):
        if (name.startswith("check_") and name not in NOT_RATCHETED and inspect.isfunction(fn)
                and getattr(fn, "__module__", "") == module_name):
            namespace[name] = ratcheted(name, fn)
            n += 1
    return n


# ───────────────────────────── measure / record / lower ─────────────────────────────
def _measurable_keepers() -> list[tuple[str, Callable]]:
    from tools.noctus.dev import compliance as c

    out = []
    for name, fn in sorted(vars(c).items()):
        if not name.startswith("check_") or name in NOT_RATCHETED or not callable(fn):
            continue
        raw = inspect.unwrap(fn)
        try:
            params = list(inspect.signature(raw).parameters.values())
        except (TypeError, ValueError):
            continue
        if not params or params[0].name not in ("repo_root", "root"):
            continue
        if any(p.default is inspect.Parameter.empty and p.kind not in (p.VAR_POSITIONAL, p.VAR_KEYWORD) for p in params[1:]):
            continue
        out.append((name, raw))
    return out


def measure(root: Path, products: list[str], *, keepers: list[tuple[str, Callable]] | None = None) -> dict:
    """Run every root-only keeper RAW and count each product's issues per (keeper, file). Env-state issues (machine
    state, not code) are ignored; a keeper that raises is `unmeasured` (named, never silently a zero)."""
    want = set(products)
    counts: dict[str, dict[str, dict[str, int]]] = {p: {} for p in products}
    unmeasured: list[dict] = []
    prev = os.environ.get(RAW_ENV)
    os.environ[RAW_ENV] = "1"  # a keeper composed of other (wrapped) keepers must count RAW too
    try:
        results = []
        for name, fn in (keepers if keepers is not None else _measurable_keepers()):
            try:
                results.append((name, fn(Path(root))))
            except Exception as exc:  # noqa: BLE001 - one keeper failing never stops the record; it is reported
                unmeasured.append({"keeper": name, "error": f"{type(exc).__name__}: {exc}"[:300]})
    finally:
        if prev is None:
            os.environ.pop(RAW_ENV, None)
        else:
            os.environ[RAW_ENV] = prev
    for name, res in results:
        if not isinstance(res, list):
            continue
        for issue in res:
            if not isinstance(issue, dict) or issue.get("env_state"):
                continue
            a = attribute(issue, root)
            if a and a[0] in want:
                files = counts[a[0]].setdefault(name, {})
                files[a[1]] = files.get(a[1], 0) + 1
    return {"counts": counts, "unmeasured": unmeasured}


def wake_commit_of(root: Path, slug: str) -> str:
    """The newest scope-bot commit whose subject says `slug` woke ('' when none)."""
    try:
        out = subprocess.run(["git", "log", "--format=%H%x09%s", "-n", "200", "--", "deploy/fleet/active-scope.txt"],
                             cwd=str(root), capture_output=True, text=True, timeout=30, check=False).stdout
    except (OSError, subprocess.SubprocessError):
        return ""
    for line in out.splitlines():
        sha, _, subject = line.partition("\t")
        m = _WOKE_SUBJECT.search(subject)
        if m and slug in m.group(1).split():
            return sha
    return ""


def _sources(root: Path) -> set[str]:
    from tools.noctus.dev import absorption_sources as _abs

    sources, err = _abs.load_sources(str(root))
    if err:
        print(f"[wake-debt] absorption ledger unreadable ({err}); no product is skipped as a source", file=sys.stderr)
        return set()
    return set(sources)


def record(root: Path | None = None, products: list[str] | None = None, *, confirm: bool = False,
           woke_commit: str | None = None, keepers: list[tuple[str, Callable]] | None = None) -> dict:
    """Record the debt of newly-woken products. Refuses a product already baselined (the ratchet only shrinks),
    asleep, or an absorption source (not judged at all). DRY-RUN unless confirm=True."""
    from tools.noctus.dev.product_scope import read_active_scope

    root = Path(root or _repo_root())
    data = json.loads(json.dumps(load_baseline(root)))
    active = set(read_active_scope(root) or [])
    sources = _sources(root)
    refused, todo = {}, []
    for p in products or []:
        if p in (data.get("products") or {}):
            refused[p] = "already baselined — the ratchet only shrinks (`action=lower`); sleep + wake re-records"
        elif p not in active:
            refused[p] = "not awake (deploy/fleet/active-scope.txt) — an asleep product gets zero work"
        elif p in sources:
            refused[p] = "absorption source — the keepers do not judge it (its gaps are absorption input)"
        else:
            todo.append(p)
    if not todo:
        return {"ok": not refused, "status": "nothing_to_record", "refused": refused}
    t0 = time.time()
    m = measure(root, todo, keepers=keepers)
    entries = {}
    for p in todo:
        entries[p] = {
            "woke_on": _dt.date.today().isoformat(),
            "woke_commit": woke_commit if woke_commit is not None else (wake_commit_of(root, p) or "this-commit"),
            "keepers": {k: dict(sorted(v.items())) for k, v in sorted(m["counts"][p].items())},
            "unmeasured": sorted(u["keeper"] for u in m["unmeasured"]),
        }
    summary = {p: {k: sum(v.values()) for k, v in e["keepers"].items()} for p, e in entries.items()}
    out = {"ok": True, "status": "planned", "products": summary, "entries": entries, "refused": refused,
           "unmeasured": m["unmeasured"], "seconds": round(time.time() - t0, 1),
           "security": {p: sorted(k for k in e["keepers"] if is_security(k)) for p, e in entries.items()}}
    if not confirm:
        return out
    data.setdefault("products", {}).update(entries)
    write_baseline(root, data)
    out["status"] = "recorded"
    out["baseline"] = BASELINE_REL
    return out


def drop_slept(root: Path, slept: list[str]) -> list[str]:
    """Remove the entries of products that went to sleep (asleep = zero work; a re-wake records afresh)."""
    data = json.loads(json.dumps(load_baseline(root)))
    gone = [p for p in slept if p in (data.get("products") or {})]
    for p in gone:
        del data["products"][p]
    if gone:
        write_baseline(root, data)
    return gone


def lower(root: Path | None = None, *, confirm: bool = False,
          keepers: list[tuple[str, Callable]] | None = None) -> dict:
    """Shrink every baselined count to what the keepers see now (never grows; zero entries removed)."""
    root = Path(root or _repo_root())
    data = json.loads(json.dumps(load_baseline(root)))
    products = data.get("products") or {}
    if not products:
        return {"ok": True, "status": "nothing_baselined"}
    names = sorted({k for e in products.values() for k in (e.get("keepers") or {})})
    if keepers is None:
        from tools.noctus.dev import compliance as c

        keepers = [(k, inspect.unwrap(getattr(c, k))) for k in names if hasattr(c, k)]
    m = measure(root, list(products), keepers=keepers)
    measured = {k for k, _ in keepers} - {u["keeper"] for u in m["unmeasured"]}
    lowered: dict[str, dict[str, int]] = {}
    for p, e in products.items():
        for k, files in list((e.get("keepers") or {}).items()):
            now = m["counts"][p].get(k, {})
            for f, n in list(files.items()):
                if k not in measured:
                    continue  # unmeasured / gone keeper: never lowered on a blind read
                cur = min(int(n), now.get(f, 0))
                if cur < int(n):
                    lowered.setdefault(p, {})[f"{k} {f}"] = int(n) - cur
                    if cur:
                        files[f] = cur
                    else:
                        del files[f]
            if not files:
                del e["keepers"][k]
    out = {"ok": True, "status": "planned" if lowered else "up_to_date", "lowered": lowered,
           "unmeasured": m["unmeasured"]}
    if confirm and lowered:
        write_baseline(root, data)
        out["status"] = "lowered"
    return out


def status(root: Path | None = None) -> dict:
    root = Path(root or _repo_root())
    products = load_baseline(root).get("products") or {}
    return {"ok": True, "baseline": BASELINE_REL, "products": {
        p: {"woke_on": e.get("woke_on"), "woke_commit": e.get("woke_commit"),
            "items": sum(sum(v.values()) for v in (e.get("keepers") or {}).values()),
            "by_keeper": {k: sum(v.values()) for k, v in (e.get("keepers") or {}).items()},
            "security": sorted(k for k in (e.get("keepers") or {}) if is_security(k)),
            "unmeasured": e.get("unmeasured", [])} for p, e in sorted(products.items())}}


# ───────────────────────────── backstop keeper ─────────────────────────────
def _git_show(root: Path, ref: str, rel: str) -> str | None:
    try:
        r = subprocess.run(["git", "show", f"{ref}:{rel}"], cwd=str(root), capture_output=True, text=True,
                           timeout=30, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout if r.returncode == 0 else None


def check(root: Path | None = None, base_ref: str = "origin/dev") -> list[dict]:
    """Shrink-only: vs `base_ref`, no (product, keeper, file) count grows, and a NEW product entry must be awake and
    explained by a wake (absent from base's active-scope, or a scope-bot `woke:` commit naming it)."""
    from tools.noctus.dev.product_scope import _parse as _parse_scope, read_active_scope

    root = Path(root or _repo_root())
    cur = load_baseline(root).get("products") or {}
    base_text = _git_show(root, base_ref, BASELINE_REL)
    try:
        base = (json.loads(base_text).get("products") or {}) if base_text else {}
    except ValueError:
        base = {}
    base_scope_text = _git_show(root, base_ref, "deploy/fleet/active-scope.txt")
    base_active = set(_parse_scope(base_scope_text)) if base_scope_text else set()
    active = set(read_active_scope(root) or [])
    out: list[dict] = []

    def _i(msg: str) -> None:
        out.append({"file": BASELINE_REL, "severity": "high", "issue": msg + " The wake-debt baseline only shrinks: "
                    "it is written by `noctus.dev.wake_debt` (record on wake, lower after a fix), never by hand. "
                    "KB § PATTERNS/architect/product-working-scope.md § 4f."})

    for p, e in sorted(cur.items()):
        if p not in active:
            _i(f"{p} is baselined but asleep — drop its entry (scope settle does).")
        if p not in base:
            if p in active and (p not in base_active or wake_commit_of(root, p)):
                continue
            _i(f"{p} is a NEW entry no wake explains (awake at {base_ref} and no scope-bot `woke:` commit names it).")
            continue
        for k, files in (e.get("keepers") or {}).items():
            for f, n in files.items():
                was = int(((base[p].get("keepers") or {}).get(k) or {}).get(f, 0))
                if int(n) > was:
                    _i(f"{p} {k} {f}: {was} -> {n} grew.")
    return out


# ───────────────────────────── findings ledger ─────────────────────────────
def current_rows(root: Path) -> dict[str, dict]:
    """Ledger scanner: one row per baselined (product, keeper, file) — deterministic, from the committed baseline."""
    rows: dict[str, dict] = {}
    for p, e in sorted((load_baseline(root).get("products") or {}).items()):
        for k, files in sorted((e.get("keepers") or {}).items()):
            sec = is_security(k)
            for f, n in sorted(files.items()):
                rows[f"wake:{p}:{k}:{f}"] = {
                    "section": SECTION, "scope": p, "target": f, "keeper": k,
                    "class": "security" if sec else "quality", "severity": "high" if sec else "medium",
                    "note": (("SECURITY — route to the security agent for review. " if sec else "")
                             + f"{n} `{k}` item(s) present when {p} woke on {e.get('woke_on')} "
                               f"(commit {str(e.get('woke_commit'))[:12]}); baselined, only new ones block. Fix, "
                               "then `--wake-debt lower` + `--findings-ledger-reconcile wake-debt`.")}
    return rows


def _register_ledger():
    from tools.noctus.dev import findings_ledger as gl

    return gl.register_ledger(gl.LedgerType(
        name=LEDGER, prefix="WD", path="project-history/wake-debt/findings.ndjson",
        summary="project-history/wake-debt/FINDINGS.md", extra={"class": ("security", "quality"), "keeper": None},
        sections=(SECTION,), scanner=current_rows,
    ))


def file_findings(root: Path | None = None, *, confirm: bool = False) -> dict:
    """File every baselined item still without a ledger row, in ONE store write (works from CI and any checkout)."""
    from tools.noctus.dev import findings_ledger as gl

    root = Path(root or _repo_root())
    lt = gl.get(LEDGER)
    have = gl.load(lt, root)
    missing = {k: v for k, v in current_rows(root).items() if k not in have or have[k]["status"] == "fixed"}
    counts: dict[str, dict[str, int]] = {}
    for v in missing.values():
        c = counts.setdefault(v["scope"], {})
        c[v["keeper"]] = c.get(v["keeper"], 0) + 1
    out = {"ok": True, "status": "planned" if missing else "up_to_date", "rows": len(missing), "by_product": counts}
    if not confirm or not missing:
        return out

    def fn(rows: dict[str, dict]) -> dict:
        for k, v in missing.items():
            if k not in rows or rows[k]["status"] == "fixed":
                rows[k] = gl._row(lt, k, v, SECTION, "wake_debt")
        return {"ok": True}

    res = gl._mutate(lt, root, fn, f"wake-debt: file {len(missing)} baselined item(s)")
    out.update(status="filed" if res.get("ok") else "error", store=res.get("store"), error=res.get("error"))
    out["ok"] = bool(res.get("ok"))
    return out


# ───────────────────────────── MCP ─────────────────────────────
def run(action: str = "status", products: list[str] | None = None, confirm: bool = False,
        worktree_path: str | None = None) -> dict:
    root = Path(worktree_path) if worktree_path else _repo_root()
    if action == "status":
        return status(root)
    if action == "record":
        out = record(root, products or [], confirm=confirm)
        if confirm and out.get("status") == "recorded":
            out["findings"] = file_findings(root, confirm=True)
        return out
    if action == "lower":
        return lower(root, confirm=confirm)
    if action == "file":
        return file_findings(root, confirm=confirm)
    if action == "check":
        issues = check(root)
        return {"ok": not issues, "status": "clean" if not issues else "drift", "issues": issues}
    return {"ok": False, "error": f"unknown action {action!r}: status | record | lower | file | check"}


def register(server) -> None:
    @server.tool(
        name="noctus.dev.wake_debt",
        description=(
            "Wake-debt ratchet: waking a product records its pre-existing keeper debt so only NEW debt blocks "
            "commits, and files every recorded item in the findings ledger `wake-debt` (SECURITY-class keepers: "
            "class=security, routed to security review). action=status (read) | record products=[slugs] (newly "
            "woken, awake, not an absorption source; runs every keeper raw, ~minutes) | lower (shrink counts to "
            "what the keepers see now; never grows) | file (rows for baselined items without one, one store write) "
            "| check (shrink-only backstop). Writes are DRY-RUN unless confirm=True. Scope settle calls record on "
            "every wake. KB § PATTERNS/architect/product-working-scope.md § 4f."
        ),
    )
    def _wake_debt(action: str = "status", products: list[str] | None = None, confirm: bool = False,
                   worktree_path: str | None = None) -> dict:
        return run(action, products, confirm, worktree_path)
