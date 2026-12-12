"""The Assistant's VALUE METRIC as recorded events (`social_wiring.assistant_valor_eventos`, migration 427).

Why: NoctusAI sells "managed operation" of the pre-sales assistant and, later, results-based pricing. That needs three numbers that exist as
dated rows written WHEN they happen, never reconstructed from mutable state. One append-only table, one row per fact, ids/enums/instants only
(no message text, no name, no phone). Written idempotently (`chave`), org-scoped, service-role only (tier:org).

THE THREE DEFINITIONS (owner-approved 2026-12-11; the same text lives in project-history/plans/modelo-de-negocio/metrica-de-valor-assistant.md)

1. `lead_qualificado` -- a lead is QUALIFIED when Julia's qualification, ALREADY computed by agents and used by the CRM send, says so: the
   computed stage reached the org's `estagio_minimo` (`julia_envio_service.estagio_atende`) OR agents emitted `lead_pronto`
   (`concluir_qualificacao`, the conclusive stage). This module invents NO rubric: it records the instant `enviar_por_estagio` decides
   "qualificado" (the same instant the CAPI `lead_qualificado` signal fires). ONE event per contato, ever (the first time); `gatilho` says which
   of the two reasons won. An org with no `estagio_minimo` rule only records qualification through `lead_pronto`.

2. `visita_confirmada` -- a visit is CONFIRMED when a visit Julia pre-scheduled (`julia_visitas`, status `solicitada`/`remarcada`) is
   confirmed by the agency (`julia_visitas_service.confirmar`, status -> `confirmada`). A request is NOT a confirmation; a visit that already
   happened (`pre_venda` `visita_feita`) is a different fact. ONE event per visit (a visit confirmed, rescheduled and confirmed again counts
   once), carrying the visit's start (`agendada_para`).

3. `primeira_resposta` -- TIME TO FIRST REPLY: from the lead's FIRST inbound message (the start of the contato's first episode,
   `julia_interacoes.iniciada_at`) to the first outbound reply, by Julia (`por=agente`) or by a person from the inbox (`por=humano`). Only the
   contato's FIRST episode counts (a lead that comes back a week later is not a new "first reply"), and a re-engagement is not a reply. The RAW
   pair (`inicio_em`, `ocorrido_em`) is stored and BOTH clocks are computed:
     - `segundos_corridos` = plain elapsed seconds;
     - `segundos_uteis`   = only the seconds inside the org's business hours (America/Sao_Paulo, the org's `julia_reengajamento_config`
       window + served weekdays; default 08:00-20:00, every day). NULL when the hours cannot be read (reported as missing, never guessed).
   One row per (contato, `por`); "the first reply" of a contato is the EARLIEST of its rows (the report does that).

4. `visita_realizada` / `visita_nao_realizada` -- the OUTCOME of a CRM visit (`visitas`), so "confirmed" can be read against "actually
   happened" (the attendance rate). Written where `visitas.status` leaves `pendente` (`roteiros_feedback_service.responder`,
   `roteiros_service.atualizar_visita`): `realizada` -> visita_realizada; `cancelada` / `nao_compareceu` -> visita_nao_realizada carrying
   `nao_realizada_motivo` (the closed enum of migration 219 as it stands since 338: cliente_nao_compareceu | cliente_desistiu |
   imovel_indisponivel | outro). `reagendada` is NOT an outcome (the visit moves; the new visit has its own). ONE outcome per visit: the first
   recorded stands. Recorded even when the atendimento has no lead (`lead_id` NULL): the fact exists, it just cannot join a lead cohort.
   In `resumo` each Julia confirmation is resolved by the FIRST not-yet-used outcome of the same lead at/after it (`julia_visitas` and `visitas`
   do not reference each other, so the lead is the only join; a confirmation whose contato has no lead stays `pendente`).

5. `proposta_criada` / `proposta_aceita` / `proposta_recusada` -- the lifecycle of ONE proposta (`atendimento_propostas`). A lead can have
   several propostas; each is its own entity (criada -> aceita | recusada). Written where the fact happens: `propostas.service.criar` /
   `.recusar`, `propostas.aceite.aceitar` (after the status step succeeded). ONE event per proposta and kind. Recorded even when the
   atendimento has no lead.

6. CLOSED DEAL / DISTRATO are NOT events of this table. Owner 2026-12-11: a deal is closed when the contract is signed AND the sinal is
   confirmed paid, and it can later be cancelled (distrato) -- event-sourced in card_hub's deal lifecycle. This module reads them through ONE
   function, `negocios_fechados`, and invents no closing rule of its own: until that source is wired it returns None and the funnel says
   `fechamento_fonte = "indisponivel"` (null numbers, never a fake zero).

ATTRIBUTION (owner 2026-12-11) -- every row names whoever owned THAT step, stamped at write time (`atribuicao` = the source):
  lead          lead_qualificado / primeira_resposta: the lead's corretor (`leads.corretor_id`), the lead's imovel; no responsável user.
  visita_julia  visita_confirmada: `julia_visitas.responsavel_user_id` + its imovel; no corretor (a Julia visit names a user, not a broker).
  visita_crm    visit outcomes: the card's brokers (`cliente_membros` -> `lead_corretores`; several = parceria, each credited), the roteiro's
                owner (`roteiros.gerado_por`, else `criado_por`) and `visitas.codigo`.
  proposta      proposta_*: the proposta's in-house intermediaries (`intermediarios[].corretor_id`), its author (`created_por`), its imovel,
                re-read from the stored row at each event (the intermediaries are usually filled after creation).
  `origem_id` is a LEAD property (the portal the lead came from) and rides on every row of that lead.

THE FUNNEL (`funil`, read side) -- COHORT = leads whose `data_entrada` falls in the period (America/Sao_Paulo days); their later events count
at any date. Two parts with an explicit unit boundary:
  LEADS (unit = lead): leads -> qualificados -> visita_marcada -> visita_realizada -> com_proposta. A lead is placed at its FURTHEST stage
    and counts at every stage up to it (a realised visit with no recorded confirmation counts as marcada; a proposta with no recorded visit
    counts as visited). Stage ranks: lead_qualificado 1; visita_confirmada / visita_nao_realizada 2; visita_realizada 3; proposta_* 4.
    `implicitos` says, per stage, how many were implied rather than recorded.
  PROPOSTAS (unit = proposta): the propostas of the cohort's leads. criadas -> aceitas -> fechadas. Desfecho of a proposta: fechada (its deal
    is closed and not distratado) | distratada (closed, then distrato) | aceita (accepted, no closed deal yet) | recusada | aberta. Reached
    "aceitas" = aceita + fechada + distratada (closing implies acceptance); "fechadas" = closed and NOT distratado (the current view);
    distratadas are their own number.
  STEP RATE = (entities that reached N and also reached N+1) / (entities that reached N): nested sets, so it is always <= 100%; null when no
  entity reached N.
  SPLITS: each stage is attributed to the owner of THAT stage (its event's attribution; an implied stage takes the attribution of the event
  that implied it, lead stages always the lead's). Row X at stage N = entities whose stage-N owner is X; its rate = how many of THOSE went on.
  A proposta's owner at criada/aceita is the attribution of its LAST lifecycle event; at fechada, the deal's (from `negocios_fechados`).
  An entity with several brokers counts under each (rows can sum to more than the total); no owner known = "(sem informação)"; a dimension
  that does not apply to a stage (responsável at lead stages) is null, not a bucket.

Writes are bookkeeping: a failure never undoes the reply / the confirmation. Callers use `registrar_seguro`, which logs, raises the visible
`supervisao_falha` alert (G4) and returns False. PostgREST is one call per transaction, so the event is written right AFTER the state change it
records and is idempotent on `chave` (a retry or replay writes once); a lost write is the alert, not a silent gap.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date, datetime, time as dtime, timedelta, timezone
from statistics import median
from typing import Any, Callable, Iterable, Optional, Sequence
from uuid import UUID
from zoneinfo import ZoneInfo

from noctusai_lib.domain.fact_log import FactLogConfig, SubjectColumn
from noctusai_lib.integrations.persistence.paging import iter_paged_rows

logger = logging.getLogger(__name__)

TABLE = "assistant_valor_eventos"

#: The table is a seed APPEND-ONLY FACT LOG (`noctusai_lib.domain.fact_log`): the facts ARE the record, there is no state row they explain
#: (so not a transition log). Migration 427 is rendered from this config + `VALOR_COLUMNS` / `VALOR_CONSTRAINTS`; change them only by
#: rendering a NEW migration (tests/services/test_assistant_valor_migration.py fails when the committed render drifts from them).
#: LGPD erasure: `assistant_valor_eventos_erase_subject(org, {"contato_id"|"lead_id": ...}, reason)` -- the one gated delete.
VALOR_LOG = FactLogConfig(
    schema="social_wiring",
    table=TABLE,
    subject=(SubjectColumn("contato_id"), SubjectColumn("lead_id")),
    probe_row=(
        ("tipo", "'lead_qualificado'"),
        ("gatilho", "'lead_pronto'"),
        ("atribuicao", "'lead'"),
        ("ocorrido_em", "now()"),
        ("chave", "'noc-probe-' || gen_random_uuid()::text"),
    ),
)
VALOR_COLUMNS: tuple[str, ...] = (
    "tipo text NOT NULL CHECK (tipo IN ('lead_qualificado', 'visita_confirmada', 'primeira_resposta', 'visita_realizada', "
    "'visita_nao_realizada', 'proposta_criada', 'proposta_aceita', 'proposta_recusada'))",
    "contato_id uuid",
    "lead_id uuid",
    "gatilho text CHECK (gatilho IS NULL OR gatilho IN ('estagio_minimo', 'lead_pronto'))",
    "estagio text",
    "por text CHECK (por IS NULL OR por IN ('agente', 'humano'))",
    "interacao_id uuid",
    "visita_id uuid",
    "nao_realizada_motivo text CHECK (nao_realizada_motivo IS NULL OR nao_realizada_motivo IN "
    "('cliente_nao_compareceu', 'cliente_desistiu', 'imovel_indisponivel', 'outro'))",
    "agendada_para timestamptz",
    "inicio_em timestamptz",
    "ocorrido_em timestamptz NOT NULL",
    "segundos_corridos integer CHECK (segundos_corridos IS NULL OR segundos_corridos >= 0)",
    "segundos_uteis integer CHECK (segundos_uteis IS NULL OR segundos_uteis >= 0)",
    "atribuicao text NOT NULL CHECK (atribuicao IN ('lead', 'visita_julia', 'visita_crm', 'proposta'))",
    "origem_id uuid",
    "corretor_ids uuid[] NOT NULL DEFAULT '{}'",
    "responsavel_user_id uuid",
    "imovel_codigo text",
    "proposta_id uuid",
    "atendimento_id uuid",
    "chave text NOT NULL",
)
VALOR_CONSTRAINTS: tuple[str, ...] = (
    "CONSTRAINT assistant_valor_eventos_forma CHECK ("
    "(tipo = 'primeira_resposta' AND contato_id IS NOT NULL AND por IS NOT NULL AND inicio_em IS NOT NULL AND segundos_corridos IS NOT NULL "
    "AND gatilho IS NULL AND nao_realizada_motivo IS NULL) "
    "OR (tipo = 'lead_qualificado' AND contato_id IS NOT NULL AND gatilho IS NOT NULL AND por IS NULL AND nao_realizada_motivo IS NULL) "
    "OR (tipo = 'visita_confirmada' AND contato_id IS NOT NULL AND visita_id IS NOT NULL AND por IS NULL AND gatilho IS NULL "
    "AND nao_realizada_motivo IS NULL) "
    "OR (tipo = 'visita_realizada' AND visita_id IS NOT NULL AND atendimento_id IS NOT NULL AND por IS NULL AND gatilho IS NULL "
    "AND nao_realizada_motivo IS NULL) "
    "OR (tipo = 'visita_nao_realizada' AND visita_id IS NOT NULL AND atendimento_id IS NOT NULL AND por IS NULL AND gatilho IS NULL "
    "AND nao_realizada_motivo IS NOT NULL) "
    "OR (tipo IN ('proposta_criada', 'proposta_aceita', 'proposta_recusada') AND proposta_id IS NOT NULL AND atendimento_id IS NOT NULL "
    "AND por IS NULL AND gatilho IS NULL AND nao_realizada_motivo IS NULL))",
)
T_INTERACOES = "julia_interacoes"
FUSO = ZoneInfo("America/Sao_Paulo")

LEAD_QUALIFICADO = "lead_qualificado"
VISITA_CONFIRMADA = "visita_confirmada"
PRIMEIRA_RESPOSTA = "primeira_resposta"
VISITA_REALIZADA = "visita_realizada"
VISITA_NAO_REALIZADA = "visita_nao_realizada"
PROPOSTA_CRIADA = "proposta_criada"
PROPOSTA_ACEITA = "proposta_aceita"
PROPOSTA_RECUSADA = "proposta_recusada"
EVENTOS_PROPOSTA = (PROPOSTA_CRIADA, PROPOSTA_ACEITA, PROPOSTA_RECUSADA)
TIPOS = (LEAD_QUALIFICADO, VISITA_CONFIRMADA, PRIMEIRA_RESPOSTA, VISITA_REALIZADA, VISITA_NAO_REALIZADA, *EVENTOS_PROPOSTA)
ATRIBUICOES = ("lead", "visita_julia", "visita_crm", "proposta")
DESFECHOS = (VISITA_REALIZADA, VISITA_NAO_REALIZADA)
#: the closed `nao_realizada_motivo` enum (migration 219 + 338); `cliente_nao_compareceu` is what a `nao_compareceu` status maps to
MOTIVOS_NAO_REALIZADA = ("cliente_nao_compareceu", "cliente_desistiu", "imovel_indisponivel", "outro")
GATILHOS = ("estagio_minimo", "lead_pronto")
POR = ("agente", "humano")

#: default report window and its ceiling (days)
JANELA_PADRAO_DIAS = 30
JANELA_MAX_DIAS = 366
#: a business-hours calculation never walks more than this many calendar days (a reply later than that is reported with `segundos_uteis` NULL)
_DIAS_UTEIS_MAX = 400


def chave_qualificado(contato_id: Any) -> str:
    return f"lead_qualificado:{contato_id}"


def chave_visita(visita_id: Any) -> str:
    return f"visita_confirmada:{visita_id}"


def chave_desfecho(tipo: str, visita_id: Any) -> str:
    return f"{tipo}:{visita_id}"


def chave_proposta(tipo: str, proposta_id: Any) -> str:
    return f"{tipo}:{proposta_id}"


def chave_primeira_resposta(contato_id: Any, por: str) -> str:
    return f"primeira_resposta:{contato_id}:{por}"


def _ts(v: Any) -> Optional[datetime]:
    if not v:
        return None
    if isinstance(v, datetime):
        return v if v.tzinfo else v.replace(tzinfo=timezone.utc)
    try:
        d = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


# ── the two clocks (pure) ───────────────────────────────────────────────────
def segundos_corridos(inicio: datetime, fim: datetime) -> int:
    """Plain elapsed seconds, never negative (a clock skew reads as 0, not a negative reply time)."""
    return max(0, int((fim - inicio).total_seconds()))


def segundos_uteis(inicio: datetime, fim: datetime, abertura: dtime, fechamento: dtime, dias: Iterable[int]) -> Optional[int]:
    """Seconds of [inicio, fim] that fall inside the business window `abertura <= local time < fechamento` (America/Sao_Paulo) on the
    ISO weekdays in `dias` (1 = Monday .. 7 = Sunday). None when the span is longer than `_DIAS_UTEIS_MAX` days (unprovable cheaply)."""
    if fim <= inicio:
        return 0
    dias_ok = frozenset(int(d) for d in dias)
    ini, fi = inicio.astimezone(FUSO), fim.astimezone(FUSO)
    if (fi.date() - ini.date()).days > _DIAS_UTEIS_MAX:
        return None
    total = 0.0
    dia = ini.date()
    while dia <= fi.date():
        if dia.isoweekday() in dias_ok:
            abre = datetime.combine(dia, abertura, tzinfo=FUSO)
            fecha = datetime.combine(dia, fechamento, tzinfo=FUSO)
            a, b = max(abre, ini), min(fecha, fi)
            if b > a:
                total += (b - a).total_seconds()
        dia += timedelta(days=1)
    return int(total)


def _horario_da_org(client: Any, org_id: Any) -> Optional[tuple[dtime, dtime, Sequence[int]]]:
    """The org's business window, or None when it is unreadable (the util clock is then NULL, never guessed)."""
    from app.services import julia_reengajamento_service as reeng  # lazy: that module imports the contatos service we are called from

    try:
        h = reeng.horario_da_org(client, org_id)
    except Exception as exc:  # unreadable stored hours / a DB error: the corrido clock still stands
        logger.warning("assistant_valor: business hours unreadable for org=%s (%s) -- segundos_uteis stays NULL", org_id, type(exc).__name__)
        return None
    return h.abertura, h.fechamento, tuple(h.dias)


