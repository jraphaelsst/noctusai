"""`/api/clientes` — auth boundary, board list, review queue, merge/undo.

Contract: `products/social-wiring/projects/lead-card-hub-p1-PROJECT.md` §5
(Slice B). Rows are seeded directly against the `social_wiring`-scoped mock
(`get_clientes_client()`) — there is no `POST /clientes` write surface in
this product (clientes only ever come from the backfill), so every scenario
here starts from a hand-built fixture, mirroring
`tests/services/test_clientes_service.py`'s shapes.

`cliente_id` / `merge_id` path params and `cliente_id_sobrevivente` are
router-declared `UUID` (mirrors `portal_roi_router.py`'s `campanha_id: UUID`)
— every id in this file is therefore a REAL `uuid4()`, not a readable
placeholder string, or the request 422s before it ever reaches the handler.

**Strict `== 401`, never `in (401, 404)`.** A permissive tuple is a
false-green — it passes when the route doesn't exist at all, and it passes
when validation runs before auth. Only the exact code proves the guard
fired. → `KB § PATTERNS/compliance/auth-boundary-false-green.md`

**`manter-separados` durability** is the other thing worth reading closely
(`TestManterSeparados`): the group must not resurface on a SUBSEQUENT
`GET /revisao` call — a fresh read against the router, not a cached
response — which is exactly what migration `049`'s
`cliente_revisao_rejeitadas` table exists to guarantee.
"""
from __future__ import annotations

from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from noctusai_lib.integrations.storage import FakeStorageBackend
from noctusai_lib.testing import TEST_USER_ID

from app.dependencies import coerce_org_uuid
from app.modules.card_hub.deps import get_storage_backend
from app.routers.clientes_router import get_clientes_client
from tests.conftest import (  # type: ignore[attr-defined]
    MockSupabaseClient,
    MockUser,
    MockUserResponse,
    bind_consent_module_to_mock,
)

ORG_RAW = "test-org-123"
ORG_ID = str(coerce_org_uuid(ORG_RAW))


def _auth() -> dict:
    return {"Authorization": "Bearer test-token"}


# ─── row builders ───────────────────────────────────────────────────────


def _cliente(
    id_,
    nome,
    *,
    chave=None,
    tipo=None,
    incerta=False,
    ativo=True,
    inativo_em=None,
    arquivado_em=None,
    primeiro="2026-01-01T00:00:00+00:00",
    ultimo="2026-01-01T00:00:00+00:00",
) -> dict:
    return {
        "id": id_,
        "org_id": ORG_ID,
        "nome": nome,
        "chave_canonica": chave,
        "chave_tipo": tipo,
        "identidade_incerta": incerta,
        "ativo": ativo,
        "inativo_em": inativo_em,
        "arquivado_em": arquivado_em,
        "primeiro_contato_em": primeiro,
        "ultimo_contato_em": ultimo,
        "created_at": primeiro,
        "updated_at": None,
    }


def _touch(
    id_,
    cliente_id,
    *,
    origem_id,
    ocorreu_em,
    origem_tabela="leads",
    nome=None,
    chave=None,
) -> dict:
    return {
        "id": id_,
        "cliente_id": cliente_id,
        "org_id": ORG_ID,
        "origem_tabela": origem_tabela,
        "origem_id": origem_id,
        "ocorreu_em": ocorreu_em,
        "nome": nome,
        "chave_canonica": chave,
        "origem_label": None,
        "created_at": ocorreu_em,
    }


def _lead(id_, *, corretor_id=None) -> dict:
    return {
        "id": id_,
        "org_id": ORG_ID,
        "cliente_nome": "x",
        "contato_norm": None,
        "corretor_id": corretor_id,
        "data_entrada": "2026-01-01",
    }


def _atendimento(id_, cliente_id, *, valor=1000.0) -> dict:
    return {
        "id": id_,
        "org_id": ORG_ID,
        "cliente_id": cliente_id,
        "lead_id": None,
        "meta_ads_lead_id": None,
        "valor": valor,
    }


def _documento(id_, cliente_id, *, storage_path=None) -> dict:
    return {
        "id": id_,
        "org_id": ORG_ID,
        "cliente_id": cliente_id,
        "storage_path": storage_path or f"{ORG_ID}/cliente/{cliente_id}/{id_}.pdf",
        "nome_original": "arquivo.pdf",
        "mime_type": "application/pdf",
        "tamanho_bytes": 10,
        "tipo_documento": "outro",
        "categoria_lgpd": "nao_classificado",
        "deleted_at": None,
    }


def _merge_row(id_, cliente_id_sobrevivente) -> dict:
    return {
        "id": id_,
        "org_id": ORG_ID,
        "cliente_id_sobrevivente": cliente_id_sobrevivente,
        "cliente_id_absorvido": str(uuid4()),
        "motivo": "C1",
        "automatico": True,
        "nome_absorvido": "Fulano",
        "chave_canonica_absorvido": None,
        "chave_tipo_absorvido": None,
        "identidade_incerta_absorvido": False,
        "touches_movidos": [],
        "desfeito_em": None,
    }


# ─── fixtures ────────────────────────────────────────────────────────────


@pytest.fixture
def anon_client():
    """A TestClient that sends NO Authorization header — see
    `test_portal_roi_router.py`'s identical fixture for why the shared
    `client` fixture can never produce a 401."""
    mock_sb = MockSupabaseClient()
    mock_sb.auth.get_user = MagicMock(
        return_value=MockUserResponse(MockUser(org_id=ORG_RAW))
    )
    with (
        patch("noctusai_seed.database.DatabaseModule.get_client", return_value=mock_sb),
        patch("noctusai_seed.database.DatabaseModule.get_core_client", return_value=mock_sb),
        patch("noctusai_seed.database.DatabaseModule.get_admin_client", return_value=mock_sb),
    ):
        from app.main import app

        bind_consent_module_to_mock(mock_sb)
        tc = TestClient(app)
        yield tc
        app.dependency_overrides.clear()


@pytest.fixture
def scoped(client):
    """The `social_wiring`-scoped mock the router's own DI seam
    (`get_clientes_client`) resolves and caches — seeding through THIS
    SAME instance is what makes rows visible to a subsequent request in
    the same test (see `clientes_router.py`'s module docstring)."""
    return get_clientes_client()


# ─── auth boundary — strict 401 ───────────────────────────────────────────

_MERGE_ID = str(uuid4())
_CLIENTE_ID = str(uuid4())
_GRUPO = "+5511900000000"

UNAUTHENTICATED_ROUTES = [
    ("get", "/api/clientes"),
    ("get", f"/api/clientes/{_CLIENTE_ID}"),
    ("get", f"/api/clientes/{_CLIENTE_ID}/touches"),
    ("patch", f"/api/clientes/{_CLIENTE_ID}"),
    ("delete", f"/api/clientes/{_CLIENTE_ID}"),
    ("get", "/api/clientes/excluidos"),
    ("post", f"/api/clientes/excluidos/{_CLIENTE_ID}/restaurar"),
    ("get", "/api/clientes/revisao"),
    ("post", f"/api/clientes/revisao/{_GRUPO}/merge"),
    ("post", f"/api/clientes/revisao/{_GRUPO}/manter-separados"),
    ("post", "/api/clientes/revisao/merge-seguros"),
    ("post", f"/api/clientes/merges/{_MERGE_ID}/desfazer"),
    ("get", "/api/clientes/duplicados-candidatos"),
    ("get", f"/api/clientes/{_CLIENTE_ID}/historico"),
]


@pytest.mark.parametrize("method,path", UNAUTHENTICATED_ROUTES)
def test_unauthenticated_requests_are_strictly_401(anon_client, method, path):
    resp = getattr(anon_client, method)(path)
    assert resp.status_code == 401, f"{method.upper()} {path} -> {resp.status_code}: {resp.text}"


def test_every_clientes_route_requires_auth(anon_client):
    """Enumerates mounted routes rather than a hand list — guards against a
    future route landing without `Depends(get_current_user_org)`."""
    from app.main import app

    paths = {
        (method.lower(), route.path)
        for route in app.routes
        if getattr(route, "path", "").startswith("/api/clientes")
        for method in getattr(route, "methods", set())
        if method.lower() in {"get", "post", "patch", "delete"}
    }
    assert paths, "no /api/clientes routes are mounted — the router isn't wired"

    for method, path in sorted(paths):
        concrete = (
            path.replace("{cliente_id}", _CLIENTE_ID)
            .replace("{merge_id}", _MERGE_ID)
            .replace("{grupo}", _GRUPO)
        )
        resp = getattr(anon_client, method)(concrete)
        assert resp.status_code == 401, (
            f"{method.upper()} {concrete} -> {resp.status_code} "
            "(every /api/clientes route must require auth)"
        )


def test_router_is_mounted(anon_client):
    from app.main import app

    paths = {getattr(r, "path", "") for r in app.routes}
    assert "/api/clientes" in paths
    assert "/api/clientes/revisao" in paths
    assert "/api/clientes/{cliente_id}" in paths


# ─── board list ────────────────────────────────────────────────────────


