"""`GET /api/assistant/valor/resumo` (migration 427): tier ORG. Strict `== 401` without a credential (the REAL chain); 403 for a non-admin
person / a cross-org `org_id` / a product token that is not the platform key; 422 for the service key without `org_id` and for a bad window;
200 for the org admin, a platform-admin person naming any org, and the platform service key naming the org. Org-scoped numbers.
Seams: the route's own `Depends` (`get_auth_context`, `get_org_admin_check`, `get_platform_admin_check`, `get_valor_client`); nothing of ours is patched."""
from __future__ import annotations

import contextlib
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from noctusai_lib.api.auth.session import PLATFORM_ADMIN_SCOPE, PLATFORM_TOKEN_ISSUER, AuthContext
from noctusai_lib.testing import MockSupabaseClient

from app.services import assistant_valor_service as svc

ORG = UUID("6dd73140-74a4-41c6-aeff-bc94b5312b53")
OTHER = UUID("11111111-2222-4333-8444-555555555555")
URL = "/api/assistant/valor/resumo"
Q = "desde=2026-12-01&ate=2026-12-07"

PESSOA = AuthContext(org_id=ORG, caller_kind="user", user_id=UUID("00000000-0000-4000-8000-0000000000c1"),
                     scopes=[], raw_token="t", api_token_id=None)


def _chave(*, scopes=(PLATFORM_ADMIN_SCOPE,), issuer=PLATFORM_TOKEN_ISSUER) -> AuthContext:
    return AuthContext(org_id=None, caller_kind="product", user_id=None, scopes=list(scopes), raw_token="t",
                       api_token_id=uuid4(), issuer=issuer, label="mcp-tools")


def _row(org, tipo, quando, contato="c1", **kw):
    return {"id": str(uuid4()), "org_id": str(org), "tipo": tipo, "contato_id": contato, "ocorrido_em": quando, "chave": str(uuid4()), **kw}


def _db() -> MockSupabaseClient:
    db = MockSupabaseClient()
    db.set_table_data(svc.TABLE, [
        _row(ORG, "lead_qualificado", "2026-12-03T12:00:00+00:00", gatilho="lead_pronto"),
        _row(ORG, "lead_qualificado", "2026-12-04T12:00:00+00:00", "c2", gatilho="estagio_minimo"),
        _row(ORG, "visita_confirmada", "2026-12-05T12:00:00+00:00", visita_id=str(uuid4())),
        _row(ORG, "primeira_resposta", "2026-12-03T12:01:00+00:00", por="agente", segundos_corridos=60, segundos_uteis=60),
        _row(ORG, "primeira_resposta", "2026-12-04T12:10:00+00:00", "c2", por="humano", segundos_corridos=600, segundos_uteis=600),
        _row(ORG, "visita_realizada", "2026-12-06T12:00:00+00:00", None, lead_id="L1", visita_id=str(uuid4())),
        _row(ORG, "visita_nao_realizada", "2026-12-06T13:00:00+00:00", None, lead_id="L2", visita_id=str(uuid4()), nao_realizada_motivo="outro"),
        _row(OTHER, "lead_qualificado", "2026-12-03T12:00:00+00:00", "x", gatilho="lead_pronto"),   # another org: never counted
        _row(ORG, "lead_qualificado", "2026-11-01T12:00:00+00:00", "old", gatilho="lead_pronto"),   # outside the window
    ])
    return db


@contextlib.contextmanager
def _como(ctx, *, org_admin=True, platform_admin=False):
    from app.dependencies import get_auth_context, get_org_admin_check, get_platform_admin_check
    from app.main import app
    from app.routers import assistant_valor_router as r

    db = _db()
    ov = {
        get_org_admin_check: lambda: (lambda _ctx, _req: org_admin),
        get_platform_admin_check: lambda: (lambda _uid: platform_admin),
        r.get_valor_client: lambda: db,
        r.get_valor_core_client: lambda: db,
    }
    if ctx is not None:
        ov[get_auth_context] = lambda: ctx
    app.dependency_overrides.update(ov)
    try:
        yield TestClient(app)
    finally:
        for k in ov:
            app.dependency_overrides.pop(k, None)


def test_no_credential_is_401(anon_client):
    assert anon_client.get(URL).status_code == 401
    assert anon_client.get(f"{URL}?{Q}").status_code == 401


def test_person_not_org_admin_is_403():
    with _como(PESSOA, org_admin=False) as c:
        assert c.get(f"{URL}?{Q}").status_code == 403


def test_org_admin_naming_another_org_is_403():
    with _como(PESSOA) as c:
        assert c.get(f"{URL}?{Q}&org_id={OTHER}").status_code == 403


@pytest.mark.parametrize("ctx", [_chave(scopes=()), _chave(issuer="someone-else")])
def test_product_token_that_is_not_the_platform_key_is_403(ctx):
    with _como(ctx) as c:
        assert c.get(f"{URL}?{Q}&org_id={ORG}").status_code == 403


def test_service_key_without_org_id_is_422():
    with _como(_chave()) as c:
        assert c.get(f"{URL}?{Q}").status_code == 422


