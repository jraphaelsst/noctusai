"""Predicate for keeper `check_documento_grava_pela_caixa` (social-wiring): a document is stored only through the box seam.

Owner rule 2026-12-16: every document tipo has ONE owner box (pessoa / empresa / imovel / negociacao, catalog
`app/modules/card_hub/proveniencia/fontes.py::CAIXA_DO_TIPO`), and `app/services/documento_caixas.py::guardar` is the
one seam that stores a document in the box of its tipo (CONSTRUCTION leg). This is the backstop: by AST it finds, in
`products/social-wiring/backend/app/**/*.py`, every

  1. ``.insert(`` / ``.upsert(`` whose query chain names a document table (a string literal, or a module-level
     constant holding one, passed to ``.table(...)`` / ``_t(...)`` / ``table_reads.table(client, ...)``);
  2. call into a box store's write entry point outside the seam: ``upload_documento`` (person), ``guardar_na_negociacao``
     (deal), ``upload`` of the imóvel / empresa document services, ``guardar`` of the matrícula files service, and
     ``.guardar(`` on a module-level ``DocumentoStore(table=<document table>)``.

The box stores themselves (the seam's back ends) and the generic `DocumentoStore` engine are not findings. The tipo leg
(every tipo any store accepts has a box) is the product test `tests/modules/card_hub/test_documento_caixas_catalogo.py`.

Escape (one site): ``# NOC-REMEDIATE[documento-caixa]: <why>; tracked: <where> -- YYYY-MM-DD`` on the call's line or the
line above. Existing legacy sites are ratcheted (baseline, shrink-only), not escaped.
"""
from __future__ import annotations

import ast
import re
from dataclasses import dataclass
from pathlib import Path

APP_REL = ("products", "social-wiring", "backend", "app")

#: The document tables of the boxes (and the deal-checklist tables the follow-ups move onto the boxes).
DOC_TABLES = frozenset({
    "cliente_documentos",
    "empresa_documentos",
    "imovel_documentos",
    "atendimento_documentos",
    "processo_documentos",
    "pre_venda_documentos",
    "matricula_extracao_arquivos",
})

#: The seam and the generic engine: whole files.
SEAM_FILES = frozenset({
    "products/social-wiring/backend/app/services/documento_caixas.py",
    "products/social-wiring/backend/app/services/documento_store.py",
})

#: The box stores (the seam's back ends): (file, function).
BACK_ENDS = frozenset({
    ("products/social-wiring/backend/app/modules/card_hub/documentos_service.py", "upload_documento"),
    ("products/social-wiring/backend/app/modules/card_hub/financiamento_service.py", "guardar_na_negociacao"),
    ("products/social-wiring/backend/app/modules/imovel_hub/documentos_service.py", "upload"),
    ("products/social-wiring/backend/app/modules/empresas/documentos_service.py", "upload"),
})

#: module path -> the write entry points of that box store.
_STORE_MODULES: dict[str, frozenset[str]] = {
    "app.modules.card_hub.documentos_service": frozenset({"upload_documento"}),
    "app.modules.card_hub.financiamento_service": frozenset({"guardar_na_negociacao"}),
    "app.modules.imovel_hub.documentos_service": frozenset({"upload"}),
    "app.modules.empresas.documentos_service": frozenset({"upload"}),
    "app.modules.matriculas.arquivos_service": frozenset({"guardar"}),
}

_ESCAPE = re.compile(r"NOC-REMEDIATE\[documento-caixa\]:\s*\S.{6,};\s*tracked:\s*\S+.*\d{4}-\d{2}-\d{2}")


@dataclass(frozen=True)
class Achado:
    rel: str
    linha: int
    o_que: str


def _module_of(rel: str) -> str:
    parts = rel.split("/")
    i = parts.index("app")
    return ".".join(parts[i:]).removesuffix(".py")


def _constants(tree: ast.Module) -> dict[str, str]:
    """Module-level ``NAME = "str"`` and ``A, B = "x", "y"``."""
    out: dict[str, str] = {}
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        for target in node.targets:
            if isinstance(target, ast.Name) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                out[target.id] = node.value.value
            elif isinstance(target, ast.Tuple) and isinstance(node.value, ast.Tuple):
                for t, v in zip(target.elts, node.value.elts):
                    if isinstance(t, ast.Name) and isinstance(v, ast.Constant) and isinstance(v.value, str):
                        out[t.id] = v.value
    return out


def _doc_table(arg: ast.expr, consts: dict[str, str]) -> str | None:
    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
        return arg.value if arg.value in DOC_TABLES else None
    if isinstance(arg, ast.Name):
        v = consts.get(arg.id)
        return v if v in DOC_TABLES else None
    return None


