"""Server-side registry of what an agent can be granted to, and of the token scopes a grant mints.

Nothing here comes from request input: the product slug and agent key in a request are only a KEY into
:data:`GRANT_ENTRIES`, and every scope / issuer / label / stored-secret name a grant mints is read from this module
(CONTRACT D4: "scopes come only from server-side registries").

Two levels (ADR one-agentic-ops §C):

* :class:`GrantProduct` -- the RECEIVING product: schema, the channel issuer, and whether its receiver sink keeps one
  credential PER AGENT (``receiver_multi_agent``).
* :class:`GrantEntry` -- one grantable ``(product, agent_key)`` pair with its OWN tools token config. A product accepts
  many agents; a tools token (scope + stored secret) never reaches another agent: two entries never share a stored
  secret, and a scope is shared only by entries that bind their tools token to the agent (``tools_bind_agent``: the
  token row carries ``principal_agent_id``, so the product tells one process agent from another).

Adding an agent = one entry here (process agents: one key in :data:`PROCESSO_AGENT_KEYS`), in the same commit as the
product's receiver support for it.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable, Mapping

from app.clients.social_wiring import CRIACAO_TOOLS_TOKEN_KEY, JULIA_TOOLS_TOKEN_KEY
from app.dependencies import GRANT_CHANNEL_TOKEN_SCOPES
from noctusai_lib.api.auth.session import GRANT_RECEIVE_SCOPE, TokenScopeAllowList, grant_agent_scope

__all__ = [
    "GRANT_CHANNEL_SCOPES",
    "GRANT_ENTRIES",
    "GRANT_ISSUER",
    "GRANT_PRODUCTS",
    "GRANT_TOKEN_SCOPES",
    "PROCESSO_AGENT_KEYS",
    "PROCESSO_TOOLS_SCOPE",
    "PROCESSO_TOOLS_SECRET_PREFIX",
    "GrantEntry",
    "GrantProduct",
    "build_grant_entries",
    "get_grant_entry",
    "get_grant_product",
    "grant_token_scopes",
    "grantable_agent_keys",
    "list_grant_products",
    "processo_entry",
    "processo_tools_secret_name",
    "validate_entries",
]

#: The issuer agents stamps on the tokens it mints INTO a product schema (tools token, delivery token) and the
#: ``{issuer}`` of the receiver path (``PUT /api/platform/grants/agents``).
GRANT_ISSUER = "agents"

_AGENT_KEY = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")


@dataclass(frozen=True)
class GrantProduct:
    """One receiving product."""

    slug: str
    label: str
    #: The product's Postgres schema (where its ``api_tokens`` live).
    schema: str
    #: ``issuer`` stamped on the CHANNEL token (agents' own ``api_tokens``): the transport allowed to drive the agent.
    channel_issuer: str
    #: The product's receiver sink stores the delivered credential PER AGENT (``api_key:agents:<agent_key>``, keyed by the
    #: payload's ``metadata.agent_key``). ``False`` = the sink keeps ONE row for the product (the legacy shape), so only the
    #: entry marked ``legacy_receiver_row`` may be granted: delivering a second agent there would OVERWRITE the first
    #: agent's credential. Flip it in the same change that ships the product's per-agent sink.
    receiver_multi_agent: bool = False


@dataclass(frozen=True)
class GrantEntry:
    """One grantable ``(product, agent_key)`` pair."""

    product: GrantProduct
    agent_key: str
    #: Scope + label of the TOOLS token minted into the product's ``api_tokens`` (agents calls the product's tools with
    #: it). ALL THREE tools fields are set together, or none: an agent the product never serves tools to mints no tools
    #: token at all -- an unused standing credential is a liability, not a convenience.
    tools_scope: str | None = None
    tools_label: str | None = None
    #: The name the tools token's SECRET is stored under in agents' per-org encrypted credential store. A STORED name:
    #: renaming it orphans every org's token.
    tools_secret_name: str | None = None
    #: Mint the tools token with ``principal_agent_id`` = the org's agent instance (the product resolves WHICH agent calls
    #: from the token row). Required for a scope shared by several agents (``social-wiring:processo-tools``).
    tools_bind_agent: bool = False
    #: The product's receiver already stores THIS agent's credential in its single legacy row (SW: Julia ->
    #: ``api_key:agents``). Exactly the entry a ``receiver_multi_agent=False`` product may still be granted.
    legacy_receiver_row: bool = False

    @property
    def slug(self) -> str:
        return self.product.slug

    @property
    def label(self) -> str:
        return self.product.label

    @property
    def schema(self) -> str:
        return self.product.schema

    @property
    def channel_issuer(self) -> str:
        return self.product.channel_issuer

    @property
    def key(self) -> tuple[str, str]:
        return (self.product.slug, self.agent_key)

    @property
    def has_tools(self) -> bool:
        return self.tools_scope is not None

    @property
    def receiver_ready(self) -> bool:
        """The product's receiver can take this agent's credential without touching another agent's."""
        return self.product.receiver_multi_agent or self.legacy_receiver_row

    @property
    def notifies_revoke(self) -> bool:
        """Whether revoke may send the product's best-effort ``DELETE``. The DELETE names the agent (``?agent_key=``), which
        only a per-agent receiver reads; a single-row (legacy) receiver ignores it and drops its one row, so there only the
        legacy entry may send it. Any other entry's product learns of the revoke through the 401 its credential then gets."""
        return self.product.receiver_multi_agent or self.legacy_receiver_row

    def __post_init__(self) -> None:
        if not _AGENT_KEY.match(self.agent_key):
            raise ValueError(f"grant entry {self.product.slug!r}: agent_key {self.agent_key!r} is not a key")
        if len({self.tools_scope is None, self.tools_label is None, self.tools_secret_name is None}) != 1:
            raise ValueError(f"grant entry {self.key!r}: tools_scope / tools_label / tools_secret_name are all-or-none")
        if self.tools_bind_agent and not self.has_tools:
            raise ValueError(f"grant entry {self.key!r}: tools_bind_agent without a tools token")


