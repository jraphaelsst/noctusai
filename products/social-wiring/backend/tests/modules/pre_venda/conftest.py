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
from noctusai_lib.primitives.exceptions import http_exception_handler

from app.dependencies import get_auth_context
from app.modules.pre_venda import deps
from app.modules.pre_venda.fontes import FakeFontes
from app.modules.pre_venda.intake import IntakeServico
from app.modules.pre_venda.projecoes import registrar_projecoes_fake
from app.modules.pre_venda.repo import FakePreVendaRepo
from app.modules.pre_venda.router import router
from app.modules.pre_venda.service import PreVendaServico
from app.modules.processos.assertion import AssertionVerifier, request_hash
from app.modules.processos.identidade import FakeIdentidade

ORG = "00000000-0000-4000-8000-0000000000a1"
OUTRA_ORG = "00000000-0000-4000-8000-0000000000b2"
DONO = "11111111-1111-4111-8111-111111111111"
COORD = "22222222-2222-4222-8222-222222222222"
PC = "33333333-3333-4333-8333-333333333333"
CORRETOR_A = "44444444-4444-4444-8444-444444444444"
CORRETOR_B = "55555555-5555-4555-8555-555555555555"
GERENTE = "66666666-6666-4666-8666-666666666666"
INATIVO = "77777777-7777-4777-8777-777777777777"
SEM_PAPEL = "88888888-8888-4888-8888-888888888888"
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
        self.es = es or FakeEventStore()
        registrar_projecoes_fake(self.es)
        self.repo = FakePreVendaRepo(self.es)
        self.fontes = FakeFontes()
        self.identidade = FakeIdentidade(ORG, {
            DONO: {"papel": "dono", "nome": "Dono Teste"}, COORD: {"papel": "admin", "nome": "Coord Teste"},
            PC: {"papel": "corretor", "nome": "Contato Teste"}, CORRETOR_A: {"papel": "corretor", "nome": "Corretor A"},
            CORRETOR_B: {"papel": "corretor", "nome": "Corretor B"}, GERENTE: {"papel": "admin", "nome": "Gerente Teste"},
            INATIVO: {"papel": "admin", "nome": "Inativo", "ativo": False}, SEM_PAPEL: {"papel": "admin", "nome": "Admin Teste"},
        })
        self.repo.gravar_papeis(ORG, PC, ["primeiro_contato"], "t")
        self.repo.gravar_papeis(ORG, COORD, ["coordenacao"], "t")
        self.repo.gravar_papeis(ORG, GERENTE, ["gerencia"], "t")
        self.servico = PreVendaServico(store=self.es, repo=self.repo, identidade=self.identidade, fontes=self.fontes, clock=self.relogio)
        self.intake = IntakeServico(store=self.es, repo=self.repo, fontes=self.fontes, clock=self.relogio)
        self.verifier = AssertionVerifier({KID: self.chave_privada.public_key()})
        app = FastAPI()
        app.add_exception_handler(HTTPException, http_exception_handler)
        app.include_router(router)
        app.dependency_overrides[get_auth_context] = fake_get_auth_context
        app.dependency_overrides[deps.get_servico] = lambda: self.servico
        app.dependency_overrides[deps.get_verifier] = lambda: self.verifier
        self.client = TestClient(app, raise_server_exceptions=False)
        self._n = 0

    # -- configuration

    def configurar(self, **conteudo: Any) -> None:
        base = {"ativo": True, "entrada": {"ativo": True, "desde": DESDE.isoformat(), "fontes": ["meta"]}}
        base.update(conteudo)
        versao = (self.repo.ler_config(ORG) or {"versao": 0})["versao"] + 1
        self.repo.gravar_config(ORG, versao, base, "t")

    # -- leads and cases

    def lead(self, cliente: Optional[str] = None, *, fonte: str = "meta", criado: Optional[datetime] = None, entrada: Optional[date] = None,
             imovel: str = "AP001", org: str = ORG) -> dict[str, Any]:
        self._n += 1
        cid = cliente or str(uuid.uuid4())
        if (org, cid) not in self.fontes.clientes:
            self.fontes.adicionar_cliente(org, cid, nome=f"Pessoa {self._n}")
        criado = criado or self.relogio.t
        row = {"id": str(uuid.uuid4()), "org_id": org, "created_at": criado, "data_entrada": entrada or criado.date(), "origem_slug": fonte,
               "codigo_imovel": imovel, "cliente_id": cid}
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

    def ate_corretor(self, cid: str, corretor: str = CORRETOR_A) -> None:
        """contact answered -> handed to the coordinator -> designated -> accepted."""
        self.ok(cid, "registrar_contato", {"canal": "whatsapp", "resultado": "respondeu"}, PC)
        self.ok(cid, "encaminhar", {"proximo_passo": "ligar amanhã"}, PC)
        self.ok(cid, "designar", {"user_id": corretor}, COORD)
        self.ok(cid, "aceitar", {}, corretor)


@pytest.fixture
def mundo() -> Mundo:
    return Mundo()
