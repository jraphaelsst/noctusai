"""Open a conversation with one person and send to them from the chat window.

`abrir_conversa` answers what the window needs before the first keystroke: the line it will send on (and why), the chat
id whose stored history it shows, the opt-out state of the person, and -- on Julia's line -- whether Julia is answering
or paused there.

`enviar` is the send: resolve the line -> refuse an opted-out person (the reason is returned, a refusal is recorded) ->
WAHA `sendText` (paced by the seed `rate_limit` bucket inside the WAHA client) -> store it through the ONE storage seam
-> on Julia's line, PAUSE Julia in that conversation through the existing takeover (`julia_thread_service.tomada_humana`:
the human message joins agents' thread and the participant is paused, actor = the sender) -> tell the realtime stream ->
append the send ledger. Never logs message content.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Callable, Optional
from uuid import UUID

import anyio

from noctusai_lib.primitives.exceptions import AppException
from noctusai_lib.primitives.phone import format_phone

from app.modules.whatsapp_chat import repository as repo
from app.modules.whatsapp_chat.contato import Contato
from app.modules.whatsapp_chat.linhas import LinhaResolvida, resolver_linha
from app.services.julia_linha import LinhaIndisponivel

logger = logging.getLogger(__name__)

TEXTO_MAX = 4096
T_CONTATOS_JULIA = "julia_contatos"


@dataclass
class ChatDeps:
    """Every collaborator of the window, injected (the router builds the production ones; tests pass Fakes)."""

    db: Any  # social_wiring-scoped service-role client
    core: Any
    store: Any  # WhatsAppConnectionStore
    waha_factory: Callable[..., Any]
    agents_client_factory: Callable[[UUID], Any]
    message_store_factory: Callable[[UUID], Any]
    chat_store_factory: Callable[[UUID], Any]
    sdr_resolver: Callable[[UUID], Any]
    linha_log: Any  # the line's seed transition log (repository.linha_log)
    bus: Any = None


async def _linha(deps: ChatDeps, org: UUID, user_id: str) -> LinhaResolvida:
    return await resolver_linha(
        db=deps.db, store=deps.store, log=deps.linha_log, org_id=org, user_id=user_id, waha_factory=deps.waha_factory,
        sdr_resolver=deps.sdr_resolver,
    )


def _contato_julia_id(db: Any, org: UUID, chat_ids: list[str]) -> Optional[str]:
    """The Julia contato of this person on any of the org's lines (the opt-out lives on it), or None."""
    from app.services.julia_agente_service import chat_aliases

    aliases: set[str] = set()
    for c in chat_ids:
        aliases |= chat_aliases(c)
    rows = (
        db.table(T_CONTATOS_JULIA).select("id").eq("org_id", str(org)).in_("chat_id", sorted(aliases)).limit(1).execute().data
        or []
    )
    return str(rows[0]["id"]) if rows else None


async def _opt_out(deps: ChatDeps, org: UUID, contato: Contato, chat_id: str) -> dict[str, Any]:
    from app.services import julia_opt_out_service

    candidatos = list(dict.fromkeys([chat_id, *contato.chat_ids_candidatos()]))
    contato_id = await anyio.to_thread.run_sync(lambda: _contato_julia_id(deps.db, org, candidatos))
    estado = await julia_opt_out_service.estado_do_contato(deps.agents_client_factory(org), contato_id)
    return estado


async def _chat_id(deps: ChatDeps, org: UUID, linha: LinhaResolvida, contato: Contato) -> tuple[str, Any]:
    chat_store = deps.chat_store_factory(org)
    existente = await anyio.to_thread.run_sync(
        lambda: repo.chat_existente(chat_store, connection_id=linha.connection_id, candidatos=contato.chat_ids_candidatos())
    )
    return existente or contato.chat_id, chat_store


def _agent_key(linha: LinhaResolvida) -> str:
    from app.services.julia_agente_service import DEFAULT_AGENT_KEY

    return getattr(linha.connection, "agente_leads_key", None) or DEFAULT_AGENT_KEY


