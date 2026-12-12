"""Authoring-time helpers for canonical SQL DDL the platform reuses.

Pure string emission — no IO, no DB access. Use these in migration files
and the scaffold tool so the SECURITY DEFINER / search_path / updated_at /
RLS subquery conventions can't drift across products.

The shapes here mirror what every product schema currently authors by
hand. They are *authoring-time* helpers — existing migration files are
authoritative replay logs and MUST stay verbatim per the
"MCP migrations mirror the file" rule. Use these in:
- New migrations being authored fresh.
- The product-scaffold tool that bootstraps a new product's schema.

Adopted 2026-05-01 by `projects/sql-templates-absorption/` (Wave A of
the first-batch absorptions queue).
"""
from __future__ import annotations

from typing import Iterable


def set_search_path(*schemas: str) -> str:
    """Emit ``SET search_path = <schemas>, public`` — schema-lock prelude.

    Used inside a SECURITY DEFINER function declaration to pin name
    resolution. Always trails with ``, public`` automatically because
    every adopter follows that convention.

        >>> set_search_path("erp")
        'SET search_path = erp, public'
        >>> set_search_path("therapy", "core")
        'SET search_path = therapy, core, public'

    Raises ``ValueError`` if no schema is provided — calling
    ``set_search_path()`` with no args is always a bug.
    """
    if not schemas:
        raise ValueError("set_search_path requires at least one schema")
    parts = [*schemas, "public"]
    return f"SET search_path = {', '.join(parts)}"


def updated_at_function(
    schema: str,
    function_name: str = "set_updated_at",
) -> str:
    """Emit the canonical auto-touch helper function for ``<schema>``.

    Every schema needs exactly one of these — invoked by every
    ``BEFORE UPDATE`` trigger that wants ``updated_at`` to track the
    last modification. The function is SECURITY DEFINER + search-path
    locked so it works correctly when called by RLS-enforced clients.

        >>> print(updated_at_function("erp"))
        CREATE OR REPLACE FUNCTION erp.set_updated_at()
        RETURNS TRIGGER
        LANGUAGE plpgsql SECURITY DEFINER SET search_path = erp, public
        AS $$ BEGIN NEW.updated_at = now(); RETURN NEW; END; $$;

    The default ``function_name="set_updated_at"`` matches therapy /
    daily-life / personal-finance / mailing. ERP's first migration
    used ``update_updated_at_column`` — pass it explicitly there.
    """
    return (
        f"CREATE OR REPLACE FUNCTION {schema}.{function_name}()\n"
        f"RETURNS TRIGGER\n"
        f"LANGUAGE plpgsql SECURITY DEFINER SET search_path = {schema}, public\n"
        f"AS $$ BEGIN NEW.updated_at = now(); RETURN NEW; END; $$;"
    )


def updated_at_trigger(
    schema: str,
    table: str,
    function_name: str = "set_updated_at",
    trigger_name: str | None = None,
) -> str:
    """Emit a ``BEFORE UPDATE`` trigger that calls ``<schema>.<function_name>``.

    ``trigger_name`` defaults to ``set_updated_at_<table>`` (the
    convention every adopter follows). Override only when the table
    name collides with a reserved identifier or the schema-wide
    naming convention demands something else.

        >>> print(updated_at_trigger("therapy", "clinics"))
        CREATE OR REPLACE TRIGGER set_updated_at_clinics
            BEFORE UPDATE ON therapy.clinics
            FOR EACH ROW EXECUTE FUNCTION therapy.set_updated_at();
    """
    name = trigger_name or f"set_updated_at_{table}"
    return (
        f"CREATE OR REPLACE TRIGGER {name}\n"
        f"    BEFORE UPDATE ON {schema}.{table}\n"
        f"    FOR EACH ROW EXECUTE FUNCTION {schema}.{function_name}();"
    )


def service_role_bypass(table: str, schema: str = "public") -> str:
    """Emit the canonical ``service_role_bypass`` policy for one table.

    Keeper-detector coupling: the platform's
    ``check_admin_endpoint_service_role_bypass`` detector (CLI ``--review``)
    searches each migration for a policy whose *literal name* is
    ``service_role_bypass``. Equivalent policies under different names
    are flagged as defense-in-depth gaps even when they work at runtime —
    so the literal name MUST be preserved by every caller. Renaming the
    policy re-opens every keeper finding for that table.

    Output shape mirrors ``products/therapy-platform/backend/migrations/
    001_therapy_platform.sql:846+`` — the canonical reference adopter.
    Byte-equal output is verified in the test suite.

    Args:
        table: Table name within ``schema`` (e.g. ``"clinics"``).
        schema: Schema-qualifying the table. Defaults to ``"public"``
            (matches the few core tables that don't use a product-private
            schema). Pass the product schema for every real adopter
            (``"therapy"``, ``"erp"``, ``"social_wiring"``, ...). Dashed schema
            names (``"personal-finance"``) pass through unchanged —
            Postgres-quoting is the caller's responsibility upstream.

    Returns:
        A single-line ``CREATE POLICY`` string terminated with ``;``. No
        trailing newline — callers compose with ``"\n"``-joined sections.

    Example::

        >>> service_role_bypass("clinics", schema="therapy")
        'CREATE POLICY "service_role_bypass" ON therapy.clinics FOR ALL TO service_role USING (true) WITH CHECK (true);'

    Raises:
        ValueError: If ``table`` or ``schema`` is empty / all-whitespace.
    """
    if not table or not table.strip():
        raise ValueError("service_role_bypass requires a non-empty table")
    if not schema or not schema.strip():
        raise ValueError("service_role_bypass requires a non-empty schema")
    return (
        f'CREATE POLICY "service_role_bypass" ON {schema}.{table} '
        f"FOR ALL TO service_role USING (true) WITH CHECK (true);"
    )


def rls_subquery_policy(
    schema: str,
    table: str,
    policy_name: str,
    command: str,
    using: str | None = None,
    with_check: str | None = None,
    to_role: str = "authenticated",
) -> str:
    """Emit a ``CREATE POLICY`` that uses the ``(SELECT auth.uid())`` subquery shape.

    Why subquery? Postgres planner evaluates ``(SELECT auth.uid())``
    once per query, not per row — meaningful speedup on large tables.
    Plain ``auth.uid()`` re-evaluates per row. This is the platform
    standard documented in ``KB § PATTERNS/database-rls.md``.

    Args:
        schema: Schema-qualifying the table (``erp``, ``therapy``, ...).
        table: Table name within the schema.
        policy_name: Name of the policy. Quoted in output.
        command: One of ``SELECT``, ``INSERT``, ``UPDATE``, ``DELETE``,
            ``ALL``. Case-insensitive.
        using: ``USING`` clause body (without the keyword). Required
            for SELECT/UPDATE/DELETE/ALL; optional for INSERT.
        with_check: ``WITH CHECK`` clause body. Required for
            INSERT/UPDATE; optional for ALL.
        to_role: Role the policy applies to. Defaults to
            ``authenticated`` — the platform default. Pass
            ``"anon"`` for a deny-policy on unauthenticated traffic.

    Caller is responsible for using the canonical subquery shape in
    the ``using`` / ``with_check`` strings. Example:

        >>> print(rls_subquery_policy(
        ...     "erp", "metas", "metas_select", "SELECT",
        ...     using="(SELECT auth.uid()) = usuario_id",
        ... ))
        CREATE POLICY "metas_select" ON erp.metas FOR SELECT TO authenticated
          USING ((SELECT auth.uid()) = usuario_id);
    """
    cmd = command.strip().upper()
    valid = {"SELECT", "INSERT", "UPDATE", "DELETE", "ALL"}
    if cmd not in valid:
        raise ValueError(
            f"command must be one of {sorted(valid)}; got {command!r}"
        )
    if using is None and with_check is None:
        raise ValueError(
            "rls_subquery_policy needs at least one of `using` or `with_check`"
        )
    if cmd == "INSERT" and with_check is None:
        raise ValueError("INSERT policies require `with_check`")
    if cmd in {"SELECT", "DELETE"} and using is None:
        raise ValueError(f"{cmd} policies require `using`")

    lines = [f'CREATE POLICY "{policy_name}" ON {schema}.{table} FOR {cmd} TO {to_role}']
    if using is not None:
        lines.append(f"  USING ({using})")
    if with_check is not None:
        # Append `WITH CHECK` to the previous line if no USING, otherwise on its own line.
        suffix = f"  WITH CHECK ({with_check})"
        lines.append(suffix)
    return "\n".join(lines) + ";"


