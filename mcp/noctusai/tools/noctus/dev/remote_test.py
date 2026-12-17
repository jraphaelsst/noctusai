"""remote_test: a heavy TEST run goes to a GitHub Actions runner by construction; the laptop runs only small and fast.

WHY (2026-11-16, owner's top priority; hardened 2026-12-16 "o que for pesado no GitHub, local so rapido e pequeno"):
the laptop's single heavy slot is shared by ~10 Claude sessions, so runs wait hours, swap fills up and the harness kills
runs for low memory. `hw_admission.py run` (the one entry every heavy command goes through: engineers by brief, bare
commands by the `heavy_run_guard` rewrite) asks `try_remote` first.

CONTRACT (same as a local run): the caller sees streamed progress on stderr, the test output, and the EXACT exit code
of the TEST command. Unmeasurable is never a pass: a remote run that did not complete exits 75 (EX_TEMPFAIL), the same
code "not admitted" and "refused" use.

THE SHAPE THAT GOES REMOTE (`read_shape`): `[cd DIR &&|;] [VAR=v | export VAR=v | source .../activate]... [VAR=value]
[timeout N | env -u X | nice ...] <pytest | python -m pytest | vitest | npx vitest | npm test> [args] [2>&1] [> file]
[| tail | grep | head | ... ]`. Variables the script itself assigns, $PWD and ~ are expanded; the test command runs at
the PUSHED head sha via `.github/workflows/remote-test.yml`; redirects and filters run HERE on the remote output; the
exit code stays the test's. Env assignments: an explicit allowlist is forwarded (`test_env` input; PYTHONPATH rewritten
relative to the repo root, NOC_*/NOCTUS_*, CI-safe flags), PATH/VIRTUAL_ENV are dropped (the runner has its own),
anything else is named. The allowlist (`validate_argv`/`validate_env`) is enforced here AND on the runner.

THE DECISION (`classify`, one `test_backend` telemetry row each): local-override (`--local` /
`NOCTUS_TEST_BACKEND=local`, also inline in the command) · local-nested (inherits a slot) · local-write (an env/flag
that regenerates goldens or snapshots: the files must land in THIS tree) · local-small (<= SMALL_MAX_FILES named test
files, a -k/-t narrowed run over explicit targets, or a recorded p90 < 60 s for the same command) · remote · refused.
A HEAVY run is never run on the laptop by surprise: a compound/unparseable command, uncommitted changes, an unpushed
HEAD, a detached HEAD, missing `gh` or workflow REFUSE with exit 75 and name the fix (commit + push; one test command
per call). Decided 2026-12-16: refuse, never auto-push (a push runs the pre-push keepers, which the agent must see).

RUN ATTRIBUTION (2026-12-12): two runs dispatched ~1s apart on one branch+sha are indistinguishable by branch/sha/
"newest", and both callers once reported the SAME run (one suite's verdict for another's). Every dispatch carries a
fresh `nonce` input that the workflow renders into its `run-name`; the client judges ONLY the run whose
`display_title` carries its nonce. Dispatched but not identifiable = UNMEASURED (75), never a borrowed verdict.

BRANCH RESOLUTION: the dispatched ref is the REMOTE branch that holds HEAD - the configured upstream (`@{u}` on
origin) when its tip is HEAD, else the same-named branch, else any origin branch whose tip is HEAD (a harness
worktree's local `worktree-agent-xxxx` is pushed as `feat/<slug>`).

SEAMS, nothing patched: GitHub is `ci_verdict.RealGithubClient` (shells `gh`; tests put a real recorder `gh` on PATH);
the clock/sleep/output are parameters.

KB: PATTERNS/devops/hardware-admission-budget.md (remote-by-default) · PATTERNS/devops/merge-queue.md.
"""
from __future__ import annotations

import hashlib
import importlib
import importlib.util
import os
import re
import shlex
import subprocess
import sys
import tempfile
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

WORKFLOW = "remote-test.yml"
ENV_BACKEND = "NOCTUS_TEST_BACKEND"
ENV_TIMEOUT = "NOCTUS_REMOTE_TEST_TIMEOUT_S"
DEFAULT_TIMEOUT_S = 3600.0
MARKER = "NOC-REMOTE-TEST-EXIT="
STEP_NAME = "Run test command"
EX_TEMPFAIL = 75
NOT_A_TEST = "not a test run"
MODES = ("auto", "remote", "local")
_BAD_CHARS = re.compile(r"[\x00-\x1f\x7f]")
_WORKDIR_OK = re.compile(r"^[A-Za-z0-9_./-]*$")
_OPS = {"&&", "||", ";", "|", "&", "(", ")", "|&", ";;"}
_SHELLS = {"bash", "sh", "zsh"}
_TEST_KINDS = {"pytest", "vitest"}  # heavy_run_guard._heavy_kind results that are TEST runs (not build/playwright/whisper)


def _sibling(name: str):
    """Load a sibling module (works as a package member and when this file is run by path on a CI runner)."""
    if __package__:  # a package member: the SAME module object its importers hold (one CiVerdictError class)
        return importlib.import_module(f"{__package__}.{name}")
    mod = sys.modules.get(f"noc_{name}")
    if mod is not None:
        return mod
    path = Path(__file__).resolve().parent / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"noc_{name}", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


# ── the allowlist (shared by the client and the workflow) ──────────────────────────────────────────────────────────


def validate_argv(argv: list[str]) -> str | None:
    """None when `argv` is an allowed test runner invocation, else the refusal reason."""
    if not argv:
        return "empty command"
    if any(_BAD_CHARS.search(a) for a in argv):
        return "control characters in an argument"
    cmd, rest = argv[0], argv[1:]
    if cmd in {"pytest", "py.test", "vitest"}:
        return None
    if cmd in {"python", "python3"}:
        return None if rest[:2] == ["-m", "pytest"] else "python is allowed only as `python -m pytest`"
    if cmd == "npx":
        return None if rest[:1] == ["vitest"] else "npx is allowed only as `npx vitest`"
    if cmd == "npm":
        return None if rest[:1] == ["test"] or rest[:2] == ["run", "test"] else "npm is allowed only as `npm test` / `npm run test`"
    return f"{cmd!r} is not an allowed test runner (pytest, python -m pytest, vitest, npx vitest, npm test)"


def validate_workdir(workdir: str) -> str | None:
    if workdir.startswith("/") or ".." in Path(workdir).parts or not _WORKDIR_OK.match(workdir):
        return f"workdir {workdir!r} must be a plain relative path inside the repository"
    return None


