"""`config-sem-tela` predicate -- an owner/admin configuration or permission endpoint with no screen to edit it.

Escaped class (2026-12-10, three times in one day, assistant product): social-wiring pre_venda
`PUT /equipe/{user_id}` (role grants), `PUT /configuracao` (closing reasons and other lead config) and the
processos owner-only commands (`processo_arquivado` ...) shipped with a working endpoint and NO screen, so each
change had to be written to the prod DB by hand. This is `product-internal-wiring` ("a page must own its CRUD")
failing for settings: an endpoint nobody can reach from the UI is not a feature, it is a SQL ticket.

Two candidate shapes, both found by AST (never by grepping a route list):

* ROUTE -- a write handler (`@x.put|post|patch|delete("<path>")`) in an awake backend whose path has a
  config/permission segment (`configuracao|equipe|papeis|permissoes|config`) OR whose body calls an owner guard
  (`is_dono`, `proibido`, `require_owner` ...).
* COMMAND -- a module-level role table (`ACESSO_DO_EVENTO = {"processo_arquivado": "dono", ...}`): every key whose
  value is `dono` is an owner-only command behind a generic `/comandos/{evento}` route (no path segment gives it away).

A candidate is CONSUMED when an awake frontend (non-test, non-golden source) calls it: same HTTP verb + path tail for a
route (through the BFF prefix, since the tail is what survives the `/api/assistant/x` -> `/api/x` rewrite), the
command name as a string literal for a command. Otherwise it needs `# NOC-REMEDIATE[config-sem-tela]: <why>; tracked:
<where> -- YYYY-MM-DD` on/above it, or it must be in the shrink-only baseline.

Lexical on the FE side (regex over `api.put(`/`fetch(`), AST on the BE side. An unresolvable FE call is skipped, so the
keeper under-reports (it never invents a consumer it cannot see, and never blocks on one it cannot resolve).
KB § PATTERNS/frontend/product-internal-wiring.md § Settings need a screen.
"""
from __future__ import annotations

import ast
import re
from dataclasses import dataclass
from pathlib import Path

CONFIG_SEGMENTS = frozenset({"configuracao", "configuracoes", "equipe", "papeis", "permissoes", "config"})
OWNER_GUARDS = frozenset({"is_dono", "is_owner", "proibido", "require_owner", "require_dono", "exige_dono", "somente_dono", "owner_only"})
WRITE_VERBS = frozenset({"put", "post", "patch", "delete"})
OWNER_VALUES = frozenset({"dono", "owner"})
# ACCESS tables only: a PAPEL_*/ROLE_* map is a label/translation ("dono" as prose), never an owner-only command gate.
_ROLE_TABLE_RE = re.compile(r"ACESSO|PERMISS|AUTORIZ", re.IGNORECASE)
MARKER_RE = re.compile(r"NOC-REMEDIATE\[config-sem-tela\]:\s*(?P<why>.{8,}?);\s*tracked:\s*(?P<where>\S.*?)\s*(?:—|--)\s*\d{4}-\d{2}-\d{2}")
_ROUTE_HINT_RE = re.compile(r"@\w+\.(?:put|post|patch|delete)\(")
_ROUTE_WORD_RE = re.compile(
    r"@\w+\.(?:put|post|patch|delete)\(\s*[\"'][^\"'\n]*(?:configura|equipe|papeis|permissoes|config)"
    r"|\b(?:is_dono|is_owner|proibido|require_owner|require_dono|exige_dono|somente_dono|owner_only)\b")