def private_org_bucket_sql(
    bucket: str,
    *,
    comment: str = "Private bucket; object RLS keys on the org_id first path segment.",
    service_only: bool = False,
    file_size_limit: int | None = None,
    allowed_mime_types: tuple[str, ...] | None = None,
) -> str:
    """Emit a PRIVATE storage bucket + per-org object RLS (first key segment = ``org_id``).

    Policy names on ``storage.objects`` are global to that table, so each is
    bucket-qualified -- two organs' buckets must not replace each other's
    policies. Re-runnable (``ON CONFLICT DO NOTHING``, ``DROP POLICY IF
    EXISTS``). Used by ``card_hub`` and ``commerce``; byte-pinned by the
    card-hub SQL tests.

    ``service_only=True`` is for buckets only the backend (service-role client) touches: NO ``authenticated`` object
    policy is created, any previously-generated one is dropped (re-runnable closure), and ``file_size_limit`` /
    ``allowed_mime_types`` are enforced on the bucket row (UPDATE, so an already-created bucket is tightened too).
    The default mode is byte-identical to the historical output.
    """
    predicate = (
        f"bucket_id = '{bucket}' AND (storage.foldername(name))[1] = (SELECT public.current_org_id())::text"
    )
    parts = [
        f"INSERT INTO storage.buckets (id, name, public)\nVALUES ('{bucket}', '{bucket}', false)\nON CONFLICT (id) DO NOTHING;"
    ]
    if service_only and (file_size_limit is not None or allowed_mime_types is not None):
        sets = []
        if file_size_limit is not None:
            sets.append(f"file_size_limit = {int(file_size_limit)}")
        if allowed_mime_types is not None:
            mimes = ", ".join(f"'{m}'" for m in allowed_mime_types)
            sets.append(f"allowed_mime_types = ARRAY[{mimes}]::text[]")
        parts.append(f"UPDATE storage.buckets SET {', '.join(sets)} WHERE id = '{bucket}';")
    for cmd, using, with_check in (
        ("SELECT", predicate, None),
        ("INSERT", None, predicate),
        ("UPDATE", predicate, None),
        ("DELETE", predicate, None),
    ):
        name = f"{bucket}_storage_{cmd.lower()}"
        parts.append(f'DROP POLICY IF EXISTS "{name}" ON storage.objects;')
        if service_only:
            continue
        parts.append(rls_subquery_policy("storage", "objects", name, cmd, using=using, with_check=with_check))
    service_name = f"{bucket}_storage_service"
    parts.append(f'DROP POLICY IF EXISTS "{service_name}" ON storage.objects;')
    parts.append(
        rls_subquery_policy(
            "storage",
            "objects",
            service_name,
            "ALL",
            using=f"bucket_id = '{bucket}'",
            with_check=f"bucket_id = '{bucket}'",
            to_role="service_role",
        )
    )
    return f"-- {comment}\n" + "\n".join(parts)


# ---------------------------------------------------------------------------
# Org-identity functions — the ONE definition behind every org-scoped RLS
# policy in every schema (SEC-2 customer-role isolation, 2026-09-28).
# ---------------------------------------------------------------------------
#
# `public.current_org_id()` (and its core twin `current_user_org_id()`) is
# re-declared by `CREATE OR REPLACE` in MANY migration chains — every
# product's 001, the template's 001_seed.sql, core 001/035, and each forward
# migration that touches it. They all write the same shared `public`
# function, so on a fresh environment the LAST chain applied wins: one
# stale copy anywhere silently reverts the whole fleet. The rendering below
# is therefore the only allowed body, and keeper
# `check_org_identity_function_parity` fails any migration whose
# re-declaration differs from it.
#
# Customers (`CUSTOMER_ORG_ROLES`, e.g. `membro`) get NULL from
# `current_org_id()` — so every `org_id = public.current_org_id()` policy
# denies them at once, in every schema, without touching a single policy.
# A product that genuinely serves customers keys its customer-facing
# policies on `public.current_customer_org_id()` instead (non-NULL ONLY for
# a customer), never on `current_org_id()`.

#: Every shared org-identity function the parity keeper polices.
ORG_IDENTITY_FUNCTION_NAMES: tuple[str, ...] = (
    "current_org_id",
    "current_user_org_id",
    "current_org_role",
    "is_customer",
    "current_customer_org_id",
)


#: Org-picker RLS helpers (core 070) the parity keeper polices alongside the
#: functions above. A SEPARATE tuple on purpose: ``org_identity_functions_sql()``
#: embeds every ``ORG_IDENTITY_FUNCTION_NAMES`` member in forward migrations of
#: any chain, while these read ``platform_org_selections`` (core 070 only).
#: ``current_org_id_for(p_schema)`` is the ONLY org-picker-aware helper; the
#: functions above stay HOME-ONLY forever (public tables / storage / realtime
#: never act-as). KB § PATTERNS/backend/tenancy-license-gate.md § Platform org picker.
ORG_PICKER_FUNCTION_NAMES: tuple[str, ...] = ("current_org_id_for",)


def customer_roles_sql_array(customer_roles: Iterable[str] | None = None) -> str:
    """``ARRAY['membro', ...]`` rendered from ``CUSTOMER_ORG_ROLES`` (sorted,
    so the rendering is deterministic).

    ``customer_roles`` overrides the source set — used ONLY by the parity
    keeper, which loads this module straight from a worktree's file and
    must not import whichever ``noctusai_lib`` the interpreter happens to
    resolve (the primary checkout's, from a worktree).
    """
    if customer_roles is None:
        from noctusai_lib.primitives.roles import CUSTOMER_ORG_ROLES

        customer_roles = CUSTOMER_ORG_ROLES
    return "ARRAY[" + ", ".join(f"'{r}'" for r in sorted(customer_roles)) + "]"


def _org_fn(name: str, returns: str, body: str) -> str:
    return (
        f"CREATE OR REPLACE FUNCTION public.{name}()\n"
        f"  RETURNS {returns}\n"
        "  LANGUAGE sql\n"
        "  STABLE SECURITY DEFINER\n"
        "  SET search_path TO 'public'\n"
        "AS $f$\n"
        f"{body}\n"
        "$f$;"
    )


