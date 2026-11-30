"""`/api/whatsapp-chat` -- the floating WhatsApp chat window (slice sw-whatsapp-chat-janela). Tier `org`.

  POST /api/whatsapp-chat/conversa        any member   body {contato}          -> {data: Conversa}
  POST /api/whatsapp-chat/enviar          any member   body {contato, texto}   -> {data: Envio}   (201)
  GET  /api/whatsapp-chat/caixas/{frente} any member                           -> {data: Caixa}
  GET  /api/whatsapp-chat/linhas          owner/admin                          -> {data: [Linha]}
  PUT  /api/whatsapp-chat/linhas/{user}   owner/admin  body {container, session, connection_id?, rotulo?, frente?, ativo}

`conversa` / `enviar` take an optional `frente` (the area the window was opened from, e.g. the Juridico inbox); the
inbox `Caixa` = `{frente, configurada, linhas: [Linha], fallback: {connection_id, rotulo, motivo, chats} | null}` --
data-driven: every line row with that frente IS the inbox; with none usable, `fallback.chats` are MY conversations from
that area that went out on the SDR line.

`contato` = `{tipo: lead|cliente|corretor, ref, nome?, telefone}`; the phone travels in the BODY (never in a URL, so it
never lands in an access log). History is read with the connection's existing `GET /api/whatsapp/connections/{c}/chats/
{chat}/messages` + its SSE stream (`connection_id` + `chat_id` come back in `Conversa`); resuming Julia is the existing
`PATCH .../chats/{chat}/agente` (owner/admin).

Frente: the given area, else a lead is `leads_followup` and a cliente / corretor `central_demandas` (returned on every answer and recorded on
the send ledger). No session -> strict 401; the org is the session's selected org, never a parameter. Errors
(`{error: {code, message, details}}`): 422 `telefone_invalido` / `texto_vazio` / `texto_longo` / VALIDATION_ERROR;
409 `contato_opt_out` (details: opt_out_em, motivo, origem) / `sem_linha`; 503 `waha_send_failed` / `mensagem_nao_gravada` (edge-safe upstream status); 422 `usuario_desconhecido` / `conexao_desconhecida` on PUT /linhas; 403 not owner/admin.
"""
# No `from __future__ import annotations`: FastAPI body/param models are resolved from the signature (+ @limiter.limit).
from typing import Any, Literal, Optional
from uuid import UUID

from fastapi import Depends, Request
from pydantic import Field

from noctusai_lib.api import StrictHttpModel
from noctusai_lib.api.access_tiers import make_router
from noctusai_lib.api.auth.session import require_org_admin_for
from noctusai_lib.primitives.exceptions import AppException

from app.config import SocialWiringSettings
from app.dependencies import coerce_org_uuid, get_core_client, get_current_user_org, get_scoped_admin_client, get_settings
from app.modules.whatsapp_chat import repository as repo
from app.modules.whatsapp_chat import service as svc
from app.modules.whatsapp_chat.contato import Frente, TelefoneInvalido, contato_de
from app.rate_limit import limiter
from app.routers.whatsapp_connections_router import (
    get_agents_client_factory,
    get_chat_store_factory,
    get_connection_store,
    get_message_store_factory,
    get_waha_client_factory,
)
from app.services.julia_linha import linha_da_org
from app.services.whatsapp_connection_store import WhatsAppConnectionStore
from app.services.whatsapp_realtime import get_whatsapp_bus

router = make_router(
    tier="org", guard=get_current_user_org, prefix="/api/whatsapp-chat",
    tags=["whatsapp-chat", "frente:leads_followup", "frente:central_demandas"],
)

#: Inbound ceiling of human sends per client (the outbound WAHA pacing is the seed `rate_limit` "whatsapp" bucket).
ENVIO_RATE_LIMIT = "30/minute"


def get_whatsapp_chat_db() -> Any:
    """DI seam: the `social_wiring`-scoped service-role client (tests override)."""
    return get_scoped_admin_client("social_wiring")


def get_sdr_resolver(store: WhatsAppConnectionStore = Depends(get_connection_store)):
    """DI seam: `org_id -> LinhaDaOrg` -- the org's main SDR line (Julia's), the fallback of every send."""
    return lambda org_id: linha_da_org(org_id, store=store)


def get_linha_log(db: Any = Depends(get_whatsapp_chat_db)) -> Any:
    """DI seam: the line history (the seed transition log over `whatsapp_linhas.saude`)."""
    return repo.linha_log(db)


def get_chat_deps(
    db: Any = Depends(get_whatsapp_chat_db),
    linha_log: Any = Depends(get_linha_log),
    store: WhatsAppConnectionStore = Depends(get_connection_store),
    waha_factory: Any = Depends(get_waha_client_factory),
    agents_client_factory: Any = Depends(get_agents_client_factory),
    message_store_factory: Any = Depends(get_message_store_factory),
    chat_store_factory: Any = Depends(get_chat_store_factory),
    sdr_resolver: Any = Depends(get_sdr_resolver),
    cfg: SocialWiringSettings = Depends(get_settings),
) -> svc.ChatDeps:
    return svc.ChatDeps(
        db=db, core=get_core_client(), store=store, waha_factory=waha_factory,
        agents_client_factory=agents_client_factory, message_store_factory=message_store_factory,
        chat_store_factory=chat_store_factory, sdr_resolver=sdr_resolver, linha_log=linha_log, bus=get_whatsapp_bus(cfg.redis_url),
    )


