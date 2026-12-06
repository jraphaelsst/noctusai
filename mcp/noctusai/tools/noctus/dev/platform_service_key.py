"""noctus.dev.platform_service_key - the operator's issue / list / revoke / rotate of a PLATFORM SERVICE KEY.

A platform service key is the seed's ``noc_`` product token (``<schema>.api_tokens``: SHA-256 hash + prefix only, label,
scopes, created_at, last_used_at, revoked_at, expires_at) minted with ``issuer='noctus-platform'`` and the reserved scope
``platform:admin`` (default) or the narrow ``processos:*`` family. For ``platform:admin``, the product's ``require_platform_admin_or_service`` routes accept it in place of a platform admin's
session (actor ``service:<label>``). The HTTP mint route refuses the reserved scope and the HTTP rotate refuses a platform-issued
token, so THIS tool (service role, operator machine) is the only issuer.

  action="list"    read-only: the org's platform-issued keys (prefix, label, scopes, dates; never a secret)
  action="mint"    needs ``org_id`` + ``label``; ``confirm=True`` mints and returns the secret ONCE (store it in the consumer's
                   env, e.g. ``NOCTUS_SW_SERVICE_KEY``); ``expires_in_days`` optional (None = no expiry - revoke/rotate instead)
  action="revoke"  needs ``org_id`` + ``token_id``; refuses a token not issued by noctus-platform
  action="rotate"  needs ``org_id`` + ``token_id``; mints the replacement (same label/scopes/expiry) then revokes the old one;
                   the new secret is returned ONCE, the old one stops resolving at once

Every write is a dry-run unless ``confirm=True``. ``product`` names the api_tokens table (default social-wiring; the schema is
derived from the product's own ``create_product_app(schema=...)``). Needs SUPABASE_URL + SUPABASE_SERVICE_ROLE_KEY (repo-root
.env); none -> ``not_configured``. The secret is never logged. ``admin`` is the DI seam (a ``ProductTokenAdmin``).

KB § PATTERNS/security/access-tiers.md (row 6b) · KB § PATTERNS/architect/mcp-first-scripts.md
"""
from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID

from noctusai_lib.api.auth.session import (
    PLATFORM_ADMIN_SCOPE,
    PLATFORM_TOKEN_ISSUER,
    TokenScopeAllowList,
    make_product_token_admin,
    rotate_token,
)

from . import toolkit_freshness as _toolkit_freshness

ACTIONS = ("list", "mint", "revoke", "rotate")
#: The only scopes a platform key may carry (a strict allow-list, whatever the process-global registry says).
#: The ``processos:*`` family is the assistant BFF's least-privilege key (processos-venda-CONTRACT.md § 2.1 names this tool its issuer).
PROCESSOS_SCOPES = ("processos:*", "processos:read", "processos:write")
PLATFORM_KEY_SCOPES = TokenScopeAllowList([PLATFORM_ADMIN_SCOPE, *PROCESSOS_SCOPES])
DEFAULT_PRODUCT = "social-wiring"


def _err(status: str, error: str, **extra: Any) -> dict[str, Any]:
    return {"ok": False, "status": status, "error": error, **extra}


def _public(info: Any) -> dict[str, Any]:
    """The non-secret projection, JSON-ready."""
    row = asdict(info)
    return {k: (str(v) if isinstance(v, (UUID, datetime)) else list(v) if isinstance(v, tuple) else v) for k, v in row.items()}


def _uuid(value: str, name: str) -> UUID | dict[str, Any]:
    try:
        return UUID(str(value))
    except (TypeError, ValueError):
        return _err("invalid_argument", f"{name} must be a UUID")


def _default_admin() -> Any:
    """The real service-role ``ProductTokenAdmin``, or ``None`` when the credentials are missing."""
    from noctusai_lib.integrations.database import make_supabase_client
    from settings import get_settings

    s = get_settings()
    if not s.supabase_url or not s.supabase_service_role_key:
        return None
    client = make_supabase_client(url=s.supabase_url, anon_key="", service_role_key=s.supabase_service_role_key)
    return make_product_token_admin(client, scope_allow_list=PLATFORM_KEY_SCOPES)


def _schema_of(product: str) -> str | dict[str, Any]:
    from .migrate_product import _resolve_schema

    try:
        schema, _source = _resolve_schema(product, None)
    except Exception as exc:  # an unknown product / unparseable main.py: a typed refusal, never a guess
        return _err("invalid_argument", f"cannot resolve the schema of product {product!r}: {type(exc).__name__}: {exc}")
    return schema