def _contato_dict(contato: Contato) -> dict[str, Any]:
    return {
        "tipo": contato.tipo, "ref": contato.ref, "nome": contato.nome, "telefone": contato.telefone,
        "telefone_exibicao": format_phone(contato.telefone, fallback=contato.telefone),
    }


def _sem_linha(exc: LinhaIndisponivel) -> AppException:
    return AppException(
        "sem_linha", "A organização ainda não tem uma linha de WhatsApp disponível para enviar.", status_code=409,
        details={"motivo": exc.motivo},
    )


async def abrir_conversa(deps: ChatDeps, *, org_id: UUID, user_id: str, contato: Contato) -> dict[str, Any]:
    from app.services import julia_thread_service

    try:
        linha = await _linha(deps, org_id, user_id)
    except LinhaIndisponivel as exc:
        raise _sem_linha(exc) from exc
    chat_id, chat_store = await _chat_id(deps, org_id, linha, contato)
    opt_out = await _opt_out(deps, org_id, contato, chat_id)
    julia: Optional[dict[str, Any]] = None
    if linha.e_linha_da_julia:
        julia = await julia_thread_service.estado_da_conversa(
            deps.agents_client_factory(org_id), chat_store, connection_id=linha.connection_id, chat_id=chat_id,
            agent_key=_agent_key(linha),
        )
    return {
        "contato": _contato_dict(contato), "frente": contato.frente, "chat_id": chat_id, "connection_id": str(linha.connection_id),
        "linha": linha.as_dict(), "opt_out": opt_out, "julia": julia,
    }


async def _pausar_julia(deps: ChatDeps, org: UUID, linha: LinhaResolvida, chat_store: Any, *, chat_id: str, texto: str,
                        provider_message_id: Optional[str], user_id: str) -> bool:
    """The existing human-takeover: append the human message to agents' thread and pause the participant (actor = the
    sender). Returns whether Julia is paused now. Never raises: the message is already out."""
    from app.services import julia_contatos_service, julia_thread_service

    try:
        autor = await anyio.to_thread.run_sync(lambda: julia_thread_service.autor_para(deps.db, deps.core, org, user_id))
        resultado = await julia_thread_service.tomada_humana(
            deps.agents_client_factory(org), chat_store, connection_id=linha.connection_id, chat_id=chat_id,
            agent_key=_agent_key(linha), texto=texto, provider_message_id=provider_message_id, autor_user_id=user_id,
            autor={"nome": autor["nome"], "papel": autor["papel"]} if autor else None,
        )
    except Exception as exc:
        logger.error("whatsapp_chat: Julia pause failed conn=%s (%s; the message IS sent)", linha.connection_id, type(exc).__name__)
        return False
    if resultado != "pausado":
        logger.info("whatsapp_chat: nothing to pause at agents conn=%s (%s)", linha.connection_id, resultado)
        return False
    try:  # a pause invalidates every job queued for this contato (same rule as the Conversas toggle)
        await anyio.to_thread.run_sync(
            lambda: julia_contatos_service.bump_gen_do_chat(deps.db, org, linha.connection_id, chat_id)
        )
    except Exception as exc:
        logger.error("whatsapp_chat: gen bump on pause failed conn=%s (%s; agents HAS the pause)", linha.connection_id,
                     type(exc).__name__)
    return True


async def _publicar(deps: ChatDeps, linha: LinhaResolvida, *, chat_id: str, stored: Any, summary: Any, pausada: bool) -> None:
    from app.services.whatsapp_realtime import EVENT_CHAT_UPSERT, EVENT_MESSAGE_NEW, publish_whatsapp_event

    if deps.bus is None:
        return
    await publish_whatsapp_event(
        deps.bus, connection_id=linha.connection_id, event=EVENT_MESSAGE_NEW,
        payload={"chat_id": chat_id, "message": stored.as_message_dto()},
    )
    payload = summary.as_dict() if summary is not None else {"chat_id": chat_id}
    if pausada:
        payload = {**payload, "agente_pausado": True}
    await publish_whatsapp_event(deps.bus, connection_id=linha.connection_id, event=EVENT_CHAT_UPSERT, payload=payload)


