"""
Tests for Team Router.

GET    /api/team
POST   /api/team/invite              (requires team:manage)
DELETE /api/team/{user_id}           (requires team:manage)
PATCH  /api/team/{user_id}/role      (requires team:manage)
GET    /api/team/invitations         (requires team:read)
DELETE /api/team/invitations/{id}    (requires team:manage)
POST   /api/team/accept-invite
"""
import pytest


# ---------------------------------------------------------------------------
# GET /api/team
# ---------------------------------------------------------------------------

class TestListMembers:
    def test_list_members_success(self, client):
        mock_sb = client.mock_supabase
        # The team is the ACTIVE org_memberships of the caller's org; the profile row supplies
        # identity (and is the caller's acting org via _get_user_profile).
        profile = {
            "id": "test-user-123",
            "org_id": "org-1",
            "org_role": "admin",
            "role": "admin",
            "nome": "Test User",
            "email": "test@example.com",
        }
        mock_sb.set_table_data("noctus_users", [profile])
        mock_sb.set_table_data("org_memberships", [
            {"user_id": "test-user-123", "org_id": "org-1", "org_role": "admin", "status": "active"},
        ])

        resp = client.get("/api/team")
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert isinstance(data, list)

    def test_list_members_profile_not_found(self, client):
        mock_sb = client.mock_supabase
        mock_sb.set_table_data("noctus_users", None)

        resp = client.get("/api/team")
        assert resp.status_code == 404

    def test_list_members_unauthenticated(self, unauth_client):
        resp = unauth_client.get("/api/team")
        assert resp.status_code == 401


# ---------------------------------------------------------------------------
# POST /api/team/invite (requires team:manage)
# ---------------------------------------------------------------------------

class TestInviteMember:
    def test_invite_success(self, admin_client):
        mock_sb = admin_client.mock_supabase
        # noctus_users is queried multiple times:
        #   1. _get_user_profile (.single) → admin profile
        #   2. existing-member check (.eq email) → must be empty
        #   3. inviter name lookup (.single) → admin profile
        mock_sb.set_team_caller_responses(
            {"id": "admin-user-456", "org_id": "org-1", "org_role": "admin", "role": "admin", "nome": "Admin"},
            [],  # no existing member with that email
            {"id": "admin-user-456", "nome": "Admin"},  # inviter name
        )
        # invitations is queried then inserted:
        #   1. pending-invite check → must be empty
        #   2. insert → returns the new invitation
        mock_sb.set_table_responses("invitations", [
            [],  # no pending invites
            [{"id": "inv-1", "email": "new@example.com", "role": "member", "status": "pending", "token": "mock-token"}],
        ])
        mock_sb.set_table_data("roles", [{"id": "r1", "slug": "member"}])
        mock_sb.set_table_data("organizations", {"id": "org-1", "nome": "Test Org"})

        resp = admin_client.post("/api/team/invite", json={
            "email": "new@example.com",
            "role": "member",
        })
        assert resp.status_code == 200
        # The token is the invitee's proof of e-mail; the inviter must not see it.
        assert "mock-token" not in resp.text

    def test_invite_without_permission(self, client):
        mock_sb = client.mock_supabase
        mock_sb.set_table_data("noctus_users", {
            "id": "test-user-123",
            "org_id": "org-1",
            "org_role": "member",
            "role": "user",
        })

        resp = client.post("/api/team/invite", json={
            "email": "new@example.com",
            "role": "member",
        })
        assert resp.status_code == 403

    def test_invite_missing_email(self, admin_client):
        resp = admin_client.post("/api/team/invite", json={
            "role": "member",
        })
        assert resp.status_code == 422


# ---------------------------------------------------------------------------
# DELETE /api/team/{user_id} (requires team:manage)
# ---------------------------------------------------------------------------

class TestRemoveMember:
    def test_remove_member_success(self, admin_client):
        mock_sb = admin_client.mock_supabase
        mock_sb.set_table_data("noctus_users", [
            {
                "id": "admin-user-456",
                "org_id": "org-1",
                "org_role": "admin",
                "role": "admin",
                "email": "admin@example.com",
            },
            {
                "id": "other-user-789",
                "org_id": "org-1",
                "org_role": "member",
                "role": "user",
                "email": "other@example.com",
            },
        ])
        mock_sb.set_table_data("org_memberships", [
            {"user_id": "other-user-789", "org_id": "org-1", "org_role": "member", "status": "active"},
        ])

        mock_sb.set_rpc_data("team_member_remove", {"personal_org_id": "mock-organizations-1"})

        resp = admin_client.delete("/api/team/other-user-789")
        assert resp.status_code == 200
        # org-1 is the target's ONLY membership: a personal org is created (D4) and handed over
        assert mock_sb.rpc_calls == [("team_member_remove", {
            "p_org_id": "org-1", "p_user_id": "other-user-789", "p_actor_id": "admin-user-456",
            "p_personal_org_id": "mock-organizations-1"})]

    def test_remove_self_rejected(self, admin_client):
        mock_sb = admin_client.mock_supabase
        mock_sb.set_table_data("noctus_users", {
            "id": "admin-user-456",
            "org_id": "org-1",
            "org_role": "admin",
            "role": "admin",
        })

        resp = admin_client.delete("/api/team/admin-user-456")
        assert resp.status_code == 400

    def test_remove_without_permission(self, client):
        mock_sb = client.mock_supabase
        mock_sb.set_table_data("noctus_users", {
            "id": "test-user-123",
            "org_id": "org-1",
            "org_role": "member",
            "role": "user",
        })

        resp = client.delete("/api/team/some-user")
        assert resp.status_code == 403


