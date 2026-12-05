"""Julia (lead agent) -- connection/chat policy, shared by the webhook
router, the lead worker and the `/api/julia/agente` routes.

Contract: products/social-wiring/projects/julia/specs/julia-agent-contract.md
(precedence section 11 > 10 > 1-9). Everything here is either pure or takes its
IO collaborators as arguments, so the webhook, the worker and the tests share ONE
implementation of each rule:

  * routing keys / buffer key                       (section 5, 10.2 B2)
  * the switch: invariants                          (5, 10.1 H1/H3)
  * eligibility of a chat for Julia                 (11.1)
  * the sliding-window limiter                      (10.1 M4)
  * own-echo registry for human takeover            (10.1 L3, 10.2 B4)
  * disclosure bubble                               (11.3)
  * handoff notification target + notification      (11.4)
  * deletion on request                             (10.1 M5)
  * the org's `agents` token + link-health memory   (section 4/5, 3.1 table)
"""
from __future__ import annotations

import html
from app.services.identidade_mascara import ref as ref_log
import logging
import re
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Optional
from uuid import UUID

from noctusai_lib.api.auth._blocking import run_blocking
from noctusai_lib.api.auth.session.scopes import ADMIN_ORG_ROLES, resolve_org_membership
from noctusai_lib.config.deploy_config import is_deploy_context
from noctusai_lib.config.product_urls import resolve_product_url
from noctusai_lib.domain.notifications import write_in_app
from noctusai_lib.integrations.redis import make_redis_client
from noctusai_lib.integrations.whatsapp.inbox.ingest import is_non_conversation_jid
from noctusai_lib.primitives.accents import fold_accents_ascii
from noctusai_lib.primitives.exceptions import AppException

from app.clients.agents import AgentNotFound, AgentsClient, HttpAgentsClient, make_agents_client
from app.services import julia_aviso_service, julia_contatos_service

logger = logging.getLogger(__name__)

SCHEMA = "social_wiring"
DEFAULT_AGENT_KEY = "julia"
AGENTS_KEY_NAME = "agents"  # `api_key:agents` in the per-org credentials store
HANDOFF_KIND = "julia_handoff"
MOTIVO_MAX = 280

#: DEAD since 2026-11-05 (owner: Julia answers anyone who writes AFTER go-live). Nothing reads or writes the table any more; it
#: stays only because an N-1 image still does during a rolling deploy.
#: NOC-REMEDIATE[drop-julia-snapshot]: follow-up migration drops `julia_agente_chats_preexistentes` once no N-1 image uses it.

LEAD_PREFIX = "lead:"

#: Deletion-on-request phrase (accent/case-insensitive "contains").


# ── buffer key / chat identity ──────────────────────────────────────────────
def lead_key(connection_id: UUID | str, chat_id: str) -> str:
    return f"{LEAD_PREFIX}{connection_id}:{chat_id}"


def parse_lead_key(key: str) -> Optional[tuple[UUID, str]]:
    """`lead:<connection_id>:<chat_id>` -> (connection_id, chat_id); None if foreign."""
    if not key.startswith(LEAD_PREFIX):
        return None
    rest = key[len(LEAD_PREFIX):]
    cid, sep, chat_id = rest.partition(":")
    if not sep or not chat_id:
        return None
    try:
        return UUID(cid), chat_id
    except ValueError:
        return None


def is_group_chat(chat_id: str | None) -> bool:
    """A GROUP, or a broadcast surface (`status@broadcast`, `@broadcast`, `@newsletter`): a chat that is never one lead's
    conversation. It is stored at most -- never routed to Julia, never read by an AI call (H2 / H6). The broadcast half is the
    seed inbox's own classifier (one list, not two)."""
    return (chat_id or "").strip().lower().endswith("@g.us") or is_non_conversation_jid(chat_id)


def is_lid(chat_id: str) -> bool:
    return (chat_id or "").strip().lower().endswith("@lid")


def phone_digits(chat_id: str) -> Optional[str]:
    """Digits of a phone-form chat id (`<digits>@c.us` / `@s.whatsapp.net`), else None."""
    raw = (chat_id or "").strip().lower()
    for suffix in ("@c.us", "@s.whatsapp.net"):
        if raw.endswith(suffix):
            digits = raw[: -len(suffix)].lstrip("+")
            return digits if digits.isdigit() else None
    return None


def digits_of_phone_like(value: str) -> Optional[str]:
    """Digits of `+5511...`, `5511...` or a phone JID; None for anything else."""
    d = phone_digits(value)
    if d:
        return d
    bare = (value or "").strip().lstrip("+")
    return bare if bare.isdigit() else None


def phone_forms(digits: str) -> tuple[str, str]:
    return f"{digits}@c.us", f"{digits}@s.whatsapp.net"


def chat_aliases(chat_id: str) -> set[str]:
    """Every identifier form of the SAME chat that needs no network: the id itself
    plus its other phone-JID suffix."""
    out = {chat_id}
    d = phone_digits(chat_id)
    if d:
        out.update(phone_forms(d))
    return out


def sanitize_motivo(motivo: str | None) -> str:
    """Plain text <= 280 chars, control characters dropped (contract 10.1 M3)."""
    cleaned = "".join(ch for ch in (motivo or "") if ch.isprintable() or ch in "\n\t")
    return " ".join(cleaned.split())[:MOTIVO_MAX]


