"""The sellers of a lead's imóvel (owner 2026-12-21; migration 439), through the REAL two-hop door over the mocked tables.

AC-V1 a lead's card reads the owner(s) of its imóvel and the spouse; CPF and RG leave masked; the staff and the lead's broker read, others 404.
AC-V2 the owner, the coordination and the management register / edit / take off; an org admin and the broker only read.
AC-V3 registering reuses a person the org already has (same CPF, or same phone and first name); the spouse is tied both ways.
AC-V4 an edit changes only the keys sent; a value read from a document is held for an admin and named in `pendentes`.
AC-V5 "buscar no Vista" fills what is empty, never overwrites ours, opens one notice per difference and never twice for the same Vista value.
AC-V6 a removed owner does not come back from Vista.
All people and numbers are invented."""
from __future__ import annotations

import asyncio
import json
import uuid
from datetime import timedelta
from uuid import UUID

import pytest

from noctusai_lib.integrations.vista import VistaError, VistaRecordUnpublished

from app.modules.imovel_hub import vendedores_vista as vv
from app.modules.pre_venda import scheduler

from .conftest import AGORA, BR_A, COORD, DONA_VISTA as DONA, DONO, GERENTE, LEITOR, MEMBRO, ORG, Mundo

class Cenario:
    def __init__(self) -> None:
        self.m = Mundo()
        self.m.com_vendedores()
        self.db, self.vista = self.m.db, self.m.vista
        self.caso = self.m.caso()

    def linhas(self, tabela: str) -> list[dict]:
        return self.db.table(tabela).select("*").execute().data

    def ler(self, user: str = DONO) -> dict:
        r = self.m.get(f"/{self.caso}/vendedores", user)
        assert r.status_code == 200, r.text
        return r.json()["data"]

    def post(self, resto: str = "", corpo: dict | None = None, user: str = GERENTE, **kw):
        return self.m.chamar("POST", f"/{self.caso}/vendedores{resto}", user, corpo if corpo is not None else {}, **kw)

    def put(self, vid: str, corpo: dict, user: str = GERENTE):
        return self.m.chamar("PUT", f"/{self.caso}/vendedores/{vid}", user, corpo)

    def importar(self, user: str = GERENTE) -> dict:
        r = self.post("/importar", user=user)
        assert r.status_code == 200, r.text
        return r.json()["data"]

    def pessoa(self, **kw) -> str:
        cid = str(uuid.uuid4())
        self.db.table("clientes").insert({"id": cid, "org_id": ORG, "ativo": True, **kw}).execute()
        return cid


@pytest.fixture
def c() -> Cenario:
    return Cenario()


# ─── who (AC-V1, AC-V2) ──────────────────────────────────────────────────


@pytest.mark.parametrize("metodo,resto", [("GET", ""), ("POST", ""), ("POST", "/importar"), ("PUT", f"/{uuid.UUID(int=1)}"),
                                          ("POST", f"/{uuid.UUID(int=1)}/desvincular")])
def test_every_route_refuses_without_a_token(c, metodo, resto):
    assert c.m.chamar(metodo, f"/{c.caso}/vendedores{resto}", token=None, corpo={}).status_code == 401


def test_staff_and_the_leads_broker_read_and_only_the_working_roles_write(c):
    assert c.importar()["vendedores"][0]["telefone"] == "+5511999990001"
    for u, pode in ((DONO, True), (COORD, True), (GERENTE, True), (LEITOR, False)):
        d = c.ler(u)
        assert d["pode_editar"] is pode and d["vendedores"][0]["telefone"]
    assert c.m.get(f"/{c.caso}/vendedores", MEMBRO).status_code == 404            # a login with no roster row
    c.m.fontes.vincular_login(ORG, BR_A, MEMBRO)
    assert c.m.get(f"/{c.caso}/vendedores", MEMBRO).status_code == 404            # a broker, but not this lead's
    c.m.ok(c.caso, "designar", {"corretor_id": BR_A}, COORD)
    d = c.ler(MEMBRO)
    assert d["vendedores"][0]["telefone"] == "+5511999990001" and d["pode_editar"] is False
    assert c.post("", {"nome": "X"}, MEMBRO).status_code == 403 and c.post("/importar", user=LEITOR).status_code == 403


