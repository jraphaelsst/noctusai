"""A lead wrote and Julia did not answer because the conversation is WITH THE TEAM: never a black hole.

agents refuses a turn (`conversa_pausada`, `conversa_com_outro_responsavel`) when a human owns the conversation. That is a correct
decision, but the lead is then answered by nobody unless that human looks. This module tells the person in charge, in-app and (when a
staff WhatsApp resolves) over the Julia staff line, that the lead wrote, with a deep link to the conversation.

  * who: the lead's responsavel, else the configured report-destination user, else the org owners (first non-empty tier);
  * throttle: once per conversation per `julia_aviso_equipe_minutos` (a burst of messages is one notice);
  * WhatsApp: through the existing staff send (`julia_relatorio_service._enviar_texto`: outbound gate `interno`, pacing, the hourly
    staff cap), never a new sender; no phone number is logged or put in the text;
  * record: the `lead_sem_resposta_equipe` event (intent-named, `{status, notificado_in_app, enviado_whatsapp, throttled}`).

Never raises: this runs inside the turn's fallback path and must not undo it."""
from __future__ import annotations

import html
import logging
from typing import Any, Optional
from urllib.parse import quote

from noctusai_lib.domain.notifications import write_in_app

from app.services import julia_eventos_service as eventos
from app.services import julia_notificacoes_service as notificacoes
from app.services import julia_relatorio_service as relatorios
from app.services.identidade_mascara import ref as ref_log

logger = logging.getLogger(__name__)

#: The not-served statuses that mean "a person owns this conversation" (agents `TurnStatus`). `conversa_com_outro_agente` is another
#: AGENT answering, not a human, so it is not here.
STATUS_CONVERSA_COM_EQUIPE = ("conversa_pausada", "conversa_com_outro_responsavel")
KIND = "julia_lead_sem_resposta"
TITULO = "Lead escreveu e a Julia não respondeu"
DEFAULT_MINUTOS = 30


def destinatarios(client: Any, core: Any, org_id: Any, contato: Optional[dict[str, Any]]) -> list[str]:
    """responsavel -> the configured destination user -> the org owners (first non-empty tier, members of the org only)."""
    resp = (contato or {}).get("responsavel_user_id")
    ativos = notificacoes._membros_da_org(core, org_id, [resp])
    if ativos:
        return sorted(ativos)
    cfg = relatorios.obter_destino(client, core, org_id)
    ativos = notificacoes._membros_da_org(core, org_id, [cfg.get("usuario_id")])
    if ativos:
        return sorted(ativos)
    return notificacoes.donos_da_org(core, org_id) or notificacoes.admins_da_org(core, org_id)


def _janela_s(cfg: Any) -> int:
    try:
        return max(60, int(getattr(cfg, "julia_aviso_equipe_minutos", DEFAULT_MINUTOS)) * 60)
    except (TypeError, ValueError):
        return DEFAULT_MINUTOS * 60


def _novo_aviso(deps: Any, connection: Any, chat_id: str) -> bool:
    """True when this conversation has not been announced within the window. A store that is down answers True: better twice than never."""
    try:
        return bool(deps.redis.set(f"julia:equipe_aviso:{connection.id}:{chat_id}", "1", nx=True, ex=_janela_s(deps.cfg)))
    except Exception as exc:
        logger.error("julia: team-notice throttle unavailable conn=%s chat=%s -- notifying (%s)", connection.id, ref_log(chat_id), type(exc).__name__)
        return True


async def avisar_equipe(
    deps: Any, *, connection: Any, chat_id: str, status: str, contato: Optional[dict[str, Any]], titulo_chat: Optional[str] = None,
) -> dict[str, Any]:
    """Tell the person in charge that the lead wrote into a conversation Julia may not answer. Returns the recorded outcome."""
    out = {"status": status, "notificado_in_app": False, "enviado_whatsapp": False, "throttled": False}
    org_id = connection.org_id
    try:
        if not _novo_aviso(deps, connection, chat_id):
            out["throttled"] = True
            return out
        nome = relatorios._limpar_nome((contato or {}).get("nome")) or relatorios._limpar_nome(titulo_chat) or "Um lead"
        link_rel = f"/julia/conversas?chat={quote(chat_id, safe='')}"
        mensagem = (f"{html.escape(nome)} escreveu e a Julia não responde porque a conversa está com a equipe. "
                    "Responda ao lead ou devolva a conversa para a Julia.")
        alvo = destinatarios(deps.scoped, deps.core_client, org_id, contato)
        if alvo:
            out["notificado_in_app"] = write_in_app(
                deps.core_client, user_ids=alvo, kind=KIND, title=TITULO, message=mensagem[:500],
                metadata={"link": link_rel, "connection_id": str(connection.id), "chat_id": chat_id,
                          "contato_id": str((contato or {}).get("id") or "") or None, "motivo_codigo": status, "julia": True},
                org_id=org_id) > 0
        else:
            logger.error("julia: team notice has no recipient org=%s chat=%s", org_id, ref_log(chat_id))
        out["enviado_whatsapp"] = await _whatsapp(deps, connection, chat_id, nome, contato)
    except Exception as exc:
        logger.error("julia: team notice failed conn=%s chat=%s (%s)", connection.id, ref_log(chat_id), type(exc).__name__)
    finally:
        try:
            eventos.emitir(deps.scoped, org_id, "lead_sem_resposta_equipe", (contato or {}).get("id"), out)
        except Exception as exc:
            logger.error("julia: team notice event not recorded conn=%s (%s)", connection.id, type(exc).__name__)
    return out


async def _whatsapp(deps: Any, connection: Any, chat_id: str, nome: str, contato: Optional[dict[str, Any]]) -> bool:
    """The same notice over the staff line, when a destination WhatsApp resolves (nothing to say otherwise: the in-app notice stands)."""
    fone, _origem, _uid = relatorios.resolver_destino(deps.scoped, deps.core_client, connection.org_id, contato or {})
    if not fone:
        return False
    if not relatorios._primeira_do_periodo(deps, "staff_envios", connection.org_id, limite=int(deps.cfg.julia_staff_envios_por_hora), periodo="hora"):
        return False
    linhas = [f"Julia: {nome} escreveu e a Julia não responde porque a conversa está com a equipe.", "Responda ao lead ou devolva a conversa para a Julia."]
    link = relatorios.link_da_conversa(chat_id)
    if link:
        linhas.append(f"Conversa: {link}")
    erro = await relatorios._enviar_texto(deps, connection, fone, "\n".join(linhas), contato_id=(contato or {}).get("id"))
    if erro:
        logger.error("julia: team notice WhatsApp not sent org=%s: %s", connection.org_id, erro)
        return False
    return True