#: The CLOSED vocabulary of a human handoff's reason (maya-blocks CONTRACT §3.2): the `handoff` Julia event carries
#: one of these, never the model's free text. Owner-refinable; a new code is a new entry here.
MOTIVOS_HANDOFF: tuple[str, ...] = ("pedido_do_lead", "fora_do_escopo", "reclamacao", "outro")
#: First match wins, in this order (a complaint that also asks for a person is a complaint).
_MOTIVO_HANDOFF_SINAIS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("reclamacao", ("reclam", "insatisf", "procon", "absurd", "pessimo", "descaso", "irritad", "revoltad")),
    ("pedido_do_lead", ("pediu", "pedido do lead", "pede para", "quer falar", "falar com", "humano", "atendente",
                        "corretor", "uma pessoa", "alguem")),
    ("fora_do_escopo", ("escopo", "nao sei", "nao consigo", "nao posso", "fora d", "sem informac", "nao tenho")),
)


def motivo_codigo_do_handoff(motivo: str | None) -> str:
    """Map the agent's free-text handoff reason onto `MOTIVOS_HANDOFF` (accent/case-insensitive); else `outro`."""
    texto = fold_accents_ascii(motivo or "").lower()
    for codigo, sinais in _MOTIVO_HANDOFF_SINAIS:
        if any(s in texto for s in sinais):
            return codigo
    return "outro"


# ── the org's `agents` token + agents client factory ────────────────────────
def agents_token_for_org(org_id: UUID | str, *, cfg: Any = None, store: Any = None) -> Optional[str]:
    """The org's LOCAL `api_key:agents` token, or None. Local tier ONLY -- a
    platform/env fallback would let one org's token answer for another's."""
    from app.services import api_keys_store
    from app.services.credential_vault import EncryptionNotConfigured

    if store is None:
        try:
            store = api_keys_store.build_api_key_store(
                encryption_key=getattr(cfg, "encryption_key", None) if cfg is not None else None
            )
        except EncryptionNotConfigured:
            logger.warning("julia: ENCRYPTION_KEY unusable -- cannot read the agents token")
            return None
    stored = api_keys_store.read_local_api_key(store, str(org_id), AGENTS_KEY_NAME)
    return ((stored.tokens or {}).get("value") if stored else None) or None


def agents_base_url() -> Optional[str]:
    try:
        return resolve_product_url("agents")
    except ValueError:
        logger.warning("julia: cannot resolve the agents base URL (PRODUCT_URL_AGENTS unset)")
        return None


def resolve_agents_client(org_id: UUID | str, *, cfg: Any = None, store: Any = None) -> Optional[AgentsClient]:
    """The org's `AgentsClient`: real when token + URL exist; the Fake in a dev
    process (no deploy markers); `None` in prod when not configured."""
    client = make_agents_client(
        token=agents_token_for_org(org_id, cfg=cfg, store=store),
        base_url=agents_base_url(),
        allow_fake=not is_deploy_context(),
    )
    if isinstance(client, HttpAgentsClient):
        # Julia-line: every real call records its outcome in the grant's health record (Agente page status).
        from app.services.julia_grant_sink import HealthRecordingAgentsClient

        return HealthRecordingAgentsClient(client, org_id, store)
    return client


async def nome_do_agente(client: Optional[AgentsClient], agent_key: str = DEFAULT_AGENT_KEY) -> Optional[str]:
    """The agent's own status name (the per-org swappable persona; page 0 shows it as `status_agente.nome`).
    None when there is no client or the status call fails -- callers fall back to the default persona."""
    if client is None:
        return None
    try:
        nome = (await client.agent_status(agent_key)).nome
    except Exception as exc:  # status is cosmetic here: never block a save / render on the agents link
        logger.warning("julia: nome do agente indisponivel (%s)", type(exc).__name__)
        return None
    return (nome or "").strip() or None


# ── link health memory (what Julia > Agente shows as `erro`) ─────────────────
_LINK_ERROR_TTL_S = 7 * 24 * 3600
LINK_ERROR_MESSAGES = {
    "token_invalido": "Token do agente inválido ou expirado. Gere um novo no produto agents e cole aqui.",
    "agent_not_found": "Agente não encontrado para esta organização.",
    "agent_unavailable": "Agente inativo ou sem versão publicada.",
    "llm_not_configured": "Chave do provedor de IA ausente no produto agents.",
    "nao_configurado": "Token do agente ainda não configurado.",
    # PUT /token stored the channel token but could not hand agents its tools token (contract 2.2).
    "ferramentas_indisponiveis": "Ferramentas da Julia indisponíveis — reenvie o token.",
    # agents could not read its own control: it answered nothing and SW sent nothing (fail closed).
    "controle_indisponivel": "O produto agents não conseguiu ler o controle do agente. Nenhuma resposta foi enviada.",
}


def _redis(cfg: Any):
    return make_redis_client(cfg.redis_url, decode_responses=True)


def _link_key(org_id: UUID | str) -> str:
    return f"julia:agente:link_erro:{org_id}"


