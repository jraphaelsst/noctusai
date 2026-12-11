"""Platform-grant RECEIVER router factory (product side of a grant).

    PUT    /api/platform/grants/{issuer}[?agent_key=K]  {credential, agent_id?, metadata?} -> 204
    DELETE /api/platform/grants/{issuer}[?agent_key=K]                                      -> 204

The control plane (``agents``) delivers through
``noctusai_lib.api.auth.grants.GrantDelivery`` with a one-shot delivery token.

Security shape:

* The **org comes from the authenticated delivery token** (``ctx.org_id``),
  never the body — the body model forbids extra fields, so a smuggled
  ``org_id`` is a 422.
* No/invalid token -> strict **401** (from the product's ``get_auth_context``).
* A token without scope ``platform:grant-receive``, not minted by the
  configured ``issuer``, or a path ``{issuer}`` other than the configured one
  -> **403**. A user session is refused too (403, ``product_required``).
* **Per-agent grants.** A product that keeps one credential row PER AGENT builds the router with
  ``require_agent_key=True``. The agent is named by the ``agent_key`` query param on PUT and DELETE (a query param,
  not a body field, so an older receiver that forbids extra body fields still accepts the same sender). On PUT a
  sender that only sets ``metadata.agent_key`` (the pre-change agents sender) is read from there: that is the one
  transition rule, and when both are present they must agree (422 ``agent_key_mismatch``). Nothing is ever
  guessed: no key at all is 422 ``agent_key_required`` in that mode, and ``None`` otherwise (legacy single-row
  receivers keep working unchanged).
* The delivery token can be bound to ONE agent with the scope ``platform:grant-agent:<agent_key>``
  (:func:`~noctusai_lib.api.auth.session.grant_agent_scope`). When an agent is named, a token bound to another agent
  is 403 ``agent_not_allowed``; in ``require_agent_key`` mode a token bound to no agent is 403
  ``agent_scope_missing`` (no silent fallback to "any agent").
* Storage is the product's concern: the router hands a :class:`GrantReceived`
  to the product-supplied ``on_grant`` sink (sync or async) and never logs or
  echoes the credential.

Decoupling: imports nothing from ``app.*``; every product concern is a kwarg
(Class-B DI seam). See ``KB § PATTERNS/backend/platform-grants.md``.
"""
from __future__ import annotations

import inspect
import logging
import re
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Optional, Union
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, Field

from noctusai_lib.api.auth._blocking import run_blocking
from noctusai_lib.api.auth.session.token_policy import (
    GRANT_AGENT_SCOPE_PREFIX,
    GRANT_RECEIVE_SCOPE,
    grant_agent_scope,
)
from noctusai_lib.api.auth.session.types import AuthContext

logger = logging.getLogger(__name__)

__all__ = [
    "GrantReceived",
    "GrantRevoked",
    "create_platform_grants_router",
]

_Maybe = Union[None, Awaitable[None]]


@dataclass(frozen=True)
class GrantReceived:
    """What the product's sink stores. ``credential`` is a secret — encrypt it."""

    org_id: UUID
    issuer: str
    credential: str = field(repr=False)  # a secret: never in a repr / log line / traceback
    agent_id: Optional[str]
    metadata: dict[str, Any]
    delivery_token_id: Optional[UUID]
    #: The agent this credential is for (``None`` only for a legacy single-row receiver).
    agent_key: Optional[str] = None


@dataclass(frozen=True)
class GrantRevoked:
    org_id: UUID
    issuer: str
    #: The agent whose grant is revoked (``None`` only for a legacy single-row receiver).
    agent_key: Optional[str] = None


class _GrantBody(BaseModel):
    # hide_input_in_errors: a 422 must not echo the body (the credential) back or into a log
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    credential: str = Field(min_length=8, max_length=4096, repr=False)
    agent_id: Optional[str] = Field(default=None, max_length=128)
    metadata: dict[str, Any] = Field(default_factory=dict)


_AGENT_KEY_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")


def _valid_agent_key(value: Any) -> str:
    if not isinstance(value, str) or not _AGENT_KEY_RE.match(value):
        raise HTTPException(status_code=422, detail="agent_key_invalid")
    return value


async def _call(fn: Callable[[Any], _Maybe], arg: Any) -> None:
    if inspect.iscoroutinefunction(fn):
        await fn(arg)
        return
    result = await run_blocking(lambda: fn(arg))
    if inspect.isawaitable(result):
        await result