_TABLE_HINT_RE = re.compile(r"^[A-Z_]*(?:ACESSO|PERMISS|AUTORIZ)[A-Z_]*\s*(?::[^=\n]*)?=\s*\{[ \t]*(?:#.*)?$", re.MULTILINE)
_FE_SKIP_DIRS = frozenset({"__goldens__", "__tests__", "testing", "node_modules", "dist", "__mocks__"})
_FE_SUFFIXES = (".ts", ".tsx")
_LITERAL = r"""(?P<q>["'`])(?P<lit>(?:(?!(?P=q))[^\n])*)(?P=q)"""
_FE_CALL_RE = re.compile(r"\.(?P<verb>put|post|patch|delete)\b[^(`'\"\n;]*\(")
_FE_FETCH_RE = re.compile(r"fetch\(\s*" + _LITERAL + r"[^)]{0,200}?method:\s*[\"'](?P<verb>PUT|POST|PATCH|DELETE)[\"']", re.DOTALL)
_FE_CONST_RE = re.compile(r"(?:const|let|var)\s+(\w+)\s*(?::[^=\n]+)?=\s*(?P<q>[\"'`])(?P<val>[^\n]*?)(?P=q)")
_IDENT_RE = re.compile(r"[A-Za-z_]\w*")
_PARAM_RE = re.compile(r"\{[^}]*\}")
_TPL_RE = re.compile(r"\$\{[^}]*\}")


@dataclass(frozen=True)
class Candidate:
    key: str          # baseline identity: "<product>:<VERB> <full path>" or "<product>:CMD <name>"
    product: str
    file: str         # repo-relative
    line: int
    kind: str         # "route" | "command"
    verb: str
    tail: str         # normalised route tail ("/equipe/{}") or the command name
    module_seg: str   # last prefix segment ("pre-venda") or ""
    why: str          # what made it a candidate
    marked: bool


def _norm_path(p: str) -> str:
    p = _PARAM_RE.sub("{}", p.split("?")[0]).rstrip("/")
    return p if p.startswith("/") or not p else "/" + p


def _const_str(node: ast.AST | None) -> str | None:
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def _module_prefixes(tree: ast.Module) -> dict[str, str]:
    """Module-level ``name = <call>(..., prefix="...")`` -> {name: prefix} (make_router / APIRouter)."""
    out: dict[str, str] = {}
    for st in tree.body:
        if isinstance(st, ast.Assign) and isinstance(st.value, ast.Call):
            for kw in st.value.keywords:
                v = _const_str(kw.value) if kw.arg == "prefix" else None
                if v is not None:
                    for t in st.targets:
                        if isinstance(t, ast.Name):
                            out[t.id] = v
    return out


def _defs(node: ast.AST):
    """Every (async) function def reachable through STATEMENT nesting only (class / if / try / def bodies) --
    ast.walk would visit every expression node of a 1k-file backend (4x slower, same answer for decorators)."""
    for st in getattr(node, "body", []):
        if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef)):
            yield st
        if isinstance(st, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef, ast.If, ast.Try, ast.With, ast.For, ast.While)):
            yield from _defs(st)
            for extra in ("orelse", "finalbody"):
                for sub in getattr(st, extra, []):
                    if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        yield sub
                    yield from _defs(sub)
            for h in getattr(st, "handlers", []):
                yield from _defs(h)


def _guard_hit(fn: ast.AST) -> str | None:
    for n in ast.walk(fn):
        if isinstance(n, ast.Call):
            f = n.func
            name = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else ""
            if name in OWNER_GUARDS:
                return name
        elif isinstance(n, ast.Attribute) and n.attr in {"is_dono", "is_owner"}:
            return n.attr
    return None


def _marked(lines: list[str], lo: int, hi: int) -> bool:
    """A reasoned `# NOC-REMEDIATE[config-sem-tela]: ...; tracked: ... -- date` comment in lines lo..hi (1-based, inclusive)."""
    for ln in lines[max(lo - 1, 0):hi]:
        if "#" in ln and MARKER_RE.search(ln.split("#", 1)[1]):
            return True
    return False


def _parse(text: str) -> ast.Module | None:
    try:
        return ast.parse(text)
    except SyntaxError:
        return None  # check_outlined owns un-parseable files


