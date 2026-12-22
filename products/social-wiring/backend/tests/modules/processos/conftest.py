"""World for the processo_venda API tests: a FastAPI app with ONLY the processos router, the REAL two-hop door (a real Ed25519 assertion
signed per request), the Fake event store / read cursor / repo / identity and a Fake staff-line sender (no WhatsApp is ever touched).

The only seams overridden are the seed's `get_auth_context` (the platform token -> `AuthContext`, as the seed resolver would answer it:
unknown/missing -> 401) and the service/verifier/AAL2 DI seams. Everything else -- the guard, the assertion check, the role resolution,
the authorization matrix, the domain -- is the production code.
"""
from __future__ import annotations

import itertools
import json
import time
import uuid
from datetime import datetime, timedelta
from typing import Any, Optional
from zoneinfo import ZoneInfo

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi import FastAPI, HTTPException, Request
from fastapi.testclient import TestClient

from noctusai_lib.api.auth.session import AuthContext
from noctusai_lib.domain.document_extraction import (
    InMemoryAlertStore, InMemoryConfigStore, InMemoryEventLog, InMemorySpendReader, OrcamentoExtracao, RecordingNotifier,
)
from noctusai_lib.domain.event_store import ANY_VERSION, FakeEventStore, NewEvent
from noctusai_lib.domain.read_cursor import FakeReadCursorStore
from noctusai_lib.integrations.docx_render import FakeDocxRenderAdapter
from noctusai_lib.integrations.documents import FakeIdentityExtractor
from noctusai_lib.integrations.storage import FakeStorageBackend
from noctusai_lib.primitives.exceptions import http_exception_handler

from app.dependencies import get_auth_context
from app.modules.processos import deps
from app.modules.processos.assertion import AssertionVerifier, request_hash
from app.modules.processos.caixas import FakeCaixas
from app.modules.processos.avisos import AvisoService, FakeStaffLineSender


class AvisosContados(AvisoService):
    """The real enqueuer that also counts how many times a command asked it to run."""

    rodadas = 0

    def preparar(self, *a, **k):
        self.rodadas += 1
        return super().preparar(*a, **k)

from app.modules.pre_venda.fontes import FakeFontes
from app.modules.processos.atendimentos import FakeAtendimentos
from app.modules.processos.leads_das_partes import FakeLeadsSW
from app.modules.processos.identidade import FakeIdentidade
from app.modules.processos.imoveis_manuais import FakeCadastroImovel
from app.modules.processos.minuta_gerada import GeradorMinuta
from app.modules.processos.parceiras import FakeParceiras
from app.modules.processos.projecoes import registrar_projecoes_fake
from app.modules.processos.repo import FakeProcessoRepo
from app.modules.processos.router import router
from app.modules.processos.service import ProcessoServico
from app.modules.processos.vinculo_lead import VinculoDoLead

ORG = "00000000-0000-4000-8000-0000000000a1"
OUTRA_ORG = "00000000-0000-4000-8000-0000000000b2"
GILSON = "11111111-1111-4111-8111-111111111111"
MARINA = "22222222-2222-4222-8222-222222222222"
JOSI = "33333333-3333-4333-8333-333333333333"
CORRETOR_A = "44444444-4444-4444-8444-444444444444"
CORRETOR_B = "55555555-5555-4555-8555-555555555555"
INATIVO = "66666666-6666-4666-8666-666666666666"
ESTRANHO = "77777777-7777-4777-8777-777777777777"
#: the broker ROSTER (`lead_corretores`, not users): CORRETOR_A's login is roster broker ROSTER_A; ROSTER_FORA is inactive
ROSTER_A = "a4a4a4a4-0000-4000-8000-0000000000a4"
ROSTER_B = "b5b5b5b5-0000-4000-8000-0000000000b5"
ROSTER_FORA = "c6c6c6c6-0000-4000-8000-0000000000c6"
KID = "bff-test-1"
#: The lead every fixture proposal comes from (owner 2026-12-11: no proposal without a lead). Open, credit approved: any form of payment fits.
CASO = "88888888-8888-4888-8888-888888888888"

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
    token = cred.removeprefix("Bearer ").strip()
    t = TOKENS.get(token)
    if not cred.startswith("Bearer ") or t is None:
        raise HTTPException(status_code=401, detail="Invalid or missing credentials")
    return AuthContext(org_id=t.get("org_id", ORG), caller_kind="product", user_id=None, scopes=t["scopes"], raw_token=token,
                       api_token_id="tk", issuer=t["issuer"])


