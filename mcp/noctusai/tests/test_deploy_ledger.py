"""The deploy ledger: one `deploys.ndjson` row per confirmed `noctus.dev.deploy_image` run.

Driven through the public `deploy_image` with the colocated `FakeDocker` runner and an
injected Fake ledger (`_ledger_store.FileLedger` on tmp_path), so nothing here touches
SSH, git or the network, and nothing in this repo is monkeypatched. A ledger that fails
is a test double implementing the `Ledger` protocol, not a patched store.

KB § PATTERNS/devops/sre-craft-canon.md §8 (deploy ledger) · KB § PATTERNS/common/ledger-store.md
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_deploy_image import FakeDocker, _now  # noqa: E402
from tools.noctus.dev import _deploy_ledger as DL  # noqa: E402
from tools.noctus.dev import deploy_image as DI  # noqa: E402
from tools.noctus.dev._ledger_store import MOVED_LEDGERS, FileLedger  # noqa: E402


def _run(fake, ledger, **kw):
    kw.setdefault("startup_grace", 0)
    kw.setdefault("poll_interval", 5)
    kw.setdefault("live_products_fn", lambda: [])
    kw.setdefault("local_diff", lambda old, new: (True, [], ""))
    return DI.deploy_image("core", run_remote=fake, sleep=lambda s: None, now=_now,
                           ledger=ledger, **kw)


def _rows(ledger: FileLedger) -> list[dict]:
    return [json.loads(ln) for ln in ledger.read_text().splitlines() if ln.strip()]


def _fake(tmp_path) -> FileLedger:
    return FileLedger(name=DL.LEDGER_NAME, path=tmp_path / "deploys.ndjson")


class _BrokenLedger:
    """A store that cannot write (offline disk, a guard refusal): the deploy must still land."""

    name = DL.LEDGER_NAME

    def read_text(self, *, fetch: bool = False) -> str:
        return ""

    def append(self, lines, *, message, publish=True):
        raise OSError("disk full")

    def update(self, transform, *, message):
        raise OSError("disk full")


class _PendingLedger(_BrokenLedger):
    def append(self, lines, *, message, publish=True):
        self.lines = list(lines)
        return {"ok": False, "status": "pending", "store": "git", "error": "push failed: offline"}


# ── one row per confirmed run ────────────────────────────────────────────────
class TestRowPerRun:
    def test_deployed_writes_one_row_with_every_field(self, tmp_path):
        led = _fake(tmp_path)
        r = _run(FakeDocker(running="G0", latest="NEW", health=("up",)), led, confirm=True)
        assert r["status"] == "deployed"
        rows = _rows(led)
        assert len(rows) == 1
        row = rows[0]
        assert row["outcome"] == "deployed" and row["status"] == "deployed"
        assert row["product"] == "core"
        assert row["revision"] == "ABCDEF123456789012" and row["revision_from"] == "landed_label"
        assert row["from_image"] == "G0" and row["to_image"] == "NEW"
        assert row["ts"].endswith("+00:00")
        assert isinstance(row["duration_s"], float) and row["duration_s"] >= 0
        assert "session" in row and row["tag"] == "latest" and row["source"] == "pull"
        assert r["ledger_status"] == "written"
        assert r["ledger"]["row"] == row

    def test_rolled_back(self, tmp_path):
        led = _fake(tmp_path)
        r = _run(FakeDocker(running="G0", latest="BROKEN", health=("down", "up")), led, confirm=True)
        assert r["status"] == "rolled_back"
        assert [x["outcome"] for x in _rows(led)] == ["rolled_back"]

    def test_rollback_failed(self, tmp_path):
        led = _fake(tmp_path)
        r = _run(FakeDocker(running="G0", latest="BROKEN", health=("down", "down")), led, confirm=True)
        assert r["status"] == "rollback_failed"
        assert [x["outcome"] for x in _rows(led)] == ["rollback_failed"]

    def test_up_to_date(self, tmp_path):
        led = _fake(tmp_path)
        r = _run(FakeDocker(running="SAME", latest="SAME"), led, confirm=True)
        assert r["status"] == "up_to_date"
        row = _rows(led)[0]
        assert row["outcome"] == "up_to_date" and row["from_image"] == row["to_image"] == "SAME"

    def test_pre_swap_refusal_is_refused_with_the_raw_status_kept(self, tmp_path):
        led = _fake(tmp_path)
        r = _run(FakeDocker(snapshot_sticks=False), led, confirm=True)
        assert r["status"] == "error"
        row = _rows(led)[0]
        assert row["outcome"] == "refused" and row["status"] == "error"

    def test_catalog_scope_refusal_is_refused(self, tmp_path):
        led = _fake(tmp_path)
        r = DI.deploy_image("erp-imobiliario", run_remote=FakeDocker(), sleep=lambda s: None,
                            now=_now, live_products_fn=lambda: ["core"], confirm=True, ledger=led)
        assert r["status"] == "refused_catalog_scope"
        row = _rows(led)[0]
        assert row["outcome"] == "refused" and row["product"] == "erp-imobiliario"
        assert row["from_image"] is None and row["to_image"] is None

    def test_swap_unverified_is_unverified_never_deployed(self, tmp_path):
        led = _fake(tmp_path)
        r = _run(FakeDocker(running="OLD", latest="NEW", health=("up",),
                            simulate_silent_noop_recreate=True), led, confirm=True)
        assert r["status"] == "swap_unverified"
        assert _rows(led)[0]["outcome"] == "unverified"

    def test_dry_run_writes_no_row_and_says_so(self, tmp_path):
        led = _fake(tmp_path)
        r = _run(FakeDocker(), led, confirm=False)
        assert r["status"] == "planned"
        assert _rows(led) == []
        assert r["ledger_status"] == "skipped" and "dry-run" in r["ledger"]["reason"]

    def test_default_store_is_the_isolated_ledger_path(self):
        """No injected ledger: the factory's Fake (the suite pin) writes LEDGER_PATH, which the
        conftest isolates per test - the same path every other moved ledger uses."""
        r = _run(FakeDocker(running="G0", latest="NEW", health=("up",)), None, confirm=True)
        assert r["ledger_status"] == "written"
        text = Path(DL.LEDGER_PATH).read_text(encoding="utf-8")
        assert json.loads(text.splitlines()[-1])["outcome"] == "deployed"
        assert "_isolated-ledgers" in str(DL.LEDGER_PATH)


# ── a ledger failure never fails the deploy, and never hides ─────────────────
class TestLedgerFailureIsLoudNotFatal:
    def test_write_error_keeps_the_deploy_and_surfaces_it(self):
        r = _run(FakeDocker(running="G0", latest="NEW", health=("up",)), _BrokenLedger(), confirm=True)
        assert r["status"] == "deployed" and r["ok"] is True and r["exit_code"] == 0
        assert r["ledger_status"] == "error"
        assert "disk full" in r["ledger"]["error"]
        assert r["ledger"]["row"]["outcome"] == "deployed"  # the row it meant to write rides along

    def test_pending_publish_is_reported_as_pending(self):
        led = _PendingLedger()
        r = _run(FakeDocker(running="G0", latest="NEW", health=("up",)), led, confirm=True)
        assert r["status"] == "deployed"
        assert r["ledger_status"] == "pending"
        assert len(led.lines) == 1


# ── outcome mapping ──────────────────────────────────────────────────────────
class TestOutcomeMapping:
    def test_every_known_status_maps(self):
        m = DL.outcome_for
        assert m("deployed") == "deployed"
        assert m("rolled_back") == "rolled_back"
        assert m("rollback_failed") == "rollback_failed"
        assert m("up_to_date") == "up_to_date"
        for s in ("refused_catalog_scope", "refused_stale_toolkit", "compose_drift", "error"):
            assert m(s) == "refused", s
        assert m("swap_unverified") == "unverified" and m("unverified") == "unverified"
        assert m("planned") is None

    def test_unknown_status_is_unverified_never_a_success(self):
        assert DL.outcome_for("something_new") == "unverified"

    def test_outcomes_enum_is_closed(self):
        assert DL.OUTCOMES == ("deployed", "rolled_back", "rollback_failed", "up_to_date",
                               "refused", "unverified")


# ── the fresh-subprocess hop writes its own row; the parent writes none ──────
class TestFreshSubprocess:
    def test_parent_does_not_double_write(self, tmp_path):
        led = _fake(tmp_path)
        child = {"status": "deployed", "executed_via": "fresh_subprocess",
                 "ledger_status": "written", "ledger": {"row": {"outcome": "deployed"}}}
        out = DL.record(child, product="core", tag="latest", source="pull", confirm=True,
                        duration_s=1.0, ledger=led)
        assert _rows(led) == []
        assert out["ledger_status"] == "written" and out["ledger"]["written_by"] == "fresh_subprocess"

    def test_child_that_reported_nothing_is_loud(self, tmp_path):
        led = _fake(tmp_path)
        child = {"status": "deployed", "executed_via": "fresh_subprocess"}
        out = DL.record(child, product="core", tag="latest", source="pull", confirm=True,
                        duration_s=1.0, ledger=led)
        assert out["ledger_status"] == "unknown" and out["ledger"]["error"]


# ── ids can never trip the ledger PII guard ──────────────────────────────────
class TestPiiSafeIds:
    # 52998224725 is a check-digit-valid CPF (public test value); embedded in a hex digest
    HEX_WITH_CPF = "sha256:abcdef" + "52998224725" + "abc" + "0f" * 22

    def test_hex_digest_with_a_cpf_shaped_run_is_still_written(self, tmp_path):
        led = _fake(tmp_path)
        f = FakeDocker(running=self.HEX_WITH_CPF, latest="NEW", health=("up",))
        r = _run(f, led, confirm=True)
        assert r["status"] == "deployed" and r["ledger_status"] == "written"
        row = _rows(led)[0]
        assert row["from_image"] != self.HEX_WITH_CPF
        assert row["pii_safe_encoded"] == ["from_image"]
        assert DL.normalize_id(row["from_image"]) == self.HEX_WITH_CPF

    def test_clean_ids_are_stored_verbatim(self, tmp_path):
        row = DL.build_row({"status": "deployed", "current_image_id": "sha256:" + "a" * 64,
                            "new_image_id": "sha256:" + "b" * 64},
                           product="core", tag="latest", source="pull", duration_s=0.5,
                           session=None)
        assert row["from_image"] == "sha256:" + "a" * 64 and "pii_safe_encoded" not in row


def test_deploys_ledger_is_on_the_store_list():
    assert DL.LEDGER_NAME == "deploys.ndjson" and DL.LEDGER_NAME in MOVED_LEDGERS