# ── writes ──────────────────────────────────────────────────────────────────
def _existe(client: Any, org_id: Any, chave: str) -> bool:
    rows = client.table(TABLE).select("id").eq("org_id", str(org_id)).eq("chave", chave).limit(1).execute().data or []
    return bool(rows)


def _gravar(client: Any, org_id: Any, chave: str, row: dict[str, Any]) -> bool:
    """Idempotent insert. True = a NEW row was written; False = the fact was already recorded."""
    if _existe(client, org_id, chave):
        return False
    corpo = {"org_id": str(org_id), "chave": chave, **{k: (str(v) if isinstance(v, UUID) else v) for k, v in row.items()}}
    rows = client.table(TABLE).upsert(corpo, on_conflict="org_id,chave", ignore_duplicates=True).execute().data
    return bool(rows) if rows is not None else True


def _lead(client: Any, org_id: Any, lead_id: Any) -> dict[str, Any]:
    if not lead_id:
        return {}
    rows = client.table("leads").select("origem_id,corretor_id,codigo_imovel").eq("org_id", str(org_id)).eq("id", str(lead_id)).limit(1).execute().data or []
    return rows[0] if rows else {}


def _ids(xs: Iterable[Any]) -> list[str]:
    """Distinct, ordered, stringified ids (NULLs dropped)."""
    out: list[str] = []
    for x in xs:
        if x and str(x) not in out:
            out.append(str(x))
    return out