def validate_env(env: dict[str, str]) -> str | None:
    """None when every forwarded assignment is allowed (the client's allowlist, re-checked on the runner)."""
    for k, v in env.items():
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", k) or k in ENV_DROPPED:
            return f"env {k!r} is not forwardable"
        if _SECRETISH.search(k):
            return f"env {k!r} looks like a secret"
        if k not in ENV_FORWARD and not k.startswith(ENV_FORWARD_PREFIXES):
            return f"env {k!r} is not on the forward allowlist"
        if _BAD_CHARS.search(v):
            return f"env {k!r} carries control characters"
        if k == "PYTHONPATH" and any(e.startswith("/") or ".." in Path(e).parts for e in v.split(os.pathsep) if e):
            return "PYTHONPATH entries must be relative to the repository root"
    return None


def runner_kind(argv: list[str]) -> str:
    """`node` for vitest/npx/npm runs, else `python` (which toolchain the runner sets up)."""
    return "node" if argv[0] in {"vitest", "npx", "npm"} else "python"


# ── reading the command ────────────────────────────────────────────────────────────────────────────────────────────
#
# The shape that can go remote (2026-12-16, measured: 1381 of 2028 fallbacks in 30 days were "compound", nearly all
# a trailing `2>&1 | tail -N` / `| grep` or a `W=... && PYTHONPATH=$W/... pytest` prelude):
#
#   [prelude &&|;]... [VAR=value ...] [timeout N|env -u X|nice ...] <ONE test command> [2>&1] [> file] [| filter ...]
#
# prelude = `cd DIR`, shell variable assignments, `export VAR=value`, `source .../activate`, `set -flags`.
# filter  = tail / head / grep / cut / sort / uniq / wc / cat / tee / tr / sed (without -i): stdin -> stdout only.
# The test command goes remote; the redirects and filters are applied HERE to the remote output, and the exit code is
# the TEST's, never the filter's (verdict-channel integrity).

_FILTERS = {"tail", "head", "grep", "egrep", "fgrep", "cut", "sort", "uniq", "wc", "cat", "tee", "tr", "sed"}
_REDIR = re.compile(r"(\d)?(>>|>&|&>|>)")
_REDIR_NAMES = {">": "gt", ">>": "gtgt", ">&": "gtamp", "&>": "ampgt"}
_REDIR_MARK = re.compile(r"^NOCREDIR_(\w)_(gt|gtgt|gtamp|ampgt)$")
_ASSIGN = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)=(.*)$", re.S)
_VAR = re.compile(r"\$(?:\{([A-Za-z_][A-Za-z0-9_]*)\}|([A-Za-z_][A-Za-z0-9_]*))")

# Env assignments: an EXPLICIT allowlist is forwarded to the runner; a few local-toolchain names are dropped (the
# runner has its own); a name that means "write files back" makes the run a WRITE run (kept local, classified);
# anything else declines, named.
ENV_FORWARD = {"PYTHONPATH", "PYTHONHASHSEED", "PYTHONDONTWRITEBYTECODE", "PYTHONUNBUFFERED", "PYTHONWARNINGS",
               "PYTEST_ADDOPTS", "TZ", "LANG", "LC_ALL", "CI", "NO_COLOR", "FORCE_COLOR"}
ENV_FORWARD_PREFIXES = ("NOC_", "NOCTUS_")
ENV_DROPPED = {"PATH", "VIRTUAL_ENV", "HOME", "CLAUDE_CODE_SESSION_ID", "NOC_HW_UNGATED_OK", ENV_BACKEND}
_SECRETISH = re.compile(r"TOKEN|SECRET|PASSWORD|PASSWD|API_KEY|PRIVATE|CREDENTIAL", re.I)
_WRITE_ENV = re.compile(r"UPDATE|REGEN|GOLDEN|SNAPSHOT|RECORD|BLESS", re.I)
_WRITE_FLAGS = {"-u", "--update", "--snapshot-update", "--force-regen", "--update-goldens", "--update-snapshots"}

# "Small and fast" (may run on the laptop without asking). Evidence, ~/.noctus/hw-runs (2445 pytest summaries,
# 2026-11-16..12-16): <60 tests p90 = 29 s; 60-150 tests p90 = 62 s; 400+ tests p50 = 137 s. A test file holds
# ~10-30 tests, so <= SMALL_MAX_FILES named files lands at or under the 60 s line; a directory or a bare run does not.
SMALL_MAX_FILES = 5
SMALL_P90_S = 60.0
SMALL_MIN_SAMPLES = 3
_PYTEST_VALUED = {"-k", "-m", "-p", "-n", "-c", "-o", "-W", "-r", "--rootdir", "--deselect", "--ignore", "--ignore-glob",
                  "--tb", "--maxfail", "--durations", "--confcutdir", "--basetemp", "--junitxml", "--junit-xml", "--cov",
                  "--log-level", "--import-mode", "--dist", "--numprocesses", "--timeout", "--color"}
_VITEST_VALUED = {"-t", "--testNamePattern", "--project", "--config", "-c", "--reporter", "--pool", "--root", "-r",
                  "--dir", "--shard", "--maxWorkers", "--minWorkers", "--environment", "--outputFile"}
_JS_TEST_FILE = re.compile(r"\.(test|spec)\.[cm]?[jt]sx?$|/__tests__/.+\.[cm]?[jt]sx?$")


def _normalize(script: str) -> str:
    """Quote-aware pre-pass: unquoted newlines become `;`, comments go, and a redirection operator at a word start
    (`2>&1`, `>out`, `>>out`, `&>out`) becomes one marker word, so shlex keeps the fd digit attached to it."""
    out: list[str] = []
    i, n, quote = 0, len(script), ""
    while i < n:
        c = script[i]
        if quote:
            out.append(c)
            if quote == '"' and c == "\\" and i + 1 < n:
                out.append(script[i + 1])
                i += 2
                continue
            if c == quote:
                quote = ""
            i += 1
            continue
        if c == "\\" and i + 1 < n:
            out.append(script[i:i + 2])
            i += 2
            continue
        if c in "'\"":
            quote = c
            out.append(c)
            i += 1
            continue
        if c == "\n":
            out.append(" ; ")
            i += 1
            continue
        start = i == 0 or script[i - 1].isspace() or script[i - 1] in ";&|("
        if c == "#" and start:
            j = script.find("\n", i)
            i = n if j < 0 else j
            continue
        m = _REDIR.match(script, i) if start and c in "0123456789>&" else None
        if m and not (c == "&" and m.group(2) != "&>"):
            out.append(f" NOCREDIR_{m.group(1) or 'x'}_{_REDIR_NAMES[m.group(2)]} ")
            i = m.end()
            continue
        out.append(c)
        i += 1
    return "".join(out)


