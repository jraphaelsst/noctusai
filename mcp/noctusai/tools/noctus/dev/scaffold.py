"""Product scaffolding — create new products from the seed framework.

Migrations emitted by the scaffolded product MUST keep the canonical SQL
DDL conventions used elsewhere in the platform. Helpers live at
`noctusai_lib.domain.sql_templates` (`set_search_path`, `updated_at_function`,
`updated_at_trigger`, `rls_subquery_policy`). The bundled `001_seed.sql`
template uses placeholders that resolve to schema-correct SQL on scaffold;
at scaffold time the file is renamed to `001_<slug>.sql` and its header
is replaced with `noctusai_lib.sql.prelude(schema)` output by
``_canonicalize_seed_migration`` so every new product ships from a single
source of truth (closes the N=3 filename + N=10 hand-rolled-prelude
recurrence Engineer U surfaced in the imobi P2 close, 2026-05-10).
The regression tests at `tests/test_scaffold.py` (TestSqlTemplatesIntegration)
assert the scaffolded migration's `SET search_path` line + RLS policy line
match the helpers' output AND that the header is the canonical prelude AND
that the file lands at `001_<slug>.sql` — so future drift is caught at CI
rather than discovered via a broken migration.

**Two-phase scaffold (post-2026-05-05):**

The platform rule "seed CONTENT does not inherit; every new product's prose
is bespoke" requires that mechanical placeholder substitution alone is
insufficient — left unattended, scaffolded products carry the seed's
narrative DNA in their READMEs and MASTER-PROMPTs. The fix is a two-phase
flow:

1. **Interrogation** (``noctus.dev.scaffold_interrogate``) — returns the
   canonical question set. The agent carries them to the user; the user's
   answers form a ``brief`` dict.
2. **Scaffold with brief** (``noctus.dev.scaffold_product`` with
   ``brief={...}``) — copies the template, writes the brief to disk
   FIRST (durable record, survives any subsequent failure), runs
   mechanical placeholder substitution, then LLM-rewrites every prose
   surface (``README.md``, ``MASTER-PROMPT.md``) so the file speaks
   SPECIFICALLY about the new product, never echoing seed/template
   framing. The system prompt instructs the LLM accordingly.

Skip path — when ``brief=None``: write a stub brief that surfaces the
gap loudly, skip mechanical substitution (per user rule "if questions
skipped: LLM prose without mechanical"), still attempt LLM rewrite using
name+slug context only. Never silent-error.
"""
import asyncio
import concurrent.futures
import logging
import re
import shutil
import subprocess
from pathlib import Path

from workspace import get_noctusai_home, get_workspace_root, resolve_caller_root
from noctusai_lib.config.product_urls import canonical_prod_url
from noctusai_lib.sql import prelude

from .check_framework_deps import ensure_framework_deps_for_product
from .scaffold_overlay import OverlayError, apply_overlay, preflight as preflight_overlay

logger = logging.getLogger(__name__)


# ─── Interrogation flow ────────────────────────────────────────────────────
#
# Canonical question set the agent walks the user through before scaffolding.
# Stable structure: {key, prompt, required}. Required questions block the
# scaffold UNLESS the user explicitly opts into the skip path (brief=None).
# Edits here ripple to: the .scaffold-brief.md template format, the LLM
# system prompt's brief section, every test that asserts question count.
INTERROGATION_QUESTIONS: list[dict] = [
    {
        "key": "domain",
        "prompt": (
            "What real-world domain does this product serve? "
            "(e.g. 'B2B real estate analytics', 'social media post scheduling', "
            "'mental health therapy sessions')"
        ),
        "required": True,
    },
    {
        "key": "primary_users",
        "prompt": (
            "Who is the primary user? (e.g. 'real estate brokers', "
            "'small business marketing teams', 'licensed therapists')"
        ),
        "required": True,
    },
    {
        "key": "core_entities",
        "prompt": (
            "What are the 3-5 core entities/concepts? "
            "(e.g. for ERP: 'Imovel, Cliente, Negocio, Equipe')"
        ),
        "required": True,
    },
    {
        "key": "primary_workflows",
        "prompt": "Describe 1-3 primary workflows the product enables, end-to-end.",
        "required": True,
    },
    {
        "key": "key_integrations",
        "prompt": (
            "External services this product integrates with "
            "(LLMs, APIs, webhooks, etc.). 'none' is fine."
        ),
        "required": False,
    },
    {
        "key": "success_criteria",
        "prompt": (
            "How will we know the product is doing its job? "
            "(key metrics, user outcomes)"
        ),
        "required": False,
    },
    {
        "key": "naming_conventions",
        "prompt": (
            "Naming conventions specific to this product's domain? "
            "(e.g. 'use Portuguese for entities, English for code')"
        ),
        "required": False,
    },
]

# Prose surfaces — files that get FULL LLM rewrite (not just placeholder
# substitution). Adding a new file here makes it part of the bespoke-rewrite
# contract — the LLM will be invoked once per surface per scaffold call.
PROSE_SURFACES: tuple[str, ...] = ("README.md", "MASTER-PROMPT.md")


def scaffold_interrogate(name: str, slug: str, schema: str) -> dict:
    """Return the canonical question set for a new product scaffold.

    The agent walks the user through these questions before calling
    :func:`scaffold_product` with the captured answers as ``brief={...}``.
    No LLM calls happen here — pure data return; the agent is the
    interrogator (matches project-execution methodology where the planner
    interrogates before designing).

    Returns:
        ``{name, slug, schema, questions: [...], next_step: str}``
    """
    return {
        "name": name,
        "slug": slug,
        "schema": schema,
        "questions": list(INTERROGATION_QUESTIONS),
        "next_step": (
            f"Collect each answer from the user (required questions block "
            f"scaffold; optional ones may be empty). Then call "
            f"scaffold_product(name={name!r}, slug={slug!r}, schema={schema!r}, "
            f"backend_port=..., frontend_port=..., brief={{<key>: <answer>, ...}}). "
            f"Skip path: pass brief=None — surfaces the gap loudly, runs LLM "
            f"prose only on name+slug context, no mechanical substitution."
        ),
    }


def _write_scaffold_brief(target: Path, brief: dict | None) -> dict:
    """Write the brief to ``products/<slug>/.scaffold-brief.md`` BEFORE any
    other file edit. The brief is the durable record of why the product
    exists — future agents inheriting the product read it to recover the
    user's original intent.

    Per user rule (2026-05-05): brief writes happen FIRST; if a later step
    fails, the brief still survives. ``brief=None`` writes a SKIPPED stub
    that surfaces the gap loudly — silent fallback to "no record" is
    forbidden.
    """
    brief_path = target / ".scaffold-brief.md"
    if brief is None:
        body = (
            "# Scaffold brief — SKIPPED\n\n"
            "Interrogation was skipped at scaffold time. Future agents have "
            "no record of the user's original intent for this product. "
            "Prose surfaces (README, MASTER-PROMPT) were generated by LLM "
            "with name + slug + schema context only — they may not reflect "
            "the actual product domain accurately.\n\n"
            "**To recover:** ask the user to fill out the canonical question "
            "set (`noctus.dev.scaffold_interrogate`) retroactively, save the "
            "answers here, then rerun LLM rewrite on prose surfaces with the "
            "captured brief.\n"
        )
    else:
        lines = ["# Scaffold brief\n\n"]
        lines.append(
            "Captured at scaffold time. The LLM-rewritten prose surfaces "
            "(README.md, MASTER-PROMPT.md) reference these answers — "
            "edits here should be propagated to those files manually or via "
            "a re-rewrite pass.\n\n"
        )
        for question in INTERROGATION_QUESTIONS:
            key = question["key"]
            prompt = question["prompt"]
            answer = brief.get(key, "").strip() if isinstance(brief.get(key), str) else brief.get(key)
            lines.append(f"## {prompt}\n\n")
            if answer:
                lines.append(f"{answer}\n\n")
            else:
                lines.append("_(not answered)_\n\n")
        body = "".join(lines)

    try:
        brief_path.write_text(body, encoding="utf-8")
    except OSError as exc:
        return {"skipped": f"OSError writing {brief_path}: {exc}"}
    return {"path": str(brief_path), "skipped_brief": brief is None}


def _llm_system_prompt() -> str:
    """The system prompt instructs the LLM to NEVER echo seed/template
    framing. This is the load-bearing part of the bespoke-content rule."""
    return (
        "You are rewriting a product documentation file (README.md or "
        "MASTER-PROMPT.md) for a new product on the NoctusAI platform.\n\n"
        "The file you are given is a generic seed template. Your job is to "
        "rewrite it so the file speaks SPECIFICALLY about the new product, "
        "as if the new product was conceived standalone.\n\n"
        "HARD RULES:\n"
        "- NEVER mention 'seed', 'template', 'scaffold', 'placeholder', or "
        "any meta-framing that hints the file came from a generator. The new "
        "product was conceived standalone.\n"
        "- Preserve the structural sections (top-level headings) where they "
        "still make sense for the new product's domain. Drop sections that "
        "are seed-only.\n"
        "- Preserve all code references, file paths, env var names, and "
        "command names as-is — only rewrite PROSE.\n"
        "- Ground every prose paragraph in the new product's actual domain "
        "from the brief. Make the README a real README for the new product, "
        "not a generic boilerplate with the slug swapped in.\n"
        "- Output the COMPLETE rewritten file content, ready to write to "
        "disk. No preamble, no explanation, no markdown fence around the "
        "output."
    )


def _llm_user_prompt(
    *,
    name: str,
    slug: str,
    schema: str,
    brief: dict | None,
    template_content: str,
    surface_filename: str,
) -> str:
    """Build the user message: product identity + brief + original template."""
    if brief is None:
        brief_section = (
            "**No brief was provided** (interrogation skipped). Generate "
            "prose using only the name + slug + schema. Make reasonable "
            "domain assumptions from the slug and mark uncertainty "
            "explicitly with 'TODO: confirm with product owner'."
        )
    else:
        brief_lines = []
        for q in INTERROGATION_QUESTIONS:
            answer = brief.get(q["key"]) or "(not answered)"
            brief_lines.append(f"**{q['prompt']}**\n{answer}")
        brief_section = "\n\n".join(brief_lines)

    return (
        f"# New product\n"
        f"Name: {name}\n"
        f"Slug: {slug}\n"
        f"Schema: {schema}\n\n"
        f"# File you're rewriting\n{surface_filename}\n\n"
        f"# Brief (user's answers)\n{brief_section}\n\n"
        f"# Original template content (REWRITE THIS — return only the new content)\n"
        f"```\n{template_content}\n```"
    )


