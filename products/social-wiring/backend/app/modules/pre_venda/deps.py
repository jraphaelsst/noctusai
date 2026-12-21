"""DI seams + the two-hop door of the pre_venda API: the SAME door as `/api/assistant/processos` (platform `noc_` token with a `processos:*`
scope + the signed user assertion, `app.modules.processos.assertion` / `deps` reused, never copied). SW resolves the role itself from the
trusted rows (org membership + `pre_venda_papeis`); nothing the BFF says is believed."""
from __future__ import annotations

from functools import lru_cache
from typing import Any, Callable

from fastapi import Depends, Request
from fastapi.concurrency import run_in_threadpool

from noctusai_lib.api.auth._blocking import run_parallel
from noctusai_lib.api.auth.session import AuthContext
from noctusai_lib.domain.event_store import make_event_store

from app.dependencies import get_auth_context, get_core_client, get_scoped_admin_client
from app.modules.processos.assertion import AssertionVerifier
from app.modules.processos.deps import SCOPE_READ, SCOPE_UMBRELLA, SCOPE_WRITE, _hop1, get_storage, get_verifier, guarda_hop1  # noqa: F401
from app.modules.processos.identidade import SupabaseIdentidade

from app.relogio import relogio_do_ambiente

from .documentos import DocumentoLeadServico
from .domain import Caller
from .errors import DomainError
from .fontes import SupabaseFontes
from .repo import SupabaseRepo
from .service import PreVendaServico
from .vendedores import VendedoresDoLead


@lru_cache(maxsize=1)
def _servico_real() -> PreVendaServico:
    client = get_scoped_admin_client("social_wiring")
    from app.modules.processos import deps as venda
    from app.modules.processos.caixas import SupabaseCaixas
    from app.modules.processos.repo import SupabaseProcessoRepo

    return PreVendaServico(store=make_event_store("supabase", client=client), repo=SupabaseRepo(client), identidade=SupabaseIdentidade(get_core_client()),
                           fontes=SupabaseFontes(client), clock=relogio_do_ambiente(), processos_repo=SupabaseProcessoRepo(client),
                           caixas=SupabaseCaixas(client), guardar_da_venda=lambda org, pid, por: venda.get_servico().guardar_nas_caixas(org, pid, por))


def get_servico() -> PreVendaServico:
    """DI seam: the application service over the real stores."""
    return _servico_real()


def get_documentos(svc: PreVendaServico = Depends(get_servico), storage: Any = Depends(get_storage)) -> DocumentoLeadServico:
    """DI seam: the lead documents over the same service + the private blob store the sale's documents use."""
    return DocumentoLeadServico(svc, storage, svc.processos_repo)


def get_vendedores(svc: PreVendaServico = Depends(get_servico)) -> VendedoresDoLead:
    """DI seam: the sellers of a lead's imóvel over the same service, the scoped client and the org's own Vista adapter."""
    from app.services.vista_credenciais import adapter_ou_none

    return VendedoresDoLead(svc, get_scoped_admin_client("social_wiring"), adapter_ou_none)


def require_assistant_bff(scope: str) -> Callable[..., Any]:
    escopos = (SCOPE_UMBRELLA, SCOPE_READ if scope == "read" else SCOPE_WRITE)

    async def _dep(request: Request, ctx: AuthContext = Depends(get_auth_context), verifier: AssertionVerifier = Depends(get_verifier),
                   svc: PreVendaServico = Depends(get_servico)) -> Caller:
        _hop1(ctx, escopos)
        org = str(ctx.org_id)
        corpo = await request.body()
        query = request.url.query
        a = verifier.verify(request.headers.get("X-Noctus-User-Assertion"), method=request.method,
                            path_with_query=request.url.path + (f"?{query}" if query else ""), body=corpo, org_id=org)
        # The membership, the stored roles and the person are independent reads: at the same time (every one still made on EVERY request:
        # nothing is cached beyond the request, so a removed member or a revoked role is refused on the very next call).
        membro, guardados, pessoas = await run_in_threadpool(
            run_parallel,
            lambda: svc.identidade.membro(org, a.user_id),
            lambda: svc.repo.ler_papeis(org, a.user_id),
            lambda: svc.identidade.pessoas(org, [a.user_id]))
        if membro is None:
            raise DomainError(403, "usuario_inativo", "Usuário sem acesso.")
        return svc.caller_de(org, a.user_id, membro, guardados, pessoas)

    return _dep


LER = require_assistant_bff("read")
ESCREVER = require_assistant_bff("write")
