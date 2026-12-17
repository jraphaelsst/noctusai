"""Route an UNGATED heavy test/build run from an agent's Bash call through the gate, BEFORE it runs.

HEAVY ON GITHUB (2026-11-16; no silent fallback since 2026-12-16): the rewritten command is `hw_admission.py run`,
which sends a HEAVY pytest/vitest/npm-test run to a GitHub Actions runner (remote_test.py) or refuses it (exit 75, fix
named); only small/write/explicitly-local runs take the laptop slot. KB § PATTERNS/devops/hardware-admission-budget.md

REWRITE, NOT DENY (2026-11-14): a guard that knows the correct form produces it. The command becomes
`<venv python> hw_admission.py run --job <derived> --wait-s 7200 -- bash -c '<command>'` (updatedInput,
outcome=rewrite in the guard-event log). Still refused: local Whisper (policy) and unparseable commands.

WHY THIS EXISTS
===============
The machine-wide hardware gate (`hw_admission.py run --job <kind:target> -- <cmd>`)
admits one heavy run at a time on MEASURED capacity. The rule "wrap heavy shell
runs" was written only for devops-engineer and the KB, i.e. discipline-only. On
2026-11-04 several sessions ran suites ungated (1,253 + 273 + 568 tests) and the
8 GB machine swapped. Gate<->methodology sync: a rule ships with its by-
construction mechanism. This is that mechanism (PreToolUse hook on `Bash`).

WHAT IS MATCHED (per command segment; compound commands are split by shlex)
===========================================================================
`pytest` / `py.test` / `python -m pytest`, `vitest`, `playwright test`,
`vite build`, `npm|pnpm|yarn [run] test|build[:x]` (incl. via `npx`/`pnpm exec`
/ `npm exec`), and the same nested in `bash|sh|zsh -c "<script>"`.
Local Whisper (2026-11-07): `whisper`/`faster-whisper`/`whisperx` CLIs, `python -m *whisper*`,
`python <…whisper….py>`, including behind `uv run [opts]`. The refusal points to the server
(`noctus.transcription.*`) FIRST; the gate wrapper is offered only for a real server failure.

Leading wrappers are stripped before the decision (2026-11-16): `timeout`/`gtimeout` (with `-k`, `-s`, `--signal=`,
`--kill-after=` and the duration), `env`, `nice`, `nohup`, `caffeinate`, `time`, `ionice`, `stdbuf`, `setsid`, `arch`,
`taskpolicy`. The interpreter is judged by basename, so any path counts (`venv/bin/python`, `.venv/bin/python3.11`),
and `-m pytest`, `pytest`, `py.test` and `-m unittest` are heavy under any of them. The REWRITE keeps the whole
original command (the `timeout` included) INSIDE the admitted `bash -c` job.

WHAT IS ALLOWED
===============
* a segment that runs `hw_admission.py` (the wrapped command is its argument);
* `--collect-only` / `--co` / `--version` / `--help` / `-h` (nothing heavy runs);
* a segment whose command word is something else (`grep pytest f`, `echo "pytest"`);
* the escape `NOC_HW_UNGATED_OK=<non-empty reason>` as an inline env assignment
  (or in the hook's environment); the reason is echoed to stderr. Empty => deny.

SELF-GATING TOOLS ARE NOT AFFECTED (verified assumption)
========================================================
`task_branch integrate`, `gate_sweep`, `predeploy_check` take the slot inside the
MCP server process and spawn their gates with subprocess there. A PreToolUse hook
fires only on the AGENT's own tool calls (Bash/Edit/...), never on subprocesses
of an MCP server, so they cannot be blocked by this guard (and must not be
wrapped; see the KB). The agent's own `pytest` inside a Bash call IS seen.

HEREDOCS AND NEWLINES (2026-11-05)
==================================
A heredoc body is data (`cat > run.sh <<'EOF' … EOF` runs nothing) and is not
scanned, unless the heredoc feeds bash/sh/zsh. Newlines outside quotes split
commands. The escape is read BEFORE parsing, so an unparseable command that
carries a valid escape is no longer refused.

DELIBERATE LIMITS
=================
Token scanning, not a shell interpreter: `$(...)`, backticks, `xargs pytest`,
aliases and scripts that call pytest internally (`./run-tests.sh`) are not
resolved. The hardware gate itself and CI remain the backstops.
KB § PATTERNS/devops/hardware-admission-budget.md
"""
from __future__ import annotations

import os
import re
import shlex
import sys
from pathlib import Path
from typing import Any