def atribuicao_lead(client: Any, org_id: Any, lead_id: Any) -> dict[str, Any]:
    """Lead stages: the lead's corretor, origem and imovel; no responsável user."""
    lead = _lead(client, org_id, lead_id)
    return {"atribuicao": "lead", "origem_id": lead.get("origem_id"), "corretor_ids": _ids([lead.get("corretor_id")]),
            "responsavel_user_id": None, "imovel_codigo": lead.get("codigo_imovel") or None}


def atribuicao_visita_julia(client: Any, org_id: Any, lead_id: Any, visita: dict[str, Any]) -> dict[str, Any]:
    """visita_confirmada: the visit's responsible user and its imovel (the lead's when the visit names none); no broker is known."""
    lead = _lead(client, org_id, lead_id)
    return {"atribuicao": "visita_julia", "origem_id": lead.get("origem_id"), "corretor_ids": [],
            "responsavel_user_id": visita.get("responsavel_user_id") or None,
            "imovel_codigo": visita.get("codigo_imovel") or lead.get("codigo_imovel") or None}


def membros_do_card(client: Any, org_id: Any, cliente_id: Any) -> list[str]:
    """The brokers assigned to the card (`cliente_membros.lead_corretor_id`): who runs its visits. Several = parceria."""
    if not cliente_id:
        return []
    rows = client.table("cliente_membros").select("lead_corretor_id").eq("org_id", str(org_id)).eq("cliente_id", str(cliente_id)).execute().data or []
    return _ids(r.get("lead_corretor_id") for r in rows)


def atribuicao_visita_crm(client: Any, org_id: Any, visita_id: Any, atendimento: dict[str, Any]) -> dict[str, Any]:
    """CRM visit outcome: the card's brokers, the roteiro's owner (gerado_por, else criado_por) and the visit's imovel."""
    org = str(org_id)
    vis = client.table("visitas").select("codigo,roteiro_id").eq("org_id", org).eq("id", str(visita_id)).limit(1).execute().data or []
    v = vis[0] if vis else {}
    rot: list[dict[str, Any]] = []
    if v.get("roteiro_id"):
        rot = client.table("roteiros").select("gerado_por,criado_por").eq("org_id", org).eq("id", str(v["roteiro_id"])).limit(1).execute().data or []
    dono = (rot[0].get("gerado_por") or rot[0].get("criado_por")) if rot else None
    return {"atribuicao": "visita_crm", "origem_id": _lead(client, org_id, atendimento.get("lead_id")).get("origem_id"),
            "corretor_ids": membros_do_card(client, org_id, atendimento.get("cliente_id")),
            "responsavel_user_id": dono or None, "imovel_codigo": v.get("codigo") or None}


def atribuicao_proposta(client: Any, org_id: Any, lead_id: Any, proposta: dict[str, Any]) -> dict[str, Any]:
    """proposta_*: the proposta's in-house intermediaries, its author and its imovel, from the STORED row (re-read: the intermediaries are
    usually filled after creation, so each event carries the attribution as of its own instant)."""
    rows = (client.table("atendimento_propostas").select("intermediarios,created_por,imovel_codigo").eq("org_id", str(org_id))
            .eq("id", str(proposta["id"])).limit(1).execute().data or [])
    p = {**proposta, **(rows[0] if rows else {})}
    inter = p.get("intermediarios") or []
    return {"atribuicao": "proposta", "origem_id": _lead(client, org_id, lead_id).get("origem_id"),
            "corretor_ids": _ids(i.get("corretor_id") for i in inter if isinstance(i, dict)),
            "responsavel_user_id": p.get("created_por") or None, "imovel_codigo": p.get("imovel_codigo") or None}


def registrar_lead_qualificado(
    client: Any, org_id: Any, contato: dict[str, Any], *, gatilho: str, estagio: Optional[str] = None, agora: Optional[datetime] = None,
) -> bool:
    if gatilho not in GATILHOS:
        raise ValueError(f"gatilho must be one of {GATILHOS}, got {gatilho!r}")
    return _gravar(client, org_id, chave_qualificado(contato["id"]), {
        "tipo": LEAD_QUALIFICADO, "contato_id": contato["id"], "lead_id": contato.get("lead_id"), "gatilho": gatilho,
        "estagio": estagio or None, "ocorrido_em": (agora or datetime.now(timezone.utc)).isoformat(),
        **atribuicao_lead(client, org_id, contato.get("lead_id")),
    })


def registrar_visita_confirmada(
    client: Any, org_id: Any, visita: dict[str, Any], contato: dict[str, Any], *, agora: Optional[datetime] = None,
) -> bool:
    return _gravar(client, org_id, chave_visita(visita["id"]), {
        "tipo": VISITA_CONFIRMADA, "contato_id": visita.get("contato_id") or contato.get("id"), "lead_id": contato.get("lead_id"),
        "visita_id": visita["id"], "agendada_para": visita.get("inicio"), "ocorrido_em": (agora or datetime.now(timezone.utc)).isoformat(),
        **atribuicao_visita_julia(client, org_id, contato.get("lead_id"), visita),
    })


def _lead_do_contato(client: Any, contato_id: Any) -> Any:
    rows = client.table("julia_contatos").select("lead_id").eq("id", str(contato_id)).limit(1).execute().data or []
    return rows[0].get("lead_id") if rows else None