async def llm_rewrite_file_content(
    template_content: str,
    *,
    name: str,
    slug: str,
    schema: str,
    brief: dict | None,
    surface_filename: str,
    provider: str = "anthropic",
    model: str | None = None,
) -> str | None:
    """Call the LLM to rewrite a single prose surface for the new product.

    Returns the rewritten content on success; returns ``None`` (caller
    surfaces) when the LLM call fails. Public seam — tests
    monkey-patch this function directly.

    Provider defaults to ``"anthropic"`` (Claude is the recommended choice
    for prose rewrite; the platform's default is ``"openai"`` per
    ``noctusai_seed.llm_defaults`` but this is a per-call override).
    """
    try:
        # Imported lazily so tests that monkey-patch this function never
        # touch the LLM module's import-time configuration check.
        from noctusai_lib.integrations.llm import chat_completion
    except ImportError as exc:
        logger.warning("LLM module unavailable for scaffold rewrite: %s", exc)
        return None

    from ._ai_usage_sink import attributed as _attributed
    from ._llm_bootstrap import ensure_llm_configured

    ensure_llm_configured()  # funnel self-satisfies its precondition (and wires the dev-toolkit usage sink)
    try:
        result = await _attributed("dev.scaffold_rewrite", chat_completion(
            messages=[
                {"role": "system", "content": _llm_system_prompt()},
                {
                    "role": "user",
                    "content": _llm_user_prompt(
                        name=name,
                        slug=slug,
                        schema=schema,
                        brief=brief,
                        template_content=template_content,
                        surface_filename=surface_filename,
                    ),
                },
            ],
            provider=provider,
            model=model,
            temperature=0.4,
            max_tokens=4000,
            cache=False,
        ))
    except Exception as exc:  # noqa: BLE001 — surface every LLM failure
        logger.warning(
            "LLM rewrite failed for %s (slug=%s): %s",
            surface_filename, slug, exc,
        )
        return None

    return result


def _run_coro_blocking(coro):
    """Run an awaitable to completion from sync code, regardless of whether
    the caller is itself inside a running event loop. Uses a fresh loop in a
    worker thread when the current thread already has one (the MCP server
    case), and ``asyncio.run`` directly otherwise (CLI / direct-import case).
    """
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


def _run_llm_rewrites(
    target: Path,
    *,
    name: str,
    slug: str,
    schema: str,
    brief: dict | None,
    provider: str = "anthropic",
) -> dict[str, dict]:
    """Sync wrapper that calls :func:`llm_rewrite_file_content` for each
    prose surface and writes the result back to disk. LLM failures surface
    in the per-file result dict; never silent-fallback to seed content.
    """
    results: dict[str, dict] = {}
    for surface_name in PROSE_SURFACES:
        surface_path = target / surface_name
        if not surface_path.is_file():
            results[surface_name] = {"skipped": "file not present in template"}
            continue

        try:
            template_content = surface_path.read_text(encoding="utf-8")
        except OSError as exc:
            results[surface_name] = {"failed": f"OSError reading: {exc}"}
            continue

        rewritten = _run_coro_blocking(
            llm_rewrite_file_content(
                template_content,
                name=name,
                slug=slug,
                schema=schema,
                brief=brief,
                surface_filename=surface_name,
                provider=provider,
            )
        )
        if rewritten is None:
            results[surface_name] = {
                "failed": "LLM call returned None — file left as-is (seed content remains)"
            }
            continue

        try:
            surface_path.write_text(rewritten, encoding="utf-8")
        except OSError as exc:
            results[surface_name] = {"failed": f"OSError writing: {exc}"}
            continue

        results[surface_name] = {
            "rewritten": True,
            "bytes": len(rewritten),
            "provider": provider,
        }
    return results

# Workspace-aware: products/ created under the workspace's own root (so
# scaffold_product from a template lands in template's products/, not
# noc's). The seed template lives only in noc — fetched via get_noctusai_home().
# See mcp/noctusai/workspace.py + KB § PATTERNS/seed-workspace.md.
#
# These module-level constants resolve at import time to the MCP SERVER's
# startup workspace (typically noc main). For caller-aware resolution (a
# worktree-isolated engineer asking the tool to land its writes in the
# engineer's worktree, NOT main), pass `worktree_path` to `scaffold_product`
# / `delete_product` and the tool routes via `resolve_caller_root`. See
# `projects/mcp-worktree-path-resolution/` for the surfacing slip and the
# fix design.
REPO_ROOT = get_workspace_root()
PRODUCTS_DIR = REPO_ROOT / "products"
TEMPLATE_DIR = get_noctusai_home() / "templates" / "product-seed"


# Reserved port ranges. Each entry is (port, product_owner).
#
# NARROWED PURPOSE (2026-09-16, `derive-don't-sync-by-hand` fix): the
# ACTIVE-product source of truth is now derived live from start.sh's
# canonical `PRODUCTS` registry via :func:`_registry_ports` (same parser
# `noctus.dev.propagate` uses) — `reserve_port_range` / `list_available_ports`
# union THIS table with that live derivation. This table's own job going
# forward is HISTORICAL + deleted-product reservations only — a port a
# retired product once held and that must stay quarantined even after its
# registry row is gone (a live product's port never needs a manual entry
# here anymore; the registry already covers it). Before this fix, this
# table was the ONLY source (the old `--port <N>` regex scan of start.sh
# had gone dead — start.sh stopped emitting literal `--port` digits once
# products moved to registry rows), so every product's allocation had to
# be hand-backfilled here or risk a silent re-issue; that hand-maintained
# state itself drifted twice (see the 2026-08-09 / 2026-09-04 backfill
# comments below) and was found missing academia-de-reciclagem (8015/8190)
# and agents (8016/8200) on 2026-09-16 — `reserve_port_range` handed out
# academia's already-claimed 8015/8190 to a new `community` scaffold as a
# result. Not backfilled here: both are ACTIVE registry rows, so the live
# derivation already covers them; adding them here too would just be the
# hand-synced duplication this fix removes.
RESERVED_RANGES: list[tuple[int, str]] = [
    # Backend ports (8000-range)
    (8000, "core"),
    (8001, "erp-imobiliario"),
    (8002, "personal-finance"),
    (8003, "therapy-platform"),
    (8004, "seed"),
    (8005, "daily-life"),
    (8007, "adconnect"),
    (8009, "dev-team"),
    (5173, "core"),                # Core frontend (Vite default)
    (8080, "erp-imobiliario"),     # ERP frontend
    (8090, "personal-finance"),    # PF frontend
    (8095, "therapy-platform"),    # Therapy frontend
    (8100, "seed"),                # Seed frontend
    (8110, "daily-life"),          # Daily Life frontend
    (8123, "dev-team"),            # Dev Team frontend (off-pattern: see vite.config.ts)
    (8130, "adconnect"),           # AdConnect frontend
    # Backfilled 2026-08-09 (igig scaffold) — these shipped without being
    # registered here, so the table under-reported live allocations and a
    # future scaffold could have re-issued an occupied port.
    (8010, "orbity"),
    (8011, "social-wiring"),
    (8012, "knowledge-extractor"),
    (8013, "igig"),
    (8140, "orbity"),              # Orbity frontend
    # knowledge-extractor's native-dev frontend used to bind 8140 too, which
    # made `./start.sh` unrunnable with both products up. Resolved 2026-08-09
    # by moving KE to 8150 (its vite port is native-dev-only and independent
    # of the registry/factory map — `projects/container-first-codify-and-
    # absorb-ke/findings.md`). KE's :8140 OAuth redirect is a SEPARATE thing:
    # a transient local callback server pinned to noc's Google Console
    # registration, deliberately left alone.
    (8150, "knowledge-extractor"),  # KE frontend (native-dev only; house = 8012)
    (8160, "social-wiring"),       # Social Wiring frontend
    (8170, "igig"),                # IgIg frontend
    # Backfilled 2026-09-04 (permutas absorption): p-studio shipped
    # 8014/8180 into the LANDSCAPE roster without registering them here,
    # so the table under-reported live allocations — the exact failure the
    # 2026-08-09 igig backfill above documents. Re-issuing 8014 to a future
    # scaffold would have collided with a running product.
    (8014, "p-studio"),
    (8180, "p-studio"),            # P Studio frontend
]


# Known binary file extensions — skipped from text substitution. Anything
# else is treated as text; UnicodeDecodeError caught at read time keeps the
# whitelist short and forward-compatible (previously a positive whitelist of
# code suffixes excluded `.env.example`, `.yaml`, `.toml` etc. — silently
# leaving placeholders un-substituted).
_BINARY_SUFFIXES: frozenset[str] = frozenset({
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".svgz",
    ".pdf", ".zip", ".gz", ".tar", ".bz2", ".xz", ".7z",
    ".woff", ".woff2", ".ttf", ".otf", ".eot",
    ".mp3", ".mp4", ".webm", ".mov", ".wav", ".ogg",
    ".so", ".dylib", ".dll", ".exe", ".class", ".pyc",
})


# `{{PRODUCT_ICON}}` mechanical substitution (§3 below) inserts the caller's
# chosen icon verbatim into single-line `import { ... } from "lucide-react";`
# statements. Several template files also import OTHER lucide icons on the
# same line as `{{PRODUCT_ICON}}` (`App.tsx`: LayoutDashboard/Users/Home/
# Boxes; `Dashboard.tsx`: Users/CheckCircle2). Whenever the caller's icon
# collides with one of those literals (e.g. `icon="Users"`), the naive
# str.replace produces `import { ..., Users, ..., Users, ... }` — a
# duplicate named import — which Vite/esbuild refuses to build:
# "Identifier 'Users' has already been declared." Found 2026-09-16
# scaffolding `community` with `icon="Users"`. Scoped to the ONE pattern
# substitution can actually produce (a single-line lucide-react import),
# not a general import-rewriter.
_LUCIDE_IMPORT_RE = re.compile(r'import\s*\{\s*([^}]+?)\s*\}\s*from\s*"lucide-react";')


def _dedupe_lucide_imports(content: str) -> str:
    """Collapse duplicate named specifiers in `lucide-react` import
    statements, preserving first-occurrence order. No-op when the file
    has no `lucide-react` import (the common case — cheap regex scan)."""

    def _dedupe(match: re.Match) -> str:
        names = [n.strip() for n in match.group(1).split(",") if n.strip()]
        deduped: list[str] = []
        for n in names:
            if n not in deduped:
                deduped.append(n)
        return "import { " + ", ".join(deduped) + ' } from "lucide-react";'

    return _LUCIDE_IMPORT_RE.sub(_dedupe, content)


def _canonicalize_seed_migration(target: Path, slug: str, schema: str) -> dict:
    """Rename `001_seed.sql` → `001_<slug>.sql` and inject `prelude(schema)`.

    Runs immediately after the template `shutil.copytree(...)` and BEFORE
    the mechanical placeholder-substitution loop. The hand-rolled migration
    header in the template (a comment block + `SET search_path = ...` line)
    is replaced with the canonical `prelude(schema)` output so every new
    product starts from a single source of truth (vs. the N=10 hand-rolled
    preludes the audit on 2026-05-09 surfaced).

    Idempotent on the canonical body: if the expected header is not found
    (template was edited to a non-canonical shape), the file is left as-is
    and the return dict surfaces the skip — never silent-error.

    Args:
        target: The product folder just copied from `templates/product-seed/`.
        slug: Product slug — used for the new filename `001_<slug>.sql`.
        schema: Schema name — passed verbatim to `prelude(schema)`.

    Returns:
        ``{renamed: bool, path: str, prelude_injected: bool}`` — used by the
        scaffold result for downstream verification.
    """
    migrations_dir = target / "backend" / "migrations"
    source = migrations_dir / "001_seed.sql"
    if not source.exists():
        return {"renamed": False, "skipped": f"{source} does not exist"}

    body = source.read_text(encoding="utf-8")
    # The template's hand-rolled header runs from the very top through the
    # first `SET search_path = ..., public;` line + its trailing blank line.
    # Match conservatively: drop everything up to and including the first
    # blank line that follows the `SET search_path` directive. If the shape
    # doesn't match, leave the body alone and surface the skip.
    canonical_prelude = prelude(schema)
    lines = body.splitlines()
    cut_index: int | None = None
    for idx, line in enumerate(lines):
        if line.startswith("SET search_path"):
            # Drop the SET line + the blank line after (if present).
            cut_index = idx + 1
            if cut_index < len(lines) and lines[cut_index].strip() == "":
                cut_index += 1
            break

    if cut_index is None:
        prelude_injected = False
        new_body = body
    else:
        remainder = "\n".join(lines[cut_index:])
        # `prelude(schema)` already ends with a trailing newline; join with
        # a single blank line before the domain body.
        new_body = canonical_prelude + "\n" + remainder
        if not new_body.endswith("\n"):
            new_body += "\n"
        prelude_injected = True

    dest = migrations_dir / f"001_{slug}.sql"
    dest.write_text(new_body, encoding="utf-8")
    if dest != source:
        source.unlink()

    return {
        "renamed": True,
        "path": str(dest),
        "prelude_injected": prelude_injected,
    }


