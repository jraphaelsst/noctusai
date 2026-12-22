"""The tables of Supabase's `auth` schema that hold a way into a login, with their REAL table and column names.

Copied (names, types, NOT NULL, cascades) from the auth service's own migrations, github.com/supabase/auth/tree/master/migrations,
read 2026-12-22. `PgliteClient` stubs only `auth.users` + `auth.identities`; SQL that touches the rest runs this first."""
from __future__ import annotations

AUTH_LOGIN_TABLES_SQL = """
ALTER TABLE auth.users
    ADD COLUMN IF NOT EXISTS confirmation_token varchar(255), ADD COLUMN IF NOT EXISTS recovery_token varchar(255),
    ADD COLUMN IF NOT EXISTS email_change_token_new varchar(255), ADD COLUMN IF NOT EXISTS email_change varchar(255),
    ADD COLUMN IF NOT EXISTS email_change_sent_at timestamptz, ADD COLUMN IF NOT EXISTS email_change_token_current varchar(255) DEFAULT '',
    ADD COLUMN IF NOT EXISTS email_change_confirm_status smallint DEFAULT 0, ADD COLUMN IF NOT EXISTS phone_confirmed_at timestamptz,
    ADD COLUMN IF NOT EXISTS phone_change text DEFAULT '', ADD COLUMN IF NOT EXISTS phone_change_token varchar(255) DEFAULT '',
    ADD COLUMN IF NOT EXISTS phone_change_sent_at timestamptz, ADD COLUMN IF NOT EXISTS reauthentication_token varchar(255) DEFAULT '';
CREATE TABLE IF NOT EXISTS auth.sessions (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), user_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE);
CREATE TABLE IF NOT EXISTS auth.refresh_tokens (id bigserial PRIMARY KEY, token varchar(255), user_id varchar(255),
    session_id uuid REFERENCES auth.sessions(id) ON DELETE CASCADE);
CREATE TABLE IF NOT EXISTS auth.one_time_tokens (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), user_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    token_type text NOT NULL, token_hash text NOT NULL, relates_to text NOT NULL);
CREATE TABLE IF NOT EXISTS auth.mfa_factors (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), user_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    factor_type text NOT NULL, status text NOT NULL, secret text);
CREATE TABLE IF NOT EXISTS auth.flow_state (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), user_id uuid, auth_code text);
CREATE TABLE IF NOT EXISTS auth.webauthn_credentials (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), user_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE);
CREATE TABLE IF NOT EXISTS auth.oauth_authorizations (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), user_id uuid REFERENCES auth.users(id) ON DELETE CASCADE);
"""

__all__ = ["AUTH_LOGIN_TABLES_SQL"]