def registrar_erro_link(org_id: UUID | str, codigo: str, *, cfg: Any) -> None:
    try:
        _redis(cfg).set(_link_key(org_id), codigo, ex=_LINK_ERROR_TTL_S)
    except Exception as exc:
        logger.error("julia: could not record the link error for org=%s (%s)", org_id, type(exc).__name__)


def limpar_erro_link(org_id: UUID | str, *, cfg: Any) -> None:
    try:
        _redis(cfg).delete(_link_key(org_id))
    except Exception as exc:
        logger.error("julia: could not clear the link error for org=%s (%s)", org_id, type(exc).__name__)


def ler_erro_link(org_id: UUID | str, *, cfg: Any) -> Optional[str]:
    try:
        codigo = _redis(cfg).get(_link_key(org_id))
    except Exception as exc:
        logger.error("julia: could not read the link error for org=%s (%s)", org_id, type(exc).__name__)
        return None
    return LINK_ERROR_MESSAGES.get(codigo or "") if codigo else None


# ── H1 / H3 / 11.x: what must hold before Julia can be switched on ──────────
def julia_ativa_em_alguma_conexao(client: Any) -> bool:
    """True when ANY connection has Julia on. FAIL CLOSED: a lookup error answers
    True (the legacy global webhook then refuses an unsigned call — H1)."""
    try:
        rows = (
            client.table("whatsapp_connections").select("id")
            .eq("agente_leads_ativo", True).limit(1).execute().data
        )
    except Exception as exc:
        logger.error("julia: cannot tell whether Julia is on anywhere — failing closed (%s)", type(exc).__name__)
        return True
    return bool(rows)


#: Why the per-line switch cannot go ON right now (owner 2026-11-05): code -> (HTTP status, pt-BR text saying what to do).
BLOQUEIOS_LIGAR: dict[str, tuple[int, str]] = {
    "julia_nao_publicada": (409, "A Julia ainda não foi liberada para esta empresa pela NoctusAI. Assim que for, você poderá ligá-la aqui."),
    "julia_desligada_no_agents": (409, "A Julia está pausada pela NoctusAI no momento. Você poderá ligá-la aqui quando ela for reativada."),
    "agents_indisponivel": (503, "Não foi possível confirmar agora se a Julia pode ser ligada. Tente novamente em instantes."),
}


def motivo_bloqueio_do_status(st: Any) -> Optional[str]:
    """The code that stops the switch from going ON given what AGENTS reports, else None (= may turn on).
    `versao_ativa` is the PUBLISHED version (None = never published); `modo` is the org's control
    `ligado | drenando | desligado` (only `ligado` takes new leads); `desligado_plataforma` is the platform kill switch."""
    if getattr(st, "versao_ativa", None) is None:
        return "julia_nao_publicada"
    if getattr(st, "modo", None) != "ligado" or getattr(st, "desligado_plataforma", None) is True:
        return "julia_desligada_no_agents"
    return None


async def motivo_bloqueio_ligar(client: Any, agent_key: str) -> Optional[str]:
    """Ask agents (live, never cached) whether Julia may be switched on here; the blocking code or None. FAIL CLOSED: no client
    (no token) or a status that cannot be read is `agents_indisponivel`; an agent agents does not know is `julia_nao_publicada`."""
    if client is None:
        return "agents_indisponivel"
    try:
        st = await client.agent_status(agent_key)
    except AgentNotFound:
        return "julia_nao_publicada"
    except Exception as exc:
        logger.warning("julia: agents status unreadable for the on-switch gate (%s) -- failing closed", type(exc).__name__)
        return "agents_indisponivel"
    return motivo_bloqueio_do_status(st)


def erro_de_bloqueio(codigo: str) -> AppException:
    status_code, texto = BLOQUEIOS_LIGAR[codigo]
    return AppException(codigo, texto, status_code=status_code)


async def exigir_julia_ligada_no_agents(client: Any, agent_key: str) -> None:
    """Turning the line switch ON requires Julia PUBLISHED and ON in agents (owner 2026-11-05). Typed 409/503 otherwise.
    Turning OFF never calls this."""
    codigo = await motivo_bloqueio_ligar(client, agent_key)
    if codigo is not None:
        raise erro_de_bloqueio(codigo)


def exigir_hmac_configurado(cfg: Any) -> None:
    """H1: Julia never runs on an unsigned webhook. The WAHA HMAC secret is the
    product-level `waha_webhook_hmac_secret` (there is no per-connection secret)."""
    if not (getattr(cfg, "waha_webhook_hmac_secret", "") or "").strip():
        raise AppException(
            "webhook_hmac_required",
            "Configure o segredo HMAC do webhook do WAHA antes de ligar a Julia.",
            status_code=409,
        )


def exigir_aviso_completo(aviso_row: dict[str, Any]) -> None:
    """11.3: the disclosure needs the controller's name; the link needs the slug."""
    if not (aviso_row.get("empresa_nome") or "").strip():
        raise AppException(
            "aviso_incompleto",
            "O aviso de privacidade da Julia ainda está incompleto (nome da empresa). Fale com o suporte NoctusAI para completá-lo antes de ligar a Julia.",
            status_code=409,
        )
    if not julia_aviso_service.contem_link(aviso_row.get("mensagem_inicial") or ""):
        raise AppException(
            "aviso_incompleto",
            "A mensagem inicial do aviso de privacidade precisa conter {link}. Fale com o suporte NoctusAI para ajustá-la.",
            status_code=409,
        )