@_toolkit_freshness.refuse_gate(
    "platform_service_key", write_predicate=lambda a: a.get("action") != "list" and bool(a.get("confirm")),
)
def platform_service_key(
    action: str = "list",
    *,
    org_id: str = "",
    label: str = "",
    token_id: str = "",
    scopes: list[str] | None = None,
    expires_in_days: int | None = None,
    product: str = DEFAULT_PRODUCT,
    confirm: bool = False,
    admin: Any = None,
    schema: str | None = None,
) -> dict[str, Any]:
    """Issue / list / revoke / rotate a platform service key (see the module docstring)."""
    if action not in ACTIONS:
        return _err("invalid_argument", f"action must be one of {ACTIONS}")
    org = _uuid(org_id, "org_id")
    if isinstance(org, dict):
        return org
    wanted = list(scopes) if scopes else [PLATFORM_ADMIN_SCOPE]
    try:
        wanted = PLATFORM_KEY_SCOPES.validate(wanted)
    except Exception as exc:
        return _err("invalid_argument", f"a platform key carries only {PLATFORM_KEY_SCOPES.scopes()}: {exc}")
    if expires_in_days is not None and expires_in_days < 1:
        return _err("invalid_argument", "expires_in_days must be >= 1 (or omitted for no expiry)")
    if action == "mint" and not label.strip():
        return _err("invalid_argument", "mint needs a label (it is the actor name: service:<label>)")
    tid: UUID | None = None
    if action in ("revoke", "rotate"):
        got = _uuid(token_id, "token_id")
        if isinstance(got, dict):
            return got
        tid = got

    resolved = schema or _schema_of(product)
    if isinstance(resolved, dict):
        return resolved
    adm = admin if admin is not None else _default_admin()
    if adm is None:
        return _err("not_configured", "SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY must be set (repo-root .env)")
    base = {"action": action, "product": product, "schema": resolved, "org_id": str(org)}

    try:
        keys = adm.list_tokens(resolved, org_id=org, issuer=PLATFORM_TOKEN_ISSUER)
    except Exception as exc:
        return _err("error", f"list_tokens failed: {type(exc).__name__}", **base)
    if action == "list":
        return {"ok": True, "status": "listed", **base, "keys": [_public(k) for k in keys]}

    if action == "mint":
        expires_at = datetime.now(timezone.utc) + timedelta(days=expires_in_days) if expires_in_days else None
        plan = {"label": label.strip(), "scopes": wanted, "issuer": PLATFORM_TOKEN_ISSUER,
                "expires_at": expires_at.isoformat() if expires_at else None}
        if not confirm:
            return {"ok": True, "status": "planned", **base, "plan": plan}
        try:
            minted = adm.mint(resolved, org_id=org, label=plan["label"], scopes=wanted, expires_at=expires_at,
                              issuer=PLATFORM_TOKEN_ISSUER)
        except Exception as exc:
            return _err("error", f"mint failed: {type(exc).__name__}", **base)
        return {"ok": True, "status": "minted", **base, "key": _public(minted.info), "secret": minted.secret,
                "note": "The secret is shown ONCE and stored only as a hash. Put it in the consumer's env "
                        "(NOCTUS_SW_SERVICE_KEY for the noctus.sw.* tools); never commit it."}

    old = next((k for k in keys if k.id == tid), None)
    if old is None:
        return _err("not_found", f"no platform-issued key {tid} for org {org} in {resolved}", **base)
    if action == "revoke":
        if not confirm:
            return {"ok": True, "status": "planned", **base, "plan": {"revoke": _public(old)}}
        try:
            done = adm.revoke(resolved, old.id, org_id=org)
        except Exception as exc:
            return _err("error", f"revoke failed: {type(exc).__name__}", **base)
        return {"ok": bool(done), "status": "revoked" if done else "error", **base, "key": _public(old)}

    if old.revoked_at is not None:
        return _err("invalid_argument", f"key {old.id} is already revoked; mint a new one instead", **base)
    if not confirm:
        return {"ok": True, "status": "planned", **base, "plan": {"rotate": _public(old)}}
    try:
        rotated = rotate_token(adm, resolved, old.id, org_id=org)
    except Exception as exc:
        return _err("error", f"rotate failed: {type(exc).__name__}", **base)
    return {"ok": True, "status": "rotated", **base, "revoked": _public(rotated.old), "key": _public(rotated.new.info),
            "secret": rotated.new.secret,
            "note": "The new secret is shown ONCE; the old one no longer resolves. Update the consumer's env now."}


def register(server) -> None:
    @server.tool(
        name="noctus.dev.platform_service_key",
        description=(
            "Operator issuance of a PLATFORM SERVICE KEY: a noc_ product token (hash-only, issuer noctus-platform, scope "
            "platform:admin by default, or scopes=[processos:*]) in a product's api_tokens, accepted by its platform-admin-or-service routes (actor service:<label>). "
            "action=list (read-only, no secrets) | mint org_id label [expires_in_days] | revoke org_id token_id | rotate org_id "
            "token_id. WRITE - confirm=False plans, confirm=True applies; mint/rotate return the secret ONCE (set it as "
            "NOCTUS_SW_SERVICE_KEY for noctus.sw.*). product default social-wiring. Needs SUPABASE_URL + "
            "SUPABASE_SERVICE_ROLE_KEY. KB § PATTERNS/security/access-tiers.md"
        ),
    )
    def _platform_service_key(
        action: str = "list",
        org_id: str = "",
        label: str = "",
        token_id: str = "",
        scopes: list[str] | None = None,
        expires_in_days: int | None = None,
        product: str = DEFAULT_PRODUCT,
        confirm: bool = False,
        allow_stale_toolkit: bool = False,
    ) -> dict:
        return platform_service_key(
            action, org_id=org_id, label=label, token_id=token_id, scopes=scopes, expires_in_days=expires_in_days,
            product=product, confirm=confirm, allow_stale_toolkit=allow_stale_toolkit,
        )


__all__ = ["ACTIONS", "PLATFORM_KEY_SCOPES", "platform_service_key", "register"]
