"""The rest of the assistant leads door (`/api/assistant/leads`): row edit, the filter options, the canais / atendentes admin with their
aliases, who may use the door, and the honest state of the two delivery channels. Same two layers as `test_relatorios_router.py`:
the auth boundary on the REAL app (strict ``== 401``), the behaviour on a mini app with the two-hop door replaced by a fixed ``Caller``.
"""
from __future__ import annotations

import re
from types import SimpleNamespace
from uuid import UUID

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from noctusai_lib.primitives.exceptions import AppException, app_exception_handler, http_exception_handler
from noctusai_lib.testing import MockSupabaseClient

from app.modules.leads.deps import get_leads_client
from app.modules.leads.relatorios import cadastros_router, entrega
from app.modules.leads.relatorios import router as rel
from app.modules.leads.routers.leads import get_person_layer_sweep
from app.modules.leads.services import dimensions_service
from app.modules.pre_venda.deps import ESCREVER, LER, guarda_hop1
from app.modules.pre_venda.domain import Caller
from app.modules.processos.avisos import DryRunStaffLineSender, FakeStaffLineSender

ORG = "00000000-0000-4000-8000-0000000000a1"
OUTRA_ORG = "00000000-0000-4000-8000-0000000000a2"
ID = "00000000-0000-4000-8000-0000000000c1"
BASE = "/api/assistant/leads"

_ROTAS = [
    ("PATCH", f"{BASE}/{ID}"),
    ("GET", f"{BASE}/opcoes"),
    ("GET", f"{BASE}/canais"),
    ("POST", f"{BASE}/canais"),
    ("PATCH", f"{BASE}/canais/{ID}"),
    ("POST", f"{BASE}/canais/apelidos"),
    ("DELETE", f"{BASE}/canais/apelidos/{ID}"),
    ("GET", f"{BASE}/atendentes"),
    ("POST", f"{BASE}/atendentes"),
    ("PATCH", f"{BASE}/atendentes/{ID}"),
    ("POST", f"{BASE}/atendentes/apelidos"),
    ("DELETE", f"{BASE}/atendentes/apelidos/{ID}"),
]


@pytest.mark.parametrize("metodo,caminho", _ROTAS)
def test_every_route_refuses_the_unauthenticated_with_401(http_client, metodo, caminho):
    resp = http_client.request(metodo, caminho, json={} if metodo in ("POST", "PATCH") else None)
    assert resp.status_code == 401, (metodo, caminho, resp.status_code)


class _Destinatarios:
    def __init__(self, pessoas=(), implantacao=False, falha=False):
        self._r, self._falha = (list(pessoas), implantacao), falha

    def whatsapp(self, org_id):
        if self._falha:
            raise RuntimeError("down")
        return self._r


def _deps(*, sender=None, email=None, destinatarios=None):
    return entrega.EntregaDeps(
        staff_sender=sender or DryRunStaffLineSender(),
        destinatarios=destinatarios or _Destinatarios([{"user_id": ID, "telefone": "+5511900000000"}]),
        email_sender_factory=lambda: email,
    )


def _app(papeis=("dono",), deps=None):
    db = MockSupabaseClient().schema("social_wiring")
    dimensions_service.ensure_default_dimensions(db, UUID(ORG))
    app = FastAPI()
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(AppException, app_exception_handler)
    app.include_router(rel.router)
    app.include_router(cadastros_router.router)
    caller = Caller(user_id="22222222-2222-4222-8222-222222222222", org_id=ORG, papeis=frozenset(papeis))
    varreduras: list[str] = []

    async def _caller():
        return caller

    async def _guard():
        return None

    app.dependency_overrides[LER] = _caller
    app.dependency_overrides[ESCREVER] = _caller
    app.dependency_overrides[guarda_hop1] = _guard
    app.dependency_overrides[get_leads_client] = lambda: db
    app.dependency_overrides[get_person_layer_sweep] = lambda: (lambda: varreduras.append("x"))
    app.dependency_overrides[rel.get_entrega] = lambda: deps or _deps()
    return SimpleNamespace(c=TestClient(app), db=db, varreduras=varreduras)