def _parse_tables(text: str) -> ast.Module | None:
    body: list[ast.stmt] = []
    seen: set[int] = set()
    for m in _TABLE_HINT_RE.finditer(text):
        start = text.count("\n", 0, m.start())
        if start in seen:
            continue
        seen.add(start)
        end = text.find("\n}", m.start())
        snippet = "\n" * start + text[m.start(): (end + 2 if end != -1 else len(text))]
        mod = _parse(snippet)
        if mod is None:
            return _parse(text)  # odd shape: fall back to the whole file
        body.extend(mod.body)
    return ast.Module(body=body, type_ignores=[])


def _scan_backend_file(path: Path, root: Path, product: str) -> list[Candidate]:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return []
    wants_routes = bool(_ROUTE_HINT_RE.search(text) and _ROUTE_WORD_RE.search(text))
    if not (wants_routes or _TABLE_HINT_RE.search(text)):
        return []
    # A file that only holds a role table (a 2k-line domain module) is NOT parsed whole: each table is cut out (its
    # `NAME = {` line to the closing `}` at column 0) and parsed alone, line numbers preserved. Full parse otherwise.
    tree = _parse_tables(text) if not wants_routes else _parse(text)
    if tree is None:
        return []
    lines, rel, prefixes = text.splitlines(), path.relative_to(root).as_posix(), _module_prefixes(tree)
    out: list[Candidate] = []
    for fn in (_defs(tree) if wants_routes else ()):
        for dec in fn.decorator_list:
            if not (isinstance(dec, ast.Call) and isinstance(dec.func, ast.Attribute) and dec.func.attr in WRITE_VERBS
                    and isinstance(dec.func.value, ast.Name)):
                continue
            sub = _const_str(dec.args[0]) if dec.args else None
            if sub is None:
                sub = next((_const_str(k.value) for k in dec.keywords if k.arg == "path"), None)
            if sub is None:
                continue
            prefix = prefixes.get(dec.func.value.id, "")
            segs = {s for s in re.split(r"/+", sub) if s and not s.startswith("{")}
            hit = sorted(segs & CONFIG_SEGMENTS)
            guard = None if hit else _guard_hit(fn)
            if not hit and not guard:
                continue
            verb = dec.func.attr.upper()
            first = min([d.lineno for d in fn.decorator_list] + [fn.lineno])
            pseg = [s for s in prefix.split("/") if s]
            out.append(Candidate(
                key=f"{product}:{verb} {_norm_path(prefix + sub) or '/'}", product=product, file=rel, line=fn.lineno, kind="route",
                verb=verb, tail=_norm_path(sub), module_seg=pseg[-1] if pseg else "",
                why=f"config/permission path segment `{hit[0]}`" if hit else f"owner guard `{guard}` in the handler",
                marked=_marked(lines, first - 1, fn.body[0].lineno - 1)))
    for st in tree.body:
        tgt = st.targets[0] if isinstance(st, ast.Assign) and len(st.targets) == 1 else getattr(st, "target", None)
        val = getattr(st, "value", None)
        if not (isinstance(tgt, ast.Name) and _ROLE_TABLE_RE.search(tgt.id) and isinstance(val, ast.Dict) and len(val.keys) >= 2):
            continue
        pairs = [(_const_str(k), _const_str(v)) for k, v in zip(val.keys, val.values)]
        if any(k is None or v is None for k, v in pairs):
            continue
        for (k, v), knode in zip(pairs, val.keys):
            if v in OWNER_VALUES:
                out.append(Candidate(
                    key=f"{product}:CMD {k}", product=product, file=rel, line=knode.lineno, kind="command", verb="CMD", tail=str(k),
                    module_seg="", why=f"owner-only command in role table `{tgt.id}`", marked=_marked(lines, knode.lineno - 1, knode.lineno)))
    return out


