"""World for the pre_venda API tests: a FastAPI app with ONLY the pre_venda router, the REAL two-hop door (a real Ed25519 assertion signed per
request), the Fake event store / repo / identity / lead source. Only the seed's `get_auth_context` and the DI seams are overridden; the guard, the
assertion check, role resolution, the state machine and the intake are the production code. No staff names, ids of real people or client data here."""
from __future__ import annotations

import json
import time
import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Any, Optional

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi import FastAPI, HTTPException, Request
from fastapi.testclient import TestClient

from noctusai_lib.api.auth.session import AuthContext
from noctusai_lib.domain.event_store import FakeEventStore
from noctusai_lib.integrations.storage import FakeStorageBackend
from noctusai_lib.integrations.vista import FakeVistaAdapter
from noctusai_lib.primitives.exceptions import http_exception_handler
from noctusai_lib.testing import MockSupabaseClient

from app.dependencies import get_auth_context
from app.modules.pre_venda import deps
from app.modules.pre_venda.documentos import DocumentoLeadServico
from app.modules.pre_venda.domain import hoje_de
from app.modules.pre_venda.fontes import FakeFontes
from app.modules.pre_venda.intake import IntakeServico
from app.modules.pre_venda.projecoes import registrar_projecoes_fake
from app.modules.pre_venda.repo import FakePreVendaRepo
from app.modules.pre_venda.router import router
from app.modules.pre_venda.service import PreVendaServico
from app.modules.pre_venda.vendedores import VendedoresDoLead
from app.modules.processos.assertion import AssertionVerifier, request_hash
from app.modules.processos.caixas import FakeCaixas
from app.modules.processos.identidade import FakeIdentidade
from app.modules.processos.repo import FakeProcessoRepo
from app.modules.processos.service import ProcessoServico

ORG = "00000000-0000-4000-8000-0000000000a1"
OUTRA_ORG = "00000000-0000-4000-8000-0000000000b2"
DONO = "11111111-1111-4111-8111-111111111111"
COORD = "22222222-2222-4222-8222-222222222222"
GERENTE = "66666666-6666-4666-8666-666666666666"
LEITOR = "33333333-3333-4333-8333-333333333333"            # admin of the org: reads everything, runs nothing
MEMBRO = "44444444-4444-4444-8444-444444444444"            # an ordinary member (a broker's login): sees nothing of this module
INATIVO = "77777777-7777-4777-8777-777777777777"
BR_A = "a0000000-0000-4000-8000-00000000000a"              # brokers are rows of the lead broker roster, not users
BR_B = "b0000000-0000-4000-8000-00000000000b"
BR_INATIVO = "c0000000-0000-4000-8000-00000000000c"
KID = "bff-test-1"
DESDE = datetime(2026, 12, 1, tzinfo=timezone.utc)
AGORA = datetime(2026, 12, 7, 12, 0, tzinfo=timezone.utc)

TOKENS = {
    "tok_ok": dict(scopes=["processos:*"], issuer="noctus-platform"),
    "tok_read": dict(scopes=["processos:read"], issuer="noctus-platform"),
    "tok_write": dict(scopes=["processos:write"], issuer="noctus-platform"),
    "tok_sem_escopo": dict(scopes=["outra:coisa"], issuer="noctus-platform"),
    "tok_emissor": dict(scopes=["processos:*"], issuer="org-admin"),
    "tok_outra_org": dict(scopes=["processos:*"], issuer="noctus-platform", org_id=OUTRA_ORG),
}


async def fake_get_auth_context(request: Request) -> AuthContext:
    cred = request.headers.get("authorization", "")
    t = TOKENS.get(cred.removeprefix("Bearer ").strip())
    if not cred.startswith("Bearer ") or t is None:
        raise HTTPException(status_code=401, detail="Invalid or missing credentials")
    return AuthContext(org_id=t.get("org_id", ORG), caller_kind="product", user_id=None, scopes=t["scopes"], raw_token=cred, api_token_id="tk",
                       issuer=t["issuer"])


#: the tables the sellers of a lead's imóvel touch (migration 439 and the ones it reuses)
TABELAS_VENDEDORES = ("clientes", "empresas", "imovel_proprietarios", "imovel_historico", "imovel_dados", "proprietario_cadastro", "imovel_vendedores_vista",
                      "vista_cliente_avisos", "vista_cliente_links", "vista_saida_mudancas", "obx_mensagens", "cliente_campo_conflitos")
#: one owner as Vista answers it (invented)
DONA_VISTA = {"Codigo": "901", "Nome": "Ana Exemplo da Silva", "Celular": "", "FonePrincipal": "(11) 99999-0001", "EmailResidencial": "ana@exemplo.test",
              "CPFCNPJ": "529.982.247-25", "RG": "12.345.678-9", "RGEmissor": "SSP/SP", "TipoPessoa": "Física", "Sexo": "F", "EstadoCivil": "Casada",
              "RegimeCasamento": "Comunhão Parcial de Bens", "VeiculoCaptacao": "Indicação", "NomeConjuge": "Bruno Exemplo", "CPFConjuge": "111.444.777-35",
              "CelularConjuge": "(11) 99999-0002"}