def _org_picker_fn_sql(roles: str) -> str:
    """Canonical ``public.current_org_id_for(p_schema text)`` — the product-policy
    opt-in (``(SELECT public.current_org_id_for('<schema>'))``) for the platform org
    picker. Staff (``noctus_users.role='admin'`` AND home org ``is_platform``) with a
    LIVE selection for the product whose ``db_schema = p_schema``, bound to THIS login
    (``session_id`` claim), aal2 when the product's ``org_picker_requires_mfa`` (core 073),
    target still licensed, and (optional narrowing)
    ``x-noctus-acting-org`` equal to the target, resolve to the target org. A staff
    request whose pin header is present and DIFFERENT from the result (target or home
    fall-through) is DENIED (NULL) -- a stale tab never reads/writes the wrong org.
    Staff on a ready product with NO valid live selection whose token satisfies the
    product's MFA rule are DENIED (NULL, core 078 -- every entry is a choice, the SQL
    mirror of ``resolve_effective_org``'s 409 ``org_selection_required``); an aal1 token
    on a product that requires 2FA keeps the home org (the resolver's MFA path).

    MEMBERS (multi-org S3 + S4b, owner decisions 2026-10-13 Q1 and 2026-10-14 D1/D5) on a
    picker-ready product: an ELIGIBLE org is an ACTIVE non-customer ``org_memberships`` row
    whose org is licensed for the product and that is not blocked for this user x product
    (``org_member_product_access``, D5). A live selection -- same login binding, auth session
    alive -- resolves ONLY while its target is eligible (re-checked on every call; nothing in
    the JWT). Without a valid selection: >=2 eligible orgs -> NULL (the choice is required on
    every entry, D1), exactly one -> that org silently, none -> the home rule. No aal2 for
    members (Q1). The pin header only NARROWS (a mismatch DENIES, never widens). EVERYONE else
    resolves the home rule (customers excluded → NULL); the home org must itself be an ACTIVE
    membership -- a user removed from the org their profile still names never falls back to
    the org they were removed from -- and is never served to a user blocked from the product
    owning ``p_schema`` there (D5)."""
    return (
        "CREATE OR REPLACE FUNCTION public.current_org_id_for(p_schema text)\n"
        "  RETURNS uuid\n"
        "  LANGUAGE plpgsql\n"
        "  STABLE SECURITY DEFINER\n"
        "  SET search_path TO 'public'\n"
        "AS $f$\n"
        "DECLARE\n"
        "  v_uid      uuid := auth.uid();\n"
        "  v_claims   jsonb := auth.jwt();\n"
        "  v_home     uuid;\n"
        "  v_org_role text;\n"
        "  v_role     text;\n"
        "  v_target   uuid;\n"
        "  v_pid      uuid;\n"
        "  v_n        integer;\n"
        "  v_hdr      text;\n"
        "BEGIN\n"
        "  SELECT u.org_id, u.org_role, u.role INTO v_home, v_org_role, v_role\n"
        "    FROM public.noctus_users u WHERE u.id = v_uid;\n"
        "  IF NOT FOUND THEN\n"
        "    RETURN NULL;\n"
        "  END IF;\n"
        "  BEGIN\n"
        "    v_hdr := NULLIF(btrim(NULLIF(current_setting('request.headers', true), '')::json\n"
        "                          ->> 'x-noctus-acting-org'), '');\n"
        "  EXCEPTION WHEN OTHERS THEN\n"
        "    v_hdr := NULL;\n"
        "  END;\n"
        "  IF v_role = 'admin' AND p_schema IS NOT NULL AND v_org_role IN ('owner', 'admin')\n"
        "     AND EXISTS (SELECT 1 FROM public.organizations o WHERE o.id = v_home AND o.is_platform)\n"
        "  THEN\n"
        "    SELECT s.target_org_id INTO v_target\n"
        "      FROM public.products p\n"
        "      JOIN public.platform_org_selections s\n"
        "        ON s.product_id = p.id AND s.user_id = v_uid AND s.ended_at IS NULL\n"
        "     WHERE p.db_schema = p_schema AND p.org_picker_ready\n"
        "       AND s.auth_session_id = NULLIF(v_claims ->> 'session_id', '')::uuid\n"
        "       AND (NOT p.org_picker_requires_mfa OR v_claims ->> 'aal' = 'aal2')\n"
        "       AND EXISTS (SELECT 1 FROM auth.sessions se WHERE se.id = s.auth_session_id)\n"
        "       AND EXISTS (\n"
        "         SELECT 1 FROM public.licenses l\n"
        "          WHERE l.org_id = s.target_org_id AND l.product_id = p.id\n"
        "            AND l.status = 'active' AND (l.fim IS NULL OR l.fim > now()));\n"
        "    IF FOUND THEN\n"
        "      IF v_hdr IS NULL OR lower(v_hdr) = v_target::text THEN\n"
        "        RETURN v_target;\n"
        "      END IF;\n"
        "      RETURN NULL;\n"
        "    END IF;\n"
        "    IF v_hdr IS NOT NULL AND lower(v_hdr) <> v_home::text THEN\n"
        "      RETURN NULL;\n"
        "    END IF;\n"
        # Every entry is a choice (core 078, owner decision 2026-10-12) -- the SQL half of
        # resolve_effective_org's 409 org_selection_required: staff on a READY product whose
        # token passes the MFA rule but who hold no valid live selection get NULL (RLS: no
        # rows, writes refused), never the home org. The aal1-on-a-2FA-product path is NOT
        # matched here and stays home (the resolver's mfa_required path).
        "    IF EXISTS (SELECT 1 FROM public.products p\n"
        "                WHERE p.db_schema = p_schema AND p.org_picker_ready\n"
        "                  AND (NOT p.org_picker_requires_mfa OR v_claims ->> 'aal' = 'aal2')) THEN\n"
        "      RETURN NULL;\n"
        "    END IF;\n"
        # Multi-org members (owner decisions 2026-10-13 Q1 + 2026-10-14 D1/D5). ELIGIBLE org =
        # an ACTIVE non-customer membership, licensed for the product, not blocked for this
        # user x product (org_member_product_access). A live selection resolves only while its
        # target is eligible (re-checked here, every call), the login is the one that chose and
        # the auth session lives. No valid selection: >=2 eligible orgs -> NULL (a choice is
        # required on every entry), exactly 1 -> that org silently, 0 -> the home rule. No aal2.
        f"  ELSIF p_schema IS NOT NULL AND COALESCE(v_org_role, '') <> ALL ({roles}) THEN\n"
        "    SELECT p.id INTO v_pid FROM public.products p\n"
        "     WHERE p.db_schema = p_schema AND p.org_picker_ready;\n"
        "    IF FOUND THEN\n"
        "      SELECT s.target_org_id INTO v_target\n"
        "        FROM public.platform_org_selections s\n"
        "        JOIN public.org_memberships m\n"
        "          ON m.user_id = v_uid AND m.org_id = s.target_org_id AND m.status = 'active'\n"
        "       WHERE s.product_id = v_pid AND s.user_id = v_uid AND s.ended_at IS NULL\n"
        "         AND s.auth_session_id = NULLIF(v_claims ->> 'session_id', '')::uuid\n"
        f"         AND COALESCE(m.org_role, '') <> ALL ({roles})\n"
        "         AND EXISTS (SELECT 1 FROM auth.sessions se WHERE se.id = s.auth_session_id)\n"
        "         AND EXISTS (\n"
        "           SELECT 1 FROM public.licenses l\n"
        "            WHERE l.org_id = s.target_org_id AND l.product_id = v_pid\n"
        "              AND l.status = 'active' AND (l.fim IS NULL OR l.fim > now()))\n"
        "         AND NOT EXISTS (\n"
        "           SELECT 1 FROM public.org_member_product_access a\n"
        "            WHERE a.user_id = v_uid AND a.org_id = s.target_org_id\n"
        "              AND a.product_id = v_pid AND a.unblocked_at IS NULL);\n"
        "      IF NOT FOUND THEN\n"
        "        SELECT count(*), (array_agg(m.org_id))[1] INTO v_n, v_target\n"
        "          FROM public.org_memberships m\n"
        "         WHERE m.user_id = v_uid AND m.status = 'active'\n"
        f"           AND COALESCE(m.org_role, '') <> ALL ({roles})\n"
        "           AND EXISTS (\n"
        "             SELECT 1 FROM public.licenses l\n"
        "              WHERE l.org_id = m.org_id AND l.product_id = v_pid\n"
        "                AND l.status = 'active' AND (l.fim IS NULL OR l.fim > now()))\n"
        "           AND NOT EXISTS (\n"
        "             SELECT 1 FROM public.org_member_product_access a\n"
        "              WHERE a.user_id = v_uid AND a.org_id = m.org_id\n"
        "                AND a.product_id = v_pid AND a.unblocked_at IS NULL);\n"
        "        IF v_n >= 2 THEN\n"
        "          RETURN NULL;\n"
        "        END IF;\n"
        "        IF v_n = 0 THEN\n"
        "          v_target := NULL;\n"
        "        END IF;\n"
        "      END IF;\n"
        "      IF v_target IS NOT NULL THEN\n"
        "        IF v_hdr IS NULL OR lower(v_hdr) = v_target::text THEN\n"
        "          RETURN v_target;\n"
        "        END IF;\n"
        "        RETURN NULL;\n"
        "      END IF;\n"
        "    END IF;\n"
        "  END IF;\n"
        f"  IF COALESCE(v_org_role, '') = ANY ({roles}) THEN\n"
        "    RETURN NULL;\n"
        "  END IF;\n"
        "  IF NOT EXISTS (SELECT 1 FROM public.org_memberships m\n"
        "                  WHERE m.user_id = v_uid AND m.org_id = v_home AND m.status = 'active') THEN\n"
        "    RETURN NULL;\n"
        "  END IF;\n"
        # D5: a member blocked from this product in their home org never resolves it (any
        # product owning p_schema, picker-ready or not).
        "  IF p_schema IS NOT NULL AND EXISTS (\n"
        "       SELECT 1 FROM public.org_member_product_access a\n"
        "         JOIN public.products p ON p.id = a.product_id\n"
        "        WHERE a.user_id = v_uid AND a.org_id = v_home\n"
        "          AND p.db_schema = p_schema AND a.unblocked_at IS NULL) THEN\n"
        "    RETURN NULL;\n"
        "  END IF;\n"
        "  RETURN v_home;\n"
        "END;\n"
        "$f$;"
    )