class _Unknown(ValueError):
    pass


def _expand(word: str, var: dict[str, str]) -> str:
    """$NAME / ${NAME} from the script's own assignments, $PWD and $HOME; a leading `~`. Unknown => _Unknown."""
    if word.startswith("~") and (len(word) == 1 or word[1] == "/"):
        word = os.path.expanduser("~") + word[1:]

    def sub(m: re.Match[str]) -> str:
        name = m.group(1) or m.group(2)
        if name not in var:
            raise _Unknown(f"${name}")
        return var[name]
    if "`" in word or "$(" in word:
        raise _Unknown("command substitution")
    return _VAR.sub(sub, word)


@dataclass
class Shape:
    words: list[str]  # the test command, prefix stripped, expanded
    env: dict[str, str]  # inline + exported assignments that reach the test process
    target: str  # the directory the test command runs in
    filters: list[list[str]]  # pipeline stages after the test command (run locally on the remote output)
    out_file: str | None = None  # `> file` / `>> file` on the test or the last stage
    append: bool = False


def _split_redirects(seg: list[str]) -> tuple[list[str], list[tuple[str, str, str]]]:
    words: list[str] = []
    redirs: list[tuple[str, str, str]] = []
    i = 0
    while i < len(seg):
        m = _REDIR_MARK.match(seg[i])
        if m:
            redirs.append((m.group(1), m.group(2), seg[i + 1] if i + 1 < len(seg) else ""))
            i += 2
            continue
        words.append(seg[i])
        i += 1
    return words, redirs


def _stdout_file(redirs: list[tuple[str, str, str]]) -> tuple[str | None, bool, str | None]:
    """(file, append, refusal) for the stdout part of a redirect list; stderr redirects are merged remotely anyway."""
    path, append = None, False
    for fd, op, tgt in redirs:
        if op == "gtamp":  # 2>&1 / >&2: the remote output is already one merged stream
            continue
        if not tgt:
            return None, False, "a redirection without a target"
        if fd == "2":  # 2>/dev/null, 2>err.log: stderr is merged into the one remote stream
            continue
        path, append = tgt, op == "gtgt"
    return path, append, None


def read_shape(argv: list[str], cwd: str) -> Shape | str:
    """The one test command (+ its prelude, env, redirects, filters) in `argv`, or why the command is not that shape."""
    hrg = _sibling("heavy_run_guard")
    if len(argv) >= 3 and os.path.basename(argv[0]) in _SHELLS and argv[1] == "-c":
        script = argv[2]
        if "<<" in script:
            return "a heredoc in the command"
        try:
            toks = _tokens(_normalize(script))
        except ValueError as exc:
            return f"unparseable command ({exc})"
    else:
        toks = list(argv)
    segs: list[list[str]] = [[]]
    seps: list[str] = []
    for t in toks:
        if t in _OPS:
            seps.append(t)
            segs.append([])
        else:
            segs[-1].append(t)
    while len(segs) > 1 and not segs[-1] and seps[-1] == ";":
        segs.pop()
        seps.pop()
    cwd = os.path.abspath(cwd)
    var = {"PWD": cwd, "HOME": os.path.expanduser("~")}
    exported: dict[str, str] = {}
    target = cwd
    try:
        for idx, seg in enumerate(segs):
            words, redirs = _split_redirects(seg)
            stripped, env = hrg._strip_prefix(words)
            kind = hrg._heavy_kind(stripped)
            if kind is None:  # prelude
                if idx > 0 and seps[idx - 1] not in {"&&", ";"}:
                    return f"`{seps[idx - 1]}` before the test command"
                if redirs:
                    return "a redirection before the test command"
                if not words:
                    continue
                head = words[0]
                if head == "cd" and len(words) == 2:
                    d = _expand(words[1], var)
                    target = os.path.normpath(d if os.path.isabs(d) else os.path.join(target, d))
                    var["PWD"] = target
                elif all(_ASSIGN.match(w) for w in words):
                    for w in words:
                        k, v = _ASSIGN.match(w).groups()  # type: ignore[union-attr]
                        var[k] = _expand(v, var)
                elif head == "export" and all(_ASSIGN.match(w) for w in words[1:]):
                    for w in words[1:]:
                        k, v = _ASSIGN.match(w).groups()  # type: ignore[union-attr]
                        var[k] = exported[k] = _expand(v, var)
                elif head in {"source", "."} and len(words) == 2 and os.path.basename(words[1]) == "activate":
                    pass  # a local venv: the runner sets up its own toolchain
                elif head == "set" and all(w.startswith(("-", "+")) or w == "pipefail" for w in words[1:]):
                    pass
                else:
                    return f"`{head}` runs before the test command (only cd / VAR=value / export / source activate)"
                continue
            if idx > 0 and seps[idx - 1] not in {"&&", ";"}:
                return f"`{seps[idx - 1]}` before the test command"
            if any(a in hrg._BENIGN for a in stripped[1:]):
                return "nothing heavy runs (--collect-only/--help/--version)"
            test_env = {**exported, **{k: _expand(v, var) for k, v in env.items()}}
            test_words = [_expand(w, var) for w in stripped]
            out_file, append, bad = _stdout_file(redirs)
            if bad:
                return bad
            filters: list[list[str]] = []
            for j in range(idx + 1, len(segs)):
                sep = seps[j - 1]
                if sep not in {"|", "|&"}:
                    return f"`{sep}` after the test command (one test command per call)"
                fwords, fredirs = _split_redirects(segs[j])
                if not fwords or os.path.basename(fwords[0]) not in _FILTERS:
                    return f"`{fwords[0] if fwords else sep}` after the pipe is not an output filter ({', '.join(sorted(_FILTERS))})"
                if os.path.basename(fwords[0]) == "sed" and any(w.startswith("-i") or w == "--in-place" for w in fwords):
                    return "`sed -i` after the pipe is not an output filter"
                if out_file:
                    return "a `> file` in the middle of a pipeline"
                f_out, f_append, bad = _stdout_file(fredirs)
                if bad:
                    return bad
                if f_out:
                    if j != len(segs) - 1:
                        return "a `> file` in the middle of a pipeline"
                    out_file, append = f_out, f_append
                filters.append(fwords)
            if out_file and not os.path.isabs(out_file):
                out_file = os.path.join(target, _expand(out_file, var))
            return Shape(words=test_words, env=test_env, target=target, filters=filters, out_file=out_file,
                         append=append)
    except _Unknown as exc:
        return f"{exc} cannot be resolved without a shell"
    except IndexError:
        return "unparseable command"
    return f"{NOT_A_TEST} (no test command found)"