def public_privacy_link(aviso_row: dict[str, Any]) -> str:
    """`<SW public base URL>/privacidade/<slug>` -- base URL from the product URL
    resolver, never a hard-coded domain."""
    try:
        base = resolve_product_url("social-wiring")
    except ValueError as exc:
        raise AppException(
            "url_publica_indisponivel",
            "Não foi possível resolver a URL pública do social-wiring (PRODUCT_URL_SOCIAL_WIRING).",
            status_code=409,
        ) from exc
    return f"{base.rstrip('/')}/privacidade/{aviso_row['slug']}"


def mensagem_inicial_pronta(aviso_row: dict[str, Any], agente_nome: Optional[str] = None, *, texto: Optional[str] = None) -> str:
    """11.3: the deterministic opener (portal first contact), placeholders filled by SW. `{agente}` is the agent's own status name
    (the per-org swappable persona); `texto` overrides the org's `mensagem_inicial` (portal first contact); a text that names `{agente}` while the name is unknown is NOT sent (raises) -- the
    disclosure must never go out with a hole in it. The text itself is the org's `mensagem_inicial` row (seeded from
    `julia_textos_padrao`); there is no default text in code."""
    if texto is not None and texto.strip():
        # An org-specific opener (the portal first contact) replaces the standard text. `{link}` is optional (owner,
        # 2026-12-02: the privacy notice link goes when the lead asks for it); when present it is filled below.
        pass
    else:
        texto = aviso_row.get("mensagem_inicial") or ""
    if not texto.strip():
        raise AppException("aviso_incompleto", "A mensagem inicial do aviso de privacidade está vazia. Fale com o suporte NoctusAI para completá-la.", status_code=409)
    if julia_aviso_service.AGENTE_TOKEN in texto:
        nome = (agente_nome or "").strip()
        if not nome:
            raise AppException("agente_sem_nome", "Não foi possível resolver o nome do agente para a mensagem inicial.",
                               status_code=503)
        texto = texto.replace(julia_aviso_service.AGENTE_TOKEN, nome)
    empresa = (aviso_row.get("empresa_nome") or "").strip()
    return texto.replace("{empresa}", empresa).replace("{link}", public_privacy_link(aviso_row))


# ── 11.4: handoff target ────────────────────────────────────────────────────
def usuario_e_admin_da_org(core_client: Any, org_id: UUID | str, user_id: UUID | str) -> bool:
    """Trusted-DB check (`public.noctus_users`, never `user_metadata`): the user is a
    member of THIS org with core role owner/admin."""
    try:
        membership = resolve_org_membership(core_client, str(user_id))
    except Exception as exc:
        logger.error("julia: org membership lookup failed for user=%s (%s)", user_id, type(exc).__name__)
        return False
    return bool(
        membership
        and str(membership.get("org_id")) == str(org_id)
        and membership.get("org_role") in ADMIN_ORG_ROLES
    )


def exigir_destinatario_valido(core_client: Any, org_id: UUID | str, user_id: UUID | str, *, dono_id: UUID | str) -> None:
    """11.4: the connection owner is always allowed; anyone else must be owner/admin."""
    if str(user_id) == str(dono_id):
        return
    if not usuario_e_admin_da_org(core_client, org_id, user_id):
        raise AppException(
            "destinatario_invalido",
            "O destinatário do handoff precisa ser owner ou admin da organização.",
            status_code=422,
        )


def dono_da_org(core_client: Any, org_id: UUID | str) -> Optional[UUID]:
    """The org OWNER (core role `owner`, trusted `noctus_users` row -- never `user_metadata`); the earliest-created one
    when there are several. None when the org has none (or the read failed, logged)."""
    try:
        rows = (
            core_client.table("noctus_users").select("id,org_role,created_at").eq("org_id", str(org_id))
            .eq("org_role", "owner").execute().data or []
        )
    except Exception as exc:
        logger.error("julia: org owner lookup failed org=%s (%s)", org_id, type(exc).__name__)
        return None
    if not rows:
        return None
    rows.sort(key=lambda r: (str(r.get("created_at") or ""), str(r.get("id"))))
    return UUID(str(rows[0]["id"]))


def destinatario_do_handoff(core_client: Any, connection: Any) -> UUID:
    """Who receives the hand-off note, re-checked AT SEND TIME (11.4). Owner decision (julia-v2 0.4): the default is
    the ORG OWNER, who redirects the lead to a broker. A target configured on the line wins while that user is still
    owner/admin of the org; otherwise the org owner; the connection owner only when the org has no owner at all."""
    configurado = connection.agente_handoff_notificar_user_id
    if configurado is not None:
        if usuario_e_admin_da_org(core_client, connection.org_id, configurado):
            return configurado
        logger.error(
            "julia: handoff target %s is no longer owner/admin of org %s (connection %s) -- notifying the org owner instead", configurado, connection.org_id, connection.id)
    dono = dono_da_org(core_client, connection.org_id)
    if dono is not None:
        return dono
    logger.error("julia: org %s has no owner -- hand-off goes to the connection owner", connection.org_id)
    return connection.user_id