class ContatoIn(StrictHttpModel):
    tipo: Literal["lead", "cliente", "corretor"]
    ref: str = Field(..., min_length=1, max_length=80)
    nome: Optional[str] = Field(default=None, max_length=200)
    telefone: str = Field(..., min_length=8, max_length=40)


class ConversaIn(StrictHttpModel):
    contato: ContatoIn
    #: the area the window was opened from (an inbox page); omitted -> the subject's kind decides
    frente: Optional[Frente] = None


class EnvioIn(StrictHttpModel):
    contato: ContatoIn
    texto: str = Field(..., max_length=svc.TEXTO_MAX)
    frente: Optional[Frente] = None


class LinhaIn(StrictHttpModel):
    container: str = Field(..., pattern=r"^[a-z0-9][a-z0-9-]{0,62}$")
    session: str = Field(..., pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{0,62}$")
    connection_id: Optional[UUID] = None
    rotulo: Optional[str] = Field(default=None, max_length=80)
    frente: Optional[Frente] = None
    ativo: bool = False


def _contato(c: ContatoIn, frente: Optional[str] = None):
    try:
        return contato_de(c.tipo, c.ref, c.nome, c.telefone, frente)
    except TelefoneInvalido as exc:
        raise AppException("telefone_invalido", "O telefone deste contato não é um número válido.", status_code=422) from exc


def _org_e_usuario(auth: tuple) -> tuple[Any, UUID]:
    user, _token, raw_org = auth
    return user, coerce_org_uuid(raw_org)


@router.post("/conversa")
async def post_conversa(
    payload: ConversaIn, auth: tuple = Depends(get_current_user_org), deps: svc.ChatDeps = Depends(get_chat_deps),
) -> dict[str, Any]:
    """The conversation with one person: the line, the chat id of its stored history, opt-out and Julia state."""
    user, org_id = _org_e_usuario(auth)
    data = await svc.abrir_conversa(deps, org_id=org_id, user_id=str(getattr(user, "id", "")), contato=_contato(payload.contato, payload.frente))
    return {"data": data}


@router.post("/enviar", status_code=201)
@limiter.limit(ENVIO_RATE_LIMIT)
async def post_enviar(
    request: Request, payload: EnvioIn, auth: tuple = Depends(get_current_user_org),
    deps: svc.ChatDeps = Depends(get_chat_deps),
) -> dict[str, Any]:
    """Send a text to the person on the resolved line; on Julia's line Julia is paused in that conversation."""
    user, org_id = _org_e_usuario(auth)
    data = await svc.enviar(deps, org_id=org_id, user=user, contato=_contato(payload.contato, payload.frente), texto=payload.texto)
    return {"data": data}


@router.get("/caixas/{frente}")
async def get_caixa(
    frente: Frente, auth: tuple = Depends(get_current_user_org), deps: svc.ChatDeps = Depends(get_chat_deps),
) -> dict[str, Any]:
    """An area's inbox: its lines (data-driven), or -- none usable yet -- my conversations from it on the SDR line."""
    user, org_id = _org_e_usuario(auth)
    return {"data": await svc.caixa(deps, org_id=org_id, user_id=str(getattr(user, "id", "")), frente=frente)}


def _admin(auth: tuple, request: Optional[Request]) -> tuple[Any, UUID]:
    require_org_admin_for(get_core_client(), auth, request, "As linhas de WhatsApp da equipe")
    return _org_e_usuario(auth)


@router.get("/linhas")
def get_linhas(
    auth: tuple = Depends(get_current_user_org), db: Any = Depends(get_whatsapp_chat_db), request: Request = None,
) -> dict[str, Any]:
    """The org's line config (principal -> container/session/connection, last health)."""
    _user, org_id = _admin(auth, request)
    return {"data": repo.listar_linhas(db, org_id)}


@router.put("/linhas/{user_id}")
def put_linha(
    user_id: UUID, payload: LinhaIn, auth: tuple = Depends(get_current_user_org),
    db: Any = Depends(get_whatsapp_chat_db), store: WhatsAppConnectionStore = Depends(get_connection_store),
    log: Any = Depends(get_linha_log), request: Request = None,
) -> dict[str, Any]:
    """Create / update a principal's line. The connection must be one of the org's own lines."""
    user, org_id = _admin(auth, request)
    if payload.connection_id is not None and store.get_connection(
        connection_id=payload.connection_id, org_id=org_id, decrypt=False
    ) is None:
        raise AppException("conexao_desconhecida", "Essa conexão de WhatsApp não é desta organização.", status_code=422)
    membro = (get_core_client().table("noctus_users").select("id").eq("id", str(user_id)).eq("org_id", str(org_id))
              .limit(1).execute().data)
    if not membro:
        raise AppException("usuario_desconhecido", "Essa pessoa não faz parte desta organização.", status_code=422)
    salvo = repo.salvar_linha(db, log, org_id, user_id, payload.model_dump(), ator_id=str(getattr(user, "id", "")))
    return {"data": salvo}