# ── classification: write / small / heavy ──────────────────────────────────────────────────────────────────────────


def write_reason(words: list[str], env: dict[str, str]) -> str | None:
    """Why this run WRITES files back (goldens / snapshots regenerated), else None. A write run stays local."""
    names = sorted(k for k in env if k not in ENV_FORWARD and _WRITE_ENV.search(k) and env[k] not in {"", "0", "false"})
    if names:
        return f"env {names} regenerates files in the tree"
    flags = sorted(set(words[1:]) & _WRITE_FLAGS)
    return f"flag {flags} regenerates files in the tree" if flags else None


def _positional(args: list[str], valued: set[str]) -> tuple[list[str], dict[str, str]]:
    pos: list[str] = []
    opts: dict[str, str] = {}
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--":
            pos.extend(args[i + 1:])
            break
        if a.startswith("-"):
            name, eq, val = a.partition("=")
            if not eq and name in valued and i + 1 < len(args):
                val = args[i + 1]
                i += 1
            opts[name] = val
        else:
            pos.append(a)
        i += 1
    return pos, opts


def test_args(words: list[str]) -> tuple[str, list[str]]:
    """('pytest'|'vitest', the runner's own args) for a test command (prefix already stripped)."""
    cmd = os.path.basename(words[0])
    if cmd in {"pytest", "py.test"}:
        return "pytest", words[1:]
    if re.fullmatch(r"python[\d.]*", cmd):
        i = words.index("pytest") if "pytest" in words else len(words)
        return "pytest", words[i + 1:]
    if cmd == "vitest":
        return "vitest", words[1:]
    if cmd in {"npx", "pnpx", "bunx"}:
        return "vitest", words[2:] if words[1:2] == ["vitest"] else words[1:]
    rest = words[1:]  # npm/pnpm/yarn [run] test[:x] [-- args]
    return "vitest", rest[rest.index("--") + 1:] if "--" in rest else []


def small_reason(words: list[str]) -> str | None:
    """Why this test command is SMALL by its shape (named test files <= SMALL_MAX_FILES, or a -k/-t narrowed run over
    explicit targets), else None. A directory, a bare run or an xdist fan-out is never small by shape."""
    runner, args = test_args(words)
    if runner == "pytest":
        pos, opts = _positional(args, _PYTEST_VALUED)
        workers = opts.get("-n") or opts.get("--numprocesses")
        if workers and workers not in {"0", "1"}:
            return None
        if not pos or len(pos) > SMALL_MAX_FILES:
            return None
        files = [p for p in pos if p.split("::")[0].endswith(".py") or "::" in p]
        if len(files) == len(pos):
            return f"{len(files)} named test file(s)"
        return f"-k narrowed over {len(pos)} target(s)" if "-k" in opts else None
    if args[:1] in (["run"], ["watch"]):
        args = args[1:]
    pos, opts = _positional(args, _VITEST_VALUED)
    if not pos or len(pos) > SMALL_MAX_FILES:
        return None
    if all(_JS_TEST_FILE.search(p) for p in pos):
        return f"{len(pos)} named test file(s)"
    return f"-t narrowed over {len(pos)} filter(s)" if ("-t" in opts or "--testNamePattern" in opts) else None


def cmd_key(workdir: str, argv: list[str]) -> str:
    """The identity a recorded duration is filed under (same command, same directory)."""
    return hashlib.sha1(f"{workdir or '.'}\0{shlex.join(argv)}".encode()).hexdigest()[:16]


def p90(samples: list[float]) -> float | None:
    if len(samples) < SMALL_MIN_SAMPLES:
        return None
    s = sorted(samples)
    return s[min(len(s) - 1, int(round(0.9 * (len(s) - 1))))]


# ── turning a test command into a remote plan ──────────────────────────────────────────────────────────────────────


@dataclass
class Plan:
    argv: list[str]
    workdir: str  # relative to the repository root
    top: str
    env: dict[str, str] = field(default_factory=dict)  # forwarded to the runner (PYTHONPATH relative to the root)
    dropped_env: list[str] = field(default_factory=list)
    shape: Shape | None = None

    @property
    def key(self) -> str:
        return cmd_key(self.workdir, self.argv)

    @property
    def env_input(self) -> str:
        return " ".join(shlex.quote(f"{k}={v}") for k, v in sorted(self.env.items()))


def _git(cwd: str, *args: str) -> tuple[int, str]:
    try:
        r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, timeout=60, check=False)  # noqa: S603
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 127, str(exc)
    return r.returncode, r.stdout.strip()


def _tokens(script: str) -> list[str]:
    lex = shlex.shlex(script, posix=True, punctuation_chars=True)
    lex.whitespace_split = True
    lex.commenters = ""
    return list(lex)


def _forward_env(env: dict[str, str], here: str, top_real: str) -> tuple[dict[str, str], list[str]] | str:
    """(forwarded, dropped) or why an assignment cannot be forwarded. PYTHONPATH entries become repo-root-relative."""
    fwd: dict[str, str] = {}
    dropped: list[str] = []
    for k, v in sorted(env.items()):
        if k in ENV_DROPPED:
            dropped.append(k)
            continue
        if _SECRETISH.search(k):
            return f"env {k} looks like a secret; secrets never reach a runner"
        if k not in ENV_FORWARD and not k.startswith(ENV_FORWARD_PREFIXES):
            return f"env {k} is not on the forward allowlist ({', '.join(sorted(ENV_FORWARD))}, NOC_*, NOCTUS_*)"
        if _BAD_CHARS.search(v):
            return f"env {k} carries control characters"
        if k == "PYTHONPATH":
            parts: list[str] = []
            for entry in v.split(os.pathsep):
                if not entry:
                    continue
                ap = os.path.realpath(entry if os.path.isabs(entry) else os.path.join(here, entry))
                if not (ap == top_real or ap.startswith(top_real + os.sep)):
                    return f"PYTHONPATH entry {entry!r} is outside the repository"
                rel = os.path.relpath(ap, top_real)
                parts.append("." if rel == "." else rel)
            v = os.pathsep.join(parts)
        fwd[k] = v
    return fwd, dropped


