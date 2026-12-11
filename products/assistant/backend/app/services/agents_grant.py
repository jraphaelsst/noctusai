"""The platform grant that wires an org to the `agents` product (KB § PATTERNS/backend/platform-grants.md), product half.

`agents` MINTS the owner-assistant agent's personal channel token and DELIVERS it (`PUT /api/platform/grants/agents`, a one-shot
delivery token); nobody pastes it. This module is what the Assistant does with it:

* `on_grant`  -> the credential is stored Fernet-encrypted in `assistant.agent_grants` (`AgentGrantStore`, key
  `ENCRYPTION_KEY`, ONE ROW PER (org, agent)) with its non-secret metadata (grant id, agent key, token prefix); a re-grant of
  the SAME agent replaces it, a grant of ANOTHER agent adds its own row and touches nothing else. The agent comes from the
  seed receiver (`GrantReceived.agent_key`, `require_agent_key=True` + a delivery token bound to that agent).
  The append-only `agent_grants_eventos` row (concedido / rotacionado / agente_alterado) is written by a trigger in the same
  transaction.
* `on_revoke` -> ONLY that agent's row is deleted (idempotent); the trigger writes `revogado`.
* `acesso_do_org(org_id, agent_key)` -> what a live reply needs for ONE org and ONE agent: the channel client + the agent key,
  or `None` when the org has no live grant for THAT agent. The key is REQUIRED: a caller names the agent it speaks for (the
  WhatsApp line pins `AGENTE_ASSISTENTE_PESSOAL`), it never takes "whatever grant the org has". A missing grant is a declared
  refusal to reply, never a Fake and never a boot failure.

The credential is a secret: it is never logged, never echoed. Only its prefix (metadata) is ever shown.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Optional
from uuid import UUID

from noctusai_lib.config.product_urls import resolve_product_url
from noctusai_lib.integrations.agents_channel import AgentsClient, make_agents_client
from noctusai_lib.security.api_keys import require_fernet
from noctusai_seed.platform_grants_router import GrantReceived, GrantRevoked, create_platform_grants_router

from app.config import settings
from app.services.agent_grant_store import AgentGrantStore, SupabaseAgentGrantStore

logger = logging.getLogger(__name__)

#: `provider` of the row (the CHECK in migration 023 allows only this one); `table` of the per-agent grant store.
PROVIDER = "agents"
TABLE = "agent_grants"
#: The owner's WhatsApp assistant: the agent the live reply path speaks for (the `agents` registry's only `assistant` entry
#: until a second one is added). Pinned in code, never read off a grant row.
AGENTE_ASSISTENTE_PESSOAL = "assistente-pessoal"
_META_FIELDS = ("grant_id", "agent_key", "token_prefix", "scopes", "expires_at")

# DI slot (never an import-time singleton): ``None`` = build the real encrypted store per call.
_store_factory: Optional[Callable[[], Any]] = None


def configure_grant_store(store_factory: Optional[Callable[[], Any]] = None) -> None:
    """Set (or, with ``None``, reset) the credential-store factory."""
    global _store_factory
    _store_factory = store_factory


def _store() -> AgentGrantStore:
    if _store_factory is not None:
        return _store_factory()
    from app.dependencies import get_admin_client

    # Raises EncryptionNotConfigured when ENCRYPTION_KEY is unusable: a deploy gap, never a plaintext write.
    require_fernet(settings.encryption_key)
    return SupabaseAgentGrantStore(get_admin_client(), settings.encryption_key.encode("utf-8"), table=TABLE)


def on_grant(grant: GrantReceived) -> None:
    if not grant.agent_key:  # the receiver (`require_agent_key=True`) already refuses this; a sink never guesses an agent
        raise ValueError("agent grant without an agent_key")
    store = _store()
    meta: dict[str, Any] = {k: grant.metadata.get(k) for k in _META_FIELDS if grant.metadata.get(k) is not None}
    meta["agent_id"] = grant.agent_id
    meta["agent_key"] = grant.agent_key  # the row's key is authoritative over whatever the sender put in metadata
    store.put(str(grant.org_id), grant.agent_key, {"value": grant.credential}, metadata=meta)
    logger.info("assistant: agents grant stored org=%s agent=%s grant_id=%s", grant.org_id, grant.agent_key, meta.get("grant_id"))


def on_revoke(revoked: GrantRevoked) -> None:
    if not revoked.agent_key:
        raise ValueError("agent revoke without an agent_key")
    removed = _store().delete(str(revoked.org_id), revoked.agent_key)
    logger.info("assistant: agents grant revoked org=%s agent=%s existed=%s", revoked.org_id, revoked.agent_key, removed)


def build_router(get_auth_context: Callable[..., Any]):
    """The seed receiver (`PUT/DELETE /api/platform/grants/agents?agent_key=K`) wired to this sink: one row per agent, so the
    receiver REQUIRES the agent key and a delivery token bound to it."""
    return create_platform_grants_router(
        get_auth_context=get_auth_context, on_grant=on_grant, on_revoke=on_revoke, issuer="agents", require_agent_key=True,
    )


# ── what the live reply reads ─────────────────────────────────────────────────
@dataclass(frozen=True)
class AgentsAccess:
    """The agents channel for ONE org: its client (bearer = the org's grant token) and the agent the grant names."""

    client: AgentsClient
    agent_key: str


def _expirada(expires_at: Any) -> bool:
    if not expires_at:
        return False
    try:
        when = datetime.fromisoformat(str(expires_at).replace("Z", "+00:00"))
    except ValueError:
        logger.warning("assistant: unparseable agents grant expires_at -- treated as expired")
        return True  # fail closed: an expiry we cannot read is not a live grant
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    return when <= datetime.now(timezone.utc)


def agents_base_url() -> Optional[str]:
    try:
        return resolve_product_url("agents")
    except ValueError:
        logger.warning("assistant: cannot resolve the agents base URL (PRODUCT_URL_AGENTS unset)")
        return None


def acesso_do_org(org_id: UUID | str, agent_key: str, *, store: Any = None) -> Optional[AgentsAccess]:
    """The org's live access to ONE agent, or ``None`` (no grant for that agent / expired / no token / no agents URL).
    ``agent_key`` is REQUIRED: the grant of another agent is never returned. A store that cannot be READ (decrypt error, DB
    down) raises: the caller records an error, it must not read as "not granted"."""
    if not agent_key:
        raise ValueError("acesso_do_org needs the agent_key the caller speaks for")
    row = (store or _store()).get(str(org_id), agent_key)
    if row is None:
        return None
    token = (row.tokens or {}).get("value")
    if not token or _expirada((row.metadata or {}).get("expires_at")):
        return None
    client = make_agents_client(token=token, base_url=agents_base_url(), allow_fake=False)
    return AgentsAccess(client=client, agent_key=agent_key) if client is not None else None
