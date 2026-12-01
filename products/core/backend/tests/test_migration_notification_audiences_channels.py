"""Migration notification_audiences_channels (notification audiences + per-audience channels on the shared recipient list).

Shape asserts only; the trigger + CHECKs run for real in the PGlite migration replay (noctus.dev.migration_replay)."""
from __future__ import annotations

import re
from pathlib import Path

from noctusai_lib.testing.migrations import migration_sql

SQL = migration_sql(Path(__file__).resolve().parents[1] / "migrations", "notification_audiences_channels")
FLAT = " ".join(SQL.split())


def test_catalog_gets_the_audience_as_data():
    assert "ALTER TABLE public.notification_kinds ADD COLUMN IF NOT EXISTS audiencia TEXT" in FLAT
    assert "CHECK (audiencia IS NULL OR audiencia IN ('cliente', 'interno'))" in FLAT


def test_internal_notices_can_never_be_whatsapp():
    assert "CHECK (canais_interno <@ ARRAY['email']::TEXT[])" in FLAT
    assert "CHECK (canais_cliente <@ ARRAY['whatsapp', 'email']::TEXT[])" in FLAT


def test_existing_rows_get_the_owner_defaults_and_new_rows_start_empty():
    assert "canais_cliente TEXT[] NOT NULL DEFAULT ARRAY['whatsapp']::TEXT[]" in FLAT
    assert "canais_interno TEXT[] NOT NULL DEFAULT ARRAY['email']::TEXT[]" in FLAT
    assert "ALTER COLUMN canais_cliente SET DEFAULT ARRAY[]::TEXT[]" in FLAT
    assert "ALTER COLUMN canais_interno SET DEFAULT ARRAY[]::TEXT[]" in FLAT


def test_a_recipient_needs_a_number_or_an_email():
    assert "ALTER COLUMN numero DROP NOT NULL" in FLAT
    assert "CHECK (numero IS NOT NULL OR email IS NOT NULL)" in FLAT
    assert "notification_owner_recipients_email_key ON public.notification_owner_recipients (email)" in FLAT


def test_channel_and_email_changes_are_events_without_addresses():
    for ev in ("'email_alterado'", "'canais_alterados'"):
        assert ev in FLAT
    assert "ADD COLUMN IF NOT EXISTS audiencia TEXT" in FLAT and "ADD COLUMN IF NOT EXISTS canais TEXT[]" in FLAT
    assert not re.search(r"notification_owner_recipient_events ADD COLUMN IF NOT EXISTS (email|numero)", FLAT)
    assert "SECURITY DEFINER" in FLAT


def test_no_personal_data_in_the_file():
    assert not re.search(r"\+?55\d{10,11}", SQL)
    assert not re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}", SQL)


def test_per_kind_choices_are_a_platform_table_guarded_and_evented():
    assert "CREATE TABLE IF NOT EXISTS public.notification_recipient_kind_canais" in FLAT
    assert "COMMENT ON TABLE public.notification_recipient_kind_canais IS 'tier:platform'" in FLAT
    assert "REVOKE ALL ON public.notification_recipient_kind_canais FROM PUBLIC, anon, authenticated" in FLAT
    assert "UNIQUE (recipient_id, product, kind)" in FLAT
    assert "REFERENCES public.notification_owner_recipients (id) ON DELETE CASCADE" in FLAT
    # an internal kind is never WhatsApp, even chosen for one person
    assert "v_audiencia = 'interno' AND 'whatsapp' = ANY (NEW.canais)" in FLAT
    for ev in ("'canais_tipo_alterados'", "'canais_tipo_padrao'"):
        assert ev in FLAT
    assert "ADD COLUMN IF NOT EXISTS product TEXT" in FLAT and "ADD COLUMN IF NOT EXISTS kind TEXT" in FLAT
    assert ("REVOKE EXECUTE ON FUNCTION public.notification_recipient_kind_canais_record_event() "
            "FROM PUBLIC, anon, authenticated") in FLAT
