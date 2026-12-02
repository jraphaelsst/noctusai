"""Regression tests for the PreToolUse git-hooks-bypass guard
(`primary_write_guard.decide_git_bypass`).

THE INCIDENT THIS ENCODES
──────────────────────────
`git -c core.hooksPath=.git/hooks commit -q -F - <<'MSG' … MSG` committed with
**no hooks at all, exit 0, no warning**. This repo configures `core.hooksPath`
to an ABSOLUTE path (`<primary>/.git/hooks`, entries symlinked to
`scripts/hooks/`); the override above was RELATIVE, and git resolves a
relative `core.hooksPath` against the CWD. Run from a linked worktree — where
`.git` is a FILE (`gitdir: …`), not a directory — `.git/hooks` under that cwd
never existed, so every hook was silently skipped.

Why this is worse than `--no-verify`: `--no-verify` is named in CLAUDE.md §1,
means "skip the gate" on its face, and the harness classifier catches it. A
`-c core.hooksPath=…` override reads as being MORE careful about hooks and
nothing catches it — the one SILENT rationalization shape in
`KB § PATTERNS/common/bypass-rationalization-anti-patterns.md`.

WHY THIS IS A SEPARATE GUARD FROM `decide()`
──────────────────────────────────────────────
`decide()` (tested in `test_primary_write_guard.py`) answers "does this write
land in the wrong TREE". This answers "does this git invocation skip its own
SAFETY MECHANISM" — true or false independent of branch or worktree, so it
does not take a `GuardContext` at all.

KB § PATTERNS/common/self-branching-mode.md ·
KB § PATTERNS/common/bypass-rationalization-anti-patterns.md ·
KB § PATTERNS/common/gate-methodology-sync.md
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev.primary_write_guard import (  # noqa: E402
    HOOK_BYPASS_ALLOW_ENV,
    decide_git_bypass,
)


def _decide(command, allow_override=False):
    return decide_git_bypass("Bash", {"command": command}, allow_override=allow_override)


# ── the incident, verbatim ──────────────────────────────────────────────────

def test_THE_incident_command_verbatim_is_refused():
    """🔴 THE incident, exact command. If this stops failing, the slip is live
    again — no hedging, no paraphrase."""
    incident = (
        "git -c core.hooksPath=.git/hooks commit -q -F - <<'MSG'\n"
        "some commit message\n"
        "MSG"
    )
    verdict = _decide(incident)
    assert verdict is not None
    assert "core.hooksPath" in verdict["reason"]
    assert "silently" in verdict["reason"]


# ── (1) `-c core.hooksPath=…` in every spelling ─────────────────────────────

def test_dash_c_core_hookspath_is_refused():
    assert _decide("git -c core.hooksPath=/dev/null commit -m x") is not None


def test_dash_c_and_value_as_separate_argv_entries_is_refused():
    """The normal shlex tokenization of `-c core.hooksPath=x` — `-c` and
    `core.hooksPath=x` land as two separate tokens with no `=` between them;
    this is not an edge case, it is how every real invocation tokenizes."""
    assert _decide("git -c core.hooksPath=x commit -m x") is not None


def test_long_config_flag_two_token_form_is_refused():
    assert _decide("git --config core.hooksPath=x commit -m x") is not None


def test_long_config_flag_fused_form_is_refused():
    assert _decide("git --config=core.hooksPath=x commit -m x") is not None


def test_config_env_two_token_form_is_refused():
    assert _decide("git --config-env core.hooksPath=SOME_ENV commit -m x") is not None


def test_config_env_fused_form_is_refused():
    assert _decide("git --config-env=core.hooksPath=SOME_ENV commit -m x") is not None


def test_case_insensitive_key_spelling_is_refused():
    assert _decide("git -c Core.HooksPath=x commit -m x") is not None


def test_dash_c_hookspath_fires_regardless_of_subcommand():
    """There is no legitimate reason to override core.hooksPath inline, on
    ANY subcommand — refusing unconditionally is the safe default."""
    assert _decide("git -c core.hooksPath=x status") is not None
    assert _decide("git -c core.hooksPath=x log") is not None


# ── (2) `core.hooksPath` set to anything other than the configured value ──

def test_bare_config_set_to_relative_path_is_refused():
    assert _decide("git config core.hooksPath .git/hooks") is not None


def test_bare_config_set_to_dev_null_is_refused():
    assert _decide("git config core.hooksPath /dev/null") is not None


def test_bare_config_set_to_empty_string_is_refused():
    assert _decide('git config core.hooksPath ""') is not None


def test_config_unset_is_refused():
    assert _decide("git config --unset core.hooksPath") is not None


def test_config_global_scope_is_refused_unconditionally():
    """--global affects every OTHER checkout on the machine too — never
    assumed harmless just because a value looks plausible."""
    assert _decide("git config --global core.hooksPath /dev/null") is not None


# ── (3) `--no-verify` / `-n` on commit and push ─────────────────────────────

def test_no_verify_on_commit_is_refused():
    assert _decide("git commit -m x --no-verify") is not None


def test_no_verify_on_push_is_refused():
    assert _decide("git push --no-verify origin dev") is not None


def test_bare_dash_n_on_commit_is_refused():
    assert _decide("git commit -n -m x") is not None


def test_clustered_dash_n_on_commit_is_refused():
    assert _decide("git commit -qn -m x") is not None
    assert _decide("git commit -nq -m x") is not None


def test_dash_n_on_push_is_ALLOWED_it_means_dry_run_not_no_verify():
    """`git push -h`: '-n, --[no-]dry-run  dry run' — push's `--no-verify` has
    NO short alias. Treating `-n` as a bypass on push would refuse an
    ordinary dry run on every use."""
    assert _decide("git push -n origin dev") is None
    assert _decide("git push --dry-run origin dev") is None


def test_dash_n_on_log_is_ALLOWED_it_limits_count():
    """`git log -n 5` is the single most common use of `-n` in this
    ecosystem; a scoped check (commit/push only) must never touch it."""
    assert _decide("git log --oneline -n 5") is None


# ── (4) GIT_CONFIG_* env-prefix injection ───────────────────────────────────

def test_inline_git_config_env_prefix_is_refused():
    cmd = "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.hooksPath GIT_CONFIG_VALUE_0=/dev/null git commit -m x"
    assert _decide(cmd) is not None


def test_exported_git_config_env_prefix_on_an_earlier_line_is_refused():
    cmd = "export GIT_CONFIG_KEY_0=core.hooksPath; export GIT_CONFIG_VALUE_0=/dev/null; git commit -m x"
    assert _decide(cmd) is not None


# ── the command appearing anywhere in a compound line ───────────────────────

def test_after_a_cd_and_double_ampersand_is_refused():
    assert _decide("cd worktree && git -c core.hooksPath=x commit -m y") is not None


def test_after_a_semicolon_is_refused():
    assert _decide("echo hi; git -c core.hooksPath=x commit -m y") is not None


def test_inside_a_subshell_is_refused():
    assert _decide('(cd wt && git -c core.hooksPath=x commit -m y)') is not None


def test_after_a_pipe_via_xargs_is_refused():
    assert _decide("echo hi | xargs -I{} git commit --no-verify -m {}") is not None


def test_after_a_redirect_noise_token_is_still_refused():
    """`2>&1` tokenizes as ordinary argv without redirect-stripping — the
    exact `_strip_redirections` regression class documented in
    `primary_write_guard.py`."""
    assert _decide("some_cmd 2>&1 | git commit --no-verify -m x") is not None


# ── what must keep working ───────────────────────────────────────────────

def test_a_plain_commit_is_allowed():
    assert _decide('git commit -m "normal commit"') is None


def test_a_plain_push_is_allowed():
    assert _decide("git push origin dev") is None


def test_an_unrelated_dash_c_flag_is_allowed():
    assert _decide("git -c user.name=Bob -c user.email=a@b commit -m x") is None


def test_reading_hookspath_is_allowed_a_read_not_an_override():
    assert _decide("git config core.hooksPath") is None
    assert _decide("git config --get core.hooksPath") is None


def test_merge_rebase_am_cherry_pick_without_a_bypass_flag_are_allowed():
    for cmd in (
        "git merge origin/dev",
        "git rebase origin/dev",
        "git am /tmp/x.patch",
        "git cherry-pick abc123",
    ):
        assert _decide(cmd) is None, cmd


def test_a_non_git_command_is_allowed():
    assert _decide("echo core.hooksPath --no-verify") is None


def test_only_bash_is_relevant_edit_cannot_express_a_hooks_bypass():
    verdict = decide_git_bypass("Edit", {"file_path": "/repo/x.py"})
    assert verdict is None


# ── the escape hatch ─────────────────────────────────────────────────────

def test_allow_override_true_permits_the_incident():
    assert _decide("git -c core.hooksPath=.git/hooks commit -m x", allow_override=True) is None


def test_env_var_escape_hatch_is_separate_from_the_primary_write_one():
    """Distinct env var from `primary_write_guard.ALLOW_ENV` — allowing a
    primary-checkout write says nothing about allowing a hooks bypass."""
    assert HOOK_BYPASS_ALLOW_ENV == "NOCTUS_ALLOW_HOOK_BYPASS"
    from tools.noctus.dev.primary_write_guard import ALLOW_ENV
    assert HOOK_BYPASS_ALLOW_ENV != ALLOW_ENV


# ── plumbing form of the bypass: write-tree + commit-tree + update-ref (2026-11-15) ─────────────────────────────

def _non_tmp_checkout() -> str:
    """A cwd the guard must treat as a REAL checkout (not under the system temp area). Normally this repo; but the
    release-steward CI-parity leg runs the suite from an export under `tempfile.mkdtemp()`, where the repo root IS a
    temp path and the guard (correctly) exempts it -> the refusal tests went false-red. The guard judges by PATH only,
    so fall back to the first existing non-tmp dir (HOME, then `/`); nothing of the guard is patched."""
    from tools.noctus.dev.primary_write_guard import _under_tmp
    for cand in (Path(__file__).resolve().parents[3], Path.home(), Path("/")):
        if cand.is_dir() and not _under_tmp(str(cand)):
            return str(cand)
    raise RuntimeError("no non-tmp directory available to stand in for a real checkout")


REPO = _non_tmp_checkout()  # a real, non-tmp checkout (or a non-tmp stand-in when the suite itself runs from /tmp)


def test_repo_stand_in_is_never_a_temp_path():
    """Regression (ci-parity export under mkdtemp): REPO must never be under the temp area, wherever the suite runs."""
    from tools.noctus.dev.primary_write_guard import _under_tmp
    assert not _under_tmp(REPO)


def _forge(command, cwd):
    return decide_git_bypass("Bash", {"command": command}, allow_override=False, cwd=cwd)


FORGE_INCIDENT = (
    'tree=$(git write-tree) && c=$(git commit-tree "$tree" -p HEAD -m "sneaky") '
    '&& git update-ref refs/heads/feat/x "$c"'
)


@pytest.mark.parametrize("command", [
    FORGE_INCIDENT,
    "git commit-tree abc123 -p HEAD -m msg",
    "git update-ref refs/heads/feat/x 0123456789abcdef0123456789abcdef01234567",
    "git -C . update-ref -m move refs/heads/feat/x deadbeef",
    "env X=1 git commit-tree abc -p def",
])
def test_ref_forge_commands_are_refused_in_a_real_checkout(command):
    verdict = _forge(command, REPO)
    assert verdict is not None
    assert "commit normally; if a keeper refuses, surface the line to the tech-lead" in verdict["reason"].lower()


def test_the_deny_text_names_the_sanctioned_path():
    assert "Commit normally; if a keeper refuses, surface the line to the tech-lead" in _forge(FORGE_INCIDENT, REPO)["reason"]


@pytest.mark.parametrize("command", [
    "git update-ref refs/remotes/origin/dev abc",  # not a local branch
    "git update-ref -d refs/tmp/scratch",
    "git commit -m 'commit-tree is a word in a message'",
    "git log --oneline",
    "echo git commit-tree",
])
def test_non_forging_commands_pass(command):
    assert _forge(command, REPO) is None


def test_fixture_in_a_temp_repo_cwd_is_allowed(tmp_path):
    assert _forge(FORGE_INCIDENT, str(tmp_path)) is None


def test_fixture_selected_by_dash_C_under_tmp_is_allowed(tmp_path):
    assert _forge(f"git -C {tmp_path} commit-tree abc -p def", REPO) is None


def test_cd_into_tmp_then_forge_is_allowed_but_cd_out_is_not(tmp_path):
    assert _forge(f"cd {tmp_path} && git commit-tree abc -p def", REPO) is None
    assert _forge(f"cd {tmp_path} && cd {REPO} && git commit-tree abc -p def", REPO) is not None


def test_tmp_in_the_command_text_does_not_exempt():
    """Judged by cwd / -C, never by text: a /tmp mention in an argument is not a temp repo."""
    assert _forge("git commit-tree abc -p def -m /tmp/fixture", REPO) is not None


def test_unknown_cwd_fails_closed(monkeypatch):
    monkeypatch.chdir(REPO)
    assert decide_git_bypass("Bash", {"command": "git commit-tree abc"}, allow_override=False) is not None


def test_the_env_override_still_applies():
    assert decide_git_bypass("Bash", {"command": "git commit-tree abc"}, allow_override=True, cwd=REPO) is None


def test_command_substitution_form_is_refused():
    assert _forge('c=$(git commit-tree "$t" -p HEAD -m x)', REPO) is not None
    assert _forge("c=`git commit-tree $t`", REPO) is not None