def _chain_table(node: ast.expr, consts: dict[str, str]) -> str | None:
    """The document table named anywhere in a query chain's calls, else None."""
    while True:
        if isinstance(node, ast.Call):
            for a in node.args:
                t = _doc_table(a, consts)
                if t:
                    return t
            node = node.func
        elif isinstance(node, ast.Attribute):
            node = node.value
        else:
            return None


def _store_names(tree: ast.Module, consts: dict[str, str]) -> set[str]:
    """Module-level names bound to ``DocumentoStore(table=<document table>)``."""
    out: set[str] = set()
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call):
            f = node.value.func
            if (isinstance(f, ast.Name) and f.id == "DocumentoStore") or (isinstance(f, ast.Attribute) and f.attr == "DocumentoStore"):
                for kw in node.value.keywords:
                    if kw.arg == "table" and _doc_table(kw.value, consts):
                        out.update(t.id for t in node.targets if isinstance(t, ast.Name))
    return out


def _imports(tree: ast.Module, own_module: str) -> tuple[dict[str, frozenset[str]], dict[str, str]]:
    """(alias -> entry points of a box-store module, local function name -> 'module.fn') for this file's imports."""
    modulos: dict[str, frozenset[str]] = {}
    funcoes: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            base = node.module
            if node.level:
                pkg = own_module.split(".")[: -node.level]
                base = ".".join([*pkg, node.module]) if node.module else ".".join(pkg)
            for alias in node.names:
                local = alias.asname or alias.name
                full = f"{base}.{alias.name}"
                if full in _STORE_MODULES:
                    modulos[local] = _STORE_MODULES[full]
                elif base in _STORE_MODULES and alias.name in _STORE_MODULES[base]:
                    funcoes[local] = full
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name in _STORE_MODULES:
                    modulos[alias.asname or alias.name] = _STORE_MODULES[alias.name]
    return modulos, funcoes


def _enclosing(tree: ast.Module) -> dict[int, str]:
    """id(node) -> name of the module-level function (or class method) containing it."""
    out: dict[int, str] = {}
    funcs: list[ast.AST] = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            funcs.append(node)
        elif isinstance(node, ast.ClassDef):
            funcs.extend(n for n in node.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)))
    for fn in funcs:
        for sub in ast.walk(fn):
            out[id(sub)] = fn.name  # type: ignore[attr-defined]
    return out


def scan_file(path: Path, rel: str) -> list[Achado]:
    if rel in SEAM_FILES:
        return []
    try:
        text = path.read_text(encoding="utf-8")
        tree = ast.parse(text)
    except (OSError, UnicodeDecodeError, SyntaxError):
        return [Achado(rel, 0, "unparseable: the document-box keeper cannot read this file")]
    lines = text.splitlines()
    consts = _constants(tree)
    stores = _store_names(tree, consts)
    own_module = _module_of(rel)
    modulos, funcoes = _imports(tree, own_module)
    local_entry = _STORE_MODULES.get(own_module, frozenset())
    within = _enclosing(tree)
    out: list[Achado] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if (rel, within.get(id(node), "")) in BACK_ENDS:
            continue
        f = node.func
        o_que: str | None = None
        if isinstance(f, ast.Attribute) and f.attr in {"insert", "upsert"}:
            t = _chain_table(f.value, consts)
            if t:
                o_que = f"{f.attr} into {t}"
        if o_que is None and isinstance(f, ast.Attribute):
            base = f.value
            if isinstance(base, ast.Name) and base.id in modulos and f.attr in modulos[base.id]:
                o_que = f"{base.id}.{f.attr}(...) (a box store, not the seam)"
            elif f.attr == "guardar" and ((isinstance(base, ast.Name) and base.id in stores)
                                          or (isinstance(base, ast.Attribute) and base.attr == "STORE")):
                o_que = f"{ast.unparse(base)}.guardar(...) (a document store, not the seam)"
        if o_que is None and isinstance(f, ast.Name):
            if f.id in funcoes or f.id in local_entry:
                o_que = f"{f.id}(...) (a box store, not the seam)"
        if o_que is None:
            continue
        ln = node.lineno
        window = lines[max(0, ln - 2): ln]
        if any(_ESCAPE.search(x) for x in window):
            continue
        out.append(Achado(rel, ln, o_que))
    return out


def scan(root: Path) -> dict[str, list[Achado]]:
    base = root.joinpath(*APP_REL)
    found: dict[str, list[Achado]] = {}
    if not base.is_dir():
        return found
    for py in sorted(base.rglob("*.py")):
        if "__pycache__" in py.parts:
            continue
        rel = py.relative_to(root).as_posix()
        hits = scan_file(py, rel)
        if hits:
            found[rel] = hits
    return found