def _start_migration_chain_unapplied(target: Path) -> dict:
    """A new product has applied NOTHING: empty the copied ``migrations-applied.json`` (it is the seed's ledger)
    and collapse each organ's stacked revisions to the latest (as revision 1, in the first one's slot), which is the only file a fresh chain needs
    (a revision is a full-state script; the earlier ones exist for chains that applied them). Without this the
    organ pin (``assert_organ_migration_current``) freezes a superseded file by a hash recorded for the seed's bytes."""
    import json

    from noctusai_lib.testing.organs import find_organ_migration
    from noctusai_seed.organs import ORGAN_REGISTRY

    backend = target / "backend"
    collapsed: list[str] = []
    for spec in ORGAN_REGISTRY.values():
        found = find_organ_migration(backend, spec.migration_header)
        if len(found) < 2:
            continue
        # The latest revision is a full-state script; it takes the FIRST revision's number (so everything that
        # depends on the organ's tables still sorts after it) and becomes revision 1 (no `-- organ-revision:` marker).
        latest = found[-1]
        body = re.sub(r"\n-- organ-revision: \d+\n?\Z", "\n", latest.read_text(encoding="utf-8"))
        for old in found:
            old.unlink()
            collapsed.append(old.name)
        found[0].write_text(body, encoding="utf-8")
    ledger = backend / "migrations-applied.json"
    reset = False
    if ledger.is_file():
        data = json.loads(ledger.read_text(encoding="utf-8"))
        data["applied"] = {}
        ledger.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        reset = True
    return {"ledger_reset": reset, "collapsed_revisions": collapsed}


def _emit_frontend_lockfile(target: Path, seed_lockfile: Path) -> dict:
    """Give the new product's frontend a ``package-lock.json`` (by construction).

    ``sync_seed_template`` deliberately excludes ``package-lock.json`` from
    ``templates/product-seed/`` (a template-only exclude: the lockfile's root
    ``name`` is the seed's, so it can't be a verbatim template file). Without
    this step a scaffolded product had NO lockfile, so CI's ``npm ci`` /
    setup-node cache failed ("Some specified paths were not resolved, unable
    to cache dependencies") — found shipping ``store``, 2026-10-02. The
    dependency set is the seed's by construction, so copy the seed's lockfile
    and rewrite the root ``name`` fields to the product's own package.json
    ``name``. Gated fleet-wide by ``check_product_lockfile_dep_sync``.
    """
    import json

    pkg_path = target / "frontend" / "package.json"
    if not pkg_path.is_file():
        return {"skipped": f"no {pkg_path} in scaffolded product"}
    if not seed_lockfile.is_file():
        return {"skipped": f"seed lockfile not found at {seed_lockfile}"}
    pkg_name = json.loads(pkg_path.read_text(encoding="utf-8")).get("name")
    lock = json.loads(seed_lockfile.read_text(encoding="utf-8"))
    if pkg_name:
        lock["name"] = pkg_name
        root_entry = lock.get("packages", {}).get("")
        if isinstance(root_entry, dict):
            root_entry["name"] = pkg_name
    dest = target / "frontend" / "package-lock.json"
    dest.write_text(json.dumps(lock, indent=2) + "\n", encoding="utf-8")
    return {"path": str(dest), "name": pkg_name}