def org_identity_function_sql(name: str, customer_roles: Iterable[str] | None = None) -> str:
    """The canonical ``CREATE OR REPLACE FUNCTION public.<name>()`` statement.

    Paste it verbatim into any migration that (re)declares ``<name>`` — the
    parity keeper compares whitespace-normalized text against this.
    """
    roles = customer_roles_sql_array(customer_roles)
    if name == "current_org_id_for":
        return _org_picker_fn_sql(roles)
    staff_org = (
        "  SELECT org_id FROM public.noctus_users\n"
        "   WHERE id = (SELECT auth.uid())\n"
        f"     AND COALESCE(org_role, '') <> ALL ({roles});"
    )
    if name in ("current_org_id", "current_user_org_id"):
        return _org_fn(name, "uuid", staff_org)
    if name == "current_org_role":
        return _org_fn(
            name,
            "text",
            "  SELECT org_role FROM public.noctus_users WHERE id = (SELECT auth.uid());",
        )
    if name == "is_customer":
        return _org_fn(
            name,
            "boolean",
            "  SELECT COALESCE(\n"
            f"    (SELECT org_role = ANY ({roles})\n"
            "       FROM public.noctus_users WHERE id = (SELECT auth.uid())),\n"
            "    false\n"
            "  );",
        )
    if name == "current_customer_org_id":
        return _org_fn(
            name,
            "uuid",
            "  SELECT org_id FROM public.noctus_users\n"
            "   WHERE id = (SELECT auth.uid())\n"
            f"     AND org_role = ANY ({roles});",
        )
    raise ValueError(
        f"unknown org-identity function {name!r}; expected one of "
        f"{ORG_IDENTITY_FUNCTION_NAMES + ORG_PICKER_FUNCTION_NAMES}"
    )


def org_identity_functions_sql() -> str:
    """Every canonical org-identity function, in one block.

    The block a forward migration embeds so the functions are correct no
    matter which product chain a fresh environment applies last. EXECUTE
    grants are deliberately left at the PostgreSQL default (PUBLIC): many
    policies carry no ``TO`` clause and so also evaluate for ``anon`` — a
    revoked EXECUTE would turn their "0 rows" into a 42501 error. For an
    anonymous caller every function already answers NULL / false.
    """
    return "\n\n".join(org_identity_function_sql(n) for n in ORG_IDENTITY_FUNCTION_NAMES)


def _checked_schema(schema: str) -> str:
    if not schema or not schema.replace("_", "").isalnum():
        raise ValueError(f"invalid schema name {schema!r}")
    return schema


def ai_outputs_table_sql(schema: str) -> str:
    """Canonical ``<schema>.ai_outputs`` — the per-entity AI-output store the
    seed ``persist_output`` / ``ai_outputs`` standard router read and write
    (``noctusai_lib.domain.ai.outputs``). Org-scoped through
    ``public.current_org_id_for('<schema>')``; anon gets nothing.
    Idempotent (IF NOT EXISTS / DROP POLICY IF EXISTS), so a migration can
    paste it verbatim and replay twice. Formalized 2026-10-10 at the 4th
    hand-copy (daily-life 006, erp 021, personal-finance 006 → social-wiring).
    """
    s = _checked_schema(schema)
    org = f"(SELECT public.current_org_id_for('{s}'))"
    return f"""CREATE TABLE IF NOT EXISTS {s}.ai_outputs (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id         UUID NOT NULL DEFAULT public.current_org_id_for('{s}'),
    ref_type       TEXT NOT NULL,
    ref_id         UUID NOT NULL,
    kind           TEXT NOT NULL,
    label          TEXT NOT NULL,
    score          NUMERIC,
    chip           TEXT,
    explanation    TEXT,
    confidence     NUMERIC,
    model_version  TEXT,
    prompt_version TEXT,
    metadata       JSONB NOT NULL DEFAULT '{{}}',
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT ai_outputs_kind_check CHECK (
        kind IN ('classification', 'score', 'flag', 'extraction', 'narrative')),
    CONSTRAINT ai_outputs_confidence_range CHECK (
        confidence IS NULL OR (confidence >= 0 AND confidence <= 1))
);
CREATE INDEX IF NOT EXISTS ai_outputs_ref_idx ON {s}.ai_outputs (ref_type, ref_id, created_at DESC);
CREATE INDEX IF NOT EXISTS ai_outputs_org_idx ON {s}.ai_outputs (org_id);
ALTER TABLE {s}.ai_outputs ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS ai_outputs_own_org ON {s}.ai_outputs;
CREATE POLICY ai_outputs_own_org ON {s}.ai_outputs FOR ALL TO authenticated
    USING (org_id = {org}) WITH CHECK (org_id = {org});
DROP POLICY IF EXISTS service_role_bypass ON {s}.ai_outputs;
CREATE POLICY service_role_bypass ON {s}.ai_outputs FOR ALL TO service_role
    USING (true) WITH CHECK (true);
REVOKE ALL ON {s}.ai_outputs FROM anon;
GRANT SELECT, INSERT, UPDATE, DELETE ON {s}.ai_outputs TO authenticated;
GRANT ALL ON {s}.ai_outputs TO service_role;"""


def ai_feedback_table_sql(schema: str) -> str:
    """Canonical ``<schema>.ai_feedback`` — the thumbs store behind the seed
    ``ai_feedback`` standard router (upsert on ``(user_id, output_ref)``).
    A user writes only their own row in their own org. Idempotent; see
    ``ai_outputs_table_sql``."""
    s = _checked_schema(schema)
    org = f"(SELECT public.current_org_id_for('{s}'))"
    return f"""CREATE TABLE IF NOT EXISTS {s}.ai_feedback (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id         UUID NOT NULL DEFAULT public.current_org_id_for('{s}'),
    user_id        UUID NOT NULL,
    output_ref     TEXT NOT NULL,
    rating         INTEGER NOT NULL,
    notes          TEXT,
    prompt_version TEXT,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT ai_feedback_user_ref_unique UNIQUE (user_id, output_ref),
    CONSTRAINT ai_feedback_rating_check CHECK (rating IN (-1, 1))
);
CREATE INDEX IF NOT EXISTS ai_feedback_org_idx ON {s}.ai_feedback (org_id);
ALTER TABLE {s}.ai_feedback ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS ai_feedback_own_org ON {s}.ai_feedback;
CREATE POLICY ai_feedback_own_org ON {s}.ai_feedback FOR ALL TO authenticated
    USING (org_id = {org})
    WITH CHECK (org_id = {org} AND user_id = (SELECT auth.uid()));
DROP POLICY IF EXISTS service_role_bypass ON {s}.ai_feedback;
CREATE POLICY service_role_bypass ON {s}.ai_feedback FOR ALL TO service_role
    USING (true) WITH CHECK (true);
REVOKE ALL ON {s}.ai_feedback FROM anon;
GRANT SELECT, INSERT, UPDATE, DELETE ON {s}.ai_feedback TO authenticated;
GRANT ALL ON {s}.ai_feedback TO service_role;"""


def ai_feedback_events_table_sql(schema: str, labels: tuple[str, ...]) -> str:
    """Canonical ``<schema>.ai_feedback_events`` -- the APPEND-ONLY, multi-valued sibling of ``ai_feedback``.

    ``ai_feedback`` is a thumbs toggle (upsert on ``(user_id, output_ref)``, +1/-1). An owner EVALUATING a model needs
    the opposite shape: a closed enum of verdicts (``labels``, e.g. ``agendamento|nao_agendamento|nao_sei``), every
    judgement kept as its own dated event, and a re-judgement is a NEW event, never an update. One event per
    ``(labeler_id, subject_id, round)``; ``round`` is the labeller's own n-th judgement of that subject (the latest
    round is the effective label), so a double-submitted click is a no-op on the unique key instead of a duplicate.
    ``subject_id`` is the thing judged (e.g. an intake row); ``output_id`` is the ``ai_outputs`` row the judge was
    looking at when blind. An UPDATE or DELETE is refused by a trigger. SERVICE ROLE ONLY -- writes go through an
    admin-gated route, never a browser grant. Idempotent; see ``ai_outputs_table_sql``.
    """
    # NOC-REMEDIATE[append-only-fact-render-adopt]: a hand-copied append-only event-table render; adopt `noctusai_lib.domain.fact_log.fact_log_migration` (seed guards + the one gated LGPD erasure + derived probes) when this render is next touched -- 2026-12-12
    s = _checked_schema(schema)
    if not labels:
        raise ValueError("labels must be a non-empty tuple")
    quoted = ", ".join("'" + _ident(label, "label") + "'" for label in labels)
    fn = f"{s}.guard_ai_feedback_events_append_only"
    return f"""CREATE TABLE IF NOT EXISTS {s}.ai_feedback_events (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id      UUID NOT NULL DEFAULT public.current_org_id_for('{s}'),
    labeler_id  UUID NOT NULL,
    subject_id  UUID NOT NULL,
    output_id   UUID,
    label       TEXT NOT NULL,
    round       INTEGER NOT NULL DEFAULT 1,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT ai_feedback_events_label_check CHECK (label IN ({quoted})),
    CONSTRAINT ai_feedback_events_round_check CHECK (round >= 1),
    CONSTRAINT ai_feedback_events_once_per_round UNIQUE (labeler_id, subject_id, round)
);
CREATE INDEX IF NOT EXISTS ai_feedback_events_subject_idx ON {s}.ai_feedback_events (subject_id, labeler_id, round DESC);
CREATE INDEX IF NOT EXISTS ai_feedback_events_org_idx ON {s}.ai_feedback_events (org_id);
ALTER TABLE {s}.ai_feedback_events ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS service_role_bypass ON {s}.ai_feedback_events;
CREATE POLICY service_role_bypass ON {s}.ai_feedback_events FOR ALL TO service_role
    USING (true) WITH CHECK (true);
REVOKE ALL ON {s}.ai_feedback_events FROM PUBLIC, anon, authenticated;
GRANT ALL ON {s}.ai_feedback_events TO service_role;
COMMENT ON TABLE {s}.ai_feedback_events IS 'tier:org';

CREATE OR REPLACE FUNCTION {fn}()
RETURNS TRIGGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = {s}, public
AS $$
BEGIN
    RAISE EXCEPTION 'append_only' USING ERRCODE = 'P0001';
END;
$$;
REVOKE ALL ON FUNCTION {fn}() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION {fn}() TO service_role;
DROP TRIGGER IF EXISTS guard_ai_feedback_events_append_only ON {s}.ai_feedback_events;
CREATE TRIGGER guard_ai_feedback_events_append_only
    BEFORE UPDATE OR DELETE ON {s}.ai_feedback_events
    FOR EACH ROW EXECUTE FUNCTION {fn}();"""


