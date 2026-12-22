"""Authenticator-assurance-level (``aal``) reading — the ONLY place the claim is decoded.

Supabase stamps every access token with ``aal`` = ``"aal1"`` (one factor)
or ``"aal2"`` (a verified TOTP factor on top). ``auth.get_user`` returns
only the user, never the claims, so the platform never saw the level.

SECURITY — read this before calling anything here
-------------------------------------------------
Decoding a JWT *without verifying its signature* is only sound when the
token was ALREADY authenticated by the auth provider. An unverified claim
from a client-supplied token is attacker-controlled (a forged ``aal2``).
So the public surface is shaped to make the unsafe call impossible:

* :func:`read_aal` takes the ``validated_user`` that ``auth.get_user``
  returned for this token (see ``validate_bearer_token``) and refuses
  unless the token's ``sub`` claim equals that user's id — the token is
  bound to an acceptance, not merely "some JWT".
* :func:`read_aal_issued` is for a token the auth provider handed *us*
  directly (a refresh / verify response we received server-side),
  never one a client sent.

Anything missing, garbled or unbound resolves to ``"aal1"`` — never to
``"aal2"``. Fail toward the weaker assurance.
"""
from __future__ import annotations

import base64
import json
import logging
from typing import Any, Literal, Optional

logger = logging.getLogger(__name__)

Aal = Literal["aal1", "aal2"]


def _claims(token: str) -> dict[str, Any]:
    """PRIVATE. Unverified payload decode — never call outside this module."""
    try:
        payload = token.split(".")[1]
        payload += "=" * (-len(payload) % 4)
        data = json.loads(base64.urlsafe_b64decode(payload.encode("ascii")))
    except (IndexError, ValueError, TypeError, AttributeError) as exc:
        logger.debug("mfa.aal: undecodable token (%s) — treating as aal1", type(exc).__name__)
        return {}
    return data if isinstance(data, dict) else {}


def _aal_of(claims: dict[str, Any]) -> Aal:
    return "aal2" if claims.get("aal") == "aal2" else "aal1"


def read_aal(access_token: str, *, validated_user: Any) -> Aal:
    """The ``aal`` of a client-supplied token ALREADY accepted by ``auth.get_user``.

    ``validated_user`` is the user object that call returned. The token's
    ``sub`` must equal ``validated_user.id``; otherwise (or on any
    missing/garbled claim) the result is ``"aal1"``.
    """
    if validated_user is None:
        return "aal1"
    claims = _claims(access_token)
    uid = getattr(validated_user, "id", None)
    if uid is None or str(claims.get("sub")) != str(uid):
        return "aal1"
    return _aal_of(claims)


def read_session_claims(access_token: Optional[str], *, user_id: Any) -> tuple[Optional[str], Aal]:
    """``(session_id, aal)`` of a client-supplied token bound to ``user_id``.

    The org picker keys a selection to the Supabase auth ``session_id`` (one login).
    Same binding rule as :func:`read_aal`: the token's ``sub`` must equal ``user_id``
    (the id ``auth.get_user`` returned for it), else ``(None, "aal1")`` -- unknown is
    never a session and never ``aal2``. A non-JWT credential (a cookie-session id)
    decodes to nothing and lands here too.
    """
    if not access_token or user_id is None:
        return None, "aal1"
    claims = _claims(access_token)
    if str(claims.get("sub")) != str(user_id):
        return None, "aal1"
    sid = claims.get("session_id")
    return (str(sid) if sid else None), _aal_of(claims)


def read_sign_in(access_token: Optional[str], *, user_id: Any) -> tuple[Optional[str], Optional[int]]:
    """``(method, epoch)`` of the FIRST factor this login used (the ``amr`` claim: ``password`` / ``oauth`` / ``otp`` /
    ``recovery`` ...). The epoch is the sign-in itself: a refresh keeps it, so it bounds a session's absolute age. Same
    binding rule as :func:`read_aal`; anything unknown is ``(None, None)`` and callers fail closed."""
    if not access_token or user_id is None:
        return None, None
    claims = _claims(access_token)
    if str(claims.get("sub")) != str(user_id):
        return None, None
    entries = [e for e in claims.get("amr") or [] if isinstance(e, dict) and isinstance(e.get("timestamp"), int) and e.get("method") not in ("totp", "mfa/phone")]
    if not entries:
        return None, None
    first = min(entries, key=lambda e: e["timestamp"])
    return str(first.get("method") or "") or None, first["timestamp"]


def read_aal_issued(access_token: Optional[str]) -> Optional[Aal]:
    """The ``aal`` of a token the auth provider issued to US (server-side).

    ``None`` when there is no token. NEVER pass a client-supplied token.
    """
    if not access_token:
        return None
    return _aal_of(_claims(access_token))


__all__ = ["Aal", "read_aal", "read_aal_issued", "read_session_claims", "read_sign_in"]