def scaffold_product(
    name: str,
    slug: str,
    schema: str,
    backend_port: int,
    frontend_port: int,
    icon: str = "Box",
    color: str = "#6366f1",
    description: str | None = None,
    *,
    brief: dict | None = None,
    llm_provider: str = "anthropic",
    worktree_path: str | Path | None = None,
    products_dir: Path | None = None,
    template_dir: Path | None = None,
    overlay: str | None = None,
    overlay_dir: Path | None = None,
) -> dict:
    """Create a new product from the seed template.

    Replaces {{PLACEHOLDERS}} with actual values AND emits a numbered
    seed-row migration at ``products/core/backend/migrations/NNN_seed_<slug>_product.sql``
    so the new product auto-registers in the noc dashboard's `products`
    table on next migration apply. Mirror the migration to the live DB
    via `mcp__claude_ai_Supabase__apply_migration` (per "MCP migrations
    mirror the file" rule). Also ensures FRAMEWORK_DEP + organ-transitive
    frontend dep parity BY CONSTRUCTION (`ensure_framework_deps_for_product`,
    see `framework_deps_ensured` in the return) — the standalone
    `check_framework_deps`/`predeploy_check` audit remains the fleet-wide
    backstop for drift introduced later.
    Returns {created: bool, path: str, files: int, seed_row_migration: str}.

    Args:
        worktree_path: **Caller-aware path resolution.** When set, the tool
            writes ALL filesystem outputs (the product folder, root compose
            include, start.sh patch, docker artifacts) under the given
            worktree root instead of the MCP server's startup workspace.
            Engineers calling from inside a ``git worktree add`` MUST pass
            their worktree root (e.g.
            ``/Users/.../.claude/worktrees/agent-<hex>/``). Architects
            calling from main noc omit / pass ``None`` — output lands in
            noc as before. The MCP stdio process model does not propagate
            caller CWD; this arg is the protocol-supported substitute. See
            ``projects/mcp-worktree-path-resolution/`` for the surfacing
            slip and the fix design.
        products_dir: Override for the ``products/`` root (test seam).
            Defaults to ``<worktree_path or server-startup-workspace>/products``.
            Tests pass tmp_path-based dirs; production callers leave it as None.
        template_dir: Override for the seed template root (test seam).
            Defaults to :data:`TEMPLATE_DIR` (noc's
            ``templates/product-seed/``). Tests targeting an in-worktree
            template variant pass an explicit path.

        overlay: Vertical-seed overlay applied ON TOP of the base template (``"erp"`` ->
            ``templates/product-erp/``): the vertical's organ bindings (backend mounts, scheduler jobs, rendered organ
            migrations in ``OrganSpec.requires`` order, FE pages/nav/dashboard). The product is registered
            ``deploy_scope='dev'`` -- an agent never takes a market product to prod. An unknown overlay or a base
            template that drifted from the overlay's anchors fails BEFORE/without leaving a half-built product.
            See ``scaffold_overlay.py`` and KB § GUIDES/new-product.md § Market products from a vertical seed.
        overlay_dir: Override for the overlay root (test seam; default ``<template parent>/product-<overlay>``).

    Raises:
        ValueError: ``worktree_path`` is given but does not look like a
        valid worktree root (per ``resolve_caller_root`` contract). No
        silent fallback — misuse surfaces.
    """
    # Resolve caller's worktree root if provided; otherwise fall back to
    # the server-startup workspace's products/ dir. NEVER silently swallow
    # a bad worktree_path — the whole point of this arg is to surface
    # worktree-bypass slips loudly (per no-silent-errors rule).
    if products_dir is not None:
        base_products_dir = products_dir
    elif worktree_path is not None:
        base_products_dir = resolve_caller_root(worktree_path) / "products"
    else:
        base_products_dir = PRODUCTS_DIR
    base_template_dir = template_dir if template_dir is not None else TEMPLATE_DIR
    target = base_products_dir / slug
    if target.exists():
        return {"error": f"Product '{slug}' already exists at {target}"}

    if not base_template_dir.exists():
        return {"error": f"Template not found at {base_template_dir}"}

    overlay_manifest: dict | None = None
    resolved_overlay_dir: Path | None = None
    if overlay:
        if not re.fullmatch(r"[a-z][a-z0-9-]*", overlay):
            return {"error": f"Invalid overlay name {overlay!r}"}
        resolved_overlay_dir = overlay_dir if overlay_dir is not None else base_template_dir.parent / f"product-{overlay}"
        if not resolved_overlay_dir.is_dir():
            return {"error": f"Overlay {overlay!r} not found at {resolved_overlay_dir}"}
        try:  # validate BEFORE any file is created
            overlay_manifest = preflight_overlay(resolved_overlay_dir)
        except OverlayError as exc:
            return {"error": f"Overlay {overlay!r} cannot be applied: {exc}"}

    # ─── 1. Copy template (skeleton, not content) ───────────────────────
    shutil.copytree(base_template_dir, target, ignore=shutil.ignore_patterns("node_modules", "__pycache__", ".backup", "*.egg-info"))
    # ─── 1.b. Canonicalize the seed migration (rename + prelude swap) ─
    # The template ships `001_seed.sql` with a hand-rolled prelude. At
    # scaffold time the file gets renamed to `001_<slug>.sql` and its
    # header is replaced with the canonical `prelude(schema)` output
    # so every new product starts from a single source of truth.
    canonical_migration = _canonicalize_seed_migration(target, slug, schema)
    chain_start = _start_migration_chain_unapplied(target)

    # ─── 1.c Vertical-seed overlay (organ bindings), BEFORE substitution ─
    overlay_result: dict | None = None
    if overlay_manifest is not None:
        try:
            overlay_result = apply_overlay(target, resolved_overlay_dir, schema=schema, manifest=overlay_manifest)
        except OverlayError as exc:
            shutil.rmtree(target, ignore_errors=True)  # never leave a half-overlaid product behind
            return {"error": f"Overlay {overlay!r} could not be applied (product removed): {exc}"}

    # ─── 2. Write the brief FIRST (durable record before any prose edit)
    # Per user rule (2026-05-05): the brief survives any subsequent failure
    # — the user's intent is the most important piece of state on disk.
    brief_write = _write_scaffold_brief(target, brief)

    # ─── 3. Mechanical placeholder substitution ─────────────────────────
    # Per user rule "if questions skipped: LLM prose without mechanical":
    # when brief is absent we SKIP the mechanical pass entirely and let the
    # LLM produce content from name/slug/schema alone. The skip surfaces
    # explicitly in the return — no silent-error.
    file_count = 0
    skipped: list[str] = []
    mechanical_status: dict
    if brief is not None:
        replacements = {
            "{{PRODUCT_NAME}}": name,
            "{{PRODUCT_SLUG}}": slug,
            "{{SCHEMA_NAME}}": schema,
            "{{BACKEND_PORT}}": str(backend_port),
            "{{FRONTEND_PORT}}": str(frontend_port),
            "{{PRODUCT_ICON}}": icon,
        }

        # Literal rewrites — for canonical strings that CANNOT be authored
        # as `{{PLACEHOLDER}}` in the template because the template is
        # generated from `products/seed/`, where the literal is CORRECT for
        # that product. The CORS sentinel is the case: `products/seed/`
        # legitimately declares `@registry:own:seed` (its slug IS "seed"),
        # so the placeholder form can't live there — but every scaffolded
        # product inherited the literal and shipped a config that resolves
        # CORS for the wrong product. Caught by the pre-existing keeper
        # `tests/config/test_per_product_cors_sentinel.py`, which went red
        # on the first scaffold after it was added (igig, 2026-08-09).
        literal_rewrites = {
            "@registry:own:seed": f"@registry:own:{slug}",
        }

        # Dockerfile-SCOPED literals. Same root cause as above, but these
        # cannot join `literal_rewrites`: that dict runs over every text
        # file, and rewriting a bare `8004` fleet-wide would corrupt any
        # unrelated occurrence of that number. The Dockerfile is the only
        # file carrying them, so scope the rewrite to it.
        #
        # Nothing else substitutes these. `sync_seed_template.
        # _apply_placeholders` has a Dockerfile branch but marks it
        # PARITY-DEAD and defers to `scripts/propagate-dockerfiles.sh`,
        # which does not exist. So the seed's own identity shipped
        # verbatim into igig (2026-08-09): the container resolved
        # FE=/app/products/seed/frontend, built a directory with no
        # index.html, and exited 1 on every start. Pinned fleet-wide by
        # `seed/lib/backend/tests/config/test_per_product_dockerfile_identity.py`.
        dockerfile_rewrites = {
            "products/seed/": f"products/{slug}/",
            "PRODUCT_SLUG=seed PRODUCT_PORT=8004": (
                f"PRODUCT_SLUG={slug} PRODUCT_PORT={backend_port}"
            ),
            "EXPOSE 8004": f"EXPOSE {backend_port}",
            "localhost:8004/api/health": f"localhost:{backend_port}/api/health",
            '"--port", "8004"': f'"--port", "{backend_port}"',
            "# seed — CANONICAL thin product image (the reference every product mirrors).": (
                f"# {slug} — thin product image (generated from "
                "products/seed/backend/Dockerfile; edit there + re-propagate)."
            ),
        }

        for f in target.rglob("*"):
            if not f.is_file():
                continue
            if f.suffix.lower() in _BINARY_SUFFIXES:
                continue
            try:
                content = f.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                logger.warning("scaffold: %s is not utf-8 text, skipping substitution", f)
                skipped.append(str(f.relative_to(target)))
                continue
            except OSError as exc:
                logger.warning("scaffold: cannot read %s (%s), skipping", f, exc)
                skipped.append(str(f.relative_to(target)))
                continue
            new_content = content
            for placeholder, value in replacements.items():
                new_content = new_content.replace(placeholder, value)
            for literal, value in literal_rewrites.items():
                new_content = new_content.replace(literal, value)
            new_content = _dedupe_lucide_imports(new_content)
            if f.name == "Dockerfile":
                # Insertion order matters: `products/seed/` is rewritten
                # FIRST, so the header's replacement text — which cites
                # `products/seed/backend/Dockerfile` on purpose, as the
                # provenance of a generated file — is inserted afterwards
                # and never re-scanned. Reordering this dict would strip
                # that citation.
                for literal, value in dockerfile_rewrites.items():
                    new_content = new_content.replace(literal, value)
            if new_content != content:
                try:
                    f.write_text(new_content, encoding="utf-8")
                except OSError as exc:
                    logger.warning("scaffold: cannot write %s (%s)", f, exc)
                    skipped.append(str(f.relative_to(target)))
                    continue
            file_count += 1
        mechanical_status = {"applied": True, "files_processed": file_count}
    else:
        mechanical_status = {
            "applied": False,
            "reason": (
                "brief=None — skipped mechanical placeholder substitution per "
                "the 'questions-skipped' rule. LLM rewrite still runs over "
                "prose surfaces using name+slug+schema only."
            ),
        }

    # ─── 3.b Framework-dep parity, BY CONSTRUCTION ──────────────────────
    # Gates are a safety net behind a mechanism, not the mechanism itself
    # (owner framing, 2026-09-23). `check_framework_deps`/`predeploy_check`
    # stay as the fleet-wide backstop; this call makes the scaffold itself
    # correct so a freshly-created product never depends on someone
    # remembering to run the standalone audit. `products_dir.parent` is
    # the repo/workspace root — same root every other step above resolves
    # against (worktree-aware via `base_products_dir`).
    framework_deps_ensured = ensure_framework_deps_for_product(
        base_products_dir.parent, slug,
    )

    # ─── 3.c Frontend lockfile, BY CONSTRUCTION ─────────────────────────
    seed_lockfile = base_products_dir / "seed" / "frontend" / "package-lock.json"
    if not seed_lockfile.is_file():
        seed_lockfile = PRODUCTS_DIR / "seed" / "frontend" / "package-lock.json"
    frontend_lockfile = _emit_frontend_lockfile(target, seed_lockfile)

    # ─── 4. LLM rewrite of prose surfaces ───────────────────────────────
    # README.md + MASTER-PROMPT.md get rewritten by the LLM so the new
    # product never inherits the seed's narrative DNA. System prompt
    # explicitly forbids echoing seed/template framing. Always runs,
    # whether brief is present or not — the seed-content-never-leaks rule
    # applies even on the skip path.
    llm_rewrite = _run_llm_rewrites(
        target,
        name=name,
        slug=slug,
        schema=schema,
        brief=brief,
        provider=llm_provider,
    )

    seed_row_migration = _emit_products_seed_row_migration(
        slug=slug,
        name=name,
        description=description,
        icon=icon,
        color=color,
        backend_port=backend_port,
        products_dir=base_products_dir,
        schema=schema,
        deploy_scope=overlay_manifest["deploy_scope"] if overlay_manifest else None,
    )

    start_sh_registration = _register_in_start_sh(
        slug=slug,
        name=name,
        backend_port=backend_port,
        frontend_port=frontend_port,
        repo_root=base_products_dir.parent,
    )

    docker_patch = _patch_workspace_docker_files(
        workspace_root=base_products_dir.parent,
        slug=slug,
        name=name,
        backend_port=backend_port,
        frontend_port=frontend_port,
    )

    # In-noc compose registration — appends include: line to root
    # docker-compose.yml so `docker compose up` brings the new product up
    # alongside the others. No-op for sibling-workspace scaffolds (they
    # have a single workspace-root compose, not a per-product include
    # orchestrator).
    root_compose_registration = _register_in_root_compose(
        slug=slug,
        repo_root=base_products_dir.parent,
    )

    next_steps = [
        f"Add to CLAUDE.md product table",
        f"Run migration: mcp/noctusai tools → noctusai_apply_migration",
        # Frontend → backend port mapping is derived from start.sh PRODUCTS
        # at vite build time (single source of truth, parsed by both the
        # Python seed-lib and the TS factory). The scaffolder already wrote
        # the PRODUCTS row; no separate factory edit needed. See
        # KB § PATTERNS/seed-canonical-defaults.md (N=3 2026-05-20).
    ]
    if seed_row_migration.get("path"):
        next_steps.insert(
            0,
            f"Apply seed-row migration to live DB: {seed_row_migration['path']}",
        )
    elif seed_row_migration.get("skipped"):
        next_steps.append(
            "Manually emit products-seed-row migration in noc (this workspace "
            f"has no products/core/backend/migrations/): {seed_row_migration['skipped']}"
        )
    if start_sh_registration.get("skipped"):
        next_steps.append(
            f"Manually add to start.sh (backend {backend_port}, "
            f"frontend {frontend_port}): {start_sh_registration['skipped']}"
        )
    if overlay_result is not None:
        next_steps.append(
            f"Overlay {overlay!r} applied (organs: {', '.join(overlay_result['organs'])}); registered deploy_scope="
            f"'{overlay_result['deploy_scope']}' -- dev only. Taking this market product to prod is the owner's call "
            "(prod_consent), never an agent's."
        )
    if brief is None:
        next_steps.append(
            "Brief was SKIPPED — interrogation step bypassed. Mechanical "
            "placeholder substitution did not run; LLM prose surfaces "
            "produced from name+slug only. Recover by asking the user the "
            "canonical question set (`noctus.dev.scaffold_interrogate`) "
            "and re-running the scaffold OR re-running just the LLM rewrite."
        )
    failed_surfaces = [
        name for name, result in llm_rewrite.items() if "failed" in result
    ]
    if failed_surfaces:
        next_steps.append(
            "LLM rewrite FAILED for: "
            + ", ".join(failed_surfaces)
            + ". The files still contain seed-template content — fix manually "
            "or rerun the rewrite once the LLM call succeeds."
        )
    if frontend_lockfile.get("skipped"):
        next_steps.append(
            "Frontend package-lock.json NOT emitted ("
            + frontend_lockfile["skipped"]
            + ") — CI `npm ci` will fail without it. Generate one in "
            f"products/{slug}/frontend/."
        )
    if framework_deps_ensured.get("unresolved_deps"):
        next_steps.append(
            "Framework-dep parity is INCOMPLETE — "
            + ", ".join(framework_deps_ensured["unresolved_deps"])
            + " have no real version range in seed/lib/frontend/package.json, "
            "seed/framework/frontend/package.json, or the donor product's "
            "package.json. Add the dep to the seed's own package.json (or "
            "run `noctus.dev.check_framework_deps(fix=True)` once it does) — "
            "never hand-write \"*\"."
        )
    # prod-exposure-consent (2026-07-20, orbity-incident closure) — this
    # scaffold NEVER registers the product on a prod-exposure surface
    # (deploy/fleet/docker-compose.prod.yml / deploy/tunnel/ingress.yml /
    # ALL_SLUGS in scripts/infra/build-and-push.sh). Prod exposure is a
    # SEPARATE, consent-gated step the USER decides explicitly — never a
    # scaffold side-effect. KB § PATTERNS/devops/prod-exposure-consent.md.
    next_steps.append(
        "Prod exposure (the fleet compose file / tunnel ingress map / "
        "build-push slug list) is a SEPARATE, consent-gated step — this "
        "scaffold never touched those surfaces. Only the user may author "
        "deploy/consent/<slug>.prod.yml to authorize exposing this "
        "product publicly."
    )

    return {
        "created": True,
        "path": str(target),
        "files_processed": file_count,
        "skipped_files": skipped,
        "brief_write": brief_write,
        "mechanical_substitution": mechanical_status,
        "framework_deps_ensured": framework_deps_ensured,
        "frontend_lockfile": frontend_lockfile,
        "llm_rewrite": llm_rewrite,
        "seed_row_migration": seed_row_migration,
        "canonical_migration": canonical_migration,
        "migration_chain_start": chain_start,
        "overlay": overlay_result,
        "start_sh_registration": start_sh_registration,
        "docker_patch": docker_patch,
        "root_compose_registration": root_compose_registration,
        "next_steps": next_steps,
    }


