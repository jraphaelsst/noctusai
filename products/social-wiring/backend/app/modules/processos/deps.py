"""DI seams + the two-hop door of the processo_venda API (contract § 2): `require_assistant_bff(scope)`.

Hop 1 = the platform service token (`noc_`, issuer `noctus-platform`, scope `processos:*` / `:read` / `:write`) via the seed's
`get_auth_context`; hop 2 = the signed user assertion (`assertion.py`). SW then resolves the user's role/grants ITSELF from the
trusted rows (`identidade.py`) and builds the `Caller`. A valid token with NO assertion is 401 -- there is no "service-only" mode.
Every seam is overridable in tests (`app.dependency_overrides`).
"""
from __future__ import annotations

import base64
import json
import logging
import time
from functools import lru_cache
from typing import Any, Callable, Optional

from fastapi import Depends, Request
from fastapi.concurrency import run_in_threadpool

from noctusai_lib.api.auth._blocking import run_parallel
from noctusai_lib.api.auth.mfa.aal import read_aal
from noctusai_lib.api.auth.session import AuthContext, require_scopes
from noctusai_lib.api.auth.session.token_policy import PLATFORM_TOKEN_ISSUER
from noctusai_lib.domain.event_store import make_event_store
from noctusai_lib.domain.read_cursor import make_read_cursor_store
from noctusai_lib.integrations.storage import make_storage_backend

from app.modules.pre_venda.repo import SupabaseRepo as PreVendaRepo
from app.relogio import relogio_do_ambiente
from app.dependencies import get_admin_client, get_auth_context, get_core_client, get_scoped_admin_client, get_settings

from .assertion import AssertionVerifier, parse_keys
from .atendimentos import SupabaseAtendimentos
from .caixas import SupabaseCaixas
from .leads_das_partes import PartesDaVenda, SupabaseLeadsSW
from .avisos import AvisoService, DryRunStaffLineSender, JuliaStaffLineSender
from .domain import Caller
from .errors import DomainError
from .identidade import SupabaseIdentidade, resolver_papel
from .imoveis_manuais import CadastroImovel, SupabaseCadastroImovel
from .parceiras import Parceiras, SupabaseParceiras
from .repo import SupabaseProcessoRepo
from .service import ProcessoServico
from .vinculo_lead import VinculoDoLead
from .documentos import DocumentoServico
from .minuta import MinutaServico
from .extracao import ExtracaoServico, ExtratorFactory
from .minuta_gerada import GeradorMinuta, imovel_por_codigo

logger = logging.getLogger(__name__)

SCOPE_UMBRELLA = "processos:*"
SCOPE_READ, SCOPE_WRITE = "processos:read", "processos:write"
AAL2_MAX_AGE_S = 600
_AMR_FACTORS = {"totp", "mfa/totp", "webauthn", "phone", "sms"}


# --------------------------------------------------------------------------- seams (tests override these)


@lru_cache(maxsize=1)
def _servico_real() -> ProcessoServico:
    settings = get_settings()
    client = get_scoped_admin_client("social_wiring")
    repo = SupabaseProcessoRepo(client)
    identidade = SupabaseIdentidade(get_core_client())
    if getattr(settings, "processos_avisos_mode", "dry_run") == "real":
        from app.services import julia_linha_equipe

        sender: Any = JuliaStaffLineSender(julia_linha_equipe.construir_servicos)
    else:
        sender = DryRunStaffLineSender()
    store =make_event_store("supabase", client=client)
    pre_venda = PreVendaRepo(client)
    return ProcessoServico(store=store, cursor=make_read_cursor_store("supabase", client=client),
                           repo=repo, identidade=identidade, avisos=AvisoService(repo, identidade, sender),
                           lead=VinculoDoLead(store, lambda org: int((pre_venda.ler_config(org) or {}).get("versao") or 0)),
                           atendimentos=SupabaseAtendimentos(client), leads_sw=SupabaseLeadsSW(client, _storage_real()), caixas=SupabaseCaixas(client),
                           ler_no_card=ler_no_card(client), clock=relogio_do_ambiente())


def ler_no_card(client: Any) -> Callable[[str, str, str, str], None]:
    """`(org, cliente_id, box document id, tipo)` -> the card reads a sale file just filed in the person's box, in the background, through the
    card's ONE extraction seam (`card_hub.extracao.registry.extrair`: the org's budget, provenance, conflicts) -- only a tipo the card reads
    and only a box row never read (a file already in the box was read there). A run that dies is the card's hourly sweep's to recover."""
    import asyncio
    import threading
    from uuid import UUID

    def disparar(org_id: str, cliente_id: str, documento_id: str, tipo: str) -> None:
        from app.modules.card_hub import deps as card_deps
        from app.modules.card_hub.extracao import registry

        if not registry.deve_extrair(tipo):
            # NOC-REMEDIATE[card-le-tipos-da-venda]: the card does not read the sale's generic slots (`documento_identidade`,
            # `certidao_estado_civil`); the sale's own reading (extracao.py) supplies the contract. Destination: the card's capacidades
            # learning these tipos (card_hub.proveniencia) -- 2026-12-26
            return
        linhas = (client.table("cliente_documentos").select("id,extracao_status").eq("org_id", org_id).eq("id", documento_id).limit(1)
                  .execute().data) or []
        if not linhas or linhas[0].get("extracao_status") is not None:
            return

        def rodar() -> None:
            try:
                asyncio.run(registry.extrair(tipo, client, _storage_real(), UUID(org_id), UUID(cliente_id), UUID(documento_id),
                                             extractor_factory=card_deps.get_identity_extractor_factory(),
                                             cep_lookup=card_deps.get_cep_lookup_adapter()))
            except Exception:  # noqa: BLE001 -- the row stays unread; the card's hourly sweep reads it (logged loudly)
                logger.exception("processos: card reading of box file %s failed (org %s)", documento_id, org_id)

        threading.Thread(target=rodar, name="processos-card-leitura", daemon=True).start()

    return disparar