def whatsapp_line_events_table_sql(schema: str) -> str:
    """Canonical ``<schema>.whatsapp_line_events`` -- the APPEND-ONLY sink of the WhatsApp line-policy events
    (``whatsapp.line.write_refused`` / ``...repair_refused``; python side: ``integrations.whatsapp.line_event_sink``).

    INSERT-only: UPDATE/DELETE are refused by a trigger and ungranted; SERVICE ROLE ONLY (``tier:service``). No message
    content, no phone: ``line`` is a host label, ``op`` a redacted endpoint. Idempotent; see ``ai_outputs_table_sql``.
    """
    # NOC-REMEDIATE[append-only-fact-render-adopt]: a hand-copied append-only event-table render; adopt `noctusai_lib.domain.fact_log.fact_log_migration` (seed guards + the one gated LGPD erasure + derived probes) when this render is next touched -- 2026-12-12
    s = _checked_schema(schema)
    fn = f"{s}.guard_whatsapp_line_events_append_only"
    return f"""CREATE TABLE IF NOT EXISTS {s}.whatsapp_line_events (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    event       TEXT NOT NULL,
    line        TEXT NOT NULL,
    op          TEXT NOT NULL,
    reason      TEXT NOT NULL,
    policy      JSONB NOT NULL DEFAULT '{{}}'::jsonb,
    occurred_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS whatsapp_line_events_line_idx ON {s}.whatsapp_line_events (line, occurred_at DESC);
ALTER TABLE {s}.whatsapp_line_events ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS service_role_select ON {s}.whatsapp_line_events;
CREATE POLICY service_role_select ON {s}.whatsapp_line_events FOR SELECT TO service_role USING (true);
DROP POLICY IF EXISTS service_role_insert ON {s}.whatsapp_line_events;
CREATE POLICY service_role_insert ON {s}.whatsapp_line_events FOR INSERT TO service_role WITH CHECK (true);
REVOKE ALL ON {s}.whatsapp_line_events FROM PUBLIC, anon, authenticated;
REVOKE UPDATE, DELETE, TRUNCATE ON {s}.whatsapp_line_events FROM service_role;
GRANT SELECT, INSERT ON {s}.whatsapp_line_events TO service_role;
COMMENT ON TABLE {s}.whatsapp_line_events IS 'tier:service';

CREATE OR REPLACE FUNCTION {fn}()
RETURNS TRIGGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = {s}, public
AS $$
BEGIN
    RAISE EXCEPTION 'append_only' USING ERRCODE = 'P0001';
END;
$$;
REVOKE ALL ON FUNCTION {fn}() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION {fn}() TO service_role;
DROP TRIGGER IF EXISTS guard_whatsapp_line_events_append_only ON {s}.whatsapp_line_events;
CREATE TRIGGER guard_whatsapp_line_events_append_only
    BEFORE UPDATE OR DELETE ON {s}.whatsapp_line_events
    FOR EACH ROW EXECUTE FUNCTION {fn}();"""


def invitation_token_lockdown_sql(schema: str) -> str:
    """Make ``<schema>.invitations.token`` unreadable through the API roles.

    A column REVOKE is a no-op while the table-level SELECT grant stands
    (Supabase's default privileges grant ALL on every table), so the table
    grant is revoked and SELECT re-granted on every column EXCEPT ``token``
    — derived from the live catalog, so a column added later is not
    silently exposed or silently dropped from the list. ``anon`` loses the
    table entirely. The seed invite flow reads/validates tokens through the
    service role, which this does not touch.
    """
    if not schema or not schema.replace("_", "").replace("{", "").replace("}", "").isalnum():
        raise ValueError(f"invalid schema name {schema!r}")
    # SQL DDL text for a migration file — never a PostgREST table argument.
    table = f"{schema}.invitations"  # postgrest-qualified-ok
    return (
        "DO $lock$\n"
        "DECLARE\n"
        "  v_cols text;\n"
        "BEGIN\n"
        f"  IF to_regclass('{table}') IS NULL THEN\n"
        f"    RAISE NOTICE 'no {table} table — nothing to lock';\n"
        "    RETURN;\n"
        "  END IF;\n"
        "  SELECT string_agg(quote_ident(column_name), ', ' ORDER BY ordinal_position)\n"
        "    INTO v_cols\n"
        "    FROM information_schema.columns\n"
        f"   WHERE table_schema = '{schema}' AND table_name = 'invitations'\n"
        "     AND column_name <> 'token';\n"
        f"  REVOKE ALL ON {table} FROM anon;\n"
        f"  REVOKE SELECT ON {table} FROM authenticated;\n"
        f"  EXECUTE format('GRANT SELECT (%s) ON {table} TO authenticated', v_cols);\n"
        "END\n"
        "$lock$;"
    )


def invitation_token_lockdown_all_sql() -> str:
    """``invitation_token_lockdown_sql`` for EVERY schema that has an
    ``invitations`` table with a ``token`` column — the platform-wide form.

    The per-schema form is what each product's own migration renders; this
    one is core's sweep for the schemas no awake product migrates (asleep
    and legacy products whose tables still live in the shared DB), which the
    platform-wide ``invitations.token_not_api_readable`` probe also checks.
    Same statements, same live-catalog column derivation; schema names are
    ``quote_ident``-ed, so a hyphenated schema (``personal-finance``) works.
    Idempotent: re-running re-derives the same column grant.
    """
    return (
        "DO $lock_all$\n"
        "DECLARE\n"
        "  r record;\n"
        "  v_cols text;\n"
        "BEGIN\n"
        "  FOR r IN\n"
        "    SELECT n.nspname AS sch\n"
        "      FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace\n"
        "     WHERE c.relname = 'invitations' AND c.relkind = 'r'\n"
        "       AND EXISTS (SELECT 1 FROM pg_attribute a WHERE a.attrelid = c.oid\n"
        "                    AND a.attname = 'token' AND NOT a.attisdropped)\n"
        "  LOOP\n"
        "    SELECT string_agg(quote_ident(column_name), ', ' ORDER BY ordinal_position)\n"
        "      INTO v_cols\n"
        "      FROM information_schema.columns\n"
        "     WHERE table_schema = r.sch AND table_name = 'invitations'\n"
        "       AND column_name <> 'token';\n"
        "    EXECUTE format('REVOKE ALL ON %I.invitations FROM anon', r.sch);\n"
        "    EXECUTE format('REVOKE SELECT ON %I.invitations FROM authenticated', r.sch);\n"
        "    EXECUTE format('GRANT SELECT (%s) ON %I.invitations TO authenticated', v_cols, r.sch);\n"
        "  END LOOP;\n"
        "END\n"
        "$lock_all$;"
    )



# ---------------------------------------------------------------------------
# Editorial workflow tables (seed `domain/editorial`)
# ---------------------------------------------------------------------------

EDITORIAL_IN_TRANSITION_GUC = "editorial.in_transition"

