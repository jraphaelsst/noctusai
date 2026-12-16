"""The chaveiro API end to end through its DI seams: the in-memory repo (seed FakeTransitionLog -- SQL parity),
the fake blob storage, a fixed public URL. No real person's data: synthetic names, a generator-valid CPF."""
from __future__ import annotations

import base64
import io

import pytest
from noctusai_lib.integrations.storage import FakeStorageBackend
from PIL import Image

from app.modules.chaveiro import service as svc
from app.modules.chaveiro.deps import TERMO_BUCKET, get_chaveiro_repo, get_chaveiro_storage, get_url_publica
from app.modules.chaveiro.repo import MemoriaChaveiroRepo
from tests.modules.imovel_hub.conftest import (  # noqa: F401
    ORG_ID,
    admin_client,
    anon_client,
    auth,
    member_client,
)

OUTRA_ORG = "00000000-0000-4000-8000-0000000000ff"
CORRETOR = {"id": "11111111-1111-4111-8111-111111111111", "org_id": ORG_ID, "nome": "Corretora Teste", "ativo": True}
CPF_TESTE = "52998224725"  # a generator-valid CPF, no real person


def _assinatura() -> str:
    img = Image.new("RGB", (60, 20), "white")
    for x in range(5, 55):
        img.putpixel((x, 10), (0, 0, 0))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


@pytest.fixture
def repo():
    return MemoriaChaveiroRepo(imoveis=[(ORG_ID, "AP1234"), (OUTRA_ORG, "AP1234")], corretores=[CORRETOR],
                               imobiliarias={ORG_ID: {"nome_fantasia": "Imobiliária Teste"}})


@pytest.fixture
def storage():
    return FakeStorageBackend()


def _wire(tc, repo, storage):
    from app.main import app

    app.dependency_overrides[get_chaveiro_repo] = lambda: repo
    app.dependency_overrides[get_chaveiro_storage] = lambda: storage
    app.dependency_overrides[get_url_publica] = lambda: "https://sw.example.test"
    return tc


@pytest.fixture
def membro(member_client, repo, storage):
    return _wire(member_client, repo, storage)


@pytest.fixture
def admin(admin_client, repo, storage):
    return _wire(admin_client, repo, storage)


def _criar(tc, quantidade=1, tipo="portao"):
    r = tc.post("/api/chaveiro", json={"codigo_imovel": "ap1234", "tipo": tipo, "descricao": "Portão social",
                                       "quantidade": quantidade}, headers=auth())
    assert r.status_code == 201, r.text
    return r.json()["chaves"]


def _retirar(tc, ref, portador=None, **extra):
    body = {"portador": portador or {"tipo": "corretor", "corretor_id": CORRETOR["id"]},
            "assinatura_png": _assinatura(), "finalidade": "Visita com cliente", **extra}
    return tc.post(f"/api/chaveiro/{ref}/retirar", json=body, headers=auth())


# ---------------------------------------------------------------- auth boundary ------------------------------------

@pytest.mark.parametrize("method,path", [
    ("get", "/api/chaveiro"),
    ("post", "/api/chaveiro"),
    ("get", "/api/chaveiro/buscar?q=CH-1"),
    ("get", "/api/chaveiro/portadores"),
    ("get", "/api/chaveiro/etiquetas.pdf?codigo_imovel=AP1234"),
    ("get", "/api/chaveiro/CH-000001"),
    ("post", "/api/chaveiro/CH-000001/retirar"),
    ("post", "/api/chaveiro/CH-000001/devolver"),
    ("post", "/api/chaveiro/CH-000001/baixar"),
    ("get", "/api/chaveiro/CH-000001/termos/x.pdf"),
])
def test_every_route_needs_a_session(anon_client, method, path):
    assert getattr(anon_client, method)(path).status_code == 401


# ---------------------------------------------------------------- keys ---------------------------------------------

def test_register_keys_gives_each_its_label_reference(membro):
    chaves = _criar(membro, quantidade=2)
    assert [c["referencia"] for c in chaves] == ["CH-000001", "CH-000002"]
    assert {c["codigo_imovel"] for c in chaves} == {"AP1234"}
    assert all(c["status"] == "no_escritorio" and c["portador_atual"] is None for c in chaves)
    lista = membro.get("/api/chaveiro", headers=auth()).json()
    assert lista["total"] == 2 and lista["por_status"]["no_escritorio"] == 2


def test_register_for_unknown_imovel_is_404(membro):
    r = membro.post("/api/chaveiro", json={"codigo_imovel": "NAO0000"}, headers=auth())
    assert r.status_code == 404


