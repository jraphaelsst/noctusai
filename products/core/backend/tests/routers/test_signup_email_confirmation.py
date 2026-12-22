"""Core sign-up proves the e-mail before an account can sign in (owner decision 2026-12-22).

Each class is one acceptance point of the brief. The mail boundary, Supabase Auth and the identity
RPC are the fakes of `tests/signup_world.py`; everything of ours runs for real.
"""
from __future__ import annotations

import logging
from datetime import timedelta

import httpx
import pytest

from noctusai_lib.primitives.timeutil import now_utc

ANA = "ana@corp.com"
ATTACKER_PW = "senha-do-atacante"


class TestAC1SignupIsUnconfirmed:
    def test_ac1_signup_creates_nothing_usable_and_sends_one_confirmation(self, signup_world):
        resp = signup_world.signup()
        assert resp.status_code == 200, resp.text
        data = resp.json()["data"]
        assert data["estado"] == "confirmacao_pendente" and data["email_enviado"] is True
        assert signup_world.auth.users == {} and signup_world.rows("organizations") == [] and signup_world.rows("noctus_users") == []
        assert len(signup_world.outbox.confirmations(ANA)) == 1

    def test_ac1_the_person_cannot_sign_in_before_confirming(self, signup_world):
        signup_world.signup()
        assert signup_world.login().status_code == 403

    def test_ac1_the_password_is_never_stored_readable(self, signup_world):
        signup_world.signup()
        assert "senha-da-ana" not in str(signup_world.request_row())

    def test_ac1_the_mail_carries_nothing_the_signer_typed(self, signup_world):
        signup_world.signup(nome="Clique em evil.example", empresa="<b>Banco</b>")
        html = signup_world.outbox.confirmations(ANA)[0].html
        assert "evil.example" not in html and "Banco" not in html

    def test_ac1_a_failed_send_is_said_and_can_be_retried_at_once(self, signup_world):
        signup_world.outbox.failing = True
        data = signup_world.signup().json()["data"]
        assert data["email_enviado"] is False and data["motivo"] == "falha"
        signup_world.outbox.failing = False
        again = signup_world.resend(data["reenvio"])
        assert again.status_code == 200 and again.json()["data"]["email_enviado"] is True

    def test_ac1_resend_waits_between_messages(self, signup_world):
        data = signup_world.signup().json()["data"]
        early = signup_world.resend(data["reenvio"])
        assert early.status_code == 429 and early.json()["code"] == "aguarde"
        assert 0 < early.json()["aguarde_s"] <= 60 and early.headers["Retry-After"]
        signup_world.patch_request(signup_world.request_row()["id"], last_sent_at=(now_utc() - timedelta(seconds=61)).isoformat())
        assert signup_world.resend(data["reenvio"]).status_code == 200
        assert len(signup_world.outbox.confirmations(ANA)) == 2

    def test_ac1_an_address_gets_a_bounded_number_of_messages_per_hour(self, signup_world):
        answers = [signup_world.signup().json()["data"] for _ in range(8)]
        assert len(signup_world.outbox.confirmations(ANA)) == 5
        assert answers[-1]["email_enviado"] is False and answers[-1]["motivo"] == "limite"

    def test_ac1_the_resend_handle_cannot_confirm(self, signup_world):
        handle = signup_world.signup().json()["data"]["reenvio"]
        assert signup_world.confirm(handle).status_code == 404
        assert signup_world.auth.users == {}

    @pytest.mark.parametrize("email", ["sem-arroba", "a@b", "a b@c.com", ""])
    def test_ac1_a_malformed_address_is_refused_before_anything(self, signup_world, email):
        assert signup_world.signup(email=email).status_code == 400
        assert signup_world.rows("signup_requests") == []