_EDITORIAL_SQL = r"""
-- Editorial workflow (seed domain/editorial). Three tables, write-once / append-only,
-- every state change through __S__.editorial_create_item / editorial_transition.
-- RLS deny-by-default: no policy but service_role_bypass; consumers add an org-scoped
-- SELECT policy only if a client reads directly. The DB re-checks legality + separation
-- of duties; the GRANTS it receives (p_grants) come from the caller (the permissions
-- organ) — the DB cannot see them, so only the service-role API may call these functions.

CREATE TABLE IF NOT EXISTS __S__.editorial_items (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id              UUID NOT NULL,
    kind                TEXT NOT NULL,
    ref                 TEXT NOT NULL,
    state               TEXT NOT NULL DEFAULT 'rascunho',
    published_version_n INTEGER NULL,
    current_version_n   INTEGER NOT NULL DEFAULT 1,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT editorial_items_state_check CHECK (state IN (__STATES__)),
    CONSTRAINT editorial_items_org_kind_ref_key UNIQUE (org_id, kind, ref),
    CONSTRAINT editorial_items_version_order_check
        CHECK (published_version_n IS NULL OR published_version_n <= current_version_n)
);

CREATE TABLE IF NOT EXISTS __S__.editorial_versions (
    item_id     UUID NOT NULL REFERENCES __S__.editorial_items(id) ON DELETE RESTRICT,
    n           INTEGER NOT NULL CHECK (n >= 1),
    content     JSONB NOT NULL,
    content_sha TEXT NOT NULL,
    author_id   UUID NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (item_id, n),
    CONSTRAINT editorial_versions_sha_check CHECK (content_sha ~ '^[0-9a-f]{64}$')
);

CREATE TABLE IF NOT EXISTS __S__.editorial_events (
    id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    item_id    UUID NOT NULL,
    version_n  INTEGER NOT NULL,
    action     TEXT NOT NULL CHECK (action IN (__ACTIONS__)),
    from_state TEXT NULL,
    to_state   TEXT NOT NULL,
    actor_id   UUID NOT NULL,
    grant_name TEXT NULL,
    motivo     TEXT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    FOREIGN KEY (item_id, version_n) REFERENCES __S__.editorial_versions(item_id, n) ON DELETE RESTRICT,
    CONSTRAINT editorial_events_motivo_check
        CHECK (action NOT IN (__MOTIVO_ACTIONS__) OR length(btrim(coalesce(motivo, ''))) > 0)
);

CREATE INDEX IF NOT EXISTS idx_editorial_items_org_state ON __S__.editorial_items (org_id, state);
CREATE INDEX IF NOT EXISTS idx_editorial_events_item ON __S__.editorial_events (item_id, id);

ALTER TABLE __S__.editorial_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE __S__.editorial_versions ENABLE ROW LEVEL SECURITY;
ALTER TABLE __S__.editorial_events ENABLE ROW LEVEL SECURITY;
CREATE POLICY "service_role_bypass" ON __S__.editorial_items FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY "service_role_bypass" ON __S__.editorial_versions FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY "service_role_bypass" ON __S__.editorial_events FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON __S__.editorial_items, __S__.editorial_versions, __S__.editorial_events FROM anon, authenticated;

-- The rule table, GENERATED from the Python workflow (never hand-edited here).
CREATE OR REPLACE FUNCTION __S__.editorial_rules()
RETURNS TABLE (action TEXT, from_state TEXT, to_state TEXT, grant_name TEXT, needs_motivo BOOLEAN,
               not_author BOOLEAN, not_editorial_approver BOOLEAN, needs_security_signoff BOOLEAN,
               creates_version BOOLEAN)
LANGUAGE sql IMMUTABLE SET search_path = __S__, public
AS $fn$
    SELECT * FROM (VALUES
__RULES__
    ) AS r(action, from_state, to_state, grant_name, needs_motivo, not_author,
           not_editorial_approver, needs_security_signoff, creates_version)
$fn$;

-- Immutability: versions are write-once, events append-only. DELETE is refused too.
CREATE OR REPLACE FUNCTION __S__.editorial_guard_immutable()
RETURNS TRIGGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = __S__, public
AS $fn$
BEGIN
    IF TG_TABLE_NAME = 'editorial_versions' THEN
        RAISE EXCEPTION 'editorial_version_immutable' USING ERRCODE = 'P0001';
    END IF;
    RAISE EXCEPTION 'editorial_event_append_only' USING ERRCODE = 'P0001';
END;
$fn$;

-- Writes only inside editorial_create_item / editorial_transition (they raise the
-- transaction-local flag). A direct service-role INSERT/UPDATE/DELETE cannot forge a
-- state, a version or an audit event around the legality + separation-of-duties checks.
CREATE OR REPLACE FUNCTION __S__.editorial_guard_via_transition()
RETURNS TRIGGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = __S__, public
AS $fn$
BEGIN
    IF current_setting('__GUC__', true) IS DISTINCT FROM 'on' THEN
        RAISE EXCEPTION 'editorial_write_via_transition_only' USING ERRCODE = 'P0001';
    END IF;
    IF TG_OP = 'DELETE' THEN
        RAISE EXCEPTION 'editorial_write_via_transition_only' USING ERRCODE = 'P0001';
    END IF;
    RETURN NEW;
END;
$fn$;

CREATE OR REPLACE FUNCTION __S__.editorial_create_item(
    p_org_id UUID, p_kind TEXT, p_ref TEXT, p_actor_id UUID, p_grants TEXT[],
    p_content JSONB, p_content_sha TEXT
) RETURNS UUID
LANGUAGE plpgsql SECURITY DEFINER SET search_path = __S__, public
AS $fn$
DECLARE
    v_rule RECORD;
    v_id UUID;
BEGIN
    SELECT * INTO v_rule FROM __S__.editorial_rules() r WHERE r.action = 'create';
    IF p_actor_id IS NULL THEN
        RAISE EXCEPTION 'editorial_actor_required' USING ERRCODE = 'P0001';
    END IF;
    IF NOT (v_rule.grant_name = ANY (coalesce(p_grants, ARRAY[]::TEXT[]))) THEN
        RAISE EXCEPTION 'editorial_missing_grant' USING ERRCODE = 'P0001';
    END IF;
    IF p_content IS NULL OR p_content_sha IS NULL THEN
        RAISE EXCEPTION 'editorial_content_required' USING ERRCODE = 'P0001';
    END IF;
    PERFORM set_config('__GUC__', 'on', true);
    INSERT INTO __S__.editorial_items (org_id, kind, ref, state, current_version_n)
    VALUES (p_org_id, p_kind, p_ref, v_rule.to_state, 1) RETURNING id INTO v_id;
    INSERT INTO __S__.editorial_versions (item_id, n, content, content_sha, author_id)
    VALUES (v_id, 1, p_content, p_content_sha, p_actor_id);
    INSERT INTO __S__.editorial_events (item_id, version_n, action, from_state, to_state, actor_id, grant_name)
    VALUES (v_id, 1, 'create', NULL, v_rule.to_state, p_actor_id, v_rule.grant_name);
    PERFORM set_config('__GUC__', 'off', true);
    RETURN v_id;
END;
$fn$;

CREATE OR REPLACE FUNCTION __S__.editorial_transition(
    p_org_id UUID, p_item_id UUID, p_action TEXT, p_actor_id UUID, p_grants TEXT[],
    p_motivo TEXT DEFAULT NULL, p_content JSONB DEFAULT NULL, p_content_sha TEXT DEFAULT NULL
) RETURNS BIGINT
LANGUAGE plpgsql SECURITY DEFINER SET search_path = __S__, public
AS $fn$
DECLARE
    v_item __S__.editorial_items%ROWTYPE;
    v_rule RECORD;
    v_n INTEGER;
    v_new_n INTEGER;
    v_author UUID;
    v_last_submit BIGINT;
    v_ed_approver UUID;
    v_signed BOOLEAN;
    v_published INTEGER;
    v_event BIGINT;
BEGIN
    SELECT * INTO v_item FROM __S__.editorial_items
     WHERE id = p_item_id AND org_id = p_org_id FOR UPDATE;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'editorial_item_not_found' USING ERRCODE = 'P0001';
    END IF;
    SELECT * INTO v_rule FROM __S__.editorial_rules() r
     WHERE r.action = p_action AND r.from_state = v_item.state;
    IF NOT FOUND THEN
        IF NOT EXISTS (SELECT 1 FROM __S__.editorial_rules() r WHERE r.action = p_action) THEN
            RAISE EXCEPTION 'editorial_unknown_action' USING ERRCODE = 'P0001';
        END IF;
        RAISE EXCEPTION 'editorial_illegal_transition' USING ERRCODE = 'P0001';
    END IF;

    v_n := v_item.current_version_n;
    SELECT v.author_id INTO v_author FROM __S__.editorial_versions v
     WHERE v.item_id = p_item_id AND v.n = v_n;
    SELECT coalesce(max(e.id), 0) INTO v_last_submit FROM __S__.editorial_events e
     WHERE e.item_id = p_item_id AND e.version_n = v_n AND e.action = 'submit';
    SELECT e.actor_id INTO v_ed_approver FROM __S__.editorial_events e
     WHERE e.item_id = p_item_id AND e.version_n = v_n AND e.action = 'approve_editorial'
       AND e.id > v_last_submit ORDER BY e.id DESC LIMIT 1;
    SELECT EXISTS (SELECT 1 FROM __S__.editorial_events e
     WHERE e.item_id = p_item_id AND e.version_n = v_n AND e.action = 'approve_security'
       AND e.id > v_last_submit) INTO v_signed;

    IF p_action = 'approve_security' AND v_signed THEN
        RAISE EXCEPTION 'editorial_illegal_transition' USING ERRCODE = 'P0001';
    END IF;
    IF p_actor_id IS NULL THEN
        RAISE EXCEPTION 'editorial_actor_required' USING ERRCODE = 'P0001';
    END IF;
    IF NOT (v_rule.grant_name = ANY (coalesce(p_grants, ARRAY[]::TEXT[]))) THEN
        RAISE EXCEPTION 'editorial_missing_grant' USING ERRCODE = 'P0001';
    END IF;
    IF v_rule.needs_motivo AND length(btrim(coalesce(p_motivo, ''))) = 0 THEN
        RAISE EXCEPTION 'editorial_motivo_required' USING ERRCODE = 'P0001';
    END IF;
    IF v_rule.creates_version AND (p_content IS NULL OR p_content_sha IS NULL) THEN
        RAISE EXCEPTION 'editorial_content_required' USING ERRCODE = 'P0001';
    END IF;
    IF v_rule.not_author AND p_actor_id = v_author THEN
        RAISE EXCEPTION 'editorial_self_approval' USING ERRCODE = 'P0001';
    END IF;
    IF v_rule.not_editorial_approver AND p_actor_id IS NOT DISTINCT FROM v_ed_approver THEN
        RAISE EXCEPTION 'editorial_same_approver' USING ERRCODE = 'P0001';
    END IF;
    IF v_rule.needs_security_signoff AND NOT v_signed THEN
        RAISE EXCEPTION 'editorial_security_signoff_missing' USING ERRCODE = 'P0001';
    END IF;

    PERFORM set_config('__GUC__', 'on', true);
    v_new_n := v_n;
    IF v_rule.creates_version THEN
        v_new_n := v_n + 1;
        INSERT INTO __S__.editorial_versions (item_id, n, content, content_sha, author_id)
        VALUES (p_item_id, v_new_n, p_content, p_content_sha, p_actor_id);
    END IF;
    v_published := v_item.published_version_n;
    IF p_action = 'publish' THEN
        v_published := v_n;
    ELSIF p_action = 'archive' THEN
        v_published := NULL;
    END IF;
    UPDATE __S__.editorial_items
       SET state = v_rule.to_state, current_version_n = v_new_n,
           published_version_n = v_published, updated_at = now()
     WHERE id = p_item_id;
    INSERT INTO __S__.editorial_events
        (item_id, version_n, action, from_state, to_state, actor_id, grant_name, motivo)
    VALUES (p_item_id, v_new_n, p_action, v_rule.from_state, v_rule.to_state, p_actor_id,
            v_rule.grant_name, nullif(btrim(coalesce(p_motivo, '')), ''))
    RETURNING id INTO v_event;
    PERFORM set_config('__GUC__', 'off', true);
    RETURN v_event;
END;
$fn$;

DROP TRIGGER IF EXISTS editorial_guard_versions_immutable ON __S__.editorial_versions;
CREATE TRIGGER editorial_guard_versions_immutable
    BEFORE UPDATE OR DELETE ON __S__.editorial_versions
    FOR EACH ROW EXECUTE FUNCTION __S__.editorial_guard_immutable();
DROP TRIGGER IF EXISTS editorial_guard_events_append_only ON __S__.editorial_events;
CREATE TRIGGER editorial_guard_events_append_only
    BEFORE UPDATE OR DELETE ON __S__.editorial_events
    FOR EACH ROW EXECUTE FUNCTION __S__.editorial_guard_immutable();
DROP TRIGGER IF EXISTS editorial_guard_items_via_transition ON __S__.editorial_items;
CREATE TRIGGER editorial_guard_items_via_transition
    BEFORE INSERT OR UPDATE OR DELETE ON __S__.editorial_items
    FOR EACH ROW EXECUTE FUNCTION __S__.editorial_guard_via_transition();
DROP TRIGGER IF EXISTS editorial_guard_versions_via_transition ON __S__.editorial_versions;
CREATE TRIGGER editorial_guard_versions_via_transition
    BEFORE INSERT ON __S__.editorial_versions
    FOR EACH ROW EXECUTE FUNCTION __S__.editorial_guard_via_transition();
DROP TRIGGER IF EXISTS editorial_guard_events_via_transition ON __S__.editorial_events;
CREATE TRIGGER editorial_guard_events_via_transition
    BEFORE INSERT ON __S__.editorial_events
    FOR EACH ROW EXECUTE FUNCTION __S__.editorial_guard_via_transition();

-- SECURITY DEFINER EXECUTE LOCKDOWN: Postgres grants EXECUTE to PUBLIC by default.
REVOKE ALL ON FUNCTION __S__.editorial_guard_immutable() FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION __S__.editorial_guard_via_transition() FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION __S__.editorial_create_item(UUID, TEXT, TEXT, UUID, TEXT[], JSONB, TEXT)
    FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION __S__.editorial_transition(UUID, UUID, TEXT, UUID, TEXT[], TEXT, JSONB, TEXT)
    FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION __S__.editorial_create_item(UUID, TEXT, TEXT, UUID, TEXT[], JSONB, TEXT)
    TO service_role;
GRANT EXECUTE ON FUNCTION __S__.editorial_transition(UUID, UUID, TEXT, UUID, TEXT[], TEXT, JSONB, TEXT)
    TO service_role;
"""