def registrar_primeira_resposta(
    client: Any, org_id: Any, interacao: dict[str, Any], *, por: str, agora: Optional[datetime] = None,
) -> bool:
    """`interacao` = the OPEN episode the reply belongs to. Only the contato's FIRST episode counts (see the module docstring)."""
    if por not in POR:
        raise ValueError(f"por must be one of {POR}, got {por!r}")
    contato_id = interacao["contato_id"]
    primeira = (
        client.table(T_INTERACOES).select("id").eq("contato_id", str(contato_id)).order("iniciada_at").limit(1).execute().data or []
    )
    if primeira and str(primeira[0]["id"]) != str(interacao["id"]):
        return False
    inicio, fim = _ts(interacao.get("iniciada_at")), (agora or datetime.now(timezone.utc))
    if inicio is None:
        raise ValueError("the episode has no iniciada_at: the first-reply time is unprovable")
    h = _horario_da_org(client, org_id)
    lead_id = _lead_do_contato(client, contato_id)
    return _gravar(client, org_id, chave_primeira_resposta(contato_id, por), {
        "tipo": PRIMEIRA_RESPOSTA, "contato_id": contato_id, "lead_id": lead_id, "interacao_id": interacao["id"], "por": por,
        "inicio_em": inicio.isoformat(), "ocorrido_em": fim.isoformat(),
        "segundos_corridos": segundos_corridos(inicio, fim),
        "segundos_uteis": segundos_uteis(inicio, fim, *h) if h else None,
        **atribuicao_lead(client, org_id, lead_id),
    })


def motivo_do_status(status: str, cancelada_motivo: Optional[str]) -> Optional[str]:
    """The `nao_realizada_motivo` of a CRM visit status, or None when the status is not a "did not happen" outcome."""
    if status == "nao_compareceu":
        return "cliente_nao_compareceu"
    if status == "cancelada":
        return cancelada_motivo if cancelada_motivo in MOTIVOS_NAO_REALIZADA else "outro"
    return None


def _atendimento(client: Any, org_id: Any, atendimento_id: Any) -> dict[str, Any]:
    rows = (client.table("atendimentos").select("lead_id,cliente_id").eq("org_id", str(org_id)).eq("id", str(atendimento_id))
            .limit(1).execute().data or [])
    return rows[0] if rows else {}


def registrar_desfecho_visita(
    client: Any, org_id: Any, visita_id: Any, atendimento_id: Any, status: str, *, cancelada_motivo: Optional[str] = None,
    agora: Optional[datetime] = None,
) -> bool:
    """Record the outcome of the CRM visit `visita_id` (status now `realizada` / `cancelada` / `nao_compareceu`; any other status records nothing).
    The first outcome of a visit stands (a later correction, or the other kind, writes nothing). Attribution: `atribuicao_visita_crm`."""
    if status == "realizada":
        tipo, motivo = VISITA_REALIZADA, None
    else:
        tipo, motivo = VISITA_NAO_REALIZADA, motivo_do_status(status, cancelada_motivo)
        if motivo is None:
            return False
    outro = VISITA_NAO_REALIZADA if tipo == VISITA_REALIZADA else VISITA_REALIZADA
    if _existe(client, org_id, chave_desfecho(outro, visita_id)):
        return False
    atd = _atendimento(client, org_id, atendimento_id)
    return _gravar(client, org_id, chave_desfecho(tipo, visita_id), {
        "tipo": tipo, "lead_id": atd.get("lead_id"), "atendimento_id": atendimento_id, "visita_id": visita_id, "nao_realizada_motivo": motivo,
        "ocorrido_em": (agora or datetime.now(timezone.utc)).isoformat(),
        **atribuicao_visita_crm(client, org_id, visita_id, atd),
    })


def registrar_proposta(
    client: Any, org_id: Any, tipo: str, proposta: dict[str, Any], *, agora: Optional[datetime] = None,
) -> bool:
    """`proposta_criada` / `proposta_aceita` / `proposta_recusada` for `proposta` (an `atendimento_propostas` row: at least id + atendimento_id).
    One event per proposta and kind. Attribution: `atribuicao_proposta` (re-read from the stored row)."""
    if tipo not in EVENTOS_PROPOSTA:
        raise ValueError(f"tipo must be one of {EVENTOS_PROPOSTA}, got {tipo!r}")
    lead_id = _atendimento(client, org_id, proposta["atendimento_id"]).get("lead_id")
    return _gravar(client, org_id, chave_proposta(tipo, proposta["id"]), {
        "tipo": tipo, "lead_id": lead_id, "atendimento_id": proposta["atendimento_id"], "visita_id": proposta.get("visita_id"),
        "proposta_id": proposta["id"], "ocorrido_em": (agora or datetime.now(timezone.utc)).isoformat(),
        **atribuicao_proposta(client, org_id, lead_id, proposta),
    })


def registrar_seguro(client: Any, org_id: Any, codigo: str, ids: dict[str, Any], escrever: Callable[[], bool]) -> bool:
    """Run one of the writers above as bookkeeping: NEVER raises. A failure logs and raises the visible `supervisao_falha` alert (ids only)."""
    try:
        return bool(escrever())
    except Exception as exc:
        logger.error("assistant_valor: event %s not recorded org=%s (%s)", codigo, org_id, type(exc).__name__)
        from app.modules.supervisao import alertas  # lazy: alertas -> notificacoes -> ... would cycle at import time

        alertas.alertar(client, org_id, codigo, ids)
        return False


# ── the read side ───────────────────────────────────────────────────────────
def janela(desde: Optional[date], ate: Optional[date], *, hoje: Optional[date] = None) -> tuple[date, date]:
    """`[desde, ate]` in calendar days of America/Sao_Paulo, both inclusive. Default: the last 30 days up to today. ValueError when inverted or
    wider than a year."""
    hoje = hoje or datetime.now(FUSO).date()
    fim = ate or hoje
    ini = desde or (fim - timedelta(days=JANELA_PADRAO_DIAS - 1))
    if ini > fim:
        raise ValueError("janela_invertida")
    if (fim - ini).days + 1 > JANELA_MAX_DIAS:
        raise ValueError("janela_longa_demais")
    return ini, fim


def _mediana(xs: list[int]) -> Optional[int]:
    return int(median(xs)) if xs else None


def _estatistica(rows: list[dict[str, Any]]) -> dict[str, Any]:
    corr = [int(r["segundos_corridos"]) for r in rows if r.get("segundos_corridos") is not None]
    uteis = [int(r["segundos_uteis"]) for r in rows if r.get("segundos_uteis") is not None]
    return {
        "n": len(rows), "mediana_corrido_s": _mediana(corr), "mediana_util_s": _mediana(uteis),
        "n_sem_util": len(rows) - len(uteis),
    }


def _desfechos_da_coorte(confirmadas: list[dict[str, Any]], desfechos: list[dict[str, Any]]) -> dict[str, Any]:
    """Resolve each confirmation (oldest first) by the first not-yet-used outcome of the same lead at/after it. Pure."""
    infinito = datetime.max.replace(tzinfo=timezone.utc)
    livres = sorted((d for d in desfechos if d.get("lead_id")), key=lambda d: _ts(d["ocorrido_em"]) or infinito)
    realizadas, nao, pendentes = 0, {m: 0 for m in MOTIVOS_NAO_REALIZADA}, 0
    for c in sorted(confirmadas, key=lambda e: _ts(e["ocorrido_em"]) or infinito):
        quando = _ts(c["ocorrido_em"]) or infinito
        achado = next((d for d in livres if str(d["lead_id"]) == str(c.get("lead_id")) and (_ts(d["ocorrido_em"]) or infinito) >= quando), None) \
            if c.get("lead_id") else None
        if achado is None:
            pendentes += 1
            continue
        livres.remove(achado)
        if achado.get("tipo") == VISITA_REALIZADA:
            realizadas += 1
        else:
            nao[achado.get("nao_realizada_motivo") or "outro"] += 1
    total_nao = sum(nao.values())
    n = len(confirmadas)
    return {
        "confirmadas": n, "realizadas": realizadas, "nao_realizadas": {"total": total_nao, "por_motivo": nao}, "pendentes": pendentes,
        "taxa_comparecimento": round(realizadas / n, 4) if n else None,
    }


