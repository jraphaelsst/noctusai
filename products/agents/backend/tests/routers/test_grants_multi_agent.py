"""Many agents per product (ADR one-agentic-ops §C): the grant registry is keyed by ``(product, agent_key)``.

* Julia's stored names never move (they are rows already written fleet-wide).
* Each entry has its OWN tools token; a scope is shared only by process agents, whose tools token is bound to the agent.
* A product whose receiver keeps ONE credential row cannot be granted a second agent (it would overwrite the first).
* With a per-agent receiver, one org gets Julia + the Diretor + a process agent side by side: separate tokens, separate
  stored secrets, a delivery per agent carrying ``metadata.agent_key``.

Service-level tests inject their own registry (constructor DI) and assert on the seed Fakes' WRITES.
"""
from __future__ import annotations

from dataclasses import replace
from uuid import UUID, uuid4

import pytest

from app.channels.token_audit import FakeTokenAudit
from app.clients.social_wiring import CRIACAO_TOOLS_TOKEN_KEY, JULIA_TOOLS_TOKEN_KEY
from app.grants import registry as reg
from app.grants.orgs import FakeOrgDirectory, OrgRef
from app.grants.service import GrantError, GrantService
from app.grants.store import FakeGrantStore
from app.stores.studio_definitions import FakeStudioDefinitionStore
from noctusai_lib.api.auth.grants import FakeGrantDelivery
from noctusai_lib.api.auth.session import FakeProductTokenAdmin
from noctusai_lib.security import FakeCredentialStore
from noctusai_lib.security.api_keys import read_local_api_key

ORG = uuid4()


class TestRegistry:
    def test_julia_keeps_her_scope_and_stored_names_byte_for_byte(self):
        julia = reg.get_grant_entry("social-wiring", "julia")
        assert julia.tools_scope == "social-wiring:lais-tools"
        assert julia.tools_secret_name == JULIA_TOOLS_TOKEN_KEY == "social_wiring_lais_tools_token"
        assert julia.tools_label == "agents · ferramentas julia"
        assert (julia.schema, julia.channel_issuer, julia.legacy_receiver_row) == ("social_wiring", "social-wiring", True)
        assert not julia.tools_bind_agent and julia.receiver_ready and julia.notifies_revoke

    def test_the_diretor_is_an_entry_with_its_own_scope_and_secret(self):
        d = reg.get_grant_entry("social-wiring", "diretor-de-criacao")
        assert d.tools_scope == "social-wiring:criacao-tools"
        assert d.tools_secret_name == CRIACAO_TOOLS_TOKEN_KEY == "social_wiring_criacao_tools_token"
        assert "social-wiring:criacao-tools" in reg.GRANT_TOKEN_SCOPES

    def test_one_product_holds_many_agents(self):
        keys = {k for (slug, k) in reg.GRANT_ENTRIES if slug == "social-wiring"}
        assert {"julia", "diretor-de-criacao"} <= keys
        assert reg.get_grant_entry("assistant", "assistente-pessoal") is not None
        assert reg.get_grant_entry("assistant", "julia") is None

    def test_the_process_agent_pattern(self):
        e = reg.processo_entry("triagem-demandas")
        assert e.tools_scope == reg.PROCESSO_TOOLS_SCOPE == "social-wiring:processo-tools"
        assert e.tools_secret_name == "social_wiring_tools_token:triagem-demandas"
        assert e.tools_bind_agent and not e.legacy_receiver_row and e.slug == "social-wiring"

    def test_process_agents_share_the_scope_never_the_secret(self):
        entries = reg.build_grant_entries(("triagem", "cobranca"))
        proc = [e for e in entries.values() if e.tools_scope == reg.PROCESSO_TOOLS_SCOPE]
        assert len(proc) == 2 and len({e.tools_secret_name for e in proc}) == 2
        secrets = [e.tools_secret_name for e in entries.values() if e.has_tools]
        assert len(secrets) == len(set(secrets))
        assert reg.PROCESSO_TOOLS_SCOPE in reg.grant_token_scopes(entries)

    def test_a_duplicate_agent_is_refused(self):
        with pytest.raises(ValueError, match="duplicate"):
            reg.build_grant_entries(("julia",))
        with pytest.raises(ValueError, match="duplicate"):
            reg.build_grant_entries(("x", "x"))

    def test_an_unbound_shared_scope_is_refused(self):
        julia = reg.get_grant_entry("social-wiring", "julia")
        e1 = replace(julia, agent_key="a", tools_secret_name="s1", legacy_receiver_row=False)
        e2 = replace(julia, agent_key="b", tools_secret_name="s2", legacy_receiver_row=False)
        assert e1.tools_scope == e2.tools_scope and not e1.tools_bind_agent
        with pytest.raises(ValueError, match="do not bind"):
            reg.validate_entries([e1, e2])
        with pytest.raises(ValueError, match="legacy"):
            reg.validate_entries([replace(e1, legacy_receiver_row=True), replace(e2, legacy_receiver_row=True, tools_bind_agent=True)])

    def test_entry_shape_rules(self):
        sw = reg.SOCIAL_WIRING
        assert not reg.GrantEntry(product=sw, agent_key="a").has_tools
        with pytest.raises(ValueError):
            reg.GrantEntry(product=sw, agent_key="a", tools_scope="x:t")
        with pytest.raises(ValueError):
            reg.GrantEntry(product=sw, agent_key="a", tools_bind_agent=True)
        with pytest.raises(ValueError):
            reg.GrantEntry(product=sw, agent_key="Não Chave")

    def test_options_list_only_what_the_receiver_can_take_now(self):
        # SW's receiver still keeps one row: only Julia is grantable until it stores per-agent credentials
        assert reg.grantable_agent_keys("social-wiring") == ("julia",)
        multi = reg.build_grant_entries(("triagem",), products={"social-wiring": replace(reg.SOCIAL_WIRING, receiver_multi_agent=True)})
        assert reg.grantable_agent_keys("social-wiring", registry=multi) == ("diretor-de-criacao", "julia", "triagem")