# ---------------------------------------------------------------------------
# PATCH /api/team/{user_id}/role (requires team:manage)
# ---------------------------------------------------------------------------

class TestChangeMemberRole:
    def test_change_role_success(self, admin_client):
        mock_sb = admin_client.mock_supabase
        mock_sb.set_table_data("noctus_users", [
            {"id": "admin-user-456", "org_id": "org-1", "org_role": "admin", "role": "admin"},
            {"id": "other-user", "org_id": "org-1", "org_role": "member", "email": "o@example.com"},
        ])
        mock_sb.set_table_data("org_memberships", [
            {"user_id": "other-user", "org_id": "org-1", "org_role": "member", "status": "active"},
        ])
        mock_sb.set_table_data("roles", [{"id": "r1", "slug": "admin"}])

        resp = admin_client.patch("/api/team/other-user/role", json={
            "role": "admin",
        })
        assert resp.status_code == 200

    def test_change_own_role_rejected(self, admin_client):
        mock_sb = admin_client.mock_supabase
        mock_sb.set_table_data("noctus_users", {
            "id": "admin-user-456",
            "org_id": "org-1",
            "org_role": "admin",
            "role": "admin",
        })

        resp = admin_client.patch("/api/team/admin-user-456/role", json={
            "role": "member",
        })
        assert resp.status_code == 400

    def test_promote_to_owner_rejected(self, admin_client):
        mock_sb = admin_client.mock_supabase
        mock_sb.set_table_data("noctus_users", {
            "id": "admin-user-456",
            "org_id": "org-1",
            "org_role": "admin",
            "role": "admin",
        })
        mock_sb.set_table_data("roles", [{"id": "r-owner", "slug": "owner"}])

        resp = admin_client.patch("/api/team/other-user/role", json={
            "role": "owner",
        })
        assert resp.status_code == 403

    def test_change_role_without_permission(self, client):
        mock_sb = client.mock_supabase
        mock_sb.set_table_data("noctus_users", {
            "id": "test-user-123",
            "org_id": "org-1",
            "org_role": "member",
            "role": "user",
        })

        resp = client.patch("/api/team/other-user/role", json={"role": "admin"})
        assert resp.status_code == 403

    def test_change_role_missing_role_field(self, admin_client):
        resp = admin_client.patch("/api/team/other-user/role", json={})
        assert resp.status_code == 422


# ---------------------------------------------------------------------------
# GET /api/team/invitations (requires team:read)
# ---------------------------------------------------------------------------

class TestListInvitations:
    def test_list_invitations_with_permission(self, admin_client):
        mock_sb = admin_client.mock_supabase
        mock_sb.set_table_data("noctus_users", {
            "id": "admin-user-456",
            "org_id": "org-1",
            "org_role": "admin",
            "role": "admin",
        })
        mock_sb.set_table_data("invitations", [
            {"id": "inv-1", "email": "invite@example.com", "role": "member", "status": "pending"},
        ])

        resp = admin_client.get("/api/team/invitations")
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert isinstance(data, list)

    def test_list_invitations_without_permission(self, client):
        mock_sb = client.mock_supabase
        mock_sb.set_table_data("noctus_users", {
            "id": "test-user-123",
            "org_id": "org-1",
            "org_role": "viewer",
            "role": "user",
        })

        resp = client.get("/api/team/invitations")
        assert resp.status_code == 403


# ---------------------------------------------------------------------------
# DELETE /api/team/invitations/{id} (requires team:manage)
# ---------------------------------------------------------------------------