_HANDOFF_RESUMO_MAX = 1200
_HANDOFF_ITEM_MAX = 120
_HANDOFF_ITENS_MAX = 14


def _linha_valor(valor: Any) -> str:
    if isinstance(valor, (list, tuple)):
        valor = ", ".join(str(v) for v in valor if v is not None)
    elif isinstance(valor, dict):
        valor = ", ".join(f"{k}: {v}" for k, v in valor.items() if v is not None)
    return html.escape(" ".join(str(valor).split())[:_HANDOFF_ITEM_MAX])


def _linhas_do_registro(registro: Any) -> list[str]:
    """The hand-off note of agents (`HandoffRecord`) as the notification body lines: the atendimento summary, the lead
    profile and the MASKED identity. Agents already masks identity; nothing else is ever added from the raw documents."""
    linhas: list[str] = []
    resumo = (getattr(registro, "resumo", "") or "").strip()
    if resumo:
        linhas.append("Resumo do atendimento: " + html.escape(" ".join(resumo.split())[:_HANDOFF_RESUMO_MAX]))
    perfil = getattr(registro, "perfil", None) or {}
    itens = [f"{html.escape(str(k))}: {_linha_valor(v)}" for k, v in perfil.items() if v not in (None, "", [], {})]
    if itens:
        linhas.append("Perfil: " + "; ".join(itens[:_HANDOFF_ITENS_MAX]))
    ident = getattr(registro, "identificacao_mascarada", None) or {}
    ids = [f"{html.escape(str(k))}: {_linha_valor(v)}" for k, v in ident.items() if v not in (None, "")]
    if ids:
        linhas.append("Identificação (mascarada): " + "; ".join(ids[:_HANDOFF_ITENS_MAX]))
    elif registro is not None and not getattr(registro, "identificacao_completa", True):
        linhas.append("Identificação: ainda não coletada por completo.")
    abertas = getattr(registro, "perguntas_abertas", None) or ()
    if abertas:
        linhas.append("Em aberto: " + "; ".join(_linha_valor(a) for a in list(abertas)[:6]))
    comprom = getattr(registro, "compromissos", None) or ()
    if comprom:
        linhas.append("Combinado com o lead: " + "; ".join(_linha_valor(c) for c in list(comprom)[:6]))
    return linhas


def notificar_handoff(
    core_client: Any, *, connection: Any, chat_id: str, titulo_chat: str | None, motivo: str | None,
    responsavel_user_id: UUID | str | None = None, registro: Any = None, agente_nome: str | None = None,
) -> int:
    """In-app notification (`write_in_app`, kind `julia_handoff`) to the target: chat name + the hand-off note agents
    recorded (`registro`: profile + atendimento summary + MASKED identity, rendered here) + deep link. julia-v2 owner
    decision: the target is the ORG OWNER by default (`destinatario_do_handoff`). Never to the lead, never broadcast.
    Without a `registro` (an older agents build, or its read failed) the body keeps the escaped reason, as before."""
    # Wave 11: when distribution already picked an attendant (BEFORE notifying), they get it -- same
    # responsavel-first tier as the wave-6 sink; otherwise the configured handoff target (11.4).
    destinatario = responsavel_user_id or destinatario_do_handoff(core_client, connection)
    nome = html.escape((titulo_chat or chat_id).strip() or chat_id)
    quem = html.escape((agente_nome or "").strip()) or "O agente"
    mensagem = f"{quem} passou a conversa com {nome} para atendimento humano."
    motivo_limpo = html.escape(sanitize_motivo(motivo))
    if motivo_limpo:
        mensagem += f" Motivo: {motivo_limpo}"
    linhas = _linhas_do_registro(registro)
    if linhas:
        mensagem += "\n" + "\n".join(linhas)
    from urllib.parse import quote

    metadata = {
        "link": f"/julia/conversas?chat={quote(chat_id, safe='')}",
        "connection_id": str(connection.id),
        "chat_id": chat_id,
    }
    if registro is not None:
        metadata["handoff_id"] = str(getattr(registro, "id", "") or "")
        metadata["thread_id"] = str(getattr(registro, "thread_id", "") or "")
    return write_in_app(
        core_client,
        user_ids=[destinatario],
        kind=HANDOFF_KIND,
        title="Atendimento humano solicitado",
        message=mensagem,
        metadata=metadata,
        org_id=connection.org_id,
    )


# ── 11.1: eligibility ───────────────────────────────────────────────────────
def parse_instante(value: Any) -> Optional[datetime]:
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if not value or not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


@dataclass(frozen=True)
class Elegibilidade:
    elegivel: bool
    motivo: str  # owned | new | avaliacao | mensagem_anterior | mensagem_sem_horario | sem_ativado_em | equipe


