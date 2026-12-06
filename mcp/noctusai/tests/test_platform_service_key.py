"""noctus.dev.platform_service_key - driven through its DI seam (`admin`: the seed's FakeProductTokenAdmin, the same
contract the Supabase admin implements) and an explicit `schema`; nothing in this repo is monkeypatched."""
from __future__ import annotations

import logging
import sys
from pathlib import Path
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from noctusai_lib.api.auth.session import (  # noqa: E402
    PLATFORM_ADMIN_SCOPE,
    PLATFORM_TOKEN_ISSUER,
    FakeProductTokenAdmin,
    hash_token,
)

from tools.noctus.dev import platform_service_key as mod  # noqa: E402

SCHEMA = "social_wiring"
ORG = str(uuid4())


def _admin():
    return FakeProductTokenAdmin(mod.PLATFORM_KEY_SCOPES)


def _call(adm, action="list", **kw):
    return mod.platform_service_key(action, org_id=kw.pop("org_id", ORG), admin=adm, schema=SCHEMA, allow_stale_toolkit=True, **kw)


def _mint(adm, label="mcp-tools", **kw):
    return _call(adm, "mint", label=label, confirm=True, **kw)


class TestMint:
    def test_dry_run_is_the_default_and_writes_nothing(self):
        adm = _admin()
        out = _call(adm, "mint", label="mcp-tools")
        assert out["status"] == "planned" and "secret" not in out
        assert out["plan"]["scopes"] == [PLATFORM_ADMIN_SCOPE] and out["plan"]["issuer"] == PLATFORM_TOKEN_ISSUER
        assert adm.rows == {}

    def test_confirm_mints_a_noc_secret_stored_only_as_its_hash(self):
        adm = _admin()
        out = _mint(adm)
        assert out["status"] == "minted" and out["secret"].startswith("noc_")
        [row] = adm.rows[SCHEMA]
        assert row["token_hash"] == hash_token(out["secret"]) and out["secret"] not in row.values()
        assert row["issuer"] == PLATFORM_TOKEN_ISSUER and row["scopes"] == [PLATFORM_ADMIN_SCOPE] and row["expires_at"] is None
        assert out["key"]["label"] == "mcp-tools" and "token_hash" not in out["key"]

    def test_expiry_is_optional(self):
        out = _mint(_admin(), expires_in_days=90)
        assert out["key"]["expires_at"] is not None

    def test_a_scope_outside_the_platform_list_is_refused(self):
        adm = _admin()
        out = _mint(adm, scopes=["imoveis:write"])
        assert out["ok"] is False and out["status"] == "invalid_argument" and adm.rows == {}

    def test_a_narrow_processos_key_carries_only_the_scope_asked_for(self):
        adm = _admin()
        out = _mint(adm, label="assistant-bff", scopes=["processos:*"])
        assert out["status"] == "minted", out
        [row] = adm.rows[SCHEMA]
        assert row["scopes"] == ["processos:*"] and row["issuer"] == PLATFORM_TOKEN_ISSUER

    def test_label_and_org_are_required(self):
        assert _call(_admin(), "mint", confirm=True)["status"] == "invalid_argument"
        assert _call(_admin(), "mint", label="x", org_id="nope", confirm=True)["status"] == "invalid_argument"

    def test_the_secret_never_reaches_the_logs(self, caplog):
        with caplog.at_level(logging.DEBUG):
            out = _mint(_admin())
        assert out["secret"] not in caplog.text


class TestListRevokeRotate:
    def test_list_shows_only_platform_keys_and_never_a_secret(self):
        adm = _admin()
        out = _mint(adm)
        adm.seed(SCHEMA, "noc_" + "9" * 64, org_id=ORG, scopes=["x"], expires_at=None)  # an org-minted token
        listed = _call(adm)
        assert listed["status"] == "listed" and [k["id"] for k in listed["keys"]] == [out["key"]["id"]]
        assert out["secret"] not in str(listed) and "token_hash" not in str(listed)

    def test_revoke_plans_then_revokes(self):
        adm = _admin()
        key = _mint(adm)["key"]
        assert _call(adm, "revoke", token_id=key["id"])["status"] == "planned"
        assert adm.rows[SCHEMA][0]["revoked_at"] is None
        out = _call(adm, "revoke", token_id=key["id"], confirm=True)
        assert out["status"] == "revoked" and adm.rows[SCHEMA][0]["revoked_at"] is not None

    def test_a_token_not_issued_by_the_platform_is_not_found_here(self):
        adm = _admin()
        info = adm.seed(SCHEMA, "noc_" + "8" * 64, org_id=ORG, scopes=["x"], expires_at=None)
        out = _call(adm, "revoke", token_id=str(info.id), confirm=True)
        assert out["status"] == "not_found" and adm.rows[SCHEMA][0]["revoked_at"] is None

    def test_rotation_issues_a_new_secret_and_invalidates_the_old_one(self):
        adm = _admin()
        first = _mint(adm)
        out = _call(adm, "rotate", token_id=first["key"]["id"], confirm=True)
        assert out["status"] == "rotated" and out["secret"] != first["secret"] and out["secret"].startswith("noc_")
        old = adm.find_by_secret(SCHEMA, first["secret"])
        new = adm.find_by_secret(SCHEMA, out["secret"])
        assert old.revoked_at is not None and new.revoked_at is None
        assert new.label == "mcp-tools" and new.issuer == PLATFORM_TOKEN_ISSUER and list(new.scopes) == [PLATFORM_ADMIN_SCOPE]

    def test_rotate_dry_run_writes_nothing(self):
        adm = _admin()
        key = _mint(adm)["key"]
        assert _call(adm, "rotate", token_id=key["id"])["status"] == "planned"
        assert len(adm.rows[SCHEMA]) == 1

    def test_rotating_a_revoked_key_is_refused(self):
        adm = _admin()
        key = _mint(adm)["key"]
        _call(adm, "revoke", token_id=key["id"], confirm=True)
        assert _call(adm, "rotate", token_id=key["id"], confirm=True)["status"] == "invalid_argument"


class TestSurface:
    def test_an_unknown_action_is_refused(self):
        assert _call(_admin(), "delete")["status"] == "invalid_argument"

    def test_registered_under_the_dev_namespace(self):
        seen = {}

        class _Server:
            def tool(self, *, name, description):
                seen["name"], seen["description"] = name, description
                return lambda fn: fn

        mod.register(_Server())
        assert seen["name"] == "noctus.dev.platform_service_key" and "ONCE" in seen["description"]

    def test_cli_argv_carries_every_mapped_param(self):
        from tools.noctus.dev.toolkit_freshness import _tool_cli_argv

        argv = _tool_cli_argv("platform_service_key", {"action": "mint", "org_id": ORG, "label": "k", "scopes": ["platform:admin"],
                                                       "expires_in_days": 30, "product": "social-wiring", "confirm": True})
        assert "--platform-service-key-action=mint" in argv and "--platform-service-key-confirm" in argv
        assert "--platform-service-key-scopes=platform:admin" in argv and "--platform-service-key-expires-in-days=30" in argv
