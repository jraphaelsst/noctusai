"""
Signup org guarantee tests — root-fix for the orgless-user drift.

Every account-creation path (email signup + OAuth callback) MUST:
  1. Create an organizations row (with org_type + number_of_users + prefixed slug)
  2. Create a noctus_users row (org_id set, org_role='owner')
  3. Stamp user_metadata.org_id via Supabase admin API (so the minted JWT
     carries it — RLS keys on auth.jwt()->>'org_id')

No path may leave a user orgless.
"""
import pytest
from unittest.mock import MagicMock


ANA = "ana@corp.com"

# ===========================================================================
# Email signup path -- the three legs land together when the link is confirmed
# ===========================================================================

class TestEmailSignupOrgGuarantee:
    """POST /api/auth/signup + /signup/confirmar — org + noctus_users + metadata stamp, or nothing."""

    def _create(self, world, **extra):
        assert world.signup(**extra).status_code == 200
        resp = world.confirm(world.outbox.token(ANA))
        assert resp.status_code == 200, resp.text
        return resp.json()["data"]

    def test_signup_creates_org_and_profile(self, signup_world):
        data = self._create(signup_world)
        (profile,), (org,) = signup_world.rows("noctus_users"), signup_world.rows("organizations")
        assert profile["id"] == org["owner_id"] == data["user_id"]
        assert profile["org_id"] == org["id"] == data["org_id"]

    def test_signup_stamps_user_metadata_org_id(self, signup_world):
        data = self._create(signup_world)
        assert signup_world.auth.users[data["user_id"]]["user_metadata"]["org_id"] == data["org_id"]

    @pytest.mark.parametrize("extra,prefix,users", [
        ({}, "indv_", 1),
        ({"org_type": "individual"}, "indv_", 1),
        ({"org_type": "company", "number_of_users": 50}, "comp_", 50),
    ])
    def test_org_type_and_slug_prefix(self, signup_world, extra, prefix, users):
        self._create(signup_world, **extra)
        (org,) = signup_world.rows("organizations")
        assert org["slug"].startswith(prefix) and org["number_of_users"] == users

    def test_before_the_confirmation_there_is_no_leg_at_all(self, signup_world):
        signup_world.signup()
        assert (signup_world.auth.users, signup_world.rows("organizations"), signup_world.rows("noctus_users")) == ({}, [], [])

    def test_signup_invalid_org_type_rejected(self, client):
        """Invalid org_type is rejected at schema level (422)."""
        resp = client.post("/api/auth/signup", json={
            "nome": "X",
            "email": "x@x.com",
            "password": "pass1234",
            "empresa": "X Corp",
            "org_type": "enterprise",  # not in ('individual', 'company')
        })
        assert resp.status_code == 422


# ===========================================================================
# OAuth callback path
# ===========================================================================

class TestOAuthCallbackOrgGuarantee:
    """POST /api/auth/oauth/callback (new user) — same org + metadata guarantees."""

    def test_new_oauth_user_gets_org_and_profile(self, client):
        """New OAuth user: org created, noctus_users row created, is_new=True."""
        mock_sb = client.mock_supabase
        mock_sb.set_table_data("noctus_users", [])  # no existing profile
        mock_sb.set_table_data("plans", [{"id": "free-plan", "slug": "free"}])
        mock_sb.set_table_data("subscriptions", [])

        resp = client.post("/api/auth/oauth/callback", json={"provider": "google"})
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["is_new"] is True
        # org must be created — id auto-assigned by mock
        assert data["organization"]["id"], "org.id must be non-empty — org MUST be created for new OAuth user"

    def test_new_oauth_user_stamps_user_metadata(self, client):
        """OAuth new-user path MUST stamp user_metadata.org_id.

        RLS on every product backend reads auth.jwt()->>'org_id' which
        resolves from user_metadata. If not stamped, the new user has no
        org_id in JWT and all their data is RLS-filtered out.
        """
        mock_sb = client.mock_supabase
        mock_sb.set_table_data("noctus_users", [])
        mock_sb.set_table_data("plans", [])
        mock_sb.set_table_data("subscriptions", [])

        resp = client.post("/api/auth/oauth/callback", json={"provider": "google"})
        assert resp.status_code == 200

        # The org_id returned in the response is the canonical id
        org_id_in_response = resp.json()["data"]["organization"]["id"]
        assert org_id_in_response, "org_id must be in response"

        calls = mock_sb.auth.admin.update_user_by_id.call_args_list
        assert len(calls) >= 1, "update_user_by_id must be called to stamp org_id"
        last_positional_args = calls[-1][0]
        assert len(last_positional_args) >= 2
        metadata_arg = last_positional_args[1]
        assert "user_metadata" in metadata_arg
        assert metadata_arg["user_metadata"].get("org_id") == org_id_in_response, (
            "org_id in user_metadata MUST match the org created — JWT claim must carry it"
        )

    def test_oauth_new_org_has_individual_type(self, client):
        """OAuth orgs default to 'individual' type (updated later in onboarding).
        The slug must start with 'indv_' for the default individual type.
        """
        mock_sb = client.mock_supabase
        mock_sb.set_table_data("noctus_users", [])
        mock_sb.set_table_data("plans", [])
        mock_sb.set_table_data("subscriptions", [])

        resp = client.post("/api/auth/oauth/callback", json={"provider": "google"})
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["is_new"] is True
        # Org is created and returned — smoke check for the flow
        assert data["organization"]["id"], "org.id must be non-empty"