def plan_from_shape(shape: Shape) -> Plan | str:
    rc, top = _git(shape.target, "rev-parse", "--show-toplevel")
    if rc != 0 or not top:
        return f"{shape.target} is not inside a git repository"
    top_real, here = os.path.realpath(top), os.path.realpath(shape.target)
    workdir = os.path.relpath(here, top_real)
    workdir = "" if workdir == "." else workdir
    if workdir.startswith(".."):
        return "the working directory is outside the repository"
    words = shape.words
    base = os.path.basename(words[0])
    norm = ["python" if re.fullmatch(r"python[\d.]*", base) else base, *words[1:]]
    out: list[str] = [norm[0]]
    for a in norm[1:]:
        if os.path.isabs(a):  # a path under the worktree is the same file on the runner, relative to the workdir
            ar = os.path.realpath(a)
            if not (ar == top_real or ar.startswith(top_real + os.sep)):
                return f"argument {a!r} is an absolute path outside the repository"
            a = os.path.relpath(ar, here)
        out.append(a)
    fwd = _forward_env(shape.env, here, top_real)
    if isinstance(fwd, str):
        return fwd
    bad = validate_argv(out) or validate_workdir(workdir) or validate_env(fwd[0])
    return bad if bad else Plan(argv=out, workdir=workdir, top=top, env=fwd[0], dropped_env=fwd[1], shape=shape)


def plan_from_argv(argv: list[str], cwd: str) -> Plan | str:
    """A `Plan`, or the reason this command cannot go remote (always a sentence for the refusal line)."""
    shape = read_shape(argv, cwd)
    if isinstance(shape, str):
        return shape
    kind = _sibling("heavy_run_guard")._heavy_kind(shape.words)
    if kind not in _TEST_KINDS:
        return f"{NOT_A_TEST} (classified {kind!r}); only pytest/vitest/npm test go remote"
    return plan_from_shape(shape)


# ── log parsing ────────────────────────────────────────────────────────────────────────────────────────────────────

_LOG_LINE = re.compile(r"^(?P<job>[^\t]*)\t(?P<step>[^\t]*)\t(?:﻿)?\d{4}-\d\d-\d\dT[\d:.]+Z ?(?P<text>.*)$")


def parse_log(text: str) -> tuple[int | None, list[str]]:
    """(exit code the test command printed, that step's output lines) from `gh run view --log` text."""
    lines: list[str] = []
    code: int | None = None
    for raw in text.splitlines():
        m = _LOG_LINE.match(raw)
        if not m or m.group("step").strip() != STEP_NAME:
            continue
        body = m.group("text")
        if body.startswith(MARKER):
            tail = body[len(MARKER):].strip()
            code = int(tail) if tail.lstrip("-").isdigit() else code
        else:
            lines.append(body)
    return code, lines


def summarize(lines: list[str], tail: int = 15, failed_cap: int = 60) -> list[str]:
    """The pytest/vitest summary: from `short test summary info` when present (capped), else the last `tail` lines."""
    for i, ln in enumerate(lines):
        if "short test summary info" in ln:
            return lines[i:i + failed_cap]
    return lines[-tail:]


def step_seconds(text: str) -> float | None:
    """Wall seconds of the test step itself (first to last timestamp of its log lines): the duration a later
    `small` decision is measured against, without the runner's queue and setup time."""
    stamps: list[float] = []
    for raw in text.splitlines():
        parts = raw.split("\t", 2)
        if len(parts) < 3 or parts[1].strip() != STEP_NAME:
            continue
        m = re.match(r"(?:﻿)?(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?)Z", parts[2])
        if m:
            try:
                stamps.append(datetime.fromisoformat(m.group(1)).replace(tzinfo=timezone.utc).timestamp())
            except ValueError:
                continue
    return round(max(stamps) - min(stamps), 1) if len(stamps) >= 2 else None


def emit_output(lines: list[str], shape: Shape | None, out: Any = None, err: Any = None) -> None:
    """Show the remote output the way the caller's command asked: through its filters (`| tail -8`, `| grep x`) and
    into its `> file`, run HERE on the remote lines. The filters' exit codes are ignored: the verdict is the test's."""
    out = out if out is not None else sys.stdout
    err = err if err is not None else sys.stderr
    if shape is None or (not shape.filters and not shape.out_file):
        for ln in summarize(lines):
            print(ln, file=out, flush=True)
        return
    data = "".join(ln + "\n" for ln in lines).encode()
    sink = None
    try:
        if shape.out_file:
            sink = open(shape.out_file, "ab" if shape.append else "wb")  # noqa: SIM115 - closed below
        if not shape.filters:
            assert sink is not None
            sink.write(data)
            return
        src = tempfile.TemporaryFile()
        src.write(data)
        src.seek(0)
        procs: list[subprocess.Popen[bytes]] = []
        stdin: Any = src
        for i, stage in enumerate(shape.filters):
            last = i == len(shape.filters) - 1
            p = subprocess.Popen(stage, stdin=stdin, cwd=shape.target,  # noqa: S603 - argv list, no shell
                                 stdout=(sink if (last and sink) else subprocess.PIPE))
            if stdin is not src and stdin is not None:
                stdin.close()
            stdin = p.stdout
            procs.append(p)
        if procs[-1].stdout is not None:
            out.write(procs[-1].stdout.read().decode(errors="replace"))
            out.flush()
        for p in procs:
            p.wait()
        src.close()
    except OSError as exc:
        print(f"REMOTE-TEST: could not apply the output filter ({exc}); the unfiltered summary follows", file=err)
        for ln in summarize(lines):
            print(ln, file=out, flush=True)
    finally:
        if sink is not None:
            sink.close()


# ── the run ────────────────────────────────────────────────────────────────────────────────────────────────────────


def new_nonce() -> str:
    """The correlation id one dispatch carries into its run-name (unique per call, safe in a title)."""
    return f"rt-{uuid.uuid4().hex[:16]}"


def _own_run(runs: list[dict[str, Any]], nonce: str, head: str) -> dict[str, Any] | None:
    """The run carrying `nonce` in its title at `head`; never "the newest run for the sha"."""
    tag = f"[{nonce}]"
    for r in runs:
        if tag in str(r.get("display_title") or r.get("name") or "") and r.get("head_sha") == head:
            return r
    return None


