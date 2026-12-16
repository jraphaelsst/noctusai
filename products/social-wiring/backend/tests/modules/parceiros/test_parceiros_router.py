"""The partner-corretor API end to end through its DI seam (the in-memory repo + the partner-agency Fake). No real
person's data: synthetic names, generator-valid CPFs, the reserved example.test domain."""
from __future__ import annotations

import pytest

from app.modules.parceiros.deps import get_parceiros_repo
from app.modules.parceiros.repo import MemoriaParceirosRepo
from tests.modules.imovel_hub.conftest import (  # noqa: F401
    ORG_ID,
    admin_client,
    anon_client,
    auth,
    member_client,
)

CPF_TESTE = "52998224725"  # a generator-valid CPF, no real person
CPF_OUTRO = "11144477735"  # another generator-valid CPF, no real person
MINIMO = {"nome": "Parceira Teste", "cpf": "529.982.247-25", "rg": "12.345.678-9", "email": "Parceira@Example.test",
          "telefone": "+5511900000000", "imobiliaria": "Casa & Cia Teste", "imobiliaria_cnpj": "11.222.333/0001-81"}


@pytest.fixture
def repo():
    return MemoriaParceirosRepo()


def _wire(tc, repo):
    from app.main import app

    app.dependency_overrides[get_parceiros_repo] = lambda: repo
    return tc


@pytest.fixture
def membro(member_client, repo):
    return _wire(member_client, repo)


@pytest.fixture
def admin(admin_client, repo):
    return _wire(admin_client, repo)


def _criar(tc, **extra):
    r = tc.post("/api/parceiros", json={**MINIMO, **extra}, headers=auth())
    assert r.status_code == 201, r.text
    return r.json()


@pytest.mark.parametrize("method,path", [
    ("get", "/api/parceiros"),
    ("post", "/api/parceiros"),
    ("get", "/api/parceiros/x"),
    ("patch", "/api/parceiros/x"),
    ("post", "/api/parceiros/x/arquivar"),
    ("post", "/api/parceiros/x/reativar"),
])
def test_every_route_needs_a_session(anon_client, method, path):
    assert getattr(anon_client, method)(path).status_code == 401


def test_register_masks_documents_and_reuses_the_partner_agency(membro, repo):
    p = _criar(membro)
    assert p["cpf_mascarado"] == "***.982.247-**" and p["rg_mascarado"] == "*********"
    assert p["email"] == "parceira@example.test" and p["imobiliaria_cnpj"] == "11222333000181"
    assert p["imobiliaria"]["nome"] == "Casa & Cia Teste"
    assert CPF_TESTE not in str(p) and "12.345.678-9" not in str(p)
    # a second partner of the SAME agency, typed differently, points at the same imobiliaria_parceira row
    q = _criar(membro, nome="Outro Parceiro", cpf=CPF_OUTRO, imobiliaria="CASA E CIA teste")
    assert q["imobiliaria"]["id"] == p["imobiliaria"]["id"]
    assert len(repo.agencias.listar(ORG_ID)) == 1
    lista = membro.get("/api/parceiros", headers=auth()).json()["parceiros"]
    assert [x["nome"] for x in lista] == ["Outro Parceiro", "Parceira Teste"]


@pytest.mark.parametrize("campo,valor", [
    ("cpf", "111.111.111-11"), ("email", "sem-arroba.example.test"), ("imobiliaria_cnpj", "11.222.333/0001-00"),
])
def test_invalid_documents_are_refused_naming_the_field(membro, campo, valor):
    r = membro.post("/api/parceiros", json={**MINIMO, campo: valor}, headers=auth())
    assert r.status_code == 400
    assert r.json()["error"]["details"]["field"] == campo


@pytest.mark.parametrize("faltando", ["nome", "cpf", "rg", "email", "telefone", "imobiliaria"])
def test_the_minimum_is_required(membro, faltando):
    corpo = {k: v for k, v in MINIMO.items() if k != faltando}
    assert membro.post("/api/parceiros", json=corpo, headers=auth()).status_code == 422


def test_a_known_cpf_is_409_with_the_person_masked(membro, repo):
    p = _criar(membro)
    r = membro.post("/api/parceiros", json={**MINIMO, "nome": "Outro Nome"}, headers=auth())
    assert r.status_code == 409
    erro = r.json()["error"]
    assert erro["code"] == "PESSOA_JA_CADASTRADA"
    assert erro["details"]["pessoa"] == {"tipo": "corretor_parceiro", "id": p["id"], "nome": "Parceira Teste",
                                         "cpf_mascarado": "***.982.247-**", "arquivado": False}
    assert len(repo.linhas) == 1


def test_edit_changes_only_what_is_sent_and_a_blank_cpf_keeps_it(membro, repo):
    p = _criar(membro)
    r = membro.patch(f"/api/parceiros/{p['id']}", json={"telefone": "+5511900000002", "cpf": "", "rg": ""},
                     headers=auth())
    assert r.status_code == 200, r.text
    assert r.json()["telefone"] == "+5511900000002" and r.json()["cpf_mascarado"] == "***.982.247-**"
    assert repo.linhas[0]["cpf"] == CPF_TESTE and repo.linhas[0]["rg"] == "12.345.678-9"


def test_edit_to_someone_elses_cpf_is_409(membro):
    _criar(membro)
    outro = _criar(membro, nome="Outro Parceiro", cpf=CPF_OUTRO)
    r = membro.patch(f"/api/parceiros/{outro['id']}", json={"cpf": CPF_TESTE}, headers=auth())
    assert r.status_code == 409 and r.json()["error"]["code"] == "PESSOA_JA_CADASTRADA"


def test_unknown_partner_is_404(membro):
    assert membro.get("/api/parceiros/33333333-3333-4333-8333-333333333333", headers=auth()).status_code == 404


def test_archive_is_admin_only(membro):
    p = _criar(membro)
    assert membro.post(f"/api/parceiros/{p['id']}/arquivar", headers=auth()).status_code == 403


def test_admin_archives_and_reactivates(admin):
    p = _criar(admin)
    r = admin.post(f"/api/parceiros/{p['id']}/arquivar", headers=auth())
    assert r.status_code == 200 and r.json()["arquivado_em"]
    assert admin.get("/api/parceiros", headers=auth()).json()["parceiros"] == []
    assert len(admin.get("/api/parceiros?arquivados=true", headers=auth()).json()["parceiros"]) == 1
    # the CPF still belongs to them: a new registration points to the archived person
    r = admin.post("/api/parceiros", json=MINIMO, headers=auth())
    assert r.status_code == 409 and r.json()["error"]["details"]["pessoa"]["arquivado"] is True
    assert admin.post(f"/api/parceiros/{p['id']}/reativar", headers=auth()).json()["arquivado_em"] is None
    assert len(admin.get("/api/parceiros", headers=auth()).json()["parceiros"]) == 1