SOCIAL_WIRING = GrantProduct(slug="social-wiring", label="Social Wiring", schema="social_wiring", channel_issuer="social-wiring")
#: The owner's personal WhatsApp line. It only RECEIVES the channel token (receiver sink: ``assistant`` migration 023 +
#: ``app/services/agents_grant.py``); agents never calls it back, so there is no tools token / secret.
#: Its receiver keeps one row PER AGENT (migration 026 + ``AgentGrantStore``), so a second agent (Bia) is granted beside the
#: WhatsApp assistant without touching its row.
ASSISTANT = GrantProduct(
    slug="assistant", label="Assistant", schema="assistant", channel_issuer="assistant", receiver_multi_agent=True,
)

#: Generic process-agent tools (ADR §C/§E): ONE scope for every process agent (SW ``POST /api/agentes/ferramentas/{nome}``;
#: SW tells the agents apart by the token's ``principal_agent_id`` and checks each tool's front against that agent's
#: profile), one stored secret PER agent.
PROCESSO_TOOLS_SCOPE = "social-wiring:processo-tools"
PROCESSO_TOOLS_SECRET_PREFIX = "social_wiring_tools_token:"

#: Process agents grantable to social-wiring (built on ``processo-base``). Empty until the first one is published --
#: adding one is one key here (it is granted only once SW's receiver stores per-agent credentials, see
#: :attr:`GrantProduct.receiver_multi_agent`).
PROCESSO_AGENT_KEYS: tuple[str, ...] = ()


def processo_tools_secret_name(agent_key: str) -> str:
    return f"{PROCESSO_TOOLS_SECRET_PREFIX}{agent_key}"


def processo_entry(agent_key: str, *, product: GrantProduct = SOCIAL_WIRING) -> GrantEntry:
    """The registry entry of one process agent on ``product`` (social-wiring)."""
    return GrantEntry(
        product=product, agent_key=agent_key,
        tools_scope=PROCESSO_TOOLS_SCOPE, tools_label=f"agents · ferramentas processo · {agent_key}",
        tools_secret_name=processo_tools_secret_name(agent_key), tools_bind_agent=True,
    )


def _fixed_entries(prods: Mapping[str, GrantProduct]) -> list[GrantEntry]:
    sw, assistant = prods[SOCIAL_WIRING.slug], prods[ASSISTANT.slug]
    return [
        # Julia: the stored names are rows already written fleet-wide -- they never change.
        GrantEntry(
            product=sw, agent_key="julia",
            tools_scope="social-wiring:lais-tools", tools_label="agents · ferramentas julia",
            tools_secret_name=JULIA_TOOLS_TOKEN_KEY, legacy_receiver_row=True,
        ),
        # The Diretor de Criacao. Before this entry its tools token was minted by NO code path: the agents side only READ
        # ``CRIACAO_TOOLS_TOKEN_KEY`` (``resolve_criacao_tools_token``: the per-org store, then the org's own
        # ``org_settings`` row) and the SW side only VERIFIED the scope (``criacao_ferramentas_service.CRIACAO_TOOLS_SCOPE``);
        # minting it per org was the open roadmap milestone M3 (``project-history/roadmaps/criacao-pipeline-2026-11.md``),
        # i.e. a hand-made token. The grant now mints it, keeping the scope and the stored name the reader already uses.
        GrantEntry(
            product=sw, agent_key="diretor-de-criacao",
            tools_scope="social-wiring:criacao-tools", tools_label="agents · ferramentas diretor de criacao",
            tools_secret_name=CRIACAO_TOOLS_TOKEN_KEY,
        ),
        GrantEntry(product=assistant, agent_key="assistente-pessoal"),
    ]