def _sql_text_lit(value: str | None) -> str:
    return "NULL::text" if value is None else "'" + value.replace("'", "''") + "'"


def editorial_tables(schema: str, workflow: object | None = None) -> str:
    """Emit the editorial-workflow DDL for ``<schema>`` (migration-authoring helper).

    Three tables (``editorial_items`` / ``editorial_versions`` — write-once /
    ``editorial_events`` — append-only), ``editorial_rules()`` GENERATED from the
    Python workflow, the immutability + write-via-transition triggers, and the two
    SECURITY DEFINER entry points ``editorial_create_item`` / ``editorial_transition``
    that re-check legality + separation of duties in the DB. RLS deny-by-default
    (service-role only). Pure string emission; applying it is a migration decision.

    ``schema`` must be a plain lower-case identifier — it is interpolated into DDL.
    """
    # NOC-REMEDIATE[append-only-fact-render-adopt]: `editorial_events` is a hand-copied append-only event table; adopt `noctusai_lib.domain.fact_log.fact_log_migration` (seed guards + the one gated LGPD erasure + derived probes) when this render is next touched -- 2026-12-12
    import re

    from noctusai_lib.domain.editorial.workflow import ACTIONS, DEFAULT_WORKFLOW, STATES

    if not re.fullmatch(r"[a-z_][a-z0-9_]*", schema or ""):
        raise ValueError(f"invalid schema name {schema!r}")
    wf = workflow or DEFAULT_WORKFLOW
    lit = _sql_text_lit
    rows = ",\n".join(
        "        ("
        + ", ".join([
            lit(t.action.value), lit(t.from_state.value if t.from_state else None),
            lit(t.to_state.value), lit(t.grant.value),
            *("true" if f else "false" for f in (
                t.needs_motivo, t.not_author, t.not_editorial_approver,
                t.needs_security_signoff, t.creates_version,
            )),
        ])
        + ")"
        for t in wf.transitions
    )
    motivo_actions = sorted({t.action.value for t in wf.transitions if t.needs_motivo})
    out = _EDITORIAL_SQL
    for key, value in (
        ("__RULES__", rows),
        ("__STATES__", ", ".join(lit(s) for s in STATES)),
        ("__ACTIONS__", ", ".join(lit(a) for a in ACTIONS)),
        ("__MOTIVO_ACTIONS__", ", ".join(lit(a) for a in motivo_actions)),
        ("__GUC__", EDITORIAL_IN_TRANSITION_GUC),
        ("__S__", schema),
    ):
        out = out.replace(key, value)
    return out.strip() + "\n"


# ---------------------------------------------------------------------------
# GUC carve-out guard — "append-only / immutable table with ONE narrow mutation"
# ---------------------------------------------------------------------------

