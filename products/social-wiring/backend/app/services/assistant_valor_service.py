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

4. `visita_realizada` / `visita_nao_realizada` -- the OUTCOME of a visit, so "confirmed" can be read against "actually happened" (the attendance
   rate). Written where the CRM `visitas.status` leaves `pendente` (`roteiros_feedback_service.responder`, `roteiros_service.atualizar_visita`):
   `realizada` -> visita_realizada; `cancelada` / `nao_compareceu` -> visita_nao_realizada carrying `nao_realizada_motivo` (the closed enum of
   migration 219 as it stands since 338: cliente_nao_compareceu | cliente_desistiu | imovel_indisponivel | outro). `reagendada` is NOT an outcome
   (the visit moves; the new visit has its own). ONE outcome per visit: the first recorded stands, a later correction is not a second event.
   The outcome is tied to a CONFIRMED visit by `lead_id` (a julia visit is confirmed in `julia_visitas`, the corretor's result lives in `visitas`;
   the two tables do not reference each other): in the report each confirmation is resolved by the FIRST not-yet-used outcome of the same lead
   at/after the confirmation instant; no outcome yet = `pendente`. A confirmation whose contato has no lead can never be matched: `pendente`.

5. `proposta_criada` / `proposta_aceita` / `proposta_recusada` / `fechamento` -- the DEAL stages of the conversion funnel (owner 2026-12-11: conversion
   rates per proposta, corretor, portal, imovel, responsavel are a key KPI). Written where the fact happens: `propostas.service.criar` / `.recusar`,
   `propostas.aceite.aceitar` (after the status step succeeded), and the funil `mover-etapa` when the atendimento ENTERS a stage with papel `final`.
   ONE event per proposta and kind (`chave`), ONE `fechamento` per atendimento (the first entry stands; a card dragged out and back is not a second
   close). Events need the atendimento's `lead_id`; an atendimento with no lead records nothing (the funnel is read over leads).
   The funnel read (`funil`): COHORT = leads whose `data_entrada` falls in the period (America/Sao_Paulo days); each stage counts the cohort's
   DISTINCT leads that reached it AT ANY TIME (events after the period still count), so a lead's later stages are never lost to the window.
   Rates are `reached(stage) / reached(previous stage)` (null when the denominator is 0) plus `lead -> fechamento`; they are ratios of reached
   counts, not strict subsets (a lead can be visited without a recorded qualification), so a rate can exceed 100%.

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
VISITA_REALIZADA = "visita_realizada"
VISITA_NAO_REALIZADA = "visita_nao_realizada"
PROPOSTA_CRIADA = "proposta_criada"
PROPOSTA_ACEITA = "proposta_aceita"
PROPOSTA_RECUSADA = "proposta_recusada"
FECHAMENTO = "fechamento"
EVENTOS_PROPOSTA = (PROPOSTA_CRIADA, PROPOSTA_ACEITA, PROPOSTA_RECUSADA)
TIPOS = (LEAD_QUALIFICADO, VISITA_CONFIRMADA, PRIMEIRA_RESPOSTA, VISITA_REALIZADA, VISITA_NAO_REALIZADA, *EVENTOS_PROPOSTA, FECHAMENTO)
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


def chave_fechamento(atendimento_id: Any) -> str:
    return f"fechamento:{atendimento_id}"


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


def _dimensoes(
    client: Any, org_id: Any, lead_id: Any, *, imovel_codigo: Any = None, responsavel_user_id: Any = None, visita_id: Any = None,
) -> dict[str, Any]:
    """The cut keys stamped on an event (migration 420), all nullable. origem / corretor / imóvel come from the lead; `proposta_id` is the live
    proposta of the CRM visit when one exists. Bookkeeping reads: a missing row just leaves the key NULL."""
    d: dict[str, Any] = {"imovel_codigo": imovel_codigo or None, "responsavel_user_id": responsavel_user_id or None,
                         "origem_id": None, "corretor_id": None, "proposta_id": None}
    if lead_id:
        rows = client.table("leads").select("origem_id,corretor_id,codigo_imovel").eq("org_id", str(org_id)).eq("id", str(lead_id)).limit(1).execute().data or []
        if rows:
            d["origem_id"], d["corretor_id"] = rows[0].get("origem_id"), rows[0].get("corretor_id")
            d["imovel_codigo"] = d["imovel_codigo"] or rows[0].get("codigo_imovel") or None
    if visita_id:
        vivas = [p for p in (client.table("atendimento_propostas").select("id,status,created_at").eq("org_id", str(org_id))
                             .eq("visita_id", str(visita_id)).execute().data or []) if p.get("status") != "cancelada"]
        if vivas:
            d["proposta_id"] = sorted(vivas, key=lambda p: str(p.get("created_at") or ""), reverse=True)[0]["id"]
    return d