def avaliar_elegibilidade(
    *,
    connection: Any,
    chat_state: Optional[dict[str, Any]],
    mensagem_em: Optional[datetime] = None,
    avaliacao: bool = False,
) -> Elegibilidade:
    """Is this chat Julia's? (owner 2026-11-05: "she answers anyone who writes AFTER go-live; she does not message old leads")

    * a STAFF chat (`categoria='equipe'`, migration 318) is never Julia's -- refused first, even if it somehow owns a conversation --
      EXCEPT `avaliacao=True`: the sender is on agents' evaluation list while evaluation mode is ON (the testing phase; the owner's
      own number is an org member's, so it is staff otherwise). That bypasses `equipe` and nothing else;
    * no `agente_leads_ativado_em` => not eligible (fail closed), unless the chat is already Julia's;
    * a message WhatsApp timestamped BEFORE `agente_leads_ativado_em` is never answered (a backlog / replayed webhook of an old
      message); no readable timestamp => refused too (fail closed);
    * everything else is eligible, INCLUDING a contact whose chat predates go-live: Julia only ever REPLIES to what arrives after
      go-live, she never opens a conversation (the snapshot / previous-chat refusals were removed).
    """
    if chat_state and chat_state.get("categoria") == "equipe" and not avaliacao:
        return Elegibilidade(False, "equipe")
    owned = bool(chat_state and chat_state.get("agente_conversation_id"))
    ativado = parse_instante(connection.agente_leads_ativado_em)
    if ativado is None:
        return Elegibilidade(True, "owned") if owned else Elegibilidade(False, "sem_ativado_em")
    quando = parse_instante(mensagem_em)
    if quando is None:
        return Elegibilidade(False, "mensagem_sem_horario")
    if quando < ativado:
        return Elegibilidade(False, "mensagem_anterior")
    if owned:
        return Elegibilidade(True, "owned")
    return Elegibilidade(True, "avaliacao" if avaliacao else "new")


# ── 10.1 M4: sliding-window limiter (works on the buffer's redis surface) ───
class SlidingWindowLimiter:
    """ZSET sliding window using only zadd/zrangebyscore/zrem/expire -- the surface
    the seed buffer's Redis Protocol already guarantees (real redis, FakeRedis)."""

    def __init__(self, redis: Any, *, clock: Callable[[], float] = time.time):
        self._r = redis
        self._clock = clock

    def allow(self, key: str, *, limit: int, window_s: int) -> bool:
        """Count one event if under `limit` in the last `window_s`; False = over."""
        now = self._clock()
        stale = self._r.zrangebyscore(key, "-inf", now - window_s)
        if stale:
            self._r.zrem(key, *stale)
        current = self._r.zrangebyscore(key, now - window_s, "+inf")
        if len(current) >= limit:
            return False
        self._r.zadd(key, {f"{now}:{uuid.uuid4().hex[:8]}": now})
        self._r.expire(key, window_s + 60)
        return True

    def espera(self, key: str, *, limit: int, window_s: int) -> float:
        """Seconds until one more event fits in the window (0.0 = it fits now). Counts nothing."""
        now = self._clock()
        current = self._r.zrangebyscore(key, now - window_s, "+inf")
        if len(current) < limit:
            return 0.0
        # the window frees a slot when its (len - limit + 1)-th oldest event ages out; a member is "<ts>:<nonce>" (the
        # Protocol surface has no WITHSCORES, so the timestamp is read back from the member itself)
        scores = sorted(float(str(m).split(":", 1)[0]) for m in current)
        return max(scores[len(scores) - limit] + window_s - now, 0.0)

    def registrar(self, key: str, *, window_s: int) -> None:
        """Count one event unconditionally (the caller already checked `espera`)."""
        now = self._clock()
        stale = self._r.zrangebyscore(key, "-inf", now - window_s)
        if stale:
            self._r.zrem(key, *stale)
        self._r.zadd(key, {f"{now}:{uuid.uuid4().hex[:8]}": now})
        self._r.expire(key, window_s + 60)


def espera_para_turno(redis: Any, *, connection_id: UUID, chat_id: str, cfg: Any) -> float:
    """M4 limits, BEFORE agents: per chat (``julia_agente_max_turns_per_chat_hour``) and per connection (N/minute).

    Returns the seconds the batch must WAIT (0.0 = run it now; then this turn is counted on both windows). Over a limit
    nothing is counted and nothing is dropped: the caller re-queues the batch, the lead's messages keep accumulating in the
    buffer, and ONE later turn answers them all (owner, 2026-12-02: a dropped turn left a live lead unanswered for an hour).
    Both windows are checked before either is counted, so a turn refused by the connection limit burns no chat budget."""
    limiter = SlidingWindowLimiter(redis)
    chave_chat, chave_conn = f"julia:rl:chat:{connection_id}:{chat_id}", f"julia:rl:conn:{connection_id}"
    espera = max(
        limiter.espera(chave_chat, limit=cfg.julia_agente_max_turns_per_chat_hour, window_s=3600),
        limiter.espera(chave_conn, limit=cfg.julia_agente_max_turns_per_connection_minute, window_s=60),
    )
    if espera > 0:
        return espera
    limiter.registrar(chave_chat, window_s=3600)
    limiter.registrar(chave_conn, window_s=60)
    return 0.0