def get_servico() -> ProcessoServico:
    """DI seam: the application service over the real stores."""
    return _servico_real()


@lru_cache(maxsize=1)
def _storage_real() -> Any:
    return make_storage_backend(kind="supabase", client=get_admin_client())


def get_cadastro_imovel() -> CadastroImovel:
    """DI seam: the manual property registration (the existing captação service, behind this module's door)."""
    return SupabaseCadastroImovel(get_scoped_admin_client("social_wiring"))


def get_parceiras() -> Parceiras:
    """DI seam: the partner agencies list (migration 420), behind this module's door."""
    return SupabaseParceiras(get_scoped_admin_client("social_wiring"))


def get_storage() -> Any:
    """DI seam: the private blob store (the seed `StorageBackend`; bucket `social-wiring-documentos`)."""
    return _storage_real()


def get_corretores() -> Any:
    """DI seam: the org's broker roster (`lead_corretores`), read through the lead's sources -- one reader, one roster for both flows."""
    from app.modules.pre_venda.fontes import SupabaseFontes

    return SupabaseFontes(get_scoped_admin_client("social_wiring"))


def get_documentos(svc: ProcessoServico = Depends(get_servico), storage: Any = Depends(get_storage),
                   corretores: Any = Depends(get_corretores)) -> DocumentoServico:
    return DocumentoServico(svc, storage, corretores)


def get_partes(svc: ProcessoServico = Depends(get_servico)) -> PartesDaVenda:
    """The reads of each party's Social Wiring lead (search, links in force, the files SW holds for them)."""
    return PartesDaVenda(svc)


def get_minuta(svc: ProcessoServico = Depends(get_servico)) -> MinutaServico:
    return MinutaServico(svc)


def get_extrator_factory() -> ExtratorFactory:
    """The card_hub's extractor factory, unchanged: the org's own vision provider + key, budget and `ai_usage` (the billing path)."""
    from app.modules.card_hub.deps import _build_identity_extractor

    return lambda org_id, tipo: _build_identity_extractor(org_id, tipo)


def get_orcamento_extracao() -> Any:
    """The product's ONE per-org monthly extraction budget (seed document_extraction organ, wired once in card_hub)."""
    from app.modules.card_hub.extracao.orcamento import get_orcamento

    return get_orcamento()


def get_eventos_extracao() -> Any:
    """The organ's append-only transition log (`social_wiring.document_extraction_events`, migration 421)."""
    from noctusai_lib.domain.document_extraction import make_event_log

    client = get_scoped_admin_client("social_wiring")
    return make_event_log("table", table=lambda nome: client.table(nome))


def get_extracao(svc: ProcessoServico = Depends(get_servico), storage: Any = Depends(get_storage),
                 factory: ExtratorFactory = Depends(get_extrator_factory), orcamento: Any = Depends(get_orcamento_extracao),
                 eventos: Any = Depends(get_eventos_extracao)) -> ExtracaoServico:
    return ExtracaoServico(svc, storage, factory, orcamento=orcamento, eventos=eventos)


def get_gerador_minuta(svc: ProcessoServico = Depends(get_servico)) -> GeradorMinuta:
    """The card_hub contract generator over the processo's data: the card's imóvel loader + its real DOCX adapter and policy."""
    from app.modules.card_hub.contrato_gerador.deps import get_contrato_docx_adapter, get_politica_contrato

    return GeradorMinuta(svc, carregar_imovel=imovel_por_codigo(lambda: get_scoped_admin_client("social_wiring")),
                         adapter=get_contrato_docx_adapter(), politica=get_politica_contrato())


_AVISO_SEM_CHAVES: set[str] = set()


def construir_verifier(raw_keys: str) -> AssertionVerifier:
    """The verifier over `ASSISTANT_BFF_PUBLIC_KEYS`. An EMPTY set shuts the door (every assertion is 401) -- say so, once, loudly."""
    keys = parse_keys(raw_keys or "")
    if not keys and "x" not in _AVISO_SEM_CHAVES:
        _AVISO_SEM_CHAVES.add("x")
        logger.error("processos: ASSISTANT_BFF_PUBLIC_KEYS is empty -- /api/assistant/processos answers 401 to every request until a BFF key is registered")
    return AssertionVerifier(keys)