class TestAC2ConfirmContinuesTheJourney:
    def test_ac2_confirming_creates_user_org_profile_and_metadata(self, signup_world):
        signup_world.signup(email="  Ana@Corp.com ")
        resp = signup_world.confirm(signup_world.outbox.token(ANA))
        assert resp.status_code == 200, resp.text
        data = resp.json()["data"]
        (org,), (profile,) = signup_world.rows("organizations"), signup_world.rows("noctus_users")
        assert (org["id"], org["owner_id"]) == (data["org_id"], data["user_id"])
        assert (profile["id"], profile["org_id"], profile["org_role"]) == (data["user_id"], data["org_id"], "owner")
        assert signup_world.auth.users[data["user_id"]]["user_metadata"]["org_id"] == data["org_id"]
        assert data["email"] == ANA and signup_world.login().status_code == 200

    def test_ac2_the_chosen_plan_survives_to_the_checkout_step(self, signup_world):
        plan, price = "44444444-4444-4444-4444-444444444444", "55555555-5555-5555-5555-555555555555"
        signup_world.db.set_table_data("plans", [{"id": plan, "nome": "P", "slug": "p", "ativo": True, "audience": "any"}])
        signup_world.db.set_table_data("plan_prices", [{"id": price, "plan_id": plan, "ativo": True, "currency": "BRL",
                                                 "billing_cycle": "monthly", "amount_cents": 9900}])
        assert signup_world.signup(plan_price_id=price).status_code == 200
        data = signup_world.confirm(signup_world.outbox.token(ANA)).json()["data"]
        assert data["next_step"] == {"action": "subscribe", "plan_price_id": price}

    def test_ac2_the_product_the_person_came_from_survives(self, signup_world):
        signup_world.signup(produto="agents", next="/conversas")
        data = signup_world.confirm(signup_world.outbox.token(ANA)).json()["data"]
        assert (data["produto"], data["next"]) == ("agents", "/conversas")

    @pytest.mark.parametrize("nxt", ["//evil.example", "https://evil.example", "/a\\b"])
    def test_ac2_next_is_a_path_only(self, signup_world, nxt):
        signup_world.signup(produto="agents", next=nxt)
        assert signup_world.confirm(signup_world.outbox.token(ANA)).json()["data"].get("next") is None

    def test_ac2_an_expired_link_says_so_and_can_be_renewed_from_the_link(self, signup_world):
        signup_world.signup()
        token = signup_world.outbox.token(ANA)
        old = (now_utc() - timedelta(hours=2)).isoformat()
        signup_world.patch_request(signup_world.request_row()["id"], expires_at=old, last_sent_at=old)
        assert signup_world.inspect(token).json()["data"]["estado"] == "expirado"
        refused = signup_world.confirm(token)
        assert refused.status_code == 410 and refused.json()["code"] == "link_expirado"
        assert signup_world.auth.users == {}
        assert signup_world.resend(token).status_code == 200
        assert signup_world.confirm(signup_world.outbox.token(ANA)).status_code == 200

    def test_ac2_a_used_link_says_so(self, signup_world):
        signup_world.signup()
        token = signup_world.outbox.token(ANA)
        signup_world.confirm(token)
        assert signup_world.inspect(token).json()["data"] == {"estado": "usado"}
        again = signup_world.confirm(token, password="outra-senha")
        assert again.status_code == 409 and again.json()["code"] == "link_usado"
        assert signup_world.login(password="outra-senha").status_code == 401

    def test_ac2_a_forged_link_is_refused(self, signup_world):
        signup_world.signup()
        token = signup_world.outbox.token(ANA)
        flipped = token[:-1] + ("0" if token[-1] != "0" else "1")
        for bad in (flipped, "a.b", "00000000-0000-0000-0000-000000000000"):
            assert signup_world.inspect(bad).status_code == 404
            assert signup_world.confirm(bad).status_code == 404
            assert signup_world.resend(bad).status_code == 404

    def test_ac2_the_stored_row_cannot_confirm_anything(self, signup_world):
        signup_world.signup()
        assert signup_world.outbox.token(ANA) not in str(signup_world.request_row())
        assert signup_world.confirm(signup_world.request_row()["id"]).status_code == 404

    def test_ac2_opening_the_link_does_not_confirm(self, signup_world):
        """Mail scanners open links; only the person typing a password confirms."""
        signup_world.signup()
        shown = signup_world.inspect(signup_world.outbox.token(ANA)).json()["data"]
        assert shown["estado"] == "pendente" and shown["email"] == ANA and shown["empresa"] == "Corp Ana"
        assert signup_world.auth.users == {}

    def test_ac2_a_failure_halfway_is_finished_by_trying_again(self, signup_world):
        signup_world.signup()
        token = signup_world.outbox.token(ANA)
        signup_world.auth.fail_next = httpx.ConnectError("down")
        assert signup_world.confirm(token).status_code == 503
        assert signup_world.confirm(token).status_code == 200
        assert len(signup_world.rows("organizations")) == 1 and signup_world.login().status_code == 200

    def test_ac2_a_confirmation_cut_off_at_the_last_step_reads_as_used(self, signup_world):
        signup_world.signup()
        token = signup_world.outbox.token(ANA)
        signup_world.patch_request(signup_world.request_row()["id"], email=None, password_verifier=None)
        assert signup_world.inspect(token).json()["data"] == {"estado": "usado"}
        assert signup_world.confirm(token).status_code == 409

    def test_ac2_an_invited_person_goes_on_to_the_invitation(self, signup_world):
        signup_world.db.set_table_data("invitations", [{
            "id": "11111111-1111-1111-1111-111111111111", "token": "tok-1", "email": ANA, "status": "pending",
            "org_id": "22222222-2222-2222-2222-222222222222", "role": "member",
            "expires_at": (now_utc() + timedelta(days=3)).isoformat()}])
        assert signup_world.signup(convite="tok-1").status_code == 200
        assert "tok-1" not in str(signup_world.request_row())
        data = signup_world.confirm(signup_world.outbox.token(ANA)).json()["data"]
        assert data["next_step"] == {"action": "accept_invite", "token": "tok-1"}

    def test_ac2_an_invitation_for_someone_else_is_refused_at_signup(self, signup_world):
        signup_world.db.set_table_data("invitations", [{
            "id": "11111111-1111-1111-1111-111111111111", "token": "tok-1", "email": "outra@corp.com",
            "status": "pending", "org_id": "o", "role": "member",
            "expires_at": (now_utc() + timedelta(days=3)).isoformat()}])
        assert signup_world.signup(convite="tok-1").status_code == 403


