"""Julia event bus (`social_wiring.julia_eventos`, contract 2.2).

`emitir` appends one row; wave 6 renders the table as notifications (recipient
resolution + prefs live there, on top of this). Emitting NEVER raises into the caller:
an event is observability of a turn, so a failed insert is logged at ERROR and
reported as `None` -- it must not drop the reply to the lead.
"""
from __future__ import annotations

import logging
import re
from typing import Any, Callable, Optional
from uuid import UUID

logger = logging.getLogger(__name__)

TABLE = "julia_eventos"

#: The closed vocabulary (contract 8: 10 notification types + handoff of page 0), plus the
#: engine's own diagnostics. A later wave appends here -- the DB CHECK only guards the
#: token shape, so adding a type needs no migration.
#: `handoff` (maya-blocks S2): emitted by the lead turn's `_apply_handoff` with payload `{motivo_codigo}` -- a CLOSED
#: code (`julia_agente_service.MOTIVOS_HANDOFF`), never the model's free text. It is notifiable by vocabulary but kept
#: OUT of the generic fan-out (`julia_notificacoes_service.TIPOS_FANOUT`): the handoff already notifies its target.
TIPOS_NOTIFICAVEIS: frozenset[str] = frozenset({
    "pre_agendamento_visita", "cobranca_atendimento", "relatorio", "remarketing", "captacao",
    "atualizacao_base_imoveis", "novo_lead", "novo_atendimento", "nova_mensagem",
    "avaliacao_google", "handoff",
})
TIPOS_DIAGNOSTICO: frozenset[str] = frozenset({"acao_sem_handler", "acao_falhou", "resumo_falhou"})
#: Wave 4 (reengajamento): `reengajamento` is the timeline system event ("Lead não respondeu mais...");
#: `regua_sem_transporte` records a template attempt skipped until wave 12's Cloud transport exists.
TIPOS_REENGAJAMENTO: frozenset[str] = frozenset({"reengajamento", "regua_sem_transporte"})
#: Wave 13 (credito): `credito_analisado` (payload `{analise_id, status}` only -- never financial data).
TIPOS_CREDITO: frozenset[str] = frozenset({"credito_analisado"})
#: Follow-up: `imovel_consultado` = Julia looked a listing up through a read tool (payload `{ferramenta, codigos,
#: interacao_id}` -- codes only, no personal data). Not notifiable; Relatorios folds it into "top imoveis".
TIPOS_CONSULTA: frozenset[str] = frozenset({"imovel_consultado"})
#: Meta lead-form intake into Julia: payload `{status, motivo?, origem}` -- the outcome of the first-contact attempt
#: (`enviado` | `transporte_indisponivel` | `modelo_nao_aprovado` | `ja_em_atendimento` | `sem_telefone` | `erro`).
#: `primeiro_contato_portal` = the same for an OLX / ImovelWeb lead (payload `{status, motivo?, origem, origem_lead_id}`; Lais study S1).
TIPOS_PRIMEIRO_CONTATO: frozenset[str] = frozenset({"primeiro_contato_meta", "primeiro_contato_portal"})
#: The outbound gate (`julia_envio_gate`): `envio_bloqueado` = an automatic Julia send refused by a gate, payload
#: `{fluxo, motivo, connection_id}` -- the refuse-not-null record (never a silent skip). Not notifiable.
TIPOS_GATE: frozenset[str] = frozenset({"envio_bloqueado"})
#: Owner alerts (julia-v2 W0 / SW-G4): an integration or supervision hook broke. Payload `{codigo, ids}` only (ids,
#: no PII). Fanned out to the org's OWNERS ONLY, deduped per `(org, codigo, day)` -- `julia_notificacoes_service`.
#: `agents_contrato_invalido` = agents answered 422 to a turn (SW sent a shape agents' schema rejects: a bug on our
#: side); `supervisao_falha` = a supervision hook swallowed an error (`modules.supervisao.alertas.alertar`).
TIPOS_ALERTA_DONO: frozenset[str] = frozenset({"agents_contrato_invalido", "supervisao_falha"})
#: julia-v2 (agents hosts Julia): `lead_pronto` = the computed stage reached the CRM send (payload `{estagio, score,
#: enviado}` -- no slot values); `intencao_visita` = the lead wants to visit a listing (`{codigo, preferencia_horario}`);
#: `agente_nao_atendeu` = agents did not serve a turn (`{status}`: a control decision, never an error); `handoff_recebido`
#: = the hand-off note reached its human target. None notifiable by vocabulary: each already has its own sink/page.
#: `limite_para_humano` = agents did not serve a turn because a LIMIT stopped the lead (`limite_taxa` / `novo_lead_limitado` /
#: `loop_detectado`) and SW routed it to the org's operators (payload `{status, motivo_codigo, notificado}`; once per lead/hour).
#: `lead_sem_resposta_equipe` = the lead wrote into a conversation a person owns (agents answered `conversa_pausada` /
#: `conversa_com_outro_responsavel`) and SW told the person in charge (payload `{status, notificado_in_app, enviado_whatsapp, throttled}`).
#: `lead_opt_out` = the lead asked to stop and agents recorded the lead-level opt-out (payload `{origem, motivo,
#: interacao_id}`): SW's own timeline record -- agents notifies the org admins itself, so it is NOT notifiable here.
#: julia-v3 (CONTRACT §12): `relatorio_entregue` = a hand-off / conclusion report or an alert was delivered to the org's destination
#: (`{relatorio_id, tipo, status}`: enviado | falhou | sem_destino); `alerta_julia` = agents raised an alert (`{tipo, alerta_id}`);
#: `documento_identificacao` = the lead's ID document went to the intake (`{status, tipo_provavel, motivo?}`). Ids and statuses only;
#: not notifiable (each failure raises its own in-app alert).
TIPOS_JULIA_V2: frozenset[str] = frozenset({
    "lead_pronto", "intencao_visita", "agente_nao_atendeu", "handoff_recebido", "lead_opt_out", "limite_para_humano", "lead_sem_resposta_equipe",
    "relatorio_entregue", "alerta_julia", "documento_identificacao", "opt_out_notificado",
})
#: Lais study (owner 2026-11-17): `configuracao_alterada` = an org admin changed a Julia setting (payload `{area, chaves, total?,
#: com_dono?, ator}`: the area, the spec/setting keys, counts and the acting user id -- never a value, a name or a number).
#: Not notifiable: it is the measurable record of the change (who/when/what).
TIPOS_CONFIGURACAO: frozenset[str] = frozenset({"configuracao_alterada"})
#: Vídeos Prontos (Julia as an entry point to the YouTube upload, `julia_videos_prontos_service`): one per submission
#: transition, payload `{submissao_id, codigo?, batch_id?, publicados?, falhas?, ignorados?, tentativa?, motivo?}` -- ids,
#: the property code, counts and closed reason codes only. `video_pronto_ja_publicado` = every file of the folder was
#: already published (nothing uploaded); `video_pronto_substituido` = one previous video of the property set private
#: by a remake (`{submissao_id, codigo, youtube_video_id, upload_job_id?, target_format, resultado, erro?, origem}`,
#: `resultado` privado | recusado). Not notifiable by vocabulary: the owner notice is the scripted notification
#: (`notification_kinds` `video_pronto_*`). `video_pronto_config_alterado` = an org admin changed the org's Vídeos Prontos
#: setting (Julia > Configurações, `julia_videos_prontos_config_service`): `{antes, depois, chaves, ator}` where antes/depois
#: are `{ativo, connection_id, chat_id, privacy_status}` (antes = null on the first save) -- ids, the group JID and enums only.
TIPOS_VIDEOS_PRONTOS: frozenset[str] = frozenset({
    "video_pronto_recebido", "video_pronto_upload_iniciado", "video_pronto_concluido", "video_pronto_parcial",
    "video_pronto_falhou", "video_pronto_sem_videos", "video_pronto_incompleto", "video_pronto_ja_publicado",
    "video_pronto_substituido", "video_pronto_config_alterado",
    # 2026-12-15: a code + folder paired by MESSAGE time (`{submissao_id, codigo, mensagens, intervalo_s}`); the catch-up
    # read of the group after a line outage (`{status, motivo, lidas, novas, ja_vistas, ignoradas}`)
    "video_pronto_pareado", "video_pronto_grupo_recuperado",
    # `corrigir`: a mis-attributed submission undone (`{apagados, privados, falhas, escopo_insuficiente, campo}`)
    "video_pronto_corrigido",
})
#: The WhatsApp line dropped / came back (webhook `session.status`, `whatsapp_router._handle_session_status`): one
#: `linha_desconectada` per transition into FAILED (or STOPPED after WORKING), payload `{connection_id, status, julia_ativa,
#: destinatario_user_id}`; `linha_reconectada` when it is WORKING again after one (`{connection_id}`). Ids/statuses only. Not
#: fanned out by vocabulary: `julia_notificacoes_service.avisar_linha_desconectada` notifies the line's target itself.
#: The line watchdog (`julia_linha_vigia`): a repair attempt on a dead line (`linha_religamento_tentado`
#: `{connection_id, status_antes, origem}`), its outcome (`linha_religada` / `linha_religamento_falhou`
#: `{connection_id, status_antes, status_depois, passo, motivo}`), and a line that needs a human QR scan
#: (`linha_requer_qr`). Never a logout.
TIPOS_LINHA: frozenset[str] = frozenset({"linha_desconectada", "linha_reconectada", "linha_religamento_tentado",
                                         "linha_religada", "linha_religamento_falhou", "linha_requer_qr"})
