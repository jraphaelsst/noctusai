"""THE storage seam of the chat window. Every read/write this module does goes through here.

Message bodies: the window WRITES a sent message only through `gravar_mensagem_enviada` (the existing `MessageStore` +
`WhatsAppChatStore`, the same rows Conversas and the webhook write) and READS history only through the connection's
existing messages endpoint. No other copy of a body exists: the send ledger (`whatsapp_chat_envios`) carries ids and
enums, never text or a phone number. The field-level encryption organ wraps THESE functions (and the stores they call)
without touching the router or the service. Nothing here logs message content.

Tables (migration 381): `whatsapp_linhas` (line config per principal) + `whatsapp_linha_events` (the seed transition
log over `whatsapp_linhas.saude`: config changes and health transitions, written ONLY through `linha_log`) +
`whatsapp_chat_envios` (append-only send ledger).
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Iterable, Optional
from uuid import UUID

logger = logging.getLogger(__name__)

T_LINHAS = "whatsapp_linhas"
SCHEMA = "social_wiring"
T_ENVIOS = "whatsapp_chat_envios"

_CAMPOS_LINHA = ("container", "session", "connection_id", "rotulo", "frente", "ativo")
T_MENSAGENS = "conversation_messages"


def _agora() -> str:
    return datetime.now(timezone.utc).isoformat()


# ── line config ─────────────────────────────────────────────────────────────
def linha_do_usuario(db: Any, org_id: UUID | str, user_id: UUID | str) -> Optional[dict[str, Any]]:
    rows = (
        db.table(T_LINHAS).select("*").eq("org_id", str(org_id)).eq("user_id", str(user_id)).limit(1).execute().data
        or []
    )
    return rows[0] if rows else None


def listar_linhas(db: Any, org_id: UUID | str) -> list[dict[str, Any]]:
    return db.table(T_LINHAS).select("*").eq("org_id", str(org_id)).order("created_at").execute().data or []


def linhas_da_frente(db: Any, org_id: UUID | str, frente: str) -> list[dict[str, Any]]:
    """The lines whose INBOX lives in `frente` (the inbox pages are data-driven: a new row is a new inbox)."""
    return (
        db.table(T_LINHAS).select("*").eq("org_id", str(org_id)).eq("frente", frente).order("created_at").execute().data
        or []
    )


def linha_log_config() -> Any:
    """The aggregate rendered in migration 381 (`whatsapp_linha_events` + its RPCs), state = `whatsapp_linhas.saude`."""
    from noctusai_lib.domain.transition_log import TransitionLogConfig

    return TransitionLogConfig(schema=SCHEMA, aggregate="whatsapp_linha", state_table=T_LINHAS, state_column="saude",
                               actor_kinds=("user", "system"))


def linha_log(db: Any) -> Any:
    """The production line history (the seed transition log over the schema-scoped service-role client)."""
    from noctusai_lib.domain.transition_log import make_transition_log

    return make_transition_log("supabase", cfg=linha_log_config(), client=db)


def _registrar(outcome: Any, o_que: str, linha_id: Any) -> None:
    if not getattr(outcome, "ok", False):
        logger.error("whatsapp_chat: line history not written (%s) linha=%s: %s %s", o_que, linha_id,
                     getattr(outcome, "status", "?"), getattr(outcome, "code", None))


def salvar_linha(db: Any, log: Any, org_id: UUID | str, user_id: UUID | str, dados: dict[str, Any], *,
                 ator_id: str) -> dict[str, Any]:
    """Create or update the principal's line. The config change is an event of the line's transition log
    (`linha_configurada`, or `linha_ativada` / `linha_desativada` when the switch moves) and resets the health to
    `desconhecida`: the next send re-probes the session. `dados` keys: container, session, connection_id, rotulo,
    frente, ativo."""
    org, user = str(org_id), str(user_id)
    patch = {k: (str(v) if k == "connection_id" and v is not None else v) for k, v in dados.items() if k in _CAMPOS_LINHA}
    atual = linha_do_usuario(db, org, user)
    resumo = {k: patch.get(k) for k in ("container", "session", "connection_id", "frente", "ativo")}
    if atual is None:
        row = {"org_id": org, "user_id": user, "saude": "desconhecida", **patch}
        salvo = (db.table(T_LINHAS).insert(row).execute().data or [row])[0]
        _registrar(log.record_created(org, {"entity_id": str(salvo["id"])}, data=resumo, actor_id=ator_id), "created",
                   salvo["id"])
        return salvo
    atual = dict(atual)  # the pre-update snapshot: `antes` / `from_state` must not read the row the update moved
    patch.update({"saude_status": None, "saude_verificada_em": None})
    salvo = (
        db.table(T_LINHAS).update(patch).eq("id", atual["id"]).eq("org_id", org).execute().data or [{**atual, **patch}]
    )[0]
    antes, depois = bool(atual.get("ativo")), bool(salvo.get("ativo"))
    tipo = "linha_configurada" if antes == depois else ("linha_ativada" if depois else "linha_desativada")
    outcome = log.transition(org, {"entity_id": str(atual["id"])}, from_state=atual.get("saude"), to_state="desconhecida",
                             event_type=tipo, data=resumo, actor_id=ator_id)
    _registrar(outcome, tipo, atual["id"])
    return {**salvo, "saude": "desconhecida"}


def registrar_saude(db: Any, log: Any, org_id: UUID | str, linha: dict[str, Any], *, saude: str,
                    status: Optional[str]) -> None:
    """Store the last health probe of a line. A change of health is a `saude_alterada` transition (actor `system`,
    compare-and-set: a concurrent probe that already moved it is a logged no-op)."""
    org = str(org_id)
    db.table(T_LINHAS).update({
        "saude_status": (status or None) and str(status)[:40], "saude_verificada_em": _agora(),
    }).eq("id", linha["id"]).eq("org_id", org).execute()
    if linha.get("saude") != saude:
        outcome = log.transition(org, {"entity_id": str(linha["id"])}, from_state=linha.get("saude"), to_state=saude,
                                 event_type="saude_alterada", data={"status": status}, actor_kind="system")
        _registrar(outcome, "saude_alterada", linha["id"])


# ── the send ledger ─────────────────────────────────────────────────────────
def registrar_envio(db: Any, org_id: UUID | str, *, user_id: str, contato_tipo: str, contato_ref: str, frente: str,
                    resultado: str, linha: Optional[str] = None, motivo_linha: Optional[str] = None,
                    connection_id: Optional[UUID | str] = None, mensagem_id: Optional[UUID | str] = None,
                    julia_pausada: Optional[bool] = None) -> None:
    """Append one send attempt (ids + enums only). Bookkeeping: a failure is logged at ERROR and never undoes or blocks
    the send it describes."""
    try:
        db.table(T_ENVIOS).insert({
            "org_id": str(org_id), "user_id": str(user_id), "contato_tipo": contato_tipo, "contato_ref": contato_ref[:80],
            "frente": frente, "linha": linha, "motivo_linha": motivo_linha,
            "connection_id": str(connection_id) if connection_id else None, "resultado": resultado,
            "mensagem_id": str(mensagem_id) if mensagem_id else None, "julia_pausada": julia_pausada,
            "created_at": _agora(),
        }).execute()
    except Exception as exc:
        logger.error("whatsapp_chat: send ledger row not written org=%s resultado=%s (%s)", org_id, resultado,
                     type(exc).__name__)


def envios_sdr_da_caixa(db: Any, org_id: UUID | str, *, user_id: str, frente: str, limite: int = 200) -> list[dict[str, Any]]:
    """`user_id`'s sends from the `frente` area that went out on the SDR line (the inbox fallback list), newest first."""
    return (
        db.table(T_ENVIOS).select("contato_tipo, contato_ref, connection_id, mensagem_id, created_at")
        .eq("org_id", str(org_id)).eq("user_id", str(user_id)).eq("frente", frente).eq("linha", "sdr")
        .eq("resultado", "enviado").order("created_at", desc=True).limit(limite).execute().data
        or []
    )