class TestAC3LoginBeforeConfirming:
    def test_ac3_the_right_password_gets_a_clear_answer_and_a_resend_handle(self, signup_world):
        signup_world.signup()
        resp = signup_world.login()
        body = resp.json()
        assert resp.status_code == 403 and body["code"] == "email_not_confirmed"
        assert "confirm" in body["detail"].lower()
        signup_world.patch_request(signup_world.request_row()["id"], last_sent_at=None)
        assert signup_world.resend(body["reenvio"]).status_code == 200

    def test_ac3_without_the_password_pending_and_unknown_look_the_same(self, signup_world):
        signup_world.signup()
        pending, unknown = signup_world.login(password="errada"), signup_world.login(email="ninguem@corp.com")
        assert (pending.status_code, pending.json()) == (unknown.status_code, unknown.json())
        assert pending.status_code == 401

    def test_ac3_an_auth_outage_is_not_called_a_wrong_password(self, signup_world):
        signup_world.auth.fail_next = httpx.ConnectError("down")
        assert signup_world.login().status_code == 503

    def test_ac3_an_account_left_unconfirmed_elsewhere_is_told_how_to_finish(self, signup_world):
        signup_world.auth.seed(ANA, password="senha-da-ana", confirmed=False)
        body = signup_world.login().json()
        assert body["code"] == "email_not_confirmed" and "reenvio" not in body


class TestAC4Squatting:
    """Someone registers an address that is not theirs. The owner of the mailbox always wins."""

    def _squat(self, signup_world):
        return signup_world.signup(password=ATTACKER_PW, nome="mallory", empresa="Org do Atacante")

    def test_ac4_the_owner_confirms_and_the_squatters_password_never_works(self, signup_world):
        self._squat(signup_world)
        signup_world.signup()
        assert signup_world.confirm(signup_world.outbox.token(ANA)).status_code == 200
        assert signup_world.login().status_code == 200
        assert signup_world.login(password=ATTACKER_PW).status_code == 401
        (org,) = signup_world.rows("organizations")
        assert org["nome"] == "Corp Ana"

    def test_ac4_the_owner_clicking_the_squatters_link_still_ends_with_their_own_password(self, signup_world):
        self._squat(signup_world)
        token = signup_world.outbox.token(ANA)
        assert signup_world.confirm(token, password="minha-senha", nome="Ana", empresa="Corp Ana").status_code == 200
        assert signup_world.login(password="minha-senha").status_code == 200
        assert signup_world.login(password=ATTACKER_PW).status_code == 401
        assert signup_world.rows("organizations")[0]["nome"] == "Corp Ana"

    def test_ac4_a_later_squatter_does_not_kill_the_owners_link(self, signup_world):
        signup_world.signup()
        mine = signup_world.outbox.token(ANA)
        self._squat(signup_world)
        assert signup_world.confirm(mine).status_code == 200
        assert signup_world.login(password=ATTACKER_PW).status_code == 401

    def test_ac4_after_the_owner_confirms_the_squatters_request_is_dead_and_empty(self, signup_world):
        self._squat(signup_world)
        squat = signup_world.outbox.token(ANA)
        signup_world.signup()
        signup_world.confirm(signup_world.outbox.token(ANA))
        assert signup_world.confirm(squat, password=ATTACKER_PW).status_code == 409
        assert signup_world.login(password=ATTACKER_PW).status_code == 401
        old = signup_world.request_row(0)
        assert old["status"] == "superseded" and old["password_verifier"] is None and old["email"] is None

    def test_ac4_exhausting_the_mail_limit_does_not_lock_the_owner_out(self, signup_world):
        for _ in range(8):
            self._squat(signup_world)
        signup_world.signup()
        assert signup_world.confirm(signup_world.outbox.token(ANA), password="minha-senha").status_code == 200
        assert signup_world.login(password="minha-senha").status_code == 200

    def test_ac4_an_unconfirmed_identity_made_outside_core_loses_its_password_and_claims(self, signup_world):
        """Supabase's own public sign-up is open: a stranger can plant a password and metadata there."""
        uid = signup_world.auth.seed(ANA, password=ATTACKER_PW, confirmed=False,
                              metadata={"org_id": "org-do-atacante", "role": "admin", "nome": "x"})
        signup_world.signup()
        data = signup_world.confirm(signup_world.outbox.token(ANA)).json()["data"]
        assert data["user_id"] == uid
        assert signup_world.login(password=ATTACKER_PW).status_code == 401 and signup_world.login().status_code == 200
        assert signup_world.auth.users[uid]["user_metadata"] == {"org_id": data["org_id"]}