class TestListClientes:
    def test_default_active_only(self, client, scoped):
        a1, a2 = str(uuid4()), str(uuid4())
        scoped.set_table_data(
            "clientes",
            [
                _cliente(a1, "Ana", ativo=True),
                _cliente(a2, "Bob", ativo=False, arquivado_em="2026-05-01T00:00:00+00:00"),
            ],
        )
        resp = client.get("/api/clientes", headers=_auth())
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert {c["id"] for c in body["items"]} == {a1}
        # `count="exact"` now reflects the `.eq("ativo", True)`-filtered
        # rows (1), not the whole table (2) — fixed 2026-09-16.
        assert body["total"] == 1

    def test_ativo_false_shows_inactive(self, client, scoped):
        a1, a2 = str(uuid4()), str(uuid4())
        scoped.set_table_data(
            "clientes", [_cliente(a1, "Ana", ativo=True), _cliente(a2, "Bob", ativo=False)]
        )
        resp = client.get("/api/clientes", params={"ativo": "false"}, headers=_auth())
        assert resp.status_code == 200, resp.text
        assert {c["id"] for c in resp.json()["items"]} == {a2}

    def test_q_filter(self, client, scoped):
        a1, a2 = str(uuid4()), str(uuid4())
        scoped.set_table_data(
            "clientes", [_cliente(a1, "Ana Silva"), _cliente(a2, "Bob Souza")]
        )
        resp = client.get("/api/clientes", params={"q": "silva"}, headers=_auth())
        assert resp.status_code == 200, resp.text
        assert {c["id"] for c in resp.json()["items"]} == {a1}

    def test_pagination_arithmetic(self, client, scoped):
        """`total`/`pages` are computed server-side from `count="exact"`,
        not from `.range()`-truncated `items` — see `_MockExecuteMixin`'s
        eager, pre-filter `count` (the same limitation `test_ativo_false_...`
        et al. document): this DOES exercise the real `pages = ceil(total /
        page_size)` arithmetic `clientes_service.list_clientes` computes.

        `items` truncation IS now provable here too — `MockSelectBuilder.
        range()` used to be a documented no-op (never truncated the mock's
        returned rows; see `KB § PATTERNS/backend/postgrest-row-cap.md` for
        why that was itself the root enabler of a SEVEN-instance prod bug
        class), so this assertion did not exist until the mock was fixed."""
        ids = [str(uuid4()) for _ in range(5)]
        scoped.set_table_data(
            "clientes", [_cliente(i, f"Pessoa {n}") for n, i in enumerate(ids)]
        )
        resp = client.get(
            "/api/clientes", params={"page": 1, "page_size": 2}, headers=_auth()
        )
        body = resp.json()
        assert body["total"] == 5
        assert body["pages"] == 3
        assert body["page"] == 1
        assert len(body["items"]) == 2, "page_size=2 must bound the returned items too"

    def test_corretor_id_filter(self, client, scoped):
        corretor_a, corretor_b = str(uuid4()), str(uuid4())
        a1, a2 = str(uuid4()), str(uuid4())
        scoped.set_table_data(
            "leads",
            [_lead("L1", corretor_id=corretor_a), _lead("L2", corretor_id=corretor_b)],
        )
        scoped.set_table_data("clientes", [_cliente(a1, "Ana"), _cliente(a2, "Bob")])
        scoped.set_table_data(
            "cliente_touches",
            [
                _touch(str(uuid4()), a1, origem_id="L1", ocorreu_em="2026-01-01T00:00:00+00:00"),
                _touch(str(uuid4()), a2, origem_id="L2", ocorreu_em="2026-01-01T00:00:00+00:00"),
            ],
        )
        resp = client.get(
            "/api/clientes", params={"corretor_id": corretor_a}, headers=_auth()
        )
        assert resp.status_code == 200, resp.text
        assert {c["id"] for c in resp.json()["items"]} == {a1}

    def test_corretor_id_path_truncates_by_page_size(self, client, scoped):
        """The `corretor_id` cross-filter path does its OWN Python-side
        `items[start:start+page_size]` slicing (`clientes_router.py`'s
        `list_clientes_route`), NOT the `.range()`-delegated default path —
        this pins that Python-side slice specifically (`test_pagination_
        arithmetic` above now covers the `.range()`-delegated path since
        `MockSelectBuilder.range()` stopped being a no-op)."""
        corretor = str(uuid4())
        cliente_ids = [str(uuid4()) for _ in range(3)]
        lead_ids = [f"L{i}" for i in range(3)]
        scoped.set_table_data(
            "leads", [_lead(lead_ids[i], corretor_id=corretor) for i in range(3)]
        )
        scoped.set_table_data(
            "clientes", [_cliente(cliente_ids[i], f"Pessoa {i}") for i in range(3)]
        )
        scoped.set_table_data(
            "cliente_touches",
            [
                _touch(
                    str(uuid4()), cliente_ids[i], origem_id=lead_ids[i],
                    ocorreu_em="2026-01-01T00:00:00+00:00",
                )
                for i in range(3)
            ],
        )
        resp = client.get(
            "/api/clientes",
            params={"corretor_id": corretor, "page": 1, "page_size": 2},
            headers=_auth(),
        )
        body = resp.json()
        assert body["total"] == 3
        assert body["pages"] == 2
        assert len(body["items"]) == 2

        page2 = client.get(
            "/api/clientes",
            params={"corretor_id": corretor, "page": 2, "page_size": 2},
            headers=_auth(),
        ).json()
        assert len(page2["items"]) == 1


# ─── cliente detail + touches ──────────────────────────────────────────


class TestClienteDetail:
    def test_includes_atendimentos_and_touch_count(self, client, scoped):
        a1 = str(uuid4())
        scoped.set_table_data("clientes", [_cliente(a1, "Ana")])
        scoped.set_table_data(
            "cliente_touches",
            [
                _touch(str(uuid4()), a1, origem_id="L1", ocorreu_em="2026-01-01T00:00:00+00:00"),
                _touch(str(uuid4()), a1, origem_id="L2", ocorreu_em="2026-01-02T00:00:00+00:00"),
            ],
        )
        scoped.set_table_data(
            "atendimentos",
            [_atendimento(str(uuid4()), a1), _atendimento(str(uuid4()), a1)],
        )
        resp = client.get(f"/api/clientes/{a1}", headers=_auth())
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["id"] == a1
        assert len(body["atendimentos"]) == 2
        assert body["touch_count"] == 2

    def test_404_unknown(self, client, scoped):
        scoped.set_table_data("clientes", [])
        resp = client.get(f"/api/clientes/{uuid4()}", headers=_auth())
        assert resp.status_code == 404, resp.text
        assert resp.json()["error"]["code"] == "NOT_FOUND"


class TestTouches:
    def test_paginated_by_page_size(self, client, scoped):
        """`get_touches` asks the DB for `.order("ocorreu_em", desc=True)`
        + `.range(...)` — real PostgREST honors both.

        `MockSelectBuilder.range()` now actually slices (it used to be a
        no-op with no row ceiling — the same root enabler that let SEVEN
        row-cap bugs ship to prod undetected in one session; see
        `KB § PATTERNS/backend/postgrest-row-cap.md`), so this test used to
        assert the FULL, unbounded set came back regardless of `page_size`
        — the honest thing to assert given the mock at the time. `.order()`
        stays a DOCUMENTED no-op on the mock (only real PostgREST sorts),
        so this deliberately does NOT assert a specific chronological
        order — only what the mock can now actually prove: `page_size`
        bounds each page's item count, and the two pages partition the
        full set with no touch dropped or duplicated.
        """
        a1 = str(uuid4())
        t1, t2, t3 = str(uuid4()), str(uuid4()), str(uuid4())
        scoped.set_table_data("clientes", [_cliente(a1, "Ana")])
        scoped.set_table_data(
            "cliente_touches",
            [
                _touch(t1, a1, origem_id="L1", ocorreu_em="2026-01-01T00:00:00+00:00"),
                _touch(t2, a1, origem_id="L2", ocorreu_em="2026-03-01T00:00:00+00:00"),
                _touch(t3, a1, origem_id="L3", ocorreu_em="2026-02-01T00:00:00+00:00"),
            ],
        )
        resp1 = client.get(
            f"/api/clientes/{a1}/touches",
            params={"page_size": 2, "page": 1},
            headers=_auth(),
        )
        assert resp1.status_code == 200, resp1.text
        body1 = resp1.json()
        assert len(body1["items"]) == 2, "page_size=2 must bound page 1 to 2 items"
        assert body1["total"] == 3
        assert body1["pages"] == 2

        resp2 = client.get(
            f"/api/clientes/{a1}/touches",
            params={"page_size": 2, "page": 2},
            headers=_auth(),
        )
        assert resp2.status_code == 200, resp2.text
        body2 = resp2.json()
        assert len(body2["items"]) == 1, "the remaining touch must land on page 2"

        ids_page1 = {t["id"] for t in body1["items"]}
        ids_page2 = {t["id"] for t in body2["items"]}
        assert ids_page1.isdisjoint(ids_page2), "pages must not overlap"
        assert ids_page1 | ids_page2 == {t1, t2, t3}, (
            "every touch must appear exactly once across pages"
        )

    def test_404_unknown_cliente(self, client, scoped):
        scoped.set_table_data("clientes", [])
        resp = client.get(f"/api/clientes/{uuid4()}/touches", headers=_auth())
        assert resp.status_code == 404, resp.text


# ─── PATCH ──────────────────────────────────────────────────────────────