async def enviar(deps: ChatDeps, *, org_id: UUID, user: Any, contato: Contato, texto: str) -> dict[str, Any]:
    from app.services import julia_conversas_service
    from app.services.julia_envio_gate import registrar_bloqueio_opt_out
    from app.schemas.whatsapp import extract_waha_message_id

    user_id = str(getattr(user, "id", "") or "")
    texto = (texto or "").strip()
    if not texto:
        raise AppException("texto_vazio", "Escreva uma mensagem antes de enviar.", status_code=422)
    if len(texto) > TEXTO_MAX:
        raise AppException("texto_longo", f"A mensagem passa de {TEXTO_MAX} caracteres.", status_code=422)
    ledger = {"user_id": user_id, "contato_tipo": contato.tipo, "contato_ref": contato.ref, "frente": contato.frente}

    def _anotar(**campos: Any) -> Any:
        return anyio.to_thread.run_sync(lambda: repo.registrar_envio(deps.db, org_id, **ledger, **campos))

    try:
        linha = await _linha(deps, org_id, user_id)
    except LinhaIndisponivel as exc:
        await _anotar(resultado="sem_linha")
        raise _sem_linha(exc) from exc
    rota = {"linha": linha.tipo, "motivo_linha": linha.motivo, "connection_id": linha.connection_id}
    chat_id, chat_store = await _chat_id(deps, org_id, linha, contato)

    opt_out = await _opt_out(deps, org_id, contato, chat_id)
    if opt_out.get("opt_out_ativo"):
        await anyio.to_thread.run_sync(lambda: registrar_bloqueio_opt_out(
            deps.db, org_id, opt_out.get("lead_ref"), "janela_whatsapp", "opt_out", linha.connection_id))
        await _anotar(resultado="bloqueado_opt_out", **rota)
        raise AppException(
            "contato_opt_out",
            "Este contato pediu para não receber mensagens (opt-out). O envio foi bloqueado.",
            status_code=409,
            details={"opt_out_em": opt_out.get("opt_out_em"), "motivo": opt_out.get("motivo"), "origem": opt_out.get("origem")},
        )

    if linha.e_linha_da_julia:
        # same as a Conversas reply on a Julia line: the attendant's name when Conhecimento `exibir_atendente` is on
        texto = await anyio.to_thread.run_sync(lambda: julia_conversas_service.prefixar_atendente(deps.db, org_id, user, texto))
    client = deps.waha_factory(base_url=linha.connection.base_url or None, api_key=linha.connection.api_key,
                               session=linha.connection.session_name)
    try:
        result = await client.send_text(chat_id, texto)
    except Exception as exc:
        logger.error("whatsapp_chat: WAHA send failed conn=%s (%s)", linha.connection_id, type(exc).__name__)
        await _anotar(resultado="falha_envio", **rota)
        raise AppException("waha_send_failed", "Não foi possível enviar pelo WhatsApp agora. Tente novamente.",
                           status_code=503) from exc
    provider_message_id = extract_waha_message_id(result) if isinstance(result, dict) else None

    message_store = deps.message_store_factory(org_id)
    try:
        stored, summary = await anyio.to_thread.run_sync(lambda: repo.gravar_mensagem_enviada(
            message_store, chat_store, connection_id=linha.connection_id, chat_id=chat_id, texto=texto,
            provider_message_id=provider_message_id,
        ))
    except Exception as exc:
        # the message IS out on WhatsApp; the webhook echo will store it (origem decides the takeover there)
        logger.error("whatsapp_chat: sent message not stored conn=%s (%s)", linha.connection_id, type(exc).__name__)
        await _anotar(resultado="enviado", **rota)
        raise AppException("mensagem_nao_gravada", "A mensagem foi enviada, mas ainda não aparece no histórico.",
                           status_code=503) from exc

    pausada = False
    if linha.e_linha_da_julia:
        pausada = await _pausar_julia(deps, org_id, linha, chat_store, chat_id=chat_id, texto=texto,
                                      provider_message_id=provider_message_id, user_id=user_id)
    await _publicar(deps, linha, chat_id=chat_id, stored=stored, summary=summary, pausada=pausada)
    await _anotar(resultado="enviado", mensagem_id=stored.id, julia_pausada=pausada if linha.e_linha_da_julia else None, **rota)
    return {
        "mensagem": stored.as_message_dto(), "chat_id": chat_id, "connection_id": str(linha.connection_id),
        "linha": linha.as_dict(), "julia_pausada": pausada,
    }