# ── the service, over the seed Fakes ────────────────────────────────────────


class Kit:
    def __init__(self, registry) -> None:
        self.registry = registry
        self.grants = FakeGrantStore()
        self.admin = FakeProductTokenAdmin(reg.grant_token_scopes(registry))
        self.delivery = FakeGrantDelivery()
        self.tools = FakeCredentialStore()
        self.studio = FakeStudioDefinitionStore()
        self.service = GrantService(
            grants=self.grants, orgs=FakeOrgDirectory([OrgRef(ORG, "One", "one")]), token_admin=self.admin,
            delivery=self.delivery, tools_store_factory=lambda: self.tools, studio_store=self.studio,
            audit=FakeTokenAudit(), registry=registry,
        )
        for key in ("julia", "diretor-de-criacao", "triagem"):
            self.studio.create_studio_agent(ORG, key, key, None, runtime="llm", owner_product="social-wiring")

    def secret(self, name: str) -> str | None:
        stored = read_local_api_key(self.tools, str(ORG), name)
        return (stored.tokens or {}).get("value") if stored else None

    def row(self, schema: str, token_id: UUID) -> dict:
        return next(r for r in self.admin.rows[schema] if r["id"] == str(token_id))


@pytest.fixture
def multi() -> Kit:
    return Kit(reg.build_grant_entries(
        ("triagem",), products={"social-wiring": replace(reg.SOCIAL_WIRING, receiver_multi_agent=True)}))


@pytest.fixture
def legacy() -> Kit:
    return Kit(reg.build_grant_entries(("triagem",)))