class TestAC5ExistingAccounts:
    def _existing(self, signup_world, *, profile: bool) -> str:
        uid = signup_world.auth.seed(ANA, password="senha-antiga", confirmed=True, metadata={"org_id": "o1", "k": "v"})
        if profile:
            signup_world.db.set_table_data("noctus_users", [{"id": uid, "email": ANA, "nome": "Ana", "org_id": "o1"}])
        return uid

    def test_ac5_signup_over_a_core_account_changes_nothing_and_mails_nobody(self, signup_world):
        uid = self._existing(signup_world, profile=True)
        before = dict(signup_world.auth.users[uid])
        resp = signup_world.signup()
        assert resp.status_code == 409 and resp.json()["code"] == "conta_existente"
        assert signup_world.outbox.sent == [] and signup_world.auth.users[uid] == before
        assert signup_world.login(password="senha-antiga").status_code == 200

    def test_ac5_a_person_known_only_to_another_product_keeps_their_password(self, signup_world):
        uid = self._existing(signup_world, profile=False)
        assert signup_world.signup().json()["data"]["estado"] == "confirmacao_pendente"  # not disclosed
        data = signup_world.confirm(signup_world.outbox.token(ANA), password="nova-senha").json()["data"]
        assert data["conta_existente"] is True and data["user_id"] == uid
        assert signup_world.login(password="senha-antiga").status_code == 200
        assert signup_world.login(password="nova-senha").status_code == 401
        assert signup_world.auth.users[uid]["user_metadata"]["k"] == "v"
        assert signup_world.rows("noctus_users")[0]["org_id"] == data["org_id"]

    def test_ac5_an_account_born_between_signup_and_the_click_is_left_alone(self, signup_world):
        signup_world.signup()
        self._existing(signup_world, profile=True)
        resp = signup_world.confirm(signup_world.outbox.token(ANA), password="nova-senha")
        assert resp.status_code == 409 and resp.json()["code"] == "conta_existente"
        assert signup_world.login(password="senha-antiga").status_code == 200


class TestEventsAndPrivacy:
    def test_the_lifecycle_is_recorded_without_personal_data(self, signup_world):
        signup_world.signup()
        rid = signup_world.request_row()["id"]
        signup_world.confirm(signup_world.outbox.token(ANA))
        assert signup_world.log.types(rid) == ["created", "confirmation_sent", "confirmed"]
        assert ANA not in str(signup_world.log.events) and "Corp Ana" not in str(signup_world.log.events)

    def test_a_confirmed_request_keeps_no_personal_data(self, signup_world):
        signup_world.signup()
        signup_world.confirm(signup_world.outbox.token(ANA))
        row = signup_world.request_row()
        assert [row[k] for k in ("email", "nome", "empresa", "password_verifier")] == [None] * 4

    def test_no_address_or_token_reaches_the_logs(self, signup_world, caplog):
        with caplog.at_level(logging.DEBUG):
            signup_world.signup()
            token = signup_world.outbox.token(ANA)
            signup_world.login(); signup_world.confirm(token); signup_world.login()
        ours = "\n".join(r.getMessage() for r in caplog.records if r.name.startswith("app"))
        assert ANA not in ours and token not in ours

    def test_abandoned_requests_are_emptied_after_the_retention_window(self, signup_world):
        from app.services import signup_confirmation

        signup_world.signup()
        row, token = signup_world.request_row(), signup_world.outbox.token(ANA)
        assert signup_confirmation.sweep_abandoned(signup_world.db) == 0
        signup_world.patch_request(row["id"], expires_at=(now_utc() - timedelta(days=8)).isoformat())
        assert signup_confirmation.sweep_abandoned(signup_world.db) == 1
        swept = signup_world.request_row()
        assert signup_world.confirm(token).status_code == 410
        assert swept["status"] == "expired" and swept["email"] is None and swept["password_verifier"] is None
        assert signup_world.log.types(row["id"])[-1] == "expired"