ESCAPE_ENV = "NOC_HW_UNGATED_OK"
KB_POINTER = "KB § PATTERNS/devops/hardware-admission-budget.md"
GATE = "python mcp/noctusai/tools/noctus/dev/hw_admission.py run"

_OPS = {"&&", "||", ";", "|", "&", "(", ")", "|&", ";;", "\n"}
_ASSIGN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
# Leading wrapper words that run the REST of the command line, and the options of each that take a VALUE (so the
# value is not mistaken for the command). 2026-11-16: a `timeout`-prefixed bare-venv pytest ran outside the slot.
_WRAPPER_VALUED: dict[str, set[str]] = {
    "env": {"-u", "-C", "-S"}, "sudo": {"-u", "-g", "-C", "-h", "-p", "-r", "-t", "-U"}, "time": {"-o", "-f"},
    "nohup": set(), "command": set(), "exec": {"-a"}, "nice": {"-n"}, "caffeinate": {"-t", "-w"}, "builtin": set(),
    "ionice": {"-c", "-n", "-p", "-P", "-u"}, "taskpolicy": {"-c", "-d", "-g"}, "arch": set(), "stdbuf": set(),
    "setsid": set(),
}
_WRAPPERS = set(_WRAPPER_VALUED)
_TIMEOUTS = {"timeout", "gtimeout"}
_TIMEOUT_VALUED = {"-s", "-k", "--signal", "--kill-after"}
_RUNNERS = {"npx", "pnpx", "bunx"}
_PKG = {"npm", "pnpm", "yarn", "bun"}
_SHELLS = {"bash", "sh", "zsh"}
_BENIGN = {"--collect-only", "--co", "--version", "--help", "-h"}
_SCRIPT_TARGETS = {"test", "t", "tst", "build"}
# Local speech-to-text: transcription runs on the server (noctus.transcription.*);
# a local run is a fallback for a FAILED server only, and then it is heavy (2026-11-07).
_WHISPER_CLIS = {"whisper", "whisper-ctranslate2", "faster-whisper", "whisperx"}
# `uv run` options that take a value, so the value is not mistaken for the command.
_UV_VALUE_OPTS = {"--with", "--with-requirements", "--with-editable", "--python", "-p",
                  "--project", "--directory", "--extra", "--group", "--env-file", "--from",
                  "--package", "--index", "--index-url"}


_HEREDOC = re.compile(r"<<(-?)\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\2")
_ESCAPE_INLINE = re.compile(
    rf"(?:^|[\s;&|(]){ESCAPE_ENV}=('[^']*'|\"[^\"]*\"|[^\s;&|)]*)"
)


def _split_heredocs(command: str) -> tuple[str, list[tuple[str, str]]]:
    """Separate heredoc BODIES from the command text (2026-11-05).

    A heredoc body is DATA — `cat > run.sh <<'EOF' … pytest … EOF` writes a
    file, it runs nothing. The token scanner used to read the body as more
    command words, so writing a test script was refused as an ungated run, and
    an apostrophe in a body made the whole command "unparseable" (refused too).
    Returns (command text with bodies removed, [(introducing line, body)]).
    The caller re-scans a body only when the line feeds it to a shell
    (`bash <<EOF`), because then the body DOES run.
    """
    lines = command.split("\n")
    kept: list[str] = []
    bodies: list[tuple[str, str]] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        kept.append(line)
        i += 1
        for strip_tabs, _q, delim in _HEREDOC.findall(line):
            body: list[str] = []
            while i < len(lines):
                cur = lines[i].lstrip("\t") if strip_tabs else lines[i]
                i += 1
                if cur == delim:
                    break
                body.append(lines[i - 1])
            bodies.append((line, "\n".join(body)))
    return "\n".join(kept), bodies


def _chunks(text: str) -> list[str]:
    """Split on newlines that are command separators (not inside quotes).

    shlex treats a newline as plain whitespace, so `cd x\\npytest` used to read
    as one segment whose command word is `cd`. Lines are accumulated until they
    parse; each parseable run is one chunk. A trailing unbalanced run is
    returned as-is so the caller's unparseable branch still judges it.
    """
    out: list[str] = []
    buf: list[str] = []
    for line in text.split("\n"):
        buf.append(line)
        joined = "\n".join(buf)
        if joined.rstrip().endswith("\\"):
            continue
        try:
            shlex.split(joined)
        except ValueError:
            continue
        out.append(joined)
        buf = []
    if buf:
        out.append("\n".join(buf))
    return out


