"""Colocated tests for noctus.dev.deploy_dora - DORA metrics derived from `deploys.ndjson`.

The core is driven through its seams (`reader` = the ledger text, `commit_time` = the git
commit timestamp lookup); nothing in this repo is monkeypatched.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev import deploy_dora as mod  # noqa: E402

NOW = datetime(2026, 12, 4, 12, 0, tzinfo=timezone.utc)  # Friday of ISO week 2026-W49
SHA_A = "a" * 40
SHA_B = "b" * 40


def _row(days_ago: float, outcome: str, product: str = "core", revision: str | None = SHA_A, **kw) -> str:
    ts = (NOW - timedelta(days=days_ago)).isoformat()
    return json.dumps({"ts": ts, "product": product, "outcome": outcome, "status": outcome,
                       "revision": revision, **kw})


def _reader(*lines: str):
    return lambda: ("\n".join(lines) + "\n", None)


def _commits(**hours_before_deploy):
    """commit_time seam: every known sha was committed at a fixed instant."""
    table = {SHA_A: NOW - timedelta(days=1, hours=2), SHA_B: NOW - timedelta(days=10)}
    return lambda sha: table.get(sha)


class TestDeployDora:
    def test_frequency_per_iso_week_counts_only_deployed(self):
        out = mod.deploy_dora(weeks=2, now=NOW, commit_time=_commits(), reader=_reader(
            _row(0.5, "deployed"), _row(1, "deployed"), _row(1, "up_to_date"),
            _row(2, "refused"), _row(8, "deployed")))
        freq = out["deploy_frequency"]
        assert freq["per_week"] == {"2026-W48": 1, "2026-W49": 2}
        assert freq["deploys"] == 3 and freq["mean_per_week"] == 1.5

    def test_zero_weeks_are_filled_not_skipped(self):
        out = mod.deploy_dora(weeks=3, now=NOW, commit_time=_commits(),
                              reader=_reader(_row(0.5, "deployed")))
        assert out["deploy_frequency"]["per_week"] == {"2026-W47": 0, "2026-W48": 0, "2026-W49": 1}

    def test_change_fail_rate_from_rows(self):
        out = mod.deploy_dora(weeks=4, now=NOW, commit_time=_commits(), reader=_reader(
            _row(1, "deployed"), _row(2, "deployed"), _row(3, "rolled_back"),
            _row(4, "rollback_failed"), _row(5, "unverified"), _row(6, "refused")))
        cfr = out["change_fail_rate"]
        assert cfr["failed"] == 2 and cfr["changes"] == 4 and cfr["value"] == 0.5
        assert cfr["unverified_excluded"] == 1
        assert cfr["verdict"] == "measured"
        assert "SEV" in cfr["note"]  # the incident leg of the §8 formula is named, not implied

    def test_no_changes_is_unmeasured_never_zero(self):
        out = mod.deploy_dora(weeks=4, now=NOW, commit_time=_commits(),
                              reader=_reader(_row(1, "refused"), _row(2, "up_to_date")))
        assert out["change_fail_rate"]["value"] is None
        assert out["change_fail_rate"]["verdict"] == "unmeasured"
        assert out["status"] == "unmeasured"

    def test_lead_time_commit_to_deployed_row(self):
        out = mod.deploy_dora(weeks=4, now=NOW, commit_time=_commits(), reader=_reader(
            _row(1, "deployed", revision=SHA_A),             # 2 h after its commit
            _row(0, "deployed", revision=SHA_B),             # 240 h after its commit
            _row(0.5, "deployed", revision=None),            # no revision: unmeasured
            _row(0.5, "deployed", revision="c" * 40)))       # unknown commit: unmeasured
        lt = out["lead_time"]
        assert lt["measured"] == 2 and lt["unmeasured"] == 2
        assert lt["p50_hours"] == 121.0 and lt["max_hours"] == 240.0
        assert set(lt["unmeasured_reasons"]) == {"no_revision", "commit_not_found"}

    def test_window_and_product_filter(self):
        out = mod.deploy_dora(weeks=1, now=NOW, product="core", commit_time=_commits(), reader=_reader(
            _row(1, "deployed"), _row(1, "deployed", product="julia"), _row(30, "deployed")))
        assert out["rows_in_window"] == 1 and out["deploy_frequency"]["deploys"] == 1

    def test_malformed_rows_are_counted_not_silently_dropped(self):
        out = mod.deploy_dora(weeks=2, now=NOW, commit_time=_commits(),
                              reader=_reader("not json", _row(1, "deployed")))
        assert out["malformed_rows"] == 1 and out["deploy_frequency"]["deploys"] == 1

    def test_store_read_error_is_not_ok(self):
        out = mod.deploy_dora(weeks=2, now=NOW, commit_time=_commits(),
                              reader=lambda: ("", "origin/ledgers not found"))
        assert out["ok"] is False and out["status"] == "error"
        assert "origin/ledgers" in out["error"]

    def test_pii_safe_encoded_revision_is_normalized(self):
        grouped = "_".join(SHA_A[i:i + 8] for i in range(0, 40, 8))
        out = mod.deploy_dora(weeks=2, now=NOW, commit_time=_commits(),
                              reader=_reader(_row(1, "deployed", revision=grouped)))
        assert out["lead_time"]["measured"] == 1

    def test_not_derivable_metrics_are_named(self):
        out = mod.deploy_dora(weeks=2, now=NOW, commit_time=_commits(),
                              reader=_reader(_row(1, "deployed")))
        assert set(out["not_derivable"]) == {"failed_deployment_recovery_time", "deployment_rework_rate"}

    def test_commit_time_rejects_non_sha_input(self):
        assert mod.git_commit_time("--upload-pack=evil") is None
        assert mod.git_commit_time("HEAD") is None

    def test_weeks_must_be_positive(self):
        out = mod.deploy_dora(weeks=0, now=NOW, reader=_reader(), commit_time=_commits())
        assert out["ok"] is False

    def test_registered_under_the_dev_namespace(self):
        seen = {}

        class _Server:
            def tool(self, *, name, description):
                seen["name"], seen["description"] = name, description
                return lambda fn: fn

        mod.register(_Server())
        assert seen["name"] == "noctus.dev.deploy_dora"
        assert "deploys.ndjson" in seen["description"]