def test_module_off_writes_nothing(c):
    c.m.configurar(ativo=False)
    r = c.post("", {"nome": "Ana Exemplo"})
    assert (r.status_code, r.json()["code"]) == (403, "modulo_desligado") and c.linhas("clientes") == []


# ─── the import (AC-V5, AC-V6) ───────────────────────────────────────────


def test_import_brings_the_owner_and_the_spouse_with_masked_documents(c):
    d = c.importar()
    [v] = d["vendedores"]
    assert d["vista"]["status"] == "ok" and d["vista"]["importado_em"]
    assert (v["nome"], v["email"], v["origem"], v["pode_tirar"], v["do_vista"]) == ("Ana Exemplo da Silva", "ana@exemplo.test", "vista", True, True)
    assert (v["estado_civil"], v["regime_bens"], v["veiculo_captacao"]) == ("casado", "comunhao_parcial", "Indicação")
    assert (v["cpf"], v["rg"]) == ("***725", "***789") and v["falta"] == []
    assert (v["conjuge"]["nome"], v["conjuge"]["telefone"], v["conjuge"]["cpf"]) == ("Bruno Exemplo", "+5511999990002", "***735")
    assert "529" not in json.dumps(d) and "345678" not in json.dumps(d)
    ana, bruno = (next(p for p in c.linhas("clientes") if p["nome"] == n) for n in (DONA["Nome"], "Bruno Exemplo"))
    assert ana["conjuge_cliente_id"] == bruno["id"] and bruno["conjuge_cliente_id"] == ana["id"]
    assert (ana["cpf"], ana["cpf_origem"], ana["genero"], ana["regime_bens_origem"]) == ("529.982.247-25", "vista", "Feminino", "vista")
    assert c.linhas("vista_cliente_links") == [] and c.linhas("vista_cliente_avisos") == []
    [cad] = c.linhas("proprietario_cadastro")
    assert cad["vista_codigo"] == "901" and {"cpf", "conjuge.cpf", "telefone_principal"} <= set(cad["vista_visto"])
    assert all(len(h) == 64 for h in cad["vista_visto"].values())                  # digests, never a value
    assert not set(c.vista.proprietarios_pedidos[0][1]) & {"SenhaWeb", "Banco", "Agencia", "Conta", "Renda", "CreditoSituacao"}


def test_importing_again_creates_nobody_and_opens_no_notice(c):
    c.importar()
    antes = (len(c.linhas("clientes")), len(c.linhas("imovel_proprietarios")), len(c.linhas("imovel_historico")))
    c.importar()
    assert (len(c.linhas("clientes")), len(c.linhas("imovel_proprietarios")), len(c.linhas("imovel_historico"))) == antes == (2, 1, 1)
    assert c.linhas("vista_cliente_avisos") == []


def test_a_different_value_of_ours_is_kept_and_warned_once_until_vista_changes(c):
    cid = c.pessoa(nome="Ana", nome_completo="Ana Exemplo da Silva", celular="+5511999990001", profissao="Médica", email=None)
    c.vista.add_imovel_proprietarios("AP001", [{**DONA, "Profissao": "Engenheira"}])
    assert c.importar()["vendedores"][0]["id"] == cid                              # the same person: phone and first name
    ana = next(p for p in c.linhas("clientes") if p["id"] == cid)
    assert (ana["profissao"], ana["email"]) == ("Médica", "ana@exemplo.test")
    [aviso] = c.linhas("vista_cliente_avisos")
    assert (aviso["tipo"], aviso["campo"], aviso["vista_codigo"], aviso["valor_vista"]) == ("campo_divergente", "profissao", "proprietario:901", "Engenheira")
    c.db.table("vista_cliente_avisos").update({"status": "ignorada"}).eq("id", aviso["id"]).execute()
    c.importar()
    assert len(c.linhas("vista_cliente_avisos")) == 1                              # a person already answered this one
    c.vista.add_imovel_proprietarios("AP001", [{**DONA, "Profissao": "Arquiteta"}])
    c.importar()
    assert [a["valor_vista"] for a in c.linhas("vista_cliente_avisos")] == ["Engenheira", "Arquiteta"]