class TestServiceMultiAgent:
    def test_three_agents_on_one_product_get_separate_tokens_secrets_and_deliveries(self, multi):
        g = {k: multi.service.create(agent_key=k, product="social-wiring", org_id=ORG, actor=None)
             for k in ("julia", "diretor-de-criacao", "triagem")}
        assert all(x.status == "ativo" for x in g.values())
        scopes = {k: multi.row("social_wiring", x.product_token_id)["scopes"] for k, x in g.items()}
        assert scopes == {"julia": ["social-wiring:lais-tools"], "diretor-de-criacao": ["social-wiring:criacao-tools"],
                          "triagem": ["social-wiring:processo-tools"]}
        names = {"julia": JULIA_TOOLS_TOKEN_KEY, "diretor-de-criacao": CRIACAO_TOOLS_TOKEN_KEY,
                 "triagem": "social_wiring_tools_token:triagem"}
        for k, name in names.items():
            secret = multi.secret(name)
            assert secret and multi.admin.find_by_secret("social_wiring", secret).id == g[k].product_token_id
        # the process agent's tools token names its agent; Julia's and the Diretor's stay unbound (unchanged rows)
        triagem = multi.studio.get_agent(ORG, "triagem")
        assert multi.row("social_wiring", g["triagem"].product_token_id)["principal_agent_id"] == str(triagem.id)
        assert multi.row("social_wiring", g["julia"].product_token_id)["principal_agent_id"] is None
        # one PUT per agent, each carrying its agent_key + agent_id (what the SW sink keys `api_key:agents:<key>` by)
        puts = [c for c in multi.delivery.calls if c.method == "PUT"]
        assert [c.payload.metadata["agent_key"] for c in puts] == ["julia", "diretor-de-criacao", "triagem"]
        assert all(c.product_slug == "social-wiring" and c.issuer == "agents" for c in puts)
        assert puts[2].payload.agent_id == str(triagem.id)
        assert len({c.payload.credential for c in puts}) == 3

    def test_revoking_a_process_agent_leaves_julia_alone_and_names_the_agent_in_the_delete(self, multi):
        julia = multi.service.create(agent_key="julia", product="social-wiring", org_id=ORG, actor=None)
        proc = multi.service.create(agent_key="triagem", product="social-wiring", org_id=ORG, actor=None)
        multi.service.revoke(proc.id, actor=None)
        assert multi.secret("social_wiring_tools_token:triagem") is None
        assert multi.secret(JULIA_TOOLS_TOKEN_KEY)
        assert multi.grants.get(julia.id).status == "ativo"
        # the DELETE NAMES the agent (receiver keeps one row per agent): it drops triagem's row and never Julia's
        assert [(c.method, c.agent_key) for c in multi.delivery.calls] == [("PUT", "julia"), ("PUT", "triagem"), ("DELETE", "triagem")]
        multi.service.revoke(julia.id, actor=None)
        assert [(c.method, c.agent_key) for c in multi.delivery.calls][-1] == ("DELETE", "julia")

    def test_a_legacy_receiver_refuses_a_second_agent_and_mints_nothing(self, legacy):
        for key in ("diretor-de-criacao", "triagem"):
            with pytest.raises(GrantError) as exc:
                legacy.service.create(agent_key=key, product="social-wiring", org_id=ORG, actor=None)
            assert (exc.value.status, exc.value.code) == (409, "receptor_sem_multiagente")
        assert legacy.admin.rows == {} and legacy.delivery.calls == [] and legacy.grants.list() == []
        assert legacy.service.create(agent_key="julia", product="social-wiring", org_id=ORG, actor=None).status == "ativo"

    def test_unknown_product_and_unknown_agent(self, multi):
        with pytest.raises(GrantError) as exc:
            multi.service.create(agent_key="julia", product="nao-existe", org_id=ORG, actor=None)
        assert exc.value.code == "product_unknown"
        with pytest.raises(GrantError) as exc:
            multi.service.create(agent_key="nao-existe", product="social-wiring", org_id=ORG, actor=None)
        assert exc.value.code == "agent_not_grantable"


class TestAgentBoundDeliveryTokens:
    """Every delivery token (grant AND revoke notice) is bound to the agent it delivers for; the strict allow-list knows
    one such scope per registry entry, so a mint can never carry another agent's scope."""

    def test_the_allow_list_has_one_agent_scope_per_entry(self):
        from noctusai_lib.api.auth.session import grant_agent_scope

        for (_slug, agent_key) in reg.GRANT_ENTRIES:
            assert grant_agent_scope(agent_key) in reg.GRANT_TOKEN_SCOPES
        assert grant_agent_scope("bia") not in reg.GRANT_TOKEN_SCOPES  # no entry, no scope: bia is added with its entry

    def test_the_assistant_receiver_is_per_agent(self):
        assistant = reg.get_grant_entry("assistant", "assistente-pessoal")
        assert assistant.product.receiver_multi_agent and assistant.receiver_ready and assistant.notifies_revoke
