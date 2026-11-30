"""Browser-bound, single-use OAuth ``state`` for every SW consent flow -- the seed ``OAuthStateStore``, consumed.

Security context
----------------
The OAuth ``state`` round-trips through a THIRD-PARTY redirect (Google / Facebook / Instagram) with no session
header on the way back, so a callback cannot take ``Depends(get_current_user_org)``. Until 2026-11-30 the state was
an HMAC-signed ``{org}:{nonce}[:{marca}]:{hmac}`` token. A signature only proves "this server issued it": whoever
started a flow could hand the consent URL to a victim and the callback stored the VICTIM's grant under the
attacker's org (login-CSRF / account linking), and the same state could be replayed while Google's code was valid.

What this module does instead (``noctusai_lib.security.oauth.state_store``, table ``social_wiring.oauth_states``,
migration ``oauth_states``):

* :func:`issue_oauth_state` (at ``oauth/start``, behind the authenticated session) mints an opaque 256-bit state
  bound server-side to (provider, org, user, redirect URI, optional marca) and a random browser nonce, and
  :func:`bind_browser` puts that nonce in a host-only ``__Host-`` HttpOnly, Secure, SameSite=Lax cookie on the
  STARTING browser's response (Lax: the provider's redirect back is a top-level GET, so the cookie travels).
* :func:`consume_state` (at the callback) returns ``(org_id, marca)`` ONCE, only when the request carries that
  browser's cookie (``binding=``); a missing / foreign cookie, an unknown / replayed / expired state or one issued
  for another provider is a strict ``400`` -- and a refused attempt burns the state (the seed's atomic
  ``DELETE ... RETURNING``). The org is NEVER read from the URL.

One cookie name per provider, so connecting two providers in parallel in one browser does not cross the flows.
"""
from __future__ import annotations

from typing import Optional
from uuid import UUID

from fastapi import Depends, HTTPException, Request, Response, status
from noctusai_lib.security.oauth import IssuedState, OAuthStateStore, make_oauth_state_store
from noctusai_lib.security.oauth.state_store import DEFAULT_TTL_SECONDS

from app.config import SocialWiringSettings
from app.dependencies import get_admin_client, get_settings

__all__ = [
    "COOKIE_MAX_AGE",
    "binding_cookie_name",
    "binding_from",
    "bind_browser",
    "clear_browser_binding",
    "consume_state",
    "get_oauth_state_store",
    "issue_oauth_state",
]

COOKIE_MAX_AGE = DEFAULT_TTL_SECONDS
_TABLE = "oauth_states"


def binding_cookie_name(provider: str) -> str:
    """``__Host-`` prefix: the browser only accepts it Secure, Path=/ and host-only (no ``Domain``)."""
    return f"__Host-sw_oauth_{provider}"


def get_oauth_state_store(cfg: SocialWiringSettings = Depends(get_settings)) -> OAuthStateStore:
    """FastAPI DI seam (tests override it with the seed ``FakeOAuthStateStore``).

    Real store over the service-role admin client + the product Fernet key (``ENCRYPTION_KEY``, the same key the
    credential vault uses). No key => 503, never a silent in-memory fallback: a per-process store would refuse every
    callback that lands on another worker and lose all flows on restart.
    """
    from app.services.credential_vault import EncryptionNotConfigured, require_fernet

    key = cfg.encryption_key
    try:
        require_fernet(key)
    except EncryptionNotConfigured as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="ENCRYPTION_KEY not configured: OAuth flows are unavailable.",
        ) from exc
    return make_oauth_state_store(client=get_admin_client(), fernet_key=key.encode("utf-8"), table=_TABLE)


def issue_oauth_state(
    store: OAuthStateStore,
    *,
    provider: str,
    org_id: UUID,
    user_id: str,
    redirect_uri: str,
    marca_id: str = "",
    code_verifier: str = "",
) -> IssuedState:
    """Mint the state for a flow the AUTHENTICATED caller starts. ``org_id`` MUST come from the session, never the
    request. A newer start by the same user for the same provider supersedes the older one (seed behaviour)."""
    return store.issue(
        provider=provider,
        org_id=str(org_id),
        user_id=str(user_id),
        redirect_uri=redirect_uri,
        code_verifier=code_verifier,
        context=marca_id or "",
    )


def bind_browser(response: Response, provider: str, issued: IssuedState) -> Response:
    """Hand the flow's nonce to the starting browser (the only thing that can complete it)."""
    response.set_cookie(
        binding_cookie_name(provider), issued.browser_nonce, max_age=COOKIE_MAX_AGE,
        path="/", secure=True, httponly=True, samesite="lax",
    )
    return response


def clear_browser_binding(response: Response, provider: str) -> Response:
    response.delete_cookie(binding_cookie_name(provider), path="/", secure=True, httponly=True, samesite="lax")
    return response


def binding_from(request: Request, provider: str) -> Optional[str]:
    return request.cookies.get(binding_cookie_name(provider))


def consume_state(
    store: OAuthStateStore, state: Optional[str], *, provider: str, binding: Optional[str],
) -> tuple[UUID, str]:
    """``(org_id, marca_id_or_empty)`` of a state this server issued TO THIS BROWSER for ``provider`` -- once.

    Anything else is a strict 400 (forged, replayed, expired, another provider, no / another browser's cookie).
    """
    record = store.consume(state, provider=provider, binding=binding) if state else None
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="OAuth state invalid, expired, already used or started in another browser.",
        )
    try:
        return UUID(record.org_id), record.context
    except ValueError as exc:  # the store only ever holds the session org we wrote; a non-UUID is corruption
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="OAuth state does not encode a valid org_id.",
        ) from exc
