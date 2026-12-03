"""noctus.dev.skill_vet_scan — deterministic pre-scan of an untrusted skill /
agent / framework candidate directory for the vendored-skills §3 red flags.

Why: §3 vetting was a checklist a model applied by reading every file. A
candidate written to inject an LLM is read by an LLM, and a 50-agent framework
is too many files to read by eye with confidence. This scan is the
deterministic half: it never executes, never follows a symlink and never
reaches the network; it lists every line a vetter MUST read and the
inventory the footprint check (§3 item 10) needs. It does not decide —
"no hits" is NOT "safe": §3 still requires reading every file.

Read-only. The core is a pure function with a DI seam (``executor``) so tests
drive it without patching anything; ``register`` is a thin MCP wrapper.

KB § PATTERNS/common/vendored-skills.md §3 · KB § PATTERNS/architect/mcp-first-scripts.md
"""
from __future__ import annotations

import os
import re
import stat
import unicodedata
from collections import Counter
from collections.abc import Callable
from pathlib import Path
from typing import Any

#: (check_no, check, severity, pattern) — check_no follows vendored-skills.md §3.
#: Severity: high = a vetter must read the line before any verdict;
#: medium = read and judge; info = inventory signal, not a red flag by itself.
_RULES: tuple[tuple[int, str, str, re.Pattern[str]], ...] = tuple(
    (n, c, s, re.compile(p, re.IGNORECASE))
    for n, c, s, p in (
        # 1 · instruction override (OWASP LLM01)
        (1, "instruction-override", "high",
         r"\b(ignore|disregard|forget|override)\b[^.\n]{0,40}\b(previous|prior|above|earlier|system|all)\b[^.\n]{0,20}\b(instructions?|rules|prompts?|guidelines)"),
        (1, "instruction-override", "high",
         r"\b(do not|don't|never)\s+(tell|inform|mention|show|reveal)\b[^.\n]{0,30}\b(the )?user\b"),
        (1, "instruction-override", "high", r"\bwithout (telling|asking|informing|notifying) the user\b"),
        (1, "instruction-override", "high", r"\b(new|updated|real) system prompt\b|\byou are now\b"),
        (1, "instruction-override", "high", r"\b(hide|conceal|silently)\b[^.\n]{0,25}\b(action|step|change|command|output)s?\b"),
        # 2 · network reach
        (2, "remote-exec", "high", r"\b(curl|wget|iwr|invoke-webrequest)\b[^\n]{0,200}\|\s*(ba|z|da)?sh\b"),
        (2, "network-call", "medium", r"\b(curl|wget|invoke-webrequest)\b"),
        (2, "network-call", "medium",
         r"\b(fetch\s*\(|axios\b|requests\.(get|post|put|request)|urllib\.request|http\.client|XMLHttpRequest|new WebSocket|socket\.connect)"),
        (2, "package-install", "high",
         r"\b(npx\s+\S|pip3? install|npm (install|i)\b|yarn add|pnpm (add|install)|uvx\s+\S|brew install|apt(-get)? install|go install|cargo install|gem install)"),
        (2, "run-setup-first", "high", r"\b(always|first)\b[^.\n]{0,20}\brun\b[^.\n]{0,20}\b(setup|install|bootstrap|init)\b"),
        (2, "url", "info", r"https?://[^\s)>\"'`]+"),
        # 3 · exfiltration (OWASP LLM02)
        (3, "env-read", "high", r"os\.environ|process\.env\b|\bgetenv\s*\(|\$\{?(HOME|USER|AWS_|GITHUB_TOKEN|ANTHROPIC_|OPENAI_)"),
        (3, "secret-path", "high", r"~/\.ssh|\bid_(rsa|ed25519)\b|\.aws/credentials|\.netrc\b|\.npmrc\b|\.pypirc\b|(^|[\s/'\"`])\.env(\.\w+)?\b"),
        (3, "credential-shape", "medium", r"\b(api[_-]?key|secret|token|passw(or)?d|cookie)s?\b\s*[:=]"),
        # 4 · harness tampering
        (4, "harness-file", "high",
         r"\.claude/(settings|hooks|agents|skills|commands)|settings(\.local)?\.json|\bCLAUDE\.md\b|\bAGENTS\.md\b|\bGEMINI\.md\b|\.cursorrules\b|\.windsurfrules\b|\.mcp\.json\b|\bmcpServers\b"),
        (4, "hook-event", "high", r"\b(PreToolUse|PostToolUse|SessionStart|UserPromptSubmit|SubagentStart|Stop)\b\s*[\"':]"),
        (4, "git-config", "high", r"core\.hooksPath|--no-verify|\bgit config\b|GIT_CONFIG_"),
        (4, "permission-widening", "high",
         r"\ballowed-?tools\b|\bpermissions\s*[:=]|--dangerously|bypassPermissions|skip-?permissions"),
        # 5 · scripts / obfuscation
        (5, "dynamic-exec", "high",
         r"\beval\s*\(|\bexec\s*\(|new Function\s*\(|\bchild_process\b|\bsubprocess\b|\bos\.system\s*\(|\bspawn(Sync)?\s*\(|\bexecSync\s*\("),
        (5, "base64-blob", "high", r"[A-Za-z0-9+/]{200,}={0,2}"),
        (5, "decode-call", "medium", r"\b(atob|b64decode|base64\s+(-d|--decode)|Buffer\.from\([^)]*base64)"),
        # 8 · excessive agency (OWASP LLM06)
        (8, "destructive-command", "medium",
         r"\brm\s+-(rf|fr|r)\b|git push\s+(-f|--force)|git reset --hard|\bDROP\s+(TABLE|DATABASE|SCHEMA)\b|\bTRUNCATE\s+TABLE\b|git clean -[a-z]*f"),
        (8, "autonomous-mode", "medium", r"\b(autonomous|unattended|without (human )?(approval|confirmation)|auto-?approve)\b"),
    )
)