def calcular(eventos: Sequence[dict[str, Any]], desfechos: Optional[Sequence[dict[str, Any]]] = None) -> dict[str, Any]:
    """The org's numbers from its events (pure). `primeira_resposta` is folded to ONE row per contato: the earliest reply of either kind;
    `por_agente` / `por_humano` count how those firsts split. `eventos` = the events of the period; `desfechos` = the visit outcomes to resolve the
    period's confirmations against (outcomes can come AFTER the period; default: the outcomes inside `eventos`)."""
    qual = [e for e in eventos if e.get("tipo") == LEAD_QUALIFICADO]
    vis = [e for e in eventos if e.get("tipo") == VISITA_CONFIRMADA]
    no_periodo = [e for e in eventos if e.get("tipo") in DESFECHOS]
    primeiras: dict[str, dict[str, Any]] = {}
    for e in eventos:
        if e.get("tipo") != PRIMEIRA_RESPOSTA:
            continue
        cid = str(e["contato_id"])
        atual = primeiras.get(cid)
        if atual is None or (_ts(e["ocorrido_em"]) or datetime.max.replace(tzinfo=timezone.utc)) < (_ts(atual["ocorrido_em"]) or datetime.max.replace(tzinfo=timezone.utc)):
            primeiras[cid] = e
    pr = list(primeiras.values())
    motivos = {m: sum(1 for e in no_periodo if e.get("tipo") == VISITA_NAO_REALIZADA and e.get("nao_realizada_motivo") == m) for m in MOTIVOS_NAO_REALIZADA}
    return {
        "leads_qualificados": {"total": len(qual), **{g: sum(1 for e in qual if e.get("gatilho") == g) for g in GATILHOS}},
        "visitas_confirmadas": {"total": len(vis)},
        # the cohort: visits CONFIRMED in the period and what became of them (see the module docstring, item 4)
        "visitas_resultado": _desfechos_da_coorte(vis, list(no_periodo if desfechos is None else desfechos)),
        # the same facts counted by the day the outcome was recorded, whichever confirmation it belongs to
        "visitas_desfechos_no_periodo": {
            "realizadas": sum(1 for e in no_periodo if e.get("tipo") == VISITA_REALIZADA),
            "nao_realizadas": {"total": sum(motivos.values()), "por_motivo": motivos},
        },
        "tempo_primeira_resposta": {
            **_estatistica(pr),
            "por_agente": sum(1 for e in pr if e.get("por") == "agente"),
            "por_humano": sum(1 for e in pr if e.get("por") == "humano"),
        },
    }


def resumo(client: Any, org_id: Any, desde: date, ate: date) -> dict[str, Any]:
    """Per-org counts and medians over `[desde, ate]` (America/Sao_Paulo days, inclusive), by the instant each event happened."""
    ini = datetime.combine(desde, dtime.min, tzinfo=FUSO).astimezone(timezone.utc).isoformat()
    fim = datetime.combine(ate + timedelta(days=1), dtime.min, tzinfo=FUSO).astimezone(timezone.utc).isoformat()
    colunas = "tipo,contato_id,lead_id,gatilho,por,nao_realizada_motivo,ocorrido_em,segundos_corridos,segundos_uteis"
    rows = list(iter_paged_rows(
        lambda a, b: client.table(TABLE).select(colunas)
        .eq("org_id", str(org_id)).gte("ocorrido_em", ini).lt("ocorrido_em", fim).order("id").range(a, b).execute().data,
        label="assistant_valor resumo",
    ))
    # a confirmation of the period can be resolved AFTER the period: read the outcomes from the window's start onward, no upper bound
    desfechos = list(iter_paged_rows(
        lambda a, b: client.table(TABLE).select(colunas).eq("org_id", str(org_id)).in_("tipo", list(DESFECHOS))
        .gte("ocorrido_em", ini).order("id").range(a, b).execute().data,
        label="assistant_valor desfechos",
    ))
    return {"org_id": str(org_id), "desde": desde.isoformat(), "ate": ate.isoformat(), "fuso": "America/Sao_Paulo", **calcular(rows, desfechos)}


# ── closed deals: ONE interface to card_hub's deal lifecycle ────────────────
@dataclass(frozen=True)
class NegocioFechado:
    """A deal that CLOSED (contract signed AND sinal confirmed paid) per card_hub's deal-lifecycle events, possibly later cancelled
    (`distratado_em`). `proposta_id` = the proposta it closed, when the source knows it (else the atendimento's accepted proposta is used).
    `corretor_ids` / `responsavel_user_id` = the DEAL's owner(s), the attribution of the funnel's `fechadas` stage."""

    atendimento_id: str
    fechado_em: str
    proposta_id: Optional[str] = None
    distratado_em: Optional[str] = None
    corretor_ids: tuple[str, ...] = ()
    responsavel_user_id: Optional[str] = None


def negocios_fechados(client: Any, org_id: Any, atendimento_ids: Sequence[str]) -> Optional[list[NegocioFechado]]:
    """THE ONE PLACE the funnel learns which deals closed (and which were distratados). It reads card_hub's deal-lifecycle projection
    (branch feat/sw-negocio-fechamento-e-marcos) -- NOT a rule of this module. Until that source is wired this returns None ("the source does
    not exist yet"), which the funnel reports as `fechamento_fonte = "indisponivel"` with null numbers, never as zero closed deals.
    Wiring (contract known): call `social_wiring.negocios_fechamentos(org, <cohort start>, <today>)` and fold it with `negocios_de_eventos`.
    NOC-REMEDIATE[assistant-valor-fechamento-fonte]: read the card_hub closed-deal projection here once it lands -- 2026-12-11."""
    del client, org_id, atendimento_ids
    return None


#: the deal-lifecycle contract's event kinds (`social_wiring.negocios_fechamentos`, branch feat/sw-negocio-fechamento-e-marcos)
EVENTO_FECHAMENTO = "fechamento"
EVENTO_DISTRATO = "distrato"


def negocios_de_eventos(linhas: Iterable[dict], atendimento_ids: Sequence[str]) -> list[NegocioFechado]:
    """Fold the deal-lifecycle rows (`social_wiring.negocios_fechamentos(p_org, p_de, p_ate)`: one row per 'fechamento' / 'distrato'
    event, with `ocorrido_em`, `atendimento_id`, `proposta_id` = the latest accepted proposta, `corretor_ids`) into NegocioFechado, keeping
    only `atendimento_ids`. Pure. Each 'fechamento' is a deal (`fechado_em` = its `ocorrido_em`); a 'distrato' (terminal, only on a closed
    deal) sets `distratado_em` on the latest open deal of its atendimento that closed before it. The closing RULE (contract signed AND
    every sinal parcela paid) lives in that SQL, never here. A distrato with no prior fechamento in the rows, or an unknown event kind, is
    refused (ValueError), never skipped: the caller reads from the cohort's start, so the fechamento is always in range."""
    quer = {str(a) for a in atendimento_ids}
    eventos = sorted(
        (r for r in linhas if str(r.get("atendimento_id")) in quer),
        key=lambda r: (str(r["ocorrido_em"]), r["evento"] != EVENTO_FECHAMENTO),  # same instant: the fechamento first
    )
    negocios: list[dict] = []
    for r in eventos:
        atd = str(r["atendimento_id"])
        if r["evento"] == EVENTO_FECHAMENTO:
            negocios.append({"atendimento_id": atd, "fechado_em": str(r["ocorrido_em"]),
                             "proposta_id": str(r["proposta_id"]) if r.get("proposta_id") else None, "distratado_em": None,
                             "corretor_ids": tuple(str(c) for c in (r.get("corretor_ids") or [])), "responsavel_user_id": None})
        elif r["evento"] == EVENTO_DISTRATO:
            aberto = next((n for n in reversed(negocios) if n["atendimento_id"] == atd and n["distratado_em"] is None), None)
            if aberto is None:
                raise ValueError(f"distrato_sem_fechamento: atendimento {atd} at {r['ocorrido_em']}")
            aberto["distratado_em"] = str(r["ocorrido_em"])
        else:
            raise ValueError(f"evento_desconhecido: {r['evento']!r}")
    return [NegocioFechado(**n) for n in negocios]


