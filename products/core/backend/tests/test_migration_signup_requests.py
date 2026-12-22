"""Migration 136 on a real Postgres (PGlite): the identity lookup, the closed-row guard, the event log."""
from __future__ import annotations

from pathlib import Path

import pytest
from noctusai_lib.domain.transition_log import transition_log_migration
from noctusai_lib.testing.migrations import migration_sql
from noctusai_lib.testing.pglite import PgliteClient, PgliteError, pglite_replay_skipif

from app.services.lifecycle_logs import SIGNUP_REQUEST_LOG

SQL = migration_sql(Path(__file__).resolve().parents[1] / "migrations", "signup_requests")
RID, ORG = "10000000-0000-0000-0000-000000000001", "20000000-0000-0000-0000-000000000001"


def test_transition_log_block_is_the_seed_render_verbatim():
    assert transition_log_migration(SIGNUP_REQUEST_LOG, header=True).strip() in SQL


def test_table_is_service_role_only_and_declares_its_tier():
    assert "REVOKE ALL ON public.signup_requests FROM PUBLIC, anon, authenticated" in SQL
    assert "COMMENT ON TABLE public.signup_requests IS 'tier:platform'" in SQL


@pytest.fixture
def pg():
    db = PgliteClient("public")
    db.exec("CREATE TABLE IF NOT EXISTS public.noctus_users (id UUID PRIMARY KEY, email TEXT)")
    db.exec(SQL)
    db.exec(SQL)  # idempotent
    yield db
    db.close()


@pytest.mark.skipif(**pglite_replay_skipif())
class TestOnRealPostgres:
    def test_signup_identity_answers_state_and_never_guesses(self, pg):
        assert pg.rpc("signup_identity", {"p_email": "x@y.com"}).execute().data is None
        uid = "30000000-0000-0000-0000-000000000001"
        pg.exec("INSERT INTO auth.users (id, email, raw_user_meta_data) VALUES "
                f"('{uid}', 'ana@corp.com', '{{\"org_id\": \"x\", \"role\": \"admin\"}}')")
        got = pg.rpc("signup_identity", {"p_email": " Ana@Corp.com "}).execute().data
        assert (got["user_id"], got["confirmed"], got["has_profile"]) == (uid, False, False)
        assert sorted(got["metadata_keys"]) == ["org_id", "role"]
        pg.exec(f"UPDATE auth.users SET email_confirmed_at = now(); INSERT INTO public.noctus_users VALUES ('{uid}', 'e')")
        got = pg.rpc("signup_identity", {"p_email": "ana@corp.com"}).execute().data
        assert got["confirmed"] is True and got["has_profile"] is True

    def test_only_the_service_role_may_call_or_read(self, pg):
        (row,) = pg.query("SELECT has_function_privilege('anon', 'public.signup_identity(text)', 'execute') a, "
                          "has_function_privilege('authenticated', 'public.signup_identity(text)', 'execute') b, "
                          "has_table_privilege('authenticated', 'public.signup_requests', 'select') c, "
                          "has_function_privilege('service_role', 'public.signup_identity(text)', 'execute') d")
        assert (row["a"], row["b"], row["c"], row["d"]) == (False, False, False, True)

    def test_a_closed_request_cannot_keep_the_address_or_the_verifier(self, pg):
        pg.exec("INSERT INTO public.signup_requests (id, org_id, email, nome, empresa, password_verifier, link_digest, resend_digest, expires_at) "
                f"VALUES ('{RID}', '{ORG}', 'ana@corp.com', 'Ana', 'Corp', 'abc', 'l', 'r', now())")
        with pytest.raises(PgliteError, match="signup_requests_closed_keeps_no_secret"):
            pg.exec("UPDATE public.signup_requests SET status = 'confirmed'")
        pg.exec("UPDATE public.signup_requests SET email = NULL, password_verifier = NULL")
        assert pg.rpc("signup_request_record_created", {
            "p_org": ORG, "p_key": {"entity_id": RID}, "p_data": {}, "p_actor_id": None, "p_actor_kind": "system"}).execute().data["status"] == "ok"