def test_search_by_reference_or_imovel_code(membro):
    _criar(membro, quantidade=2)
    por_ref = membro.get("/api/chaveiro/buscar?q=ch-2", headers=auth()).json()
    assert por_ref["tipo"] == "chave" and por_ref["referencia"] == "CH-000002"
    por_imovel = membro.get("/api/chaveiro/buscar?q=ap1234", headers=auth()).json()
    assert por_imovel["tipo"] == "imovel" and len(por_imovel["chaves"]) == 2
    nada = membro.get("/api/chaveiro/buscar?q=XYZ999", headers=auth()).json()
    assert nada["tipo"] == "nada"


def test_another_orgs_key_is_invisible(membro, repo):
    out = repo.criar_chave(OUTRA_ORG, {"codigo_imovel": "AP1234", "tipo": "porta"}, actor_id=None)
    assert out.ok
    assert membro.get(f"/api/chaveiro/{out.event['entity_id']}", headers=auth()).status_code == 404
    assert membro.get("/api/chaveiro/CH-000001", headers=auth()).status_code == 404
    assert membro.get("/api/chaveiro", headers=auth()).json()["total"] == 0


def test_edit_description(membro):
    ref = _criar(membro)[0]["referencia"]
    r = membro.patch(f"/api/chaveiro/{ref}", json={"descricao": "  Apto 101  "}, headers=auth())
    assert r.status_code == 200 and r.json()["chave"]["descricao"] == "Apto 101"


# ---------------------------------------------------------------- movements ----------------------------------------

def test_withdrawal_stores_the_signed_termo_with_the_event(membro, storage):
    ref = _criar(membro)[0]["referencia"]
    r = _retirar(membro, ref)
    assert r.status_code == 200, r.text
    corpo = r.json()
    assert corpo["chave"]["status"] == "retirada"
    assert corpo["chave"]["portador_atual"]["nome"] == "Corretora Teste"
    assert corpo["chave"]["portador_atual"]["prazo_devolucao"] is None
    ev = corpo["historico"][0]
    assert ev["tipo"] == "chave_retirada" and ev["termo"]["assinante"] == "Corretora Teste"
    pdf = membro.get(f"/api/chaveiro/{ref}/termos/{ev['id']}.pdf", headers=auth())
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")
    assert pdf.headers["content-type"] == "application/pdf"


def test_a_second_withdrawal_is_refused_and_leaves_no_orphan_termo(membro, storage):
    ref = _criar(membro)[0]["referencia"]
    assert _retirar(membro, ref).status_code == 200
    r = _retirar(membro, ref)
    assert r.status_code == 409
    assert "Retirada" in r.json()["error"]["message"] or "retirada" in r.text


def test_partner_corretor_with_cpf_is_kept_out_of_the_log_and_masked(membro, repo):
    ref = _criar(membro)[0]["referencia"]
    portador = {"tipo": "corretor_parceiro", "novo": {
        "tipo": "corretor_parceiro", "nome": "Parceiro Teste", "creci": "12345-F", "telefone": "+5511900000000",
        "cpf": "529.982.247-25"}}
    r = _retirar(membro, ref, portador=portador)
    assert r.status_code == 200, r.text
    assert CPF_TESTE not in r.text  # never in the event / the response
    chave_id = r.json()["chave"]["id"]
    assert CPF_TESTE not in str(repo.historico(ORG_ID, chave_id))
    lista = membro.get("/api/chaveiro/portadores", headers=auth()).json()["portadores"]
    assert lista == [{"id": lista[0]["id"], "tipo": "corretor_parceiro", "nome": "Parceiro Teste",
                      "creci": "12345-F", "telefone": "+5511900000000", "cpf_mascarado": "***.982.247-**"}]
    # the same CPF again is the same person (no duplicate row)
    assert membro.post(f"/api/chaveiro/{ref}/devolver", json={}, headers=auth()).status_code == 200
    assert _retirar(membro, ref, portador=portador).status_code == 200
    assert len(repo.portadores) == 1


def test_an_invalid_cpf_is_refused(membro):
    ref = _criar(membro)[0]["referencia"]
    portador = {"tipo": "proprietario", "novo": {"tipo": "proprietario", "nome": "Dona Teste", "cpf": "111.111.111-11"}}
    assert _retirar(membro, ref, portador=portador).status_code == 400


def test_a_signature_that_is_not_a_png_is_refused(membro):
    ref = _criar(membro)[0]["referencia"]
    r = _retirar(membro, ref, assinatura_png="data:image/png;base64," + base64.b64encode(b"x" * 64).decode())
    assert r.status_code == 400