def delete_product(
    slug: str,
    *,
    remove_directory: bool = False,
    worktree_path: str | Path | None = None,
    products_dir: Path | None = None,
) -> dict:
    """Cascading delete — inverse of :func:`scaffold_product`.

    Side-effects (mirroring scaffold_product, in reverse):

    1. **Deactivate row migration.** Emits a numbered migration at
       ``products/core/backend/migrations/NNN_deactivate_<slug>_product.sql``
       that flips ``public.products.ativo = false``. We DEACTIVATE rather than
       DELETE so audit trails / FK references survive — flipping ``ativo``
       hides the product from the dashboard with the same row in place.
       Re-scaffolding later is a no-op against ``ON CONFLICT (slug) DO NOTHING``;
       a deliberate REACTIVATE migration is required to bring the row back
       (intentional friction).
    2. **start.sh unregistration.** Removes the slug's entry from the
       ``PRODUCTS=()`` array between the sentinels. Idempotent on missing slug.
    3. **Optional directory removal.** Default ``remove_directory=False`` —
       caller must opt in. Safety default: a typo'd slug should NOT nuke
       shipped product code.

    ``RESERVED_RANGES`` is intentionally NOT touched — deleted-product ports
    stay reserved as historical record so the same port isn't accidentally
    re-issued. Manual edit of the table is required to free the slot.

    Args:
        slug: Product slug to delete.
        remove_directory: When True, ``shutil.rmtree(products/<slug>/)``.
            Default False — caller opts in explicitly.
        products_dir: Test seam mirroring :func:`scaffold_product`'s. When
            provided, all writes route through it (no real-file writes).

    Returns:
        ``{"deactivate_migration": {...}, "start_sh_unregistration": {...},
            "directory_removal": {...}, "next_steps": [...]}``
    """
    # Mirror scaffold_product's resolution order: explicit `products_dir`
    # test seam wins; otherwise route via `worktree_path` (caller-aware);
    # otherwise fall back to the server-startup workspace.
    if products_dir is not None:
        base_products_dir = products_dir
    elif worktree_path is not None:
        base_products_dir = resolve_caller_root(worktree_path) / "products"
    else:
        base_products_dir = PRODUCTS_DIR
    repo_root = base_products_dir.parent

    deactivate_migration = _emit_products_deactivate_migration(
        slug=slug, products_dir=base_products_dir,
    )
    start_sh_unregistration = _unregister_from_start_sh(
        slug=slug, repo_root=repo_root,
    )
    root_compose_unregistration = _unregister_from_root_compose(
        slug=slug, repo_root=repo_root,
    )
    if remove_directory:
        directory_removal = _remove_product_directory(
            slug=slug, products_dir=base_products_dir,
        )
    else:
        directory_removal = {
            "skipped": "remove_directory=False (opt in to physically delete the folder)"
        }

    next_steps: list[str] = []
    if deactivate_migration.get("path"):
        next_steps.append(
            f"Apply deactivate migration to live DB via Supabase MCP "
            f"apply_migration: {deactivate_migration['path']}"
        )
    elif deactivate_migration.get("skipped"):
        next_steps.append(
            f"Manually deactivate row in public.products: "
            f"{deactivate_migration['skipped']}"
        )
    if start_sh_unregistration.get("skipped"):
        next_steps.append(
            f"start.sh unchanged: {start_sh_unregistration['skipped']}"
        )
    if root_compose_unregistration.get("skipped"):
        next_steps.append(
            f"docker-compose.yml unchanged: {root_compose_unregistration['skipped']}"
        )
    if not remove_directory and directory_removal.get("skipped"):
        # Only surface this hint when the directory actually exists — when it
        # doesn't, suggesting "re-run with remove_directory=True" is noise.
        if (base_products_dir / slug).is_dir():
            next_steps.append(
                f"Re-run with remove_directory=True to remove products/{slug}/ "
                "(disabled by default for safety)."
            )
    next_steps.append(
        f"RESERVED_RANGES still reserves the slug's ports for historical "
        "record. Edit mcp/noctusai/tools/noctus/dev/scaffold.py manually to "
        "free the slot if you want to reuse it."
    )

    return {
        "deactivate_migration": deactivate_migration,
        "start_sh_unregistration": start_sh_unregistration,
        "root_compose_unregistration": root_compose_unregistration,
        "directory_removal": directory_removal,
        "next_steps": next_steps,
    }


def _emit_products_deactivate_migration(
    *,
    slug: str,
    products_dir: Path,
) -> dict:
    """Emit a numbered migration that flips ``public.products.ativo`` to
    ``false`` for the given slug. Mirrors :func:`_emit_products_seed_row_migration`'s
    placement / numbering / skip semantics.
    """
    core_migrations = products_dir / "core" / "backend" / "migrations"
    if not core_migrations.is_dir():
        return {"skipped": f"{core_migrations} does not exist"}

    next_number = _next_migration_number(core_migrations)
    slug_for_filename = slug.replace("-", "_")
    filename = f"{next_number:03d}_deactivate_{slug_for_filename}_product.sql"
    path = core_migrations / filename

    body = f"""\
-- ============================================================
-- {next_number:03d} — Deactivate {slug} product row
-- ============================================================
-- Auto-emitted by delete_product. Flips ativo = false so the row stops
-- surfacing on the noc dashboard while preserving the row for audit trails
-- and any FK references. Re-scaffolding later WILL NOT reactivate the row
-- (the seed-row insert uses ON CONFLICT DO NOTHING). To bring it back,
-- author an explicit reactivate migration. Apply via Supabase MCP
-- apply_migration ("MCP migrations mirror the file" rule).
-- ============================================================

UPDATE public.products SET ativo = false WHERE slug = {_sql_text(slug)};
"""
    try:
        path.write_text(body, encoding="utf-8")
    except OSError as exc:
        return {"skipped": f"OSError writing {path}: {exc}"}

    return {"path": str(path), "number": next_number}


def _remove_product_directory(
    *,
    slug: str,
    products_dir: Path,
) -> dict:
    """Physically remove the product's folder. Returns ``{"skipped": ...}``
    if the folder doesn't exist (already gone — treated as no-op for
    idempotency, not an error)."""
    target = products_dir / slug
    if not target.exists():
        return {"skipped": f"{target} does not exist"}
    if not target.is_dir():
        return {"skipped": f"{target} is not a directory"}

    try:
        shutil.rmtree(target)
    except OSError as exc:
        return {"skipped": f"OSError removing {target}: {exc}"}

    return {"path": str(target)}


def _pgrst_schema_exposure_sql(schema: str) -> str:
    """DO block: idempotently APPEND `schema` to authenticator's
    `pgrst.db_schemas` GUC — the PostgREST schema-exposure list.

    A new product's schema not in this list makes EVERY data call against
    it fail with `PGRST106` (memory
    `feedback_new_product_schema_must_be_postgrest_exposed`) — scaffolding
    a product without this step ships a product whose backend can never
    reach its own tables over REST.

    Append-only + idempotent by construction, mirroring the pattern
    already proven live in
    `products/p-studio/backend/migrations/002_plataforma_e_seeds.sql`
    (itself hardened after a near-miss: an earlier version of that
    migration wrote the FULL list as a literal, which would have DROPPED
    `igig` — added to the live list between when that literal was copied
    and when the migration ran — memory
    `feedback_postgrest_exposed_schema_drop`. Dropping an exposed schema
    from PostgREST's config is a fleet-wide REST outage, not a scoped one,
    because PostgREST rebuilds its schema cache from the WHOLE exposed
    list on every reload.):

      1. Read the CURRENT `pgrst.db_schemas` value off `authenticator`'s
         role-level GUC storage (`pg_db_role_setting` joined to
         `pg_roles`) — never a value hand-copied into the migration file,
         which goes stale the moment a sibling product's migration runs
         first.
      2. Append `schema` ONLY if it is not already present (word-boundary
         regex against the comma-separated list — a plain substring check
         would false-negative-skip `pilates` if the list already contained
         `pilates_x`, or vice-versa false-positive).
      3. Never drop or reorder existing entries — the append is a single
         `... || ', ' || schema`, nothing else is rewritten.
      4. `ALTER ROLE`, then `NOTIFY pgrst, 'reload config'` (config change)
         + `NOTIFY pgrst, 'reload schema'` (schema-cache rebuild) so
         PostgREST picks up the new schema without a restart.

    A fresh DB with no `pgrst.db_schemas` GUC set at all (no product has
    ever run this) falls back to Supabase's own defaults
    (`public, graphql_public`) rather than raising — so this is safe to
    run as the FIRST product's onboarding migration on a brand-new
    project, not just the Nth.
    """
    safe_schema = schema.replace("'", "''")
    return f"""\
-- Expose `{schema}` to PostgREST by APPENDING to authenticator's
-- pgrst.db_schemas — a schema absent from this list makes every REST call
-- against it fail with PGRST106. Idempotent + append-only: reads the
-- CURRENT list (never a literal copy, which goes stale — see
-- products/p-studio/backend/migrations/002_plataforma_e_seeds.sql for the
-- near-miss this pattern exists to prevent), appends `{schema}` only if
-- absent, and never drops or reorders existing entries.
DO $$
DECLARE
    v_current text;
BEGIN
    SELECT substring(cfg FROM 'pgrst[.]db_schemas=(.*)') INTO v_current
    FROM (
        SELECT unnest(setconfig) AS cfg
        FROM pg_db_role_setting s
        JOIN pg_roles r ON r.oid = s.setrole
        WHERE r.rolname = 'authenticator'
    ) t
    WHERE cfg LIKE 'pgrst.db_schemas=%';

    v_current := COALESCE(v_current, 'public, graphql_public');

    IF v_current !~ '(^|,)\\s*{safe_schema}\\s*(,|$)' THEN
        EXECUTE format(
            'ALTER ROLE authenticator SET pgrst.db_schemas = %L',
            v_current || ', {safe_schema}'
        );
        NOTIFY pgrst, 'reload config';
        NOTIFY pgrst, 'reload schema';
    END IF;
END
$$;
"""


