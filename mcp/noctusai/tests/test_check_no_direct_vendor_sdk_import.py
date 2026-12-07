"""W2-C keeper — non-LLM vendor SDKs (stripe, resend, googleapiclient, google.oauth2, facebook_business, boto3) are
imported only behind the seed seams. WARN-first, ratcheted against a shrink-only per-file baseline."""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

from tools.noctus.dev.compliance import (
    REPO_ROOT,
    _VENDOR_SDK_BASELINE,
    check_no_direct_vendor_sdk_import,
    lower_vendor_sdk_import_baseline,
)

APP = "products/acme/backend/app/services/x.py"


def _repo(files: dict[str, str], baseline: dict[str, int] | None = None) -> Path:
    root = Path(tempfile.mkdtemp(prefix="vendor_sdk_"))
    for rel, body in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body)
    if baseline is not None:
        b = root.joinpath(*_VENDOR_SDK_BASELINE)
        b.parent.mkdir(parents=True, exist_ok=True)
        b.write_text(json.dumps({"arquivos": baseline}))
    return root


class TestCheckNoDirectVendorSdkImport:
    def test_each_vendor_is_flagged_as_a_warning(self):
        for stmt in (
            "import stripe",
            "import resend",
            "import boto3",
            "from stripe import Customer",
            "from googleapiclient.discovery import build",
            "from google.oauth2 import service_account",
            "from google.oauth2.credentials import Credentials",
            "import google.oauth2.credentials",
            "from google import oauth2",
            "from facebook_business.api import FacebookAdsApi",
        ):
            issues = check_no_direct_vendor_sdk_import(_repo({APP: stmt + "\n"}))
            assert len(issues) == 1, stmt
            assert issues[0]["severity"] == "warning", stmt

    def test_dynamic_import_is_flagged(self):
        body = "import importlib\nm = importlib.import_module('stripe')\n"
        assert len(check_no_direct_vendor_sdk_import(_repo({APP: body}))) == 1

    def test_other_google_packages_and_look_alikes_are_clean(self):
        body = "import google.generativeai\nimport stripe_helpers\nfrom googleapis_common import x\nimport boto\n"
        assert check_no_direct_vendor_sdk_import(_repo({APP: body})) == []

    def test_seed_seams_are_clean(self):
        body = "from noctusai_lib.integrations.payments import get_payment_provider\n"
        assert check_no_direct_vendor_sdk_import(_repo({APP: body})) == []

    def test_seed_and_product_tests_are_out_of_scope(self):
        repo = _repo({
            "seed/lib/backend/noctusai_lib/integrations/payments/real.py": "import stripe\n",
            "products/acme/backend/tests/test_x.py": "import stripe\n",
        })
        assert check_no_direct_vendor_sdk_import(repo) == []

    def test_prose_mentions_are_not_imports(self):
        body = '"""We import stripe here."""\nx = "from boto3 import client"\n'
        assert check_no_direct_vendor_sdk_import(_repo({APP: body})) == []

    def test_escape_hatch_needs_a_reason(self):
        ok = "# vendor-sdk-direct-ok: the seed email seam has no batch API yet\nimport resend\n"
        bare = "# vendor-sdk-direct-ok:\nimport resend\n"
        assert check_no_direct_vendor_sdk_import(_repo({APP: ok})) == []
        assert len(check_no_direct_vendor_sdk_import(_repo({APP: bare}))) == 1

    def test_baseline_allows_the_known_hit_and_refuses_growth(self):
        repo = _repo({APP: "import stripe\n"}, baseline={APP: 1})
        assert check_no_direct_vendor_sdk_import(repo) == []
        (repo / APP).write_text("import stripe\nimport boto3\n")
        issues = check_no_direct_vendor_sdk_import(repo)
        assert len(issues) == 1 and "baseline allows 1" in issues[0]["issue"]

    def test_a_new_file_is_a_hit_even_when_another_is_baselined(self):
        other = "products/acme/backend/app/services/y.py"
        repo = _repo({APP: "import stripe\n", other: "import resend\n"}, baseline={APP: 1})
        issues = check_no_direct_vendor_sdk_import(repo)
        assert [i["file"] for i in issues] == [other]

    def test_ratchet_demands_lowering_when_the_hit_is_gone(self):
        repo = _repo({APP: "x = 1\n"}, baseline={APP: 1})
        issues = check_no_direct_vendor_sdk_import(repo)
        assert len(issues) == 1 and "lower" in issues[0]["issue"]

    def test_lower_never_raises_a_count(self):
        repo = _repo({APP: "import stripe\nimport boto3\n"}, baseline={APP: 1})
        assert lower_vendor_sdk_import_baseline(repo) == {APP: 1}
        assert lower_vendor_sdk_import_baseline(repo, init=True) == {APP: 2}

    def test_live_tree_is_green_against_the_baseline(self):
        assert check_no_direct_vendor_sdk_import(REPO_ROOT) == []