class TestPatchCliente:
    def test_patch_nome(self, client, scoped):
        a1 = str(uuid4())
        scoped.set_table_data("clientes", [_cliente(a1, "Ana")])
        resp = client.patch(
            f"/api/clientes/{a1}", json={"nome": "Ana Maria"}, headers=_auth()
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["nome"] == "Ana Maria"

    def test_patch_ativo_false_archives(self, client, scoped):
        a1 = str(uuid4())
        scoped.set_table_data("clientes", [_cliente(a1, "Ana", ativo=True)])
        resp = client.patch(f"/api/clientes/{a1}", json={"ativo": False}, headers=_auth())
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["ativo"] is False
        assert body["arquivado_em"] is not None

    def test_patch_ativo_true_restores(self, client, scoped):
        a1 = str(uuid4())
        scoped.set_table_data(
            "clientes",
            [_cliente(a1, "Ana", ativo=False, arquivado_em="2026-05-01T00:00:00+00:00")],
        )
        resp = client.patch(f"/api/clientes/{a1}", json={"ativo": True}, headers=_auth())
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["ativo"] is True
        assert body["arquivado_em"] is None

    def test_patch_ativo_true_after_a_sweep_sets_reativado_em_and_clears_inativo(
        self, client, scoped
    ):
        """D16 — the manual-restore-wins signal
        (`clientes_inactivity_service.py`'s
        `GREATEST(ultimo_contato_em, reativado_em)` silence check) has to
        actually get SET by this route, or a restore that survives one
        scheduled tick is a lie. Also clears the sweep's own
        `inativo_em`/`inativo_threshold_dias` bookkeeping — a restored
        cliente should not still claim "inactive since ... (threshold
        180d)" anywhere."""
        a1 = str(uuid4())
        scoped.set_table_data(
            "clientes",
            [{
                **_cliente(a1, "Ana", ativo=False),
                "inativo_em": "2026-06-01T00:00:00+00:00",
                "inativo_threshold_dias": 180,
                "reativado_em": None,
            }],
        )
        resp = client.patch(f"/api/clientes/{a1}", json={"ativo": True}, headers=_auth())
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["ativo"] is True
        assert body["inativo_em"] is None
        assert body["inativo_threshold_dias"] is None
        assert body["reativado_em"] is not None

    def test_patch_convive_uniao_estavel_and_contract_qualification_land(self, client, scoped):
        """Migration 198's flag, and 193's contract-qualification fields that
        `ClientePatchBody` accepted but `update_cliente` silently dropped
        (missing from its `allowed` set) — every save returned 200."""
        a1 = str(uuid4())
        scoped.set_table_data("clientes", [_cliente(a1, "Ana")])
        resp = client.patch(
            f"/api/clientes/{a1}",
            json={"convive_uniao_estavel": True, "identidade_tipo": "rne",
                  "pacto_antenupcial_livro": "123"},
            headers=_auth(),
        )
        assert resp.status_code == 200, resp.text
        payload = scoped.table("clientes").updated_payloads[-1]
        assert payload["convive_uniao_estavel"] is True
        assert payload["identidade_tipo"] == "rne"
        assert payload["pacto_antenupcial_livro"] == "123"

    def test_patch_404(self, client, scoped):
        scoped.set_table_data("clientes", [])
        resp = client.patch(
            f"/api/clientes/{uuid4()}", json={"nome": "x"}, headers=_auth()
        )
        assert resp.status_code == 404, resp.text

    def test_patch_data_nascimento_payload_is_json_serializable(self, client, scoped):
        """🔴 Regression for the "date field errors when setting it" bug.

        `ClientePatchBody.data_nascimento` is typed `Optional[date]`, so
        `model_dump(exclude_unset=True)` — WITHOUT `mode="json"` — hands back
        a live `datetime.date` object. That object used to flow straight into
        `svc.update_cliente`'s `.update(payload)`, which on the REAL client is
        `postgrest-py` building an `httpx` request with `json=payload`; `httpx`
        serializes with the stdlib `json` module, which has never known how to
        encode `date` — every genuine "set the birthdate" PATCH 500'd in
        production. `genero`/`profissao` never hit this because they stay
        `str` after validation, which is exactly why only the date field ever
        errored.

        The mock client used everywhere else in this suite stores whatever
        Python object `.update()` is handed — it never serializes — so this
        is the ONE assertion in the file that actually inspects the payload
        TYPE rather than trusting a 200 status code. `resp.status_code == 200`
        alone would have stayed green through the whole outage.
        """
        a1 = str(uuid4())
        scoped.set_table_data("clientes", [_cliente(a1, "Ana")])
        resp = client.patch(
            f"/api/clientes/{a1}",
            json={"data_nascimento": "1990-05-15"},
            headers=_auth(),
        )
        assert resp.status_code == 200, resp.text

        payload = scoped.table("clientes").updated_payloads[-1]
        # The exact TypeError httpx raises for a raw `datetime.date` — this
        # is what proves the fix, not just that FastAPI returned 200.
        import json as _json

        _json.dumps(payload)  # raises TypeError on the pre-fix code
        assert payload["data_nascimento"] == "1990-05-15"
        assert isinstance(payload["data_nascimento"], str)

    def test_patch_filiacao_and_naturalidade_round_trip_and_stamp_manual_origin(
        self, client, scoped
    ):
        """Migration 296 (owner decision 2026-10-21): the three new identity
        fields are accepted, stored, and carry the server-stamped provenance."""
        a1 = str(uuid4())
        scoped.set_table_data("clientes", [_cliente(a1, "Ana")])
        resp = client.patch(
            f"/api/clientes/{a1}",
            json={"nome_mae": "Marta Menezes", "nome_pai": "Aurelio Prado", "naturalidade": "Campinas/SP"},
            headers=_auth(),
        )
        assert resp.status_code == 200, resp.text
        payload = scoped.table("clientes").updated_payloads[-1]
        for campo, valor in (
            ("nome_mae", "Marta Menezes"), ("nome_pai", "Aurelio Prado"),
            ("naturalidade", "Campinas/SP"),
        ):
            assert payload[campo] == valor
            assert payload[f"{campo}_origem"] == "manual"
            assert payload[f"{campo}_documento_id"] is None

    def test_patch_naturalidade_origem_is_not_accepted_from_the_body(self, client, scoped):
        a1 = str(uuid4())
        scoped.set_table_data("clientes", [_cliente(a1, "Ana")])
        resp = client.patch(
            f"/api/clientes/{a1}",
            json={"naturalidade": "Campinas/SP", "naturalidade_origem": "rg"},
            headers=_auth(),
        )
        payload = scoped.table("clientes").updated_payloads[-1] if resp.status_code == 200 else {}
        assert payload.get("naturalidade_origem", "manual") == "manual"

    def test_patch_data_casamento_is_accepted_and_stamps_manual_origin(
        self, client, scoped
    ):
        """Migration 117 (contract F6). `data_casamento` rides the exact
        `mode="json"` fix above — same `Optional[date]` shape — plus the
        server-stamped `_origem`/`_documento_id`/`_em` triple every other
        machine-or-hand field gets (`data_nascimento`/`genero`/`cpf`/`rg`)."""
        a1 = str(uuid4())
        scoped.set_table_data("clientes", [_cliente(a1, "Ana")])
        resp = client.patch(
            f"/api/clientes/{a1}",
            json={"data_casamento": "2010-03-12"},
            headers=_auth(),
        )
        assert resp.status_code == 200, resp.text

        payload = scoped.table("clientes").updated_payloads[-1]
        import json as _json

        _json.dumps(payload)
        assert payload["data_casamento"] == "2010-03-12"
        assert isinstance(payload["data_casamento"], str)
        assert payload["data_casamento_origem"] == "manual"
        assert payload["data_casamento_documento_id"] is None

    def test_patch_data_casamento_origem_is_not_accepted_from_the_body(
        self, client, scoped
    ):
        """Provenance is the server's to stamp — same discipline every
        other extracted field enforces (`extra='forbid'` catches an unknown
        key outright)."""
        a1 = str(uuid4())
        scoped.set_table_data("clientes", [_cliente(a1, "Ana")])
        resp = client.patch(
            f"/api/clientes/{a1}",
            json={"data_casamento": "2010-03-12", "data_casamento_origem": "certidao_casamento"},
            headers=_auth(),
        )
        assert resp.status_code == 422, resp.text

    def test_patch_nacionalidade_is_accepted_and_stamps_manual_origin(
        self, client, scoped
    ):
        """Migration 146 (resolves NOC-REMEDIATE[nacionalidade-identity-
        parser]). Same server-stamped `_origem`/`_documento_id`/`_em`
        triple every other machine-or-hand field gets."""
        a1 = str(uuid4())
        scoped.set_table_data("clientes", [_cliente(a1, "Ana")])
        resp = client.patch(
            f"/api/clientes/{a1}",
            json={"nacionalidade": "italiana"},
            headers=_auth(),
        )
        assert resp.status_code == 200, resp.text

        payload = scoped.table("clientes").updated_payloads[-1]
        assert payload["nacionalidade"] == "italiana"
        assert payload["nacionalidade_origem"] == "manual"
        assert payload["nacionalidade_documento_id"] is None

    def test_patch_nacionalidade_origem_is_not_accepted_from_the_body(
        self, client, scoped
    ):
        """Provenance is the server's to stamp — same discipline every
        other extracted field enforces (`extra='forbid'` catches an unknown
        key outright)."""
        a1 = str(uuid4())
        scoped.set_table_data("clientes", [_cliente(a1, "Ana")])
        resp = client.patch(
            f"/api/clientes/{a1}",
            json={"nacionalidade": "italiana", "nacionalidade_origem": "cnh"},
            headers=_auth(),
        )
        assert resp.status_code == 422, resp.text

    def test_patch_extra_field_rejected(self, client, scoped):
        """`StrictHttpModel`'s `extra='forbid'` — a raw `arquivado_em` in
        the body must 422, not silently write an arbitrary timestamp."""
        a1 = str(uuid4())
        scoped.set_table_data("clientes", [_cliente(a1, "Ana")])
        resp = client.patch(
            f"/api/clientes/{a1}",
            json={"arquivado_em": "2020-01-01T00:00:00+00:00"},
            headers=_auth(),
        )
        assert resp.status_code == 422, resp.text

    def test_patch_rg_equal_to_cpf_is_accepted(self, client, scoped):
        """🔴 RG == CPF is NOT refused at the API boundary (2026-09-22). It
        used to be — `clientes_service._validar_rg_diferente_cpf` raised
        `ValidationError_` (400) on the copy-paste bug `rg.is_same_as_cpf`
        exists to catch. But the new Carteira de Identidade Nacional (CIN)
        uses the CPF number as the identity number by design, so the same
        eleven digits in both boxes is frequently correct, not a mistake —
        see `derivacao._partes`'s `av.avisa("RG_IGUAL_CPF", ...)` for where
        the collision still surfaces, as a warning, at generation time."""
        a1 = str(uuid4())
        scoped.set_table_data("clientes", [_cliente(a1, "Ana")])
        resp = client.patch(
            f"/api/clientes/{a1}",
            json={"cpf": "412.954.238-98", "rg": "412.954.238-98"},
            headers=_auth(),
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["cpf"] == "412.954.238-98"
        assert resp.json()["rg"] == "412.954.238-98"

    def test_patch_rg_different_from_cpf_is_accepted(self, client, scoped):
        a1 = str(uuid4())
        scoped.set_table_data("clientes", [_cliente(a1, "Ana")])
        resp = client.patch(
            f"/api/clientes/{a1}",
            json={"cpf": "412.954.238-98", "rg": "52.179.965-X"},
            headers=_auth(),
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["cpf"] == "412.954.238-98"
        assert resp.json()["rg"] == "52.179.965-X"

    def test_patch_nome_oficial_is_accepted_and_stamps_manual_origin(
        self, client, scoped
    ):
        """071's document-owned name, now human-editable (owner directive,
        2026-09-19) — same server-stamped `_origem`/`_documento_id`/`_em`
        triple every other machine-or-hand field gets, when the current
        value has no document provenance to protect."""
        a1 = str(uuid4())
        scoped.set_table_data("clientes", [_cliente(a1, "Ana")])
        resp = client.patch(
            f"/api/clientes/{a1}",
            json={"nome_oficial": "Ana Maria da Silva"},
            headers=_auth(),
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["nome_oficial"] == "Ana Maria da Silva"

        payload = scoped.table("clientes").updated_payloads[-1]
        assert payload["nome_oficial_origem"] == "manual"
        assert payload["nome_oficial_documento_id"] is None

    def test_patch_nome_oficial_origem_is_not_accepted_from_the_body(
        self, client, scoped
    ):
        a1 = str(uuid4())
        scoped.set_table_data("clientes", [_cliente(a1, "Ana")])
        resp = client.patch(
            f"/api/clientes/{a1}",
            json={"nome_oficial": "Ana Maria da Silva", "nome_oficial_origem": "rg"},
            headers=_auth(),
        )
        assert resp.status_code == 422, resp.text

    def test_patch_stores_tokens_and_refuses_unknown_estado_civil_regime(
        self, client, scoped
    ):
        """A display label is mapped to its canonical token; an unknown value
        is a 422 (prod incident 2026-10-21: labels broke the contract)."""
        a1 = str(uuid4())
        scoped.set_table_data("clientes", [_cliente(a1, "Ana")])
        resp = client.patch(
            f"/api/clientes/{a1}",
            json={"estado_civil": "Casado(a)", "regime_bens": "Comunhão parcial de bens"},
            headers=_auth(),
        )
        assert resp.status_code == 200, resp.text
        payload = scoped.table("clientes").updated_payloads[-1]
        assert payload["estado_civil"] == "casado"
        assert payload["regime_bens"] == "comunhao_parcial"
        for body in ({"estado_civil": "complicado"}, {"regime_bens": "xyz"}):
            r = client.patch(f"/api/clientes/{a1}", json=body, headers=_auth())
            assert r.status_code == 422, r.text

    def test_patch_certidao_estado_civil_emitida_em_is_accepted(
        self, client, scoped
    ):
        """Migration 148 — the manual half of contract F6's [Q11] freshness
        check. Never gated (no extractor ever writes this column)."""
        a1 = str(uuid4())
        scoped.set_table_data("clientes", [_cliente(a1, "Ana")])
        resp = client.patch(
            f"/api/clientes/{a1}",
            json={"certidao_estado_civil_emitida_em": "2025-06-01"},
            headers=_auth(),
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["certidao_estado_civil_emitida_em"] == "2025-06-01"

        payload = scoped.table("clientes").updated_payloads[-1]
        import json as _json

        _json.dumps(payload)
        assert isinstance(payload["certidao_estado_civil_emitida_em"], str)
        assert payload["certidao_estado_civil_emitida_em_origem"] == "manual"

    def test_patch_certidao_estado_civil_emitida_em_origem_is_not_accepted(
        self, client, scoped
    ):
        a1 = str(uuid4())
        scoped.set_table_data("clientes", [_cliente(a1, "Ana")])
        resp = client.patch(
            f"/api/clientes/{a1}",
            json={
                "certidao_estado_civil_emitida_em": "2025-06-01",
                "certidao_estado_civil_emitida_em_origem": "manual",
            },
            headers=_auth(),
        )
        assert resp.status_code == 422, resp.text


# ─── PATCH — admin-confirmation gate on a document-sourced field (owner
#     directive, 2026-09-19) ──────────────────────────────────────────────
#
# Mirrors `test_settings_clientes_inactivity.py`'s `admin_client`/
# `member_client` pair — org_role read off the TRUSTED `public.noctus_users`
# row (`noctusai_lib.api.auth.session.is_org_admin`, via
# `clientes_router._is_org_admin`), NEVER the JWT's `user_metadata` (a user
# can rewrite their own metadata via `auth.updateUser({data})` — see
# `test_auth_router.py`'s established pattern for the same trusted-DB
# check).


def _role_client(*, org_role: str | None, jwt_claim: str | None = None):
    """`org_role` seeds the TRUSTED `noctus_users` row the gate actually
    reads. `jwt_claim` optionally ALSO sets `user_metadata.org_role` to a
    DIFFERENT value — the spoof scenario: a caller-controlled token
    claiming a role the gate must never honor."""
    mock_sb = MockSupabaseClient()
    mock_sb.auth.get_user = MagicMock(
        return_value=MockUserResponse(
            MockUser(id=TEST_USER_ID, org_id=ORG_RAW, org_role=jwt_claim or org_role)
        )
    )
    mock_sb.set_table_data(
        "noctus_users",
        [{"id": TEST_USER_ID, "org_id": ORG_RAW, "org_role": org_role}],
    )
    return mock_sb


@pytest.fixture
def admin_client():
    mock_sb = _role_client(org_role="owner")
    with (
        patch("noctusai_seed.database.DatabaseModule.get_client", return_value=mock_sb),
        patch("noctusai_seed.database.DatabaseModule.get_core_client", return_value=mock_sb),
        patch("noctusai_seed.database.DatabaseModule.get_admin_client", return_value=mock_sb),
    ):
        from app.main import app

        bind_consent_module_to_mock(mock_sb)
        yield TestClient(app, raise_server_exceptions=True)
    app.dependency_overrides.clear()


@pytest.fixture
def member_client():
    mock_sb = _role_client(org_role=None)
    with (
        patch("noctusai_seed.database.DatabaseModule.get_client", return_value=mock_sb),
        patch("noctusai_seed.database.DatabaseModule.get_core_client", return_value=mock_sb),
        patch("noctusai_seed.database.DatabaseModule.get_admin_client", return_value=mock_sb),
    ):
        from app.main import app

        bind_consent_module_to_mock(mock_sb)
        yield TestClient(app, raise_server_exceptions=True)
    app.dependency_overrides.clear()


def _cliente_documental(id_, **extra) -> dict:
    row = _cliente(id_, "Ana")
    row.update({
        "estado_civil": "Casado(a)", "estado_civil_origem": "certidao_casamento",
        "regime_bens": None, "regime_bens_origem": None,
    })
    row.update(extra)
    return row


class TestPatchAdminConfirmation:
    def test_member_edit_of_a_document_sourced_field_is_held_back(
        self, member_client
    ):
        a1 = str(uuid4())
        get_clientes_client().set_table_data(
            "clientes", [_cliente_documental(a1)]
        )
        resp = member_client.patch(
            f"/api/clientes/{a1}",
            json={"estado_civil": "Solteiro(a)"},
            headers=_auth(),
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        # The document's value keeps prevailing.
        assert body["estado_civil"] == "Casado(a)"
        assert body["pendente_confirmacao"] == ["estado_civil"]

        conflitos = (
            get_clientes_client().table("cliente_campo_conflitos")
            .select("*").execute().data
        )
        assert len(conflitos) == 1
        assert conflitos[0]["status"] == "pendente"
        assert conflitos[0]["valor_proposto"] == "solteiro"

    def test_admin_edit_of_a_document_sourced_field_applies_immediately(
        self, admin_client
    ):
        a1 = str(uuid4())
        get_clientes_client().set_table_data(
            "clientes", [_cliente_documental(a1)]
        )
        resp = admin_client.patch(
            f"/api/clientes/{a1}",
            json={"estado_civil": "Solteiro(a)"},
            headers=_auth(),
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["estado_civil"] == "solteiro"
        assert body["pendente_confirmacao"] == []

        conflitos = (
            get_clientes_client().table("cliente_campo_conflitos")
            .select("*").execute().data
        )
        assert len(conflitos) == 1
        assert conflitos[0]["status"] == "aceito"
        assert conflitos[0]["valor_anterior"] == "Casado(a)"

    def test_a_field_with_no_document_provenance_is_never_gated_for_a_member(
        self, member_client
    ):
        a1 = str(uuid4())
        get_clientes_client().set_table_data("clientes", [_cliente(a1, "Ana")])
        resp = member_client.patch(
            f"/api/clientes/{a1}",
            json={"nacionalidade": "brasileira"},
            headers=_auth(),
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["nacionalidade"] == "brasileira"
        assert body["pendente_confirmacao"] == []

    def test_a_jwt_claiming_admin_does_not_bypass_the_gate_only_the_db_row_counts(
        self,
    ):
        """🔴 The exact spoof `_is_org_admin` used to be vulnerable to: a
        user rewrites their OWN `user_metadata.org_role` to `admin` via
        `auth.updateUser({data})`. The TRUSTED `noctus_users` row still
        says `member`, so the edit must still be held back — strictly, not
        `in (200, 403)`."""
        mock_sb = _role_client(org_role="member", jwt_claim="admin")
        with (
            patch(
                "noctusai_seed.database.DatabaseModule.get_client",
                return_value=mock_sb,
            ),
            patch(
                "noctusai_seed.database.DatabaseModule.get_core_client",
                return_value=mock_sb,
            ),
            patch(
                "noctusai_seed.database.DatabaseModule.get_admin_client",
                return_value=mock_sb,
            ),
        ):
            from app.main import app

            bind_consent_module_to_mock(mock_sb)
            spoofed_client = TestClient(app, raise_server_exceptions=True)

            a1 = str(uuid4())
            get_clientes_client().set_table_data(
                "clientes", [_cliente_documental(a1)]
            )
            resp = spoofed_client.patch(
                f"/api/clientes/{a1}",
                json={"estado_civil": "Solteiro(a)"},
                headers=_auth(),
            )
            assert resp.status_code == 200, resp.text
            body = resp.json()
            assert body["estado_civil"] == "Casado(a)"
            assert body["pendente_confirmacao"] == ["estado_civil"]
            app.dependency_overrides.clear()


# ─── review queue ───────────────────────────────────────────────────────


def _seed_review_group(scoped, *, key="+5511900000004"):
    """Two review candidates sharing a key — the roadmap's shared-phone C5
    case (Carmen Real Dias / Luana Batista), same shape as
    `test_clientes_service.py::TestMergeAndUndo._seed_two_review_candidates`.
    Returns `(key, g1_id, g2_id)`."""
    g1, g2 = str(uuid4()), str(uuid4())
    scoped.set_table_data(
        "clientes",
        [
            _cliente(g1, "Carmen Real Dias", incerta=True),
            _cliente(g2, "Luana Batista", incerta=True),
        ],
    )
    scoped.set_table_data(
        "cliente_touches",
        [
            _touch(
                str(uuid4()), g1, origem_id="L7", ocorreu_em="2026-04-01T00:00:00+00:00",
                nome="Carmen Real Dias", chave=key,
            ),
            _touch(
                str(uuid4()), g2, origem_id="L8", ocorreu_em="2026-04-02T00:00:00+00:00",
                nome="Luana Batista", chave=key,
            ),
        ],
    )
    scoped.set_table_data("cliente_merges", [])
    scoped.set_table_data("cliente_revisao_rejeitadas", [])
    return key, g1, g2


def _seed_n_review_groups(scoped, n: int) -> list[str]:
    """`n` independent 2-candidate review groups, each under its own key
    (`+551190002{i:02d}`) — used by the pagination/ordering tests below,
    which need MULTIPLE groups rather than `_seed_review_group`'s single
    one. Returns the keys in seeded (= grouping) order."""
    keys = [f"+551190002{i:02d}" for i in range(n)]
    clientes_rows: list[dict] = []
    touch_rows: list[dict] = []
    for i, key in enumerate(keys):
        a, b = str(uuid4()), str(uuid4())
        clientes_rows += [
            _cliente(a, f"Pessoa {i}A", incerta=True),
            _cliente(b, f"Pessoa {i}B", incerta=True),
        ]
        touch_rows += [
            _touch(
                str(uuid4()), a, origem_id=f"L{i}A",
                ocorreu_em="2026-01-01T00:00:00+00:00", chave=key,
            ),
            _touch(
                str(uuid4()), b, origem_id=f"L{i}B",
                ocorreu_em="2026-01-01T00:00:00+00:00", chave=key,
            ),
        ]
    scoped.set_table_data("clientes", clientes_rows)
    scoped.set_table_data("cliente_touches", touch_rows)
    scoped.set_table_data("cliente_merges", [])
    scoped.set_table_data("cliente_revisao_rejeitadas", [])
    return keys


# ─── DELETE — hard delete (owner directive, 2026-09-24) ──────────────────


@pytest.fixture
def fake_storage():
    """Installs a `FakeStorageBackend` via the DI seam
    (`app.modules.card_hub.deps.get_storage_backend`) — the SAME seam
    `clientes_router.excluir_cliente_route` resolves, never
    `MockSupabaseClient.storage` (a bare `MagicMock()` that would silently
    "succeed" instead of failing loudly). Deliberately takes NO auth-role
    fixture as a dependency: `admin_client`/`member_client` each open their
    OWN `with patch(DatabaseModule...)` context, and the LAST one entered
    wins for the duration of the test — requesting `admin_client` here
    would silently override a test's own `member_client` auth patch with
    the admin one. `app` is a session-wide singleton, so overriding its
    `dependency_overrides` needs no client-specific setup at all."""
    from app.main import app

    backend = FakeStorageBackend()
    prev = app.dependency_overrides.get(get_storage_backend)
    app.dependency_overrides[get_storage_backend] = lambda: backend
    yield backend
    if prev is None:
        app.dependency_overrides.pop(get_storage_backend, None)
    else:
        app.dependency_overrides[get_storage_backend] = prev


class _RaisingStorage(FakeStorageBackend):
    """A storage backend whose `delete` always raises — proves a storage
    failure is REPORTED (`storage_falhas`), never silently swallowed."""

    async def delete(self, *, bucket: str, key: str) -> bool:  # noqa: ARG002
        raise RuntimeError("simulated storage outage")


@pytest.fixture
def raising_storage():
    """Same no-auth-dependency reasoning as `fake_storage` above."""
    from app.main import app

    backend = _RaisingStorage()
    prev = app.dependency_overrides.get(get_storage_backend)
    app.dependency_overrides[get_storage_backend] = lambda: backend
    yield backend
    if prev is None:
        app.dependency_overrides.pop(get_storage_backend, None)
    else:
        app.dependency_overrides[get_storage_backend] = prev


class TestExcluirCliente:
    """`DELETE /api/clientes/{id}` — hard delete, admin/owner only."""

    def test_member_gets_strict_403(self, member_client, fake_storage):
        """Strict `== 403`, mirroring the file header's `== 401` rule for
        the SAME false-green reason — a permissive assertion would pass on
        a route that silently no-ops instead of actually gating."""
        a1 = str(uuid4())
        get_clientes_client().set_table_data("clientes", [_cliente(a1, "Ana")])
        resp = member_client.delete(f"/api/clientes/{a1}", headers=_auth())
        assert resp.status_code == 403, resp.text
        # Untouched — the gate fired before any mutation.
        assert get_clientes_client().table("clientes").select("*").execute().data

    def test_a_jwt_claiming_admin_does_not_bypass_the_gate(self):
        """Mirrors `TestPatchAdminConfirmation`'s identical spoof case:
        the TRUSTED `noctus_users` row says `member`; a caller-rewritten
        `user_metadata.org_role=admin` must still 403."""
        mock_sb = _role_client(org_role="member", jwt_claim="admin")
        with (
            patch("noctusai_seed.database.DatabaseModule.get_client", return_value=mock_sb),
            patch("noctusai_seed.database.DatabaseModule.get_core_client", return_value=mock_sb),
            patch("noctusai_seed.database.DatabaseModule.get_admin_client", return_value=mock_sb),
        ):
            from app.main import app

            bind_consent_module_to_mock(mock_sb)
            spoofed_client = TestClient(app, raise_server_exceptions=True)
            a1 = str(uuid4())
            get_clientes_client().set_table_data("clientes", [_cliente(a1, "Ana")])
            resp = spoofed_client.delete(f"/api/clientes/{a1}", headers=_auth())
            assert resp.status_code == 403, resp.text
            app.dependency_overrides.clear()

    def test_admin_deleting_an_unknown_cliente_is_strictly_404(
        self, admin_client, fake_storage
    ):
        resp = admin_client.delete(f"/api/clientes/{uuid4()}", headers=_auth())
        assert resp.status_code == 404, resp.text

    def test_admin_deleting_the_survivor_of_a_merge_is_409(
        self, admin_client, fake_storage
    ):
        """`cliente_merges.cliente_id_sobrevivente` has NO `ON DELETE`
        (migration 048) — this must surface as a clear pt-BR 409, and the
        cliente row must survive the attempt untouched."""
        a1 = str(uuid4())
        get_clientes_client().set_table_data("clientes", [_cliente(a1, "Ana")])
        get_clientes_client().set_table_data(
            "cliente_merges", [_merge_row(str(uuid4()), a1)]
        )
        resp = admin_client.delete(f"/api/clientes/{a1}", headers=_auth())
        assert resp.status_code == 409, resp.text
        assert "fusão" in resp.json()["error"]["message"]
        assert get_clientes_client().table("clientes").select("*").execute().data

    def test_admin_deletes_cliente_and_its_atendimentos_and_documents(
        self, admin_client, fake_storage
    ):
        """The happy path — the funil-orphan guard (atendimentos explicitly
        removed, never left `cliente_id=NULL`) AND the storage cleanup
        (each `cliente_documentos.storage_path` actually deleted from the
        bucket), in one call."""
        a1 = str(uuid4())
        d1, d2 = str(uuid4()), str(uuid4())
        at1, at2 = str(uuid4()), str(uuid4())
        get_clientes_client().set_table_data("clientes", [_cliente(a1, "Ana")])
        get_clientes_client().set_table_data(
            "cliente_documentos",
            [_documento(d1, a1, storage_path="p1.pdf"), _documento(d2, a1, storage_path="p2.pdf")],
        )
        get_clientes_client().set_table_data(
            "atendimentos", [_atendimento(at1, a1), _atendimento(at2, a1)]
        )
        get_clientes_client().set_table_data("cliente_merges", [])

        resp = admin_client.delete(f"/api/clientes/{a1}", headers=_auth())
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["deleted"] is True
        assert body["atendimentos_removidos"] == 2
        assert body["documentos_removidos"] == 2
        assert body["origens_bloqueadas"] == 0  # this cliente has no touches
        # `FakeStorageBackend.delete` on a never-`put` key returns `False`
        # (no matching object), never raises — that is NOT a failure (the
        # goal state, "no file at this path", already holds), so it must
        # not appear here.
        assert body["storage_falhas"] == []

        assert get_clientes_client().table("clientes").select("*").execute().data == []
        assert get_clientes_client().table("atendimentos").select("*").execute().data == []

    @pytest.mark.parametrize("tabela", ["processo_documentos", "pre_venda_documentos"])
    def test_a_file_a_sale_still_shows_is_not_erased_with_the_person(
        self, admin_client, raising_storage, tabela
    ):
        """Migration 438: the person's box row and the sale's receipt name ONE storage object. The person goes, the
        sale's file stays; `raising_storage` reports every delete that was tried, so only `so_dela.pdf` was."""
        a1, d1, d2 = str(uuid4()), str(uuid4()), str(uuid4())
        c = get_clientes_client()
        c.set_table_data("clientes", [_cliente(a1, "Ana")])
        c.set_table_data("cliente_documentos", [
            _documento(d1, a1, storage_path="da_venda.pdf"), _documento(d2, a1, storage_path="so_dela.pdf"),
        ])
        c.set_table_data("atendimentos", [])
        c.set_table_data("cliente_merges", [])
        c.set_table_data(tabela, [{
            "documento_id": str(uuid4()), "org_id": ORG_ID, "estado": "confirmado", "storage_key": "da_venda.pdf",
            "caixa": "pessoa", "caixa_documento_id": d1,
        }])

        resp = admin_client.delete(f"/api/clientes/{a1}", headers=_auth())
        assert resp.status_code == 200, resp.text
        assert resp.json()["storage_falhas"] == ["so_dela.pdf"]

    def test_delete_tombstones_each_source_and_reports_the_count(
        self, admin_client, fake_storage
    ):
        """Leads are kept; each touched source is tombstoned (with the acting
        user) so the 6-hourly backfill cannot recreate the person."""
        a1 = str(uuid4())
        c = get_clientes_client()
        c.set_table_data("clientes", [_cliente(a1, "Ana")])
        c.set_table_data("atendimentos", [])
        c.set_table_data("cliente_merges", [])
        c.set_table_data("cliente_documentos", [])
        c.set_table_data("cliente_origens_excluidas", [])
        c.set_table_data(
            "cliente_touches",
            [
                {"id": str(uuid4()), "cliente_id": a1, "org_id": ORG_ID,
                 "origem_tabela": "leads", "origem_id": "L1",
                 "ocorreu_em": "2026-01-01"},
                {"id": str(uuid4()), "cliente_id": a1, "org_id": ORG_ID,
                 "origem_tabela": "meta_ads_leads", "origem_id": "M1",
                 "ocorreu_em": "2026-01-02"},
            ],
        )

        resp = admin_client.delete(f"/api/clientes/{a1}", headers=_auth())
        assert resp.status_code == 200, resp.text
        assert resp.json()["origens_bloqueadas"] == 2
        rows = c.table("cliente_origens_excluidas").select("*").execute().data
        assert {(r["origem_tabela"], r["origem_id"]) for r in rows} == {
            ("leads", "L1"), ("meta_ads_leads", "M1"),
        }
        assert all(r["cliente_id"] == a1 and r["cliente_nome"] == "Ana" for r in rows)
        assert all(r["excluido_por"] for r in rows)

    def test_a_storage_delete_failure_is_reported_not_swallowed(
        self, admin_client, raising_storage
    ):
        """The cliente row is ALREADY gone by the time storage is touched
        (see `clientes_service.excluir_cliente`'s ordering) — a storage
        outage must still surface, never a silently-clean 200."""
        a1 = str(uuid4())
        d1 = str(uuid4())
        get_clientes_client().set_table_data("clientes", [_cliente(a1, "Ana")])
        get_clientes_client().set_table_data(
            "cliente_documentos", [_documento(d1, a1, storage_path="boom.pdf")]
        )
        get_clientes_client().set_table_data("atendimentos", [])
        get_clientes_client().set_table_data("cliente_merges", [])

        resp = admin_client.delete(f"/api/clientes/{a1}", headers=_auth())
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["deleted"] is True
        assert body["storage_falhas"] == ["boom.pdf"]
        # The DB side still fully completed despite the storage failure.
        assert get_clientes_client().table("clientes").select("*").execute().data == []


def _tomb(cliente_id, origem_id, *, tabela="leads", org=None, nome="Ana", em="2026-10-01T00:00:00+00:00"):
    return {
        "id": str(uuid4()), "org_id": org or ORG_ID, "origem_tabela": tabela,
        "origem_id": origem_id, "cliente_id": cliente_id, "cliente_nome": nome,
        "excluido_por": str(uuid4()), "excluido_em": em,
    }


class TestExcluidosListEhRestaurar:
    def test_list_is_admin_only_grouped_newest_first_and_org_scoped(
        self, admin_client
    ):
        c = get_clientes_client()
        d1, d2 = str(uuid4()), str(uuid4())
        c.set_table_data("cliente_origens_excluidas", [
            _tomb(d1, "L1", em="2026-10-01T00:00:00+00:00"),
            _tomb(d1, "M1", tabela="meta_ads_leads", em="2026-10-01T00:00:00+00:00"),
            _tomb(d2, "L2", nome="Bia", em="2026-10-05T00:00:00+00:00"),
            _tomb(str(uuid4()), "L9", org=str(uuid4())),
        ])
        # Not captured by the `/{cliente_id}` route (would be 422/404).
        resp = admin_client.get("/api/clientes/excluidos", headers=_auth())
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["total"] == 2
        assert [i["cliente_id"] for i in body["items"]] == [d2, d1]
        assert body["items"][1]["origens"] == 2
        assert body["items"][0]["cliente_nome"] == "Bia"
        assert body["items"][0]["excluido_por_nome"] is None

    def test_member_gets_strict_403_on_list_and_restaurar(self, member_client):
        assert member_client.get("/api/clientes/excluidos", headers=_auth()).status_code == 403
        r = member_client.post(
            f"/api/clientes/excluidos/{uuid4()}/restaurar", headers=_auth()
        )
        assert r.status_code == 403

    def test_restaurar_rebuilds_from_the_lead_once_and_backfill_does_not_duplicate(
        self, admin_client
    ):
        from app.services import clientes_service as svc

        c = get_clientes_client()
        dead = str(uuid4())
        c.set_table_data("leads", [{
            "id": "L1", "org_id": ORG_ID, "cliente_nome": "Ana Silva",
            "contato_norm": "+5511900000001", "contato_tipo": "telefone",
            "data_entrada": "2026-01-01",
        }])
        c.set_table_data("meta_ads_leads", [])
        for t in ("clientes", "cliente_touches", "cliente_merges", "atendimentos"):
            c.set_table_data(t, [])
        c.set_table_data("cliente_origens_excluidas", [_tomb(dead, "L1")])

        resp = admin_client.post(
            f"/api/clientes/excluidos/{dead}/restaurar", headers=_auth()
        )
        assert resp.status_code == 200, resp.text
        out = resp.json()
        assert out["origens_restauradas"] == 1
        [touch] = c.table("cliente_touches").select("*").execute().data
        assert touch["origem_id"] == "L1" and touch["cliente_id"] == out["cliente_id"]
        assert c.table("cliente_origens_excluidas").select("*").execute().data == []

        again = admin_client.post(
            f"/api/clientes/excluidos/{dead}/restaurar", headers=_auth()
        )
        assert again.status_code == 404
        assert again.json()["error"]["code"] == "CLIENTE_EXCLUIDO_NAO_ENCONTRADO"

        svc.run_backfill(c, coerce_org_uuid(ORG_RAW))
        assert len(c.table("clientes").select("*").execute().data) == 1


class TestMergeSeguros:
    """Draining the unambiguous part of the queue in one press.

    351 groups at two clicks each is an afternoon nobody spends, so the queue
    was never drained. This endpoint applies exactly the groups the classifier
    calls unambiguous and touches nothing else.
    """

    def _seed(self, scoped, pares: list[tuple[str, str]]) -> None:
        clientes_rows: list[dict] = []
        touch_rows: list[dict] = []
        for i, (a_nome, b_nome) in enumerate(pares):
            key = f"+551190009{i:02d}"
            a, b = str(uuid4()), str(uuid4())
            clientes_rows += [
                _cliente(a, a_nome, incerta=True),
                _cliente(b, b_nome, incerta=True),
            ]
            touch_rows += [
                _touch(str(uuid4()), a, origem_id=f"S{i}A",
                       ocorreu_em="2026-01-01T00:00:00+00:00", chave=key),
                _touch(str(uuid4()), b, origem_id=f"S{i}B",
                       ocorreu_em="2026-01-01T00:00:00+00:00", chave=key),
            ]
        scoped.set_table_data("clientes", clientes_rows)
        scoped.set_table_data("cliente_touches", touch_rows)
        scoped.set_table_data("cliente_merges", [])
        scoped.set_table_data("cliente_revisao_rejeitadas", [])

    def test_merges_the_unambiguous_groups(self, client, scoped):
        self._seed(scoped, [("Alex Sandro", "Alex Sandro*"), ("HP Luiza", "Luiza")])

        resp = client.post("/api/clientes/revisao/merge-seguros", headers=_auth())

        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["grupos_mesclados"] == 2
        assert body["clientes_absorvidos"] == 2
        assert body["grupos_restantes"] == 0

    def test_leaves_everything_the_classifier_is_unsure_about(self, client, scoped):
        """🔴 The assertion that matters. `Fernanda`/`Lucilene Ferreira Alves`
        are two people sharing a phone; folding their records together is not
        undoable from the operator's side."""
        self._seed(
            scoped,
            [
                ("Alex Sandro", "Alex Sandro*"),          # unambiguous
                ("Fernanda", "Lucilene Ferreira Alves"),  # two people
                ("Erick", "Erik"),                        # a human decides
            ],
        )

        resp = client.post("/api/clientes/revisao/merge-seguros", headers=_auth())

        body = resp.json()
        assert body["grupos_mesclados"] == 1
        assert body["grupos_restantes"] == 2

        restantes = client.get("/api/clientes/revisao", headers=_auth()).json()
        assert restantes["total"] == 2

    def test_the_fuller_name_survives(self, client, scoped):
        """The contract's own C3 rule — the longer spelling is the one worth
        keeping, so a merge never trades a full name for an abbreviation."""
        self._seed(scoped, [("Luiza", "HP Luiza Fernandes")])

        client.post("/api/clientes/revisao/merge-seguros", headers=_auth())

        vivos = [
            c for c in scoped.table("clientes").select("*").execute().data
            if not c.get("merged_into") and not c.get("deleted_at")
        ]
        nomes = {c["nome"] for c in vivos}
        assert "HP Luiza Fernandes" in nomes

    def test_simular_counts_without_touching_anything(self, client, scoped):
        """A bulk action that will not tell you its size before you press it is
        one people are right not to press."""
        self._seed(
            scoped,
            [("Alex Sandro", "Alex Sandro*"), ("Fernanda", "Lucilene Ferreira Alves")],
        )
        antes = len(scoped.table("clientes").select("*").execute().data)

        resp = client.post(
            "/api/clientes/revisao/merge-seguros?simular=true", headers=_auth()
        )

        assert resp.json()["grupos_mesclados"] == 1
        assert resp.json()["grupos_restantes"] == 1
        assert len(scoped.table("clientes").select("*").execute().data) == antes
        assert scoped.table("cliente_merges").select("*").execute().data == []
        # And the queue is untouched.
        assert client.get("/api/clientes/revisao", headers=_auth()).json()["total"] == 2

    def test_an_empty_queue_is_not_an_error(self, client, scoped):
        self._seed(scoped, [])

        resp = client.post("/api/clientes/revisao/merge-seguros", headers=_auth())

        assert resp.status_code == 200
        assert resp.json() == {
            "grupos_mesclados": 0,
            "clientes_absorvidos": 0,
            "grupos_restantes": 0,
        }


class TestRevisao:
    def test_non_empty_against_seeded_fixture(self, client, scoped):
        """The Phase 1 checkpoint's central assertion (contract §5): a
        fresh org with real review-shaped data must NOT come back empty."""
        key, _g1, _g2 = _seed_review_group(scoped)
        resp = client.get("/api/clientes/revisao", headers=_auth())
        assert resp.status_code == 200, resp.text
        items = resp.json()["items"]
        assert items, "review queue came back empty against seeded review data"
        assert items[0]["chave_canonica"] == key
        assert items[0]["motivo"] == "C5"
        assert len(items[0]["candidatos"]) == 2

    def test_response_envelope_matches_fe_contract(self, client, scoped):
        """`products/social-wiring/frontend/src/hooks/useClientesRevisao.ts`
        `normalizeRevisaoPage` recognizes exactly TWO shapes: a paginated
        envelope `{items,total,page,pages}` (matching `PageOut` /
        `ClientesPage` / `ImovelPage`) or a bare array — NOT a
        `{groups:[...]}` envelope. A `{groups:[...]}` response silently
        fell through both branches to an empty page while HTTP 200'ing
        with real data (live incident: 350 real groups rendered as "fila
        de revisão vazia"). Pin the exact key set so this route can never
        quietly regress to a bespoke third shape."""
        _seed_review_group(scoped)
        resp = client.get("/api/clientes/revisao", headers=_auth())
        assert resp.status_code == 200, resp.text
        assert set(resp.json().keys()) == {"items", "total", "page", "pages"}

    def test_pagination_honors_page_and_page_size(self, client, scoped):
        """Independent of the envelope-shape bug: the route previously
        ignored `page`/`page_size` entirely and shipped every group (plus
        every candidate row) in one payload."""
        _seed_n_review_groups(scoped, 5)
        resp = client.get(
            "/api/clientes/revisao", params={"page": 2, "page_size": 2}, headers=_auth()
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["total"] == 5
        assert body["pages"] == 3
        assert body["page"] == 2
        assert len(body["items"]) == 2

    def test_rejected_excluded_before_pagination(self, client, scoped):
        """The subtle ordering requirement: `manter-separados` exclusion
        MUST run BEFORE pagination, not after. Build 3 groups, reject the
        FIRST, then request page 1 at page_size=2 — with filter-then-
        paginate the 2 remaining groups fill the page exactly; with
        paginate-then-filter the page would silently come back short (1
        item on a page sized for 2), hiding real remaining work instead
        of surfacing it on the next page."""
        keys = _seed_n_review_groups(scoped, 3)
        rejected_key = keys[0]

        sanity = client.get(
            "/api/clientes/revisao", params={"page": 1, "page_size": 10}, headers=_auth()
        )
        assert sanity.json()["total"] == 3

        reject_resp = client.post(
            f"/api/clientes/revisao/{rejected_key}/manter-separados", headers=_auth()
        )
        assert reject_resp.status_code == 200, reject_resp.text

        resp = client.get(
            "/api/clientes/revisao", params={"page": 1, "page_size": 2}, headers=_auth()
        )
        body = resp.json()
        assert body["total"] == 2, "rejected group must not count toward total"
        assert len(body["items"]) == 2, (
            "page came back short — filter must run before pagination, not after"
        )
        assert rejected_key not in {g["chave_canonica"] for g in body["items"]}


class TestMergeGrupo:
    def test_success_merges_and_clears_group(self, client, scoped):
        key, g1, g2 = _seed_review_group(scoped)
        resp = client.post(
            f"/api/clientes/revisao/{key}/merge",
            json={"cliente_id_sobrevivente": g1},
            headers=_auth(),
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["cliente_id"] == g1
        assert body["merged_ids"] == [g2]
        assert len(body["merge_ids"]) == 1

        # the absorbed row is gone, its touch moved
        remaining = {c["id"] for c in scoped.table("clientes").select("*").execute().data}
        assert remaining == {g1}
        touches = scoped.table("cliente_touches").select("*").execute().data
        assert all(t["cliente_id"] == g1 for t in touches)

        # the group no longer has 2+ candidates -> it must not resurface
        revisao = client.get("/api/clientes/revisao", headers=_auth()).json()["items"]
        assert key not in {g["chave_canonica"] for g in revisao}

    def test_unknown_grupo_404(self, client, scoped):
        _key, g1, _g2 = _seed_review_group(scoped)
        resp = client.post(
            "/api/clientes/revisao/+5511900000099/merge",
            json={"cliente_id_sobrevivente": g1},
            headers=_auth(),
        )
        assert resp.status_code == 404, resp.text

    def test_survivor_not_in_group_404(self, client, scoped):
        key, _g1, _g2 = _seed_review_group(scoped)
        resp = client.post(
            f"/api/clientes/revisao/{key}/merge",
            json={"cliente_id_sobrevivente": str(uuid4())},
            headers=_auth(),
        )
        assert resp.status_code == 404, resp.text

    def test_c6_three_candidates_all_fold_into_survivor(self, client, scoped):
        key = "+5511900000005"
        h1, h2, h3 = str(uuid4()), str(uuid4()), str(uuid4())
        scoped.set_table_data(
            "clientes",
            [
                _cliente(h1, "Ana", incerta=True),
                _cliente(h2, "Bob", incerta=True),
                _cliente(h3, "Carla", incerta=True),
            ],
        )
        scoped.set_table_data(
            "cliente_touches",
            [
                _touch(str(uuid4()), h1, origem_id="L9", ocorreu_em="2026-05-01T00:00:00+00:00", chave=key),
                _touch(str(uuid4()), h2, origem_id="L10", ocorreu_em="2026-05-02T00:00:00+00:00", chave=key),
                _touch(str(uuid4()), h3, origem_id="L11", ocorreu_em="2026-05-03T00:00:00+00:00", chave=key),
            ],
        )
        scoped.set_table_data("cliente_merges", [])
        scoped.set_table_data("cliente_revisao_rejeitadas", [])

        resp = client.post(
            f"/api/clientes/revisao/{key}/merge",
            json={"cliente_id_sobrevivente": h1},
            headers=_auth(),
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert set(body["merged_ids"]) == {h2, h3}
        assert len(body["merge_ids"]) == 2

        remaining = {c["id"] for c in scoped.table("clientes").select("*").execute().data}
        assert remaining == {h1}


class TestManterSeparados:
    def test_durable_across_subsequent_reads(self, client, scoped):
        key, _g1, _g2 = _seed_review_group(scoped)

        before = client.get("/api/clientes/revisao", headers=_auth()).json()["items"]
        assert key in {g["chave_canonica"] for g in before}

        resp = client.post(f"/api/clientes/revisao/{key}/manter-separados", headers=_auth())
        assert resp.status_code == 200, resp.text
        assert resp.json() == {"chave_canonica": key, "rejeitado": True}

        after = client.get("/api/clientes/revisao", headers=_auth()).json()["items"]
        assert key not in {g["chave_canonica"] for g in after}

        # a THIRD read (simulating "next page load") must still exclude it —
        # this is the durability assertion, not a per-request cache.
        again = client.get("/api/clientes/revisao", headers=_auth()).json()["items"]
        assert key not in {g["chave_canonica"] for g in again}

    def test_idempotent_double_call(self, client, scoped):
        key, _g1, _g2 = _seed_review_group(scoped)
        client.post(f"/api/clientes/revisao/{key}/manter-separados", headers=_auth())
        resp = client.post(f"/api/clientes/revisao/{key}/manter-separados", headers=_auth())
        assert resp.status_code == 200, resp.text
        rows = scoped.table("cliente_revisao_rejeitadas").select("*").execute().data
        assert len([r for r in rows if r["chave_canonica"] == key]) == 1

    def test_unknown_grupo_404(self, client, scoped):
        _seed_review_group(scoped)
        resp = client.post(
            "/api/clientes/revisao/+5511900000099/manter-separados", headers=_auth()
        )
        assert resp.status_code == 404, resp.text


# ─── undo ──────────────────────────────────────────────────────────────


class TestDesfazer:
    def test_merge_then_undo_round_trip_through_api(self, client, scoped):
        key, g1, _g2 = _seed_review_group(scoped)
        merge_resp = client.post(
            f"/api/clientes/revisao/{key}/merge",
            json={"cliente_id_sobrevivente": g1},
            headers=_auth(),
        )
        merge_id = merge_resp.json()["merge_ids"][0]

        undo_resp = client.post(
            f"/api/clientes/merges/{merge_id}/desfazer", headers=_auth()
        )
        assert undo_resp.status_code == 200, undo_resp.text
        new_id = undo_resp.json()["cliente_id"]

        clientes = {c["id"]: c for c in scoped.table("clientes").select("*").execute().data}
        assert set(clientes) == {g1, new_id}
        assert clientes[new_id]["nome"] == "Luana Batista"

        [l8_touch] = [
            t for t in scoped.table("cliente_touches").select("*").execute().data
            if t["origem_id"] == "L8"
        ]
        assert l8_touch["cliente_id"] == new_id

    def test_unknown_merge_404(self, client, scoped):
        scoped.set_table_data("cliente_merges", [])
        resp = client.post(
            f"/api/clientes/merges/{uuid4()}/desfazer", headers=_auth()
        )
        assert resp.status_code == 404, resp.text

    def test_already_undone_409(self, client, scoped):
        key, g1, _g2 = _seed_review_group(scoped)
        merge_resp = client.post(
            f"/api/clientes/revisao/{key}/merge",
            json={"cliente_id_sobrevivente": g1},
            headers=_auth(),
        )
        merge_id = merge_resp.json()["merge_ids"][0]
        client.post(f"/api/clientes/merges/{merge_id}/desfazer", headers=_auth())

        resp = client.post(f"/api/clientes/merges/{merge_id}/desfazer", headers=_auth())
        assert resp.status_code == 409, resp.text


class TestBackfillOnDemand:
    """`POST /api/clientes/backfill` — the missing operator action.

    🔴 Why it exists (prod, 2026-08-31). `atendimentos.cliente_id` was
    populated ONLY by an interval job: no trigger, no endpoint, no UI. A lead
    created by hand therefore got a funil card that `stage_gate` refused to
    move, and the operator had no way to resolve it — only to wait up to
    `clientes_backfill_interval_hours`.
    """

    def test_requires_auth(self, anon_client):
        """Strict `== 401` — a tuple would pass if the route were absent."""
        resp = anon_client.post("/api/clientes/backfill")
        assert resp.status_code == 401

    def test_runs_the_sweep_and_returns_what_it_did(self, client):
        from app.main import app
        from app.routers.clientes_router import get_backfill_runner

        calls: list = []

        def _fake_runner():
            def _run():
                calls.append(True)
                return {
                    "skipped": None,
                    "orgs": [{
                        "org_id": ORG_ID, "ok": True,
                        "clientes_created": 2, "touches_created": 3,
                        "atendimentos_repointed": 2, "atendimentos_collapsed": 0,
                        "stragglers_parked_for_review": 0,
                        "clientes_reactivated": 1,
                    }],
                }
            return _run

        app.dependency_overrides[get_backfill_runner] = _fake_runner
        try:
            resp = client.post("/api/clientes/backfill")
        finally:
            app.dependency_overrides.pop(get_backfill_runner, None)

        assert resp.status_code == 200, resp.text
        assert calls == [True]
        body = resp.json()
        assert body["skipped"] is None
        assert body["orgs"][0]["clientes_created"] == 2
        assert body["orgs"][0]["atendimentos_repointed"] == 2
        assert body["orgs"][0]["clientes_reactivated"] == 1

    def test_surfaces_lease_held_as_a_normal_outcome(self, client):
        """A second press while a sweep is in flight is not an error — it is
        the lease doing its job. It must NOT be reported as a failure."""
        from app.main import app
        from app.routers.clientes_router import get_backfill_runner

        app.dependency_overrides[get_backfill_runner] = lambda: (
            lambda: {"skipped": "lease_held", "orgs": []}
        )
        try:
            resp = client.post("/api/clientes/backfill")
        finally:
            app.dependency_overrides.pop(get_backfill_runner, None)

        assert resp.status_code == 200, resp.text
        assert resp.json() == {"skipped": "lease_held", "orgs": []}

    def test_reports_a_failed_org_rather_than_omitting_it(self, client):
        """A per-org failure returns `ok=false` with zeroed counters. Dropping
        the row would read as "nothing to do" instead of "this one broke"."""
        from app.main import app
        from app.routers.clientes_router import get_backfill_runner

        app.dependency_overrides[get_backfill_runner] = lambda: (
            lambda: {"skipped": None, "orgs": [{"org_id": ORG_ID, "ok": False}]}
        )
        try:
            resp = client.post("/api/clientes/backfill")
        finally:
            app.dependency_overrides.pop(get_backfill_runner, None)

        assert resp.status_code == 200, resp.text
        org = resp.json()["orgs"][0]
        assert org["ok"] is False
        assert org["clientes_created"] == 0

    def test_route_is_declared_before_the_cliente_id_catch_all(self, client):
        """`/backfill` is a literal 1-segment path exactly like
        `/{cliente_id}`. Declared after it, FastAPI would try to parse
        "backfill" as a UUID and 422 — the hazard the module docstring flags
        for `/revisao`. A 422 here means the ordering regressed."""
        from app.main import app
        from app.routers.clientes_router import get_backfill_runner

        app.dependency_overrides[get_backfill_runner] = lambda: (
            lambda: {"skipped": None, "orgs": []}
        )
        try:
            resp = client.post("/api/clientes/backfill")
        finally:
            app.dependency_overrides.pop(get_backfill_runner, None)
        assert resp.status_code != 422


# ─── CPF review queue + multi-deal read (2026-09-28) ──────────────────────
#
# `11144477735` / `12345678909` are the standard publicly-known CPF-DV test
# numbers — synthetic, check-digit-valid, never a real person's document.

CPF_A = "11144477735"
CPF_A_FORMATADO = "111.444.777-35"


def _cliente_cpf(id_, nome, cpf) -> dict:
    return {
        "id": id_, "org_id": ORG_ID, "nome": nome, "cpf": cpf,
        "chave_canonica": None, "chave_tipo": None,
        "identidade_incerta": False, "ativo": True,
        "primeiro_contato_em": "2026-01-01T00:00:00+00:00",
        "ultimo_contato_em": "2026-01-01T00:00:00+00:00",
        "created_at": "2026-01-01T00:00:00+00:00", "updated_at": None,
    }


def _seed_cpf_group(scoped):
    """Two `clientes` sharing a valid CPF — the card_hub axis's shared-fixture
    equivalent of `_seed_review_group`. Returns `(cpf_normalizado, a_id, b_id)`."""
    a, b = str(uuid4()), str(uuid4())
    scoped.set_table_data(
        "clientes",
        [
            _cliente_cpf(a, "Fulano Vendedor", CPF_A_FORMATADO),
            _cliente_cpf(b, "Fulano Comprador", CPF_A),
        ],
    )
    scoped.set_table_data("cliente_merges", [])
    scoped.set_table_data("cliente_revisao_rejeitadas", [])
    scoped.set_table_data("atendimentos", [])
    scoped.set_table_data("atendimento_partes", [])
    return CPF_A, a, b


class TestRevisaoCpf:
    def test_non_empty_against_seeded_fixture(self, client, scoped):
        cpf, _a, _b = _seed_cpf_group(scoped)
        resp = client.get("/api/clientes/revisao-cpf", headers=_auth())
        assert resp.status_code == 200, resp.text
        items = resp.json()["items"]
        assert items, "CPF review queue came back empty against seeded data"
        assert items[0]["chave_canonica"] == cpf
        assert items[0]["motivo"] == "CPF"
        assert len(items[0]["candidatos"]) == 2

    def test_response_envelope_matches_the_house_shape(self, client, scoped):
        _seed_cpf_group(scoped)
        resp = client.get("/api/clientes/revisao-cpf", headers=_auth())
        assert resp.status_code == 200, resp.text
        assert set(resp.json().keys()) == {"items", "total", "page", "pages"}

    def test_rejected_group_never_resurfaces(self, client, scoped):
        cpf, _a, _b = _seed_cpf_group(scoped)
        reject = client.post(
            f"/api/clientes/revisao-cpf/{cpf}/manter-separados", headers=_auth()
        )
        assert reject.status_code == 200, reject.text
        assert reject.json() == {"cpf_normalizado": cpf, "rejeitado": True}

        resp = client.get("/api/clientes/revisao-cpf", headers=_auth())
        assert resp.json()["items"] == []

    def test_unknown_grupo_manter_separados_404(self, client, scoped):
        _seed_cpf_group(scoped)
        resp = client.post(
            "/api/clientes/revisao-cpf/00000000000/manter-separados", headers=_auth()
        )
        assert resp.status_code == 404, resp.text


class TestMergeGrupoCpf:
    def test_success_merges_and_clears_group(self, client, scoped):
        cpf, a, b = _seed_cpf_group(scoped)
        resp = client.post(
            f"/api/clientes/revisao-cpf/{cpf}/merge",
            json={"cliente_id_sobrevivente": a},
            headers=_auth(),
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["cliente_id"] == a
        assert body["merged_ids"] == [b]
        assert len(body["merge_ids"]) == 1

        remaining = {c["id"] for c in scoped.table("clientes").select("*").execute().data}
        assert remaining == {a}

        revisao = client.get("/api/clientes/revisao-cpf", headers=_auth()).json()["items"]
        assert cpf not in {g["chave_canonica"] for g in revisao}

    def test_unknown_grupo_404(self, client, scoped):
        _cpf, a, _b = _seed_cpf_group(scoped)
        resp = client.post(
            "/api/clientes/revisao-cpf/00000000000/merge",
            json={"cliente_id_sobrevivente": a},
            headers=_auth(),
        )
        assert resp.status_code == 404, resp.text

    def test_survivor_not_in_group_404(self, client, scoped):
        cpf, _a, _b = _seed_cpf_group(scoped)
        resp = client.post(
            f"/api/clientes/revisao-cpf/{cpf}/merge",
            json={"cliente_id_sobrevivente": str(uuid4())},
            headers=_auth(),
        )
        assert resp.status_code == 404, resp.text


class TestNegociacoesRoute:
    """`GET /{cliente_id}/negociacoes` — the multi-deal read (contract §2/§3),
    exercised through the chained-deal shape from the owner's own prod
    evidence (2026-09-28): the SELLER of card A is the SAME real person as
    the BUYER of card B, each card having minted its own `clientes` row that
    now carries the identical CPF."""

    def _seed_chained_deal(self, scoped):
        seller_id, buyer_id, outro_id = str(uuid4()), str(uuid4()), str(uuid4())
        atendimento_a, atendimento_b = str(uuid4()), str(uuid4())
        scoped.set_table_data(
            "clientes",
            [
                _cliente_cpf(seller_id, "Fulano Vendedor (card A)", CPF_A_FORMATADO),
                _cliente_cpf(buyer_id, "Fulano Comprador (card B)", CPF_A),
                _cliente_cpf(outro_id, "Outro Comprador (card A)", None),
            ],
        )
        scoped.set_table_data(
            "atendimentos",
            [
                {
                    "id": atendimento_a, "org_id": ORG_ID, "cliente_id": outro_id,
                    "titulo": "Card A", "status": "aberta", "etapa_id": None,
                },
                {
                    "id": atendimento_b, "org_id": ORG_ID, "cliente_id": buyer_id,
                    "titulo": "Card B", "status": "aberta", "etapa_id": None,
                },
            ],
        )
        scoped.set_table_data(
            "atendimento_partes",
            [
                {
                    "id": str(uuid4()), "org_id": ORG_ID, "atendimento_id": atendimento_a,
                    "cliente_id": seller_id, "lado": "vendedor", "papel": "proprietario",
                    "ordem": 0,
                },
            ],
        )
        scoped.set_table_data(
            "atendimento_negociacao",
            [
                {"atendimento_id": atendimento_a, "org_id": ORG_ID, "imovel_codigo": "IMV-A"},
                {"atendimento_id": atendimento_b, "org_id": ORG_ID, "imovel_codigo": "IMV-B"},
            ],
        )
        scoped.set_table_data("cliente_merges", [])
        scoped.set_table_data("cliente_revisao_rejeitadas", [])
        return seller_id, buyer_id, outro_id, atendimento_a, atendimento_b

    def test_candidate_is_flagged_before_confirm(self, client, scoped):
        seller_id, buyer_id, _outro, _a, _b = self._seed_chained_deal(scoped)

        resp = client.get(f"/api/clientes/{seller_id}/negociacoes", headers=_auth())
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["cliente_id"] == seller_id
        assert body["total_negociacoes"] == 1
        [group] = body["candidatos_pendentes"]
        assert group["cpf_normalizado"] == CPF_A
        assert {c["id"] for c in group["candidatos"]} == {seller_id, buyer_id}

    def test_after_confirm_one_person_shows_both_deals_with_correct_lado_papel(
        self, client, scoped
    ):
        seller_id, buyer_id, _outro, atendimento_a, atendimento_b = self._seed_chained_deal(
            scoped
        )

        merge = client.post(
            f"/api/clientes/revisao-cpf/{CPF_A}/merge",
            json={"cliente_id_sobrevivente": seller_id},
            headers=_auth(),
        )
        assert merge.status_code == 200, merge.text

        resp = client.get(f"/api/clientes/{seller_id}/negociacoes", headers=_auth())
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["total_negociacoes"] == 2
        assert body["candidatos_pendentes"] == []

        by_atendimento = {n["atendimento_id"]: n for n in body["negociacoes"]}
        assert set(by_atendimento) == {atendimento_a, atendimento_b}
        assert by_atendimento[atendimento_a]["lado"] == "vendedor"
        assert by_atendimento[atendimento_a]["papel"] == "proprietario"
        assert by_atendimento[atendimento_a]["imovel_codigo"] == "IMV-A"
        assert by_atendimento[atendimento_b]["lado"] == "comprador"
        assert by_atendimento[atendimento_b]["papel"] == "titular"
        assert by_atendimento[atendimento_b]["imovel_codigo"] == "IMV-B"

    def test_404_unknown_cliente(self, client, scoped):
        resp = client.get(f"/api/clientes/{uuid4()}/negociacoes", headers=_auth())
        assert resp.status_code == 404, resp.text


# ─── likely duplicates + the person's history card (2026-12-16) ──────────


class TestDuplicadosCandidatos:
    def test_same_cpf_and_same_name_plus_contact_are_grouped_masked(self, client, scoped):
        _cpf, a, b = _seed_cpf_group(scoped)
        c, d, e = str(uuid4()), str(uuid4()), str(uuid4())
        rows = scoped.table("clientes").select("*").execute().data
        scoped.set_table_data("clientes", rows + [
            {**_cliente(c, "Joana  Exemplo"), "email": "joana@exemplo.test"},
            {**_cliente(d, "joana exemplo"), "email": "JOANA@exemplo.test"},
            {**_cliente(e, "Joana Exemplo"), "email": "outra@exemplo.test"},
        ])
        resp = client.get("/api/clientes/duplicados-candidatos", headers=_auth())
        assert resp.status_code == 200, resp.text
        grupos = resp.json()["grupos"]
        por_motivo = {g["motivo"]: g for g in grupos}
        assert {x["id"] for x in por_motivo["CPF"]["candidatos"]} == {a, b}
        assert {x["id"] for x in por_motivo["NOME_E_CONTATO"]["candidatos"]} == {c, d}
        assert por_motivo["NOME_E_CONTATO"]["contato_mascarado"] == "j***@exemplo.test"
        assert CPF_A not in resp.text and "joana@exemplo.test" not in resp.text

    def test_nothing_is_merged(self, client, scoped):
        _seed_cpf_group(scoped)
        client.get("/api/clientes/duplicados-candidatos", headers=_auth())
        assert scoped.table("cliente_merges").select("*").execute().data == []


class TestHistorico:
    def test_returns_the_card_for_a_person_of_the_org(self, client, scoped):
        from app.modules.leads.services.pessoa_historico import FakeFontesHistorico
        from app.main import app
        from app.routers.clientes_router import get_pessoa_historico_fontes

        pid = str(uuid4())
        scoped.set_table_data("clientes", [_cliente(pid, "Pessoa Teste")])
        fontes = FakeFontesHistorico(leads_rows=[{"id": "L1", "org_id": ORG_ID, "cliente_id": pid, "funil": "comprar:visita",
                                                  "data_entrada": "2026-02-01"}])
        app.dependency_overrides[get_pessoa_historico_fontes] = lambda: fontes
        try:
            resp = client.get(f"/api/clientes/{pid}/historico", headers=_auth())
        finally:
            app.dependency_overrides.pop(get_pessoa_historico_fontes, None)
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert [(l["intencao"], l["estagio"]) for l in body["leads"]] == [("comprar", "visita")]
        assert body["negociacoes"] == [] and body["atendimentos"] == []

    def test_unknown_person_is_404(self, client, scoped):
        scoped.set_table_data("clientes", [])
        assert client.get(f"/api/clientes/{uuid4()}/historico", headers=_auth()).status_code == 404