def _emit_products_seed_row_migration(
    *,
    slug: str,
    name: str,
    description: str | None,
    icon: str,
    color: str,
    backend_port: int,
    products_dir: Path,
    schema: str | None = None,
    deploy_scope: str | None = None,
) -> dict:
    """Emit a numbered migration that seeds the new product into `public.products`.

    `url_base` is the canonical prod URL `https://<slug>.noctusai.com`
    (`canonical_prod_url`, the same scheme as the VPS `PRODUCT_URL_PATTERN`) --
    NEVER `http://localhost:<port>` (2026-10-10: five live-catalog rows carried
    localhost and prod was only saved by env overrides). The single-container
    HOUSE port -- `backend_port`, the FIRST port in the start.sh
    `slug:Name:HOUSE:OLD_FRONTEND` row -- goes to `products.house_port`.

    Lives at `products/core/backend/migrations/NNN_seed_<slug>_product.sql` where
    NNN is `max(existing) + 1`. Returns `{path, number}` on success, or
    `{skipped: <reason>}` when the workspace has no core migrations directory
    (e.g., template workspaces — "templates can't modify noc" rule).

    The file is idempotent (`ON CONFLICT (slug) DO NOTHING`) so re-running the
    migration on a DB that already has the row is a no-op. Operator still
    applies via Supabase MCP — the file is the durable record, the apply is
    the runtime effect.

    When `schema` is given, the migration ALSO idempotently appends `schema`
    to `authenticator`'s PostgREST schema-exposure list (see
    `_pgrst_schema_exposure_sql`) — without this, every REST call the new
    product's backend makes against its own tables fails with `PGRST106`
    (memory `feedback_new_product_schema_must_be_postgrest_exposed`). Omitted
    only when the caller genuinely has no schema to declare (kept optional
    for back-compat with any direct caller that predates this leg).
    """
    core_migrations = products_dir / "core" / "backend" / "migrations"
    if not core_migrations.is_dir():
        return {"skipped": f"{core_migrations} does not exist"}

    next_number = _next_migration_number(core_migrations)
    slug_for_filename = slug.replace("-", "_")
    filename = f"{next_number:03d}_seed_{slug_for_filename}_product.sql"
    path = core_migrations / filename

    desc_sql = _sql_text_or_null(description)
    if deploy_scope is not None and deploy_scope not in ("dev", "live"):
        raise ValueError(f"deploy_scope must be 'dev' or 'live', got {deploy_scope!r}")
    # Explicit (not just the column default) for an overlay product: the row says 'dev' on its face.
    scope_col = ", deploy_scope" if deploy_scope else ""
    scope_val = f",\n    {_sql_text(deploy_scope)}" if deploy_scope else ""
    pgrst_block = f"\n{_pgrst_schema_exposure_sql(schema)}" if schema else ""
    # products.db_schema (core 070) keys the org picker: the seed chain's org-picker migrations
    # (attach_acting_audit_triggers + the ready flip) refuse / match nothing without it.
    db_schema_block = (
        f"\nUPDATE public.products SET db_schema = {_sql_text(schema)}\n"
        f" WHERE slug = {_sql_text(slug)} AND db_schema IS NULL;\n"
        if schema
        else ""
    )
    body = f"""\
-- ============================================================
-- {next_number:03d} — Seed {name} product row
-- ============================================================
-- Auto-emitted by scaffold_product so the new product appears on
-- the noc dashboard (Dashboard.tsx reads /api/auth/me which joins
-- public.products). Apply via Supabase MCP apply_migration to land
-- on the live DB ("MCP migrations mirror the file" rule).
-- ============================================================

INSERT INTO public.products (nome, slug, descricao, icone, url_base, cor, ativo{scope_col})
VALUES (
    {_sql_text(name)},
    {_sql_text(slug)},
    {desc_sql},
    {_sql_text(icon)},
    {_sql_text(canonical_prod_url(slug))},
    {_sql_text(color)},
    true{scope_val}
)
ON CONFLICT (slug) DO NOTHING;

-- The container HOUSE port is its own column (core 076): url_base is the
-- canonical https prod URL and carries no port.
UPDATE public.products SET house_port = {int(backend_port)}
 WHERE slug = {_sql_text(slug)} AND house_port IS NULL;
{db_schema_block}{pgrst_block}"""
    try:
        path.write_text(body, encoding="utf-8")
    except OSError as exc:
        logger.warning("scaffold: cannot write %s (%s)", path, exc)
        return {"skipped": f"OSError writing {path}: {exc}"}

    return {"path": str(path), "number": next_number}


_START_SH_REGISTRY_RE = re.compile(
    r"(# BEGIN_PRODUCTS_REGISTRY\n(?:.*?\n)?PRODUCTS=\(\n)(.*?)(\n\)\n# END_PRODUCTS_REGISTRY)",
    re.DOTALL,
)


def _register_in_start_sh(
    *,
    slug: str,
    name: str,
    backend_port: int,
    frontend_port: int,
    repo_root: Path,
) -> dict:
    """Append a `PRODUCTS=(...)` entry to ``start.sh`` between the
    ``BEGIN_PRODUCTS_REGISTRY`` / ``END_PRODUCTS_REGISTRY`` sentinels so the
    new product starts alongside the rest on `bash start.sh`.

    Idempotent: if an entry for ``slug`` already exists in the array, returns
    ``{"skipped": "<reason>"}`` without touching the file. Sentinel-missing
    or start.sh-missing → ``{"skipped": ...}`` (caller surfaces the manual
    step). Format mirrors the array in start.sh:
    ``"<slug>:<Display Name>:<backend_port>:<frontend_port>"``.

    Returns ``{"path": str, "entry": str}`` on success.
    """
    start_sh = repo_root / "start.sh"
    if not start_sh.is_file():
        return {"skipped": f"{start_sh} does not exist"}

    try:
        content = start_sh.read_text(encoding="utf-8")
    except OSError as exc:
        return {"skipped": f"OSError reading {start_sh}: {exc}"}

    match = _START_SH_REGISTRY_RE.search(content)
    if not match:
        return {
            "skipped": (
                f"{start_sh} missing BEGIN_PRODUCTS_REGISTRY / END_PRODUCTS_REGISTRY "
                "sentinels around the PRODUCTS=(...) array"
            )
        }

    head, body, tail = match.group(1), match.group(2), match.group(3)
    entry = f'  "{slug}:{name}:{backend_port}:{frontend_port}"'

    # Idempotency — match any line whose first colon-segment equals slug.
    slug_token = f'"{slug}:'
    for line in body.splitlines():
        if slug_token in line:
            return {"skipped": f"slug '{slug}' already registered in start.sh"}

    new_body = body.rstrip("\n") + "\n" + entry
    new_block = head + new_body + tail
    new_content = content[: match.start()] + new_block + content[match.end():]

    try:
        start_sh.write_text(new_content, encoding="utf-8")
    except OSError as exc:
        return {"skipped": f"OSError writing {start_sh}: {exc}"}

    return {"path": str(start_sh), "entry": entry.strip()}


def _unregister_from_start_sh(
    *,
    slug: str,
    repo_root: Path,
) -> dict:
    """Inverse of :func:`_register_in_start_sh`: remove a single slug's
    line from the ``PRODUCTS=()`` array between the
    ``BEGIN_PRODUCTS_REGISTRY`` / ``END_PRODUCTS_REGISTRY`` sentinels.

    Idempotent: slug-not-found returns ``{"skipped": ...}`` rather than
    raising — a deletion-of-an-unknown-product is a no-op, not an error.
    Sentinels-missing or start.sh-missing also surface as skipped.

    Returns ``{"path": str, "removed_entry": str}`` on success.
    """
    start_sh = repo_root / "start.sh"
    if not start_sh.is_file():
        return {"skipped": f"{start_sh} does not exist"}

    try:
        content = start_sh.read_text(encoding="utf-8")
    except OSError as exc:
        return {"skipped": f"OSError reading {start_sh}: {exc}"}

    match = _START_SH_REGISTRY_RE.search(content)
    if not match:
        return {
            "skipped": (
                f"{start_sh} missing BEGIN_PRODUCTS_REGISTRY / END_PRODUCTS_REGISTRY "
                "sentinels around the PRODUCTS=(...) array"
            )
        }

    head, body, tail = match.group(1), match.group(2), match.group(3)
    slug_token = f'"{slug}:'
    kept_lines: list[str] = []
    removed_entry: str | None = None
    for line in body.splitlines():
        if slug_token in line and removed_entry is None:
            removed_entry = line.strip()
            continue
        kept_lines.append(line)

    if removed_entry is None:
        return {"skipped": f"slug '{slug}' not found in start.sh PRODUCTS array"}

    new_body = "\n".join(kept_lines)
    new_block = head + new_body + tail
    new_content = content[: match.start()] + new_block + content[match.end():]

    try:
        start_sh.write_text(new_content, encoding="utf-8")
    except OSError as exc:
        return {"skipped": f"OSError writing {start_sh}: {exc}"}

    return {"path": str(start_sh), "removed_entry": removed_entry}


# ─── Root docker-compose include: list registration ─────────────────────
# Mirror of _register_in_start_sh / _unregister_from_start_sh, but for the
# root docker-compose.yml's `include:` block. New products are appended
# between BEGIN_PRODUCTS_INCLUDE / END_PRODUCTS_INCLUDE sentinels so
# `docker compose up` at the repo root brings the new product up alongside
# the others. Idempotent on re-scaffold.
_ROOT_COMPOSE_INCLUDE_RE = re.compile(
    r"(# BEGIN_PRODUCTS_INCLUDE\n)(.*?)(  # END_PRODUCTS_INCLUDE)",
    re.DOTALL,
)


def _register_in_root_compose(*, slug: str, repo_root: Path) -> dict:
    """Append a `- products/<slug>/docker-compose.yml` line to the root
    `docker-compose.yml`'s `include:` block, between
    BEGIN_PRODUCTS_INCLUDE / END_PRODUCTS_INCLUDE sentinels.

    Idempotent on re-scaffold; returns ``{"skipped": ...}`` when the slug
    is already in the list, or when the compose file / sentinels are
    missing (caller surfaces the manual step).

    Returns ``{"path": str, "entry": str}`` on success.
    """
    compose = repo_root / "docker-compose.yml"
    if not compose.is_file():
        return {"skipped": f"{compose} does not exist"}

    try:
        content = compose.read_text(encoding="utf-8")
    except OSError as exc:
        return {"skipped": f"OSError reading {compose}: {exc}"}

    match = _ROOT_COMPOSE_INCLUDE_RE.search(content)
    if not match:
        return {
            "skipped": (
                f"{compose} missing BEGIN_PRODUCTS_INCLUDE / END_PRODUCTS_INCLUDE "
                "sentinels around the include: list"
            )
        }

    head, body, tail = match.group(1), match.group(2), match.group(3)
    # Single-line include: the house single-container model has NO override
    # files — ONE container, ONE shape always. See
    # KB § PATTERNS/containerization.md ("NO dev/prod split").
    entry = f"  - products/{slug}/docker-compose.yml"

    # Idempotency — match any line whose path segment ends with /<slug>/.
    slug_token = f"/{slug}/docker-compose.yml"
    for line in body.splitlines():
        if slug_token in line:
            return {"skipped": f"slug '{slug}' already registered in root docker-compose include:"}

    new_body = body.rstrip("\n") + "\n" + entry + "\n"
    new_content = content[: match.start()] + head + new_body + tail + content[match.end():]

    try:
        compose.write_text(new_content, encoding="utf-8")
    except OSError as exc:
        return {"skipped": f"OSError writing {compose}: {exc}"}

    return {"path": str(compose), "entry": entry.strip()}