def _feeds_a_shell(line: str) -> bool:
    """True when the heredoc on `line` is the stdin of bash/sh/zsh (so it runs)."""
    for seg in _segments(line):
        words, _env = _strip_prefix(seg)
        if words and os.path.basename(words[0]) in _SHELLS and "-c" not in words and "<<" in "".join(words):
            return True
    return False


def _escape_reason(command: str) -> str:
    """The escape is honoured FIRST, before any parsing can refuse (2026-11-05).

    It used to be read only after a successful scan, so a command the scanner
    could not parse was refused even when it carried a valid escape — the
    documented way out was unreachable exactly when it was needed.
    """
    for m in _ESCAPE_INLINE.finditer(command):
        val = m.group(1).strip("'\"").strip()
        if val:
            return val
    return os.environ.get(ESCAPE_ENV, "").strip()


def _segments(command: str) -> list[list[str]]:
    lex = shlex.shlex(command, posix=True, punctuation_chars=True)
    lex.whitespace_split = True
    lex.commenters = ""
    segs: list[list[str]] = [[]]
    for tok in lex:
        if tok in _OPS:
            segs.append([])
        else:
            segs[-1].append(tok)
    return [s for s in segs if s]


def _strip_prefix(seg: list[str]) -> tuple[list[str], dict[str, str]]:
    """Drop leading VAR=val / wrapper words (and `timeout N`); return (rest, env)."""
    env: dict[str, str] = {}
    i = 0
    while i < len(seg):
        t = seg[i]
        if _ASSIGN.match(t):
            k, _, v = t.partition("=")
            env[k] = v
            i += 1
        elif os.path.basename(t) in _WRAPPERS:
            valued = _WRAPPER_VALUED[os.path.basename(t)]
            i += 1
            # The wrapper's own flags (`nice -n 10`, `env -i`) are not the command;
            # without this `nice -n 10 pytest` read `-n` as the command and slipped through.
            while i < len(seg) and seg[i].startswith("-"):
                i += 2 if seg[i] in valued and i + 1 < len(seg) else 1
        elif os.path.basename(t) in _TIMEOUTS:
            # `timeout [OPTION]... DURATION COMMAND`: options (`-k 10`, `--signal=KILL`, `--foreground`), then the duration.
            i += 1
            while i < len(seg) and seg[i].startswith("-"):
                i += 2 if seg[i] in _TIMEOUT_VALUED and i + 1 < len(seg) else 1
            i += 1 if i < len(seg) else 0  # the DURATION
        else:
            break
    return seg[i:], env


def _is_pkg_script(args: list[str]) -> bool:
    """`npm test` / `npm run build` / `pnpm exec vitest` handled by caller; script names here."""
    words = [a for a in args if not a.startswith("-")]
    if not words:
        return False
    if words[0] in _SCRIPT_TARGETS or words[0].split(":")[0] in {"test", "build"}:
        return True
    if words[0] in {"run", "run-script"} and len(words) > 1:
        return words[1] in _SCRIPT_TARGETS or words[1].split(":")[0] in {"test", "build"}
    return False


def _heavy_kind(words: list[str]) -> str | None:
    """Return 'pytest'|'vitest'|'playwright'|'build'|'whisper' when `words` (prefix stripped) runs one."""
    if not words:
        return None
    cmd = os.path.basename(words[0])
    args = words[1:]
    if cmd in {"pytest", "py.test"}:
        return "pytest"
    if cmd in _WHISPER_CLIS:
        return "whisper"
    if cmd == "uv" and args[:1] == ["run"]:
        i = 1
        while i < len(args) and args[i].startswith("-"):
            i += 2 if args[i] in _UV_VALUE_OPTS else 1
        return _heavy_kind(args[i:])
    if re.fullmatch(r"python[\d.]*", cmd):
        for a, b in zip(args, args[1:]):
            if a == "-m" and b in {"pytest", "py.test", "unittest"}:
                return "pytest"
            if a == "-m" and "whisper" in b:
                return "whisper"
        # `python -c "<code>"` is inline code (e.g. an import probe), never a script path.
        script = "" if "-c" in args else next((a for a in args if not a.startswith("-")), "")
        if "whisper" in os.path.basename(script).lower():
            return "whisper"
        return None
    if cmd == "vitest":
        return "vitest"
    if cmd == "playwright":
        return "playwright" if "test" in args else None
    if cmd == "vite":
        return "build" if "build" in args else None
    if cmd in _RUNNERS or (cmd in _PKG and args[:1] in (["exec"], ["dlx"], ["x"])):
        inner = args[1:] if cmd in _PKG else args
        inner = [a for a in inner if not a.startswith("-")] if inner[:1] and inner[0].startswith("-") else inner
        return _heavy_kind(inner)
    if cmd in _PKG and _is_pkg_script(args):
        return "build" if any(w.split(":")[0] == "build" for w in args) else "vitest"
    return None