def _lead(**k):
    return {
        "id": ID, "org_id": ORG, "data_entrada": "2026-11-10", "ano": 2026, "mes": 11, "codigo_imovel": "AP001", "tipo_lead": "novo",
        "cliente_nome": "Cliente Exemplo", "contato": "11900000000", "origem_id": None, "corretor_id": None, "atendente_id": None,
        "needs_review": False, "created_at": "2026-11-10T12:00:00+00:00", "updated_at": None, "imoveis_oferecidos": [], **k,
    }


class TestQuemPodeUsar:
    """A plain member of the org has no module role: the whole door (names and phones of every lead) is the team's."""

    @pytest.mark.parametrize("metodo,caminho", [
        ("GET", BASE), ("GET", f"{BASE}/opcoes"), ("GET", f"{BASE}/relatorios"), ("GET", f"{BASE}/relatorios/{ID}"),
        ("GET", f"{BASE}/relatorios/{ID}/exportar"),
    ])
    def test_member_with_no_role_is_403_on_every_read(self, metodo, caminho):
        r = _app(papeis=()).c.request(metodo, caminho)
        assert r.status_code == 403 and r.json()["code"] == "papel_insuficiente"

    @pytest.mark.parametrize("metodo,caminho,corpo", [
        ("POST", BASE, {"data_entrada": "2026-11-10", "codigo_imovel": "AP001"}),
        ("PATCH", f"{BASE}/{ID}", {"observacoes": "x"}),
        ("POST", f"{BASE}/relatorios", {"de": "2026-11-01", "ate": "2026-11-30"}),
    ])
    def test_member_with_no_role_is_403_on_every_write(self, metodo, caminho, corpo):
        r = _app(papeis=()).c.request(metodo, caminho, json=corpo)
        assert r.status_code == 403 and r.json()["code"] == "papel_insuficiente"

    @pytest.mark.parametrize("papel", ["coordenacao", "gerencia", "admin", "dono"])
    def test_the_team_reads_the_table(self, papel):
        assert _app(papeis=(papel,)).c.get(BASE).status_code == 200

    @pytest.mark.parametrize("dim", ["canais", "atendentes"])
    def test_only_the_owner_manages_canais_and_atendentes(self, dim):
        c = _app(papeis=("gerencia",)).c
        for metodo, caminho, corpo in (
            ("GET", f"{BASE}/{dim}", None), ("POST", f"{BASE}/{dim}", {"nome": "X"}), ("PATCH", f"{BASE}/{dim}/{ID}", {"nome": "X"}),
            ("DELETE", f"{BASE}/{dim}/apelidos/{ID}", None),
        ):
            r = c.request(metodo, caminho, json=corpo)
            assert (r.status_code, r.json()["code"]) == (403, "papel_insuficiente"), (metodo, caminho)