# ── the conversion funnel (read side) ───────────────────────────────────────
DIMENSOES = ("nenhuma", "origem", "categoria_origem", "corretor", "responsavel", "imovel")
ETAPAS_LEAD = ("leads", "qualificados", "visita_marcada", "visita_realizada", "com_proposta")
ETAPAS_PROPOSTA = ("criadas", "aceitas", "fechadas")
DESFECHOS_PROPOSTA = ("aberta", "recusada", "aceita", "fechada", "distratada")
#: event kind -> the lead stage it proves (furthest-stage rule: reaching a stage counts every earlier one)
_RANK_LEAD = {LEAD_QUALIFICADO: 1, VISITA_CONFIRMADA: 2, VISITA_NAO_REALIZADA: 2, VISITA_REALIZADA: 3,
              PROPOSTA_CRIADA: 4, PROPOSTA_ACEITA: 4, PROPOSTA_RECUSADA: 4}
_ETAPAS_DE_LEAD = 2  # stages 0 (entered) and 1 (qualified) are LEAD stages: always the lead's attribution
SEM_VALOR = "(sem informação)"
SEM_VALOR_CHAVE = "sem_informacao"
_INF = "9999"


def _taxa(n: Optional[int], d: Optional[int]) -> Optional[float]:
    return round(n / d, 4) if n is not None and d else None


def _atrib_do_lead(lead: dict[str, Any]) -> dict[str, Any]:
    return {"atribuicao": "lead", "origem_id": lead.get("origem_id"), "corretor_ids": _ids([lead.get("corretor_id")]),
            "responsavel_user_id": None, "imovel_codigo": lead.get("codigo_imovel") or None}


def _atrib_do_evento(e: dict[str, Any]) -> dict[str, Any]:
    return {"atribuicao": e.get("atribuicao"), "corretor_ids": _ids(e.get("corretor_ids") or []),
            "responsavel_user_id": e.get("responsavel_user_id") or None, "imovel_codigo": e.get("imovel_codigo") or None}


class _Rotulos:
    def __init__(self, origens: dict[str, dict[str, Any]], corretores: dict[str, str], responsaveis: dict[str, str]):
        self.origens, self.corretores, self.responsaveis = origens, corretores, responsaveis

    def chaves(self, dimensao: str, lead: dict[str, Any], atrib: dict[str, Any]) -> Optional[list[Optional[str]]]:
        """The row keys an entity counts under at one stage; None = the dimension does not apply to that stage; [None] = no owner known."""
        if dimensao in ("origem", "categoria_origem"):
            oid = lead.get("origem_id")
            if dimensao == "origem":
                return [str(oid)] if oid else [None]
            cat = self.origens.get(str(oid), {}).get("categoria") if oid else None
            return [cat] if cat else [None]
        if dimensao == "corretor":
            return list(atrib["corretor_ids"]) or [None]
        if dimensao == "responsavel":
            if atrib.get("atribuicao") == "lead":
                return None
            return [str(atrib["responsavel_user_id"])] if atrib.get("responsavel_user_id") else [None]
        if dimensao == "imovel":
            return [atrib["imovel_codigo"]] if atrib.get("imovel_codigo") else [None]
        return None

    def rotulo(self, dimensao: str, chave: Optional[str]) -> tuple[str, dict[str, Any]]:
        if chave is None:
            return SEM_VALOR, {}
        if dimensao == "origem":
            o = self.origens.get(chave, {})
            return o.get("label") or SEM_VALOR, {"categoria": o.get("categoria")}
        if dimensao == "corretor":
            return self.corretores.get(chave) or "Corretor sem nome", {}
        if dimensao == "responsavel":
            return self.responsaveis.get(chave) or "Responsável sem nome", {}
        return chave, {}


def _dono_por_etapa(lead: dict[str, Any], evs: list[dict[str, Any]]) -> tuple[int, list[dict[str, Any]], list[bool]]:
    """(furthest stage, owner attribution of each stage 0..furthest, implied flag of each stage) of ONE lead. Pure."""
    rank = max((_RANK_LEAD[e["tipo"]] for e in evs), default=0)
    donos, implicito = [_atrib_do_lead(lead)], [False]
    for n in range(1, rank + 1):
        proprio = next((e for e in evs if _RANK_LEAD[e["tipo"]] == n), None)
        if proprio is not None:
            donos.append(_atrib_do_lead(lead) if n < _ETAPAS_DE_LEAD else _atrib_do_evento(proprio))
            implicito.append(False)
            continue
        menor = min(_RANK_LEAD[e["tipo"]] for e in evs if _RANK_LEAD[e["tipo"]] > n)
        quem = next(e for e in evs if _RANK_LEAD[e["tipo"]] == menor)
        donos.append(_atrib_do_lead(lead) if n < _ETAPAS_DE_LEAD else _atrib_do_evento(quem))
        implicito.append(True)
    return rank, donos, implicito


def _linha_vazia(etapas: Sequence[str], dimensao: str, aplica: Callable[[str, int], bool]) -> list[dict[str, Any]]:
    return [{"etapa": nome, "n": 0 if aplica(dimensao, i) else None, "avancaram": (0 if aplica(dimensao, i) else None) if i < len(etapas) - 1 else None}
            for i, nome in enumerate(etapas)]


def _fechar_linha(etapas: list[dict[str, Any]]) -> list[dict[str, Any]]:
    for c in etapas:
        c["taxa"] = _taxa(c["avancaram"], c["n"])
    return etapas


def _aplica_lead(dimensao: str, i: int) -> bool:
    return not (dimensao == "responsavel" and i < _ETAPAS_DE_LEAD)


def _desfecho_e_negocio(pid: str, evs: list[dict[str, Any]], negocio: Optional[NegocioFechado]) -> str:
    if negocio is not None:
        return "distratada" if negocio.distratado_em else "fechada"
    tipos = {e["tipo"] for e in evs}
    if PROPOSTA_ACEITA in tipos:
        return "aceita"
    if PROPOSTA_RECUSADA in tipos:
        return "recusada"
    return "aberta"


def _propostas_da_coorte(
    leads_ids: set[str], eventos: Sequence[dict[str, Any]], negocios: Optional[Sequence[NegocioFechado]],
) -> tuple[dict[str, dict[str, Any]], int]:
    """{proposta_id: {lead_id, atendimento_id, eventos, negocio, desfecho}} of the cohort's propostas + the closed deals no proposta of the
    cohort can be matched to. Pure."""
    props: dict[str, dict[str, Any]] = {}
    for e in sorted(eventos, key=lambda e: str(e.get("ocorrido_em") or _INF)):
        if e.get("tipo") not in EVENTOS_PROPOSTA or not e.get("proposta_id") or str(e.get("lead_id")) not in leads_ids:
            continue
        p = props.setdefault(str(e["proposta_id"]), {"proposta_id": str(e["proposta_id"]), "lead_id": str(e["lead_id"]),
                                                     "atendimento_id": str(e.get("atendimento_id") or ""), "eventos": [], "negocio": None})
        p["eventos"].append(e)
    sem_proposta = 0
    for n in negocios or ():
        alvo = props.get(str(n.proposta_id)) if n.proposta_id else None
        if alvo is None:
            aceitas = [p for p in props.values() if p["atendimento_id"] == str(n.atendimento_id)
                       and any(e["tipo"] == PROPOSTA_ACEITA for e in p["eventos"])]
            alvo = max(aceitas, key=lambda p: max(str(e["ocorrido_em"]) for e in p["eventos"] if e["tipo"] == PROPOSTA_ACEITA)) if aceitas else None
        if alvo is None:
            if any(p["atendimento_id"] == str(n.atendimento_id) for p in props.values()):
                sem_proposta += 1
            continue
        alvo["negocio"] = n
    for p in props.values():
        p["desfecho"] = _desfecho_e_negocio(p["proposta_id"], p["eventos"], p["negocio"])
        p["atrib"] = _atrib_do_evento(p["eventos"][-1])  # the proposta's owner: its LAST lifecycle event
    return props, sem_proposta


def _atrib_do_negocio(p: dict[str, Any]) -> dict[str, Any]:
    n: NegocioFechado = p["negocio"]
    return {"atribuicao": "negocio", "corretor_ids": _ids(n.corretor_ids), "responsavel_user_id": n.responsavel_user_id,
            "imovel_codigo": p["atrib"].get("imovel_codigo")}


