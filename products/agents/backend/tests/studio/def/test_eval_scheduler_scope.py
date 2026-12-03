"""The WIRED eval scheduler (``studio_eval_scheduler``) guards a behaviour run start with the SAME gate as
``POST .../evals/runs`` (``require_evals_run_access``). Every other test fakes ``get_eval_scheduler_dep``, which hid that
the production seam still demanded ``studio:publish``: a platform-issued ``studio:evals-run`` token was refused 403
``scope_missing`` (2026-12-03). Here the REAL seam's own auth dependency is mounted on a probe route."""
from __future__ import annotations

import inspect
from uuid import UUID

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.dependencies import get_auth_context, require_evals_run_access
from app.studio.wiring import studio_eval_scheduler
from noctusai_lib.api.auth.session import AuthContext

ORG = UUID(int=5)


def _guard():
    return inspect.signature(studio_eval_scheduler).parameters["ctx"].default.dependency


def _code(resp):
    body = resp.json()
    return body.get("code") or (body.get("detail") or {}).get("code")


def _probe(scopes, issuer="noctus-platform", authed=True):
    app = FastAPI()

    @app.post("/probe")
    async def probe(ctx=Depends(_guard())):
        return {"ok": True}

    if authed:
        app.dependency_overrides[get_auth_context] = lambda: AuthContext(
            org_id=ORG, caller_kind="product", user_id=None, scopes=scopes, raw_token="t",
            api_token_id=UUID(int=11), issuer=issuer,
        )
    return TestClient(app).post("/probe")


def test_the_scheduler_guard_is_the_evals_run_gate():
    assert _guard() is require_evals_run_access


def test_evals_run_token_starts_a_behaviour_run():
    assert _probe(["studio:evals-run"]).status_code == 200


def test_content_write_token_is_scope_missing():
    resp = _probe(["studio:content-write"])
    assert resp.status_code == 403 and _code(resp) == "scope_missing"


def test_evals_run_token_without_platform_issuer_is_refused():
    resp = _probe(["studio:evals-run"], issuer=None)
    assert resp.status_code == 403 and _code(resp) == "issuer_not_allowed"


def test_unauthenticated_is_strict_401():
    assert _probe([], authed=False).status_code == 401