class TestEditarLinha:
    def _com_lead(self, **k):
        m = _app()
        m.db.set_table_data("leads", [_lead(**k)])
        return m

    def test_edits_only_the_keys_sent_and_schedules_the_person_sweep(self):
        m = self._com_lead()
        canal = m.c.get(f"{BASE}/opcoes").json()["data"]["canais"][0]
        r = m.c.patch(f"{BASE}/{ID}", json={"origem_id": canal["id"], "temperatura": "quente"})
        assert r.status_code == 200, r.text
        d = r.json()["data"]
        assert d["origem"]["label"] == canal["label"] and d["temperatura"] == "quente" and d["cliente_nome"] == "Cliente Exemplo"
        assert m.varreduras == ["x"]

    def test_null_clears_a_field(self):
        assert self._com_lead(observacoes="antiga").c.patch(f"{BASE}/{ID}", json={"observacoes": None}).json()["data"]["observacoes"] is None

    def test_lead_of_another_org_is_404(self):
        r = self._com_lead(org_id=OUTRA_ORG).c.patch(f"{BASE}/{ID}", json={"observacoes": "x"})
        assert (r.status_code, r.json()["code"]) == (404, "nao_encontrado")

    def test_unknown_property_is_refused_on_its_field_and_nothing_is_written(self):
        m = self._com_lead()
        r = m.c.patch(f"{BASE}/{ID}", json={"codigo_imovel": "ZZ999", "observacoes": "mudou"})
        assert (r.status_code, r.json()["code"], r.json()["campo"]) == (422, "imovel_nao_encontrado", "codigo_imovel")
        assert not m.c.get(f"{BASE}?visao=mes&ref=2026-11-10").json()["data"][0]["observacoes"]

    @pytest.mark.parametrize("campo", ["origem_id", "atendente_id", "corretor_id"])
    def test_a_reference_that_is_not_of_the_org_is_refused_on_its_field(self, campo):
        r = self._com_lead().c.patch(f"{BASE}/{ID}", json={campo: ID})
        assert (r.status_code, r.json()["campo"]) == (422, campo)

    def test_the_date_cannot_be_cleared(self):
        r = self._com_lead().c.patch(f"{BASE}/{ID}", json={"data_entrada": None})
        assert (r.status_code, r.json()["campo"]) == (422, "data_entrada")


def test_quick_add_refuses_an_unknown_property_in_the_flat_shape():
    r = _app().c.post(BASE, json={"data_entrada": "2026-11-10", "codigo_imovel": "ZZ999"})
    assert (r.status_code, r.json()["code"], r.json()["campo"]) == (422, "imovel_nao_encontrado", "codigo_imovel")


class TestOpcoes:
    def test_every_list_of_the_filters_in_one_read(self):
        m = _app(papeis=("coordenacao",))
        d = m.c.get(f"{BASE}/opcoes").json()["data"]
        assert set(d) == {"canais", "atendentes", "corretores"}
        assert d["canais"] and set(d["canais"][0]) == {"id", "label", "ativo"}
        assert d["corretores"] and set(d["corretores"][0]) == {"id", "label", "ativo"}


@pytest.mark.parametrize("dim,raw", [("canais", "origem_raw"), ("atendentes", "atendente_raw")])
class TestCadastros:
    def _criar(self, m, dim, texto="Carro de som"):
        r = m.c.post(f"{BASE}/{dim}", json={"nome": texto})
        assert r.status_code == 201, r.text
        return r.json()["data"]

    def test_create_rename_and_switch_off(self, dim, raw):
        m = _app()
        item = self._criar(m, dim)
        assert item["nome"] == "Carro de som" and item["ativo"] is True and item["apelidos"] == []
        r = m.c.patch(f"{BASE}/{dim}/{item['id']}", json={"nome": "Som", "ativo": False})
        assert r.status_code == 200 and (r.json()["data"]["nome"], r.json()["data"]["ativo"]) == ("Som", False)

    def test_a_repeated_or_blank_name_is_refused_on_the_field(self, dim, raw):
        m = _app()
        self._criar(m, dim)
        r = m.c.post(f"{BASE}/{dim}", json={"nome": " carro DE som "})
        assert (r.status_code, r.json()["code"], r.json()["campo"]) == (409, "ja_existe", "nome")
        r = m.c.post(f"{BASE}/{dim}", json={"nome": "   "})
        assert (r.status_code, r.json()["campo"]) == (422, "nome")

    def test_renaming_onto_another_name_is_refused_but_keeping_its_own_is_fine(self, dim, raw):
        m = _app()
        self._criar(m, dim)
        outro = self._criar(m, dim, "Evento")
        r = m.c.patch(f"{BASE}/{dim}/{outro['id']}", json={"nome": "CARRO DE SOM"})
        assert (r.status_code, r.json()["code"]) == (409, "ja_existe")
        assert m.c.patch(f"{BASE}/{dim}/{outro['id']}", json={"nome": "EVENTO"}).status_code == 200

    def test_unknown_item_is_404(self, dim, raw):
        assert _app().c.patch(f"{BASE}/{dim}/{ID}", json={"nome": "X"}).status_code == 404
        assert _app().c.delete(f"{BASE}/{dim}/apelidos/{ID}").status_code == 404

    def test_the_unrecognised_names_are_listed_and_an_alias_links_their_leads(self, dim, raw):
        m = _app()
        m.db.set_table_data("leads", [_lead(**{raw: "PLCA"}), _lead(id=OUTRA_ORG, **{raw: " plca "}), _lead(id=ORG, **{raw: None})])
        item = self._criar(m, dim)
        assert m.c.get(f"{BASE}/{dim}").json()["nao_reconhecidos"] == [{"texto": "PLCA", "leads": 2}]
        r = m.c.post(f"{BASE}/{dim}/apelidos", json={"texto": "PLCA", "item_id": item["id"]})
        assert r.status_code == 201, r.text
        assert [a["texto"] for a in r.json()["data"]["apelidos"]] == ["PLCA"] and r.json()["leads_ligados"] == 2
        depois = m.c.get(f"{BASE}/{dim}").json()
        assert depois["nao_reconhecidos"] == []
        alias = next(i for i in depois["data"] if i["id"] == item["id"])["apelidos"][0]
        r = m.c.delete(f"{BASE}/{dim}/apelidos/{alias['id']}")
        assert r.status_code == 200 and r.json()["data"]["apelidos"] == []

    def test_an_alias_of_an_unknown_item_is_404(self, dim, raw):
        assert _app().c.post(f"{BASE}/{dim}/apelidos", json={"texto": "X", "item_id": ID}).status_code == 404


