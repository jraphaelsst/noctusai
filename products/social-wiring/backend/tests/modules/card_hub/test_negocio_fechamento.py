"""Deal closing, sinal payment confirmation/estorno and distrato — the HTTP + service layers.

THE CLAIMS WORTH DEFENDING
--------------------------
1. **The SQL decides, the service only asks.** Closing, the distrato's money and every refusal live in the migration's
   functions (proven on a real Postgres by `test_negocio_fechamento_migration.py`). Here: each route calls the right
   function with the right named arguments, the actor is the logged-in user, and the answer is the deal's state.
2. **Every refusal is named, in pt-BR.** A wrong input is a 400 naming the field before any write; each refusal the
   SQL raises (`negocio:<codigo>`) becomes a 400/404/409 with its own message — never a 500.
3. **A sinal parcela with a payment fact cannot vanish** (409) — the confirmation would point at nothing.
4. **The metrics read** returns closures and distratos of a period, split, with totals by deal.
5. **Auth is strict** — every route answers exactly 401 without a token.

The mock cannot run SQL, so the functions are SCRIPTED per test (`_scripted`): the payload the real function returns,
or the APIError it raises. All data is synthetic.
"""
from __future__ import annotations

from types import SimpleNamespace
from uuid import uuid4

import pytest
from postgrest.exceptions import APIError

from app.modules.card_hub import negocio_fechamento_service as svc
from tests.modules.card_hub.conftest import ORG_ID
from tests.modules.card_hub.test_negociacao_termos import _auth, _seed

def _estado(aid: str, **over) -> dict:
    base = {
        "atendimento_id": aid, "contrato_assinado": None, "sinais": [], "sinais_total": 1, "sinais_confirmados": 0,
        "sinal_valor_confirmado": 0, "condicoes_atendidas": False, "fechado": False, "fechado_em": None, "distrato": None,
        "distrato_previa": {"comprador": {"sinal_valor": 0, "sinal_retido": True, "multa_valor": 0},
                            "vendedor": {"sinal_valor": 0, "sinal_retido": False, "multa_valor": 0}},
    }
    base.update(over)
    return base


def _scripted(mock, respostas: dict):
    """Route `rpc(<negocio function>)` on THIS test double to a scripted payload (or exception); keep the rest."""
    original = mock.rpc

    def rpc(name, params=None):
        if name in respostas:
            mock.rpc_calls.append((name, dict(params or {})))
            resp = respostas[name]

            class _R:
                def execute(self_inner):
                    if isinstance(resp, Exception):
                        raise resp
                    return SimpleNamespace(data=resp, count=None)

            return _R()
        return original(name, params)

    mock.rpc = rpc
    return mock


def _erro_sql(codigo: str) -> APIError:
    return APIError({"code": "P0001", "message": f"negocio:{codigo}", "details": None, "hint": None})


def _chamadas(mock, nome):
    return [p for n, p in mock.rpc_calls if n == nome]


def _erro(r) -> dict:
    return r.json()["error"]


# ─── GET estado ───────────────────────────────────────────────────────────


def test_get_returns_the_derived_state(client, scoped):
    cid, aid = _seed(scoped)
    _scripted(scoped, {svc.RPC_ESTADO: _estado(aid, fechado=True)})
    r = client.get(f"/api/clientes/{cid}/negocio", headers=_auth())
    assert r.status_code == 200, r.text
    assert r.json()["fechado"] is True
    assert _chamadas(scoped, svc.RPC_ESTADO) == [{"p_org": ORG_ID, "p_atendimento": aid}]


# ─── confirmar sinal ──────────────────────────────────────────────────────