def resolve_remote_branch(top: str, local: str, head: str, client: Any) -> tuple[str | None, str]:
    """(origin branch whose tip is `head`, how it was found) - else (None, what was checked)."""
    tried: list[str] = []
    up = ""
    rc, remote = _git(top, "config", "--get", f"branch.{local}.remote")
    rc2, merge = _git(top, "config", "--get", f"branch.{local}.merge")
    if rc == 0 and rc2 == 0 and remote == "origin" and merge.startswith("refs/heads/"):
        up = merge[len("refs/heads/"):]
        tip = client.remote_tip(up)
        if tip == head:
            return up, "upstream"
        tried.append(f"upstream origin/{up} is at {str(tip)[:9]}")
    if local != up:
        tip = client.remote_tip(local)
        if tip == head:
            return local, "same name"
        tried.append(f"origin/{local} is at {str(tip)[:9]}")
    rc, out = _git(top, "ls-remote", "--heads", "origin")
    if rc == 0:
        at_head = sorted(ref[len("refs/heads/"):] for sha, _t, ref in
                         (ln.partition("\t") for ln in out.splitlines()) if sha == head and ref.startswith("refs/heads/"))
        if at_head:
            return at_head[0], "tip match"
        tried.append("no origin branch has its tip there")
    else:
        tried.append("cannot list origin's branches")
    return None, "; ".join(tried)


def _dispatch_refused_reason(exc: Exception) -> str:
    text = str(exc)
    if "Unexpected inputs" in text:
        which = "the nonce input (run attribution)" if "nonce" in text else "an input this dispatch sends (test_env)"
        return (f"the branch's remote-test.yml predates {which}: rebase onto origin/dev so the run can be "
                f"dispatched ({text[-160:]})")
    return f"GitHub unavailable: {text}"


def resolve_mode(flag: str | None = None) -> str:
    raw = (flag or os.environ.get(ENV_BACKEND) or "auto").strip().lower()
    if raw not in MODES:
        sys.stderr.write(f"REMOTE-TEST: {ENV_BACKEND}={raw!r} is not one of {MODES}; using auto\n")
        return "auto"
    return raw


_INLINE_BACKEND = re.compile(rf"(?:^|[\s;&|(]){ENV_BACKEND}=['\"]?([A-Za-z]+)")


def inline_mode(argv: list[str]) -> str | None:
    """`NOCTUS_TEST_BACKEND=<mode>` written INTO the command: an explicit choice, honoured and logged."""
    text = argv[2] if len(argv) >= 3 and os.path.basename(argv[0]) in _SHELLS and argv[1] == "-c" else " ".join(argv)
    m = _INLINE_BACKEND.search(text)
    return m.group(1).lower() if m and m.group(1).lower() in MODES else None


def _timeout_s() -> float:
    try:
        return float(os.environ.get(ENV_TIMEOUT) or DEFAULT_TIMEOUT_S)
    except ValueError:
        return DEFAULT_TIMEOUT_S


@dataclass
class Decision:
    """Where a test command runs. decision: remote | local-small | local-write | local-override | local-nested |
    refused | not-a-test (the last one is local by design and logs no row)."""
    decision: str
    reason: str
    plan: Plan | None = None
    key: str | None = None


SHAPE_HINT = ("a heavy run goes to GitHub as ONE test command per call: "
              "[cd DIR &&] [VAR=value ...] <pytest | python -m pytest | vitest | npx vitest | npm test> [args] "
              "[2>&1] [> file] [| tail/grep/head ...]")


def classify(argv: list[str], cwd: str, mode: str,
             durations: Callable[[str], list[float]] | None = None) -> Decision:
    """The backend decision BEFORE any git/GitHub check (pure, testable): write and small runs stay local, a heavy run
    with the remote shape gets a plan, a heavy run without it is refused (never quietly run on the laptop)."""
    hrg = _sibling("heavy_run_guard")
    shape = read_shape(argv, cwd)
    if isinstance(shape, Shape):
        kind = hrg._heavy_kind(shape.words)
        if kind not in _TEST_KINDS:
            return Decision("not-a-test", f"classified {kind!r}")
        why_write = write_reason(shape.words, shape.env)
        if why_write:
            return Decision("local-write", why_write)
        plan = plan_from_shape(shape)
        key = plan.key if isinstance(plan, Plan) else None
        if mode != "remote":
            small = small_reason(shape.words)
            if small is None and key and durations:
                q = p90(durations(key))
                if q is not None and q < SMALL_P90_S:
                    small = f"recorded p90 {q:.0f}s < {SMALL_P90_S:.0f}s"
            if small:
                return Decision("local-small", small, key=key)
        if isinstance(plan, str):
            return Decision("refused", plan)
        return Decision("remote", "heavy", plan=plan, key=key)
    if shape.startswith(NOT_A_TEST):
        return Decision("not-a-test", shape)
    if shape.startswith("nothing heavy runs"):
        return Decision("not-a-test", shape)
    # Not the one-command shape: judge every test command the scanner finds (heredoc-aware, the guard's own reader).
    script = argv[2] if len(argv) >= 3 and os.path.basename(argv[0]) in _SHELLS and argv[1] == "-c" else shlex.join(argv)
    try:
        found = hrg.scan_command(script)
    except ValueError as exc:
        return Decision("refused", f"unparseable command ({exc}); {SHAPE_HINT}")
    tests = [(words, env) for kind, words, env in found if kind in _TEST_KINDS]
    if not tests:
        return Decision("not-a-test", shape)
    writes = [w for w in (write_reason(words, env) for words, env in tests) if w]
    if writes:
        return Decision("local-write", writes[0])
    smalls = [small_reason(words) for words, _env in tests]
    if mode != "remote" and all(smalls):
        return Decision("local-small", f"{len(tests)} small test command(s): {'; '.join(s for s in smalls if s)}")
    return Decision("refused", f"{shape}; {SHAPE_HINT}")