def _scan(command: str, found: list[tuple[str, list[str], dict[str, str]]], depth: int = 0,
          state: dict[str, str] | None = None) -> None:
    """Append every heavy command in `command`. `state` carries the last `cd <dir>` across segments and chunks;
    a heavy command run after one records it as env `__cwd__` (a relative interpreter resolves against it)."""
    state = {} if state is None else state
    for seg in _segments(command):
        words, env = _strip_prefix(seg)
        if not words:
            continue
        cmd = os.path.basename(words[0])
        if cmd == "cd" and len(words) > 1:
            state["__cwd__"] = os.path.join(state.get("__cwd__", ""), os.path.expanduser(words[1]))
            continue
        if cmd in _SHELLS and depth < 3 and "-c" in words:
            idx = words.index("-c")
            if idx + 1 < len(words):
                _scan_text(words[idx + 1], found, depth + 1, state)
            continue
        if any(os.path.basename(w) == "hw_admission.py" for w in words[:3]):
            continue
        kind = _heavy_kind(words)
        if kind is None or any(a in _BENIGN for a in words[1:]):
            continue
        found.append((kind, words, {**env, **state}))


def scan_command(command: str) -> list[tuple[str, list[str], dict[str, str]]]:
    """Every heavy command in a full Bash command, heredoc-aware: a body fed to a shell is scanned, a body fed to
    `cat`/`python` is data. Raises ValueError on unparseable shell. The ONE scanner for the guard and the gate's
    preflight (`hw_admission.pytest_invocations`), so the two never read a command differently."""
    found: list[tuple[str, list[str], dict[str, str]]] = []
    _scan_text(command, found, 0, {})
    return found


def _scan_text(command: str, found: list[tuple[str, list[str], dict[str, str]]], depth: int,
               state: dict[str, str]) -> None:
    """Heredoc-aware scan of one shell text (also the body of a nested `bash -c`)."""
    text, bodies = _split_heredocs(command)
    for chunk in _chunks(text):
        _scan(chunk, found, depth, state)
    for feeder, body in bodies:
        # A body fed to a shell runs; a body fed to `cat >`/`tee`/python
        # stdin is data (python stdin is a script, but it cannot spawn a
        # suite through a word this scanner could see anyway).
        if _feeds_a_shell(feeder):
            for chunk in _chunks(body):
                _scan(chunk, found, depth, state)


def _suggest_job(kind: str, words: list[str], command: str) -> str:
    m = re.search(r"products/([A-Za-z0-9_-]+)", command)
    if kind in {"vitest", "playwright", "build"}:
        return f"{'build' if kind == 'build' else kind}:{m.group(1) if m else '<product>'}"
    for a in words[1:]:
        if not a.startswith("-") and ("/" in a or a.endswith(".py")):
            target = a.split("::")[0].rstrip("/")
            return f"pytest:{os.path.basename(os.path.dirname(target) or target) or target}"
    return f"pytest:{m.group(1) if m else '<target>'}"


def decide(payload: dict[str, Any]) -> dict[str, Any] | None:
    """None to allow; `{"reason": ...}` to deny; `{"decision": "allow", "updated_input": ...}` to REWRITE
    (a heavy run is wrapped through the gate, 2026-11-14). Only `Bash` is judged."""
    if (payload.get("tool_name") or "") != "Bash":
        return None
    command = ((payload.get("tool_input") or {}).get("command")) or ""
    if not command.strip():
        return None
    found: list[tuple[str, list[str], dict[str, str]]] = []
    text, _bodies = _split_heredocs(command)
    try:
        found = scan_command(command)
    except ValueError:
        # Unparseable shell (unbalanced quotes): cannot judge; heavy words present => refuse.
        if re.search(r"\b(pytest|vitest|playwright test|vite build)\b", text):
            found.append(("pytest", ["pytest"], {"__unparseable__": "1"}))
    if not found:
        return None
    reason = _escape_reason(command)
    if reason:
        sys.stderr.write(f"[noc-guard:heavy-run] ungated heavy run accepted: {ESCAPE_ENV}={reason!r}\n")
        return None
    kind, words, env = found[0]
    why = "unparseable command" if "__unparseable__" in env else None
    if kind == "whisper" or why:
        return {"reason": _msg(kind, words, command, why)}  # policy / cannot-rewrite: still a refusal
    return rewrite_through_gate(payload.get("tool_input") or {}, command, kind, words)