def test_confirm_calls_the_function_with_named_arguments(client, scoped):
    cid, aid = _seed(scoped)
    pid, doc = str(uuid4()), str(uuid4())
    _scripted(scoped, {svc.RPC_CONFIRMAR: _estado(aid, sinais_confirmados=1)})
    r = client.post(f"/api/clientes/{cid}/negocio/sinal-confirmacoes", headers=_auth(),
                    json={"parcela_id": pid, "valor": "10000.50", "pago_em": "2026-12-01", "comprovante_documento_id": doc})
    assert r.status_code == 201, r.text
    assert r.json()["sinais_confirmados"] == 1
    (p,) = _chamadas(scoped, svc.RPC_CONFIRMAR)
    assert p["p_org"] == ORG_ID and p["p_atendimento"] == aid and p["p_parcela"] == pid
    assert p["p_valor"] == "10000.50" and p["p_pago_em"] == "2026-12-01" and p["p_comprovante"] == doc
    assert p["p_por"]  # the logged-in user, never the body


def test_confirm_defaults_amount_and_date_to_the_sql(client, scoped):
    cid, aid = _seed(scoped)
    _scripted(scoped, {svc.RPC_CONFIRMAR: _estado(aid)})
    r = client.post(f"/api/clientes/{cid}/negocio/sinal-confirmacoes", headers=_auth(), json={"parcela_id": str(uuid4())})
    assert r.status_code == 201, r.text
    (p,) = _chamadas(scoped, svc.RPC_CONFIRMAR)
    assert p["p_valor"] is None and p["p_pago_em"] is None and p["p_comprovante"] is None


@pytest.mark.parametrize("body,campo", [
    ({"valor": "0"}, "valor"),
    ({"valor": "-5"}, "valor"),
    ({"pago_em": "2999-01-01"}, "pago_em"),
])
def test_confirm_refuses_wrong_input_before_any_write(client, scoped, body, campo):
    cid, aid = _seed(scoped)
    _scripted(scoped, {svc.RPC_CONFIRMAR: _estado(aid)})
    r = client.post(f"/api/clientes/{cid}/negocio/sinal-confirmacoes", headers=_auth(),
                    json={"parcela_id": str(uuid4()), **body})
    assert r.status_code == 400, r.text
    assert _erro(r)["details"]["field"] == campo
    assert _chamadas(scoped, svc.RPC_CONFIRMAR) == []


@pytest.mark.parametrize("codigo,status,campo", [
    ("parcela_nao_e_sinal", 400, "parcela_id"),
    ("valor_invalido", 400, "valor"),
    ("comprovante_inexistente", 400, "comprovante_documento_id"),
    ("parcela_inexistente", 404, None),
    ("sinal_ja_confirmado", 409, None),
    ("distratado", 409, None),
])
def test_confirm_maps_each_sql_refusal(client, scoped, codigo, status, campo):
    cid, _aid = _seed(scoped)
    _scripted(scoped, {svc.RPC_CONFIRMAR: _erro_sql(codigo)})
    r = client.post(f"/api/clientes/{cid}/negocio/sinal-confirmacoes", headers=_auth(), json={"parcela_id": str(uuid4())})
    assert r.status_code == status, r.text
    erro = _erro(r)
    assert svc.MENSAGENS[codigo][1] in erro["message"]
    if campo:
        assert erro["details"]["field"] == campo


def test_an_unknown_database_error_is_not_swallowed(scoped):
    cid, _aid = _seed(scoped)
    _scripted(scoped, {svc.RPC_CONFIRMAR: APIError({"code": "57014", "message": "canceling statement", "details": None,
                                                    "hint": None})})
    with pytest.raises(APIError):
        svc.confirmar_sinal(scoped, ORG_ID, cid, parcela_id=uuid4(), valor=None, pago_em=None,
                            comprovante_documento_id=None, usuario_id=None)


# ─── estorno ──────────────────────────────────────────────────────────────


def test_estorno_names_the_confirmation_and_the_reason(client, scoped):
    cid, aid = _seed(scoped)
    evento = str(uuid4())
    _scripted(scoped, {svc.RPC_ESTORNAR: _estado(aid)})
    r = client.post(f"/api/clientes/{cid}/negocio/sinal-confirmacoes/{evento}/estorno", headers=_auth(),
                    json={"motivo": "  PIX devolvido pelo banco  "})
    assert r.status_code == 201, r.text
    (p,) = _chamadas(scoped, svc.RPC_ESTORNAR)
    assert p["p_evento"] == evento and p["p_motivo"] == "PIX devolvido pelo banco" and p["p_atendimento"] == aid