def _unregister_from_root_compose(*, slug: str, repo_root: Path) -> dict:
    """Inverse of :func:`_register_in_root_compose`: remove a single slug's
    line from the root `docker-compose.yml`'s `include:` block.

    Idempotent on missing slug. Returns ``{"path": str, "removed_entry": str}``
    on success, or ``{"skipped": ...}`` when slug not found, sentinels
    missing, or compose file missing.
    """
    compose = repo_root / "docker-compose.yml"
    if not compose.is_file():
        return {"skipped": f"{compose} does not exist"}

    try:
        content = compose.read_text(encoding="utf-8")
    except OSError as exc:
        return {"skipped": f"OSError reading {compose}: {exc}"}

    match = _ROOT_COMPOSE_INCLUDE_RE.search(content)
    if not match:
        return {
            "skipped": (
                f"{compose} missing BEGIN_PRODUCTS_INCLUDE / END_PRODUCTS_INCLUDE "
                "sentinels around the include: list"
            )
        }

    head, body, tail = match.group(1), match.group(2), match.group(3)
    slug_token = f"/{slug}/docker-compose.yml"
    slug_override_token = f"/{slug}/docker-compose.override.yml"
    # Two shapes to remove:
    #   (a) Legacy single-line:    - products/<slug>/docker-compose.yml
    #   (b) Extended path block:   - path:
    #                                  - products/<slug>/docker-compose.yml
    #                                  - products/<slug>/docker-compose.override.yml
    # Strategy: walk the body, drop the matching slug's lines + any
    # contiguous `path:` parent + sibling override line.
    lines = body.splitlines()
    kept_lines: list[str] = []
    removed_entry: str | None = None
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if slug_token in line and removed_entry is None:
            removed_entry = stripped
            # Look back: was the prior kept line `- path:`? If so, drop
            # it (the path: parent is exclusively ours).
            if kept_lines and kept_lines[-1].strip() == "- path:":
                kept_lines.pop()
            # Look ahead: is the next line our sibling override entry?
            # If so, skip it too.
            j = i + 1
            if j < len(lines) and slug_override_token in lines[j]:
                i = j + 1
                continue
            i += 1
            continue
        kept_lines.append(line)
        i += 1

    if removed_entry is None:
        return {"skipped": f"slug '{slug}' not found in root docker-compose include:"}

    new_body = "\n".join(kept_lines)
    if new_body and not new_body.endswith("\n"):
        new_body += "\n"
    new_content = content[: match.start()] + head + new_body + tail + content[match.end():]

    try:
        compose.write_text(new_content, encoding="utf-8")
    except OSError as exc:
        return {"skipped": f"OSError writing {compose}: {exc}"}

    return {"path": str(compose), "removed_entry": removed_entry}


_MIGRATION_NUMBER_RE = re.compile(r"^(\d{3})_")


def _next_migration_number(migrations_dir: Path) -> int:
    """Return the next integer number for a migration in `migrations_dir`.

    Scans `NNN_*.sql` files; returns max(NNN)+1. Empty dir → 1.
    """
    highest = 0
    for entry in migrations_dir.iterdir():
        if entry.suffix.lower() != ".sql":
            continue
        match = _MIGRATION_NUMBER_RE.match(entry.name)
        if match:
            number = int(match.group(1))
            if number > highest:
                highest = number
    return highest + 1


def _sql_text(value: str) -> str:
    """Quote a string for SQL `'...'` literal use, escaping single quotes."""
    escaped = value.replace("'", "''")
    return f"'{escaped}'"


def _sql_text_or_null(value: str | None) -> str:
    """`NULL` for None, otherwise quoted SQL text."""
    if value is None:
        return "NULL"
    return _sql_text(value)


def _registry_ports(repo_root: Path | None = None) -> tuple[set[int], set[int]]:
    """Derive (backend, frontend) ports currently claimed by start.sh's
    canonical `PRODUCTS=(...)` registry — the SAME parser
    ``noctusai_lib.config.cors_registry.parse_products_registry`` that
    ``noctus.dev.propagate``'s ``_load_products`` already uses, per the
    "derive, don't sync by hand" rule (`KB § PATTERNS/devops/
    product-lockfile-and-slug-drift.md`).

    Replaces the former ``_scan_start_sh_ports``'s ``--port <N>`` regex
    scan. start.sh no longer registers products via literal ``--port``
    flags — it moved to registry-row entries
    (``"slug:Name:backend:frontend"``) between ``BEGIN_PRODUCTS_REGISTRY``/
    ``END_PRODUCTS_REGISTRY``, and the per-product launch commands became
    shell-variable-driven (``--port "$bp"`` / ``--port "$fp"``, never a
    literal digit) — confirmed dead: zero literal ``--port <digits>``
    occurrences remain in start.sh. With the scan silently returning empty
    sets, the hand-maintained :data:`RESERVED_RANGES` table (itself
    missing academia-de-reciclagem and agents) was the ONLY source left,
    so ``reserve_port_range`` handed out academia's already-claimed
    8015/8190 to a new ``community`` scaffold. Found 2026-09-16.

    Args:
        repo_root: Override (test seam, also wired by ``list_available_ports``
            / ``reserve_port_range`` when called with a caller-aware
            ``worktree_path``). Defaults to module-level :data:`REPO_ROOT`.
    """
    from noctusai_lib.config.cors_registry import parse_products_registry

    base_root = repo_root if repo_root is not None else REPO_ROOT
    entries = parse_products_registry(base_root / "start.sh")
    used_backend = {e["backend_port"] for e in entries}
    used_frontend = {e["frontend_port"] for e in entries}
    return used_backend, used_frontend


def _patch_workspace_docker_files(
    *,
    workspace_root: Path,
    slug: str,
    name: str,
    backend_port: int,
    frontend_port: int,
) -> dict:
    """Substitute scaffold placeholders in the workspace-root docker
    artifacts emitted by ``bootstrap-seed-workspace.sh``.

    The bootstrap drops ``Dockerfile`` / ``Dockerfile.frontend`` /
    ``docker-compose.yml`` / ``.env.example`` carrying ``{{PRODUCT_SLUG}}``,
    ``{{PRODUCT_NAME}}``, ``{{BACKEND_PORT}}``, ``{{FRONTEND_PORT}}``
    placeholders. Substitute them in place when scaffold_product runs
    inside a workspace, so ``docker compose up`` works immediately after
    the first product is scaffolded.

    No-op when the docker files are missing (in-noc scaffold path: noc
    has its own per-product Dockerfile under ``products/<slug>/backend/``
    + a different compose strategy at the repo root) OR when the files
    have already been patched (idempotent — first-product wins; later
    products in the same workspace need to extend the compose file
    manually since one workspace + one set of docker files is the
    canonical N=1 shape).

    Returns ``{"patched": [files], "skipped": [files]}``.
    """
    docker_files = [
        "Dockerfile",
        "Dockerfile.frontend",
        "docker-compose.yml",
        ".env.example",
        "start.sh",
        "stop.sh",
    ]
    replacements = {
        "{{PRODUCT_NAME}}": name,
        "{{PRODUCT_SLUG}}": slug,
        "{{BACKEND_PORT}}": str(backend_port),
        "{{FRONTEND_PORT}}": str(frontend_port),
    }

    patched: list[str] = []
    skipped: list[str] = []

    for fname in docker_files:
        path = workspace_root / fname
        if not path.is_file():
            skipped.append(f"{fname} (not present — workspace pre-bootstrap or in-noc scaffold)")
            continue

        try:
            content = path.read_text(encoding="utf-8")
        except OSError as exc:
            skipped.append(f"{fname} (read failed: {exc})")
            continue

        if "{{PRODUCT_SLUG}}" not in content and "{{BACKEND_PORT}}" not in content:
            skipped.append(f"{fname} (already patched — placeholders absent)")
            continue

        new_content = content
        for placeholder, value in replacements.items():
            new_content = new_content.replace(placeholder, value)

        try:
            path.write_text(new_content, encoding="utf-8")
        except OSError as exc:
            skipped.append(f"{fname} (write failed: {exc})")
            continue

        # start.sh / stop.sh must remain executable. write_text preserves
        # the file's existing mode on macOS / linux; bootstrap dropped them
        # +x. Re-stamp defensively so a non-+x copy (e.g., from a tarball
        # extract on Windows + WSL) still produces a runnable script.
        if fname in {"start.sh", "stop.sh"}:
            try:
                mode = path.stat().st_mode
                path.chmod(mode | 0o111)
            except OSError as exc:
                skipped.append(f"{fname} chmod (non-fatal: {exc})")

        patched.append(fname)

    return {"patched": patched, "skipped": skipped}


def list_available_ports(worktree_path: str | Path | None = None) -> dict:
    """Find the next available backend and frontend ports.

    The set of "used" ports unions the static :data:`RESERVED_RANGES` table
    (historical + deleted-product reservations) with whatever start.sh's
    canonical `PRODUCTS` registry actually claims RIGHT NOW (derived via
    :func:`_registry_ports` — defensive: methodology says the table IS the
    source of truth, but products land in start.sh first when docs lag).

    Args:
        worktree_path: Caller-aware path resolution — read start.sh from
            the caller's worktree, not the server's startup workspace. Omit
            for the noc-main default. See ``resolve_caller_root``.
    """
    used_backend: set[int] = {p for p, _ in RESERVED_RANGES if p < 8080 and p != 5173}
    used_frontend: set[int] = {p for p, _ in RESERVED_RANGES if p == 5173 or p >= 8080}

    scan_root = resolve_caller_root(worktree_path) if worktree_path is not None else REPO_ROOT
    reg_backend, reg_frontend = _registry_ports(scan_root)
    used_backend |= reg_backend
    used_frontend |= reg_frontend

    next_backend = max(used_backend) + 1 if used_backend else 8000
    next_frontend = max(used_frontend) + 10 if used_frontend else 8080

    return {
        "next_backend_port": next_backend,
        "next_frontend_port": next_frontend,
        "used_backend": sorted(used_backend),
        "used_frontend": sorted(used_frontend),
    }


def _find_contiguous_block(used: set[int], start: int, count: int, *, step: int = 1) -> int:
    """Return the first port `p >= start` such that `p, p+step, ..., p+(count-1)*step`
    are all absent from `used`. Pure / deterministic — used by the
    range-reservation helper.
    """
    if count <= 0:
        raise ValueError("count must be >= 1")
    candidate = start
    while True:
        block = [candidate + i * step for i in range(count)]
        if not any(b in used for b in block):
            return candidate
        # Skip past the first collision to avoid quadratic walks.
        candidate += step


