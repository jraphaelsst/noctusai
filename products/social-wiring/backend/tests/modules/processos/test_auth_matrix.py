"""AC1-AC5, AC23: the two-hop door and the per-endpoint authorization matrix. Strict `== 401` / `== 403` -- never `in (401, 404, 422)`."""
from __future__ import annotations

import uuid

import pytest

from .conftest import CORRETOR_A, CORRETOR_B, ESTRANHO, GILSON, INATIVO, JOSI, MARINA, ORG, OUTRA_ORG

PID = str(uuid.uuid4())

#: (method, path, body-for-writes, who may call it: "todos" | "staff" | "dono")
ROTAS = [
    ("GET", "/catalogo", None, "todos"), ("GET", "/imoveis?q=ap", None, "todos"), ("GET", "/equipe", None, "staff"),
    ("GET", "/parceiras", None, "todos"), ("POST", "/parceiras", {"nome": "Casa Azul"}, "todos"),
    ("GET", "", None, "todos"), ("GET", f"/{PID}", None, "staff"), ("GET", f"/{PID}/status", None, "todos-participante"),
    ("GET", f"/{PID}/historico", None, "staff"), ("GET", f"/{PID}/comentarios", None, "staff"), ("GET", f"/{PID}/propostas", None, "staff"),
    ("GET", f"/{PID}/participantes", None, "staff"), ("GET", f"/{PID}/financeiro", None, "dono"), ("GET", f"/{PID}/financeiro/historico", None, "dono"),
    ("GET", "/financeiro/aliquota", None, "dono"), ("GET", "/avisos/preferencias", None, "todos"),
    ("POST", f"/{PID}/visto", {}, "todos-participante"), ("POST", "", {}, "todos"),
    ("POST", f"/{PID}/comandos/proposta_aceita", {"expected_version": 1}, "staff"),
    ("PUT", f"/{PID}/financeiro", {"expected_version": 0}, "dono"), ("PUT", "/financeiro/aliquota", {"aliquota_bps": 600}, "dono"),
    ("GET", "/configuracao", None, "staff"), ("PUT", "/configuracao", {"versao_base": "x"}, "dono"),
    ("PUT", "/avisos/preferencias", {"silenciados": []}, "todos"),
    ("GET", f"/{PID}/minuta", None, "staff"), ("GET", f"/{PID}/minuta/versoes", None, "staff"), ("GET", f"/{PID}/minuta/versoes/1", None, "staff"),
    ("GET", f"/{PID}/minuta/comparar?de=1&para=2", None, "staff"), ("POST", f"/{PID}/minuta/comandos/minuta_redigida", {}, "staff"),
    ("GET", f"/{PID}/documentos", None, "staff"), ("POST", f"/{PID}/documentos/uploads", {}, "staff"),
    ("GET", f"/{PID}/documentos/coleta", None, "staff"), ("GET", f"/{PID}/atendimentos", None, "staff"),
    ("GET", f"/{PID}/documentos-do-atendimento", None, "staff"), ("GET", f"/{PID}/minuta/prontidao", None, "staff"),
    ("POST", f"/{PID}/documentos/{PID}/confirmar", {}, "staff"), ("POST", f"/{PID}/documentos/{PID}/acesso", {}, "staff"),
    ("GET", f"/{PID}/partes/leads", None, "staff"), ("GET", f"/{PID}/partes/leads/busca?q=fulana", None, "staff"),
    ("GET", f"/{PID}/documentos-dos-leads", None, "staff"), ("POST", f"/{PID}/documentos-dos-leads/cliente/{PID}/acesso", {}, "staff"),
    ("POST", f"/{PID}/comandos/parte_vinculada_ao_lead", {"expected_version": 1, "lado": "vendedor", "cliente_id": PID}, "staff"),
    ("POST", f"/{PID}/partes/leads/cadastro", {"nome": "Pessoa", "telefone": "11900000000"}, "staff"),
    ("GET", f"/{PID}/partes/leads/certidoes-soltas", None, "staff"),
    ("POST", f"/{PID}/partes/leads/certidoes-soltas/{PID}/vincular", {"cliente_id": PID}, "staff"),
]


def _chamar(m, metodo, caminho, corpo, user=GILSON, **kw):
    return m.chamar(metodo, caminho, user, corpo, **kw)


@pytest.mark.parametrize("metodo,caminho,corpo,quem", ROTAS)
def test_ac1_no_token_is_401_and_token_without_assertion_is_401(mundo, metodo, caminho, corpo, quem):
    sem_token = _chamar(mundo, metodo, caminho, corpo, token=None)
    assert sem_token.status_code == 401
    token_ruim = _chamar(mundo, metodo, caminho, corpo, token="tok_inexistente")
    assert token_ruim.status_code == 401
    sem_assertion = _chamar(mundo, metodo, caminho, corpo, assertion=None)
    assert sem_assertion.status_code == 401
    assert sem_assertion.json()["code"] == "assertion_ausente"


@pytest.mark.parametrize("metodo,caminho,corpo,quem", ROTAS)
def test_ac3_scope_and_issuer_are_403(mundo, metodo, caminho, corpo, quem):
    escrita = metodo != "GET"
    errado = "tok_read" if escrita else "tok_write"
    r = _chamar(mundo, metodo, caminho, corpo, token=errado)
    assert r.status_code == 403 and r.json()["code"] == "scope_missing"
    assert _chamar(mundo, metodo, caminho, corpo, token="tok_sem_escopo").status_code == 403
    r = _chamar(mundo, metodo, caminho, corpo, token="tok_emissor")
    assert r.status_code == 403 and r.json()["code"] == "issuer_not_allowed"