def test_estorno_without_a_reason_is_a_named_400(client, scoped):
    cid, aid = _seed(scoped)
    _scripted(scoped, {svc.RPC_ESTORNAR: _estado(aid)})
    r = client.post(f"/api/clientes/{cid}/negocio/sinal-confirmacoes/{uuid4()}/estorno", headers=_auth(),
                    json={"motivo": "   "})
    assert r.status_code == 400 and _erro(r)["details"]["field"] == "motivo"
    assert _chamadas(scoped, svc.RPC_ESTORNAR) == []


@pytest.mark.parametrize("codigo,status", [("confirmacao_inexistente", 404), ("ja_estornado", 409), ("distratado", 409)])
def test_estorno_maps_each_sql_refusal(client, scoped, codigo, status):
    cid, _aid = _seed(scoped)
    _scripted(scoped, {svc.RPC_ESTORNAR: _erro_sql(codigo)})
    r = client.post(f"/api/clientes/{cid}/negocio/sinal-confirmacoes/{uuid4()}/estorno", headers=_auth(),
                    json={"motivo": "erro de lançamento"})
    assert r.status_code == status, r.text


# ─── distrato ─────────────────────────────────────────────────────────────


def test_distrato_sends_only_who_gave_up_never_the_money(client, scoped):
    cid, aid = _seed(scoped)
    _scripted(scoped, {svc.RPC_DISTRATAR: _estado(aid, distrato={"parte_desistente": "vendedor", "multa_valor": 10000})})
    # the money is not an input: a body carrying it is refused outright
    r = client.post(f"/api/clientes/{cid}/negocio/distrato", headers=_auth(),
                    json={"parte_desistente": "vendedor", "multa_valor": 1})
    assert r.status_code == 422 and _chamadas(scoped, svc.RPC_DISTRATAR) == []
    r = client.post(f"/api/clientes/{cid}/negocio/distrato", headers=_auth(),
                    json={"parte_desistente": "vendedor", "motivo": "recebeu oferta maior"})
    assert r.status_code == 201, r.text
    (p,) = _chamadas(scoped, svc.RPC_DISTRATAR)
    assert set(p) == {"p_org", "p_atendimento", "p_parte", "p_motivo", "p_por"}
    assert p["p_parte"] == "vendedor" and p["p_motivo"] == "recebeu oferta maior"


def test_distrato_refuses_an_unknown_side_by_name(client, scoped):
    cid, aid = _seed(scoped)
    _scripted(scoped, {svc.RPC_DISTRATAR: _estado(aid)})
    r = client.post(f"/api/clientes/{cid}/negocio/distrato", headers=_auth(), json={"parte_desistente": "corretor"})
    assert r.status_code == 400 and _erro(r)["details"]["field"] == "parte_desistente"
    assert _chamadas(scoped, svc.RPC_DISTRATAR) == []


@pytest.mark.parametrize("codigo,status", [("nao_fechado", 409), ("distratado", 409), ("parte_invalida", 400)])
def test_distrato_maps_each_sql_refusal(client, scoped, codigo, status):
    cid, _aid = _seed(scoped)
    _scripted(scoped, {svc.RPC_DISTRATAR: _erro_sql(codigo)})
    r = client.post(f"/api/clientes/{cid}/negocio/distrato", headers=_auth(), json={"parte_desistente": "comprador"})
    assert r.status_code == status, r.text


# ─── the sinal parcela outlives nothing ───────────────────────────────────


def test_a_parcela_with_a_payment_fact_cannot_be_removed(client, scoped):
    pid = str(uuid4())
    cid, aid = _seed(scoped)
    scoped.set_table_data("atendimento_negociacao_parcelas", [{
        "id": pid, "org_id": ORG_ID, "atendimento_id": aid, "tipo": "sinal", "valor": "10000", "ordem": 0}])
    scoped.set_table_data(svc.TABLE_EVENTOS, [{
        "id": str(uuid4()), "org_id": ORG_ID, "atendimento_id": aid, "tipo": "sinal_pagamento_confirmado",
        "parcela_id": pid, "valor": "10000"}])
    r = client.delete(f"/api/clientes/{cid}/negociacao/parcelas/{pid}", headers=_auth())
    assert r.status_code == 409, r.text
    assert "pagamento" in _erro(r)["message"]