def test_termo_preview_has_the_words_and_writes_nothing(membro, repo):
    ref = _criar(membro)[0]["referencia"]
    body = {"acao": "retirar", "portador": {"tipo": "proprietario", "novo": {"tipo": "proprietario",
                                                                             "nome": "Dona Teste"}}}
    r = membro.post(f"/api/chaveiro/{ref}/termo/previa", json=body, headers=auth())
    assert r.status_code == 200
    texto = " ".join(r.json()["paragrafos"])
    assert "Dona Teste" in texto and ref in texto and "Imobiliária Teste" in texto and "AP1234" in texto
    assert repo.portadores == []


def test_return_closes_the_withdrawal(membro):
    ref = _criar(membro)[0]["referencia"]
    _retirar(membro, ref)
    r = membro.post(f"/api/chaveiro/{ref}/devolver", json={"observacao": "Tudo certo"}, headers=auth())
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["chave"]["status"] == "no_escritorio" and corpo["chave"]["portador_atual"] is None
    assert corpo["historico"][0]["portador"]["nome"] == "Corretora Teste"
    assert membro.post(f"/api/chaveiro/{ref}/devolver", json={}, headers=auth()).status_code == 409


def test_handover_is_only_to_an_owner(membro):
    ref = _criar(membro)[0]["referencia"]
    body = {"portador": {"tipo": "corretor", "corretor_id": CORRETOR["id"]}, "assinatura_png": _assinatura()}
    assert membro.post(f"/api/chaveiro/{ref}/entregar-proprietario", json=body, headers=auth()).status_code == 400
    body["portador"] = {"tipo": "proprietario", "novo": {"tipo": "proprietario", "nome": "Dono Teste"}}
    r = membro.post(f"/api/chaveiro/{ref}/entregar-proprietario", json=body, headers=auth())
    assert r.status_code == 200 and r.json()["chave"]["status"] == "com_proprietario"
    assert r.json()["chave"]["portador_atual"]["nome"] == "Dono Teste"
    r = membro.post(f"/api/chaveiro/{ref}/receber", json={}, headers=auth())
    assert r.json()["chave"]["status"] == "no_escritorio"


def test_lost_and_found(membro):
    ref = _criar(membro)[0]["referencia"]
    assert membro.post(f"/api/chaveiro/{ref}/perder", json={}, headers=auth()).json()["chave"]["status"] == "perdida"
    assert membro.post(f"/api/chaveiro/{ref}/encontrar", json={}, headers=auth()).json()["chave"]["status"] == "no_escritorio"


def test_a_reference_that_is_not_a_key_is_404(membro):
    assert membro.get("/api/chaveiro/nao-e-chave", headers=auth()).status_code == 404
    assert membro.get("/api/chaveiro/CH-999999", headers=auth()).status_code == 404


def test_unknown_verb_is_404(membro):
    ref = _criar(membro)[0]["referencia"]
    assert membro.post(f"/api/chaveiro/{ref}/emprestar", json={}, headers=auth()).status_code == 404


def test_write_off_is_admin_only(membro, repo):
    ref = _criar(membro)[0]["referencia"]
    assert membro.post(f"/api/chaveiro/{ref}/baixar", json={}, headers=auth()).status_code == 403
    assert repo.obter_por_referencia(ORG_ID, ref)["status"] == "no_escritorio"


def test_admin_writes_a_key_off(admin):
    ref = _criar(admin)[0]["referencia"]
    r = admin.post(f"/api/chaveiro/{ref}/baixar", json={"observacao": "Fechadura trocada"}, headers=auth())
    assert r.status_code == 200 and r.json()["chave"]["status"] == "baixada"
    assert r.json()["acoes"] == []


# ---------------------------------------------------------------- labels -------------------------------------------

def test_labels_pdf_for_an_imovel(membro):
    _criar(membro, quantidade=3)
    r = membro.get("/api/chaveiro/etiquetas.pdf?codigo_imovel=AP1234&formato=rolo", headers=auth())
    assert r.status_code == 200 and r.content.startswith(b"%PDF")


def test_label_qr_opens_the_key_page(repo):
    repo.criar_chave(ORG_ID, {"codigo_imovel": "AP1234", "tipo": "portao"}, actor_id=None)
    [e] = svc.etiquetas(repo, ORG_ID, ids=["CH-000001"], codigo_imovel=None, url_base="https://sw.example.test/")
    assert e.url == "https://sw.example.test/chaveiro/CH-000001" and e.codigo_imovel == "AP1234"


def test_labels_without_a_selection_is_400(membro):
    assert membro.get("/api/chaveiro/etiquetas.pdf", headers=auth()).status_code == 400


def test_termo_storage_holds_one_pdf_per_signed_move(membro, storage):
    ref = _criar(membro)[0]["referencia"]
    _retirar(membro, ref)
    _retirar(membro, ref)  # refused
    import asyncio

    keys = asyncio.run(storage.list_keys(bucket=TERMO_BUCKET, prefix="chaveiro/"))
    assert len(keys) == 1
