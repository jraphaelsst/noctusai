"""The Assistant's VALUE METRIC as recorded events (`social_wiring.assistant_valor_eventos`, migration 420).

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

Writes are bookkeeping: a failure never undoes the reply / the confirmation. Callers use `registrar_seguro`, which logs, raises the visible
`supervisao_falha` alert (G4) and returns False. PostgREST is one call per transaction, so the event is written right AFTER the state change it
records and is idempotent on `chave` (a retry or replay writes once); a lost write is the alert, not a silent gap.
"""
from __future__ import annotations

import logging
from datetime import date, datetime, time as dtime, timedelta, timezone
from statistics import median
from typing import Any, Callable, Iterable, Optional, Sequence
from uuid import UUID
from zoneinfo import ZoneInfo

from noctusai_lib.integrations.persistence.paging import iter_paged_rows

logger = logging.getLogger(__name__)

TABLE = "assistant_valor_eventos"
T_INTERACOES = "julia_interacoes"
FUSO = ZoneInfo("America/Sao_Paulo")

LEAD_QUALIFICADO = "lead_qualificado"
VISITA_CONFIRMADA = "visita_confirmada"
PRIMEIRA_RESPOSTA = "primeira_resposta"
TIPOS = (LEAD_QUALIFICADO, VISITA_CONFIRMADA, PRIMEIRA_RESPOSTA)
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


def registrar_lead_qualificado(
    client: Any, org_id: Any, contato: dict[str, Any], *, gatilho: str, estagio: Optional[str] = None, agora: Optional[datetime] = None,
) -> bool:
    if gatilho not in GATILHOS:
        raise ValueError(f"gatilho must be one of {GATILHOS}, got {gatilho!r}")
    return _gravar(client, org_id, chave_qualificado(contato["id"]), {
        "tipo": LEAD_QUALIFICADO, "contato_id": contato["id"], "lead_id": contato.get("lead_id"), "gatilho": gatilho,
        "estagio": estagio or None, "ocorrido_em": (agora or datetime.now(timezone.utc)).isoformat(),
    })


def registrar_visita_confirmada(
    client: Any, org_id: Any, visita: dict[str, Any], contato: dict[str, Any], *, agora: Optional[datetime] = None,
) -> bool:
    return _gravar(client, org_id, chave_visita(visita["id"]), {
        "tipo": VISITA_CONFIRMADA, "contato_id": visita.get("contato_id") or contato.get("id"), "lead_id": contato.get("lead_id"),
        "visita_id": visita["id"], "agendada_para": visita.get("inicio"), "ocorrido_em": (agora or datetime.now(timezone.utc)).isoformat(),
    })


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
    return _gravar(client, org_id, chave_primeira_resposta(contato_id, por), {
        "tipo": PRIMEIRA_RESPOSTA, "contato_id": contato_id, "interacao_id": interacao["id"], "por": por,
        "inicio_em": inicio.isoformat(), "ocorrido_em": fim.isoformat(),
        "segundos_corridos": segundos_corridos(inicio, fim),
        "segundos_uteis": segundos_uteis(inicio, fim, *h) if h else None,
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


def calcular(eventos: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """The org's numbers from its events (pure). `primeira_resposta` is folded to ONE row per contato: the earliest reply of either kind;
    `por_agente` / `por_humano` count how those firsts split."""
    qual = [e for e in eventos if e.get("tipo") == LEAD_QUALIFICADO]
    vis = [e for e in eventos if e.get("tipo") == VISITA_CONFIRMADA]
    primeiras: dict[str, dict[str, Any]] = {}
    for e in eventos:
        if e.get("tipo") != PRIMEIRA_RESPOSTA:
            continue
        cid = str(e["contato_id"])
        atual = primeiras.get(cid)
        if atual is None or (_ts(e["ocorrido_em"]) or datetime.max.replace(tzinfo=timezone.utc)) < (_ts(atual["ocorrido_em"]) or datetime.max.replace(tzinfo=timezone.utc)):
            primeiras[cid] = e
    pr = list(primeiras.values())
    return {
        "leads_qualificados": {"total": len(qual), **{g: sum(1 for e in qual if e.get("gatilho") == g) for g in GATILHOS}},
        "visitas_confirmadas": {"total": len(vis)},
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
    rows = list(iter_paged_rows(
        lambda a, b: client.table(TABLE).select("tipo,contato_id,gatilho,por,ocorrido_em,segundos_corridos,segundos_uteis")
        .eq("org_id", str(org_id)).gte("ocorrido_em", ini).lt("ocorrido_em", fim).order("id").range(a, b).execute().data,
        label="assistant_valor resumo",
    ))
    return {"org_id": str(org_id), "desde": desde.isoformat(), "ate": ate.isoformat(), "fuso": "America/Sao_Paulo", **calcular(rows)}


__all__ = [
    "GATILHOS", "LEAD_QUALIFICADO", "PRIMEIRA_RESPOSTA", "TABLE", "TIPOS", "VISITA_CONFIRMADA", "calcular", "chave_primeira_resposta", "chave_qualificado",
    "chave_visita", "janela", "registrar_lead_qualificado", "registrar_primeira_resposta", "registrar_seguro", "registrar_visita_confirmada", "resumo",
    "segundos_corridos", "segundos_uteis",
]