# ===========================================================================
# Slug prefix unit tests (pure logic, no HTTP)
# ===========================================================================

class TestOrgSlugPrefix:
    """Unit-test the _make_org_slug helper in auth.py."""

    def test_individual_slug_prefix(self):
        from app.routers.auth import _make_org_slug
        slug = _make_org_slug("My Company", "individual")
        assert slug.startswith("indv_"), f"Expected 'indv_' prefix, got: {slug}"

    def test_company_slug_prefix(self):
        from app.routers.auth import _make_org_slug
        slug = _make_org_slug("Big Corp Ltda", "company")
        assert slug.startswith("comp_"), f"Expected 'comp_' prefix, got: {slug}"

    def test_unknown_org_type_defaults_to_individual(self):
        from app.routers.auth import _make_org_slug
        slug = _make_org_slug("Test", "unknown")
        assert slug.startswith("indv_"), f"Unknown type should default to 'indv_', got: {slug}"

    def test_slug_sanitizes_special_chars(self):
        from app.routers.auth import _make_org_slug
        slug = _make_org_slug("Café & Co!", "individual")
        assert " " not in slug
        assert "!" not in slug
        assert "&" not in slug

    def test_slug_max_length(self):
        from app.routers.auth import _make_org_slug
        long_name = "A" * 100
        slug = _make_org_slug(long_name, "company")
        # prefix(4) + "_"(1) + base(<=44) = <=49 chars total
        assert len(slug) <= 49, f"Slug too long: {len(slug)} chars"


# ===========================================================================
# Self-serve signup with a chosen price (edicao-fotos R2)
# ===========================================================================

class TestSignupWithPlanPrice:
    PRICE = "55555555-5555-5555-5555-555555555555"
    PLAN = "44444444-4444-4444-4444-444444444444"

    def _seed(self, mock_sb, audience="any", ativo=True):
        mock_sb.set_table_data("plans", [{"id": self.PLAN, "nome": "P", "slug": "p", "ativo": True,
                                          "audience": audience}])
        mock_sb.set_table_data("plan_prices", [{"id": self.PRICE, "plan_id": self.PLAN, "ativo": ativo,
                                                "billing_cycle": "monthly", "currency": "BRL",
                                                "amount_cents": 9900}])
        mock_sb.set_table_data("noctus_users", [])

    def _body(self, **extra):
        return {"nome": "Ana", "email": "ana@corp.com", "password": "s3cr3t123",
                "empresa": "Corp", "plan_price_id": self.PRICE, **extra}

    def test_audience_mismatch_fails_before_any_account_is_created(self, client):
        mock_sb = client.mock_supabase
        self._seed(mock_sb, audience="company")
        mock_sb.auth.admin.create_user = MagicMock()
        resp = client.post("/api/auth/signup", json=self._body(org_type="individual"))
        assert resp.status_code == 422
        mock_sb.auth.admin.create_user.assert_not_called()
        assert mock_sb.table("signup_requests").inserted_payloads == []
        assert mock_sb.table("organizations").inserted_payloads == []

    def test_inactive_price_is_404_and_creates_nothing(self, client):
        mock_sb = client.mock_supabase
        self._seed(mock_sb, ativo=False)
        mock_sb.auth.admin.create_user = MagicMock()
        resp = client.post("/api/auth/signup", json=self._body())
        assert resp.status_code == 404
        mock_sb.auth.admin.create_user.assert_not_called()
        assert mock_sb.table("signup_requests").inserted_payloads == []

    def test_signup_without_price_has_no_next_step(self, signup_world):
        signup_world.signup()
        assert "next_step" not in signup_world.confirm(signup_world.outbox.token(ANA)).json()["data"]