def _linha_publica(row: dict[str, Any]) -> dict[str, Any]:
    """A line as an inbox shows it (config + health; never a credential)."""
    return {k: row.get(k) for k in (
        "id", "user_id", "container", "session", "connection_id", "rotulo", "frente", "ativo", "saude", "saude_status",
        "saude_verificada_em",
    )}


async def caixa(deps: ChatDeps, *, org_id: UUID, user_id: str, frente: str) -> dict[str, Any]:
    """An area's INBOX: its configured lines (data-driven -- every `whatsapp_linhas` row with this frente) and, when
    none is usable yet, the fallback: the conversations THIS user started from the area on the SDR line."""
    linhas = await anyio.to_thread.run_sync(lambda: repo.linhas_da_frente(deps.db, org_id, frente))
    em_uso = [l for l in linhas if l.get("ativo") and l.get("connection_id")]
    fallback: Optional[dict[str, Any]] = None
    if not em_uso:
        fallback = await _fallback_da_caixa(deps, org_id, user_id, frente)
    return {"frente": frente, "linhas": [_linha_publica(l) for l in linhas], "configurada": bool(em_uso),
            "fallback": fallback}


async def _fallback_da_caixa(deps: ChatDeps, org: UUID, user_id: str, frente: str) -> dict[str, Any]:
    try:
        sdr = await anyio.to_thread.run_sync(lambda: deps.sdr_resolver(org))
    except LinhaIndisponivel as exc:
        return {"connection_id": None, "rotulo": None, "motivo": exc.motivo, "chats": []}
    conn_id = sdr.connection.id
    envios = await anyio.to_thread.run_sync(
        lambda: repo.envios_sdr_da_caixa(deps.db, org, user_id=user_id, frente=frente)
    )
    envios = [e for e in envios if str(e.get("connection_id")) == str(conn_id) and e.get("mensagem_id")]
    chat_de = await anyio.to_thread.run_sync(
        lambda: repo.chats_das_mensagens(deps.db, org, [str(e["mensagem_id"]) for e in envios])
    )
    chat_store = deps.chat_store_factory(org)
    vistos: dict[str, dict[str, Any]] = {}
    for e in envios:  # newest first: the first row of a chat names its subject
        chat_id = chat_de.get(str(e["mensagem_id"]))
        if not chat_id or chat_id in vistos:
            continue
        resumo = await anyio.to_thread.run_sync(
            lambda c=chat_id: repo.resumo_do_chat(chat_store, connection_id=conn_id, chat_id=c)
        )
        if resumo is None:
            continue
        vistos[chat_id] = {**resumo, "contato_tipo": e["contato_tipo"], "contato_ref": e["contato_ref"]}
    chats = sorted(vistos.values(), key=lambda c: c.get("last_message_at") or "", reverse=True)
    return {"connection_id": str(conn_id), "rotulo": getattr(sdr.connection, "label", None) or "Linha da Julia (SDR)",
            "motivo": None, "chats": chats}


__all__ = ["ChatDeps", "TEXTO_MAX", "abrir_conversa", "caixa", "enviar"]