class TestEstadoDosCanaisDeEntrega:
    """The config answers BEFORE anything is sent whether WhatsApp is simulated and whether e-mail has a provider."""

    def _ler(self, deps):
        return _app(deps=deps).c.get(f"{BASE}/relatorios/configuracao").json()["entrega"]

    def test_dry_run_and_email_not_configured(self):
        assert self._ler(_deps()) == {
            "whatsapp": {"estado": "simulado", "implantacao": False, "destinatarios": 1, "sem_telefone": 0}, "email": {"estado": "nao_configurado"},
        }

    def test_real_and_configured_with_the_rollout_holders(self):
        deps = _deps(sender=FakeStaffLineSender(), email=object(), destinatarios=_Destinatarios([{"user_id": ID, "telefone": None}], implantacao=True))
        assert self._ler(deps) == {
            "whatsapp": {"estado": "real", "implantacao": True, "destinatarios": 1, "sem_telefone": 1}, "email": {"estado": "configurado"},
        }

    def test_a_failed_recipient_lookup_is_said_not_hidden(self):
        assert self._ler(_deps(destinatarios=_Destinatarios(falha=True)))["whatsapp"] == {
            "estado": "simulado", "implantacao": None, "destinatarios": None, "sem_telefone": None,
        }

    def test_the_write_answers_the_same_state(self):
        r = _app().c.put(f"{BASE}/relatorios/configuracao", json={"semanal_ativo": True}).json()
        assert r["data"]["semanal_ativo"] is True and r["entrega"]["email"] == {"estado": "nao_configurado"}


def test_the_link_of_the_notice_is_a_full_address(monkeypatch):
    """A relative link in a WhatsApp message opens nothing."""
    monkeypatch.setenv("PRODUCT_URL_ASSISTANT", "https://assistant.example.com")
    assert entrega.link_dos_relatorios() == "https://assistant.example.com/leads/relatorios"


def test_no_route_of_the_door_shadows_another():
    caminhos = [(sorted(r.methods), r.path) for r in [*rel.router.routes, *cadastros_router.router.routes]]
    assert len({(tuple(m), re.sub(r"\{[^}]+\}", "{}", p)) for m, p in caminhos}) == len(caminhos)
