"""`/api/leads/vista-leads/*`: org admin for what calls Vista or changes the switch (strict 403 for a member), dry run by default, a real run
refused while off. Strict 401: `tests/modules/leads/test_auth_boundary.py`."""
from __future__ import annotations

import pytest

from tests.routers.test_vista_clientes_router import _scene

BASE = "/api/leads/vista-leads"


@pytest.fixture
def cena():
    yield from _scene("owner")


@pytest.fixture
def cena_membro():
    yield from _scene(None)


def test_a_member_reads_the_summary_and_is_403_on_the_rest(cena_membro):
    assert cena_membro.req("get", f"{BASE}/resumo").status_code == 200
    assert cena_membro.req("post", f"{BASE}/executar").status_code == 403
    assert cena_membro.req("put", f"{BASE}/config", {"ativa": True}).status_code == 403
    assert cena_membro.rates == []  # Vista was never reached


def test_a_dry_run_is_the_default_and_a_real_one_needs_the_switch(cena):
    r = cena.req("post", f"{BASE}/executar?desde=2026-12-01")
    assert r.status_code == 200 and r.json()["data"]["dry_run"] is True
    r = cena.req("post", f"{BASE}/executar?dry_run=false")
    assert r.status_code == 409 and cena.db.table("leads").select("*").execute().data == []


def test_the_switch_is_saved_and_a_far_date_is_refused(cena):
    assert cena.req("get", f"{BASE}/resumo").json()["data"]["config"]["ativa"] is False
    assert cena.req("put", f"{BASE}/config", {"ativa": True, "desde": "2020-01-01"}).status_code == 422
    r = cena.req("put", f"{BASE}/config", {"ativa": True})
    assert r.status_code == 200 and r.json()["data"]["ativa"] is True and r.json()["data"]["desde"]