def _imovel_por_codigo(org_id: str, codigo: Optional[str], usuario_id: Optional[str]):
    """The card's imóvel loader stand-in: the property by its code with no registry data (what a property without documents has)."""
    from app.modules.card_hub.contrato_gerador.dados import Imovel

    return Imovel(codigo=codigo) if codigo else None


def _relogio_dos_eventos(clock):
    """The world's (often frozen) clock for its events: just behind `now`, one microsecond further per append, so order survives a frozen clock."""
    if clock is None:
        return None
    n = itertools.count()
    return lambda: clock() - timedelta(seconds=1) + timedelta(microseconds=next(n))


class Mundo:
    """Everything a test needs: the client, the stores, a signer and call helpers."""

    def __init__(self, clock=None, regras_itbi=None) -> None:
        self.chave_privada = Ed25519PrivateKey.generate()
        self.es = FakeEventStore(clock=_relogio_dos_eventos(clock))
        registrar_projecoes_fake(self.es)
        self.imoveis = [
            {"org_id": ORG, "codigo": "AP001", "titulo": "Apartamento 1", "bairro": "Centro", "valor_tabela_centavos": 100_000_000, "corretor_principal": None},
            {"org_id": ORG, "codigo": "AP002", "titulo": "Casa 2", "bairro": "Jardins", "valor_tabela_centavos": 80_000_000, "corretor_principal": None},
        ]
        self.repo = FakeProcessoRepo(self.es, self.imoveis)
        self.identidade = FakeIdentidade(ORG, {
            GILSON: {"papel": "dono", "nome": "Gilson", "telefone": "+5511999990001"},
            MARINA: {"papel": "admin", "nome": "Marina", "telefone": "+5511999990002"},
            JOSI: {"papel": "admin", "nome": "Josi", "telefone": None},
            CORRETOR_A: {"papel": "corretor", "nome": "Corretor A", "telefone": "+5511999990004"},
            CORRETOR_B: {"papel": "corretor", "nome": "Corretor B", "telefone": "+5511999990005"},
            INATIVO: {"papel": "admin", "nome": "Inativo", "ativo": False},
        })
        self.repo.permissoes[(ORG, MARINA)] = {"minuta.aprovar", "processos.responsavel"}       # approves minutas and is the default responsible
        self.repo.permissoes[(ORG, GILSON)] = {"processos.pos_venda"}                          # the post-sale responsible (rev8: no orphan case)
        self.parceiras = FakeParceiras()
        self.cadastro = FakeCadastroImovel(self.imoveis, self.parceiras)
        self.sender = FakeStaffLineSender()
        self.avisos = AvisosContados(self.repo, self.identidade, self.sender)
        self.cursor = FakeReadCursorStore(self.es)
        self.lead = VinculoDoLead(self.es, lambda org: 1)
        self.caso(CASO)
        self.atendimentos = FakeAtendimentos()          # the card hub: empty unless a test adds an atendimento
        self.leads_sw = FakeLeadsSW()                   # the org's SW people (leads): empty unless a test adds one
        self.caixas = FakeCaixas({"processo_documentos": self.repo.docs}, self.leads_sw)       # the owner boxes the checklist files go to
        self.servico = ProcessoServico(store=self.es, cursor=self.cursor, repo=self.repo, identidade=self.identidade, avisos=self.avisos, lead=self.lead,
                                       atendimentos=self.atendimentos, leads_sw=self.leads_sw, caixas=self.caixas,
                                       regras_itbi={"sao_paulo": 15} if regras_itbi is None else regras_itbi, clock=clock)
        self.storage = FakeStorageBackend()
        self.aal2_ok: set[str] = set()
        # the document reader: the seed's Fake extractor behind the SAME factory seam the card_hub's real one plugs into
        self.extrator = FakeIdentityExtractor()
        self.extrator_pedidos: list[tuple[str, str]] = []
        self.gerador = GeradorMinuta(self.servico, carregar_imovel=_imovel_por_codigo, adapter=FakeDocxRenderAdapter(), hoje=self.servico.hoje)
        self.corretores = FakeFontes()
        #: The seed organ's per-org extraction budget (in memory) + its transition log: a test spends the budget via `gasto`.
        self.gasto = InMemorySpendReader()
        self.orcamento = OrcamentoExtracao(config=InMemoryConfigStore(), spend=self.gasto, alerts=InMemoryAlertStore(),
                                           notifier=RecordingNotifier())
        self.eventos_extracao = InMemoryEventLog()
        self.corretores.roster[ORG] = [{"id": ROSTER_A, "nome": "Corretor A", "ativo": True}, {"id": ROSTER_B, "nome": "Corretor B", "ativo": True},
                                       {"id": ROSTER_FORA, "nome": "Corretor Antigo", "ativo": False}]
        self.corretores.vincular_login(ORG, ROSTER_A, CORRETOR_A)
        self.verifier = AssertionVerifier({KID: self.chave_privada.public_key()})
        app = FastAPI()
        app.add_exception_handler(HTTPException, http_exception_handler)
        app.include_router(router)
        app.dependency_overrides[get_auth_context] = fake_get_auth_context
        app.dependency_overrides[deps.get_servico] = lambda: self.servico
        app.dependency_overrides[deps.get_verifier] = lambda: self.verifier
        app.dependency_overrides[deps.get_storage] = lambda: self.storage
        app.dependency_overrides[deps.get_corretores] = lambda: self.corretores
        app.dependency_overrides[deps.get_cadastro_imovel] = lambda: self.cadastro
        app.dependency_overrides[deps.get_extrator_factory] = lambda: self._extrator_para
        app.dependency_overrides[deps.get_gerador_minuta] = lambda: self.gerador
        app.dependency_overrides[deps.get_orcamento_extracao] = lambda: self.orcamento
        app.dependency_overrides[deps.get_eventos_extracao] = lambda: self.eventos_extracao
        app.dependency_overrides[deps.get_parceiras] = lambda: self.parceiras
        app.dependency_overrides[deps.get_aal2_verifier] = lambda: (lambda jwt_, uid: jwt_ == f"aal2:{uid}" and uid in self.aal2_ok)
        self.app = app
        self.client = TestClient(app, raise_server_exceptions=False)

    # -- the lead a proposal comes from

    def caso(self, caso_id: Optional[str] = None, *, credito: bool = True, org: str = ORG) -> str:
        """Open a lead's case straight on the event store (the pre_venda stream), with the credit approved unless `credito=False`."""
        from noctusai_lib.domain.event_store import NewEvent

        cid = caso_id or str(uuid.uuid4())
        evs = [NewEvent("lead_recebido", {"lead_id": str(uuid.uuid4()), "cliente_id": str(uuid.uuid4()), "fonte": "manual", "config_versao": 1})]
        if credito:
            evs.append(NewEvent("credito_aprovado", {"origem": "banco", "aprovado_em": "2026-01-02", "config_versao": 1}))
        out = self.es.append(org, "pre_venda_caso", cid, evs, expected_version=0)
        assert out.ok, out
        return cid

    def processos_do_caso(self, caso_id: str = CASO) -> list[str]:
        return self.lead.carregar(ORG, caso_id).processos

    def _extrator_para(self, org_id: str, tipo: str):
        self.extrator_pedidos.append((org_id, tipo))
        return self.extrator

    # -- signing / calling

    def assinar(self, user: str, metodo: str, caminho: str, corpo: bytes, *, org: str = ORG, ttl: int = 30, **over: Any) -> str:
        agora = int(time.time())
        claims = {"iss": "assistant-bff", "aud": "social-wiring", "sub": user, "org": org, "iat": agora, "exp": agora + ttl,
                  "jti": str(uuid.uuid4()), "req": request_hash(metodo, caminho, corpo), "aal": 1}
        claims.update(over)
        return jwt.encode({k: v for k, v in claims.items() if v is not None}, self.chave_privada, algorithm="EdDSA", headers={"kid": KID})

    def chamar(self, metodo: str, caminho: str, user: Optional[str] = GILSON, corpo: Any = None, *, token: Optional[str] = "tok_ok",
               chave: Optional[str] = "auto", aal2: bool = False, headers: Optional[dict[str, str]] = None, assertion: Optional[str] = "auto",
               raw: Optional[bytes] = None, **over: Any):
        url = caminho if caminho.startswith("/api/") else f"/api/assistant/processos{caminho}"
        corpo_b = raw if raw is not None else (b"" if corpo is None else json.dumps(corpo).encode())
        h = dict(headers or {})
        if token:
            h["Authorization"] = f"Bearer {token}"
        if assertion == "auto" and user:
            h["X-Noctus-User-Assertion"] = self.assinar(user, metodo, url, corpo_b, **over)
        elif assertion not in (None, "auto"):
            h["X-Noctus-User-Assertion"] = assertion
        if metodo in ("POST", "PUT", "PATCH", "DELETE") and chave:
            h["Idempotency-Key"] = str(uuid.uuid4()) if chave == "auto" else chave
        if aal2 and user:
            h["X-Noctus-User-Jwt"] = f"aal2:{user}"
            self.aal2_ok.add(user)
        h.setdefault("Content-Type", "application/json")
        return self.client.request(metodo, url, content=corpo_b if corpo_b else None, headers=h)

    def get(self, caminho: str, user: str = GILSON, **kw: Any):
        return self.chamar("GET", caminho, user, **kw)

    def post(self, caminho: str, corpo: Any, user: str = GILSON, **kw: Any):
        return self.chamar("POST", caminho, user, corpo, **kw)

    # -- domain shortcuts

    def registrar(self, user: str = CORRETOR_A, **over: Any) -> str:
        over.setdefault("validade", (self.servico.hoje() + timedelta(days=10)).isoformat())      # the world's day, not the runner's: the clock may be frozen
        r = self.post("", proposta(**over), user)
        assert r.status_code == 201, r.text
        return r.json()["data"]["processo_id"]

    def comando(self, pid: str, evento: str, corpo: Optional[dict] = None, user: str = GILSON, versao: Optional[int] = None, **kw: Any):
        corpo = dict(corpo or {})
        if versao is None and "expected_version" not in corpo:
            versao = self.servico.carregar(ORG, pid).versao
        if versao is not None:
            corpo["expected_version"] = versao
        return self.post(f"/{pid}/comandos/{evento}", corpo, user, **kw)

    def ok(self, pid: str, evento: str, corpo: Optional[dict] = None, user: str = GILSON, **kw: Any) -> dict:
        r = self.comando(pid, evento, corpo, user, **kw)
        assert r.status_code == 200, f"{evento}: {r.status_code} {r.text}"
        return r.json()["data"]

    def aceitar(self, pid: str, modalidade: str = "financiado", composicao: Optional[dict[str, Any]] = None) -> dict:
        self.ok(pid, "proposta_avaliacao_iniciada")
        self.ok(pid, "proposta_avaliada")
        comp = composicao or (composicao_financiada() if modalidade == "financiado" else composicao_a_vista())
        return self.ok(pid, "proposta_aceita", {"modalidade": modalidade, "composicao": comp})

    def processo_em_andamento(self, modalidade: str = "financiado", *, contrato_aberto: bool = False, **over: Any) -> str:
        pid = self.registrar(**over)
        self.aceitar(pid, modalidade, over.get("composicao"))          # the accepted terms are the proposal's own when the test names them
        if contrato_aberto:
            self.abrir_contrato(pid)
        return pid

    def documentar(self, pid: str, *, org: str = ORG, menos: tuple[str, ...] = (), etapas: tuple[str, ...] = ("nova", "em_negociacao", "documentos", "contrato")) -> None:
        """Every required document of these stages IN the system (a confirmed upload each; data rows marked), as the upload route records them.
        A row that is already answered is left as it is, so calling it twice adds nothing."""
        from app.modules.processos.documentos_etapas import checklist

        eventos = []
        for e in checklist(self.servico.carregar(org, pid), hoje=self.servico.hoje()):
            for i in e["itens"]:
                if e["etapa"] in etapas and not i["opcional"] and i["chave"] not in menos and not i["documento_ids"] and i["situacao"] != "nao_se_aplica":
                    eventos.append(NewEvent("documento_marcado", {"categoria": i["chave"], "parte": i["parte"], "situacao": "recebido"}, metadata={"actor_id": GILSON})
                                   if i["dado"] else
                                   NewEvent("documento_anexado", {"documento_id": str(uuid.uuid4()), "parte": i["parte"], "tipo": i["tipo"], "categoria": i["chave"]},
                                            metadata={"actor_id": GILSON}))
        assert not eventos or self.es.append(org, "processo_venda", pid, eventos, expected_version=ANY_VERSION).status == "ok"

    def abrir_contrato(self, pid: str) -> None:
        """rev10: the contract opens on the certidoes; the text is written once they are issued and approved."""
        self.ok(pid, "certidoes_do_contrato_emitidas", {"trilha": "contrato"})
        self.ok(pid, "certidoes_do_contrato_aprovadas", {"trilha": "contrato"})