def create_platform_grants_router(
    *,
    get_auth_context: Callable[..., Any],
    on_grant: Callable[[GrantReceived], _Maybe],
    on_revoke: Callable[[GrantRevoked], _Maybe],
    issuer: str = "agents",
    scope: str = GRANT_RECEIVE_SCOPE,
    require_agent_key: bool = False,
) -> APIRouter:
    """Build the receiver router.

    Args:
        get_auth_context: the product's ``make_get_auth_context(...)`` dep
            (401 on a missing/invalid credential).
        on_grant: product sink storing the credential (``GrantReceived``).
        on_revoke: product sink dropping it (``GrantRevoked``).
        issuer: the only control plane accepted (default ``"agents"``).
        scope: the scope the delivery token must carry.
        require_agent_key: the product keeps one credential row per agent: every PUT/DELETE must name its agent and
            the delivery token must be bound to it (see the module docstring). ``False`` = legacy single-row receiver.
    """
    router = APIRouter(prefix="/api/platform/grants", tags=["platform-grants"])

    def _authorize(ctx: AuthContext, path_issuer: str) -> None:
        if ctx.caller_kind != "product":
            raise HTTPException(status_code=403, detail="product_required")
        if scope not in ctx.scopes:
            raise HTTPException(status_code=403, detail="scope_missing")
        if ctx.issuer != issuer or path_issuer != issuer:
            raise HTTPException(status_code=403, detail="issuer_not_allowed")

    def _bind_agent(ctx: AuthContext, agent_key: Optional[str]) -> None:
        """The delivery token may only act for the agent it is bound to."""
        bound = [x for x in ctx.scopes if x.startswith(GRANT_AGENT_SCOPE_PREFIX)]
        if agent_key is None:
            return
        if bound:
            if grant_agent_scope(agent_key) not in bound:
                raise HTTPException(status_code=403, detail="agent_not_allowed")
        elif require_agent_key:
            raise HTTPException(status_code=403, detail="agent_scope_missing")

    @router.put("/{path_issuer}", status_code=204)
    async def receive_grant(
        path_issuer: str,
        body: _GrantBody,
        agent_key: Optional[str] = Query(default=None, max_length=128),
        ctx: AuthContext = Depends(get_auth_context),
    ) -> Response:
        _authorize(ctx, path_issuer)
        meta_key = body.metadata.get("agent_key")
        if agent_key is not None:
            agent_key = _valid_agent_key(agent_key)
        if meta_key is not None:
            meta_key = _valid_agent_key(meta_key)
        if agent_key is not None and meta_key is not None and agent_key != meta_key:
            raise HTTPException(status_code=422, detail="agent_key_mismatch")
        agent_key = agent_key or meta_key  # transition rule: a legacy sender names the agent in metadata only
        if agent_key is None and require_agent_key:
            raise HTTPException(status_code=422, detail="agent_key_required")
        _bind_agent(ctx, agent_key)
        try:
            await _call(
                on_grant,
                GrantReceived(
                    org_id=ctx.org_id,
                    issuer=issuer,
                    credential=body.credential,
                    agent_id=body.agent_id,
                    metadata=dict(body.metadata),
                    delivery_token_id=ctx.api_token_id,
                    agent_key=agent_key,
                ),
            )
        except Exception:
            logger.exception("platform_grant_store_failed org=%s issuer=%s", ctx.org_id, issuer)
            raise HTTPException(status_code=500, detail="grant_store_failed")
        return Response(status_code=204)

    @router.delete("/{path_issuer}", status_code=204)
    async def revoke_grant(
        path_issuer: str,
        agent_key: Optional[str] = Query(default=None, max_length=128),
        ctx: AuthContext = Depends(get_auth_context),
    ) -> Response:
        _authorize(ctx, path_issuer)
        if agent_key is not None:
            agent_key = _valid_agent_key(agent_key)
        elif require_agent_key:
            raise HTTPException(status_code=422, detail="agent_key_required")
        _bind_agent(ctx, agent_key)
        try:
            await _call(on_revoke, GrantRevoked(org_id=ctx.org_id, issuer=issuer, agent_key=agent_key))
        except Exception:
            logger.exception("platform_grant_revoke_failed org=%s issuer=%s", ctx.org_id, issuer)
            raise HTTPException(status_code=500, detail="grant_revoke_failed")
        return Response(status_code=204)

    return router