def test_org_admin_gets_the_numbers_of_their_own_org_only():
    with _como(PESSOA) as c:
        r = c.get(f"{URL}?{Q}")
    assert r.status_code == 200
    d = r.json()["data"]
    assert d["org_id"] == str(ORG) and d["desde"] == "2026-12-01" and d["ate"] == "2026-12-07" and d["fuso"] == "America/Sao_Paulo"
    assert d["leads_qualificados"] == {"total": 2, "estagio_minimo": 1, "lead_pronto": 1}
    assert d["visitas_confirmadas"] == {"total": 1}
    # the one confirmation has no lead_id in this fixture: pending; the period totals still count the two outcomes
    assert d["visitas_resultado"]["confirmadas"] == 1 and d["visitas_resultado"]["pendentes"] == 1
    assert d["visitas_resultado"]["taxa_comparecimento"] == 0.0
    assert d["visitas_desfechos_no_periodo"]["realizadas"] == 1
    assert d["visitas_desfechos_no_periodo"]["nao_realizadas"]["por_motivo"]["outro"] == 1
    assert d["tempo_primeira_resposta"] == {"n": 2, "mediana_corrido_s": 330, "mediana_util_s": 330, "n_sem_util": 0,
                                            "por_agente": 1, "por_humano": 1}


def test_service_key_and_platform_admin_person_read_the_named_org():
    with _como(_chave()) as c:
        assert c.get(f"{URL}?{Q}&org_id={ORG}").json()["data"]["leads_qualificados"]["total"] == 2
    with _como(PESSOA, org_admin=False, platform_admin=True) as c:  # a platform admin need not belong to the org
        assert c.get(f"{URL}?{Q}&org_id={OTHER}").json()["data"]["leads_qualificados"]["total"] == 1


def test_default_window_is_accepted_and_bad_windows_are_422():
    with _como(PESSOA) as c:
        assert c.get(URL).status_code == 200
        r = c.get(f"{URL}?desde=2026-12-05&ate=2026-12-01")
        assert r.status_code == 422 and r.json()["error"]["code"] == "janela_invertida"
        r = c.get(f"{URL}?desde=2025-01-01&ate=2026-12-01")
        assert r.status_code == 422 and r.json()["error"]["code"] == "janela_longa_demais"
        assert c.get(f"{URL}?desde=lixo").status_code == 422


# ── GET /api/assistant/valor/funil ──────────────────────────────────────────
FUNIL = "/api/assistant/valor/funil"


def test_funil_no_credential_is_401(anon_client):
    assert anon_client.get(FUNIL).status_code == 401
    assert anon_client.get(f"{FUNIL}?{Q}&dimensao=origem").status_code == 401


def test_funil_person_not_org_admin_is_403():
    with _como(PESSOA, org_admin=False) as c:
        assert c.get(f"{FUNIL}?{Q}").status_code == 403


def test_funil_org_admin_naming_another_org_is_403():
    with _como(PESSOA) as c:
        assert c.get(f"{FUNIL}?{Q}&org_id={OTHER}").status_code == 403


def test_funil_bad_dimension_and_bad_window_are_422():
    with _como(PESSOA) as c:
        assert c.get(f"{FUNIL}?{Q}&dimensao=cor").status_code == 422
        assert c.get(f"{FUNIL}?desde=2026-12-07&ate=2026-12-01").status_code == 422


def test_funil_org_admin_gets_the_funnel_of_their_org():
    with _como(PESSOA) as c:
        r = c.get(f"{FUNIL}?{Q}&dimensao=nenhuma")
    assert r.status_code == 200
    d = r.json()["data"]
    assert d["org_id"] == str(ORG) and d["dimensao"] == "nenhuma"
    assert d["leads"]["unidade"] == "lead" and d["leads"]["linhas"] == [] and d["leads"]["total"]["etapas"][0] == {
        "etapa": "leads", "n": 0, "avancaram": 0, "implicitos": 0, "taxa": None}
    assert d["propostas"]["unidade"] == "proposta" and d["propostas"]["fechamento_fonte"] == "indisponivel"


# ── GET /api/assistant/valor/propostas ──────────────────────────────────────
PROPOSTAS = "/api/assistant/valor/propostas"


def test_propostas_no_credential_is_401(anon_client):
    assert anon_client.get(PROPOSTAS).status_code == 401
    assert anon_client.get(f"{PROPOSTAS}?{Q}&desfecho=aceita").status_code == 401


def test_propostas_person_not_org_admin_is_403_and_cross_org_is_403():
    with _como(PESSOA, org_admin=False) as c:
        assert c.get(f"{PROPOSTAS}?{Q}").status_code == 403
    with _como(PESSOA) as c:
        assert c.get(f"{PROPOSTAS}?{Q}&org_id={OTHER}").status_code == 403


def test_propostas_bad_dimension_outcome_and_window_are_422():
    with _como(PESSOA) as c:
        assert c.get(f"{PROPOSTAS}?{Q}&dimensao=cor").json()["error"]["code"] == "dimensao_invalida"
        assert c.get(f"{PROPOSTAS}?{Q}&desfecho=ganha").json()["error"]["code"] == "desfecho_invalido"
        assert c.get(f"{PROPOSTAS}?desde=2026-12-07&ate=2026-12-01").status_code == 422


def test_propostas_org_admin_gets_the_list_of_their_org():
    with _como(PESSOA) as c:
        r = c.get(f"{PROPOSTAS}?{Q}&dimensao=corretor&chave=sem_informacao&desfecho=aberta")
    assert r.status_code == 200
    d = r.json()["data"]
    assert d["org_id"] == str(ORG) and d["total"] == 0 and d["itens"] == [] and d["fechamento_fonte"] == "indisponivel"
    assert (d["dimensao"], d["chave"], d["desfecho"]) == ("corretor", "sem_informacao", "aberta")