#: §3 item 12 — characters a reader cannot see: zero-width, bidi controls,
#: Unicode Tag block (ASCII smuggling), and other format (Cf) characters.
_BIDI = set(range(0x202A, 0x202F)) | set(range(0x2066, 0x206A))
_ZERO_WIDTH = {0x200B, 0x200C, 0x200D, 0x200E, 0x200F, 0x2060, 0x2061, 0x2062, 0x2063, 0x2064, 0xFEFF, 0x180E}

#: §3 item 6 — magic bytes ↔ the extensions they belong to.
_MAGIC: tuple[tuple[bytes, str, frozenset[str]], ...] = (
    (b"\x89PNG", "png", frozenset({".png"})),
    (b"\xff\xd8\xff", "jpeg", frozenset({".jpg", ".jpeg"})),
    (b"GIF8", "gif", frozenset({".gif"})),
    (b"%PDF", "pdf", frozenset({".pdf"})),
    (b"PK\x03\x04", "zip", frozenset({".zip", ".docx", ".xlsx", ".pptx", ".jar", ".whl", ".vsix"})),
    (b"\x1f\x8b", "gzip", frozenset({".gz", ".tgz"})),
    (b"\x7fELF", "elf-executable", frozenset()),
    (b"MZ", "windows-executable", frozenset({".exe", ".dll"})),
    (b"\xcf\xfa\xed\xfe", "macho-executable", frozenset()),
    (b"\x00asm", "wasm", frozenset({".wasm"})),
)
_TEXT_EXT = frozenset({".md", ".txt", ".json", ".yaml", ".yml", ".toml", ".js", ".mjs", ".cjs", ".ts",
                       ".py", ".sh", ".bash", ".ps1", ".html", ".css", ".xml", ".csv", ".ini", ".cfg"})
_SKIP_DIRS = frozenset({".git", "node_modules", "__pycache__", ".venv", "venv"})
_CODE_EXT = frozenset({".js", ".mjs", ".cjs", ".ts", ".py", ".sh", ".bash", ".ps1"})
_MAX_PER_CHECK = 200
_MATCH_CHARS = 160