def build_grant_entries(
    processo_agent_keys: Iterable[str] = (), *, products: Mapping[str, GrantProduct] | None = None,
) -> dict[tuple[str, str], GrantEntry]:
    """The registry: the fixed entries + one :func:`processo_entry` per process agent key (validated by
    :func:`validate_entries`). ``products`` overrides a receiving product by slug (a test with a per-agent SW sink)."""
    prods = {SOCIAL_WIRING.slug: SOCIAL_WIRING, ASSISTANT.slug: ASSISTANT, **(products or {})}
    entries = _fixed_entries(prods)
    entries += [processo_entry(k, product=prods[SOCIAL_WIRING.slug]) for k in processo_agent_keys]
    return validate_entries(entries)


def validate_entries(entries: Iterable[GrantEntry]) -> dict[tuple[str, str], GrantEntry]:
    """Key ``entries`` by ``(product, agent_key)``. Refuses a duplicate pair, a stored secret two entries share, a scope
    shared by an entry that does not bind its token to the agent, and a product whose two entries claim its single
    legacy receiver row."""
    out: dict[tuple[str, str], GrantEntry] = {}
    secrets: set[str] = set()
    scopes: dict[str, list[GrantEntry]] = {}
    legacy: set[str] = set()
    for e in entries:
        if e.key in out:
            raise ValueError(f"grant registry: duplicate entry {e.key!r}")
        if e.has_tools:
            if e.tools_secret_name in secrets:
                raise ValueError(f"grant registry: stored secret {e.tools_secret_name!r} shared by two entries")
            secrets.add(e.tools_secret_name)
            scopes.setdefault(e.tools_scope, []).append(e)
        if e.legacy_receiver_row:
            if e.slug in legacy:
                raise ValueError(f"grant registry: two entries claim {e.slug!r}'s legacy receiver row")
            legacy.add(e.slug)
        out[e.key] = e
    for scope, sharers in scopes.items():
        if len(sharers) > 1 and not all(s.tools_bind_agent for s in sharers):
            raise ValueError(f"grant registry: scope {scope!r} shared by entries that do not bind the token to the agent")
    return out


GRANT_ENTRIES: dict[tuple[str, str], GrantEntry] = build_grant_entries(PROCESSO_AGENT_KEYS)
GRANT_PRODUCTS: dict[str, GrantProduct] = {e.slug: e.product for e in GRANT_ENTRIES.values()}


def get_grant_entry(
    product: str, agent_key: str, *, registry: Mapping[tuple[str, str], GrantEntry] | None = None,
) -> GrantEntry | None:
    return (GRANT_ENTRIES if registry is None else registry).get((product, agent_key))


def get_grant_product(slug: str) -> GrantProduct | None:
    return GRANT_PRODUCTS.get(slug)


def grantable_agent_keys(slug: str, *, registry: Mapping[tuple[str, str], GrantEntry] | None = None) -> tuple[str, ...]:
    """The agent keys a grant to ``slug`` can be created for NOW (the receiver can take them), sorted."""
    reg = GRANT_ENTRIES if registry is None else registry
    return tuple(sorted(e.agent_key for e in reg.values() if e.slug == slug and e.receiver_ready))


def list_grant_products() -> list[GrantProduct]:
    return sorted(GRANT_PRODUCTS.values(), key=lambda p: p.slug)


#: The scopes a grant mints on its CHANNEL token (agents schema): turn + status + the org-specs scope
#: (``app.dependencies.GRANT_CHANNEL_TOKEN_SCOPES``).
GRANT_CHANNEL_SCOPES: tuple[str, ...] = tuple(sorted(GRANT_CHANNEL_TOKEN_SCOPES))


def grant_token_scopes(registry: Mapping[tuple[str, str], GrantEntry]) -> TokenScopeAllowList:
    """STRICT allow-list of the scopes a grant over ``registry`` may mint (channel + each entry's tools scope + the
    delivery scope). The grant token admin refuses anything else (``UnknownTokenScopeError``)."""
    tools = sorted({e.tools_scope for e in registry.values() if e.tools_scope})
    bound = sorted({grant_agent_scope(e.agent_key) for e in registry.values()})  # a delivery token is bound to ITS agent
    return TokenScopeAllowList([*GRANT_CHANNEL_SCOPES, GRANT_RECEIVE_SCOPE, *bound, *tools], strict=True)


GRANT_TOKEN_SCOPES = grant_token_scopes(GRANT_ENTRIES)