@lru_cache(maxsize=1)
def _verifier_real() -> AssertionVerifier:
    return construir_verifier(getattr(get_settings(), "assistant_bff_public_keys", "") or "")


def get_verifier() -> AssertionVerifier:
    """DI seam: the assertion verifier (keys by `kid` from the product setting `ASSISTANT_BFF_PUBLIC_KEYS`)."""
    return _verifier_real()


def verificar_aal2(user_jwt: str, user_id: str, *, agora: Optional[float] = None) -> bool:
    """§ 2.4: the forwarded Supabase access token proves AAL2 -- validated by the auth provider (`auth.get_user`), bound to the
    same `sub`, `aal == aal2` and an MFA factor verified within 10 minutes (the `amr` timestamps). Fails CLOSED on anything odd."""
    try:
        user = get_admin_client().auth.get_user(user_jwt).user
        if user is None or str(user.id) != str(user_id) or read_aal(user_jwt, validated_user=user) != "aal2":
            return False
        payload = user_jwt.split(".")[1]
        claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        stamps = [int(e["timestamp"]) for e in claims.get("amr") or [] if str(e.get("method")) in _AMR_FACTORS and e.get("timestamp")]
        return bool(stamps) and (agora if agora is not None else time.time()) - max(stamps) <= AAL2_MAX_AGE_S
    except Exception as exc:  # noqa: BLE001 -- unverifiable == not AAL2 (the gate then answers 403 aal2_obrigatorio)
        logger.warning("processos: AAL2 not verifiable (%s)", type(exc).__name__)
        return False


def get_aal2_verifier() -> Callable[[str, str], bool]:
    """DI seam: `(user_jwt, user_id) -> bool`."""
    return verificar_aal2


# --------------------------------------------------------------------------- the door


def _hop1(ctx: AuthContext, escopos: tuple[str, ...]) -> AuthContext:
    if ctx.caller_kind != "product":                    # a person's cookie/JWT alone never reaches this API
        raise DomainError(401, "token_invalido")
    if not any(s in (ctx.scopes or []) for s in escopos):
        raise DomainError(403, "scope_missing", "Credencial sem permissão para esta rota.")
    if ctx.issuer != PLATFORM_TOKEN_ISSUER:
        raise DomainError(403, "issuer_not_allowed", "Emissor da credencial não permitido.")
    if ctx.org_id is None:
        raise DomainError(403, "scope_missing", "Credencial sem organização.")
    return ctx


async def guarda_hop1(ctx: AuthContext = Depends(require_scopes(get_auth_context=get_auth_context, restrict="product_only"))) -> AuthContext:
    """Router-level guard (hop 1): a platform-issued PRODUCT token (a person's session never passes) carrying SOME processos scope;
    each route then asks for its own: `processos:read|*` for reads, `processos:write|*` for writes."""
    return _hop1(ctx, (SCOPE_UMBRELLA, SCOPE_READ, SCOPE_WRITE))


def require_assistant_bff(scope: str) -> Callable[..., Any]:
    """The full door for one route: `scope` is `"read"` (GET) or `"write"` (commands). Returns the resolved `Caller`."""
    escopos = (SCOPE_UMBRELLA, SCOPE_READ if scope == "read" else SCOPE_WRITE)

    async def _dep(request: Request, ctx: AuthContext = Depends(get_auth_context), verifier: AssertionVerifier = Depends(get_verifier),
                   svc: ProcessoServico = Depends(get_servico), aal2: Callable[[str, str], bool] = Depends(get_aal2_verifier)) -> Caller:
        _hop1(ctx, escopos)
        org = str(ctx.org_id)
        corpo = await request.body()
        query = request.url.query
        a = verifier.verify(request.headers.get("X-Noctus-User-Assertion"), method=request.method,
                            path_with_query=request.url.path + (f"?{query}" if query else ""), body=corpo, org_id=org)
        user_jwt = request.headers.get("X-Noctus-User-Jwt")
        # The three checks of the door are independent reads, so they run at the same time (the wall time is the slowest one, not the sum);
        # every one is still made on EVERY request -- nothing here is cached beyond the request, a revoked role is refused on the next call.
        membro, grants, ok_aal2 = await run_in_threadpool(
            run_parallel,
            lambda: svc.identidade.membro(org, a.user_id),
            lambda: svc.repo.ler_permissoes(org, a.user_id),                       # org-scoped capabilities (F2)
            lambda: bool(user_jwt) and aal2(user_jwt, a.user_id))
        if membro is None:
            raise DomainError(403, "usuario_inativo")
        papel = resolver_papel(membro["papel"], grants)             # org owner => dono; org admin HOLDING processos.dono => dono
        return Caller(user_id=a.user_id, org_id=org, papel=papel, grants=frozenset(grants), aal2=ok_aal2)

    return _dep


LER = require_assistant_bff("read")
ESCREVER = require_assistant_bff("write")