# ── 10.1 L3 / 10.2 B4: Julia's own echo vs a human typing from the phone ────
# The DURABLE answer is the `origem` stamped on the row SW wrote at send time (migration 318; UNIQUE(provider_message_id) turns the
# echo into a duplicate, and `origem_do_eco_e_nosso` reads it). Redis is only the SHORT in-flight flag for the race where WAHA's echo
# beats our bookkeeping -- optional: a missing/failed Redis reads as "not sending", never as an error.
_SENDING_TTL_S = 120
_SENDING_GRACE_S = 15
#: `origem` values that are never a human typing: Julia's own bubble and a system-sent staff notice.
ORIGENS_QUE_NAO_SAO_TOMADA = ("julia", "interno")


def _sending_key(connection_id: UUID | str, chat_id: str) -> str:
    return f"julia:julia_sending:{connection_id}:{chat_id}"


#: P1-9: the echo window that does NOT depend on Redis. A `fromMe` message with no durable `origem` yet, on a chat SW sent to within
#: this many seconds, is SW's own echo that beat its bookkeeping -- never a human taking over. Process-local (the send and the
#: webhook that sees its echo share the app process); Redis stays the cross-process complement.
_ECO_JANELA_S = 30
_ULTIMO_ENVIO: dict[tuple[str, str], float] = {}


def _registrar_envio_local(connection_id: UUID | str, chat_id: str) -> None:
    agora = time.monotonic()
    _ULTIMO_ENVIO[(str(connection_id), chat_id)] = agora
    if len(_ULTIMO_ENVIO) > 2048:  # bounded: drop what is already out of the window
        for k in [k for k, t in _ULTIMO_ENVIO.items() if agora - t > _ECO_JANELA_S]:
            _ULTIMO_ENVIO.pop(k, None)


def reiniciar_janela_de_eco() -> None:
    """Forget every recorded send (the local echo window). For tests / a process re-init; production never calls it."""
    _ULTIMO_ENVIO.clear()


def marcar_envio_em_curso(r: Any, connection_id: UUID | str, chat_id: str) -> None:
    _registrar_envio_local(connection_id, chat_id)
    if r is None:
        return
    try:
        r.set(_sending_key(connection_id, chat_id), "1", ex=_SENDING_TTL_S)
    except Exception as exc:  # Redis down must not stop the send: the local window already covers the echo
        logger.warning("julia: in-flight send flag not written (%s) -- relying on the local echo window", type(exc).__name__)


def encerrar_envio(r: Any, connection_id: UUID | str, chat_id: str) -> None:
    """Keep the flag alive a few seconds: WAHA's `fromMe` echo can trail the send. The local window restarts at the END of the send."""
    _registrar_envio_local(connection_id, chat_id)
    if r is None:
        return
    try:
        r.expire(_sending_key(connection_id, chat_id), _SENDING_GRACE_S)
    except Exception as exc:
        logger.warning("julia: in-flight send flag not extended (%s) -- relying on the local echo window", type(exc).__name__)


def origem_e_eco_proprio(origem: str | None) -> bool:
    """Is a stored message's `origem` one that SW itself produced (Julia's bubble / a system staff notice)? Its `fromMe` echo is
    never a human takeover."""
    return origem in ORIGENS_QUE_NAO_SAO_TOMADA


def envio_em_curso(r: Any, *, connection_id: UUID | str, chat_id: str) -> bool:
    """Is SW sending to (or just finished sending to) this chat? True inside the local 30 s echo window, or while the Redis flag
    is up. Redis is OPTIONAL: no client / an erroring Redis falls back to the local window alone (never an error)."""
    ultimo = _ULTIMO_ENVIO.get((str(connection_id), chat_id))
    if ultimo is not None and time.monotonic() - ultimo <= _ECO_JANELA_S:
        return True
    if r is None:
        return False
    try:
        return bool(r.get(_sending_key(connection_id, chat_id)))
    except Exception as exc:
        logger.warning("julia: in-flight send flag unreadable (%s) -- relying on the local echo window", type(exc).__name__)
        return False


# ── 10.1 M5: deletion on request (SW side) ──────────────────────────────────
@dataclass(frozen=True)
class ResultadoApagar:
    sw_mensagens: int
    sw_contatos: int
    agents_ok: bool
    agents_apagou: bool
    julia_contatos: int = 0  # `julia_contatos` rows (+ interacoes/acoes/eventos) of the chat, contract 17
    stream_ok: bool = True  # False = the realtime-stream purge failed (the stream still ages out within its 24 h retention)