#: First line of every rendered guard — the keeper `check_guc_carveout_guard_hand_written`
#: accepts a migration only when this marker is present (or it is baselined).
GUC_GUARD_MARKER = "-- guc-carveout-guard: rendered by noctusai_lib.domain.sql_templates.guc_carveout_guard_sql"
_GUC_OPS = ("INSERT", "UPDATE", "DELETE")


def _ident(value: str, what: str) -> str:
    import re

    if not re.fullmatch(r"[a-z_][a-z0-9_]*", value or ""):
        raise ValueError(f"invalid {what} {value!r}")
    return value


def guc_carveout_set_config_sql(guc: str, on: bool = True) -> str:
    """The SECURITY DEFINER side: ``PERFORM set_config('<guc>', 'on'|'off', true);``.

    ``true`` = transaction-local, so the flag can never leak past the carve-out's
    own transaction. Wrap the one permitted statement between an ``on`` and an
    ``off`` call inside the (only) function allowed to mutate the table.
    """
    if "." not in guc:
        raise ValueError(f"guc {guc!r} must be namespaced '<ns>.<name>'")
    return f"PERFORM set_config('{guc}', '{'on' if on else 'off'}', true);"


def guc_carveout_guard_sql(
    *,
    schema: str,
    table: str,
    guc: str,
    function: str | None = None,
    trigger: str | None = None,
    error_message: str = "append_only",
    errcode: str = "P0001",
    allow_ops: Iterable[str] = ("DELETE",),
    trigger_ops: Iterable[str] | None = None,
    null_only_column: str | None = None,
    frozen_columns: Iterable[str] = (),
    search_path: Iterable[str] | None = None,
) -> str:
    """Emit the guard function + trigger for a table that is write-protected
    except for ONE narrow mutation, enabled by a transaction-local GUC flag.

    The shape recurs (KB § PATTERNS/backend/database-rls.md § GUC carve-out
    guard): a ``BEFORE`` row trigger raises unless ``current_setting(guc, true)
    = 'on'`` AND the operation is in ``allow_ops``; a SECURITY DEFINER function
    is the only thing that sets the flag (see :func:`guc_carveout_set_config_sql`).

    Parameters
    ----------
    allow_ops
        Operations the flag unlocks. ``("DELETE",)`` = retention purge / erasure
        (UPDATE and everything else always refused). ``("INSERT", "UPDATE")`` =
        "writes only through the transition function; DELETE never".
    trigger_ops
        Events the trigger fires on. Defaults to ``UPDATE OR DELETE`` ∪
        ``allow_ops`` (in INSERT/UPDATE/DELETE order).
    null_only_column
        Narrows an allowed UPDATE to exactly "this column goes non-NULL → NULL"
        (an ``ON DELETE SET NULL`` FK on an append-only audit table). ``UPDATE``
        must be in ``allow_ops``; every column in ``frozen_columns`` (list ALL
        other columns of the table) must be unchanged.
    search_path
        Verbatim ``SET search_path`` entries (053 pins ``public, pg_temp``);
        default ``<schema>, public`` via :func:`set_search_path`.

    Deliberately NOT modelled: guards that also carry other business rules
    (e.g. agents 018's transition legality — those live in the transition
    function, not the guard) — hand-write those.
    """
    schema = _ident(schema, "schema")
    table = _ident(table, "table")
    function = _ident(function or f"guard_{table}_append_only", "function")
    trigger = _ident(trigger or f"guard_{table}_append_only", "trigger")
    ops = tuple(o.upper() for o in allow_ops)
    if not ops or any(o not in _GUC_OPS for o in ops):
        raise ValueError(f"allow_ops must be a non-empty subset of {_GUC_OPS}")
    events = (
        tuple(o.upper() for o in trigger_ops)
        if trigger_ops is not None
        else tuple(o for o in _GUC_OPS if o in ops or o in ("UPDATE", "DELETE"))
    )
    if any(o not in _GUC_OPS for o in events) or not set(ops) <= set(events):
        raise ValueError("trigger_ops must be valid and cover every allow_ops entry")
    frozen = tuple(_ident(c, "column") for c in frozen_columns)
    if null_only_column is not None:
        _ident(null_only_column, "column")
        if "UPDATE" not in ops:
            raise ValueError("null_only_column requires UPDATE in allow_ops")
    elif frozen:
        raise ValueError("frozen_columns only applies with null_only_column")
    if "'" in error_message or "'" in guc:
        raise ValueError("error_message/guc must not contain a quote")
    _ident(errcode.lower(), "errcode")
    sp = (
        "SET search_path = " + ", ".join(_ident(x, "search_path entry") for x in search_path)
        if search_path
        else set_search_path(schema)
    )

    def _cond(op: str) -> str:
        if op == "UPDATE" and null_only_column:
            lines = [
                f"TG_OP = 'UPDATE'",
                f"current_setting('{guc}', true) = 'on'",
                f"OLD.{null_only_column} IS NOT NULL AND NEW.{null_only_column} IS NULL",
                *(f"NEW.{c} IS NOT DISTINCT FROM OLD.{c}" for c in frozen),
            ]
            return "\n       AND ".join(lines)
        return f"TG_OP = '{op}' AND current_setting('{guc}', true) = 'on'"

    blocks = []
    for op in ops:
        ret = "OLD" if op == "DELETE" else "NEW"
        keyword = "IF" if not blocks else "ELSIF"
        blocks.append(f"    {keyword} {_cond(op)} THEN\n        RETURN {ret};")
    body = "\n".join(blocks) + "\n    END IF;"
    fn = f"{schema}.{function}"
    return (
        f"{GUC_GUARD_MARKER}\n"
        f"CREATE OR REPLACE FUNCTION {fn}()\n"
        "RETURNS TRIGGER\n"
        f"LANGUAGE plpgsql SECURITY DEFINER {sp}\n"
        "AS $$\n"
        "BEGIN\n"
        f"{body}\n"
        f"    RAISE EXCEPTION '{error_message}' USING ERRCODE = '{errcode}';\n"
        "END;\n"
        "$$;\n\n"
        f"REVOKE ALL ON FUNCTION {fn}() FROM PUBLIC, anon, authenticated;\n"
        f"GRANT EXECUTE ON FUNCTION {fn}() TO service_role;\n\n"
        f"DROP TRIGGER IF EXISTS {trigger} ON {schema}.{table};\n"
        f"CREATE TRIGGER {trigger}\n"
        f"    BEFORE {' OR '.join(events)} ON {schema}.{table}\n"
        f"    FOR EACH ROW EXECUTE FUNCTION {fn}();"
    )


def truncate_guard_sql(
    *,
    schema: str,
    table: str,
    errcode: str = "P0001",
    error_message: str | None = None,
) -> str:
    """Emit the statement-level ``BEFORE TRUNCATE`` refusal for an append-only table.

    Row triggers -- including every :func:`guc_carveout_guard_sql` guard -- never fire on ``TRUNCATE``
    (PostgreSQL: ``TRUNCATE`` triggers are statement-level only), so an append-only table guarded by rows
    alone can still be emptied in one statement. Pair this with the row guard. Emits
    ``<schema>.<table>_refuse_truncate()`` (SECURITY INVOKER, pinned ``search_path``, EXECUTE revoked) and
    the ``<table>_no_truncate`` trigger; re-runnable.

    Formalized 2026-11-07 at instance #2 (the transition log's events table, then the event store's
    ``es_events``). KB § PATTERNS/backend/event-store.md.
    """
    schema = _ident(schema, "schema")
    table = _ident(table, "table")
    message = error_message or f"{table} is append-only (TRUNCATE refused)"
    if "'" in message:
        raise ValueError("error_message must not contain a quote")
    _ident(errcode.lower(), "errcode")
    fn = f"{schema}.{table}_refuse_truncate"
    return (
        f"CREATE OR REPLACE FUNCTION {fn}() RETURNS trigger\n"
        "LANGUAGE plpgsql\n"
        f"SET search_path = pg_catalog, {schema}, pg_temp\n"
        "AS $fn$\n"
        "BEGIN\n"
        f"    RAISE EXCEPTION '{message}' USING ERRCODE = '{errcode}';\n"
        "END;\n"
        "$fn$;\n"
        f"REVOKE ALL ON FUNCTION {fn}() FROM PUBLIC, anon, authenticated;\n"
        f"DROP TRIGGER IF EXISTS {table}_no_truncate ON {schema}.{table};\n"
        f"CREATE TRIGGER {table}_no_truncate BEFORE TRUNCATE ON {schema}.{table}\n"
        f"    FOR EACH STATEMENT EXECUTE FUNCTION {fn}();"
    )