def test_the_same_phone_with_another_first_name_is_another_person(c):
    outro = c.pessoa(nome="Corretor Qualquer", celular="+5511999990001")
    [v] = c.importar()["vendedores"]
    assert v["id"] != outro and next(p for p in c.linhas("clientes") if p["id"] == outro).get("cpf") is None


def test_two_candidates_write_nothing_and_ask_a_person(c):
    ids = sorted([c.pessoa(nome="Ana A", celular="+5511999990001"), c.pessoa(nome="Ana B", celular="+5511999990001")])
    d = c.importar()
    assert (d["vendedores"], d["vista"]["status"]) == ([], "ambiguo")
    [aviso] = c.linhas("vista_cliente_avisos")
    assert (aviso["tipo"], sorted(aviso["candidatos"])) == ("match_ambiguo", ids) and len(c.linhas("clientes")) == 2


def test_an_owner_taken_off_by_a_person_never_comes_back(c):
    vid = c.importar()["vendedores"][0]["id"]
    r = c.post(f"/{vid}/desvincular")
    assert r.status_code == 200 and r.json()["data"]["vendedores"] == []
    assert c.importar()["vendedores"] == [] and len(c.linhas("clientes")) == 2      # the person stays


@pytest.mark.parametrize("vista,status", [([], "sem_proprietario"), (VistaRecordUnpublished("AP001", "/imoveis/detalhes", ["Corretor"]), "nao_publicado"),
                                          (VistaError(500, "boom", "/imoveis/detalhes"), "erro"),
                                          ([{"Codigo": "7", "Nome": "Firma Exemplo", "TipoPessoa": "Jurídica"}], "incompleto")])
def test_what_vista_answered_is_said_and_nobody_is_created(c, vista, status):
    c.vista.add_imovel_proprietarios("AP001", vista)
    d = c.importar()
    assert (d["vista"]["status"], d["vendedores"], c.linhas("clientes")) == (status, [], [])


def test_a_company_owner_is_registered_by_its_cnpj(c):
    c.vista.add_imovel_proprietarios("AP001", [{"Codigo": "7", "Nome": "Firma Exemplo Ltda", "TipoPessoa": "Jurídica", "CPFCNPJ": "11.222.333/0001-81",
                                                "FonePrincipal": "(11) 3333-0001"}])
    [v] = c.importar()["vendedores"]
    assert (v["tipo"], v["nome"], v["telefone"], v["conjuge"]) == ("empresa", "Firma Exemplo Ltda", "+551133330001", None) and v["cnpj"]


# ─── by hand (AC-V2, AC-V3, AC-V4) ───────────────────────────────────────


def test_register_owner_and_spouse_by_hand_then_edit_only_what_was_sent(c):
    r = c.post("", {"nome": "  Carla   Exemplo ", "celular": "(11) 98888-0001", "cpf": "52998224725", "telefone_comercial": "1133330001",
                    "endereco": {"cep": "01310-100", "uf": "sp"}, "conjuge": {"nome": "Davi Exemplo", "celular": "11 98888-0002"}})
    assert r.status_code == 201, r.text
    [v] = r.json()["data"]["vendedores"]
    assert (v["nome"], v["origem"], v["telefone"], v["outros_telefones"], v["endereco"]["uf"]) == (
        "Carla Exemplo", "manual", "+5511988880001", ["+551133330001"], "SP")
    assert v["conjuge"]["nome"] == "Davi Exemplo" and "estado_civil" in v["falta"]
    r = c.put(v["id"], {"profissao": "Arquiteta", "conjuge": {"email": "davi@exemplo.test"}})
    assert r.status_code == 200, r.text
    [e] = r.json()["data"]["vendedores"]
    assert (e["profissao"], e["cpf"], e["telefone"], e["conjuge"]["email"], e["conjuge"]["telefone"]) == (
        "Arquiteta", "***725", "+5511988880001", "davi@exemplo.test", "+5511988880002")
    assert len(c.linhas("clientes")) == 2
    assert c.put(v["id"], {"profissao": None}).json()["data"]["vendedores"][0]["profissao"] is None