GATE_WAIT_S = 7200


def gate_python() -> str:
    """The absolute interpreter the gate wrapper runs under: this tree's venv, the PRIMARY's venv, else ours."""
    here = Path(__file__).resolve()
    roots = [here.parents[5]]  # <tree>/mcp/noctusai/tools/noctus/dev/<this file>
    try:  # a linked worktree's `.git` file names the primary
        dot_git = roots[0] / ".git"
        if dot_git.is_file():
            gitdir = Path(dot_git.read_text(encoding="utf-8").split("gitdir:", 1)[1].strip())
            if ".git" in gitdir.parts:
                roots.append(Path(*gitdir.parts[: gitdir.parts.index(".git")]))
    except (OSError, IndexError, ValueError):
        pass
    for root in roots:
        cand = root / "mcp" / "noctusai" / ".venv" / "bin" / "python"
        if cand.is_file():
            return str(cand)
    return sys.executable


def gated_command(command: str, job: str) -> str:
    """The whole `command` run as ONE job under the hardware gate (quoted as a single `bash -c` argument)."""
    gate = Path(__file__).resolve().with_name("hw_admission.py")
    return (f"{shlex.quote(gate_python())} {shlex.quote(str(gate))} run --job {shlex.quote(job)} "
            f"--wait-s {GATE_WAIT_S} -- bash -c {shlex.quote(command)}")


def rewrite_through_gate(tool_input: dict[str, Any], command: str, kind: str,
                         words: list[str]) -> dict[str, Any]:
    """The REWRITE verdict: the guard knows the correct form, so it produces it instead of refusing."""
    job = _suggest_job(kind, words, command)
    return {
        "decision": "allow",
        "updated_input": {**tool_input, "command": gated_command(command, job)},
        "context": (
            f"[noc-guard:heavy-run] REWROTE this heavy {kind} run to go through the hardware gate "
            f"(--job {job}) as one `bash -c` job. HEAVY tests run on GitHub, the laptop only small and fast: a heavy "
            "pytest/vitest/npm-test run goes to a GitHub runner at the PUSHED sha, so commit + push your branch first "
            "and run ONE test command per call (`[cd DIR &&] [VAR=v] <test cmd> [2>&1] [| tail/grep]` - filters run "
            "here, the exit code is the test's); a dirty/unpushed tree or a multi-command script is REFUSED (exit 75, "
            "fix named), never run locally. Small (<= 5 named test files, -k/-t narrowed) and write runs (goldens) "
            "stay local; NOCTUS_TEST_BACKEND=local is a logged override. Non-test commands wait up to "
            f"{GATE_WAIT_S}s for the local slot. A `cd` inside the command no longer persists in the session shell. "
            "Self-gating tools need no wrapper. "
            f"{KB_POINTER}"
        ),
    }


def _msg(kind: str, words: list[str], command: str, why: str | None) -> str:
    if kind == "whisper":
        wrapped = f"{GATE} --job whisper:local -- {shlex.join(words)}"
        return (
            "local Whisper transcription refused: transcription runs on the SERVER. Use "
            "noctus.transcription.transcribe (or .batch) with segmentos=true for timestamps. "
            "Local is a fallback ONLY when the server FAILED (error status, nao_configurado, "
            "network errors after retries, service down). Slow or queued is not failed. "
            f"After a real server failure, run it through the gate:\n  {wrapped}\n"
            "and record the server error in the report's method section. "
            "Owner rule 2026-11-07. KB § PATTERNS/common/instagram-content-analysis.md §2"
        )
    job = _suggest_job(kind, words, command)
    wrapped = f"{GATE} --job {job} -- {shlex.join(words)}"
    return (
        "heavy test/build run outside the machine-wide hardware gate"
        + (f" ({why})" if why else "")
        + f". Run it through the gate instead:\n  {wrapped}\n"
        "Self-gating tools (task_branch integrate, gate_sweep, predeploy_check) need no wrapper. "
        f"Genuinely cannot gate? Prefix `{ESCAPE_ENV}=<non-empty reason>` (recorded). "
        f"Why: ungated parallel suites swapped the 8 GB machine (2026-11-04). {KB_POINTER}"
    )