def try_remote(job: str, argv: list[str], *, cwd: str, mode: str | None = None, client: Any = None,
               log: Callable[[dict[str, Any]], None] | None = None, err: Any = None,
               sleep: Callable[[float], None] = time.sleep, clock: Callable[[], float] = time.monotonic,
               polls: int = 15, interval_s: float = 4.0, out: Any = None,
               durations: Callable[[str], list[float]] | None = None,
               info: dict[str, Any] | None = None) -> int | None:
    """Run a HEAVY test command on GitHub and return the test command's exit code; None = the caller runs it on the
    local slot, which happens only for a small, write, nested, not-a-test or explicitly-local run.

    Every decision logs ONE `test_backend` row (decision remote | local-small | local-write | local-override |
    local-nested | refused). A heavy run that cannot go remote is REFUSED (exit 75, nothing ran) with the fix named;
    there is no silent local fallback (owner directive 2026-12-16: heavy on GitHub, the laptop only small and fast)."""
    err = err if err is not None else sys.stderr
    log = log or (lambda _row: None)
    info = info if info is not None else {}
    mode = resolve_mode(mode)
    inline = inline_mode(argv)
    if inline and inline != "auto":
        mode = inline

    def say(msg: str) -> None:
        print(msg, file=err, flush=True)

    def decide(decision: str, reason: str, key: str | None = None, **extra: Any) -> None:
        info.update({"decision": decision, "cmd_key": key})
        log({"event": "test_backend", "decision": decision, "backend": "remote" if decision == "remote" else
             ("refused" if decision == "refused" else "local"), "job": job, "mode": mode, "reason": reason,
             "cmd_key": key, **extra})

    def refuse(reason: str, fix: str = "", key: str | None = None) -> int:
        decide("refused", reason, key)
        say(f"REMOTE-TEST REFUSED: {reason}. Nothing ran (exit {EX_TEMPFAIL})."
            + (f"\n  fix: {fix}" if fix else "")
            + f"\n  (a small run - at most {SMALL_MAX_FILES} named test files, or -k/-t narrowed - runs locally; "
              f"{ENV_BACKEND}=local forces the laptop slot and is logged)")
        return EX_TEMPFAIL

    if mode == "local":
        say(f"REMOTE-TEST: local backend requested ({ENV_BACKEND}=local / --local): running on the local slot (logged override)")
        decide("local-override", "local requested" + (" inline in the command" if inline == "local" else ""))
        return None
    if os.environ.get("NOCTUS_HW_SLOT_HELD"):
        decide("local-nested", "nested inside a run that already holds a local slot")
        return None
    d = classify(argv, cwd, mode, durations)
    if d.decision == "not-a-test":  # a build / playwright / any non-test command is local BY DESIGN: no noise, no row
        return None
    if d.decision in {"local-small", "local-write"}:
        say(f"REMOTE-TEST: {d.decision} ({d.reason}): running on the local slot")
        decide(d.decision, d.reason, d.key)
        return None
    if d.decision == "refused" or d.plan is None:
        return refuse(d.reason, "split it into one test command per call, or narrow it", d.key)
    plan = d.plan
    rc, local = _git(plan.top, "symbolic-ref", "--short", "-q", "HEAD")
    if rc != 0 or not local:
        return refuse("detached HEAD (a workflow runs a branch tip)",
                      f"git -C {plan.top} switch -c feat/<slug> && git -C {plan.top} push -u origin feat/<slug>", plan.key)
    rc, head = _git(plan.top, "rev-parse", "HEAD")
    rc2, dirty = _git(plan.top, "status", "--porcelain")
    if rc != 0 or rc2 != 0:
        return refuse("cannot read the git state", key=plan.key)
    push_to = local if not local.startswith("worktree-agent-") else "feat/<slug>"
    if dirty:
        return refuse("working tree has uncommitted changes: a heavy run tests the PUSHED sha on GitHub, so commit "
                      "and push first",
                      f"git -C {plan.top} add -A && git -C {plan.top} commit -m '<message>' && "
                      f"git -C {plan.top} push origin HEAD:refs/heads/{push_to}  # then re-run the same command",
                      plan.key)
    ci = _sibling("ci_verdict")
    try:
        client = client or ci.make_client(plan.top)
        branch, found = resolve_remote_branch(plan.top, local, head, client)
        if branch is None:
            return refuse(f"HEAD {head[:9]} is not pushed ({found})",
                          f"git -C {plan.top} push origin HEAD:refs/heads/{push_to}  # then re-run the same command",
                          plan.key)
        if not client.workflow_exists(WORKFLOW):
            return refuse(f"workflow {WORKFLOW} is missing on GitHub (it must exist on the default branch)",
                          key=plan.key)
        cmd = shlex.join(plan.argv)
        nonce = new_nonce()
        inputs = {"ref": branch, "sha": head, "workdir": plan.workdir or ".", "cmd": cmd, "nonce": nonce,
                  "key": hashlib.sha1(cmd.encode()).hexdigest()[:16]}
        if plan.env:  # sent only when there is env, so a branch whose workflow predates the input still dispatches
            inputs["test_env"] = plan.env_input
        try:
            client.dispatch_workflow(WORKFLOW, branch, inputs)
        except ci.CiVerdictError as exc:  # nothing was dispatched
            return refuse(_dispatch_refused_reason(exc), key=plan.key)
    except ci.CiVerdictError as exc:
        return refuse(f"GitHub unavailable: {exc}", "check `gh auth status`; retry", plan.key)
    decide("remote", "heavy", plan.key, nonce=nonce, env=sorted(plan.env), dropped_env=plan.dropped_env,
           filtered=bool(plan.shape and (plan.shape.filters or plan.shape.out_file)))
    row: dict[str, Any] = {"event": "remote_run", "backend": "remote", "job": job, "mode": mode, "nonce": nonce,
                           "sha": head, "branch": branch, "branch_from": found, "workdir": plan.workdir or ".", "cmd": cmd,
                           "cmd_key": plan.key}
    if plan.dropped_env:
        say(f"REMOTE-TEST: not forwarded (the runner sets up its own): {', '.join(plan.dropped_env)}")
    run: dict[str, Any] | None = None
    try:
        for i in range(polls):
            run = _own_run(client.runs_for_workflow(WORKFLOW, branch), nonce, head)
            if run or i == polls - 1:
                break
            sleep(interval_s)
    except ci.CiVerdictError as exc:
        log({**row, "outcome": {"exit_code": EX_TEMPFAIL, "conclusion": "gh_error", "error": str(exc)[:200]}})
        say(f"REMOTE-TEST UNMEASURED: dispatched {WORKFLOW} (nonce {nonce}) but lost GitHub while finding the run "
            f"({exc}). Exit {EX_TEMPFAIL}.")
        return EX_TEMPFAIL
    if run is None:  # a run was dispatched; another run on this sha is NOT ours, so there is no verdict to report
        log({**row, "outcome": {"exit_code": EX_TEMPFAIL, "conclusion": "unidentified"}})
        say(f"REMOTE-TEST UNMEASURED: dispatched {WORKFLOW} on {branch}@{head[:9]} but no run titled [{nonce}] appeared "
            f"after {polls} polls; another run on this sha is never borrowed. Exit {EX_TEMPFAIL}.")
        return EX_TEMPFAIL
    run_id, url = str(run["id"]), run.get("html_url") or str(run["id"])
    t0 = clock()
    say(f"REMOTE-TEST START job={job} backend=remote run={url} sha={head[:9]} workdir={plan.workdir or '.'} cmd={cmd}")
    row = {**row, "run_id": run_id, "run_url": url}
    try:
        seen: set[str] = set()  # `gh run watch` redraws the whole table each interval: print only lines not seen yet

        def progress(ln: str) -> None:
            if ln not in seen:
                seen.add(ln)
                say(f"REMOTE-TEST ... {ln}")

        finished = client.watch(run_id, progress, _timeout_s())
        if not finished:
            wall = round(clock() - t0, 1)
            log({**row, "wall_s": wall, "outcome": {"exit_code": EX_TEMPFAIL, "conclusion": "timeout"}})
            say(f"REMOTE-TEST UNMEASURED: still running after {wall}s: {url} (watch it: gh run watch {run_id}). Exit {EX_TEMPFAIL}.")
            return EX_TEMPFAIL
        final = client.run(run_id) or {}
        if final.get("display_title") is not None and f"[{nonce}]" not in str(final.get("display_title")):
            wall = round(clock() - t0, 1)  # verdict-channel integrity: the exit code must belong to THIS dispatch
            log({**row, "wall_s": wall, "outcome": {"exit_code": EX_TEMPFAIL, "conclusion": "unidentified"}})
            say(f"REMOTE-TEST UNMEASURED: run {run_id} is not titled [{nonce}]. Exit {EX_TEMPFAIL}.")
            return EX_TEMPFAIL
        if final.get("head_sha") != head:  # verdict-channel integrity: the exit code must belong to THIS head
            wall = round(clock() - t0, 1)
            log({**row, "wall_s": wall, "outcome": {"exit_code": EX_TEMPFAIL, "conclusion": "sha_mismatch"}})
            say(f"REMOTE-TEST UNMEASURED: run {run_id} judged {str(final.get('head_sha'))[:9]}, not local HEAD {head[:9]}. "
                f"Exit {EX_TEMPFAIL}.")
            return EX_TEMPFAIL
        log_text = client.run_log(run_id)
        code, lines = parse_log(log_text)
    except ci.CiVerdictError as exc:
        wall = round(clock() - t0, 1)
        log({**row, "wall_s": wall, "outcome": {"exit_code": EX_TEMPFAIL, "conclusion": "gh_error", "error": str(exc)[:200]}})
        say(f"REMOTE-TEST UNMEASURED: lost contact with GitHub ({exc}); the run may still finish: {url}. Exit {EX_TEMPFAIL}.")
        return EX_TEMPFAIL
    wall = round(clock() - t0, 1)
    conclusion = final.get("conclusion")
    emit_output(lines, plan.shape, out=out, err=err)
    if code is None:
        log({**row, "wall_s": wall, "outcome": {"exit_code": EX_TEMPFAIL, "conclusion": conclusion}})
        say(f"REMOTE-TEST UNMEASURED: run {conclusion} before the test command printed its exit code "
            f"(setup/validation failed, or cancelled): {url}. Exit {EX_TEMPFAIL}.")
        return EX_TEMPFAIL
    log({**row, "wall_s": wall, "test_s": step_seconds(log_text), "outcome": {"exit_code": code, "conclusion": conclusion}})
    say(f"HW-RUN DONE rc={code} elapsed={int(wall)}s backend=remote run={url} sha={head[:9]}")
    return code