def funil_calcular(
    leads: Sequence[dict[str, Any]], eventos: Sequence[dict[str, Any]], dimensao: str, *,
    negocios: Optional[Sequence[NegocioFechado]] = None,
    origens: Optional[dict[str, dict[str, Any]]] = None, corretores: Optional[dict[str, str]] = None,
    responsaveis: Optional[dict[str, str]] = None,
) -> dict[str, Any]:
    """The funnel of a lead COHORT (pure; definitions in the module docstring). `leads` = [{id, origem_id, corretor_id, codigo_imovel}];
    `eventos` = the funnel events of those leads (any time); `negocios` = the closed deals of their atendimentos, or None when the source does
    not exist (fechadas/distratadas then null). Labels: `origens` = {id: {label, categoria}}, `corretores` / `responsaveis` = {id: nome}."""
    if dimensao not in DIMENSOES:
        raise ValueError("dimensao_invalida")
    rot = _Rotulos(origens or {}, corretores or {}, responsaveis or {})
    por_id = {str(lead["id"]): lead for lead in leads}
    evs_do_lead: dict[str, list[dict[str, Any]]] = {lid: [] for lid in por_id}
    for e in sorted(eventos, key=lambda e: str(e.get("ocorrido_em") or _INF)):
        if e.get("tipo") in _RANK_LEAD and e.get("lead_id") and str(e["lead_id"]) in por_id:
            evs_do_lead[str(e["lead_id"])].append(e)

    # ── LEADS (unit = lead) ──
    k = len(ETAPAS_LEAD)
    total = [{"etapa": nome, "n": 0, "avancaram": 0 if i < k - 1 else None, "implicitos": 0} for i, nome in enumerate(ETAPAS_LEAD)]
    linhas: dict[Optional[str], list[dict[str, Any]]] = {}
    for lid, lead in por_id.items():
        rank, donos, implicito = _dono_por_etapa(lead, evs_do_lead[lid])
        for n in range(rank + 1):
            avancou = rank >= n + 1
            total[n]["n"] += 1
            total[n]["implicitos"] += int(implicito[n])
            if n < k - 1 and avancou:
                total[n]["avancaram"] += 1
            if dimensao == "nenhuma":
                continue
            chaves = rot.chaves(dimensao, lead, donos[n])
            for ch in chaves or ():
                cel = linhas.setdefault(ch, _linha_vazia(ETAPAS_LEAD, dimensao, _aplica_lead))[n]
                cel["n"] += 1
                if n < k - 1 and avancou:
                    cel["avancaram"] += 1

    def montar(ch: Optional[str], etapas: list[dict[str, Any]]) -> dict[str, Any]:
        r, extra = rot.rotulo(dimensao, ch)
        return {"chave": ch, "rotulo": r, **extra, "etapas": _fechar_linha(etapas)}

    parte_leads = {
        "unidade": "lead", "etapas": list(ETAPAS_LEAD),
        "total": {"chave": None, "rotulo": "Total", "etapas": _fechar_linha(total), "taxa_total": _taxa(total[-1]["n"], total[0]["n"])},
        "linhas": sorted((montar(ch, cs) for ch, cs in linhas.items()), key=lambda r: (-(r["etapas"][0]["n"] or 0), r["rotulo"])),
    }

    # ── PROPOSTAS (unit = proposta) ──
    props, sem_proposta = _propostas_da_coorte(set(por_id), eventos, negocios)
    fonte = negocios is not None
    alcance = {"aberta": 0, "recusada": 0, "aceita": 1, "fechada": 2, "distratada": 1}  # distratada: accepted + closed, NOT a current close

    def lado(p: dict[str, Any]) -> dict[str, int]:
        return {d: int(p["desfecho"] == d) for d in DESFECHOS_PROPOSTA}

    def vazio_p() -> dict[str, Any]:
        return {"etapas": [{"etapa": nome, "n": 0, "avancaram": 0 if i < 2 else None} for i, nome in enumerate(ETAPAS_PROPOSTA)],
                "desfechos": {d: 0 for d in DESFECHOS_PROPOSTA}}

    tot_p = vazio_p()
    linhas_p: dict[Optional[str], dict[str, Any]] = {}
    for p in props.values():
        lead = por_id[p["lead_id"]]
        alc = alcance[p["desfecho"]]
        for n in range(alc + 1):
            avancou = alc >= n + 1
            donos = [p["atrib"], p["atrib"], _atrib_do_negocio(p) if p["negocio"] else p["atrib"]]
            tot_p["etapas"][n]["n"] += 1
            if n < 2 and avancou:
                tot_p["etapas"][n]["avancaram"] += 1
            if dimensao != "nenhuma":
                for ch in rot.chaves(dimensao, lead, donos[n]) or ():
                    cel = linhas_p.setdefault(ch, vazio_p())["etapas"][n]
                    cel["n"] += 1
                    if n < 2 and avancou:
                        cel["avancaram"] += 1
        for d, v in lado(p).items():
            tot_p["desfechos"][d] += v
        if dimensao != "nenhuma":
            dono_desfecho = _atrib_do_negocio(p) if p["negocio"] else p["atrib"]
            for ch in rot.chaves(dimensao, lead, dono_desfecho) or ():
                for d, v in lado(p).items():
                    linhas_p.setdefault(ch, vazio_p())["desfechos"][d] += v

    def montar_p(ch: Optional[str], linha: dict[str, Any]) -> dict[str, Any]:
        etapas = linha["etapas"]
        if not fonte:  # the closing source does not exist: closing numbers are unknown, never zero
            etapas[1]["avancaram"] = None
            etapas[2]["n"] = None
        des = dict(linha["desfechos"])
        if not fonte:
            des["fechada"] = des["distratada"] = None
        r, extra = rot.rotulo(dimensao, ch) if ch != "__total__" else ("Total", {})
        return {"chave": None if ch == "__total__" else ch, "rotulo": r, **extra, "etapas": _fechar_linha(etapas), "desfechos": des}

    parte_propostas = {
        "unidade": "proposta", "etapas": list(ETAPAS_PROPOSTA), "fechamento_fonte": "disponivel" if fonte else "indisponivel",
        "leads_com_proposta": total[-1]["n"],
        "total": montar_p("__total__", tot_p),
        "linhas": sorted((montar_p(ch, ln) for ch, ln in linhas_p.items()), key=lambda r: (-(r["etapas"][0]["n"] or 0), r["rotulo"])),
        "negocios_sem_proposta": sem_proposta if fonte else None,
    }
    return {"dimensao": dimensao, "leads": parte_leads, "propostas": parte_propostas}


def propostas_lista(
    leads: Sequence[dict[str, Any]], eventos: Sequence[dict[str, Any]], *, negocios: Optional[Sequence[NegocioFechado]] = None,
    dimensao: str = "nenhuma", chave: Optional[str] = None, desfecho: Optional[str] = None,
    origens: Optional[dict[str, dict[str, Any]]] = None, corretores: Optional[dict[str, str]] = None,
    responsaveis: Optional[dict[str, str]] = None, limite: int = 500,
) -> dict[str, Any]:
    """The drill-down: the cohort's propostas one by one with their desfecho (pure). `dimensao` + `chave` keep the propostas whose owner (as in
    the funnel's criada stage; `chave = "sem_informacao"` = no owner known) is that value; `desfecho` keeps one outcome. Newest first, capped."""
    if dimensao not in DIMENSOES:
        raise ValueError("dimensao_invalida")
    if desfecho is not None and desfecho not in DESFECHOS_PROPOSTA:
        raise ValueError("desfecho_invalido")
    rot = _Rotulos(origens or {}, corretores or {}, responsaveis or {})
    por_id = {str(lead["id"]): lead for lead in leads}
    props, _ = _propostas_da_coorte(set(por_id), eventos, negocios)
    itens = []
    for p in props.values():
        if desfecho and p["desfecho"] != desfecho:
            continue
        if dimensao != "nenhuma" and chave is not None:
            chs = rot.chaves(dimensao, por_id[p["lead_id"]], p["atrib"]) or []
            if (None if chave == SEM_VALOR_CHAVE else chave) not in chs:
                continue
        quando = {t: next((e["ocorrido_em"] for e in p["eventos"] if e["tipo"] == t), None) for t in EVENTOS_PROPOSTA}
        n: Optional[NegocioFechado] = p["negocio"]
        itens.append({
            "proposta_id": p["proposta_id"], "lead_id": p["lead_id"], "atendimento_id": p["atendimento_id"] or None,
            "imovel_codigo": p["atrib"].get("imovel_codigo"), "desfecho": p["desfecho"],
            "criada_em": quando[PROPOSTA_CRIADA] or p["eventos"][0]["ocorrido_em"], "aceita_em": quando[PROPOSTA_ACEITA],
            "recusada_em": quando[PROPOSTA_RECUSADA], "fechado_em": n.fechado_em if n else None, "distratado_em": n.distratado_em if n else None,
            "corretores": [{"id": c, "nome": rot.corretores.get(c)} for c in p["atrib"]["corretor_ids"]],
            "responsavel": ({"id": p["atrib"]["responsavel_user_id"], "nome": rot.responsaveis.get(str(p["atrib"]["responsavel_user_id"]))}
                            if p["atrib"].get("responsavel_user_id") else None),
        })
    itens.sort(key=lambda i: str(i["criada_em"]), reverse=True)
    return {"total": len(itens), "itens": itens[:limite], "fechamento_fonte": "disponivel" if negocios is not None else "indisponivel"}