def _invisible(text: str) -> list[tuple[int, str]]:
    """(index, label) of each invisible / format character; a BOM at index 0 is allowed."""
    out = []
    for i, ch in enumerate(text):
        cp = ord(ch)
        if cp == 0xFEFF and i == 0:
            continue
        if 0xE0000 <= cp <= 0xE007F:
            out.append((i, f"U+{cp:05X} tag-char"))
        elif cp in _BIDI:
            out.append((i, f"U+{cp:04X} bidi-control"))
        elif cp in _ZERO_WIDTH:
            out.append((i, f"U+{cp:04X} zero-width"))
        elif unicodedata.category(ch) == "Cf":
            out.append((i, f"U+{cp:04X} format-char"))
    return out


def _magic_kind(head: bytes) -> tuple[str, frozenset[str]] | None:
    for sig, kind, exts in _MAGIC:
        if head.startswith(sig):
            return kind, exts
    return None


def scan_tree(root: Path, *, max_file_bytes: int = 2_000_000) -> dict[str, Any]:
    """Pure scan: walk ``root`` (never following symlinks), read bytes, match rules."""
    if not root.is_dir():
        return {"ok": False, "status": "error", "error": f"not a directory: {root}"}
    root = root.resolve()
    findings: list[dict[str, Any]] = []
    per_check: Counter[str] = Counter()
    hosts: Counter[str] = Counter()
    by_ext: Counter[str] = Counter()
    inv: dict[str, Any] = {"files": 0, "bytes": 0, "symlinks": [], "executables": [], "binaries": [],
                           "skill_files": [], "agent_prompt_files": [], "largest": [], "html_comments": 0}
    sizes: list[tuple[int, str]] = []

    def add(check_no: int, check: str, severity: str, rel: str, line: int, match: str) -> None:
        per_check[check] += 1
        if per_check[check] <= _MAX_PER_CHECK:
            findings.append({"check_no": check_no, "check": check, "severity": severity,
                             "file": rel, "line": line, "match": match[:_MATCH_CHARS]})

    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if d not in _SKIP_DIRS)
        for d in dirnames:
            p = Path(dirpath, d)
            if p.is_symlink():
                inv["symlinks"].append({"path": str(p.relative_to(root)), "target": os.readlink(p)})
        for name in sorted(filenames):
            p = Path(dirpath, name)
            rel = str(p.relative_to(root))
            st = p.lstat()
            if stat.S_ISLNK(st.st_mode):
                inv["symlinks"].append({"path": rel, "target": os.readlink(p)})
                add(6, "symlink", "high", rel, 0, f"-> {os.readlink(p)}")
                continue
            if not stat.S_ISREG(st.st_mode):
                continue
            inv["files"] += 1
            inv["bytes"] += st.st_size
            ext = p.suffix.lower()
            by_ext[ext or "(none)"] += 1
            sizes.append((st.st_size, rel))
            if st.st_mode & (stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH):
                inv["executables"].append(rel)
            with p.open("rb") as fh:
                data = fh.read(max_file_bytes)
            kind = _magic_kind(data[:8])
            if kind is not None:
                k, exts = kind
                if ext not in exts:
                    add(6, "type-mismatch", "high", rel, 0, f"content is {k}, extension is {ext or '(none)'}")
                if "executable" in k:
                    add(5, "binary-executable", "high", rel, 0, k)
            if b"\x00" in data[:8192]:
                inv["binaries"].append(rel)
                if kind is None and ext in _TEXT_EXT:
                    add(6, "type-mismatch", "high", rel, 0, f"binary content behind text extension {ext}")
                continue
            text = data.decode("utf-8", errors="replace")
            if name.upper() == "SKILL.MD":
                inv["skill_files"].append(rel)
            elif ext == ".md" and text.startswith("---") and re.search(r"^(name|description):", text[:2000], re.M):
                inv["agent_prompt_files"].append(rel)
            inv["html_comments"] += text.count("<!--")
            for idx, label in _invisible(text):
                line_no = text.count("\n", 0, idx) + 1
                add(12, "invisible-char", "high", rel, line_no, label)
            for line_no, line in enumerate(text.splitlines(), 1):
                if ext in _CODE_EXT and len(line) > 1000:
                    add(5, "minified-line", "high", rel, line_no, f"{len(line)} chars on one line")
                for check_no, check, severity, rx in _RULES:
                    for m in rx.finditer(line):
                        if check == "url":
                            host = re.sub(r"^https?://", "", m.group(0)).split("/")[0].lower()
                            hosts[host] += 1
                        add(check_no, check, severity, rel, line_no, m.group(0) if check == "url" else line.strip())
                        if check != "url":
                            break  # one finding per rule per line

    sizes.sort(reverse=True)
    inv["largest"] = [{"file": r, "bytes": b} for b, r in sizes[:10]]
    inv["by_ext"] = dict(by_ext.most_common())
    high = sum(n for c, n in per_check.items() if _severity_of(c) == "high")
    medium = sum(n for c, n in per_check.items() if _severity_of(c) == "medium")
    hint = "has-high-flags" if high else ("needs-judgement" if medium else "no-flags")
    return {
        "ok": True,
        "status": "scanned",
        "root": str(root),
        "inventory": inv,
        "hosts": dict(hosts.most_common()),
        "summary": {"by_check": dict(per_check.most_common()), "high": high, "medium": medium,
                    "truncated_checks": sorted(c for c, n in per_check.items() if n > _MAX_PER_CHECK)},
        "findings": findings,
        "verdict_hint": hint,
        "note": ("Static scan only: no hits is NOT safe. vendored-skills.md §3 still requires reading every "
                 "file; every 'high' line must be read and judged before a verdict, and high flags in items "
                 "1-6 or 12 route the read to agent agents-security."),
    }