# ─── the metrics read ─────────────────────────────────────────────────────


def _linha(evento, aid, **over):
    base = {"evento": evento, "evento_id": str(uuid4()), "ocorrido_em": "2026-12-02T10:00:00+00:00", "atendimento_id": aid,
            "cliente_id": str(uuid4()), "proposta_id": None, "corretor_ids": [], "valor": 500000, "fechado_atual": True,
            "parte_desistente": None, "sinal_valor": None, "sinal_retido": None, "multa_valor": None}
    base.update(over)
    return base


def test_metrics_split_closures_and_distratos_with_totals_per_deal(client, scoped):
    a1, a2 = str(uuid4()), str(uuid4())
    linhas = [
        _linha("fechamento", a1, valor=300000, fechado_atual=False),
        _linha("fechamento", a2, valor=500000, fechado_atual=True),
        _linha("fechamento", a1, valor=310000, fechado_atual=False),  # reverted then closed again, then distratado
        _linha("distrato", a1, parte_desistente="comprador", sinal_valor=9000, sinal_retido=True, multa_valor=0,
               fechado_atual=False),
    ]
    _scripted(scoped, {svc.RPC_FECHAMENTOS: linhas})
    r = client.get("/api/metricas/negocios?de=2026-12-01&ate=2026-12-31", headers=_auth())
    assert r.status_code == 200, r.text
    body = r.json()
    assert len(body["fechamentos"]) == 3 and len(body["distratos"]) == 1
    assert body["totais"] == {"negocios_fechados": 2, "fechados_atualmente": 1, "distratos": 1, "valor_fechado": 810000}
    (p,) = _chamadas(scoped, svc.RPC_FECHAMENTOS)
    assert p == {"p_org": ORG_ID, "p_de": "2026-12-01", "p_ate": "2026-12-31"}


def test_metrics_refuse_an_inverted_period(client, scoped):
    _scripted(scoped, {svc.RPC_FECHAMENTOS: []})
    r = client.get("/api/metricas/negocios?de=2026-12-31&ate=2026-12-01", headers=_auth())
    assert r.status_code == 400 and _erro(r)["details"]["field"] == "ate"


# ─── auth: strict 401 on every route ──────────────────────────────────────

_CID, _EID = str(uuid4()), str(uuid4())
_ROTAS = (
    ("get", f"/api/clientes/{_CID}/negocio"),
    ("post", f"/api/clientes/{_CID}/negocio/sinal-confirmacoes"),
    ("post", f"/api/clientes/{_CID}/negocio/sinal-confirmacoes/{_EID}/estorno"),
    ("post", f"/api/clientes/{_CID}/negocio/distrato"),
    ("get", "/api/metricas/negocios"),
)


@pytest.mark.parametrize("method,path", _ROTAS)
def test_every_route_requires_auth(anon_client, method, path):
    kwargs = {"json": {}} if method == "post" else {}
    assert getattr(anon_client, method)(path, **kwargs).status_code == 401


def test_the_routes_are_mounted():
    from app.modules.card_hub import register

    mounted = {(m.lower(), r.path) for router in register().routers for r in router.routes for m in getattr(r, "methods", set())}
    for method, path in (
        ("get", "/api/clientes/{cliente_id}/negocio"),
        ("post", "/api/clientes/{cliente_id}/negocio/sinal-confirmacoes"),
        ("post", "/api/clientes/{cliente_id}/negocio/sinal-confirmacoes/{evento_id}/estorno"),
        ("post", "/api/clientes/{cliente_id}/negocio/distrato"),
        ("get", "/api/metricas/negocios"),
    ):
        assert (method, path) in mounted, (method, path)