def test_registering_a_person_we_already_have_links_them(c):
    cid = c.pessoa(nome="Carla", cpf="529.982.247-25")
    r = c.post("", {"nome": "Carla Exemplo", "cpf": "529.982.247-25"})
    assert r.status_code == 201, r.text
    assert r.json()["data"]["vendedores"][0]["id"] == cid and len(c.linhas("clientes")) == 1


def test_the_same_key_registers_once_and_the_ledger_keeps_no_person(c):
    chave = str(uuid.uuid4())
    a, b = (c.post("", {"nome": "Carla Exemplo"}, chave=chave) for _ in range(2))
    assert (a.status_code, b.status_code, b.headers.get("Idempotent-Replayed")) == (201, 201, "true")
    assert len(c.linhas("clientes")) == 1 and "Carla" not in str(vars(c.m.repo)["idem"])


def test_a_vista_value_is_corrected_directly_and_a_documents_value_waits_for_an_admin(c):
    vid = c.importar()["vendedores"][0]["id"]
    d = c.put(vid, {"rg": "98.765.432-1"}).json()["data"]
    assert d["pendentes"] == [] and d["vendedores"][0]["rg"] == "***321"
    c.db.table("clientes").update({"cpf_origem": "documento"}).eq("id", vid).execute()
    d = c.put(vid, {"cpf": "111.444.777-35"}).json()["data"]
    assert d["pendentes"] == ["cpf"] and d["vendedores"][0]["cpf"] == "***725"


def test_refusals_name_the_field_and_never_echo_the_value(c):
    r = c.post("", {"nome": "Carla", "cpf": "123.456.789-00"})
    assert r.status_code == 422 and r.json()["campos"] == [{"chave": "cpf", "mensagem": "Confira o CPF."}] and "123.456" not in r.text
    assert c.post("", {"celular": "11988880001"}).status_code == 422                 # a name is required
    assert c.put(str(uuid.uuid4()), {"profissao": "x"}).status_code == 404            # not an owner of this imóvel
    vid = c.post("", {"nome": "Carla Exemplo"}).json()["data"]["vendedores"][0]["id"]
    assert c.put(vid, {"conjuge": {"celular": "11988880002"}}).status_code == 422     # no spouse here yet: needs a name


# ─── the job ─────────────────────────────────────────────────────────────


def rodar(c, agora):
    return asyncio.run(scheduler.rodar_vendedores(c.db, c.m.repo, lambda org: c.vista, vv, agora=agora))


def test_the_job_reads_each_imovel_once_and_an_empty_answer_again_only_a_week_later(c):
    c.vista.add_imovel_proprietarios("AP001", [])
    assert rodar(c, AGORA) == {"sem_proprietario": 1}
    assert rodar(c, AGORA + timedelta(days=1)) == {}
    c.vista.add_imovel_proprietarios("AP001", [DONA])
    assert rodar(c, AGORA + timedelta(days=8)) == {"ok": 1}
    assert rodar(c, AGORA + timedelta(days=60)) == {} and len(c.vista.proprietarios_pedidos) == 2


def test_a_failed_read_waits_longer_each_time(c):
    c.vista.add_imovel_proprietarios("AP001", VistaError(500, "boom", "/imoveis/detalhes"))
    assert rodar(c, AGORA) == {"erro": 1}
    assert rodar(c, AGORA + timedelta(minutes=4)) == {}
    assert rodar(c, AGORA + timedelta(minutes=6)) == {"erro": 1}
    assert rodar(c, AGORA + timedelta(minutes=12)) == {}                              # now 10 minutes after the second try
    assert rodar(c, AGORA + timedelta(minutes=17)) == {"erro": 1}


def test_an_imovel_outside_the_catalog_and_a_module_off_are_not_read(c):
    c.db.set_table_data("imovel_registry", [])
    assert rodar(c, AGORA) == {}
    c.m.configurar(ativo=False)
    assert rodar(c, AGORA) == {} and c.vista.proprietarios_pedidos == []


def test_two_reads_at_once_only_one_runs(c):
    assert vv.reservar(c.db, UUID(ORG), "AP001", AGORA) is True
    assert vv.reservar(c.db, UUID(ORG), "AP001", AGORA + timedelta(minutes=1)) is False
    assert vv.reservar(c.db, UUID(ORG), "AP001", AGORA + timedelta(minutes=11)) is True   # the first one died