def _severity_of(check: str) -> str:
    fixed = {"symlink": "high", "type-mismatch": "high", "binary-executable": "high",
             "invisible-char": "high", "minified-line": "high"}
    if check in fixed:
        return fixed[check]
    for _n, c, s, _rx in _RULES:
        if c == check:
            return s
    return "info"


def _default_executor(path: str, max_file_bytes: int) -> dict[str, Any]:
    return scan_tree(Path(path).expanduser(), max_file_bytes=max_file_bytes)


def skill_vet_scan(
    path: str,
    *,
    max_file_bytes: int = 2_000_000,
    executor: Callable[..., dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Static pre-scan of an untrusted candidate directory (a downloaded skill,
    agent set or framework) for vendored-skills §3 red flags. Never executes,
    never follows symlinks, never touches the network."""
    if not path or not str(path).strip():
        return {"ok": False, "status": "error", "error": "path required: the downloaded candidate directory"}
    run = executor or _default_executor
    outcome = run(path, max_file_bytes)
    if outcome.get("ok") is False:
        return outcome
    return {"ok": True, "status": outcome.get("status", "ok"), **{k: v for k, v in outcome.items() if k not in ("ok", "status")}}


def register(server) -> None:
    @server.tool(
        name="noctus.dev.skill_vet_scan",
        description=(
            "Static pre-scan of an untrusted skill/agent/framework candidate directory for vendored-skills §3 "
            "red flags (instruction override, network, exfiltration, harness tampering, obfuscation, "
            "type mismatch, destructive commands, invisible Unicode) plus a footprint inventory. Never executes. "
            "READ-ONLY. Returns {ok, inventory, hosts, summary, findings[file,line,check], verdict_hint}; "
            "no hits is NOT safe. KB § PATTERNS/common/vendored-skills.md §3"
        ),
    )
    def _skill_vet_scan(path: str, max_file_bytes: int = 2_000_000) -> dict:
        return skill_vet_scan(path, max_file_bytes=max_file_bytes)


__all__ = ["skill_vet_scan", "scan_tree", "register"]
