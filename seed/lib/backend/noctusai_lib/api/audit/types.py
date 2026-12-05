"""Shared value types for the audit-trail seed module.

Kept dependency-free (no ``fastapi``/``starlette`` imports) so
``noctusai_lib.domain.action_log`` and other non-ASGI callers can build
an :class:`AuditEntry` without pulling in the web-framework layer.
"""
from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Literal, Mapping, Optional

from noctusai_lib.api.token_link import token_fingerprint

#: Path-parameter names that carry a bearer credential (an approval / report link token, a webhook routing token, a signature):
#: the audit row stores their FINGERPRINT, never the value (owner mandate: a token must never land in a table or a log).
#: Judged on the LAST ``_``-separated segment of the name, never a substring: ``invite_token``/``app_secret`` are secrets, while
#: ``token_id``/``feature_key``/``signup_id``/``assignments`` are identifiers the audit trail must keep readable. A bare ``key``
#: segment is an identifier (``item_key``, ``{key}``) unless the name is a known credential-key shape.
_SECRET_LAST_SEGMENTS = frozenset({"token", "secret", "signature", "sig", "password", "hmac"})
_SECRET_KEY_NAMES = frozenset({"api_key", "apikey", "secret_key", "private_key", "access_key", "service_role_key"})


def is_secret_param_name(name: str) -> bool:
    lowered = str(name).lower()
    return lowered in _SECRET_KEY_NAMES or lowered.rsplit("_", 1)[-1] in _SECRET_LAST_SEGMENTS


#: Path-parameter names that carry a PHONE-derived identifier (a WhatsApp `chat_id` is `<digits>@c.us`): the audit row is
#: append-only and kept 400 days, so the value is stored as a KEYED hash, never in clear (data-retention gap L5). Whole name or
#: last ``_`` segment: ``chat_id`` / ``chat_jid`` / ``phone`` / ``telefone`` / ``whatsapp_phone`` -- not ``chat_message_id``.
_PHONE_PARAM_NAMES = frozenset({"chat_id", "chat_jid", "wa_id", "msisdn"})
_PHONE_LAST_SEGMENTS = frozenset({"phone", "telefone", "msisdn"})
_PII_PREFIX = "chat:"
_PII_UNKEYED = "chat:unkeyed"
_pii_key: Optional[bytes] = None


def is_phone_param_name(name: str) -> bool:
    lowered = str(name).lower()
    return lowered in _PHONE_PARAM_NAMES or lowered.rsplit("_", 1)[-1] in _PHONE_LAST_SEGMENTS


def configure_audit_pii_key(key: Optional[str]) -> None:
    """Install (or clear, with ``None``) the process-wide key the audit trail hashes phone-derived path params with. Wired by
    ``configure_app`` from settings; a product never calls it."""
    global _pii_key
    _pii_key = key.encode("utf-8") if key else None


def resolve_audit_pii_key(*, audit_pii_hash_key: str = "", jwt_secret: str = "") -> Optional[str]:
    """The explicit ``audit_pii_hash_key``; else a DOMAIN-SEPARATED derivation of ``jwt_secret`` (HMAC under a fixed label,
    never the signing secret itself); else ``None`` (no key: values are recorded as ``chat:unkeyed``)."""
    if audit_pii_hash_key:
        return audit_pii_hash_key
    if jwt_secret:
        return hmac.new(jwt_secret.encode("utf-8"), b"noctus:audit-pii-hash:v1", hashlib.sha256).hexdigest()
    return None


def pii_fingerprint(value: str) -> str:
    """``chat:<16 hex>`` = HMAC-SHA256(key, value). Joinable: hash the id you are investigating with the same key and match.
    Not reversible without the key (a bare hash of a phone number would be: the space is small). No key -> ``chat:unkeyed``."""
    if _pii_key is None:
        return _PII_UNKEYED
    return _PII_PREFIX + hmac.new(_pii_key, str(value).strip().lower().encode("utf-8"), hashlib.sha256).hexdigest()[:16]


def redact_path_params(params: Mapping[str, Any]) -> dict[str, Any]:
    """``params`` with every secret-named value replaced by ``token_fingerprint(value)`` and every phone-derived value by
    ``pii_fingerprint(value)`` (idempotent: a fingerprint stays)."""
    out: dict[str, Any] = {}
    for name, value in dict(params or {}).items():
        if value is not None and is_secret_param_name(name) and not str(value).startswith("tok:"):
            out[name] = token_fingerprint(str(value))
        elif value is not None and is_phone_param_name(name) and not str(value).startswith(_PII_PREFIX):
            out[name] = pii_fingerprint(str(value))
        else:
            out[name] = value
    return out

#: Who/what issued the request. Detected by
#: :func:`noctusai_lib.api.audit.detect.detect_actor_kind` from the
#: ``X-Noctus-Client`` header + User-Agent — independent of whether an
#: *identity* (user/org) resolved at all, so a headless-browser hitting
#: an unauthenticated route still records as ``"agent"``, not ``"user"``.
ActorKind = Literal["user", "agent", "service"]


@dataclass(frozen=True)
class AuditActor:
    """The identity resolved by the seed's auth dependencies, stashed on
    ``request.state.audit_actor``. All fields are optional because the
    two call sites that populate it resolve different amounts of
    identity (``ProductDependencies.get_current_user`` only ever knows
    ``user_id``; ``make_get_current_user_org`` additionally resolves
    ``org_id``). A request that never reaches an auth dependency (a
    public route) has no actor at all — :class:`AuditMiddleware` reads
    ``None`` in that case, never a synthesized placeholder.
    """

    user_id: Optional[str] = None
    org_id: Optional[str] = None
    role: Optional[str] = None
    #: Org picker (platform staff acting in a customer org): ``org_id`` is the TARGET org
    #: (the client sees the DATA CHANGES staff make in their org), ``acting_org_id`` the
    #: staff member's HOME org and ``act_as_session_id`` the ``platform_org_selections.id``.
    #: Both ``None`` for every ordinary request. Selection start/end/swap and reads are
    #: logged with ``org_id=None`` (platform-only) -- the client never sees staff browse.
    acting_org_id: Optional[str] = None
    act_as_session_id: Optional[str] = None


@dataclass(frozen=True)
class AuditEntry:
    """One recorded mutating request — the payload
    :class:`~noctusai_lib.api.audit.sink.AuditSink` implementations
    persist.

    ``product_slug`` is the catalog slug (``"social-wiring"``), NEVER
    the human-readable display name (``"Social Wiring"``,
    ``create_product_app(name=...)``) — matches
    ``public.audit_logs.product_slug`` (migration 053) verbatim, so a
    query never has to normalize both shapes.
    """

    product_slug: str
    method: str
    route_template: str
    path_params: Mapping[str, Any]
    status: int
    actor_kind: ActorKind
    client_hint: str
    correlation_id: Optional[str] = None
    duration_ms: Optional[float] = None
    actor: AuditActor = field(default_factory=AuditActor)
    occurred_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


__all__ = ["ActorKind", "AuditActor", "AuditEntry"]