async def apagar_dados_do_chat(
    *,
    client: Any,
    connection: Any,
    chat_id: str,
    agents_client: Optional[AgentsClient],
    agent_key: str,
    buffer: Any = None,
    bus: Any = None,
) -> ResultadoApagar:
    """Remove SW's rows for the chat (messages, WhatsApp-sourced contact, inbox row,
    debounce memory, and -- when `bus` is given -- the chat's events in the realtime inbox stream, message text
    included) AND ask agents to drop its conversation + contact.

    SW's own rows are deleted regardless of what agents answers (the request is the
    data subject's); `agents_ok=False` tells the caller the agents half still has
    to be retried -- it is never swallowed."""
    from app.clients.agents import AgentsClientError, DeletionRequest

    alias = sorted(chat_aliases(chat_id))
    # agents FIRST, SW second (julia-v2 CONTRACT 6.4): the lead is erased in agents by its `ref` = `julia_contatos.id`
    # (every thread, every agent, qualification and identity included) BEFORE SW deletes the rows that name it, so a
    # retry still knows which lead to erase. Both halves are idempotent (204 whether or not it existed).
    agents_ok, agents_apagou = True, False
    if agents_client is None:
        agents_ok = False
        logger.error("julia: deletion for chat=%s -- no agents client; agents half NOT done", ref_log(chat_id))
    else:
        def _ler_refs() -> list[str]:
            return [
                str(c["id"]) for c in (
                    client.table("julia_contatos").select("id")
                    .eq("org_id", str(connection.org_id)).eq("connection_id", str(connection.id)).in_("chat_id", alias)
                    .execute().data or []
                )
            ]

        refs = await run_blocking(_ler_refs)
        try:
            for ref in refs:
                await agents_client.apagar_lead(ref)
            agents_apagou = bool(refs)
            if not refs:
                # no SW contato (a pre-v2 conversation): the legacy by-chat erase, kept as an alias for one release
                res = await agents_client.delete_conversation_data(
                    DeletionRequest(agent_key=agent_key, connection_id=str(connection.id), chat_id=chat_id)
                )
                agents_apagou = res.deleted
        except AgentsClientError as exc:
            agents_ok = False
            logger.error("julia: agents deletion failed for chat=%s (%s)", ref_log(chat_id), type(exc).__name__)

    def _apagar_no_sw() -> tuple[int, int, int]:
        removed = 0
        for col in ("chat_id", "raw_sender"):
            rows = (
                client.table("conversation_messages").delete()
                .eq("connection_id", str(connection.id)).in_(col, alias).execute().data or []
            )
            removed += len(rows)

        contatos = 0
        d = phone_digits(chat_id)
        if d:
            rows = (
                client.table("contacts").delete()
                .eq("org_id", str(connection.org_id)).eq("source", "whatsapp").eq("whatsapp_phone", d)
                .execute().data or []
            )
            contatos = len(rows)

        client.table("whatsapp_chats").delete().eq("connection_id", str(connection.id)).eq(
            "org_id", str(connection.org_id)
        ).in_("chat_id", alias).execute()

        # Julia foundation rows (contato + episodes + applied actions + events): the data subject's
        # right covers them too. Not swallowed -- a failure here must be loud, the request is not done.
        julia_contatos = julia_contatos_service.apagar_do_chat(client, connection.org_id, connection.id, alias)

        if buffer is not None:
            for a in alias:
                buffer.clear_conversation(lead_key(connection.id, a))
        return removed, contatos, julia_contatos

    removed, contatos, julia_contatos = await run_blocking(_apagar_no_sw)
    stream_ok = await _limpar_stream_do_chat(bus, connection_id=connection.id, aliases=set(alias))

    logger.info(
        "julia: deletion on request done conn=%s chat=%s sw_messages=%s sw_contacts=%s julia_contatos=%s agents_ok=%s", connection.id, ref_log(chat_id), removed, contatos, julia_contatos, agents_ok)
    return ResultadoApagar(removed, contatos, agents_ok, agents_apagou, julia_contatos, stream_ok)


async def _limpar_stream_do_chat(bus: Any, *, connection_id: Any, aliases: set[str]) -> bool:
    """Remove from the connection's inbox stream every event of the erased chat (`message.new` / `chat.upsert` carry the
    message text). Delete, not rewrite: a stream entry cannot be edited and clients re-fetch from the database. Never
    raises (type only in the log): the database erase above is the data subject's request and is already done;
    False tells the caller the purge did not run (the stream still ages out inside its own retention)."""
    if bus is None:
        return True
    from app.services.whatsapp_realtime import whatsapp_scope

    try:
        n = await bus.redact(whatsapp_scope(connection_id), lambda e: str(e.payload.get("chat_id") or "") in aliases)
        if n:
            logger.info("julia: %s realtime event(s) of the erased chat purged conn=%s", n, connection_id)
        return True
    except Exception as exc:  # noqa: BLE001 -- best-effort by contract: logged by type, reported via stream_ok
        logger.error("julia: realtime purge on erase failed conn=%s (%s)", connection_id, type(exc).__name__)
        return False


__all__ = [
    "DEFAULT_AGENT_KEY", "Elegibilidade", "HANDOFF_KIND", "LEAD_PREFIX", "MOTIVOS_HANDOFF",
    "ResultadoApagar", "SlidingWindowLimiter",
    "agents_token_for_org", "parse_instante", "apagar_dados_do_chat", "avaliar_elegibilidade", "chat_aliases",
    "destinatario_do_handoff", "encerrar_envio", "envio_em_curso",
    "exigir_aviso_completo", "exigir_destinatario_valido", "exigir_hmac_configurado",
    "is_group_chat", "is_lid",
    "lead_key", "limpar_erro_link", "ler_erro_link",
    "marcar_envio_em_curso", "mensagem_inicial_pronta", "reiniciar_janela_de_eco", "motivo_codigo_do_handoff", "notificar_handoff", "origem_e_eco_proprio", "parse_lead_key",
    "espera_para_turno", "phone_digits", "public_privacy_link",
    "registrar_erro_link", "resolve_agents_client", "sanitize_motivo",
    "usuario_e_admin_da_org",
]