class Relogio:
    def __init__(self, t: datetime = AGORA) -> None:
        self.t = t

    def __call__(self) -> datetime:
        return self.t

    def avancar(self, **kw: Any) -> None:
        self.t += timedelta(**kw)


class Mundo:
    def __init__(self, es: Optional[FakeEventStore] = None) -> None:
        self.chave_privada = Ed25519PrivateKey.generate()
        self.relogio = Relogio()
        self.es = es or FakeEventStore(clock=self.relogio)          # recorded_at on the world's clock (occurred_at may be earlier)
        registrar_projecoes_fake(self.es)
        self.repo = FakePreVendaRepo(self.es)
        self.fontes = FakeFontes()
        self.fontes.adicionar_corretor(ORG, BR_A, "Corretor A")
        self.fontes.adicionar_corretor(ORG, BR_B, "Corretor B")
        self.fontes.adicionar_corretor(ORG, BR_INATIVO, "Corretor Inativo", ativo=False)
        self.fontes.adicionar_imovel(ORG, "AP001", "Apartamento 3 quartos", 45000000)
        for slug, label, cat_, ordem in (("outro", "Outro", "outro", 22), ("meta-lead-ads", "Meta Ads (Leads)", "social", 23), ("zap", "ZAP", "portal", 1),
                                         ("imovel-web", "Imóvel Web", "portal", 3), ("site", "Site", "direto", 7)):
            self.fontes.adicionar_origem(ORG, slug, label, cat_, ordem)
        self.fontes.adicionar_origem(ORG, "antiga", "Antiga", "outro", 30, ativo=False)
        self.identidade = FakeIdentidade(ORG, {
            DONO: {"papel": "dono", "nome": "Dono Teste"}, COORD: {"papel": "corretor", "nome": "Coord Teste"}, GERENTE: {"papel": "corretor", "nome": "Gerente Teste"},
            LEITOR: {"papel": "admin", "nome": "Leitor Teste"}, MEMBRO: {"papel": "corretor", "nome": "Membro Teste"},
            INATIVO: {"papel": "admin", "nome": "Inativo", "ativo": False},
        })
        self.repo.gravar_papeis(ORG, COORD, ["coordenacao"], "t")
        self.repo.gravar_papeis(ORG, GERENTE, ["gerencia"], "t")
        self.storage = FakeStorageBackend()                       # the private bucket (lead files)
        self.proc_repo = FakeProcessoRepo(self.es, None)           # the sale's document metadata (where lead files are carried)
        self.caixas = FakeCaixas({"pre_venda_documentos": self.repo.docs, "processo_documentos": self.proc_repo.docs})    # the owner boxes
        self.servico = PreVendaServico(store=self.es, repo=self.repo, identidade=self.identidade, fontes=self.fontes, clock=self.relogio,
                                       processos_repo=self.proc_repo, caixas=self.caixas, guardar_da_venda=self._guardar_da_venda)
        self.intake = IntakeServico(store=self.es, repo=self.repo, fontes=self.fontes, clock=self.relogio)
        self.verifier = AssertionVerifier({KID: self.chave_privada.public_key()})
        app = FastAPI()
        app.add_exception_handler(HTTPException, http_exception_handler)
        app.include_router(router)
        app.dependency_overrides[get_auth_context] = fake_get_auth_context
        app.dependency_overrides[deps.get_servico] = lambda: self.servico
        app.dependency_overrides[deps.get_documentos] = lambda: DocumentoLeadServico(self.servico, self.storage, self.proc_repo)
        app.dependency_overrides[deps.get_verifier] = lambda: self.verifier
        self.client = TestClient(app, raise_server_exceptions=False)
        self._n = 0

    def _guardar_da_venda(self, org: str, pid: str, por: str) -> None:
        """The sale's own filing policy over the same stores (production: `processos.deps.get_servico().guardar_nas_caixas`)."""
        ProcessoServico(store=self.es, cursor=None, repo=self.proc_repo, identidade=self.identidade, avisos=None, lead=None,
                        caixas=self.caixas).guardar_nas_caixas(org, pid, por)

    # -- the sellers of the lead's imóvel

    def com_vendedores(self) -> None:
        """The sellers' tables (the mock checks every write against the migrations), AP001 in the catalog and its owner in Vista."""
        self.db = MockSupabaseClient().schema("social_wiring")
        for t in TABELAS_VENDEDORES:
            self.db.set_table_data(t, [])
        self.db.set_table_data("imovel_registry", [{"org_id": ORG, "codigo_canonical": "AP001", "codigo_display": "AP001"}])
        self.vista = FakeVistaAdapter()
        self.vista.add_imovel_proprietarios("AP001", [DONA_VISTA])
        self.client.app.dependency_overrides[deps.get_vendedores] = lambda: VendedoresDoLead(self.servico, self.db, lambda org: self.vista)

    # -- configuration

    def configurar(self, **conteudo: Any) -> None:
        base = {"ativo": True, "entrada": {"ativo": True, "desde": DESDE.isoformat(), "fontes": ["meta"]}}
        base.update(conteudo)
        versao = (self.repo.ler_config(ORG) or {"versao": 0})["versao"] + 1
        self.repo.gravar_config(ORG, versao, base, "t")

    # -- leads and cases

    def lead(self, cliente: Optional[str] = None, *, fonte: str = "meta", criado: Optional[datetime] = None, entrada: Optional[date] = None,
             imovel: str = "AP001", org: str = ORG, corretor: Optional[str] = None) -> dict[str, Any]:
        self._n += 1
        cid = cliente or str(uuid.uuid4())
        if (org, cid) not in self.fontes.clientes:
            self.fontes.adicionar_cliente(org, cid, nome=f"Pessoa {self._n}")
        criado = criado or self.relogio.t
        row = {"id": str(uuid.uuid4()), "org_id": org, "created_at": criado, "data_entrada": entrada or criado.date(), "origem_slug": fonte,
               "codigo_imovel": imovel, "cliente_id": cid, "corretor_id": corretor}
        self.fontes.leads.append(row)
        return row

    def caso(self, **kw: Any) -> str:
        """A new case opened through the REAL intake (config on, source `meta`); returns its id."""
        if self.repo.ler_config(ORG) is None:
            self.configurar()
        lead = self.lead(**kw)
        self.intake.rodar(reconciliar=False)
        cid = self.repo.caso_do_lead(ORG, lead["id"])
        assert cid, "the intake did not open a case"
        self.fontes.ja_com_caso.add((lead["org_id"], lead["id"]))          # the SQL source anti-joins leads that already have a case
        return cid

    # -- calls

    def assinar(self, user: str, metodo: str, caminho: str, corpo: bytes, *, org: str = ORG, ttl: int = 30, **over: Any) -> str:
        agora = int(time.time())
        claims = {"iss": "assistant-bff", "aud": "social-wiring", "sub": user, "org": org, "iat": agora, "exp": agora + ttl, "jti": str(uuid.uuid4()),
                  "req": request_hash(metodo, caminho, corpo), "aal": 1}
        claims.update(over)
        return jwt.encode({k: v for k, v in claims.items() if v is not None}, self.chave_privada, algorithm="EdDSA", headers={"kid": KID})

    def chamar(self, metodo: str, caminho: str, user: Optional[str] = DONO, corpo: Any = None, *, token: Optional[str] = "tok_ok",
               chave: Optional[str] = "auto", assertion: Optional[str] = "auto", **over: Any):
        url = caminho if caminho.startswith("/api/") else f"/api/assistant/pre-venda{caminho}"
        corpo_b = b"" if corpo is None else json.dumps(corpo).encode()
        h: dict[str, str] = {}
        if token:
            h["Authorization"] = f"Bearer {token}"
        if assertion == "auto" and user:
            h["X-Noctus-User-Assertion"] = self.assinar(user, metodo, url, corpo_b, **over)
        elif assertion not in (None, "auto"):
            h["X-Noctus-User-Assertion"] = assertion
        if metodo in ("POST", "PUT") and chave:
            h["Idempotency-Key"] = str(uuid.uuid4()) if chave == "auto" else chave
        h["Content-Type"] = "application/json"
        return self.client.request(metodo, url, content=corpo_b or None, headers=h)

    def get(self, caminho: str, user: str = DONO, **kw: Any):
        return self.chamar("GET", caminho, user, **kw)

    def ler(self, cid: str, user: str = DONO) -> dict[str, Any]:
        r = self.get(f"/{cid}", user)
        assert r.status_code == 200, r.text
        return r.json()["data"]

    def comando(self, cid: str, cmd: str, corpo: Optional[dict] = None, user: str = DONO, **kw: Any):
        corpo = dict(corpo or {})
        if "expected_version" not in corpo:
            corpo["expected_version"] = self.servico.carregar(ORG, cid).versao
        return self.chamar("POST", f"/{cid}/comandos/{cmd}", user, corpo, **kw)

    def ok(self, cid: str, cmd: str, corpo: Optional[dict] = None, user: str = DONO, **kw: Any) -> dict:
        r = self.comando(cid, cmd, corpo, user, **kw)
        assert r.status_code == 200, f"{cmd}: {r.status_code} {r.text}"
        return r.json()["data"]

    def ate_corretor(self, cid: str, corretor: str = BR_A) -> None:
        """new -> the coordinator picks the broker (com_corretor, due tomorrow)."""
        self.ok(cid, "designar", {"corretor_id": corretor}, COORD)

    def dia(self, dias: int = 0) -> str:
        """A calendar day relative to the world's `today` (America/Sao_Paulo; the clock starts on 2026-12-07)."""
        return (hoje_de(self.relogio.t) + timedelta(days=dias)).isoformat()


@pytest.fixture
def mundo() -> Mundo:
    return Mundo()