TIPOS: frozenset[str] = (
    TIPOS_NOTIFICAVEIS | TIPOS_DIAGNOSTICO | TIPOS_REENGAJAMENTO | TIPOS_CREDITO | TIPOS_CONSULTA
    | TIPOS_PRIMEIRO_CONTATO | TIPOS_GATE | TIPOS_ALERTA_DONO | TIPOS_JULIA_V2 | TIPOS_CONFIGURACAO
    | TIPOS_VIDEOS_PRONTOS | TIPOS_LINHA
)

#: Post-insert sinks `(client, row) -> None` (wave 6 registers the notification fan-out). A seam, so no
#: emitting caller is edited; a failing sink is logged and never reaches the caller.
_SINKS: list[Callable[[Any, dict[str, Any]], None]] = []


def registrar_sink(fn: Callable[[Any, dict[str, Any]], None]) -> None:
    """Idempotent: registering the same callable twice keeps one."""
    if fn not in _SINKS:
        _SINKS.append(fn)


_TIPO_RE = re.compile(r"^[a-z][a-z0-9_]{2,39}$")  # mirrors `julia_eventos_tipo_valido`


def emitir(
    client: Any,
    org_id: UUID | str,
    tipo: str,
    contato_id: UUID | str | None = None,
    payload: Optional[dict[str, Any]] = None,
) -> Optional[dict[str, Any]]:
    """Insert one event; returns the stored row, or None when it could not be written.

    `client` is the schema-scoped service-role client (`get_scoped_admin_client("social_wiring")`).
    An unknown `tipo` is a programming error (logged, nothing written) -- the type list is the
    contract, a typo must not mint a new notification category."""
    if tipo not in TIPOS or not _TIPO_RE.match(tipo):
        logger.error("julia: refused to emit unknown event type %r (org=%s)", tipo, org_id)
        return None
    row = {
        "org_id": str(org_id),
        "tipo": tipo,
        "contato_id": str(contato_id) if contato_id else None,
        "payload": payload or {},
        "lido_por": [],
    }
    try:
        res = client.table(TABLE).insert(row).execute()
    except Exception as exc:
        logger.error("julia: could not write event %s (org=%s contato=%s) (%s)", tipo, org_id, contato_id, type(exc).__name__)
        return None
    data = res.data or []
    stored = data[0] if data else row
    for sink in tuple(_SINKS):
        try:
            sink(client, stored)
        except Exception as exc:
            logger.error("julia: event sink %s failed for %s (org=%s) (%s)", getattr(sink, "__name__", sink), tipo, org_id, type(exc).__name__)
    return stored


__all__ = ["TIPOS", "TIPOS_ALERTA_DONO", "TIPOS_CONSULTA", "TIPOS_DIAGNOSTICO", "TIPOS_NOTIFICAVEIS", "TIPOS_VIDEOS_PRONTOS", "emitir", "registrar_sink"]