def registrar_lead_qualificado(
    client: Any, org_id: Any, contato: dict[str, Any], *, gatilho: str, estagio: Optional[str] = None, agora: Optional[datetime] = None,
) -> bool:
    if gatilho not in GATILHOS:
        raise ValueError(f"gatilho must be one of {GATILHOS}, got {gatilho!r}")
    return _gravar(client, org_id, chave_qualificado(contato["id"]), {
        "tipo": LEAD_QUALIFICADO, "contato_id": contato["id"], "lead_id": contato.get("lead_id"), "gatilho": gatilho,
        "estagio": estagio or None, "ocorrido_em": (agora or datetime.now(timezone.utc)).isoformat(),
        **_dimensoes(client, org_id, contato.get("lead_id")),
    })


def registrar_visita_confirmada(
    client: Any, org_id: Any, visita: dict[str, Any], contato: dict[str, Any], *, agora: Optional[datetime] = None,
) -> bool:
    return _gravar(client, org_id, chave_visita(visita["id"]), {
        "tipo": VISITA_CONFIRMADA, "contato_id": visita.get("contato_id") or contato.get("id"), "lead_id": contato.get("lead_id"),
        "visita_id": visita["id"], "agendada_para": visita.get("inicio"), "ocorrido_em": (agora or datetime.now(timezone.utc)).isoformat(),
        **_dimensoes(client, org_id, contato.get("lead_id"), imovel_codigo=visita.get("codigo_imovel"),
                     responsavel_user_id=visita.get("responsavel_user_id")),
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
    return _gravar(client, org_id, chave_primeira_resposta(contato_id, por), {
        "tipo": PRIMEIRA_RESPOSTA, "contato_id": contato_id, "interacao_id": interacao["id"], "por": por,
        "inicio_em": inicio.isoformat(), "ocorrido_em": fim.isoformat(),
        "segundos_corridos": segundos_corridos(inicio, fim),
        "segundos_uteis": segundos_uteis(inicio, fim, *h) if h else None,
        **_dimensoes(client, org_id, _lead_do_contato(client, contato_id)),
    })


def motivo_do_status(status: str, cancelada_motivo: Optional[str]) -> Optional[str]:
    """The `nao_realizada_motivo` of a CRM visit status, or None when the status is not a "did not happen" outcome."""
    if status == "nao_compareceu":
        return "cliente_nao_compareceu"
    if status == "cancelada":
        return cancelada_motivo if cancelada_motivo in MOTIVOS_NAO_REALIZADA else "outro"
    return None


def registrar_desfecho_visita(
    client: Any, org_id: Any, visita_id: Any, atendimento_id: Any, status: str, *, cancelada_motivo: Optional[str] = None,
    agora: Optional[datetime] = None,
) -> bool:
    """Record the outcome of the CRM visit `visita_id` (status now `realizada` / `cancelada` / `nao_compareceu`; any other status records nothing).
    The first outcome of a visit stands (a later correction, or the other kind, writes nothing). The lead comes from the visit's atendimento; an atendimento without a lead records nothing."""
    if status == "realizada":
        tipo, motivo = VISITA_REALIZADA, None
    else:
        tipo, motivo = VISITA_NAO_REALIZADA, motivo_do_status(status, cancelada_motivo)
        if motivo is None:
            return False
    rows = client.table("atendimentos").select("lead_id").eq("org_id", str(org_id)).eq("id", str(atendimento_id)).limit(1).execute().data or []
    lead_id = rows[0].get("lead_id") if rows else None
    if not lead_id:
        return False  # a visit of an atendimento with no lead can never be one Julia confirmed: nothing to tie the outcome to (not a failure)
    outro = VISITA_NAO_REALIZADA if tipo == VISITA_REALIZADA else VISITA_REALIZADA
    if _existe(client, org_id, chave_desfecho(outro, visita_id)):
        return False
    return _gravar(client, org_id, chave_desfecho(tipo, visita_id), {
        "tipo": tipo, "lead_id": lead_id, "visita_id": visita_id, "nao_realizada_motivo": motivo,
        "ocorrido_em": (agora or datetime.now(timezone.utc)).isoformat(),
        **_dimensoes(client, org_id, lead_id, imovel_codigo=_codigo_da_visita(client, org_id, visita_id), visita_id=visita_id),
    })


def _codigo_da_visita(client: Any, org_id: Any, visita_id: Any) -> Optional[str]:
    rows = client.table("visitas").select("codigo").eq("org_id", str(org_id)).eq("id", str(visita_id)).limit(1).execute().data or []
    return rows[0].get("codigo") if rows else None


def _lead_do_atendimento(client: Any, org_id: Any, atendimento_id: Any) -> Any:
    rows = client.table("atendimentos").select("lead_id").eq("org_id", str(org_id)).eq("id", str(atendimento_id)).limit(1).execute().data or []
    return rows[0].get("lead_id") if rows else None


def registrar_proposta(
    client: Any, org_id: Any, tipo: str, proposta: dict[str, Any], *, agora: Optional[datetime] = None,
) -> bool:
    """`proposta_criada` / `proposta_aceita` / `proposta_recusada` for `proposta` (an `atendimento_propostas` row: id, atendimento_id,
    imovel_codigo, visita_id). One event per proposta and kind. An atendimento with no lead records nothing."""
    if tipo not in EVENTOS_PROPOSTA:
        raise ValueError(f"tipo must be one of {EVENTOS_PROPOSTA}, got {tipo!r}")
    lead_id = _lead_do_atendimento(client, org_id, proposta["atendimento_id"])
    if not lead_id:
        return False
    return _gravar(client, org_id, chave_proposta(tipo, proposta["id"]), {
        "tipo": tipo, "lead_id": lead_id, "atendimento_id": proposta["atendimento_id"], "visita_id": proposta.get("visita_id"),
        "ocorrido_em": (agora or datetime.now(timezone.utc)).isoformat(),
        **_dimensoes(client, org_id, lead_id, imovel_codigo=proposta.get("imovel_codigo")),
        "proposta_id": proposta["id"],
    })


def registrar_fechamento(
    client: Any, org_id: Any, atendimento_id: Any, etapa_id: Any, *, agora: Optional[datetime] = None,
) -> bool:
    """`fechamento`: the atendimento ENTERED the funil stage `etapa_id`. Records only when that stage has papel `final`; the first entry stands."""
    est = (client.table("pipeline_stages").select("papel").eq("org_id", str(org_id)).eq("pipeline", "funil").eq("id", str(etapa_id))
           .limit(1).execute().data or [])
    if not est or est[0].get("papel") != "final":
        return False
    lead_id = _lead_do_atendimento(client, org_id, atendimento_id)
    if not lead_id:
        return False
    vivas = [p for p in (client.table("atendimento_propostas").select("id,status,imovel_codigo,aceita_em").eq("org_id", str(org_id))
                         .eq("atendimento_id", str(atendimento_id)).execute().data or []) if p.get("status") == "aceita"]
    aceita = vivas[0] if vivas else {}
    dims = _dimensoes(client, org_id, lead_id, imovel_codigo=aceita.get("imovel_codigo"))
    dims["proposta_id"] = aceita.get("id")
    return _gravar(client, org_id, chave_fechamento(atendimento_id), {
        "tipo": FECHAMENTO, "lead_id": lead_id, "atendimento_id": atendimento_id,
        "ocorrido_em": (agora or datetime.now(timezone.utc)).isoformat(), **dims,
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


# ── the conversion funnel (read side) ───────────────────────────────────────
DIMENSOES = ("nenhuma", "origem", "categoria_origem", "corretor", "responsavel", "imovel")
ETAPAS_FUNIL = ("leads", "qualificados", "visitas_confirmadas", "visitas_realizadas", "propostas", "propostas_aceitas", "fechamentos")
#: stage -> event kind that proves a lead reached it (`leads` is the cohort itself)
_TIPO_DA_ETAPA = {
    "qualificados": LEAD_QUALIFICADO, "visitas_confirmadas": VISITA_CONFIRMADA, "visitas_realizadas": VISITA_REALIZADA,
    "propostas": PROPOSTA_CRIADA, "propostas_aceitas": PROPOSTA_ACEITA, "fechamentos": FECHAMENTO,
}
#: rate name -> (numerator stage, denominator stage)
TAXAS = {
    "qualificacao": ("qualificados", "leads"), "confirmacao": ("visitas_confirmadas", "qualificados"),
    "comparecimento": ("visitas_realizadas", "visitas_confirmadas"), "proposta": ("propostas", "visitas_realizadas"),
    "aceite": ("propostas_aceitas", "propostas"), "fechamento": ("fechamentos", "propostas_aceitas"),
    "lead_fechamento": ("fechamentos", "leads"),
}
SEM_VALOR = "(sem informação)"


def _taxa(n: int, d: int) -> Optional[float]:
    return round(n / d, 4) if d else None


def _linha(chave: Optional[str], rotulo: str, extra: dict[str, Any], leads: list[dict[str, Any]], alcancou: dict[str, set[str]],
           recusadas: set[str], n_propostas: int) -> dict[str, Any]:
    ids = {str(lead["id"]) for lead in leads}
    cont = {"leads": len(ids), **{etapa: len(ids & alcancou[etapa]) for etapa in _TIPO_DA_ETAPA}}
    return {
        "chave": chave, "rotulo": rotulo, **extra, **cont,
        "propostas_recusadas": len(ids & recusadas), "propostas_total": n_propostas,
        "taxas": {nome: _taxa(cont[a], cont[b]) for nome, (a, b) in TAXAS.items()},
    }


def funil_calcular(
    leads: Sequence[dict[str, Any]], eventos: Sequence[dict[str, Any]], dimensao: str, *,
    origens: Optional[dict[str, dict[str, Any]]] = None, corretores: Optional[dict[str, str]] = None,
    responsaveis: Optional[dict[str, str]] = None,
) -> dict[str, Any]:
    """The funnel of a lead COHORT (pure). `leads` = [{id, origem_id, corretor_id, codigo_imovel}]; `eventos` = the funnel events of those leads
    (any time). `origens` = {origem_id: {label, categoria}}, `corretores` = {corretor_id: nome}, `responsaveis` = {user_id: nome}."""
    if dimensao not in DIMENSOES:
        raise ValueError("dimensao_invalida")
    origens, corretores, responsaveis = origens or {}, corretores or {}, responsaveis or {}
    por_lead = {str(lead["id"]) for lead in leads}
    alcancou: dict[str, set[str]] = {etapa: set() for etapa in _TIPO_DA_ETAPA}
    recusadas: set[str] = set()
    propostas_por_lead: dict[str, set[str]] = {}
    resp_do_lead: dict[str, str] = {}
    for e in sorted((e for e in eventos if e.get("lead_id") and str(e["lead_id"]) in por_lead), key=lambda e: str(e.get("ocorrido_em"))):
        lid, tipo = str(e["lead_id"]), e.get("tipo")
        for etapa, t in _TIPO_DA_ETAPA.items():
            if tipo == t:
                alcancou[etapa].add(lid)
        if tipo == PROPOSTA_RECUSADA:
            recusadas.add(lid)
        if tipo == PROPOSTA_CRIADA and e.get("proposta_id"):
            propostas_por_lead.setdefault(lid, set()).add(str(e["proposta_id"]))
        if tipo == VISITA_CONFIRMADA and e.get("responsavel_user_id") and lid not in resp_do_lead:
            resp_do_lead[lid] = str(e["responsavel_user_id"])

    def chave_de(lead: dict[str, Any]) -> tuple[Optional[str], str, dict[str, Any]]:
        if dimensao == "origem":
            oid = lead.get("origem_id")
            o = origens.get(str(oid), {}) if oid else {}
            return (str(oid), o.get("label") or SEM_VALOR, {"categoria": o.get("categoria")}) if oid else (None, SEM_VALOR, {})
        if dimensao == "categoria_origem":
            cat = (origens.get(str(lead["origem_id"]), {}) if lead.get("origem_id") else {}).get("categoria")
            return (cat, cat or SEM_VALOR, {})
        if dimensao == "corretor":
            cid = lead.get("corretor_id")
            return (str(cid), corretores.get(str(cid)) or SEM_VALOR, {}) if cid else (None, SEM_VALOR, {})
        if dimensao == "responsavel":
            uid = resp_do_lead.get(str(lead["id"]))
            return (uid, responsaveis.get(uid or "") or (SEM_VALOR if not uid else "Responsável sem nome"), {}) if uid else (None, SEM_VALOR, {})
        cod = lead.get("codigo_imovel")
        return (cod, cod or SEM_VALOR, {}) if cod else (None, SEM_VALOR, {})

    def n_props(ids: Iterable[str]) -> int:
        return sum(len(propostas_por_lead.get(i, ())) for i in ids)

    total = _linha(None, "Total", {}, list(leads), alcancou, recusadas, n_props(por_lead))
    grupos: dict[Optional[str], tuple[str, dict[str, Any], list[dict[str, Any]]]] = {}
    if dimensao != "nenhuma":
        for lead in leads:
            k, rotulo, extra = chave_de(lead)
            grupos.setdefault(k, (rotulo, extra, []))[2].append(lead)
    linhas = [_linha(k, rot, extra, ls, alcancou, recusadas, n_props(str(x["id"]) for x in ls)) for k, (rot, extra, ls) in grupos.items()]
    linhas.sort(key=lambda r: (-r["leads"], r["rotulo"]))
    return {"dimensao": dimensao, "total": total, "linhas": linhas}


def funil(client: Any, org_id: Any, desde: date, ate: date, dimensao: str, *, core: Any = None) -> dict[str, Any]:
    """The conversion funnel of the leads that ENTERED in `[desde, ate]` (`leads.data_entrada`), cut by `dimensao`. Bounded reads: the cohort
    (paged), the funnel events of the org from the window's start (paged, joined in memory) and one lookup per label table."""
    if dimensao not in DIMENSOES:
        raise ValueError("dimensao_invalida")
    org = str(org_id)
    leads = list(iter_paged_rows(
        lambda a, b: client.table("leads").select("id,origem_id,corretor_id,codigo_imovel").eq("org_id", org)
        .gte("data_entrada", desde.isoformat()).lte("data_entrada", ate.isoformat()).order("id").range(a, b).execute().data,
        label="assistant_valor funil leads",
    ))
    ini = datetime.combine(desde, dtime.min, tzinfo=FUSO).astimezone(timezone.utc).isoformat()
    tipos = [LEAD_QUALIFICADO, VISITA_CONFIRMADA, VISITA_REALIZADA, *EVENTOS_PROPOSTA, FECHAMENTO]
    eventos = list(iter_paged_rows(
        lambda a, b: client.table(TABLE).select("tipo,lead_id,proposta_id,responsavel_user_id,ocorrido_em").eq("org_id", org)
        .in_("tipo", tipos).gte("ocorrido_em", ini).order("id").range(a, b).execute().data,
        label="assistant_valor funil eventos",
    )) if leads else []
    origens: dict[str, dict[str, Any]] = {}
    corretores: dict[str, str] = {}
    responsaveis: dict[str, str] = {}
    if dimensao in ("origem", "categoria_origem"):
        origens = {str(r["id"]): r for r in client.table("lead_sources").select("id,label,categoria").eq("org_id", org).execute().data or []}
    if dimensao == "corretor":
        corretores = {str(r["id"]): r["nome"] for r in client.table("lead_corretores").select("id,nome").eq("org_id", org).execute().data or []}
    if dimensao == "responsavel" and core is not None:
        ids = sorted({str(e["responsavel_user_id"]) for e in eventos if e.get("responsavel_user_id")})
        if ids:
            responsaveis = {str(r["id"]): r.get("nome") or "" for r in core.table("noctus_users").select("id,nome").in_("id", ids).execute().data or []}
    return {
        "org_id": org, "desde": desde.isoformat(), "ate": ate.isoformat(), "fuso": "America/Sao_Paulo",
        "coorte": "leads com data_entrada no periodo", **funil_calcular(leads, eventos, dimensao, origens=origens, corretores=corretores,
                                                                        responsaveis=responsaveis),
    }


__all__ = [
    "DESFECHOS", "DIMENSOES", "ETAPAS_FUNIL", "FECHAMENTO", "GATILHOS", "PROPOSTA_ACEITA", "PROPOSTA_CRIADA", "PROPOSTA_RECUSADA", "TAXAS", "funil", "funil_calcular", "registrar_fechamento", "registrar_proposta", "chave_proposta", "chave_fechamento", "LEAD_QUALIFICADO", "MOTIVOS_NAO_REALIZADA", "PRIMEIRA_RESPOSTA", "TABLE", "TIPOS", "VISITA_CONFIRMADA",
    "VISITA_NAO_REALIZADA", "VISITA_REALIZADA", "calcular", "chave_desfecho", "motivo_do_status", "registrar_desfecho_visita", "chave_primeira_resposta", "chave_qualificado",
    "chave_visita", "janela", "registrar_lead_qualificado", "registrar_primeira_resposta", "registrar_seguro", "registrar_visita_confirmada", "resumo",
    "segundos_corridos", "segundos_uteis",
]