# ── conversations (the existing message storage) ────────────────────────────
def chats_das_mensagens(db: Any, org_id: UUID | str, mensagem_ids: list[str]) -> dict[str, str]:
    """`{mensagem_id: chat_id}` for stored messages (ids only: the body is never read here)."""
    if not mensagem_ids:
        return {}
    rows = (
        db.table(T_MENSAGENS).select("id, chat_id").eq("org_id", str(org_id)).in_("id", mensagem_ids).execute().data
        or []
    )
    return {str(r["id"]): r["chat_id"] for r in rows if r.get("chat_id")}


def resumo_do_chat(chat_store: Any, *, connection_id: UUID, chat_id: str) -> Optional[dict[str, Any]]:
    """The stored chat summary (title, last preview, unread, agente_pausado) the inbox list renders, or None."""
    summary = chat_store.get_chat(connection_id=connection_id, chat_id=chat_id)
    return summary.as_dict() if summary is not None else None



def chat_existente(chat_store: Any, *, connection_id: UUID, candidatos: Iterable[str]) -> Optional[str]:
    """The chat id this person already has on the line, among the candidate spellings, or None."""
    for chat_id in candidatos:
        if chat_store.get_chat(connection_id=connection_id, chat_id=chat_id) is not None:
            return chat_id
    return None


def gravar_mensagem_enviada(message_store: Any, chat_store: Any, *, connection_id: UUID, chat_id: str, texto: str,
                            provider_message_id: Optional[str]) -> tuple[Any, Any]:
    """Persist a message a person sent from the window -- the ONLY body write of this module. Same rows as a Conversas
    send: `conversation_messages` (origem `humano`; its WAHA `fromMe` echo is a duplicate of THIS row) + the
    `whatsapp_chats` fold. Returns `(StoredMessage, ChatSummary)`."""
    sent_at = _agora()
    stored = message_store.record(
        session_id=chat_id, raw_sender=chat_id, direction="outbound", body=texto,
        provider_message_id=provider_message_id, authorized=True, connection_id=connection_id,
        chat_id=chat_id,  # stamped at FIRST write: the echo is a duplicate and can never backfill it
        origem="humano", created_at=sent_at,
    )
    summary = chat_store.record_message(
        connection_id=connection_id, chat_id=chat_id, direction="outbound", body=texto, created_at=sent_at,
    )
    return stored, summary


__all__ = [
    "T_ENVIOS", "T_LINHAS", "T_MENSAGENS", "linha_log", "linha_log_config", "chat_existente", "chats_das_mensagens",
    "envios_sdr_da_caixa", "gravar_mensagem_enviada", "linha_do_usuario", "linhas_da_frente", "listar_linhas",
    "resumo_do_chat", "registrar_envio", "registrar_saude", "salvar_linha",
]