def amanha(dias: int = 1) -> str:
    # the service's own calendar day (Sao Paulo), never the runner's: on a UTC runner after 21h local they differ by one
    return (datetime.now(ZoneInfo("America/Sao_Paulo")).date() + timedelta(days=dias)).isoformat()


def composicao_financiada(**over: Any) -> dict[str, Any]:
    """1.000.000,00 = sinal 50.000 + entrada 150.000 + FGTS 50.000 + financiamento 750.000 (integer centavos)."""
    base = {"valor_proposto_centavos": 100_000_000, "sinal": {"valor_centavos": 5_000_000, "vencimento": "ate_48h"},
            "entradas": [{"valor_centavos": 15_000_000, "marco": "na_assinatura"}], "fgts_centavos": 5_000_000,
            "saldo": {"valor_centavos": 75_000_000, "via": "financiamento_bancario"}, "banco": "caixa", "credito_aprovado_origem": "app_do_banco"}
    base.update(over)
    return base


def composicao_a_vista(**over: Any) -> dict[str, Any]:
    base = {"valor_proposto_centavos": 100_000_000, "sinal": {"valor_centavos": 10_000_000, "vencimento": "na_assinatura"}, "entradas": [],
            "fgts_centavos": 0, "saldo": {"valor_centavos": 90_000_000, "via": "escritura"}}
    base.update(over)
    return base


def proposta(**over: Any) -> dict[str, Any]:
    base = {"caso_id": CASO, "imovel_codigo": "AP001", "comprador_nome": "Maria Compradora", "forma": "financiado", "validade": amanha(10),
            "condicoes": "Aceita mobília", "composicao": composicao_financiada()}
    base.update(over)
    return base


@pytest.fixture
def mundo() -> Mundo:
    return Mundo()