def _fe_files(product_dirs: list[Path]) -> list[Path]:
    out: list[Path] = []
    for pd in product_dirs:
        src = pd / "frontend" / "src"
        if not src.is_dir():
            continue
        for p in src.rglob("*"):
            if p.suffix in _FE_SUFFIXES and not (set(p.relative_to(src).parts[:-1]) & _FE_SKIP_DIRS) and ".test." not in p.name and ".spec." not in p.name:
                out.append(p)
    return out


def _fe_lit(lit: str, consts: dict[str, str]) -> str:
    for name, val in consts.items():
        lit = lit.replace("${" + name + "}", val)
    return _norm_path(_TPL_RE.sub("{}", lit))


def _first_arg(text: str, i: int) -> str:
    """Source of the first call argument starting at ``i`` (just after the opening paren): up to the top-level comma or the
    closing paren, string/template aware (a quoted ``,`` or ``)`` does not end it)."""
    depth, quote, j, n = 0, "", i, len(text)
    while j < n and j - i < 600:
        ch = text[j]
        if quote:
            if ch == "\\":
                j += 1
            elif ch == quote:
                quote = ""
        elif ch in "\"'`":
            quote = ch
        elif ch in "([{":
            depth += 1
        elif ch in ")]}":
            if depth == 0:
                break
            depth -= 1
        elif ch == "," and depth == 0:
            break
        j += 1
    return text[i:j]


def _arg_paths(arg: str, consts: dict[str, str]) -> list[str]:
    """Every path a call's first argument can evaluate to: its string/template literals (``${CONST}`` resolved) and any bare
    identifier naming a file-level string const (ternary branches give two)."""
    out = [_fe_lit(m.group("lit"), consts) for m in re.finditer(_LITERAL, arg)]
    bare = re.sub(_LITERAL, " ", arg)
    out += [_fe_lit(consts[w], consts) for w in _IDENT_RE.findall(bare) if w in consts]
    return [p for p in out if p]


def _fe_index(files: list[Path]) -> tuple[list[tuple[str, str, str]], str]:
    """([(verb, normalised path, file text)], all-source text) of every write call the FE makes."""
    calls: list[tuple[str, str, str]] = []
    blob: list[str] = []
    for p in files:
        try:
            text = p.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        blob.append(text)
        consts = {m.group(1): m.group("val") for m in _FE_CONST_RE.finditer(text)}
        for m in _FE_CALL_RE.finditer(text):
            calls.extend((m.group("verb").upper(), path, text) for path in _arg_paths(_first_arg(text, m.end()), consts))
        for m in _FE_FETCH_RE.finditer(text):
            calls.append((m.group("verb").upper(), _fe_lit(m.group("lit"), consts), text))
    return calls, "\n".join(blob)


def consumed(c: Candidate, calls: list[tuple[str, str, str]], blob: str) -> bool:
    if c.kind == "command":
        return any(f"{q}{c.tail}{q}" in blob for q in ('"', "'", "`"))
    for verb, path, text in calls:
        if verb != c.verb or (c.module_seg and c.module_seg not in text):
            continue
        if c.tail:
            if path.endswith(c.tail):
                return True
        elif path.endswith("/" + c.module_seg) or path == "/" + c.module_seg:
            return True
    return False


def scan(root: Path, product_dirs: list[Path]) -> list[tuple[Candidate, bool]]:
    """Every candidate with whether a screen consumes it. Sorted by key (stable baseline)."""
    cands: dict[str, Candidate] = {}
    for pd in product_dirs:
        app = pd / "backend" / "app"
        if not app.is_dir():
            continue
        for py in sorted(app.rglob("*.py")):
            if "tests" in py.relative_to(app).parts or "__pycache__" in py.parts:
                continue
            for c in _scan_backend_file(py, root, pd.name):
                cands.setdefault(c.key, c)
    if not cands:
        return []
    calls, blob = _fe_index(_fe_files(product_dirs))
    return sorted(((c, consumed(c, calls, blob)) for c in cands.values()), key=lambda t: t[0].key)
