"""Per-AGENT store of the platform grants an org holds (`assistant.agent_grants`, KB § PATTERNS/backend/platform-grants.md).

The seed `CredentialStore` is keyed by `(org_id, provider)`; every grant here has `provider='agents'`, so it could keep ONE
row per org and a second agent's grant silently replaced the first (the 2026-12 review). This store keys the row by
`(org_id, provider, agent_key)`: ONE named deviation from the seed store, N=1 consumer, so it stays product-local (the seed
`CredentialStore` is untouched). Same at-rest shape as the seed store: Fernet(JSON({"value": <token>})) in `encrypted_tokens`,
non-secret `metadata` plaintext, decrypt failures fail loud (`CredentialDecryptError`, never `None`).

Protocol + Fake + Real; the factory is `app.services.agents_grant._store()` (it refuses an unusable `ENCRYPTION_KEY`).

Until migration 026's follow-up contract drops the legacy `(org_id, provider)` primary key, a SECOND agent's row for an org
is refused by that key (a 23505 -> the receiver answers 500 `grant_store_failed`): loud, never an overwrite.
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional, Protocol

from noctusai_lib.security.encrypted_tokens import decrypt, encrypt
from noctusai_lib.security.token_store import CredentialDecryptError

logger = logging.getLogger(__name__)

PROVIDER = "agents"
TABLE = "agent_grants"
CONFLICT_TARGET = "org_id,provider,agent_key"


@dataclass(frozen=True)
class StoredAgentGrant:
    org_id: str
    agent_key: str
    tokens: dict
    metadata: dict = field(default_factory=dict)
    updated_at: Optional[datetime] = None


class AgentGrantStore(Protocol):
    def get(self, org_id: str, agent_key: str) -> Optional[StoredAgentGrant]: ...

    def put(self, org_id: str, agent_key: str, tokens: dict, *, metadata: Optional[dict] = None) -> StoredAgentGrant: ...

    def delete(self, org_id: str, agent_key: str) -> bool: ...

    def agent_keys(self, org_id: str) -> list[str]: ...


class FakeAgentGrantStore:
    """In-memory; same upsert/idempotent-delete semantics as the Real."""

    def __init__(self) -> None:
        self._rows: dict[tuple[str, str], StoredAgentGrant] = {}

    def get(self, org_id: str, agent_key: str) -> Optional[StoredAgentGrant]:
        return self._rows.get((org_id, agent_key))

    def put(self, org_id: str, agent_key: str, tokens: dict, *, metadata: Optional[dict] = None) -> StoredAgentGrant:
        row = StoredAgentGrant(org_id, agent_key, dict(tokens), dict(metadata or {}), datetime.now(timezone.utc))
        self._rows[(org_id, agent_key)] = row
        return row

    def delete(self, org_id: str, agent_key: str) -> bool:
        return self._rows.pop((org_id, agent_key), None) is not None

    def agent_keys(self, org_id: str) -> list[str]:
        return sorted(k for (o, k) in self._rows if o == org_id)


class SupabaseAgentGrantStore:
    """Fernet-encrypted rows over the admin client (service role; the table has no browser policy, tier:service)."""

    def __init__(self, client: Any, fernet_key: bytes, *, table: str = TABLE) -> None:
        if not fernet_key:
            raise ValueError("SupabaseAgentGrantStore requires a non-empty fernet_key")
        self._client, self._key, self._table = client, fernet_key, table

    def _scoped(self, query: Any, org_id: str, agent_key: str) -> Any:
        return query.eq("org_id", org_id).eq("provider", PROVIDER).eq("agent_key", agent_key)

    def get(self, org_id: str, agent_key: str) -> Optional[StoredAgentGrant]:
        resp = self._scoped(self._client.table(self._table).select("*"), org_id, agent_key).limit(1).execute()
        rows = resp.data or []
        if not rows:
            return None
        row = rows[0]
        try:
            tokens = json.loads(decrypt(row["encrypted_tokens"], self._key))
        except ValueError as exc:
            logger.error("agent_grants: row exists for (%s, %s) but failed to decrypt", org_id, agent_key)
            raise CredentialDecryptError(f"cannot decrypt stored agent grant for ({org_id}, {agent_key})") from exc
        return StoredAgentGrant(org_id, agent_key, tokens, dict(row.get("metadata") or {}))

    def put(self, org_id: str, agent_key: str, tokens: dict, *, metadata: Optional[dict] = None) -> StoredAgentGrant:
        now = datetime.now(timezone.utc)
        meta = dict(metadata or {})
        payload = {
            "org_id": org_id, "provider": PROVIDER, "agent_key": agent_key,
            "encrypted_tokens": encrypt(json.dumps(tokens, separators=(",", ":")), self._key),
            "metadata": meta, "updated_at": now.isoformat(),
        }
        self._client.table(self._table).upsert(payload, on_conflict=CONFLICT_TARGET).execute()
        return StoredAgentGrant(org_id, agent_key, dict(tokens), meta, now)

    def delete(self, org_id: str, agent_key: str) -> bool:
        resp = self._scoped(self._client.table(self._table).delete(), org_id, agent_key).execute()
        return bool(resp.data)

    def agent_keys(self, org_id: str) -> list[str]:
        resp = self._client.table(self._table).select("agent_key").eq("org_id", org_id).eq("provider", PROVIDER).execute()
        return sorted(r["agent_key"] for r in (resp.data or []) if r.get("agent_key"))