class TestCancelInvitation:
    def test_cancel_invitation_success(self, admin_client):
        mock_sb = admin_client.mock_supabase
        mock_sb.set_table_data("noctus_users", {
            "id": "admin-user-456",
            "org_id": "org-1",
            "org_role": "admin",
            "role": "admin",
        })
        mock_sb.set_table_data("invitations", [
            {"id": "inv-1", "org_id": "org-1", "status": "pending"},
        ])

        resp = admin_client.delete("/api/team/invitations/inv-1")
        assert resp.status_code == 200

    def test_cancel_invitation_not_found(self, admin_client):
        mock_sb = admin_client.mock_supabase
        mock_sb.set_table_data("noctus_users", {
            "id": "admin-user-456",
            "org_id": "org-1",
            "org_role": "admin",
            "role": "admin",
        })
        mock_sb.set_table_data("invitations", None)

        resp = admin_client.delete("/api/team/invitations/nonexistent")
        assert resp.status_code == 404

    def test_cancel_invitation_without_permission(self, client):
        mock_sb = client.mock_supabase
        mock_sb.set_table_data("noctus_users", {
            "id": "test-user-123",
            "org_id": "org-1",
            "org_role": "member",
            "role": "user",
        })

        resp = client.delete("/api/team/invitations/inv-1")
        assert resp.status_code == 403


# ---------------------------------------------------------------------------
# POST /api/team/accept-invite
# ---------------------------------------------------------------------------

class TestAcceptInvite:
    def test_accept_invite_authenticated_new_profile(self, client):
        mock_sb = client.mock_supabase
        mock_sb.set_table_data("invitations", {
            "id": "inv-1",
            "org_id": "org-1",
            "email": "test@example.com",
            "role": "member",
            "status": "pending",
            "expires_at": "2099-01-01T00:00:00Z",
            "token": "valid-invite-token-abc",
        })
        mock_sb.set_table_data("noctus_users", None)

        resp = client.post("/api/team/accept-invite", json={
            "token": "valid-invite-token-abc",
            "nome": "New Member",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["message"] == "Convite aceito com sucesso"

    def test_accept_invite_first_time_invitee_under_real_single_semantics(self, client):
        """Regression 2026-10-12: a brand-new invitee has NO noctus_users row.

        Real PostgREST RAISES PGRST116 on `.single()` with 0 rows (→ global 404);
        the lenient mock returned data=None, so the test above stayed green while
        every first-time invitee got a bare 404 in prod. `strict_single` restores
        the real semantics.
        """
        mock_sb = client.mock_supabase
        mock_sb.strict_single = True
        self._invite(mock_sb, "test@example.com")
        mock_sb.set_table_data("noctus_users", [])

        resp = client.post("/api/team/accept-invite", json={"token": "tok", "nome": "Isadora"})
        assert resp.status_code == 200, resp.text
        assert resp.json()["data"] == {"org_id": "org-1", "role": "owner"}

    def _invite(self, mock_sb, email):
        mock_sb.set_table_data("invitations", {
            "id": "inv-1", "org_id": "org-1", "email": email, "role": "owner",
            "status": "pending", "expires_at": "2099-01-01T00:00:00Z", "token": "tok",
        })
        mock_sb.set_table_data("noctus_users", None)

    def test_accept_invite_email_mismatch_is_403(self, client):
        self._invite(client.mock_supabase, "someone-else@example.com")
        resp = client.post("/api/team/accept-invite", json={"token": "tok"})
        assert resp.status_code == 403
        assert "outro email" in resp.json().get("detail", resp.text)

    def test_accept_invite_email_match_is_case_and_space_insensitive(self, client):
        self._invite(client.mock_supabase, "  TEST@Example.COM ")
        resp = client.post("/api/team/accept-invite", json={"token": "tok"})
        assert resp.status_code == 200

    def test_accept_invite_unauthenticated_is_401_and_not_burned(self, unauth_client):
        mock_sb = unauth_client.mock_supabase
        self._invite(mock_sb, "test@example.com")
        resp = unauth_client.post("/api/team/accept-invite", json={"token": "tok", "nome": "X"})
        assert resp.status_code == 401
        assert not mock_sb.table("invitations").updated_payloads

    def test_accept_invite_invalid_token(self, client):
        mock_sb = client.mock_supabase
        mock_sb.set_table_data("invitations", None)

        resp = client.post("/api/team/accept-invite", json={
            "token": "invalid-token",
        })
        assert resp.status_code == 404

    def test_accept_invite_already_used(self, client):
        mock_sb = client.mock_supabase
        mock_sb.set_table_data("invitations", {
            "id": "inv-1",
            "org_id": "org-1",
            "email": "test@example.com",
            "role": "member",
            "status": "accepted",
            "expires_at": "2099-01-01T00:00:00Z",
            "token": "used-token",
        })

        resp = client.post("/api/team/accept-invite", json={
            "token": "used-token",
        })
        assert resp.status_code == 400

    def test_accept_invite_missing_token(self, client):
        resp = client.post("/api/team/accept-invite", json={})
        assert resp.status_code == 422
