"""A ``studio:content-write`` product token (the ``noctus.agents.content`` MCP path) has no user id. Creating or
discarding a draft with it used to send ``created_by="None"`` to PostgREST and 500 (prod, 2026-11-28). The draft
routes attribute the write to ``actor_id(ctx)``: the user, or the token row id. Both stores refuse a missing author."""
from __future__ import annotations

from uuid import UUID

import pytest

from app.dependencies import get_auth_context
from noctusai_lib.api.auth.session import AuthContext
from tests.routers.conftest import DEFAULT_ORG_ID, DEFAULT_USER_ID

BASE = "/api/studio/agents"
TOKEN_ID = UUID(int=9)


def _content_token(studio):
    studio.raw.app.dependency_overrides[get_auth_context] = lambda: AuthContext(
        org_id=DEFAULT_ORG_ID, caller_kind="product", user_id=None, scopes=["studio:content-write"],
        raw_token="tok", api_token_id=TOKEN_ID, issuer="noctus-platform",
    )
    return studio.raw


@pytest.fixture
def published(studio):
    """An agent of the caller's org with a published version and no draft (the state right after a publish)."""
    agent = studio.store.create_studio_agent(DEFAULT_ORG_ID, "casca", "Casca", None)
    draft = studio.store.create_draft(DEFAULT_ORG_ID, agent.id, None, DEFAULT_USER_ID)
    studio.store.discard_draft(DEFAULT_ORG_ID, draft.id, actor=DEFAULT_USER_ID)
    return studio, agent


class TestDraftByContentToken:
    def test_the_token_creates_a_draft_authored_by_the_token(self, published):
        studio, agent = published
        resp = _content_token(studio).post(f"{BASE}/casca/draft", json={})
        assert resp.status_code == 201, resp.text
        assert studio.store.get_draft(DEFAULT_ORG_ID, agent.id).created_by == TOKEN_ID

    def test_the_token_discards_its_draft(self, published):
        studio, agent = published
        raw = _content_token(studio)
        assert raw.post(f"{BASE}/casca/draft", json={}).status_code == 201
        assert raw.delete(f"{BASE}/casca/draft").status_code == 204
        assert studio.store.get_draft(DEFAULT_ORG_ID, agent.id) is None


def test_a_draft_without_an_author_is_refused_by_the_store(studio):
    agent = studio.store.create_studio_agent(DEFAULT_ORG_ID, "casca", "Casca", None)
    with pytest.raises(ValueError, match="author"):
        studio.store.create_draft(DEFAULT_ORG_ID, agent.id, None, None)