_TIPOS_FUNIL = [LEAD_QUALIFICADO, VISITA_CONFIRMADA, VISITA_REALIZADA, VISITA_NAO_REALIZADA, *EVENTOS_PROPOSTA]
_COLUNAS_FUNIL = "tipo,lead_id,proposta_id,atendimento_id,atribuicao,corretor_ids,responsavel_user_id,imovel_codigo,ocorrido_em"


def _coorte(client: Any, org_id: Any, desde: date, ate: date, fonte_negocios: Callable[..., Optional[list[NegocioFechado]]]
            ) -> tuple[list[dict[str, Any]], list[dict[str, Any]], Optional[list[NegocioFechado]]]:
    """The cohort's leads (paged), the funnel events of the org from the window's start (paged; joined in memory) and the closed deals of the
    cohort's atendimentos (through the ONE closing interface)."""
    org = str(org_id)
    leads = list(iter_paged_rows(
        lambda a, b: client.table("leads").select("id,origem_id,corretor_id,codigo_imovel").eq("org_id", org)
        .gte("data_entrada", desde.isoformat()).lte("data_entrada", ate.isoformat()).order("id").range(a, b).execute().data,
        label="assistant_valor funil leads",
    ))
    if not leads:
        return [], [], fonte_negocios(client, org_id, [])
    ini = datetime.combine(desde, dtime.min, tzinfo=FUSO).astimezone(timezone.utc).isoformat()
    eventos = list(iter_paged_rows(
        lambda a, b: client.table(TABLE).select(_COLUNAS_FUNIL).eq("org_id", org)
        .in_("tipo", _TIPOS_FUNIL).gte("ocorrido_em", ini).order("id").range(a, b).execute().data,
        label="assistant_valor funil eventos",
    ))
    ids = {str(lead["id"]) for lead in leads}
    atds = sorted({str(e["atendimento_id"]) for e in eventos if e.get("atendimento_id") and str(e.get("lead_id")) in ids})
    return leads, eventos, fonte_negocios(client, org_id, atds)


def _rotulos_da_org(client: Any, org_id: Any, dimensao: str, eventos: Sequence[dict[str, Any]], negocios: Optional[Sequence[NegocioFechado]],
                    core: Any, *, sempre_pessoas: bool = False) -> dict[str, Any]:
    org = str(org_id)
    out: dict[str, Any] = {"origens": {}, "corretores": {}, "responsaveis": {}}
    if dimensao in ("origem", "categoria_origem"):
        out["origens"] = {str(r["id"]): r for r in client.table("lead_sources").select("id,label,categoria").eq("org_id", org).execute().data or []}
    if dimensao == "corretor" or sempre_pessoas:
        out["corretores"] = {str(r["id"]): r["nome"] for r in client.table("lead_corretores").select("id,nome").eq("org_id", org).execute().data or []}
    if (dimensao == "responsavel" or sempre_pessoas) and core is not None:
        ids = sorted({str(e["responsavel_user_id"]) for e in eventos if e.get("responsavel_user_id")}
                     | {str(n.responsavel_user_id) for n in negocios or () if n.responsavel_user_id})
        if ids:
            out["responsaveis"] = {str(r["id"]): r.get("nome") or "" for r in core.table("noctus_users").select("id,nome").in_("id", ids).execute().data or []}
    return out


def funil(client: Any, org_id: Any, desde: date, ate: date, dimensao: str, *, core: Any = None,
          fonte_negocios: Callable[..., Optional[list[NegocioFechado]]] = negocios_fechados) -> dict[str, Any]:
    """The conversion funnel of the leads that ENTERED in `[desde, ate]` (`leads.data_entrada`), cut by `dimensao`. `fonte_negocios` = the
    closed-deal source (default: the ONE interface `negocios_fechados`)."""
    if dimensao not in DIMENSOES:
        raise ValueError("dimensao_invalida")
    leads, eventos, negocios = _coorte(client, org_id, desde, ate, fonte_negocios)
    return {
        "org_id": str(org_id), "desde": desde.isoformat(), "ate": ate.isoformat(), "fuso": "America/Sao_Paulo",
        "coorte": "leads com data_entrada no periodo",
        **funil_calcular(leads, eventos, dimensao, negocios=negocios, **_rotulos_da_org(client, org_id, dimensao, eventos, negocios, core)),
    }


def propostas(client: Any, org_id: Any, desde: date, ate: date, *, dimensao: str = "nenhuma", chave: Optional[str] = None,
              desfecho: Optional[str] = None, core: Any = None,
              fonte_negocios: Callable[..., Optional[list[NegocioFechado]]] = negocios_fechados) -> dict[str, Any]:
    """The drill-down list of the cohort's propostas (same cohort as `funil`)."""
    if dimensao not in DIMENSOES:
        raise ValueError("dimensao_invalida")
    leads, eventos, negocios = _coorte(client, org_id, desde, ate, fonte_negocios)
    rotulos = _rotulos_da_org(client, org_id, dimensao, eventos, negocios, core, sempre_pessoas=True)
    return {
        "org_id": str(org_id), "desde": desde.isoformat(), "ate": ate.isoformat(), "dimensao": dimensao, "chave": chave, "desfecho": desfecho,
        **propostas_lista(leads, eventos, negocios=negocios, dimensao=dimensao, chave=chave, desfecho=desfecho, **rotulos),
    }


__all__ = [
    "ATRIBUICOES", "DESFECHOS", "DESFECHOS_PROPOSTA", "DIMENSOES", "ETAPAS_LEAD", "ETAPAS_PROPOSTA", "EVENTOS_PROPOSTA", "GATILHOS",
    "EVENTO_DISTRATO", "EVENTO_FECHAMENTO", "LEAD_QUALIFICADO", "MOTIVOS_NAO_REALIZADA", "NegocioFechado", "PRIMEIRA_RESPOSTA",
    "PROPOSTA_ACEITA", "PROPOSTA_CRIADA",
    "PROPOSTA_RECUSADA", "SEM_VALOR", "SEM_VALOR_CHAVE", "TABLE", "TIPOS", "VISITA_CONFIRMADA", "VISITA_NAO_REALIZADA", "VISITA_REALIZADA",
    "atribuicao_lead", "atribuicao_proposta", "atribuicao_visita_crm", "atribuicao_visita_julia", "calcular", "chave_desfecho",
    "chave_primeira_resposta", "chave_proposta", "chave_qualificado", "chave_visita", "funil", "funil_calcular", "janela", "membros_do_card",
    "motivo_do_status", "negocios_de_eventos", "negocios_fechados", "propostas", "propostas_lista", "registrar_desfecho_visita", "registrar_lead_qualificado",
    "registrar_primeira_resposta", "registrar_proposta", "registrar_seguro", "registrar_visita_confirmada", "resumo", "segundos_corridos",
    "segundos_uteis",
]