# ── the runner side (stdlib only; `.github/workflows/remote-test.yml` calls these) ─────────────────────────────────


def _runner_inputs() -> tuple[list[str], str, dict[str, str] | str]:
    """(argv, workdir, env) from the workflow's inputs; env is the refusal reason when TEST_ENV is not allowed."""
    argv = shlex.split(os.environ.get("CMD", ""))
    env: dict[str, str] = {}
    try:
        for word in shlex.split(os.environ.get("TEST_ENV", "")):
            k, eq, v = word.partition("=")
            if not eq:
                return argv, os.environ.get("WORKDIR", "") or ".", f"env word {word!r} is not NAME=value"
            env[k] = v
    except ValueError as exc:
        return argv, os.environ.get("WORKDIR", "") or ".", f"unparseable env ({exc})"
    return argv, os.environ.get("WORKDIR", "") or ".", env


def _runner_refusal(argv: list[str], workdir: str, env: dict[str, str] | str) -> str | None:
    return (validate_argv(argv) or validate_workdir(workdir)
            or (env if isinstance(env, str) else validate_env(env)))


def runner_env(env: dict[str, str], root: str, base: dict[str, str] | None = None) -> dict[str, str]:
    """The child environment: `base` + the forwarded assignments; PYTHONPATH entries (repo-root-relative) become
    absolute under `root` and go BEFORE the workflow's own PYTHONPATH."""
    out = dict(os.environ if base is None else base)
    for k, v in env.items():
        if k == "PYTHONPATH":
            mine = [os.path.normpath(os.path.join(root, e)) for e in v.split(os.pathsep) if e]
            v = os.pathsep.join([*mine, *([out["PYTHONPATH"]] if out.get("PYTHONPATH") else [])])
        out[k] = v
    return out


def runner_validate() -> int:
    argv, workdir, env = _runner_inputs()
    why = _runner_refusal(argv, workdir, env)
    if why:
        print(f"::error::remote-test refused the command: {why}")
        return 2
    if not (Path(workdir) / ".").is_dir():
        print(f"::error::workdir {workdir!r} does not exist at this sha")
        return 2
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as fh:
            fh.write(f"kind={runner_kind(argv)}\n")
    print(f"validated: kind={runner_kind(argv)} workdir={workdir} argv={argv} env={sorted(env) if isinstance(env, dict) else env}")
    return 0


def runner_exec() -> int:
    argv, workdir, env = _runner_inputs()
    why = _runner_refusal(argv, workdir, env)
    if why or isinstance(env, str):  # defense in depth: the validate step already ran
        print(f"::error::remote-test refused the command: {why}")
        return 2
    sys.stdout.flush()
    rc = subprocess.run(argv, cwd=workdir, env=runner_env(env, os.getcwd()),  # noqa: S603 - argv list, allowlisted, no shell
                        check=False).returncode
    print(f"{MARKER}{rc}", flush=True)
    return rc


if __name__ == "__main__":  # pragma: no cover - thin runner entry
    sub = sys.argv[1] if len(sys.argv) > 1 else ""
    if sub not in {"validate", "exec"}:
        sys.exit("usage: remote_test.py validate|exec  (reads CMD, WORKDIR and TEST_ENV from the environment)")
    sys.exit(runner_validate() if sub == "validate" else runner_exec())