def reserve_port_range(
    *,
    product_slug: str,
    count_backend: int = 1,
    count_frontend: int = 1,
    worktree_path: str | Path | None = None,
) -> dict:
    """Reserve a contiguous backend block + a contiguous frontend block.

    Returns the FIRST available block of `count_backend` consecutive backend
    ports (default starts at the next free port after the highest reserved)
    and the same shape for frontend. Default `count=1` keeps back-compat with
    single-port allocations: `reserve_port_range(product_slug="x")` yields one
    backend + one frontend port equivalent to `list_available_ports()`'s
    `next_*` keys.

    The set of "used" ports unions the static :data:`RESERVED_RANGES` table
    (historical + deleted-product reservations) with whatever start.sh's
    canonical `PRODUCTS` registry actually claims RIGHT NOW (derived via
    :func:`_registry_ports` — same source `list_available_ports` and
    `noctus.dev.propagate` use; "derive, don't sync by hand").

    Does NOT mutate :data:`RESERVED_RANGES` — caller is responsible for
    landing the allocation in start.sh + KB landscape table + this constant.
    The function's contract is "tell me the next free block"; persistence
    stays a human/architect step.

    Args:
        worktree_path: Caller-aware path resolution — read start.sh from
            the caller's worktree, not the server's startup workspace. Omit
            for the noc-main default. See ``resolve_caller_root``. Mirrors
            ``list_available_ports``'s parameter of the same name.

    Returns:
        {
            "product_slug": str,
            "backend_ports": [int, ...],   # length == count_backend
            "frontend_ports": [int, ...],  # length == count_frontend
            "rationale": str,              # human-readable picked-because text
        }
    """
    if count_backend < 1 or count_frontend < 1:
        return {
            "error": (
                f"count_backend ({count_backend}) and count_frontend "
                f"({count_frontend}) must each be >= 1"
            )
        }

    used_backend: set[int] = {p for p, _ in RESERVED_RANGES if p < 8080 and p != 5173}
    used_frontend: set[int] = {p for p, _ in RESERVED_RANGES if p == 5173 or p >= 8080}
    scan_root = resolve_caller_root(worktree_path) if worktree_path is not None else REPO_ROOT
    reg_backend, reg_frontend = _registry_ports(scan_root)
    used_backend |= reg_backend
    used_frontend |= reg_frontend

    # Backend search starts at the next slot above the highest used backend.
    backend_start = (max(used_backend) + 1) if used_backend else 8000
    backend_first = _find_contiguous_block(used_backend, backend_start, count_backend)
    backend_ports = [backend_first + i for i in range(count_backend)]

    # Frontend search starts at the next 10-aligned slot above the highest
    # used frontend (matches the "+10" stride convention `list_available_ports`
    # uses, so blocks stay visually grouped per-product).
    frontend_high = max(p for p in used_frontend if p >= 8080) if any(p >= 8080 for p in used_frontend) else 8070
    frontend_start = ((frontend_high // 10) + 1) * 10
    frontend_first = _find_contiguous_block(used_frontend, frontend_start, count_frontend)
    frontend_ports = [frontend_first + i for i in range(count_frontend)]

    return {
        "product_slug": product_slug,
        "backend_ports": backend_ports,
        "frontend_ports": frontend_ports,
        "rationale": (
            f"Backend block starts at {backend_first} (first free contiguous "
            f"{count_backend}-port slot after {sorted(used_backend)[-1] if used_backend else 'n/a'}). "
            f"Frontend block starts at {frontend_first} (next 10-aligned after "
            f"{frontend_high})."
        ),
    }


# ─── Testing-ground (sibling-to-noc seed workspace) ────────────────────────
#
# Wraps `scripts/bootstrap/bootstrap-seed-workspace.sh` so the agent can spin up an
# isolated sandbox workspace via MCP rather than asking the user to run a
# shell command. Routing rule (see memory `feedback_testing_ground_vs_in_noc.md`):
# user asks for "testing ground / sandbox / isolated workspace" → this tool;
# user asks for "create new product / absorb a product" → `scaffold_product`
# in-noc. Full design at KB § PATTERNS/seed-workspace.md.

def create_testing_ground(
    target: str,
    *,
    name: str | None = None,
    force: bool = False,
    noc_home: Path | None = None,
) -> dict:
    """Create a sibling-to-noc seed workspace for isolated experimentation.

    Wraps ``scripts/bootstrap/bootstrap-seed-workspace.sh`` from noc. The resulting
    workspace is a sibling folder consuming noc strictly read-only via
    symlinks (CLAUDE.md, KB, .claude/, mcp/, seed/, noctusai_lib/, templates/)
    with isolated ``projects/``, ``sandbox/``, ``products/``, and its own git
    history. Three intended use cases (per KB § PATTERNS/seed-workspace.md):
    sandbox for throwaway experiments, new-product staging, parallel-agent
    isolation.

    Use this when the user asks for a "testing ground", "sandbox", or
    "isolated workspace". For in-noc product creation/absorption, use
    :func:`scaffold_product` instead — that one lands the product at
    ``<noc>/products/<slug>/``.

    Args:
        target: Path where the workspace will be created. Relative paths
            resolve against noc's parent directory (so a target of
            ``"adconnect-sandbox"`` lands at
            ``<parent-of-noc>/adconnect-sandbox`` — matches the canonical
            ``<parent>/noctusai-template`` layout from the KB pattern).
            Absolute paths pass through unchanged.
        name: Workspace label written to the ``.noctusai-workspace`` marker.
            Defaults to the target's basename.
        force: Overwrite a non-empty target dir that lacks the marker. Use
            only when you've verified the dir is safe to clobber.
        noc_home: Override for the noc repo root. Defaults to
            :func:`get_noctusai_home` (the canonical noc path discovered via
            workspace marker walk-up; falls back to file-relative resolution).

    Returns:
        ``{"created": bool, "path": str, "stdout": str, "stderr": str,
            "returncode": int, "next_steps": [...]}``
    """
    noc_root = noc_home if noc_home is not None else get_noctusai_home()
    script = noc_root / "scripts" / "bootstrap" / "bootstrap-seed-workspace.sh"
    if not script.is_file():
        return {
            "created": False,
            "error": f"bootstrap script not found at {script}",
        }

    target_path = Path(target).expanduser()
    if not target_path.is_absolute():
        target_path = (noc_root.parent / target_path).resolve()

    cmd = ["bash", str(script), "--target", str(target_path)]
    if name:
        cmd.extend(["--name", name])
    if force:
        cmd.append("--force")

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError as exc:
        return {
            "created": False,
            "error": f"OSError running bootstrap script: {exc}",
            "command": " ".join(cmd),
        }

    created = result.returncode == 0 and target_path.is_dir()
    next_steps: list[str] = []
    if created:
        next_steps.extend([
            f"cd {target_path} to start working in the testing ground.",
            "Inside the workspace, the same MCP toolkit is available "
            "(symlinked); workspace-aware tools resolve to the workspace's "
            "own projects/ + products/ via the .noctusai-workspace marker.",
            "Throwaway scratch belongs under sandbox/ (no manifest required). "
            "Anything intended for noc lands under projects/ or products/ + "
            "an entry in .promotions/<slug>.md.",
            "Promote additions back via "
            "`noctus.dev.promote_from_seed_workspace` (refer to "
            "KB § PATTERNS/seed-workspace.md for the full workflow).",
        ])
    else:
        next_steps.append(
            "Bootstrap failed — inspect stderr below; common causes: target "
            "exists without --force, target inside noc (refused), missing "
            "noc surfaces, or insufficient permissions."
        )

    return {
        "created": created,
        "path": str(target_path),
        "stdout": result.stdout,
        "stderr": result.stderr,
        "returncode": result.returncode,
        "command": " ".join(cmd),
        "next_steps": next_steps,
    }


def register(server) -> None:
    @server.tool(
        name="noctus.dev.scaffold_interrogate",
        description=(
            "Phase 1 of the two-phase scaffold flow: returns the canonical "
            "question set the agent walks the user through before scaffolding "
            "a new product. Captured answers form the `brief` argument to "
            "`noctus.dev.scaffold_product`. The user's intent is recorded "
            "durably in `products/<slug>/.scaffold-brief.md` so future "
            "agents inherit the design rationale."
        ),
    )
    def _interrogate(name: str, slug: str, schema: str) -> dict:
        return scaffold_interrogate(name=name, slug=slug, schema=schema)

    @server.tool(
        name="noctus.dev.scaffold_product",
        description=(
            "Phase 2 of the two-phase scaffold flow: creates a new product "
            "from the seed skeleton, writes the brief to disk FIRST, runs "
            "mechanical placeholder substitution, LLM-rewrites prose surfaces "
            "(README.md, MASTER-PROMPT.md) so the new product never inherits "
            "the seed's narrative DNA, emits the dashboard seed-row migration, "
            "and registers the product in start.sh. Pass brief=None to enter "
            "the skip path (mechanical substitution skipped; LLM rewrite "
            "uses name+slug only; surfaced loudly in next_steps). "
            "overlay='erp' applies templates/product-erp ON TOP of the base: "
            "the ERP organ mounts (parties/items/inventory/purchasing/"
            "contracts/quotes + the base finance), scheduler jobs, organ "
            "migrations rendered in OrganSpec.requires order, FE pages/nav/"
            "dashboard; the product is registered deploy_scope='dev' only "
            "(an agent never takes a market product to prod). "
            "When called from inside a git worktree, pass `worktree_path` "
            "(the worktree's absolute root) so writes land in the worktree, "
            "NOT the MCP server's startup workspace — required because the "
            "MCP stdio process model does not propagate caller CWD. See "
            "KB § PATTERNS/mcp-tool-conventions.md."
        ),
    )
    def _scaffold(
        name: str,
        slug: str,
        schema: str,
        backend_port: int,
        frontend_port: int,
        icon: str = "Box",
        color: str = "#6366f1",
        description: str | None = None,
        brief: dict | None = None,
        llm_provider: str = "anthropic",
        worktree_path: str | None = None,
        overlay: str | None = None,
    ) -> dict:
        return scaffold_product(
            name,
            slug,
            schema,
            backend_port,
            frontend_port,
            icon,
            color=color,
            description=description,
            brief=brief,
            llm_provider=llm_provider,
            worktree_path=worktree_path,
            overlay=overlay,
        )

    @server.tool(
        name="noctus.dev.delete_product",
        description=(
            "Cascading delete (inverse of scaffold_product): emits a "
            "deactivate-row migration for public.products, removes the slug "
            "from start.sh's PRODUCTS array, and optionally removes "
            "products/<slug>/ when remove_directory=True (default off for "
            "safety). Apply the emitted migration via Supabase MCP. "
            "RESERVED_RANGES is left intact — deleted ports stay reserved "
            "as historical record. Pass `worktree_path` when called from "
            "inside a git worktree (mirror of scaffold_product)."
        ),
    )
    def _delete(
        slug: str,
        remove_directory: bool = False,
        worktree_path: str | None = None,
    ) -> dict:
        return delete_product(
            slug,
            remove_directory=remove_directory,
            worktree_path=worktree_path,
        )

    @server.tool(
        name="noctus.dev.create_testing_ground",
        description=(
            "Create a sibling-to-noc seed workspace for isolated "
            "experimentation. Wraps scripts/bootstrap/bootstrap-seed-workspace.sh. "
            "Use when the user asks for a 'testing ground', 'sandbox', or "
            "'isolated workspace' — produces a sibling folder that consumes "
            "noc strictly read-only via symlinks, with isolated projects/, "
            "sandbox/, products/, and its own git history. For in-noc "
            "product creation/absorption use noctus.dev.scaffold_product "
            "instead. Relative `target` resolves against noc's parent dir."
        ),
    )
    def _create_testing_ground(
        target: str,
        name: str | None = None,
        force: bool = False,
    ) -> dict:
        return create_testing_ground(target, name=name, force=force)

    @server.tool(
        name="noctus.dev.available_ports",
        description=(
            "Find next available backend and frontend ports. Pass "
            "`worktree_path` to scan the caller's worktree's start.sh "
            "instead of the MCP server's startup workspace."
        ),
    )
    def _available_ports(worktree_path: str | None = None) -> dict:
        return list_available_ports(worktree_path=worktree_path)

    @server.tool(
        name="noctus.dev.reserve_port_range",
        description=(
            "Reserve a contiguous backend block + frontend block for a new "
            "product. Returns the first free contiguous N-port slot in each "
            "range. Default count=1 mirrors `available_ports`. Pass "
            "`worktree_path` to scan the caller's worktree's start.sh "
            "instead of the MCP server's startup workspace."
        ),
    )
    def _reserve_port_range(
        product_slug: str,
        count_backend: int = 1,
        count_frontend: int = 1,
        worktree_path: str | None = None,
    ) -> dict:
        return reserve_port_range(
            product_slug=product_slug,
            count_backend=count_backend,
            count_frontend=count_frontend,
            worktree_path=worktree_path,
        )
