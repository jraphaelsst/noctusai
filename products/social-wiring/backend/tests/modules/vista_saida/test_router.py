"""`/api/vista-saida/*`: strict 401 without a session, 403 for anybody but the owner, and the owner's whole round trip."""
from __future__ import annotations

from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from noctusai_lib.testing import TEST_USER_ID, MockSupabaseClient, MockUser, MockUserResponse, bind_consent_module_to_mock

from .apoio import ORG, Cena

BASE = "/api/vista-saida"
ITEM = str(uuid4())
ROTAS = [("get", BASE, None), ("put", f"{BASE}/modo", {"modo": "ligada"}), ("get", f"{BASE}/itens", None),
         ("post", f"{BASE}/itens/{ITEM}/tentar-de-novo", None), ("post", f"{BASE}/itens/{ITEM}/decidir", {"escolha": "enviar_nosso"}), ("post", f"{BASE}/comparacao", {})]


class Sessao:
    def __init__(self, tc, cena):
        self.tc, self.cena = tc, cena

    def req(self, metodo, url, json=None):
        return self.tc.request(metodo.upper(), url, headers={"Authorization": "Bearer test-token"}, **({"json": json} if json is not None else {}))


def _sessao(papel, modo=None):
    core = MockSupabaseClient()
    core.auth.get_user = MagicMock(return_value=MockUserResponse(MockUser(id=TEST_USER_ID, org_id=ORG, org_role=papel)))
    core.set_table_data("noctus_users", [{"id": TEST_USER_ID, "org_id": ORG, "org_role": papel}])
    cena = Cena(modo=modo)
    with (
        patch("noctusai_seed.database.DatabaseModule.get_client", return_value=core),
        patch("noctusai_seed.database.DatabaseModule.get_core_client", return_value=core),
        patch("noctusai_seed.database.DatabaseModule.get_admin_client", return_value=core),
    ):
        from app.dependencies import get_current_user_org_unified
        from app.main import app
        from app.modules.vista_saida.deps import get_ponte

        bind_consent_module_to_mock(core)
        app.dependency_overrides[get_current_user_org_unified] = lambda: (MockUser(id=TEST_USER_ID, org_id=ORG), "test-token", ORG)
        app.dependency_overrides[get_ponte] = lambda: cena.ponte
        yield Sessao(TestClient(app), cena)
        app.dependency_overrides.clear()


@pytest.fixture
def dono():
    yield from _sessao("owner")


@pytest.fixture(params=["admin", "member", None])
def outro_papel(request):
    yield from _sessao(request.param)


@pytest.mark.parametrize("metodo, url, corpo", ROTAS)
def test_no_session_is_401(anon_client, metodo, url, corpo):
    assert anon_client.request(metodo.upper(), url, **({"json": corpo} if corpo is not None else {})).status_code == 401


def test_only_the_owner_reads_or_changes_it(outro_papel):
    for metodo, url, corpo in ROTAS:
        r = outro_papel.req(metodo, url, corpo)
        assert r.status_code == 403 and "exclusivo_proprietario" in r.text, (metodo, url)
    assert outro_papel.cena.linhas("vista_saida_config") == []


def test_the_owner_sees_it_off_turns_it_on_and_follows_an_item(dono):
    inicio = dono.req("get", BASE).json()["data"]
    assert inicio["modo"] == "desligada" and set(inicio["contagem"].values()) == {0}
    assert dono.req("put", f"{BASE}/modo", {"modo": "ligada"}).json()["data"]["modo"] == "ligada"
    dono.cena.mudar(profissao="Arquiteta")
    dono.cena.vista._clientes[0]["Profissao"] = "Advogada"
    dono.cena.tick()
    assert dono.req("get", BASE).json()["data"]["contagem"]["esperando_pessoa"] == 1
    [item] = dono.req("get", f"{BASE}/itens?situacao=esperando_pessoa").json()["data"]["itens"]
    assert item["nome"] == "Ana Souza"
    r = dono.req("post", f"{BASE}/itens/{item['id']}/decidir", {"escolha": "enviar_nosso"})
    assert r.status_code == 200 and r.json()["data"]["situacao"] == "na_fila"
    again = dono.req("post", f"{BASE}/itens/{item['id']}/decidir", {"escolha": "enviar_nosso"})
    assert again.status_code == 409 and "item_mudou" in again.text
    dono.cena.tick()
    assert dono.cena.enviados == [("100", {"Profissao": "Arquiteta"})]


def test_the_owner_compares_with_the_sending_off(dono):
    r = dono.req("post", f"{BASE}/comparacao", {"dias": 7, "limite": 5})
    assert r.status_code == 200 and r.json()["data"]["comparados"] == 0
    assert dono.req("get", BASE).json()["data"]["modo"] == "desligada"


def test_bad_input_is_refused(dono):
    assert dono.req("post", f"{BASE}/comparacao", {"limite": 500}).status_code == 422
    assert dono.req("put", f"{BASE}/modo", {"modo": "talvez"}).status_code == 422
    assert dono.req("get", f"{BASE}/itens?situacao=x").status_code == 422
    assert dono.req("post", f"{BASE}/itens/{ITEM}/tentar-de-novo").status_code == 404