@pytest.mark.parametrize("metodo,caminho,corpo,quem", [r for r in ROTAS if r[3] in ("staff", "dono")])
def test_staff_and_owner_routes_refuse_below_role_with_403(mundo, metodo, caminho, corpo, quem):
    for baixo in ([CORRETOR_A] if quem == "staff" else [CORRETOR_A, JOSI, MARINA]):
        r = _chamar(mundo, metodo, caminho, corpo, user=baixo)
        assert r.status_code == 403, f"{metodo} {caminho} as {baixo}: {r.status_code} {r.text}"
        assert r.json()["code"] in ("papel_insuficiente", "sem_acesso")


def test_ac2_assertion_failures_are_401_typed(mundo):
    import time

    def code(**kw):
        r = mundo.get("/catalogo", **kw)
        assert r.status_code == 401, r.text
        return r.json()["code"]

    assert code(assertion="nao.e.um.jws") == "assertion_invalida"
    assert code(ttl=-120) == "assertion_expirada"
    assert code(aud="outro") == "assertion_invalida"
    assert code(iss="alguem") == "assertion_invalida"
    assert code(ttl=3600) == "assertion_invalida"                      # exp - iat > 60 s
    assert code(req="0" * 64) == "assertion_invalida"                  # bound to another request
    # signed by a key that is not registered
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    mundo.chave_privada = Ed25519PrivateKey.generate()
    assert code() == "assertion_invalida"
    del time


def test_ac2_assertion_bound_to_one_request_and_single_use(mundo):
    corpo = b""
    a = mundo.assinar(GILSON, "GET", "/api/assistant/processos/catalogo", corpo)
    h = {"Authorization": "Bearer tok_ok", "X-Noctus-User-Assertion": a}
    assert mundo.client.get("/api/assistant/processos/catalogo", headers=h).status_code == 200
    again = mundo.client.get("/api/assistant/processos/catalogo", headers=h)
    assert again.status_code == 401 and again.json()["code"] == "assertion_replay"
    # a leaked assertion cannot be used on another route
    b = mundo.assinar(GILSON, "GET", "/api/assistant/processos/catalogo", corpo)
    r = mundo.client.get("/api/assistant/processos/equipe", headers={"Authorization": "Bearer tok_ok", "X-Noctus-User-Assertion": b})
    assert r.status_code == 401 and r.json()["code"] == "assertion_invalida"


def test_token_of_another_org_cannot_assert_a_user_of_this_org(mundo):
    """rev6 § 1.3: a VALID signature for an org the platform token does not serve is `403 org_sem_processos` (the BFF passes it through
    and the screen says so calmly), never a 401 the BFF would turn into a 503 and endless skeletons."""
    r = mundo.get("/catalogo", token="tok_outra_org")
    assert r.status_code == 403 and r.json()["code"] == "org_sem_processos" and r.json()["detail"] == "Esta organização não usa Processos de venda."
    r = mundo.get("/eu", org=OUTRA_ORG)                      # the assertion names the other org, the token serves ORG
    assert r.status_code == 403 and r.json()["code"] == "org_sem_processos"
    # a BAD signature is still a 401 (the org of an unverified token is never read)
    assert mundo.get("/eu", assertion="nao.e.um.jws").status_code == 401


def test_ac4_role_comes_from_the_membership_never_from_the_caller(mundo):
    # a "corretor" whose assertion claims to be admin/dono (extra claims) is still a corretor: SW reads the trusted row
    r = mundo.get("/equipe", CORRETOR_A, papel="dono", role="admin", user_metadata={"role": "admin"})
    assert r.status_code == 403 and r.json()["code"] == "papel_insuficiente"
    assert mundo.get("/equipe", JOSI).status_code == 200


def test_inactive_unknown_and_foreign_users_are_403_usuario_inativo(mundo):
    for u in (INATIVO, ESTRANHO):
        r = mundo.get("/catalogo", u)
        assert r.status_code == 403 and r.json()["code"] == "usuario_inativo"


def test_ac23_every_route_is_tier_service():
    from app.modules.processos.router import router

    assert router.access_tier == "service"
    paths = {r.path for r in router.routes}
    assert any(p.endswith("/{pid}/comandos/{evento}") for p in paths)
    assert all(p.startswith("/api/assistant/processos") for p in paths)


def test_ac23_every_new_table_declares_its_tier_and_has_no_browser_grant():
    import re
    from pathlib import Path

    from noctusai_lib.testing.migrations import migration_sql

    sql = migration_sql(Path(__file__).resolve().parents[3], "processo_venda")
    tabelas = re.findall(r"CREATE TABLE IF NOT EXISTS social_wiring\.(\w+)", sql)
    assert len(tabelas) >= 9
    for t in tabelas:
        assert re.search(rf"COMMENT ON TABLE social_wiring\.{t} IS 'tier:org'", sql), t
        assert re.search(rf"REVOKE ALL ON social_wiring\.{t} FROM PUBLIC, anon, authenticated", sql), t
        assert f"ALTER TABLE social_wiring.{t} ENABLE ROW LEVEL SECURITY" in sql, t
        assert not re.search(rf"GRANT [^;]*ON social_wiring\.{t} TO [^;]*(authenticated|anon)", sql), t
    assert ORG
